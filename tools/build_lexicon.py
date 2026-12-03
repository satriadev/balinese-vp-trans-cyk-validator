"""Bangun data/lexicon_v1.tsv: gabungan leksikon tiga CFG individu + penambahan revisi.

Kolom 'sumber' dihitung otomatis dari grammars/individu_*.cfg:
  '001,004,015' = token ada di leksikon CFG individu yang disebut;
  'revisi-v1'   = token tidak ada di CFG individu mana pun, ditambahkan karena dipakai
                  oleh dataset anggota (kata dasar muncul di data tetapi tidak di CFG-nya).
Pemetaan kelas kata mengikuti notasi bahan ajar; kategori teknis (Noun_Orang, Noun_Def, AdvT,
Dem, Clf, Verb_Trans) didefinisikan di laporan Bab III.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tbo_vptrans.grammar import load_grammar  # noqa: E402

LEX = {
    "Det": [("i", "penanda orang (nama/kerabat)"), ("ni", "penanda orang (umumnya perempuan)")],
    "PropNoun": [("wayan", "Wayan"), ("made", "Made"), ("ketut", "Ketut"), ("nyoman", "Nyoman"),
                 ("putu", "Putu"), ("luh", "Luh"), ("kadek", "Kadek"), ("budi", "Budi"),
                 ("sari", "Sari (unsur nama lengkap)")],
    "Pronoun": [("tiang", "saya"), ("ia", "dia"), ("iraga", "kita"), ("nyai", "kamu")],
    "Noun_Orang": [("meme", "ibu"), ("bapa", "ayah"), ("guru", "guru"), ("pekak", "kakek"),
                   ("dadong", "nenek"), ("mbok", "kakak perempuan"), ("beli", "kakak laki-laki"),
                   ("murid", "murid")],
    "Noun_Def": [("cerik-cerike", "anak-anak itu"), ("bikule", "tikus itu"), ("cicinge", "anjing itu"),
                 ("meonge", "kucing itu"), ("siape", "ayam itu"), ("sampine", "sapi itu"),
                 ("nasine", "nasi itu"), ("adine", "adiknya"), ("bajune", "bajunya")],
    "Noun": [("bé", "ikan"), ("natah", "halaman rumah"), ("baju", "baju"), ("buku", "buku"),
             ("surat", "surat"), ("bunga", "bunga"), ("biu", "pisang"), ("jaja", "kue"),
             ("paon", "dapur"), ("kayu", "kayu"), ("abian", "kebun/ladang"), ("kuluk", "anjing"),
             ("carik", "sawah"), ("sekolah", "sekolah"), ("sampi", "sapi"), ("peken", "pasar"),
             ("salak", "salak"), ("warung", "warung"), ("tiuk", "pisau"), ("banten", "sesajen"),
             ("pura", "pura"), ("jagung", "jagung"), ("umah", "rumah"), ("tas", "tas"),
             ("bebek", "bebek"), ("yeh", "air"), ("canang", "canang"), ("pasar", "pasar"),
             ("toko", "toko"), ("tegal", "ladang"), ("jukut", "rumput"), ("nasi", "nasi"),
             ("kopi", "kopi"), ("kain", "kain"), ("tegalan", "ladang"), ("bale", "balai"),
             ("dapur", "dapur"), ("sepatu", "sepatu"), ("selimut", "selimut"), ("sayur", "sayur"),
             ("bekel", "bekal")],
    "Adj": [("gede", "besar"), ("cenik", "kecil"), ("barak", "merah"), ("anyar", "baru"),
            ("putih", "putih"), ("panes", "panas"), ("kuning", "kuning")],
    "Dem": [("ento", "itu"), ("ene", "ini")],
    "Num": [("telung", "tiga (bentuk terikat)"), ("patang", "empat (bentuk terikat)"), ("kalih", "dua"),
            ("lima", "lima"), ("dua", "dua"), ("telu", "tiga"), ("pat", "empat")],
    "Clf": [("bungkul", "buah"), ("ukud", "ekor"), ("iji", "buah")],
    "Adv": [("suba", "sudah"), ("lakar", "akan"), ("biasane", "biasanya"), ("kari", "sedang/masih"),
            ("sedeng", "sedang"), ("enu", "masih")],
    "AdvT": [("jani", "sekarang"), ("tuni", "tadi"), ("mani", "besok")],
    "Prep": [("di", "di"), ("ka", "ke"), ("uli", "dari"), ("ajak", "bersama/dengan"), ("ring", "di (ragam halus)")],
    "Verb_Trans": [("memula", "menanam"), ("nyampat", "menyapu"), ("ngumbah", "mencuci"), ("meli", "membeli"),
                   ("ngaba", "membawa"), ("ngadep", "menjual"), ("nulis", "menulis"), ("maca", "membaca"),
                   ("nyiram", "menyiram"), ("ngae", "membuat"), ("nyemak", "mengambil"), ("mepe", "menjemur"),
                   ("ngalap", "memetik"), ("ningalin", "melihat"), ("ngalih", "mencari"), ("nyilih", "meminjam"),
                   ("numbas", "membeli"), ("nyuun", "menjunjung"), ("ngubuh", "memelihara"),
                   ("ngadol", "menjual"), ("ngarit", "memotong rumput"), ("ngamah", "makan"),
                   ("nginem", "minum"), ("negen", "memikul")],
}


def main():
    src = {}
    for nim in ("2508561001", "2508561004", "2508561015"):
        g = load_grammar(ROOT / "grammars" / f"individu_{nim}.cfg")
        src[nim[-3:]] = g.terminals
    lines = ["# token\tPOS\tarti\tsumber"]
    seen = set()
    for pos, items in LEX.items():
        for tok, gloss in items:
            assert tok not in seen, f"token ganda: {tok}"
            seen.add(tok)
            who = [k for k, terms in src.items() if tok in terms]
            lines.append(f"{tok}\t{pos}\t{gloss}\t{','.join(who) if who else 'revisi-v1'}")
    (ROOT / "data" / "lexicon_v1.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(len(seen), "token;", sum(1 for l in lines if l.endswith("revisi-v1")), "ditambahkan pada revisi")


if __name__ == "__main__":
    main()
