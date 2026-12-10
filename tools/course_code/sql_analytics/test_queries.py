"""Checks the lab queries against facts computed independently in Python.  Run:  python -m unittest test_queries.py"""
import unittest
from collections import defaultdict

from bank_data import ACCOUNTS, BRANCHES, TXNS, connect
from run_queries import load_queries


class QueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = connect()
        cls.q = dict(load_queries())

    def run_q(self, name):
        return self.con.execute(self.q[name]).fetchall()

    def test_running_balance_ends_at_account_total(self):
        rows = self.run_q('running_balance')
        self.assertAlmostEqual(rows[-1][-1], sum(a for _, acc, _, a in TXNS if acc == 'A100'))

    def test_default_frame_repeats_peer_totals(self):
        rows = {r[0]: r for r in self.run_q('rows_vs_range')}
        self.assertEqual(rows[2][3], rows[3][3])      # default RANGE frame: same total for both peers
        self.assertNotEqual(rows[2][4], rows[3][4])   # ROWS frame: true running total

    def test_ranking_functions_on_a_tie(self):
        chen = [r for r in self.run_q('ranking_ties') if r[0] == 'Chen']
        self.assertEqual([(r[3], r[4], r[5]) for r in chen], [(1, 1, 1), (2, 1, 1)])

    def test_top_credit_per_account(self):
        best = {}
        for t, acc, _, amt in TXNS:
            if amt > 0 and (acc not in best or amt > best[acc][1]):
                best[acc] = (t, amt)
        self.assertEqual({r[0]: r[1] for r in self.run_q('top_n_per_group')}, {a: v[0] for a, v in best.items()})

    def test_dormancy_gap(self):
        self.assertEqual(self.run_q('dormancy_gaps'), [('A100', '2026-03-02', 38), ('A300', '2026-02-11', 34)])

    def test_overdraft_islands_match_python(self):
        bal, episodes, open_ = 0, [], False
        for t, acc, d, amt in sorted((x for x in TXNS if x[1] == 'A200'), key=lambda x: (x[2], x[0])):
            bal += amt
            if bal < 0 and not open_:
                episodes.append(d)
            open_ = bal < 0
        self.assertEqual([r[1] for r in self.run_q('overdraft_islands') if r[0] == 'A200'], episodes)

    def test_rollup_matches_python(self):
        parent = {b: p for b, _, p in BRANCHES}
        def root(b):
            while parent[b] is not None:
                b = parent[b]
            return b
        names = {b: n for b, n, _ in BRANCHES}
        branch_of = {a: b for a, _, b in ACCOUNTS}
        net = defaultdict(float)
        for _, acc, _, amt in TXNS:
            net[names[root(branch_of[acc])]] += amt
        self.assertEqual({r[0]: r[2] for r in self.run_q('branch_rollup')}, dict(net))


if __name__ == '__main__':
    unittest.main()
