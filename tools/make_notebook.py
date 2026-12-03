"""Bangun notebook Google Colab mandiri (menulis seluruh modul .py, data, dan tes lewat %%writefile)."""
import sys
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "Kasus2_Kelompok1_VP_Trans_Colab.ipynb"

nb = nbf.v4.new_notebook()
cells = []


def md(t):
    cells.append(nbf.v4.new_markdown_cell(t.strip("\n")))


def code(t):
    cells.append(nbf.v4.new_code_cell(t.strip("\n")))


def wf(path, label=None):
    text = (ROOT / path).read_text(encoding="utf-8").rstrip("\n")
    code(f"%%writefile {path}\n{text}")


md("""
# Kasus 2 — Validasi Kalimat Bahasa Bali berpredikat VP_Trans (CFG + CNF + CYK)
**Teori Bahasa dan Otomata · Kelompok 1 (VP_Trans)** — notebook Google Colab mandiri.

"Valid" berarti *dapat diturunkan dari CFG kelompok* (K ada pada sel rentang penuh tabel CYK), **bukan** penilaian keberterimaan Bahasa Bali secara umum.

**Cara pakai:** jalankan sel dari atas ke bawah (*Runtime → Run all*). Bagian 1 menulis modul `.py` terpisah
(`grammar.py`, `cnf.py`, `cyk.py`, `tree.py`, `patterns.py`, `evaluate.py`, ...) sehingga struktur modular tetap terjaga;
bagian 2–9 memakai modul tersebut. Tidak perlu mengunggah berkas apa pun.

| Bagian | Isi |
|---|---|
| 1 | Menulis kode modular, grammar, leksikon, dataset, dan tes |
| 2 | Pemeriksaan teknis (CNF valid, kesetaraan CFG–CNF, CYK manual, transitivitas) |
| 3 | Antarmuka: validasi satu kalimat (status, pola, pohon, tabel CYK) |
| 4 | Dua tabel CYK (valid dan invalid) |
| 5 | Evaluasi 50 kalimat: confusion matrix, metrik, pola, pohon |
| 6 | Waktu proses |
| 7 | Revisi grammar: grammar individu vs gabungan |
| 8 | Unduh hasil |
""")

md("## 1. Menulis proyek modular")
code("""
import os
if os.path.basename(os.getcwd()) != "proyek_vptrans":
    os.makedirs("proyek_vptrans", exist_ok=True)
    os.chdir("proyek_vptrans")
for d in ("tbo_vptrans", "tests", "data", "grammars", "results", "figures"):
    os.makedirs(d, exist_ok=True)
print("Direktori kerja:", os.getcwd())
""")

md("### 1.1 Modul Python (satu tanggung jawab per berkas)")
for f in ("__init__", "tokenizer", "grammar", "cnf", "cyk", "earley", "tree", "patterns", "evaluate", "main"):
    wf(f"tbo_vptrans/{f}.py")

md("### 1.2 Grammar, leksikon, dan dataset")
wf("data/grammar_v1.cfg")
wf("data/lexicon_v1.tsv")
wf("data/dataset_50.csv")
wf("data/pool_90.csv")
for n in ("2508561001", "2508561004", "2508561015"):
    wf(f"grammars/individu_{n}.cfg")

md("### 1.3 Pengujian teknis")
for f in ("checks", "test_all"):
    wf(f"tests/{f}.py")

code("""
import sys, importlib
sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.join(os.getcwd(), "tests"))
for m in [m for m in list(sys.modules) if m.startswith("tbo_vptrans") or m == "checks"]:
    del sys.modules[m]
import tbo_vptrans
print("Modul siap, versi", tbo_vptrans.__version__)
""")

md("""
## 2. Pemeriksaan teknis wajib
CNF valid (setiap produksi A→BC atau A→a), kesetaraan terbatas CFG asal vs CNF (dibandingkan dengan recognizer Earley independen),
CYK manual (satu valid, satu invalid), transitivitas (VP_Trans tanpa O ditolak), serta konsistensi pola–pohon.
""")
code("""
import checks, pandas as pd
hasil = checks.all_checks()
df = pd.DataFrame([{"ID": c["id"], "Masukan": c["masukan"], "Ekspektasi": c["ekspektasi"],
                    "Aktual": c["aktual"], "Status": "LULUS" if c["ok"] else "GAGAL"} for c in hasil])
pd.set_option("display.max_colwidth", 110)
display(df)
assert all(c["ok"] for c in hasil), "Ada pemeriksaan yang gagal"
print(f"{sum(c['ok'] for c in hasil)}/{len(hasil)} pemeriksaan lulus")
""")
code("!python -m unittest discover -s tests -v 2>&1 | tail -18")

md("""
## 3. Antarmuka: validasi satu kalimat
Fungsi `validasi(kalimat)` menampilkan status, pola S/P/O/Ket, tipe predikat, jumlah parse, serta (opsional) tabel CYK dan gambar pohon.
Untuk kalimat **tidak valid** hanya status dan diagnostik faktual yang ditampilkan — tanpa pola atau pohon karangan.
""")
code("""
from IPython.display import display, Image
import pandas as pd
from tbo_vptrans.evaluate import load_v1
from tbo_vptrans.tokenizer import tokenize
from tbo_vptrans.cyk import cyk_parse, chart_rows, count_parses, diagnose
from tbo_vptrans.tree import reconstruct_tree, render_tree, render_ascii
from tbo_vptrans.patterns import identify_pattern

G, CNF = load_v1()
print(f"Grammar v1: {len(G.rules)} aturan CFG -> {len(CNF.rules)} aturan CNF (audit pelanggaran: {len(CNF.audit())})")

def tabel_cyk(res):
    return pd.DataFrame([{"Span": f"({r['span'][0]},{r['span'][1]})", "Substring": r["substring"],
                          "Simbol pada sel": ", ".join(r["symbols"]) or "∅",
                          "Backpointer": "\\n".join(r["backpointers"]) or "—"}
                         for r in chart_rows(res, CNF, hide_aux=False)])

def validasi(kalimat, tabel=False, pohon=True, simpan_png=None):
    toks = tokenize(kalimat)
    res = cyk_parse(toks, CNF)
    print("Kalimat :", kalimat)
    print("Token   :", toks)
    if res.accepted:
        tree = reconstruct_tree(res, CNF)
        pat = identify_pattern(tree)
        print("Status  : VALID menurut grammar (K ada pada sel rentang penuh)")
        print(f"Pola    : {pat['pattern']}   | tipe predikat: {pat['predicate_type']} ({pat['predicate_structure']})")
        for f in pat["functions"]:
            print(f"   {f['function']:<3} token {f['span'][0]}-{f['span'][1]}: {f['text']}   [{f['phrase']}]")
        n = count_parses(res)
        print(f"Parse   : {n}" + ("  (AMBIGU: ditampilkan pohon pertama)" if n > 1 else ""))
        if pohon:
            png = simpan_png or "figures/pohon_terakhir.png"
            render_tree(tree, png, title=" ".join(toks))
            display(Image(png))
    else:
        print("Status  : TIDAK VALID menurut grammar (bukan klaim ketidakgramatikalan Bahasa Bali)")
        for m in diagnose(res, CNF):
            print("   -", m)
    if tabel:
        display(tabel_cyk(res))
    return res

_ = validasi("I bapa biasane memula jagung di abian.")
""")
code("""
_ = validasi("I Meme suba nyampat.")          # O hilang -> ditolak
_ = validasi("I jagung nyampat natah.")       # Det + nomina benda -> ditolak
_ = validasi("I Wayan suba teka.")            # token tak dikenal -> ditolak
""")
md("**Coba kalimat Anda sendiri** (kolom isian interaktif; tekan *Validasi*):")
code("""
import ipywidgets as w
from IPython.display import clear_output
box = w.Text(value="Ni Made Sari ngadol sayur ring pasar.", description="Kalimat:", layout=w.Layout(width="80%"))
cb_t = w.Checkbox(value=False, description="tampilkan tabel CYK")
btn = w.Button(description="Validasi", button_style="primary")
out = w.Output()
def klik(_):
    with out:
        clear_output(wait=True)
        validasi(box.value, tabel=cb_t.value)
btn.on_click(klik)
display(box, cb_t, btn, out)
""")

md("""
## 4. Dua tabel CYK (valid dan invalid)
Indeks token 1..n; kolom backpointer menunjukkan pasangan sel anak dan jejak aturan CFG asal (mis. `R03∘R15` = S → NP, NP → Det Noun_Orang).
`X1` adalah simbol bantu hasil binarisasi CNF.
""")
code("""
pd.set_option("display.max_colwidth", 200)
print("=== VALID: I Meme meli bé. ===")
display(tabel_cyk(cyk_parse(tokenize("I Meme meli bé."), CNF)))
print("=== INVALID: I Meme suba nyampat. ===")
display(tabel_cyk(cyk_parse(tokenize("I Meme suba nyampat."), CNF)))
""")
code("""
render_tree(reconstruct_tree(cyk_parse(tokenize("Cerik-cerike suba ngumbah baju."), CNF), CNF), "figures/tree_spo.png",
            title="S–P–O: Cerik-cerike suba ngumbah baju.")
render_tree(reconstruct_tree(cyk_parse(tokenize("I bapa biasane memula jagung di abian."), CNF), CNF), "figures/tree_spoket.png",
            title="S–P–O–Ket: I bapa biasane memula jagung di abian.")
display(Image("figures/tree_spo.png")); display(Image("figures/tree_spoket.png"))
""")

md("""
## 5. Evaluasi 50 kalimat (25 positif + 25 negatif)
> **Catatan kejujuran:** grammar v1 disusun memakai kalimat yang sama, sehingga evaluasi ini bersifat **in-sample**.
> Nilai sempurna tidak boleh dibaca sebagai kemampuan generalisasi (lihat bagian 7).
""")
code("""
from tbo_vptrans import evaluate as ev
res, rows, preds, trees, tper = ev.run_all(write=True)
c = res["confusion"]
print(pd.DataFrame([[f"TP = {c['TP']}", f"FN = {c['FN']}"], [f"FP = {c['FP']}", f"TN = {c['TN']}"]],
                   index=["Gold valid (1)", "Gold invalid (0)"], columns=["Prediksi valid (1)", "Prediksi invalid (0)"]).to_string())
print()
print(f"Accuracy  = ({c['TP']}+{c['TN']})/{c['N']} = {c['accuracy']:.4f}")
print(f"Precision = {c['TP']}/({c['TP']}+{c['FP']}) = {c['precision']:.4f}")
print(f"Recall    = {c['TP']}/({c['TP']}+{c['FN']}) = {c['recall']:.4f}")
print(f"F1        = {c['f1']:.4f}")
pa = res["pattern"]
print(f"\\nPola benar: {pa['pattern_ok']}/{pa['n_tp']} | tipe predikat benar: {pa['type_ok']}/{pa['n_tp']}")
print(f"Pohon sesuai anotasi manual: {res['trees']['ok']}/{res['trees']['n']}")
print("Kalimat ambigu (>1 parse):", res["ambiguous"] or "tidak ada")
""")
code("""
tabel = pd.DataFrame([{"ID": p["id"], "Kalimat": p["kalimat"], "Gold": p["gold_valid"], "Pred": p["pred_valid"],
                       "Pola": p["pattern"] or "—", "Parse": p["n_parse"]} for p in preds])
display(tabel)
salah = tabel[tabel["Gold"] != tabel["Pred"]]
print("Kalimat salah klasifikasi:", "tidak ada" if salah.empty else "")
display(salah)
""")
code("""
cek = pd.DataFrame(trees)
display(cek[["id", "leaf_ok", "span_ok", "cat_ok", "ok", "pred_seg", "gold_seg"]])
""")

md("""
## 6. Waktu proses CYK
`cyk_parse` dipanggil 200 kali per kalimat (setelah 20 kali pemanasan); tokenisasi dan konversi CNF tidak diukur.
Angka bergantung pada mesin Colab yang Anda dapat, sehingga **tidak identik** dengan angka di laporan (yang diukur di lingkungan lain).
Data ini tidak membuktikan O(n³·|G|); rentang n kecil dan sampel per panjang terbatas.
""")
code("""
import matplotlib.pyplot as plt, platform
tm = pd.DataFrame(res["timing"])[["n", "sentences", "runs", "mean_ms", "median_ms", "min_ms", "max_ms"]]
display(tm.round(4))
print("Lingkungan:", res["env"])
fig, ax = plt.subplots(figsize=(6, 3.2))
ax.plot(tm["n"], tm["median_ms"] * 1000, "o-", label="median")
ax.plot(tm["n"], tm["mean_ms"] * 1000, "s--", label="rata-rata")
ax.set_xlabel("Panjang input (token)"); ax.set_ylabel("Waktu cyk_parse (µs)"); ax.grid(alpha=.3); ax.legend()
plt.tight_layout(); plt.show()
""")

md("""
## 7. Revisi grammar: grammar individu (v0) vs gabungan (v1)
Ketiga CFG individu dijalankan apa adanya pada 50 kalimat dan dipisah antara kalimat milik sendiri dan kalimat anggota lain.
""")
code("""
rows_cmp = []
for cmpr in res["grammar_comparison"]:
    k, co, ct = cmpr["conf"], cmpr["conf_own"], cmpr["conf_other"]
    rows_cmp.append({"Grammar": cmpr["name"], "CFG": cmpr["rules"], "CNF": cmpr["cnf_rules"],
                     "TP": k["TP"], "FP": k["FP"], "TN": k["TN"], "FN": k["FN"],
                     "Benar pada kalimat sendiri": f"{co['TP']+co['TN']}/{co['N']}",
                     "Benar pada kalimat anggota lain": f"{ct['TP']+ct['TN']}/{ct['N']}"})
display(pd.DataFrame(rows_cmp))
print("Kesalahan grammar individu (jenis, token di luar leksikon):")
for cmpr in res["grammar_comparison"][:3]:
    print(cmpr["name"], "->", [(i, t, e, o) for i, t, e, o in cmpr["errors"]][:4], "...")
""")

md("## 8. Unduh hasil (opsional)")
code("""
import shutil
shutil.make_archive("hasil_vptrans", "zip", ".", "results")
try:
    from google.colab import files
    files.download("hasil_vptrans.zip")
except ImportError:
    print("Bukan di Colab; berkas hasil ada di folder results/ dan hasil_vptrans.zip")
""")

md("""
---
**Cakupan dan batasan.** Didukung: S–P–O dan S–P–O–Ket (Ket = PP atau keterangan waktu, di akhir); P = Verb_Trans atau Adv + Verb_Trans.
Tidak didukung: Pel, inversi P–S, Ket di awal/tengah, dua Ket, koordinasi, pasif, afiksasi, predikat bukan VP_Trans, pemeriksaan semantik.
Seluruh label dataset adalah konstruksi mahasiswa dan belum divalidasi penutur kompeten.
""")

nb["cells"] = cells
nb["metadata"] = {"colab": {"provenance": [], "name": OUT.name},
                  "kernelspec": {"display_name": "Python 3", "name": "python3"},
                  "language_info": {"name": "python"}}
nbf.write(nb, OUT)
print("ditulis:", OUT, len(cells), "sel")
