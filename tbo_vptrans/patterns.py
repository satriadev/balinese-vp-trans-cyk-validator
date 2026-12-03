"""Identifikasi pola kalimat dari STRUKTUR pohon hasil parsing (bukan dari jumlah token/regex).

Pola = urutan label fungsi anak langsung K (S, P, O, Pel, Ket). Tipe predikat = label frasa
yang menjadi anak P. Rentang token tiap fungsi diambil dari span node pohon.
"""
from __future__ import annotations

from .tree import Node, leaves

FUNCTIONS = ("S", "P", "O", "Pel", "Ket")


def identify_pattern(tree: Node) -> dict:
    if tree is None or tree.label != "K":
        raise ValueError("identify_pattern hanya untuk pohon valid berakar K")
    funcs = []
    for c in tree.children:
        if c.label not in FUNCTIONS:
            raise ValueError(f"anak K bukan fungsi sintaksis: {c.label}")
        phrase = c.children[0] if c.children else None
        funcs.append({
            "function": c.label,
            "span": (c.span[0] + 1, c.span[1] + 1),          # 1-based untuk laporan
            "text": " ".join(leaves(c)),
            "phrase": phrase.label if phrase else None,
            "structure": "+".join(ch.label for ch in phrase.children) if phrase else "",
            "rule_id": c.rule_id,
        })
    seq = [f["function"] for f in funcs]
    p = next((f for f in funcs if f["function"] == "P"), None)
    return {
        "pattern": "–".join(seq),
        "sequence": seq,
        "predicate_type": p["phrase"] if p else None,
        "predicate_structure": p["structure"] if p else None,
        "functions": funcs,
        "segments": {f["function"]: f["text"] for f in funcs},
    }
