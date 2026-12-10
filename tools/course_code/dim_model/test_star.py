"""Checks the star lab.  Run:  python -m unittest test_star.py"""
import sqlite3
import unittest

from star_lab import BASKETS, GRAIN_TESTS, SOURCE_TXNS, build


class StarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = sqlite3.connect(':memory:')
        build(cls.con)

    def test_grain_and_integrity_tests_pass(self):
        for name, sql in GRAIN_TESTS.items():
            self.assertEqual(self.con.execute(sql).fetchone()[0], 0, name)

    def test_no_rows_lost_and_totals_match_source(self):
        total = self.con.execute('SELECT ROUND(SUM(amount), 2) FROM fact_card_txn').fetchone()[0]
        self.assertEqual(total, round(sum(t[4] for t in SOURCE_TXNS), 2))

    def test_unknown_member_used_for_missing_merchant(self):
        missing = [t[0] for t in SOURCE_TXNS if t[2] == 'M-NEW']
        keys = [self.con.execute('SELECT merchant_key FROM fact_card_txn WHERE source_txn_id = ?', (t,)).fetchone()[0]
                for t in missing]
        self.assertEqual(keys, [-1] * len(missing))

    def test_date_dimension_is_complete(self):
        self.assertEqual(self.con.execute('SELECT COUNT(*) FROM dim_date').fetchone()[0], 31 + 28)
        self.assertEqual(self.con.execute('SELECT COUNT(*) FROM dim_date WHERE is_month_end = 1').fetchone()[0], 2)

    def test_fee_fanout(self):
        self.assertGreater(sum(fee * len(lines) for _, fee, lines in BASKETS), sum(fee for _, fee, _ in BASKETS))


if __name__ == '__main__':
    unittest.main()
