"""Tests for bank_model.py.  Run: python -m unittest test_bank_model.py"""
import unittest

import bank_model as b


class BankModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = b.build()

    def one(self, sql, params=()):
        return self.con.execute(sql, params).fetchone()[0]

    def test_counts(self):
        self.assertEqual(self.one('SELECT COUNT(*) FROM dim_date'), 31)
        self.assertEqual(self.one('SELECT COUNT(*) FROM fact_transaction'), 7)
        self.assertEqual(self.one('SELECT COUNT(*) FROM fact_balance_daily'), 124)

    def test_month_end_flag(self):
        self.assertEqual(self.con.execute('SELECT date_key FROM dim_date WHERE is_month_end = 1').fetchall(),
                         [('2026-01-31',)])

    def test_fx_as_of_transaction_date(self):
        self.assertEqual(self.one("SELECT amount_gbp FROM fact_transaction WHERE txn_id = 'T4'"), 430)

    def test_customer_version_on_transaction_date(self):
        ratings = dict(self.con.execute('''SELECT f.txn_id, c.rating FROM fact_transaction f
                                           JOIN dim_customer c USING (customer_key)''').fetchall())
        self.assertEqual((ratings['T3'], ratings['T6']), ('B', 'A'))

    def test_reconciliation(self):
        rows = self.con.execute(b.RECONCILE, {'end': b.PERIOD_END}).fetchall()
        self.assertEqual([r[3] for r in rows], [1000, -4250, -1500, 200])
        self.assertTrue(all(r[4] == 0 for r in rows))

    def test_semi_additive(self):
        self.assertEqual(self.con.execute(b.SEMI_ADDITIVE).fetchone(), ('A1', 38000, 1225.81, 1000))

    def test_exposure_as_was(self):
        self.assertEqual(b.exposure(self.con, '2026-01-15'), [('B', 1, 4000), ('C', 1, 1290)])
        self.assertEqual(b.exposure(self.con, '2026-01-31'), [('A', 1, 4250), ('C', 1, 1275)])

    def test_checks(self):
        self.assertEqual(set(b.run_checks(self.con).values()), {0})

    def test_conformed_dimensions_shared(self):
        shared = set.intersection(*(set(v) for v in b.BUS_MATRIX.values()))
        self.assertEqual(shared, {'Date', 'Customer', 'Account', 'Currency'})


if __name__ == '__main__':
    unittest.main()
