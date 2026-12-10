"""Checks the plan lab: each change alters the plan as described and never changes the answer.
Run:  python -m unittest test_plans.py"""
import unittest

from plan_lab import EXPERIMENTS, build, plan, work


class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = build()
        cls.results = {}
        for title, steps in EXPERIMENTS:
            for label, ddl, sql in steps:
                if ddl:
                    cls.con.execute(ddl)
                cls.results[(title[0], label)] = (plan(cls.con, sql), work(cls.con, sql),
                                                  cls.con.execute(sql).fetchall())

    def get(self, n, i):
        return list(v for k, v in self.results.items() if k[0] == n)[i]

    def test_rewrites_return_the_same_answer(self):
        for n in '123456':
            # floats are rounded: a different plan adds the same values in a different order
            answers = [sorted(tuple(round(x, 6) if isinstance(x, float) else x for x in r) for r in v[2])
                       for k, v in self.results.items() if k[0] == n]
            for a in answers[1:]:
                self.assertEqual(a, answers[0], f'experiment {n}')

    def test_index_turns_scan_into_search(self):
        self.assertEqual(self.get('1', 0)[0], ['SCAN txn'])
        self.assertIn('SEARCH txn USING INDEX ix_txn_account', self.get('1', 1)[0][0])

    def test_function_on_column_forces_scan(self):
        self.assertTrue(self.get('2', 0)[0][0].startswith('SCAN'))
        self.assertTrue(self.get('2', 1)[0][0].startswith('SEARCH'))

    def test_equality_column_first_seeks_on_both(self):
        self.assertIn('(txn_date>?)', self.get('3', 0)[0][0])
        self.assertIn('(account_id=? AND txn_date>?)', self.get('3', 1)[0][0])

    def test_covering_index(self):
        self.assertNotIn('COVERING', self.get('4', 0)[0][0])
        self.assertIn('COVERING', self.get('4', 1)[0][0])

    def test_work_falls_with_each_fix(self):
        for n, before, after in [('1', 0, 1), ('2', 0, 1), ('3', 0, 1), ('4', 0, 1), ('6', 0, 1)]:
            self.assertLess(self.get(n, after)[1][0], self.get(n, before)[1][0], f'experiment {n}')

    def test_correlated_without_index_is_most_expensive(self):
        w = [self.get('5', i)[1][0] for i in range(3)]
        self.assertEqual(max(w), w[1])
        self.assertEqual(min(w), w[0])


if __name__ == '__main__':
    unittest.main()
