"""Recognizer Earley pada CFG ASLI (tanpa CNF) -- dipakai HANYA sebagai pembanding independen.

Tujuan: menguji kesetaraan keputusan CFG asli vs CNF+CYK dan memverifikasi isi sel chart CYK
secara independen. Implementasi mengikuti Earley (1970) dengan penanganan simbol nullable
(Aycock & Horspool, 2002) agar produksi ε tetap benar.
"""
from __future__ import annotations
from .grammar import Grammar, is_terminal, term_text


def _nullable(g: Grammar) -> set:
    nul: set = set()
    changed = True
    while changed:
        changed = False
        for r in g.rules:
            if r.lhs not in nul and all((not is_terminal(s)) and s in nul for s in r.rhs):
                nul.add(r.lhs)
                changed = True
    return nul


def earley_recognize(g: Grammar, tokens: list, symbol: str | None = None) -> bool:
    """True bila `symbol` (default: start) dapat menurunkan seluruh `tokens` (nonkosong)."""
    start = symbol or g.start
    n = len(tokens)
    if n == 0:
        return False
    rules = g.rules
    by_lhs: dict = {}
    for idx, r in enumerate(rules):
        by_lhs.setdefault(r.lhs, []).append(idx)
    nul = _nullable(g)
    chart = [set() for _ in range(n + 1)]
    for idx in by_lhs.get(start, ()):
        chart[0].add((idx, 0, 0))
    for k in range(n + 1):
        agenda = list(chart[k])
        while agenda:
            ridx, dot, org = agenda.pop()
            rhs = rules[ridx].rhs
            if dot < len(rhs):
                sym = rhs[dot]
                if is_terminal(sym):
                    if k < n and term_text(sym) == tokens[k]:
                        chart[k + 1].add((ridx, dot + 1, org))
                else:
                    for nidx in by_lhs.get(sym, ()):
                        item = (nidx, 0, k)
                        if item not in chart[k]:
                            chart[k].add(item)
                            agenda.append(item)
                    if sym in nul:
                        item = (ridx, dot + 1, org)
                        if item not in chart[k]:
                            chart[k].add(item)
                            agenda.append(item)
            else:
                lhs = rules[ridx].lhs
                for (r2, d2, o2) in list(chart[org]):
                    rhs2 = rules[r2].rhs
                    if d2 < len(rhs2) and rhs2[d2] == lhs:
                        item = (r2, d2 + 1, o2)
                        if item not in chart[k]:
                            chart[k].add(item)
                            agenda.append(item)
    return any(rules[r].lhs == start and d == len(rules[r].rhs) and o == 0
               for (r, d, o) in chart[n])
