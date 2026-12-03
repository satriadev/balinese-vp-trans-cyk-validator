"""Pemuatan dan validasi CFG + leksikon.

Format berkas grammar (*.cfg), satu aturan per baris:
    R01: K -> S P O            # komentar
    R08: VP_Trans -> Verb_Trans | Adv Verb_Trans
    Det -> 'i' | 'ni'          # aturan leksikal langsung (terminal diapit kutip tunggal)
Simbol terminal selalu diapit kutip tunggal; selain itu nonterminal.
Format leksikon (*.tsv): token <TAB> kelas_kata <TAB> arti [<TAB> sumber]
  -> dibuat aturan  POS -> 'token'  dengan id LXnnn.
Setiap aturan memiliki identitas (id) agar transformasi CNF dan rekonstruksi
pohon dapat ditelusuri.
"""
from __future__ import annotations
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

EPS = "ε"


class GrammarError(ValueError):
    pass


def is_terminal(sym: str) -> bool:
    return len(sym) >= 2 and sym[0] == "'" and sym[-1] == "'"


def term(text: str) -> str:
    return "'" + text + "'"


def term_text(sym: str) -> str:
    return sym[1:-1]


@dataclass(frozen=True)
class Rule:
    id: str
    lhs: str
    rhs: tuple  # kosong = produksi ε
    note: str = ""

    def __str__(self) -> str:
        return f"{self.lhs} → {' '.join(self.rhs) if self.rhs else EPS}"


class Grammar:
    def __init__(self, rules, start: str = "K", name: str = "grammar"):
        self.rules = list(rules)
        self.start = start
        self.name = name
        self.by_lhs: dict[str, list[Rule]] = {}
        for r in self.rules:
            self.by_lhs.setdefault(r.lhs, []).append(r)

    @property
    def nonterminals(self) -> set:
        return set(self.by_lhs)

    @property
    def terminals(self) -> set:
        return {term_text(s) for r in self.rules for s in r.rhs if is_terminal(s)}

    def validate(self) -> list[str]:
        """Kembalikan daftar masalah (kosong = baik)."""
        problems = []
        if self.start not in self.by_lhs:
            problems.append(f"start symbol {self.start!r} tidak punya produksi")
        for r in self.rules:
            for s in r.rhs:
                if not is_terminal(s) and s not in self.by_lhs:
                    problems.append(f"{r.id}: simbol {s!r} dipakai di RHS tetapi tidak punya produksi")
        ids = [r.id for r in self.rules]
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            problems.append(f"id aturan ganda: {sorted(dup)}")
        return problems


_TOKEN_RE = re.compile(r"'[^']*'|\S+")


def _norm_term(sym: str) -> str:
    return term(unicodedata.normalize("NFC", term_text(sym)).casefold())


def parse_grammar_text(text: str, name: str = "grammar", start: str = "K") -> Grammar:
    rules: list[Rule] = []
    auto = 0
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        m = re.match(r"^(?:(?P<id>[A-Za-z0-9_.\-]+)\s*:\s*)?(?P<lhs>\S+)\s*(?:->|→)\s*(?P<rhs>.*)$", line)
        if not m:
            raise GrammarError(f"baris tidak dapat dibaca: {raw!r}")
        rid, lhs = m.group("id"), m.group("lhs")
        alts, cur = [], []
        for tok in _TOKEN_RE.findall(m.group("rhs")):
            if tok == "|":
                alts.append(cur)
                cur = []
            elif tok in (EPS, "eps", "epsilon"):
                continue
            else:
                cur.append(_norm_term(tok) if is_terminal(tok) else tok)
        alts.append(cur)
        auto += 1
        base = rid if rid else f"A{auto:03d}"
        for idx, alt in enumerate(alts):
            rule_id = base if len(alts) == 1 else f"{base}{chr(ord('a') + idx)}"
            rules.append(Rule(rule_id, lhs, tuple(alt)))
    return Grammar(rules, start=start, name=name)


def load_lexicon(path: str | Path) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2:
                raise GrammarError(f"baris leksikon tidak valid: {line!r}")
            tok = unicodedata.normalize("NFC", parts[0].strip()).casefold()
            rows.append({"token": tok, "pos": parts[1].strip(),
                         "gloss": parts[2].strip() if len(parts) > 2 else "",
                         "source": parts[3].strip() if len(parts) > 3 else ""})
    return rows


def load_grammar(cfg_path: str | Path, lexicon_path: str | Path | None = None,
                 name: str | None = None, start: str = "K") -> Grammar:
    cfg_path = Path(cfg_path)
    g = parse_grammar_text(cfg_path.read_text(encoding="utf-8"), name or cfg_path.stem, start)
    rules = list(g.rules)
    if lexicon_path:
        for n, row in enumerate(load_lexicon(lexicon_path), 1):
            rules.append(Rule(f"LX{n:03d}", row["pos"], (term(row["token"]),), row["gloss"]))
    g = Grammar(rules, start=start, name=name or cfg_path.stem)
    problems = g.validate()
    if problems:
        raise GrammarError("; ".join(problems))
    return g
