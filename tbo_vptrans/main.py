"""Antarmuka CLI validator VP_Trans.

Contoh:
  python -m tbo_vptrans.main "I bapa biasane memula jagung di abian."
  python -m tbo_vptrans.main "I Meme meli bé" --chart --tree --png pohon.png
  python -m tbo_vptrans.main                 # mode interaktif (ketik 'q' untuk keluar)
  python -m tbo_vptrans.main --eval          # evaluasi 50 kalimat + tulis results/
"""
from __future__ import annotations
import argparse

from .cyk import cyk_parse, chart_rows, count_parses, diagnose
from .evaluate import load_v1, run_all
from .patterns import identify_pattern
from .tokenizer import tokenize
from .tree import reconstruct_tree, render_ascii, render_tree, to_bracket


def validate(text, cnf, show_chart=False, show_tree=False, png=None):
    toks = tokenize(text)
    res = cyk_parse(toks, cnf)
    print(f"Token ({len(toks)}): {toks}")
    if res.accepted:
        tree = reconstruct_tree(res, cnf)
        pat = identify_pattern(tree)
        print("Status    : VALID menurut grammar (K ada pada sel rentang penuh)")
        print(f"Pola      : {pat['pattern']}   | tipe predikat: {pat['predicate_type']} ({pat['predicate_structure']})")
        for f in pat["functions"]:
            print(f"  {f['function']:<3} token {f['span'][0]}-{f['span'][1]}: {f['text']}  [{f['phrase']}]")
        n = count_parses(res)
        print(f"Jumlah parse: {n}" + ("  (AMBIGU: ditampilkan pohon pertama)" if n > 1 else ""))
        if show_tree:
            print(render_ascii(tree))
            print(to_bracket(tree))
        if png:
            render_tree(tree, png, title=" ".join(toks))
            print("Gambar pohon:", png)
    else:
        print("Status    : TIDAK VALID menurut grammar (bukan klaim ketidakgramatikalan Bahasa Bali)")
        for m in diagnose(res, cnf):
            print("  -", m)
    if show_chart:
        print("\nTabel CYK (indeks token 1-based):")
        for r in chart_rows(res, cnf):
            print(f"  ({r['span'][0]},{r['span'][1]}) {r['substring']!r:<40} {{{', '.join(r['symbols'])}}}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validator kalimat Bahasa Bali berpredikat VP_Trans (CFG+CNF+CYK)")
    ap.add_argument("kalimat", nargs="?")
    ap.add_argument("--chart", action="store_true", help="tampilkan tabel CYK")
    ap.add_argument("--tree", action="store_true", help="tampilkan pohon (teks)")
    ap.add_argument("--png", help="simpan gambar parse tree ke berkas PNG")
    ap.add_argument("--eval", action="store_true", help="jalankan evaluasi dataset 50 kalimat")
    a = ap.parse_args(argv)
    if a.eval:
        res, *_ = run_all()
        c = res["confusion"]
        print(f"TP={c['TP']} FP={c['FP']} TN={c['TN']} FN={c['FN']}  acc={c['accuracy']:.3f} "
              f"P={c['precision']:.3f} R={c['recall']:.3f} F1={c['f1']:.3f}  (berkas mentah di results/)")
        return
    _, cnf = load_v1()
    if a.kalimat:
        validate(a.kalimat, cnf, a.chart, a.tree, a.png)
        return
    while True:
        s = input("kalimat> ").strip()
        if s.lower() in ("q", "quit", "exit"):
            break
        if s:
            validate(s, cnf, a.chart, a.tree, a.png)


if __name__ == "__main__":
    main()
