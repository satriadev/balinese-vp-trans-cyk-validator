"""Normalisasi dan tokenisasi (terdokumentasi).

Aturan praprosesor (dinyatakan eksplisit sesuai spesifikasi tugas):
  1. Unicode dinormalisasi ke NFC (agar 'bé' selalu satu bentuk).
  2. Semua huruf diubah ke huruf kecil (kapitalisasi tidak dibedakan: 'I' = 'i').
  3. Tanda baca  . , ; : ! ? " ( ) [ ] { } …  dibuang (diganti spasi).
     Tanda hubung '-' DIPERTAHANKAN karena membentuk kata ulang (cerik-cerike).
  4. Spasi berurutan diringkas; token = potongan teks antar spasi.
  5. Tidak ada stemming/segmentasi afiks: bentuk 'meli', 'nyampat', 'bajune'
     diperlakukan sebagai token utuh dan harus ada di leksikon.
"""
from __future__ import annotations
import re
import unicodedata

_PUNCT = re.compile(r"[.,;:!?\"()\[\]{}…“”‘’]")
_SPACES = re.compile(r"\s+")


def normalize(text: str) -> str:
    t = unicodedata.normalize("NFC", text).casefold()
    t = _PUNCT.sub(" ", t)
    return _SPACES.sub(" ", t).strip()


def tokenize(text: str) -> list[str]:
    n = normalize(text)
    return n.split(" ") if n else []
