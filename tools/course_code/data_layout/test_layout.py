"""Checks the layout lab's mechanisms.  Run:  python -m unittest test_layout.py"""
import os
import shutil
import tempfile
import unittest

from layout_lab import bucket, make_data, scan, write_partitioned


class LayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.accounts, cls.txns = make_data()
        cls.tmp = tempfile.mkdtemp(prefix='layout_test_')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_pruning_reads_exactly_the_matching_rows(self):
        root = os.path.join(self.tmp, 'mr')
        write_partitioned(root, self.txns, [('txn_month', lambda r: r[2][:7]), ('region', lambda r: r[3])])
        files, _, rows = scan(root, lambda p: p['txn_month'] == '2026-03' and p['region'] == 'North')
        self.assertEqual(files, 1)
        self.assertEqual(rows, sum(1 for r in self.txns if r[2][:7] == '2026-03' and r[3] == 'North'))

    def test_partitioning_loses_no_rows(self):
        root = os.path.join(self.tmp, 'm')
        write_partitioned(root, self.txns, [('txn_month', lambda r: r[2][:7])])
        self.assertEqual(scan(root)[2], len(self.txns))

    def test_same_key_same_bucket(self):
        for t in self.txns[:500]:
            self.assertEqual(bucket(t[1], 8), bucket(t[1], 8))
        acct_bucket = {a[0]: bucket(a[0], 8) for a in self.accounts}
        self.assertTrue(all(bucket(t[1], 8) == acct_bucket[t[1]] for t in self.txns))


if __name__ == '__main__':
    unittest.main()
