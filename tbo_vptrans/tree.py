"""Rekonstruksi parse tree dari backpointer CYK dan pemetaan kembali ke label CFG asli.

Pohon CNF diubah ke pohon CFG asli dengan tiga langkah (memakai jejak asal di cnf.py):
  1. node bantu (simbol Xn hasil BIN dan T_x hasil TERM) disembunyikan -> anak-anaknya
     dinaikkan ke induk;
  2. rantai produksi unit (mis. S -> NP -> Noun_Orang) dibentangkan kembali;
  3. simbol nullable yang dihapus pada DEL dikembalikan sebagai node ε (tidak terjadi
     pada grammar kasus ini).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from itertools import islice

from .cnf import CNFGrammar
from .cyk import CYKResult


@dataclass
class Node:
    label: str
    children: list = field(default_factory=list)
    token: str | None = None
    rule_id: str | None = None
    span: tuple | None = None     # (i, j) inklusif; None untuk node ε
    aux: bool = False

    @property
    def is_leaf(self) -> bool:
        return self.token is not None


def _flat(nodes):
    out = []
    for nd in nodes:
        if nd.aux:
            out.extend(_flat(nd.children))
        else:
            out.append(nd)
    return out


def _span_of(kids):
    sp = [k.span for k in kids if k.span is not None]
    return (min(s[0] for s in sp), max(s[1] for s in sp)) if sp else None


def _fill(orig, kept, kids):
    """Sisipkan node ε pada posisi simbol nullable yang dihapus saat DEL."""
    full_len = len(orig.rhs)
    kept = kept if kept is not None else tuple(range(full_len))
    if len(kept) == full_len:
        return kids
    it = iter(kids)
    return [next(it) if pos in kept else Node(orig.rhs[pos], [Node("ε", token=None)], span=None)
            for pos in range(full_len)]


def _wrap(rule, kids):
    if rule.role in ("bin", "term"):
        return Node(rule.lhs, kids, aux=True, span=_span_of(kids))
    kids = _fill(rule.orig, rule.kept, _flat(kids))
    node = Node(rule.orig.lhs, kids, rule_id=rule.orig.id, span=_span_of(kids))
    for e in reversed(rule.unit_edges):
        sub = _fill(e.orig, e.kept, [node])
        node = Node(e.lhs, sub, rule_id=e.orig.id if e.orig else None, span=node.span)
    return node


def _gen(res: CYKResult, i: int, j: int, a: str):
    for bp in res.chart[i][j].get(a, ()):
        if bp[0] == "lex":
            leaf = Node(res.tokens[i], token=res.tokens[i], span=(i, i))
            yield _wrap(bp[1], [leaf])
        else:
            _, k, rule, b, c = bp
            for lt in _gen(res, i, k, b):
                for rt in _gen(res, k + 1, j, c):
                    yield _wrap(rule, [lt, rt])


def iter_trees(res: CYKResult, cnf: CNFGrammar):
    """Semua pohon (urutan deterministik = urutan aturan CNF); kosong jika tidak diterima."""
    if not res.accepted:
        return
    for t in _gen(res, 0, res.n - 1, res.start):
        if cnf.added_start and t.label == cnf.start:
            t = t.children[0]
        yield t


def reconstruct_tree(res: CYKResult, cnf: CNFGrammar, limit: int = 1):
    """Pohon pertama (kebijakan: backpointer pertama pada tiap sel). None bila ditolak.
    Dengan limit>1 mengembalikan daftar pohon (untuk memeriksa ambiguitas)."""
    trees = list(islice(iter_trees(res, cnf), limit))
    if limit == 1:
        return trees[0] if trees else None
    return trees


# ------------------------------------------------------------- tampilan
def leaves(node: Node) -> list:
    if node.is_leaf:
        return [node.token]
    out = []
    for c in node.children:
        out.extend(leaves(c))
    return out


def to_bracket(node: Node) -> str:
    if node.is_leaf:
        return node.token
    if node.label == "ε":
        return "ε"
    return "[" + node.label + " " + " ".join(to_bracket(c) for c in node.children) + "]"


def render_ascii(node: Node, prefix: str = "", last: bool = True, root: bool = True) -> str:
    lab = f"'{node.token}'" if node.is_leaf else node.label
    if root:
        lines = [lab]
        child_prefix = ""
    else:
        lines = [prefix + ("└── " if last else "├── ") + lab]
        child_prefix = prefix + ("    " if last else "│   ")
    for idx, c in enumerate(node.children):
        lines.append(render_ascii(c, child_prefix, idx == len(node.children) - 1, False))
    return "\n".join(lines)


FUNCTION_LABELS = {"K", "S", "P", "O", "Pel", "Ket"}
PHRASE_LABELS = {"NP", "VP_Trans", "PP", "NumP", "Name2"}


def render_tree(node: Node, path: str, title: str | None = None, dpi: int = 170):
    """Gambar pohon lengkap K -> token ke berkas PNG (memerlukan matplotlib)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pos: dict = {}
    counter = [0]
    maxdepth = [0]

    def layout(nd, depth):
        maxdepth[0] = max(maxdepth[0], depth)
        if nd.is_leaf:
            x = counter[0]
            counter[0] += 1
            pos[id(nd)] = (x, depth)
            return x
        xs = [layout(c, depth + 1) for c in nd.children]
        x = (xs[0] + xs[-1]) / 2.0
        pos[id(nd)] = (x, depth)
        return x

    layout(node, 0)
    n_leaf = counter[0]
    w = max(6.0, 1.15 * n_leaf + 1.5)
    h = max(3.2, 0.62 * (maxdepth[0] + 1) + 0.9)
    fig, ax = plt.subplots(figsize=(w, h))

    def style(nd):
        if nd.is_leaf:
            return dict(fc="#FFF4D6", ec="#C9A227")
        if nd.label in FUNCTION_LABELS:
            return dict(fc="#DCE9F7", ec="#2F5D8C")
        if nd.label in PHRASE_LABELS:
            return dict(fc="#DDF1E0", ec="#3C8D4F")
        return dict(fc="#EEEEEE", ec="#888888")

    def draw(nd):
        x, d = pos[id(nd)]
        for c in nd.children:
            cx, cd = pos[id(c)]
            ax.plot([x, cx], [-d - 0.18, -cd + 0.18], color="#777777", lw=0.9, zorder=1)
            draw(c)
        txt = nd.token if nd.is_leaf else nd.label
        ax.text(x, -d, txt, ha="center", va="center", fontsize=9.5,
                fontweight="bold" if (not nd.is_leaf and nd.label in FUNCTION_LABELS) else "normal",
                style="italic" if nd.is_leaf else "normal",
                bbox=dict(boxstyle="round,pad=0.25", lw=0.9, **style(nd)), zorder=2)

    draw(node)
    ax.set_xlim(-0.8, n_leaf - 0.2)
    ax.set_ylim(-maxdepth[0] - 0.7, 0.7)
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=10, loc="left")
    fig.tight_layout()
    fig.savefig(path, dpi=dpi)
    plt.close(fig)
    return path
