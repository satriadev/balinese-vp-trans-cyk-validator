"""Hasilkan gambar laporan: parse tree, arsitektur modul, grafik waktu proses -> docs/figures/."""
import json
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tbo_vptrans.evaluate import load_v1  # noqa: E402
from tbo_vptrans.cyk import cyk_parse  # noqa: E402
from tbo_vptrans.tokenizer import tokenize  # noqa: E402
from tbo_vptrans.tree import reconstruct_tree, render_tree  # noqa: E402

FIG = ROOT / "docs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)


def trees():
    _, cnf = load_v1()
    for name, s in [("tree_spo", "Cerik-cerike suba ngumbah baju."),
                    ("tree_spoket", "I bapa biasane memula jagung di abian."),
                    ("tree_fullname", "Ni Made Sari ngadol sayur ring pasar.")]:
        res = cyk_parse(tokenize(s), cnf)
        render_tree(reconstruct_tree(res, cnf), str(FIG / f"{name}.png"))
        print(name, "ok")


def arch():
    dot = r'''
digraph G { rankdir=TB; nodesep=0.35; ranksep=0.45; newrank=true;
 node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, fillcolor="#DCE9F7", color="#2F5D8C"];
 edge [color="#555555", arrowsize=0.7];
 in  [label="Kalimat Bali\n(teks)", fillcolor="#FFF4D6", color="#C9A227"];
 tok [label="tokenizer.py\nnormalisasi + token"];
 gr  [label="grammar.py\nCFG + leksikon\n(aturan ber-ID)"];
 cnf [label="cnf.py\ncnf_convert()\n+ jejak asal aturan"];
 cyk [label="cyk.py\ncyk_parse()\nchart + backpointer"];
 dec [label="K di sel (1,n)?", shape=diamond, fillcolor="#FFF4D6", color="#C9A227"];
 tr  [label="tree.py\nreconstruct_tree()\nrender_tree()", fillcolor="#DDF1E0", color="#3C8D4F"];
 pat [label="patterns.py\nidentify_pattern()", fillcolor="#DDF1E0", color="#3C8D4F"];
 inv [label="Output TIDAK VALID\n(diagnostik fakta)", fillcolor="#F9DCDC", color="#B04040"];
 ok  [label="Output VALID\npola + pohon", fillcolor="#DDF1E0", color="#3C8D4F"];
 ev  [label="evaluate.py\nmetrik, waktu,\npemeriksaan pohon", fillcolor="#EEEEEE", color="#888888"];
 ea  [label="earley.py\n(pembanding\nindependen)", fillcolor="#EEEEEE", color="#888888"];
 {rank=same; in; gr;} {rank=same; tok; cnf;} in -> tok -> cyk; gr -> cnf -> cyk; cyk -> dec;
 dec -> tr [label="ya"]; tr -> pat -> ok; dec -> inv [label="tidak"];
 ok -> ev [style=dashed]; inv -> ev [style=dashed]; gr -> ea [style=dashed, constraint=false]; ea -> ev [style=dashed];
}'''
    (FIG / "arch.dot").write_text(dot)
    subprocess.run(["dot", "-Tpng", "-Gdpi=170", str(FIG / "arch.dot"), "-o", str(FIG / "arch.png")], check=True)
    print("arch ok")


def timing():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    m = json.load(open(ROOT / "results" / "metrics.json"))
    t = [r for r in m["timing"]]
    xs = [r["n"] for r in t]
    fig, ax = plt.subplots(figsize=(6.2, 3.3))
    ax.plot(xs, [r["median_ms"] * 1000 for r in t], marker="o", label="median", color="#2F5D8C")
    ax.plot(xs, [r["mean_ms"] * 1000 for r in t], marker="s", ls="--", label="rata-rata", color="#C9A227")
    for r in t:
        ax.annotate(f"n={r['sentences']}", (r["n"], r["median_ms"] * 1000), textcoords="offset points",
                    xytext=(0, 7), ha="center", fontsize=8, color="#555")
    ax.set_xlabel("Panjang input (jumlah token)")
    ax.set_ylabel("Waktu cyk_parse (µs)")
    ax.set_xticks(xs)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "timing.png", dpi=170)
    print("timing ok")


if __name__ == "__main__":
    trees(); arch(); timing()
