"""Checks the SCD lab.  Run:  python -m unittest test_scd.py"""
import sqlite3
import unittest

from scd_lab import BATCHES, CHECKS, DDL, TXNS, apply_batch, load_facts


class ScdTests(unittest.TestCase):
    def setUp(self):
        self.con = sqlite3.connect(':memory:')
        self.con.executescript(DDL)
        for d in BATCHES:
            apply_batch(self.con, d)
        load_facts(self.con)

    def q(self, sql, *args):
        return self.con.execute(sql, args).fetchall()

    def test_integrity_checks(self):
        for name, sql in CHECKS.items():
            self.assertEqual(self.q(sql)[0][0], 0, name)

    def test_type2_versions(self):
        self.assertEqual(self.q("SELECT segment, city FROM dim_customer WHERE customer_id = 'C1' ORDER BY valid_from"),
                         [('Mass', 'Leeds'), ('Affluent', 'Leeds'), ('Affluent', 'London')])

    def test_type0_type1_type3_type6(self):
        self.assertEqual(self.q("SELECT DISTINCT date_of_birth FROM dim_customer WHERE customer_id = 'C2'"),
                         [('1990-09-12',)])
        self.assertEqual(self.q("SELECT DISTINCT email FROM dim_customer WHERE customer_id = 'C2'"),
                         [('ben.hall@example.com',)])
        self.assertEqual(self.q("SELECT previous_segment FROM dim_customer WHERE customer_id = 'C1' AND is_current = 1"),
                         [('Mass',)])
        self.assertEqual(self.q("SELECT DISTINCT current_segment FROM dim_customer WHERE customer_id = 'C1'"),
                         [('Affluent',)])

    def test_rerun_is_idempotent(self):
        before = self.q('SELECT * FROM dim_customer ORDER BY customer_key')
        for d in BATCHES:
            apply_batch(self.con, list(BATCHES)[-1])
        self.assertEqual(self.q('SELECT * FROM dim_customer ORDER BY customer_key'), before)

    def test_as_was_matches_python(self):
        seg_on = {('C1', '2026-01'): 'Mass', ('C1', '2026-02'): 'Affluent', ('C1', '2026-03'): 'Affluent',
                  ('C2', '2026-01'): 'Mass', ('C2', '2026-03'): 'Mass', ('C3', '2026-03'): 'Private'}
        want = {}
        for c, d, a in TXNS:
            s = seg_on[(c, d[:7])]
            want[s] = want.get(s, 0) + a
        got = dict(self.q('SELECT d.segment, SUM(f.amount) FROM fact_txn f JOIN dim_customer d USING (customer_key) '
                          'GROUP BY 1'))
        self.assertEqual(got, want)


if __name__ == '__main__':
    unittest.main()
