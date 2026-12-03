"""Susun dataset uji final (25 positif + 25 negatif) dari tiga dataset individu anggota.

Kebijakan seleksi (didokumentasikan di laporan Bab V):
  * komposisi wajib deskripsi tugas: positif 10 minimum / 10 perluasan / 5 variasi;
    negatif 10 struktur / 10 frasa-kelas kata / 5 batas & kasus sulit;
  * satu kalimat tidak boleh muncul dua kali; kalimat yang hanya berbeda satu kata pada
    templat yang sama dipilih salah satu saja;
  * kontribusi ketiga anggota diseimbangkan (9/8/8 kalimat positif dan 9/8/8 negatif);
  * teks Bali, terjemahan, analisis fungsi dan alasan label disalin dari berkas anggota
    (tidak diubah); hanya format segmentasi diseragamkan.
Keluaran: data/dataset_50.csv (+ data/dataset_50.xlsx), data/pool_90.csv (seluruh 90 kalimat).
"""
import csv
import re
import sys
from pathlib import Path

import openpyxl

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/mnt/user-data/uploads")
ROOT = Path(__file__).resolve().parent.parent
NIMS = {"001": "2508561001", "004": "2508561004", "015": "2508561015"}

# (kode anggota, id asal)
POS_MIN = [("001", "K1-P01"), ("001", "K1-P03"), ("001", "K1-P04"),
           ("004", "P02"), ("004", "P03"), ("004", "P05"),
           ("015", "P01"), ("015", "P02"), ("015", "P03"), ("015", "P05")]
POS_EXT = [("001", "K1-P06"), ("001", "K1-P09"), ("001", "K1-P10"),
           ("004", "P06"), ("004", "P08"), ("004", "P09"), ("004", "P10"),
           ("015", "P07"), ("015", "P09"), ("015", "P10")]
POS_VAR = [("001", "K1-P12"), ("001", "K1-P14"), ("001", "K1-P15"),
           ("004", "P15"), ("015", "P13")]
NEG_STR = [("001", "K1-N01"), ("015", "N02"), ("015", "N03"), ("004", "N03"), ("001", "K1-N04"),
           ("004", "N04"), ("004", "N09"), ("015", "N10"), ("001", "K1-N10"), ("001", "K1-N12")]
NEG_PHR = [("001", "K1-N05"), ("001", "K1-N06"), ("001", "K1-N07"), ("001", "K1-N08"),
           ("004", "N06"), ("004", "N07"), ("004", "N08"),
           ("015", "N06"), ("015", "N07"), ("015", "N08")]
NEG_HARD = [("001", "K1-N15"), ("004", "N14"), ("004", "N15"), ("015", "N14"), ("015", "N15")]

SHORT = {  # alasan singkat untuk tiap negatif (urutan NEG-01..25)
    "NEG-01": "O tidak hadir (S–P); VP_Trans menuntut O",
    "NEG-02": "O tidak hadir; Ket langsung setelah P (S–P–Ket)",
    "NEG-03": "S tidak hadir (P–O–Ket)",
    "NEG-04": "Urutan S–O–P; O mendahului P",
    "NEG-05": "Urutan S–P–Ket–O; Ket menyela P dan O",
    "NEG-06": "Tidak ada verba/P (S–O–Ket)",
    "NEG-07": "Predikat intransitif (VP_Intr), bukan VP_Trans",
    "NEG-08": "Predikat AdjP (S–P), bukan VP_Trans",
    "NEG-09": "Predikat NP + Ket (S–P–Ket), bukan VP_Trans",
    "NEG-10": "Predikat PP (S–P), bukan VP_Trans",
    "NEG-11": "PP tidak lengkap: Prep tanpa NP",
    "NEG-12": "Adv setelah verba (Verb+Adv) tidak ada di VP_Trans",
    "NEG-13": "Prep pada posisi predikat",
    "NEG-14": "Adj mendahului Noun (Adj+Noun)",
    "NEG-15": "O diisi verba, bukan NP",
    "NEG-16": "Adj pada posisi verba setelah Adv",
    "NEG-17": "Det tanpa nomina/nama",
    "NEG-18": "Det + nomina benda; Det hanya untuk nama/kerabat",
    "NEG-19": "Dua Adv berurutan dalam VP_Trans",
    "NEG-20": "PP tidak lengkap (uli tanpa NP)",
    "NEG-21": "Ket di awal kalimat (Ket–S–P–O)",
    "NEG-22": "Konstruksi pasif; token katumbas, baan tidak ada di leksikon",
    "NEG-23": "Koordinasi dua predikat; 'lan' tidak ada di leksikon",
    "NEG-24": "Dua Ket berurutan (S–P–O–Ket–Ket)",
    "NEG-25": "Ket waktu di antara S dan P (S–Ket–P–O)",
}

DASH = "–"


def norm_pola(p: str) -> str:
    return re.sub(r"\s*[-–]\s*", DASH, p.strip())


def parse_seg(text: str) -> str:
    out = []
    for part in re.split(r"\s*[|;]\s*", text):
        m = re.match(r"^(S|P|O|Pel|Ket)\s*[:=]\s*(.*)$", part.strip())
        if not m:
            continue
        val = re.sub(r"\s*\((?:NP|VP_Trans|PP|Pron|AdvT|Adv_T)[^)]*\)\s*$", "", m.group(2).strip())
        out.append(f"{m.group(1)}={val}")
    return " | ".join(out)


def read_sheet(code, sheet):
    wb = openpyxl.load_workbook(SRC / f"TBO_Kasus2_Individu_A_{NIMS[code]}.xlsx")
    ws = wb[sheet]
    rows = list(ws.iter_rows(values_only=True))
    head = [h for h in rows[0]]
    out = {}
    for r in rows[1:]:
        if r[0]:
            out[str(r[0]).strip()] = dict(zip(head, r))
    return out


def status(code, src):
    s = (src or "").strip()
    if "Adaptasi" in s:
        return "Adaptasi dari contoh deskripsi tugas (bagian 4); belum divalidasi penutur"
    if code == "015" and "Materi Pola Kalimat" in s:
        return "Konstruksi mahasiswa (pola mengacu bahan ajar); belum divalidasi penutur"
    return "Konstruksi mahasiswa (pola mengacu contoh tugas); belum divalidasi penutur"


def jenis_neg(kat):
    if kat in ("N1", "N2"):
        return "tidak sesuai spesifikasi/grammar target"
    if kat == "N3":
        return "gramatikal menurut anotator, predikat di luar kategori VP_Trans (di luar cakupan)"
    return "gramatikal menurut anotator, pola/konstruksi di luar cakupan grammar"


def main():
    pos_src = {c: read_sheet(c, "Dataset_Positif") for c in NIMS}
    neg_src = {c: read_sheet(c, "Dataset_Negatif") for c in NIMS}
    rows, pool = [], []

    def add_pos(group, label, idx0):
        for off, (c, sid) in enumerate(group):
            r = pos_src[c][sid]
            rows.append({
                "id": f"POS-{idx0 + off:02d}", "kalimat_bali": r["Kalimat_Bali"].strip(),
                "terjemahan_indonesia": r["Terjemahan_Indonesia"].strip(), "gold_valid": 1,
                "tipe_predikat_target": "VP_Trans", "gold_pola": norm_pola(r["Pola_Kalimat"]),
                "gold_segmentasi": parse_seg(r["Analisis_Fungsi"]), "kategori_uji": label,
                "alasan_label": r["Alasan_Label"].strip(), "alasan_singkat": "",
                "sumber_status_validasi": status(c, r["Sumber_Validasi"]),
                "asal": f"{NIMS[c]}:{sid}", "pola_aktual": "", "tipe_predikat_aktual": "",
                "jenis_negatif": ""})

    add_pos(POS_MIN, "Positif–pola minimum", 1)
    add_pos(POS_EXT, "Positif–perluasan", 11)
    add_pos(POS_VAR, "Positif–variasi", 21)
    for r in rows:
        seg = r["gold_segmentasi"]
        r["alasan_singkat"] = "; ".join(seg.split(" | "))

    def add_neg(group, label, idx0):
        for off, (c, sid) in enumerate(group):
            r = neg_src[c][sid]
            nid = f"NEG-{idx0 + off:02d}"
            rows.append({
                "id": nid, "kalimat_bali": r["Kalimat_Bali"].strip(),
                "terjemahan_indonesia": r["Terjemahan_Indonesia"].strip(), "gold_valid": 0,
                "tipe_predikat_target": "VP_Trans", "gold_pola": "—", "gold_segmentasi": "",
                "kategori_uji": label, "alasan_label": r["Alasan_Label"].strip(),
                "alasan_singkat": SHORT[nid], "sumber_status_validasi": status(c, r["Sumber_Validasi"]),
                "asal": f"{NIMS[c]}:{sid}", "pola_aktual": r["Pola_Kalimat"].strip(),
                "tipe_predikat_aktual": (r["Tipe_Predikat"] or "").strip(),
                "jenis_negatif": jenis_neg(r["Kategori_Uji"])})

    add_neg(NEG_STR, "Negatif–struktur", 1)
    add_neg(NEG_PHR, "Negatif–frasa/kelas kata", 11)
    add_neg(NEG_HARD, "Negatif–batas/kasus sulit", 21)

    cols = ["id", "kalimat_bali", "terjemahan_indonesia", "gold_valid", "tipe_predikat_target", "gold_pola",
            "gold_segmentasi", "kategori_uji", "jenis_negatif", "alasan_label", "alasan_singkat",
            "sumber_status_validasi", "asal", "pola_aktual", "tipe_predikat_aktual"]
    texts = [r["kalimat_bali"].lower().rstrip(".") for r in rows]
    assert len(set(texts)) == 50, "ada kalimat ganda"
    with open(ROOT / "data" / "dataset_50.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)

    # pool 90 kalimat (untuk uji tambahan)
    for c in NIMS:
        for sid, r in pos_src[c].items():
            pool.append({"asal": f"{NIMS[c]}:{sid}", "kalimat_bali": r["Kalimat_Bali"].strip(), "gold_valid": 1,
                         "gold_segmentasi": parse_seg(r["Analisis_Fungsi"]), "gold_pola": norm_pola(r["Pola_Kalimat"])})
        for sid, r in neg_src[c].items():
            pool.append({"asal": f"{NIMS[c]}:{sid}", "kalimat_bali": r["Kalimat_Bali"].strip(), "gold_valid": 0,
                         "gold_segmentasi": "", "gold_pola": "—"})
    with open(ROOT / "data" / "pool_90.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["asal", "kalimat_bali", "gold_valid", "gold_segmentasi", "gold_pola"])
        w.writeheader()
        w.writerows(pool)

    # versi xlsx
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Dataset_50"
    ws.append(cols)
    for r in rows:
        ws.append([r[c] for c in cols])
    from openpyxl.styles import Font, PatternFill, Alignment
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2F5D8C")
    widths = [9, 38, 38, 8, 12, 14, 38, 22, 34, 60, 40, 40, 24, 26, 18]
    for i, wd in enumerate(widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = wd
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "C2"
    wb.save(ROOT / "data" / "dataset_50.xlsx")
    print("dataset_50:", len(rows), "baris;", "pool_90:", len(pool))


if __name__ == "__main__":
    main()
