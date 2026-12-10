"""Checks the joins lab against answers computed in plain Python.  Run:  python -m unittest test_queries.py"""
import unittest
from collections import defaultdict

from bank_data import ACCOUNTS, CUSTOMERS, KYC, LEDGER, LOANS, connect
from run_queries import load_queries


class JoinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = connect()
        cls.q = dict(load_queries())

    def run_q(self, name):
        return self.con.execute(self.q[name]).fetchall()

    def test_fanout_fixed_matches_python(self):
        bal, lns = defaultdict(int), defaultdict(int)
        for _, c, b in ACCOUNTS:
            bal[c] += b
        for _, c, p in LOANS:
            lns[c] += p
        want = sorted((n, bal[i], lns[i]) for i, n, _ in CUSTOMERS)
        self.assertEqual(self.run_q('fanout_fixed'), want)

    def test_fanout_wrong_overcounts(self):
        asha = dict((r[0], r) for r in self.run_q('fanout_wrong'))['Asha']
        self.assertEqual((asha[1], asha[2]), (1500 * 3, 8000 * 2))

    def test_anti_joins_agree(self):
        self.assertEqual(self.run_q('anti_join_not_exists'), self.run_q('anti_join_left_is_null'))
        with_acc = {c for _, c, _ in ACCOUNTS}
        self.assertEqual([r[0] for r in self.run_q('anti_join_not_exists')],
                         [i for i, _, _ in CUSTOMERS if i not in with_acc])

    def test_not_in_null_trap(self):
        referrers = {r for _, _, r in CUSTOMERS if r is not None}
        self.assertEqual(dict(self.run_q('not_in_null_trap')),
                         {'not in': 0, 'not exists': sum(1 for i, _, _ in CUSTOMERS if i not in referrers)})

    def test_latest_kyc(self):
        latest = {}
        for _, c, d, res in KYC:
            if c not in latest or d > latest[c][0]:
                latest[c] = (d, res)
        names = {i: n for i, n, _ in CUSTOMERS}
        self.assertEqual(self.run_q('latest_kyc_correlated'),
                         sorted((names[c], d, r) for c, (d, r) in latest.items()))

    def test_reconciliation_statuses(self):
        wh, lg = {a: b for a, _, b in ACCOUNTS}, dict(LEDGER)
        want = {}
        for a in set(wh) | set(lg):
            want[a] = ('missing in warehouse' if a not in wh else 'missing in ledger' if a not in lg
                       else 'different' if wh[a] != lg[a] else 'ok')
        self.assertEqual({r[0]: r[3] for r in self.run_q('reconciliation_full_outer')}, want)


if __name__ == '__main__':
    unittest.main()
