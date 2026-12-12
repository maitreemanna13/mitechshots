import unittest

from mapping import load, polish_amount, reconcile, unmapped_columns
from matrix import findings


class Matrix(unittest.TestCase):
    def test_clean_entity_has_no_finding(self):
        self.assertFalse([f for f in findings() if f.startswith('loan:')])

    def test_creator_without_reader(self):
        self.assertEqual(findings({'a': {'x': 'C'}}), ['x: created but read by nobody on the map'])


class Mapping(unittest.TestCase):
    def test_amounts_are_exact(self):
        self.assertEqual([polish_amount(t) for t in ('4 310,25', '-15,00', '0,29')], [431025, -1500, 29])

    def test_same_local_number_is_two_accounts(self):
        con, _ = load()
        self.assertEqual(con.execute("SELECT count(*) FROM account WHERE local_no = '10001'").fetchone()[0], 2)

    def test_unknown_code_is_rejected_with_a_reason(self):
        self.assertEqual(load()[1], [('core PL', '20003', "code '7' has no mapping")])

    def test_everything_is_explained(self):
        self.assertEqual({r[5] for r in reconcile(*load())}, {0})

    def test_a_lost_row_is_unexplained(self):
        con, rejected = load()
        con.execute("DELETE FROM account WHERE local_no = '10002'")
        self.assertEqual([r[5] for r in reconcile(con, rejected) if r[1] == 'GBP'], [-2000])

    def test_branch_still_needs_a_decision(self):
        self.assertEqual(unmapped_columns(), {'core UK': ['BRANCH'], 'core PL': []})


if __name__ == '__main__':
    unittest.main()
