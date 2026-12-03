"""Pemeriksaan teknis wajib (deskripsi tugas butir 9). Dipakai oleh unittest dan oleh laporan.

Setiap check mengembalikan dict: id, masukan, ekspektasi, aktual, ok.
"""
from __future__ import annotations
import csv
import itertools
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tbo_vptrans.grammar import load_grammar, parse_grammar_text, term_text  # noqa: E402
from tbo_vptrans.cnf import cnf_convert  # noqa: E402
from tbo_vptrans.cyk import cyk_parse  # noqa: E402
from tbo_vptrans.earley import earley_recognize  # noqa: E402
from tbo_vptrans.tokenizer import tokenize  # noqa: E402
from tbo_vptrans.tree import reconstruct_tree, iter_trees, leaves, to_bracket  # noqa: E402
from tbo_vptrans.patterns import identify_pattern  # noqa: E402

G_EPS = "S -> A B C\nA -> 'a' | ε\nB -> 'b' B | 'b'\nC -> D\nD -> 'c' | ε\n"
G_START = "S -> 'a' S 'b' | 'a' 'b'\n"
G_UNIT = "S -> A X | B\nA -> B | 'a'\nB -> 'b' | 'b' A\nX -> 'x'\n"
G_SVO = ("S -> NP VP\nVP -> V NP\nNP -> Det N\nDet -> 'the'\nN -> 'cat' | 'dog'\nV -> 'sees'\n")


def v1():
    g = load_grammar(ROOT / "data" / "grammar_v1.cfg", ROOT / "data" / "lexicon_v1.tsv", name="v1")
    return g, cnf_convert(g)


def dataset():
    with open(ROOT / "data" / "dataset_50.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pool():
    with open(ROOT / "data" / "pool_90.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _rec(id_, masukan, eks, akt, ok):
    return {"id": id_, "masukan": masukan, "ekspektasi": eks, "aktual": akt, "ok": bool(ok)}


def _exhaustive_equiv(text, alphabet, maxlen):
    g = parse_grammar_text(text, start="S")
    c = cnf_convert(g)
    n = bad = acc = 0
    for L in range(1, maxlen + 1):
        for toks in itertools.product(alphabet, repeat=L):
            n += 1
            a = cyk_parse(list(toks), c).accepted
            b = earley_recognize(g, list(toks))
            acc += a
            if a != b:
                bad += 1
    return g, c, n, acc, bad


# ------------------------------------------------------------------ CNF
def check_cnf_mini():
    out = []
    for name, text, alpha in (("G_ε (ε + unit)", G_EPS, "abc"), ("G_start (S di RHS + RHS campuran)", G_START, "ab"),
                              ("G_unit (rantai unit)", G_UNIT, "abx")):
        g = parse_grammar_text(text, start="S")
        c = cnf_convert(g)
        bad = c.audit()
        out.append((name, len(g.rules), len(c.rules), bad))
    ok = all(not b for *_, b in out)
    akt = "; ".join(f"{n}: {a}→{b} aturan, pelanggaran={len(v)}" for n, a, b, v in out)
    return _rec("CNF-01", "tiga grammar mini (ε, S di RHS/RHS campuran, rantai unit)",
                "Semua produksi A→BC atau A→a", akt, ok)


def check_cnf_v1():
    g, c = v1()
    bad = c.audit()
    return _rec("CNF-02", f"grammar v1 ({len(g.rules)} aturan)", "Semua produksi A→BC atau A→a",
                f"{len(c.rules)} aturan CNF; pelanggaran = {len(bad)}", not bad)


def check_equiv_mini():
    res = []
    for name, text, alpha, ml in (("G_ε", G_EPS, "abc", 6), ("G_start", G_START, "ab", 8), ("G_unit", G_UNIT, "abx", 6)):
        _, _, n, acc, bad = _exhaustive_equiv(text, alpha, ml)
        res.append((name, n, acc, bad))
    ok = all(b == 0 for *_, b in res)
    akt = "; ".join(f"{n}: {t} string diuji ({a} diterima), selisih={b}" for n, t, a, b in res)
    return _rec("EQV-01", "semua string nonkosong alfabet mini (panjang ≤ 6–8)",
                "Keputusan CFG asli (Earley) = CNF+CYK", akt, ok)


def mutate_corpus(seed=7, per_sentence=40):
    rnd = random.Random(seed)
    g, c = v1()
    vocab = sorted(g.terminals)
    base = [tokenize(r["kalimat_bali"]) for r in pool()]
    out = set()
    for toks in base:
        out.add(tuple(toks))
        for _ in range(per_sentence):
            t = list(toks)
            op = rnd.choice(["del", "swap", "sub", "ins"])
            if op == "del" and len(t) > 1:
                del t[rnd.randrange(len(t))]
            elif op == "swap" and len(t) > 1:
                i = rnd.randrange(len(t) - 1)
                t[i], t[i + 1] = t[i + 1], t[i]
            elif op == "sub":
                t[rnd.randrange(len(t))] = rnd.choice(vocab)
            elif op == "ins":
                t.insert(rnd.randrange(len(t) + 1), rnd.choice(vocab))
            if t:
                out.add(tuple(t))
    return [list(t) for t in sorted(out)]


def check_equiv_v1():
    g, c = v1()
    corpus = mutate_corpus()
    bad = acc = 0
    for t in corpus:
        a = cyk_parse(t, c).accepted
        b = earley_recognize(g, t)
        acc += a
        bad += a != b
    return _rec("EQV-02", f"{len(corpus)} string unik: 90 kalimat anggota + mutasi (hapus/tukar/ganti/sisip token)",
                "Keputusan CFG asli (Earley) = CNF+CYK", f"{acc} diterima, selisih keputusan = {bad}", bad == 0)


# ------------------------------------------------------------------ CYK manual
def check_cyk_manual():
    g = parse_grammar_text(G_SVO, start="S")
    c = cnf_convert(g)
    exp = {(0, 0): {"Det"}, (1, 1): {"N"}, (2, 2): {"V"}, (3, 3): {"Det"}, (4, 4): {"N"},
           (0, 1): {"NP"}, (1, 2): set(), (2, 3): set(), (3, 4): {"NP"},
           (0, 2): set(), (1, 3): set(), (2, 4): {"VP"}, (0, 3): set(), (1, 4): set(), (0, 4): {"S"}}
    toks = "the cat sees the dog".split()
    r = cyk_parse(toks, c)
    mism = [k for k, v in exp.items() if set(r.cell(*k)) != v]
    r2 = cyk_parse("the cat the dog sees".split(), c)
    return [
        _rec("CYK-M1", "grammar mini S→NP VP; VP→V NP; NP→Det N; 'the cat sees the dog'",
             "15 sel sama dengan tabel hitung-tangan; S di sel (1,5)",
             f"selisih sel = {len(mism)}; S di sel penuh = {c.start in r.full_cell()}",
             not mism and r.accepted),
        _rec("CYK-M2", "'the cat the dog sees'", "S tidak ada di sel penuh",
             f"isi sel penuh = {sorted(r2.full_cell())}", not r2.accepted),
    ]


def check_cyk_v1():
    g, c = v1()
    a = cyk_parse(tokenize("I Meme meli bé."), c)
    b = cyk_parse(tokenize("I Meme suba nyampat."), c)
    return [
        _rec("CYK-01", "I Meme meli bé. (4 token, valid)", "K pada sel (1,4)",
             f"K ∈ sel (1,4): {'K' in a.full_cell()}", a.accepted),
        _rec("CYK-02", "I Meme suba nyampat. (4 token, O hilang)", "K tidak pada sel (1,4)",
             f"isi sel (1,4): {sorted(b.full_cell())}", not b.accepted),
    ]


def check_independent_cells():
    """Isi sel chart CYK = derivabilitas menurut Earley dari tiap nonterminal (verifikasi independen)."""
    g, c = v1()
    lhs = {r.lhs for r in c.rules if r.lhs not in c.aux_symbols}
    cells = bad = 0
    for r in dataset():
        toks = tokenize(r["kalimat_bali"])
        res = cyk_parse(toks, c)
        for i in range(len(toks)):
            for j in range(i, len(toks)):
                present = set(res.cell(i, j))
                for A in lhs:
                    cells += 1
                    if (A in present) != earley_recognize(g, toks[i:j + 1], symbol=A):
                        bad += 1
    return _rec("CYK-03", "seluruh sel × nonterminal pada 50 kalimat uji", "Isi sel CYK = hasil Earley dari simbol tsb",
                f"{cells} pasangan (sel, simbol) diperiksa; selisih = {bad}", bad == 0)


# ------------------------------------------------------------------ transitivitas, pola, pohon
def check_transitivity():
    g, c = v1()
    no_o = ["I Meme suba nyampat", "I bapa biasane memula", "Wayan meli", "Tiang maca di bale",
            "Ni Luh ngae di pasar"]
    with_o = ["I Meme suba nyampat natah", "I bapa biasane memula jagung", "Wayan meli bé", "Tiang maca buku di bale",
              "Ni Luh ngae jaja di pasar"]
    rej = [not cyk_parse(tokenize(s), c).accepted for s in no_o]
    acc = [cyk_parse(tokenize(s), c).accepted for s in with_o]
    no_rule = not any(r.lhs == "K" and tuple(r.rhs[:2]) == ("S", "P") and "O" not in r.rhs for r in g.rules)
    return [
        _rec("TRN-01", "5 kalimat VP_Trans tanpa O vs 5 pasangannya dengan O",
             "tanpa O ditolak; dengan O diterima", f"ditolak {sum(rej)}/5; diterima {sum(acc)}/5",
             all(rej) and all(acc)),
        _rec("TRN-02", "daftar aturan K pada grammar v1", "tidak ada K → S P atau K → S P Ket",
             f"aturan K: {[str(r) for r in g.by_lhs['K']]}", no_rule),
    ]


def check_pattern_tree():
    g, c = v1()
    ds = dataset()
    ok_valid = ok_invalid = n_valid = n_invalid = 0
    for r in ds:
        toks = tokenize(r["kalimat_bali"])
        res = cyk_parse(toks, c)
        t = reconstruct_tree(res, c)
        if res.accepted:
            n_valid += 1
            pat = identify_pattern(t)
            sp = [f["span"] for f in pat["functions"]]
            contiguous = sp[0][0] == 1 and sp[-1][1] == len(toks) and all(
                sp[k][1] + 1 == sp[k + 1][0] for k in range(len(sp) - 1))
            ok_valid += (leaves(t) == toks and contiguous and pat["pattern"] == "–".join(pat["sequence"]))
        else:
            n_invalid += 1
            ok_invalid += (t is None and list(iter_trees(res, c)) == [])
    return _rec("PTR-01", "50 kalimat uji", "valid → daun pohon = token, span fungsi S/P/O/Ket berurutan dan menutup seluruh kalimat; invalid → tanpa pohon",
                f"valid konsisten {ok_valid}/{n_valid}; invalid tanpa pohon {ok_invalid}/{n_invalid}",
                ok_valid == n_valid and ok_invalid == n_invalid)


def check_tree_mini():
    g = parse_grammar_text(G_START, start="S")
    c = cnf_convert(g)
    t = reconstruct_tree(cyk_parse(list("aabb"), c), c)
    g2 = parse_grammar_text(G_EPS, start="S")
    c2 = cnf_convert(g2)
    t2 = reconstruct_tree(cyk_parse(list("bb"), c2), c2)
    ok1 = to_bracket(t) == "[S a [S a b] b]"
    ok2 = to_bracket(t2) == "[S [A ε] [B b [B b]] [C ε]]"
    return _rec("TRE-01", "pohon 'aabb' (G_start) dan 'bb' (G_ε) dipetakan ke grammar asli",
                "[S a [S a b] b] dan [S [A ε] [B b [B b]] [C ε]] (simbol nullable dikembalikan sebagai node ε)",
                f"{to_bracket(t)} dan {to_bracket(t2)}", ok1 and ok2)


def check_tokenizer():
    got = tokenize("Di peken,  I Meme meli bé.")
    exp = ["di", "peken", "i", "meme", "meli", "bé"]
    got2 = tokenize("Cerik-cerike suba ngumbah baju!")
    return _rec("TOK-01", "'Di peken,  I Meme meli bé.' dan 'Cerik-cerike suba ngumbah baju!'",
                "huruf kecil, tanda baca dibuang, tanda hubung dipertahankan",
                f"{got}; {got2}", got == exp and got2[0] == "cerik-cerike")


def all_checks():
    out = [check_cnf_mini(), check_cnf_v1(), check_equiv_mini(), check_equiv_v1()]
    out += check_cyk_manual() + check_cyk_v1()
    out += [check_independent_cells()]
    out += check_transitivity()
    out += [check_pattern_tree(), check_tree_mini(), check_tokenizer()]
    return out


if __name__ == "__main__":
    allok = True
    for r in all_checks():
        print(("LULUS " if r["ok"] else "GAGAL "), r["id"], "|", r["aktual"])
        allok &= r["ok"]
    sys.exit(0 if allok else 1)
