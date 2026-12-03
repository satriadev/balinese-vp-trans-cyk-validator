"""Ekstrak CFG individu (sheet 'CFG') dari tiga berkas xlsx anggota -> grammars/individu_<NIM>.cfg.

CFG individu dipakai sebagai grammar PEMBANDING (versi awal) terhadap grammar gabungan v1.
Tidak ada aturan yang diubah, kecuali pelurusan notasi: '→' menjadi '->' dan terminal
diberi tanda kutip tunggal serta ditulis huruf kecil (pengaturan kapitalisasi mengikuti
catatan masing-masing berkas: kapitalisasi diabaikan).
"""
import re
import sys
from pathlib import Path

import openpyxl

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/mnt/user-data/uploads")
OUT = Path(__file__).resolve().parent.parent / "grammars"
OUT.mkdir(exist_ok=True)


def fix(rule: str) -> str:
    rule = rule.replace("→", "->").replace("’", "'").replace("‘", "'")
    return rule.strip()


def lower_terms(rule: str) -> str:
    return re.sub(r"'([^']*)'", lambda m: "'" + m.group(1).lower() + "'", rule)


def sheet(nim):
    wb = openpyxl.load_workbook(SRC / f"TBO_Kasus2_Individu_A_{nim}.xlsx")
    return wb["CFG"]


def conv_001():
    ws = sheet("2508561001")
    lines = ["# CFG individu 2508561001 (Pande Putu Agus Diva Surya Dinata L.) -- apa adanya dari xlsx"]
    for r in ws.iter_rows(values_only=True):
        if isinstance(r[0], str) and r[0].startswith("C."):
            break  # bagian "Catatan konsistensi" bukan aturan produksi
        if isinstance(r[0], int) and r[1] and "->" in fix(r[1]):
            lines.append(f"R{r[0]:02d}: " + lower_terms(fix(r[1])))
    (OUT / "individu_2508561001.cfg").write_text("\n".join(lines) + "\n", encoding="utf-8")


def conv_004():
    ws = sheet("2508561004")
    lines = ["# CFG individu 2508561004 (I Pande Made Aditya Martha Dinata Putra) -- apa adanya dari xlsx"]
    n = 0
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[2] == "→" and r[1] and r[3]:
            n += 1
            lines.append(f"R{n:02d}: {r[1]} -> " + lower_terms(fix(str(r[3]))))
    (OUT / "individu_2508561004.cfg").write_text("\n".join(lines) + "\n", encoding="utf-8")


def conv_015():
    ws = sheet("2508561015")
    lines = ["# CFG individu 2508561015 (Ayu Griselda Santoso) -- apa adanya dari xlsx"]
    for r in ws.iter_rows(values_only=True):
        if isinstance(r[0], int) and r[2] and "→" in str(r[2]):
            lines.append(f"R{r[0]:02d}: " + lower_terms(fix(str(r[2]))))
    (OUT / "individu_2508561015.cfg").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    conv_001(); conv_004(); conv_015()
    for p in sorted(OUT.glob("individu_*.cfg")):
        print(p.name, len(p.read_text().splitlines()) - 1, "aturan")
