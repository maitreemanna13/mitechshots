"""Tests for temporal_lab.py.  Run: python -m unittest test_temporal.py"""
import unittest

import temporal_lab as t


class BitemporalTests(unittest.TestCase):
    def setUp(self):
        self.con = t.build_bitemporal()

    def test_row_count_and_nothing_deleted(self):
        self.assertEqual(self.con.execute('SELECT COUNT(*) FROM customer_segment_bt').fetchone()[0], 5)

    def test_grid(self):
        g = t.bt_grid(self.con)
        self.assertEqual(g[('2026-01-25', '2026-02-28')], 'Mass')        # what the February report saw
        self.assertEqual(g[('2026-01-25', '2026-03-31')], 'Affluent')    # after the correction
        self.assertEqual(g[('2026-02-10', '2026-01-31')], 'Mass')
        self.assertEqual(g[('2026-01-10', '2026-03-31')], 'Mass')

    def test_before_first_record_is_unknown(self):
        self.assertIsNone(t.bt_as_of(self.con, 'C1', '2026-01-10', '2026-01-04'))

    def test_checks(self):
        for sql in t.BT_CHECKS.values():
            self.assertEqual(self.con.execute(sql, {'high': t.HIGH}).fetchone()[0], 0)

    def test_current_view_is_contiguous(self):
        rows = self.con.execute('''SELECT valid_from, valid_to FROM customer_segment_bt
                                   WHERE rec_to = ? ORDER BY valid_from''', (t.HIGH,)).fetchall()
        for (_, end), (start, _) in zip(rows, rows[1:]):
            self.assertEqual(end, start)


class LateDataTests(unittest.TestCase):
    def test_inferred_member_keeps_fact_key(self):
        con = t.new_dim()
        t.load_facts(con, '2026-02-05')
        key_before = con.execute("SELECT customer_key FROM fact_txn WHERE txn_id = 't5'").fetchone()[0]
        t.resolve_inferred(con, 'C9', 'Mass')
        row = con.execute('''SELECT f.customer_key, d.segment, d.is_inferred FROM fact_txn f
                             JOIN dim_customer d USING (customer_key) WHERE txn_id = 't5' ''').fetchone()
        self.assertEqual(row, (key_before, 'Mass', 0))

    def test_late_fact_joins_historic_version(self):
        con = t.build_late()
        self.assertEqual(con.execute("SELECT customer_key FROM fact_txn WHERE txn_id = 't6'").fetchone()[0], 2)

    def test_late_change_repoints_one_fact(self):
        con = t.new_dim()
        t.load_facts(con, '2026-02-05')
        t.resolve_inferred(con, 'C9', 'Mass')
        t.load_facts(con, '2026-03-10')
        self.assertEqual(t.late_change(con, 'C1', 'Affluent', '2026-01-20'), 1)
        self.assertEqual(t.late_change(con, 'C1', 'Affluent', '2026-01-20'), 0)

    def test_spend_after_all_late_data(self):
        con = t.build_late()
        self.assertEqual(t.spend(con), [('Affluent', 500, 2), ('Mass', 270, 4)])

    def test_reloading_a_batch_adds_nothing(self):
        con = t.build_late()
        self.assertEqual(t.load_facts(con, '2026-02-05'), (0, 0))

    def test_checks(self):
        self.assertEqual(set(t.checks(t.build_late()).values()), {0})

    def test_total_spend_unchanged_by_late_change(self):
        con = t.build_late()
        self.assertEqual(con.execute('SELECT SUM(amount) FROM fact_txn').fetchone()[0], 770)


if __name__ == '__main__':
    unittest.main()
