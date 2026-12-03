"""Algoritma CYK pada grammar CNF dengan backpointer.

Indeks token 0-based; sel chart[i][j] = rentang token i..j (inklusif).
Isi sel: dict  nonterminal -> daftar backpointer.
  backpointer leksikal : ("lex", rule)
  backpointer biner    : ("bin", k, rule, B, C)  -> B menurunkan i..k, C menurunkan k+1..j
Keputusan valid HANYA bila start symbol (K) ada pada sel rentang penuh chart[0][n-1].
Kompleksitas waktu: O(n^3 * |G|) untuk implementasi standar ini.
"""
from __future__ import annotations
from dataclasses import dataclass

from .cnf import CNFGrammar


@dataclass
class CYKResult:
    tokens: list
    accepted: bool
    chart: list          # chart[i][j] -> dict, atau None bila i > j
    n: int
    start: str

    def cell(self, i: int, j: int) -> dict:
        return self.chart[i][j] or {}

    def full_cell(self) -> dict:
        return self.chart[0][self.n - 1] if self.n else {}


def cyk_parse(tokens: list, cnf: CNFGrammar) -> CYKResult:
    n = len(tokens)
    chart = [[None] * n for _ in range(n)]
    for i, tok in enumerate(tokens):
        cell: dict = {}
        for r in cnf.lex.get(tok, ()):
            cell.setdefault(r.lhs, []).append(("lex", r))
        chart[i][i] = cell
    binrules = cnf.bin
    for span in range(2, n + 1):
        for i in range(0, n - span + 1):
            j = i + span - 1
            cell: dict = {}
            for k in range(i, j):
                left, right = chart[i][k], chart[k + 1][j]
                if not left or not right:
                    continue
                for b in left:
                    for c in right:
                        rs = binrules.get((b, c))
                        if rs:
                            for r in rs:
                                cell.setdefault(r.lhs, []).append(("bin", k, r, b, c))
            chart[i][j] = cell
    accepted = n > 0 and cnf.start in chart[0][n - 1]
    return CYKResult(tokens=list(tokens), accepted=accepted, chart=chart, n=n, start=cnf.start)


def count_parses(res: CYKResult, symbol: str | None = None) -> int:
    """Banyak derivasi CNF berbeda dari `symbol` (default start) pada rentang penuh,
    dihitung dari backpointer (memoisasi). >1 berarti ambigu."""
    if not res.n:
        return 0
    memo: dict = {}

    def cnt(i, j, a):
        key = (i, j, a)
        if key in memo:
            return memo[key]
        total = 0
        for bp in res.chart[i][j].get(a, ()):
            if bp[0] == "lex":
                total += 1
            else:
                _, k, _, b, c = bp
                total += cnt(i, k, b) * cnt(k + 1, j, c)
        memo[key] = total
        return total

    return cnt(0, res.n - 1, symbol or res.start)


def unknown_tokens(tokens: list, cnf: CNFGrammar) -> list:
    """Token yang tidak punya aturan leksikal (OOV) -- fakta yang dapat dipastikan."""
    known = set(cnf.lex)
    return [t for t in tokens if t not in known]


def diagnose(res: CYKResult, cnf: CNFGrammar) -> list[str]:
    """Alasan diagnostik yang memang dapat disimpulkan dari chart (bukan klaim linguistik)."""
    msgs = []
    if res.n == 0:
        return ["masukan kosong setelah normalisasi"]
    oov = unknown_tokens(res.tokens, cnf)
    if oov:
        msgs.append("token tidak ada di leksikon: " + ", ".join(dict.fromkeys(oov)))
    full = sorted(res.full_cell())
    msgs.append(f"{cnf.start} tidak ditemukan pada sel rentang penuh (1,{res.n}); "
                f"isi sel: {{{', '.join(full)}}}" if full else
                f"{cnf.start} tidak ditemukan pada sel rentang penuh (1,{res.n}); sel kosong")
    return msgs


def chart_rows(res: CYKResult, cnf: CNFGrammar, hide_aux: bool = True) -> list[dict]:
    """Baris tabel segitiga CYK (indeks 1-based) untuk laporan/inspeksi.
    Urutan: panjang span naik, lalu posisi awal. Tiap baris: span, substring, simbol sel, backpointer."""
    rows = []
    for span in range(1, res.n + 1):
        for i in range(0, res.n - span + 1):
            j = i + span - 1
            cell = res.chart[i][j] or {}
            syms = [a for a in cell if not (hide_aux and a in cnf.aux_symbols)]
            bps = []
            for a in syms:
                for bp in cell[a]:
                    ids = "∘".join(bp[-1 if bp[0] == "lex" else 2].origin_ids) if bp[0] == "lex" else "∘".join(bp[2].origin_ids)
                    if bp[0] == "lex":
                        bps.append(f"{a} ← '{res.tokens[i]}' [{ids}]")
                    else:
                        _, k, rule, b, c = bp
                        bps.append(f"{a} ← {b}({i + 1},{k + 1}) + {c}({k + 2},{j + 1}) [{ids or 'bantu'}]")
            rows.append({"span": (i + 1, j + 1), "substring": " ".join(res.tokens[i:j + 1]),
                         "symbols": syms, "backpointers": bps})
    return rows
