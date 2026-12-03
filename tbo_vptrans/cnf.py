"""Konversi CFG -> Chomsky Normal Form dengan jejak asal (provenance) tiap aturan.

Urutan transformasi (bahasa untuk string NONKOSONG dipertahankan):
  0. PRUNE : buang simbol tak produktif / tak terjangkau dari start
  1. START : tambah S0 -> K bila K muncul di RHS (tidak terjadi pada grammar kasus ini)
  2. DEL   : hapus produksi epsilon (ε) dengan membuat varian aturan tanpa simbol nullable
  3. TERM  : terminal pada RHS campuran (panjang >= 2) diganti preterminal bantu T_x
  4. BIN   : RHS panjang (> 2) dipecah menjadi rantai biner dengan simbol bantu Xn
  5. UNIT  : produksi unit A -> B dihapus dengan menyalin RHS non-unit milik B
  6. PRUNE : buang simbol yang tidak terjangkau setelah UNIT

Setiap aturan CNF (CRule) menyimpan:
  orig       aturan asli (Rule) yang menjadi inti aturan itu,
  kept       indeks simbol RHS asli yang dipertahankan setelah DEL (None = semua),
  unit_edges rantai produksi unit yang dihapus (atas -> bawah),
  role       'main' (aturan asli), 'bin' (simbol bantu BIN), 'term' (preterminal bantu).
Informasi ini dipakai tree.reconstruct_tree untuk memetakan pohon CNF kembali ke label CFG asli.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from itertools import product

from .grammar import Grammar, Rule, is_terminal, term_text


@dataclass(frozen=True)
class WRule:
    lhs: str
    rhs: tuple
    orig: Rule | None
    kept: tuple | None
    role: str  # 'main' | 'bin' | 'term'


@dataclass(frozen=True)
class CRule:
    id: str
    lhs: str
    rhs: tuple
    role: str
    orig: Rule | None
    kept: tuple | None
    unit_edges: tuple = ()

    @property
    def path(self) -> tuple:
        """Label dari lhs turun melalui produksi unit sampai lhs aturan inti."""
        return (self.lhs,) + tuple(e.rhs[0] for e in self.unit_edges)

    @property
    def origin_ids(self) -> list:
        ids = [e.orig.id for e in self.unit_edges if e.orig is not None]
        if self.orig is not None:
            ids.append(self.orig.id)
        return ids

    def __str__(self) -> str:
        return f"{self.lhs} → {' '.join(self.rhs)}"


@dataclass
class CNFGrammar:
    start: str
    rules: list
    source: Grammar
    added_start: bool = False
    trace: list = field(default_factory=list)
    lex: dict = field(default_factory=dict)   # token -> [CRule]
    bin: dict = field(default_factory=dict)   # (B, C) -> [CRule]
    aux_symbols: set = field(default_factory=set)

    def index(self):
        self.lex, self.bin = {}, {}
        for r in self.rules:
            if len(r.rhs) == 1:
                self.lex.setdefault(term_text(r.rhs[0]), []).append(r)
            else:
                self.bin.setdefault(tuple(r.rhs), []).append(r)

    def audit(self) -> list[str]:
        """Periksa bahwa setiap produksi berbentuk A->BC atau A->a. Kosong = valid."""
        bad = []
        for r in self.rules:
            ok_bin = len(r.rhs) == 2 and not any(is_terminal(s) for s in r.rhs)
            ok_term = len(r.rhs) == 1 and is_terminal(r.rhs[0])
            if not (ok_bin or ok_term):
                bad.append(f"{r.id}: {r}")
        return bad


# ---------------------------------------------------------------- helpers
def _prune(rules: list[WRule], start: str):
    """Buang aturan dengan simbol tak produktif, lalu yang tak terjangkau dari start."""
    productive: set = set()
    changed = True
    while changed:
        changed = False
        for w in rules:
            if w.lhs not in productive and all(is_terminal(s) or s in productive for s in w.rhs):
                productive.add(w.lhs)
                changed = True
    kept1 = [w for w in rules if w.lhs in productive and all(is_terminal(s) or s in productive for s in w.rhs)]
    reach = {start}
    changed = True
    while changed:
        changed = False
        for w in kept1:
            if w.lhs in reach:
                for s in w.rhs:
                    if not is_terminal(s) and s not in reach:
                        reach.add(s)
                        changed = True
    kept2 = [w for w in kept1 if w.lhs in reach]
    removed = sorted({w.lhs for w in rules} - {w.lhs for w in kept2})
    return kept2, removed


def _nullable(rules) -> set:
    nul: set = set()
    changed = True
    while changed:
        changed = False
        for w in rules:
            if w.lhs not in nul and all((not is_terminal(s)) and s in nul for s in w.rhs):
                nul.add(w.lhs)
                changed = True
    return nul


def _fresh(prefix: str, used: set, counter: list) -> str:
    while True:
        counter[0] += 1
        name = f"{prefix}{counter[0]}"
        if name not in used:
            used.add(name)
            return name


# ---------------------------------------------------------------- konversi
def cnf_convert(g: Grammar) -> CNFGrammar:
    """CFG -> CNF. Mengembalikan CNFGrammar (aturan, indeks CYK, jejak transformasi)."""
    trace = []
    used = set(g.nonterminals) | {s for r in g.rules for s in r.rhs if not is_terminal(s)}
    work = [WRule(r.lhs, r.rhs, r, None, "main") for r in g.rules]
    start = g.start
    trace.append({"step": "Awal", "n": len(work), "note": "CFG asli (aturan struktural + leksikal)", "examples": []})

    # 0. PRUNE
    work, removed = _prune(work, start)
    trace.append({"step": "Simbol tak produktif/tak terjangkau", "n": len(work),
                  "note": f"simbol dibuang: {removed if removed else 'tidak ada'}", "examples": []})

    # 1. START
    added_start = False
    if any(start in w.rhs for w in work):
        new = "S0"
        while new in used:
            new += "'"
        used.add(new)
        work.append(WRule(new, (start,), Rule("START", new, (start,)), None, "main"))
        start, added_start = new, True
    trace.append({"step": "START", "n": len(work),
                  "note": "S0 -> K ditambahkan" if added_start else "tidak perlu (K tidak muncul di RHS)",
                  "examples": []})

    # 2. DEL (ε)
    nul = _nullable(work)
    eps_rules = [w for w in work if not w.rhs]
    new_work, seen = [], set()
    for w in work:
        if not w.rhs:
            continue
        opts = [(True, False) if (not is_terminal(s) and s in nul) else (True,) for s in w.rhs]
        for mask in product(*opts):
            idx = tuple(i for i, keep in enumerate(mask) if keep)
            if not idx:
                continue
            rhs = tuple(w.rhs[i] for i in idx)
            kept = None if len(idx) == len(w.rhs) else idx
            key = (w.lhs, rhs, w.orig.id if w.orig else None, kept)
            if key in seen:
                continue
            seen.add(key)
            new_work.append(WRule(w.lhs, rhs, w.orig, kept, w.role))
    trace.append({"step": "DEL (produksi ε)", "n": len(new_work),
                  "note": f"{len(eps_rules)} produksi ε; nullable: {sorted(nul) if nul else 'tidak ada'}",
                  "examples": []})
    work = new_work

    # 3. TERM
    term_aux: dict = {}
    new_work, term_examples = [], []
    for w in work:
        if len(w.rhs) >= 2 and any(is_terminal(s) for s in w.rhs):
            rhs = []
            for s in w.rhs:
                if is_terminal(s):
                    if s not in term_aux:
                        name = "T_" + term_text(s)
                        used.add(name)
                        term_aux[s] = name
                    rhs.append(term_aux[s])
                else:
                    rhs.append(s)
            if len(term_examples) < 2:
                term_examples.append((f"{w.lhs} → {' '.join(w.rhs)}", f"{w.lhs} → {' '.join(rhs)}"))
            new_work.append(WRule(w.lhs, tuple(rhs), w.orig, w.kept, w.role))
        else:
            new_work.append(w)
    for t, name in term_aux.items():
        new_work.append(WRule(name, (t,), None, None, "term"))
    trace.append({"step": "TERM (terminal di RHS campuran)", "n": len(new_work),
                  "note": f"{len(term_aux)} preterminal bantu dibuat" if term_aux else "tidak ada RHS campuran",
                  "examples": term_examples})
    work = new_work

    # 4. BIN
    counter = [0]
    new_work, bin_examples, aux_syms = [], [], set(term_aux.values())
    for w in work:
        if len(w.rhs) > 2:
            names = [_fresh("X", used, counter) for _ in range(len(w.rhs) - 2)]
            aux_syms.update(names)
            chain, cur_lhs = [], w.lhs
            for i, nm in enumerate(names):
                role, orig, kept = (w.role, w.orig, w.kept) if i == 0 else ("bin", None, None)
                chain.append(WRule(cur_lhs, (w.rhs[i], nm), orig, kept, role))
                cur_lhs = nm
            chain.append(WRule(cur_lhs, (w.rhs[-2], w.rhs[-1]), None, None, "bin"))
            if len(bin_examples) < 2:
                bin_examples.append((f"{w.lhs} → {' '.join(w.rhs)}",
                                     "; ".join(f"{c.lhs} → {' '.join(c.rhs)}" for c in chain)))
            new_work.extend(chain)
        else:
            new_work.append(w)
    trace.append({"step": "BIN (binarisasi RHS panjang)", "n": len(new_work),
                  "note": f"{len(aux_syms) - len(term_aux)} simbol bantu Xn dibuat",
                  "examples": bin_examples})
    work = new_work

    # 5. UNIT
    unit = [w for w in work if len(w.rhs) == 1 and not is_terminal(w.rhs[0])]
    nonunit = [w for w in work if not (len(w.rhs) == 1 and not is_terminal(w.rhs[0]))]
    unit_by_lhs: dict = {}
    for w in unit:
        unit_by_lhs.setdefault(w.lhs, []).append(w)
    nonunit_by_lhs: dict = {}
    for w in nonunit:
        nonunit_by_lhs.setdefault(w.lhs, []).append(w)

    def paths(a, visited, edges):
        for e in unit_by_lhs.get(a, []):
            b = e.rhs[0]
            if b in visited:
                continue
            yield b, edges + (e,)
            yield from paths(b, visited | {b}, edges + (e,))

    out, seen, unit_examples = [], set(), []
    for a in list(dict.fromkeys(w.lhs for w in work)):
        targets = [(a, ())] + list(paths(a, {a}, ()))
        for b, edges in targets:
            for w in nonunit_by_lhs.get(b, []):
                key = (a, w.rhs, w.orig.id if w.orig else None, w.kept,
                       tuple((e.orig.id if e.orig else None, e.kept) for e in edges), w.role)
                if key in seen:
                    continue
                seen.add(key)
                out.append((a, w, edges))
                if edges and len(unit_examples) < 2 and len(edges) >= 2:
                    chain = " ⇒ ".join([a] + [e.rhs[0] for e in edges])
                    unit_examples.append((f"{chain}  →  {' '.join(w.rhs)}", f"{a} → {' '.join(w.rhs)}"))
    trace.append({"step": "UNIT (produksi unit A→B)", "n": len(out),
                  "note": f"{len(unit)} produksi unit dihapus; aturan non-unit disalin ke induknya",
                  "examples": unit_examples})

    # 6. PRUNE akhir + penomoran
    reach = {start}
    changed = True
    while changed:
        changed = False
        for a, w, _ in out:
            if a in reach:
                for s in w.rhs:
                    if not is_terminal(s) and s not in reach:
                        reach.add(s)
                        changed = True
    rules = []
    for a, w, edges in out:
        if a not in reach:
            continue
        rules.append(CRule(f"C{len(rules) + 1:03d}", a, w.rhs, w.role, w.orig, w.kept, edges))
    dropped = len(out) - len(rules)
    trace.append({"step": "PRUNE akhir", "n": len(rules),
                  "note": f"{dropped} aturan tak terjangkau dibuang (mis. VP_Trans setelah P → VP_Trans dilipat)",
                  "examples": []})
    cnf = CNFGrammar(start=start, rules=rules, source=g, added_start=added_start,
                     trace=trace, aux_symbols=aux_syms)
    cnf.index()
    return cnf


def cnf_to_text(cnf: CNFGrammar) -> str:
    lines = [f"# CNF dari grammar {cnf.source.name}; start = {cnf.start}"]
    for r in cnf.rules:
        lines.append(f"{r.id}: {r}    # asal: {' ∘ '.join(r.origin_ids) if r.origin_ids else '(bantu)'}")
    return "\n".join(lines)
