"""Checks the conformed dimension lab.  Run:  python -m unittest test_conformed.py"""
import sqlite3
import unittest

from conformed_lab import CARD_CUSTOMERS, LOAN_PARTIES, TIER_MAP, build_dim, build_key_map


class ConformedTests(unittest.TestCase):
    def setUp(self):
        self.con = sqlite3.connect(':memory:')
        build_key_map(self.con)

    def key(self, system, source_key):
        return self.con.execute('SELECT customer_key FROM key_map WHERE source_system = ? AND source_key = ?',
                                (system, source_key)).fetchone()[0]

    def test_same_person_same_key(self):
        self.assertEqual(self.key('card', 'CC-01'), self.key('loan', 'LP-9'))   # same national ID
        self.assertEqual(self.key('card', 'CC-03'), self.key('loan', 'LP-7'))   # same ID; email differs in case

    def test_different_people_different_keys(self):
        keys = {self.key('card', 'CC-02'), self.key('loan', 'LP-5'), self.key('card', 'CC-01')}
        self.assertEqual(len(keys), 3)

    def test_reload_is_stable(self):
        before = self.con.execute('SELECT * FROM key_map ORDER BY 1, 2').fetchall()
        build_key_map(self.con)
        build_key_map(self.con)
        self.assertEqual(self.con.execute('SELECT * FROM key_map ORDER BY 1, 2').fetchall(), before)

    def test_tiers_are_standardised(self):
        build_dim(self.con)
        tiers = {r[0] for r in self.con.execute('SELECT tier FROM dim_customer')}
        self.assertEqual(tiers, set(TIER_MAP.values()))
        self.assertEqual(self.con.execute('SELECT COUNT(*) FROM dim_customer').fetchone()[0],
                         len(CARD_CUSTOMERS) + len(LOAN_PARTIES) - 2)


if __name__ == '__main__':
    unittest.main()
