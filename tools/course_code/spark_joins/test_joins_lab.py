"""Tests for joins_lab.py.  Run: python -m unittest test_joins_lab.py   (needs PySpark and Java)"""
import unittest

import joins_lab as lab
from spark_metrics import spark_session


class JoinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = spark_session("spark-joins-test")
        cls.r = lab.experiments(cls.spark)
        cls.same = lab.same_results(cls.spark)

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()

    def get(self, name):
        d = self.r[name]
        return d['join'], d['exchanges'], d['sorts']

    def test_sort_merge(self):
        self.assertEqual(self.get('sort-merge (default, broadcast off)'), ('SortMergeJoin', 2, 2))
        self.assertEqual(self.r['sort-merge (default, broadcast off)']['rows_shuffled'], lab.FACT_ROWS + lab.DIM_ROWS)

    def test_broadcast_removes_shuffles(self):
        for name in ('broadcast hint', 'automatic (threshold 10 MB)'):
            self.assertEqual(self.get(name), ('BroadcastHashJoin', 0, 0))
            self.assertEqual(self.r[name]['rows_broadcast'], lab.DIM_ROWS)

    def test_shuffled_hash_has_no_sort(self):
        self.assertEqual(self.get('shuffle_hash hint'), ('ShuffledHashJoin', 2, 0))

    def test_outer_join_broadcast_side(self):
        self.assertEqual(self.get('left join, broadcast right')[0], 'BroadcastHashJoin')
        self.assertEqual(self.get('left join, broadcast left (ignored)')[0], 'SortMergeJoin')
        self.assertEqual(self.r['left join, broadcast right']['rows_out'], lab.FACT_ROWS)

    def test_range_join(self):
        d = self.r['range join, broadcast bands']
        self.assertEqual((d['join'], d['rows_broadcast'], d['rows_out']),
                         ('BroadcastNestedLoopJoin', lab.BANDS, lab.FACT_ROWS))

    def test_same_rows(self):
        self.assertTrue(self.same)
        inner = {self.r[n]['rows_out'] for n in ('sort-merge (default, broadcast off)', 'broadcast hint',
                                                 'shuffle_hash hint', 'automatic (threshold 10 MB)')}
        self.assertEqual(len(inner), 1)


if __name__ == '__main__':
    unittest.main()
