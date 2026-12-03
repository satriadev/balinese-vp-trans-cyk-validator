"""Eksperimen: confusion matrix, metrik, akurasi pola, pemeriksaan pohon, waktu proses.

Jalankan:  python -m tbo_vptrans.evaluate        (menulis berkas mentah ke results/)
"""
from __future__ import annotations
import csv
import gc
import json
import platform
import statistics
import sys
import time
from pathlib import Path

from .cnf import cnf_convert
from .cyk import cyk_parse, count_parses, diagnose, unknown_tokens
from .grammar import load_grammar
from .patterns import identify_pattern
from .tokenizer import tokenize, normalize
from .tree import reconstruct_tree, leaves

ROOT = Path(__file__).resolve().parent.parent
DASH = "–"


def load_dataset(path=None):
    with open(path or ROOT / "data" / "dataset_50.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_v1():
    g = load_grammar(ROOT / "data" / "grammar_v1.cfg", ROOT / "data" / "lexicon_v1.tsv", name="v1")
    return g, cnf_convert(g)


def parse_gold_seg(text: str) -> dict:
    out = {}
    for part in text.split(" | "):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = normalize(v)
    return out


def predict(rows, cnf):
    preds = []
    for r in rows:
        toks = tokenize(r["kalimat_bali"])
        res = cyk_parse(toks, cnf)
        p = {"id": r.get("id", ""), "kalimat": r["kalimat_bali"], "tokens": len(toks),
             "gold_valid": int(r["gold_valid"]), "pred_valid": int(res.accepted),
             "n_parse": count_parses(res) if res.accepted else 0,
             "pattern": "", "pred_type": "", "segments": {}, "diag": "", "tree": None}
        if res.accepted:
            tree = reconstruct_tree(res, cnf)
            pat = identify_pattern(tree)
            p.update(pattern=pat["pattern"], pred_type=pat["predicate_type"], segments=pat["segments"],
                     pred_structure=pat["predicate_structure"], tree=tree)
        else:
            p["diag"] = " | ".join(diagnose(res, cnf))
            p["oov"] = ", ".join(unknown_tokens(toks, cnf))
        preds.append(p)
    return preds


def confusion(preds):
    tp = sum(1 for p in preds if p["gold_valid"] and p["pred_valid"])
    fp = sum(1 for p in preds if not p["gold_valid"] and p["pred_valid"])
    tn = sum(1 for p in preds if not p["gold_valid"] and not p["pred_valid"])
    fn = sum(1 for p in preds if p["gold_valid"] and not p["pred_valid"])
    n = tp + fp + tn + fn

    def div(a, b):
        return a / b if b else 0.0
    prec, rec = div(tp, tp + fp), div(tp, tp + fn)
    return {"TP": tp, "FP": fp, "TN": tn, "FN": fn, "N": n,
            "accuracy": div(tp + tn, n), "precision": prec, "recall": rec,
            "f1": div(2 * prec * rec, prec + rec) if (prec + rec) else 0.0}


def pattern_accuracy(rows, preds):
    tp = [(r, p) for r, p in zip(rows, preds) if p["gold_valid"] and p["pred_valid"]]
    pat_ok = sum(1 for r, p in tp if p["pattern"] == r["gold_pola"])
    typ_ok = sum(1 for r, p in tp if p["pred_type"] == r["tipe_predikat_target"])
    both = sum(1 for r, p in tp if p["pattern"] == r["gold_pola"] and p["pred_type"] == r["tipe_predikat_target"])
    wrong = [(r["id"], r["gold_pola"], p["pattern"]) for r, p in tp if p["pattern"] != r["gold_pola"]]
    return {"n_tp": len(tp), "pattern_ok": pat_ok, "type_ok": typ_ok, "both_ok": both, "wrong": wrong}


def tree_check(rows, preds):
    """Bandingkan pohon dengan anotasi manual: daun = token, span fungsi (teks per fungsi), kategori P."""
    out = []
    for r, p in zip(rows, preds):
        if not (p["gold_valid"] and p["pred_valid"]):
            continue
        toks = tokenize(r["kalimat_bali"])
        gold = parse_gold_seg(r["gold_segmentasi"])
        leaf_ok = leaves(p["tree"]) == toks
        pred_seg = {k: normalize(v) for k, v in p["segments"].items()}
        span_ok = pred_seg == gold
        cat_ok = p["pred_type"] == r["tipe_predikat_target"]
        out.append({"id": r["id"], "leaf_ok": leaf_ok, "span_ok": span_ok, "cat_ok": cat_ok,
                    "ok": leaf_ok and span_ok and cat_ok,
                    "pred_seg": " | ".join(f"{k}={v}" for k, v in p["segments"].items()),
                    "gold_seg": r["gold_segmentasi"]})
    return out


def env_info():
    cpu = ""
    try:
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return {"python": platform.python_version(), "os": platform.platform(), "cpu": cpu or platform.processor(),
            "cores": __import__("os").cpu_count()}


def timing(rows, cnf, repeats=200, warmup=20):
    per_sentence = []
    gc_was = gc.isenabled()
    gc.disable()
    try:
        for r in rows:
            toks = tokenize(r["kalimat_bali"])
            for _ in range(warmup):
                cyk_parse(toks, cnf)
            ts = []
            for _ in range(repeats):
                t0 = time.perf_counter_ns()
                cyk_parse(toks, cnf)
                ts.append((time.perf_counter_ns() - t0) / 1e6)
            per_sentence.append({"id": r.get("id", ""), "n": len(toks), "ms": ts})
    finally:
        if gc_was:
            gc.enable()
    by_len: dict = {}
    for s in per_sentence:
        by_len.setdefault(s["n"], []).append(s)
    summary = []
    for n in sorted(by_len):
        allms = [x for s in by_len[n] for x in s["ms"]]
        summary.append({"n": n, "sentences": len(by_len[n]), "runs": len(allms),
                        "mean_ms": statistics.fmean(allms), "median_ms": statistics.median(allms),
                        "min_ms": min(allms), "max_ms": max(allms)})
    return summary, per_sentence


def compare_grammars(rows):
    out = []
    specs = [("Individu 001", "grammars/individu_2508561001.cfg", "2508561001"),
             ("Individu 004", "grammars/individu_2508561004.cfg", "2508561004"),
             ("Individu 015", "grammars/individu_2508561015.cfg", "2508561015")]
    for name, cfg, nim in specs:
        g = load_grammar(ROOT / cfg, name=name)
        c = cnf_convert(g)
        preds = predict(rows, c)
        own = [(r, p) for r, p in zip(rows, preds) if r["asal"].startswith(nim)]
        oth = [(r, p) for r, p in zip(rows, preds) if not r["asal"].startswith(nim)]
        out.append({"name": name, "rules": len(g.rules), "cnf_rules": len(c.rules),
                    "conf": confusion(preds),
                    "conf_own": confusion([p for _, p in own]), "conf_other": confusion([p for _, p in oth]),
                    "errors": [(r["id"], r["kalimat_bali"], "FP" if p["pred_valid"] else "FN",
                                p.get("oov", "")) for r, p in zip(rows, preds)
                               if p["gold_valid"] != p["pred_valid"]]})
    g, c = load_v1()
    preds = predict(rows, c)
    out.append({"name": "Gabungan v1", "rules": len(g.rules), "cnf_rules": len(c.rules),
                "conf": confusion(preds), "conf_own": confusion(preds), "conf_other": confusion(preds), "errors": []})
    return out


def run_all(write=True):
    rows = load_dataset()
    g, cnf = load_v1()
    preds = predict(rows, cnf)
    conf = confusion(preds)
    pat = pattern_accuracy(rows, preds)
    trees = tree_check(rows, preds)
    tsum, tper = timing(rows, cnf)
    comp = compare_grammars(rows)
    pool = load_dataset(ROOT / "data" / "pool_90.csv")
    ppool = predict(pool, cnf)
    res = {"confusion": conf, "pattern": pat, "trees": {"n": len(trees), "ok": sum(t["ok"] for t in trees)},
           "timing": tsum, "env": env_info(), "grammar_comparison": comp,
           "pool90": confusion(ppool), "cnf_rules": len(cnf.rules), "cfg_rules": len(g.rules),
           "ambiguous": [p["id"] for p in preds if p["n_parse"] > 1]}
    if write:
        out = ROOT / "results"
        out.mkdir(exist_ok=True)
        with open(out / "predictions.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "kalimat", "n_token", "gold_valid", "pred_valid", "hasil", "n_parse", "pola_pred",
                        "tipe_P_pred", "segmentasi_pred", "diagnostik"])
            for p in preds:
                hasil = ("TP" if p["gold_valid"] and p["pred_valid"] else "TN" if not p["gold_valid"] and not p["pred_valid"]
                         else "FP" if p["pred_valid"] else "FN")
                w.writerow([p["id"], p["kalimat"], p["tokens"], p["gold_valid"], p["pred_valid"], hasil, p["n_parse"],
                            p["pattern"], p["pred_type"], " | ".join(f"{k}={v}" for k, v in p["segments"].items()),
                            p["diag"]])
        with open(out / "tree_check.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(trees[0].keys()))
            w.writeheader()
            w.writerows(trees)
        with open(out / "timing_raw.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "n_token", "run", "ms"])
            for s in tper:
                for i, v in enumerate(s["ms"]):
                    w.writerow([s["id"], s["n"], i, f"{v:.5f}"])
        with open(out / "metrics.json", "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2, default=str)
    return res, rows, preds, trees, tper


if __name__ == "__main__":
    res, *_ = run_all()
    print(json.dumps({k: res[k] for k in ("confusion", "pattern", "trees", "pool90", "env")}, ensure_ascii=False, indent=2, default=str))
    for r in res["timing"]:
        print(r)
    for c in res["grammar_comparison"]:
        print(c["name"], c["rules"], c["cnf_rules"], c["conf"]["TP"], c["conf"]["FP"], c["conf"]["TN"], c["conf"]["FN"])
