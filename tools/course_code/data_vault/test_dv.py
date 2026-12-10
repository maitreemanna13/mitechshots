"""Tests for dv_lab.py.  Run: python -m unittest test_dv.py"""
import random
import unittest

import dv_lab as dv


class HashingTests(unittest.TestCase):
    def test_normalised_keys_hash_equal(self):
        self.assertEqual(dv.hash_key('C001'), dv.hash_key(' c001 '))

    def test_delimiter_prevents_collision(self):
        self.assertEqual(dv.naive_hash('AB', 'C'), dv.naive_hash('A', 'BC'))
        self.assertNotEqual(dv.hash_key('AB', 'C'), dv.hash_key('A', 'BC'))

    def test_link_key_depends_on_order_of_parts(self):
        self.assertNotEqual(dv.hash_key('C001', 'A100'), dv.hash_key('A100', 'C001'))


class LoadTests(unittest.TestCase):
    def setUp(self):
        self.con = dv.connect()
        for d in dv.BATCHES:
            dv.load(self.con, d)

    def test_counts(self):
        self.assertEqual(dv.counts(self.con), {
            'hub_customer': 3, 'hub_account': 4, 'link_customer_account': 4,
            'sat_customer_core': 5, 'sat_customer_crm': 3, 'sat_account_core': 5})

    def test_crm_key_did_not_create_second_hub_row(self):
        rows = self.con.execute("SELECT customer_bk FROM hub_customer ORDER BY 1").fetchall()
        self.assertEqual([r[0] for r in rows], ['C001', 'C002', 'C003'])

    def test_replay_of_any_batch_is_a_no_op(self):
        before = dv.snapshot(self.con)
        for d in ['2026-03-01', '2026-03-03', '2026-03-02']:
            dv.load(self.con, d)
        self.assertEqual(dv.snapshot(self.con), before)

    def test_load_order_does_not_matter(self):
        before = dv.snapshot(self.con)
        rng = random.Random(7)
        for _ in range(5):
            order = list(dv.LOADS)
            rng.shuffle(order)
            other = dv.connect()
            for d in dv.BATCHES:
                dv.load(other, d, order=order)
            self.assertEqual(dv.snapshot(other), before)

    def test_unchanged_rows_are_not_inserted(self):
        n = self.con.execute("""SELECT COUNT(*) FROM sat_customer_core s JOIN hub_customer h
                                ON h.customer_hk = s.customer_hk WHERE h.customer_bk = 'C002'""").fetchone()[0]
        self.assertEqual(n, 1)


class MartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = dv.build()

    def test_checks_pass(self):
        self.assertEqual(set(dv.run_checks(self.con).values()), {0})

    def test_pit_rows(self):
        # C001 and C002 on three dates, C003 from its first load on two.
        self.assertEqual(self.con.execute('SELECT COUNT(*) FROM pit_customer').fetchone()[0], 8)

    def test_mart_history(self):
        rows = self.con.execute("""SELECT snapshot_date, segment, city, email, open_accounts, tier
                                   FROM dim_customer_daily WHERE customer_bk = 'C001'
                                   ORDER BY snapshot_date""").fetchall()
        self.assertEqual(rows, [
            ('2026-03-01', 'Mass', 'Leeds', '(unknown)', 1, 'Standard'),
            ('2026-03-02', 'Affluent', 'Leeds', 'asha@example.com', 2, 'Premier'),
            ('2026-03-03', 'Affluent', 'London', 'asha.rao@example.com', 2, 'Premier')])

    def test_closed_account_not_counted(self):
        rows = self.con.execute("""SELECT snapshot_date, open_accounts FROM dim_customer_daily
                                   WHERE customer_bk = 'C002' ORDER BY snapshot_date""").fetchall()
        self.assertEqual(rows, [('2026-03-01', 1), ('2026-03-02', 0), ('2026-03-03', 0)])

    def test_ghost_record_keeps_inner_joins_complete(self):
        mart = self.con.execute('SELECT COUNT(*) FROM dim_customer_daily').fetchone()[0]
        self.assertEqual(mart, 8)


if __name__ == '__main__':
    unittest.main()
