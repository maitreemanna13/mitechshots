"""Checks the fact types lab.  Run:  python -m unittest test_fact_types.py"""
import random
import sqlite3
import unittest

from fact_types_lab import EVENTS, build, periodic_snapshot


class FactTypeTests(unittest.TestCase):
    def snapshot(self, events):
        con = sqlite3.connect(':memory:')
        build(con, events)
        return con, con.execute('SELECT * FROM fact_application_pipeline ORDER BY 1').fetchall()

    def test_accumulating_snapshot_is_order_independent(self):
        _, base = self.snapshot(EVENTS)
        for seed in range(5):
            shuffled = EVENTS[:]
            random.Random(seed).shuffle(shuffled)
            self.assertEqual(self.snapshot(shuffled + shuffled)[1], base)

    def test_one_row_per_application(self):
        _, rows = self.snapshot(EVENTS)
        self.assertEqual(len(rows), len({e[1] for e in EVENTS}))

    def test_periodic_balance_equals_events(self):
        con, _ = self.snapshot(EVENTS)
        periodic_snapshot(con, ['2026-03-31'])
        bal = dict(con.execute('SELECT application_id, balance FROM fact_loan_month_end').fetchall())
        for app in bal:
            want = sum(a for _, x, k, _, a in EVENTS if x == app and k in ('paid_out', 'repayment'))
            self.assertEqual(bal[app], want)

    def test_snapshot_rows_exist_in_quiet_months(self):
        con, _ = self.snapshot(EVENTS)
        periodic_snapshot(con, ['2026-01-31', '2026-02-28', '2026-03-31'])
        # APP1 has no repayment in January, but still has a January row
        self.assertEqual(con.execute("SELECT COUNT(*) FROM fact_loan_month_end WHERE application_id = 'APP1'")
                         .fetchone()[0], 3)


if __name__ == '__main__':
    unittest.main()
