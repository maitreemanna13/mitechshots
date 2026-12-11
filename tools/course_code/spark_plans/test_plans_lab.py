"""Tests for plans_lab.py.  Run: python -m unittest test_plans_lab.py   (needs PySpark and Java)"""
import shutil
import tempfile
import unittest

import plans_lab as lab
from spark_metrics import spark_session


class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = spark_session("spark-plans-test")
        cls.root = tempfile.mkdtemp(prefix="plans_test_")
        cls.r = lab.experiments(cls.spark, *lab.write_data(cls.spark, cls.root))

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_column_pruning(self):
        self.assertEqual(self.r['pruned_schema'], 'struct<id:bigint,amount:double>')

    def test_constant_folding(self):
        self.assertTrue(self.r['folded'])

    def test_pushdown_and_row_group_skipping(self):
        s, h = self.r['pushdown_sorted'], self.r['pushdown_shuffled']
        self.assertIn(f'GreaterThanOrEqual(id,{lab.CUTOFF})', s['pushed'])
        self.assertEqual(s['rows_returned'], 5_000)
        self.assertEqual(h['rows_returned'], 5_000)
        self.assertLess(s['rows_scanned'], 10_000)          # sorted: most row groups skipped
        self.assertEqual(h['rows_scanned'], lab.ROWS)        # shuffled: every row group overlaps

    def test_udf_blocks_pushdown(self):
        u = self.r['udf']
        self.assertEqual(u['pushed'], '[]')
        self.assertTrue(u['python_node'])
        self.assertEqual((u['rows_scanned'], u['rows_returned']), (lab.ROWS, 5_000))

    def test_filter_pushed_below_join(self):
        self.assertTrue(self.r['filter_below_join'])
        web = lab.ROWS // 3 + (1 if lab.ROWS % 3 > 1 else 0)   # ids with id % 3 == 1
        self.assertEqual(self.r['join_rows'], web)
        self.assertEqual(self.r['join_rows_shuffled'], web + 5_000)

    def test_udf_splits_codegen(self):
        self.assertGreater(self.r['codegen_udf'], self.r['codegen_plain'])


if __name__ == '__main__':
    unittest.main()
