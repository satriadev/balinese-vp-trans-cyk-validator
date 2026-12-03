"""Unit test (unittest). Jalankan: python -m unittest discover -s tests -v"""
import unittest
from checks import (check_cnf_mini, check_cnf_v1, check_equiv_mini, check_equiv_v1, check_cyk_manual,
                    check_cyk_v1, check_independent_cells, check_transitivity, check_pattern_tree,
                    check_tree_mini, check_tokenizer)


def _wrap(fn):
    def t(self):
        r = fn()
        for x in (r if isinstance(r, list) else [r]):
            self.assertTrue(x["ok"], f'{x["id"]}: {x["aktual"]}')
    return t


class TestTeknis(unittest.TestCase):
    pass


for _name, _fn in [("CNF_mini", check_cnf_mini), ("CNF_v1", check_cnf_v1), ("kesetaraan_mini", check_equiv_mini),
                   ("kesetaraan_v1", check_equiv_v1), ("CYK_manual_mini", check_cyk_manual),
                   ("CYK_v1", check_cyk_v1), ("sel_independen", check_independent_cells),
                   ("transitivitas", check_transitivity), ("pola_pohon", check_pattern_tree),
                   ("pohon_mini", check_tree_mini), ("tokenizer", check_tokenizer)]:
    setattr(TestTeknis, f"test_{_name}", _wrap(_fn))

if __name__ == "__main__":
    unittest.main()
