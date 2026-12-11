"""Tests for shuffle_lab.py.  Run: python -m unittest test_shuffle_lab.py   (needs PySpark and Java)"""
import unittest

import shuffle_lab as lab


class ShuffleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = lab.run_all()

    def test_partial_aggregation(self):
        self.assertEqual(self.r['groupBy']['records'], lab.MAP_PARTITIONS * lab.KEYS)
        self.assertEqual(self.r['repartition_then_groupBy']['records'], lab.ROWS)

    def test_narrow_shuffle_is_smaller(self):
        self.assertEqual(self.r['narrow']['data_size'], 24_000_000)
        self.assertGreater(self.r['wide']['data_size'], 4 * self.r['narrow']['data_size'])

    def test_blocks_scale_with_partitions(self):
        self.assertEqual(self.r['blocks_16'], lab.MAP_PARTITIONS * 16)
        self.assertLessEqual(self.r['blocks_200'], lab.MAP_PARTITIONS * 200)
        self.assertGreater(self.r['blocks_200'], 10 * self.r['blocks_16'])

    def test_spill_changes_nothing_but_spilling(self):
        d, f = self.r['sort_default'], self.r['sort_forced']
        self.assertFalse(d['spilled'])
        self.assertTrue(f['spilled'])
        self.assertEqual((d['rows'], d['checksum']), (f['rows'], f['checksum']))

    def test_python_rows(self):
        self.assertEqual(self.r['python_rows_builtin'], 0)
        self.assertEqual(self.r['python_rows_udf'], lab.UDF_ROWS)
        self.assertTrue(self.r['same_sum'])


if __name__ == '__main__':
    unittest.main()
