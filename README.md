# Validator Kalimat Bahasa Bali berpredikat VP_Trans (CFG + CNF + CYK)

Tugas Kasus 2 — Teori Bahasa dan Otomata. **Kelompok 1: Validasi VP_Trans** (pola minimum S–P–O, perluasan S–P–O–Ket).

"Valid" di sini berarti *dapat diturunkan dari CFG kelompok* (K ada pada sel rentang penuh tabel CYK),
**bukan** penilaian keberterimaan Bahasa Bali secara umum. Kalimat yang ditolak dapat disebabkan
keterbatasan aturan atau leksikon.

## Persyaratan
* Python 3.10+ (diuji pada 3.12.3). Inti validator hanya memakai pustaka standar.
* Opsional: `pip install -r requirements.txt` (matplotlib untuk gambar pohon, openpyxl untuk xlsx).

## Cara menjalankan
```bash
# 1. validasi satu kalimat (status, pola, pohon teks, tabel CYK, gambar pohon)
python -m tbo_vptrans.main "I bapa biasane memula jagung di abian." --chart --tree --png pohon.png
# 2. mode interaktif
python -m tbo_vptrans.main
# 3. evaluasi 50 kalimat + berkas mentah ke results/ (predictions.csv, metrics.json, tree_check.csv, timing_raw.csv)
python -m tbo_vptrans.main --eval
# 4. unit test & pemeriksaan teknis (CNF valid, kesetaraan CFG-CNF, CYK manual, transitivitas, pola-pohon)
python tests/checks.py
python -m unittest discover -s tests -v
# 5. (opsional) bangun ulang dataset / leksikon / gambar dari berkas anggota
python tools/import_individual.py <folder xlsx>; python tools/build_lexicon.py
python tools/build_dataset.py <folder xlsx>;     python tools/make_figures.py
```

## Struktur
| Berkas | Tanggung jawab |
|---|---|
| `tbo_vptrans/tokenizer.py` | normalisasi & tokenisasi (aturan terdokumentasi) |
| `tbo_vptrans/grammar.py` | memuat/validasi CFG (`data/grammar_v1.cfg`) dan leksikon (`data/lexicon_v1.tsv`), aturan ber-ID |
| `tbo_vptrans/cnf.py` | `cnf_convert(grammar)` → CNF + jejak asal tiap aturan (START, DEL, TERM, BIN, UNIT, PRUNE) |
| `tbo_vptrans/cyk.py` | `cyk_parse(tokens, cnf)` → accepted, chart, backpointer; `count_parses`, `chart_rows` |
| `tbo_vptrans/tree.py` | `reconstruct_tree`, `render_tree`: pohon dari backpointer, dipetakan ke label CFG asli |
| `tbo_vptrans/patterns.py` | `identify_pattern(tree)`: pola S/P/O/Ket, tipe predikat, rentang token (dari struktur pohon) |
| `tbo_vptrans/earley.py` | recognizer Earley pada CFG asli — **hanya pembanding independen** untuk pengujian |
| `tbo_vptrans/evaluate.py` | metrik, akurasi pola, pemeriksaan pohon, waktu proses, perbandingan grammar |
| `tbo_vptrans/main.py` | antarmuka CLI |
| `tests/` | `checks.py` (pemeriksaan wajib), `test_all.py` (unittest) |
| `data/` | grammar, leksikon, `dataset_50.csv/.xlsx`, `pool_90.csv` |
| `grammars/` | CFG individu tiga anggota (apa adanya) — grammar pembanding |
| `results/` | keluaran mentah eksperimen, `cnf_rules.txt` |

## Cakupan dan batasan (ringkas)
* Didukung: S–P–O dan S–P–O–Ket; P = Verb_Trans atau Adv + Verb_Trans; Ket = PP (di/ka/uli/ajak/ring + NP) atau
  keterangan waktu (jani/tuni/mani) hanya di akhir; NP dengan Det, nama (termasuk nama lengkap), pronomina,
  Adj, Dem, numeralia (+ klasifikator).
* Tidak didukung: Pel, P–S (inversi), Ket di awal/tengah, dua Ket, koordinasi, pasif, afiksasi/morfologi,
  predikat bukan VP_Trans, pemeriksaan semantik/tingkat tutur.
* Seluruh evaluasi pada dataset 50 kalimat bersifat **in-sample** (grammar disusun memakai kalimat yang sama).
* Label dataset adalah konstruksi mahasiswa dan belum divalidasi penutur kompeten.
