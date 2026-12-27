import copy
import sqlite3
import unittest

import framework as F


class FrameworkTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(':memory:')
        F.setup(self.conn)
        self.data = F.generate()
        self.sources = copy.deepcopy(F.SOURCES)

    def audit(self, run, source):
        return self.conn.execute('SELECT status, loaded, quarantined, rows_after FROM audit WHERE run=? AND source=?',
                                 (run, source)).fetchone()

    def test_day1_loads_and_quarantines(self):
        F.run_all(self.conn, 1, self.data[1], self.sources)
        self.assertEqual(self.audit(1, 'orders'), ('ok', 499, 1, 499))
        self.assertEqual(self.audit(1, 'payments')[2], 1)

    def test_incremental_overlap_has_no_duplicates(self):
        F.run_all(self.conn, 1, self.data[1], self.sources)
        F.run_all(self.conn, 2, self.data[2], self.sources)
        n, d = self.conn.execute('SELECT count(*), count(DISTINCT order_id) FROM orders').fetchone()
        self.assertEqual(n, d)
        self.assertEqual(n, 739)

    def test_drift_policies(self):
        F.run_all(self.conn, 1, self.data[1], self.sources)
        F.run_all(self.conn, 2, self.data[2], self.sources)
        self.assertEqual(self.audit(2, 'payments')[0], 'failed')
        cols = {r[1] for r in self.conn.execute('PRAGMA table_info(customers)')}
        self.assertIn('segment', cols)

    def test_full_refresh_removes_rows(self):
        F.run_all(self.conn, 1, self.data[1], self.sources)
        F.run_all(self.conn, 2, self.data[2], self.sources)
        self.assertEqual(self.audit(2, 'products')[3], 78)

    def test_rules(self):
        self.assertFalse(F.check(('range', 'a', 0.01, 10), {'a': -1.0}))
        self.assertTrue(F.check(('in_set', 'm', ['card']), {'m': 'card'}))
        self.assertFalse(F.check(('not_null', 'n'), {'n': ''}))


if __name__ == '__main__':
    unittest.main()
