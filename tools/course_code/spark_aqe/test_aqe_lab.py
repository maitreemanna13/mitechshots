"""Tests for aqe_lab.py.  Run: python -m unittest test_aqe_lab.py   (needs PySpark and Java)"""
import unittest

import aqe_lab as lab
from spark_metrics import spark_session


class AqeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = spark_session("spark-aqe-test", shuffle_partitions=lab.SHUFFLE_PARTITIONS)
        cls.r = lab.experiments(cls.spark)

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()

    def test_without_aqe_every_shuffle_has_200_partitions(self):
        for q in ('aggregate', 'join switch', 'skewed join'):
            self.assertTrue(all(p == lab.SHUFFLE_PARTITIONS for p in self.r['off'][q]['reduce_partitions']), q)
            self.assertEqual(self.r['off'][q]['coalesced'] + self.r['off'][q]['skewed'], 0)

    def test_coalescing(self):
        d = self.r['on']['aggregate']
        self.assertLess(max(d['reduce_partitions']), lab.SHUFFLE_PARTITIONS)
        self.assertGreaterEqual(d['coalesced'], 1)

    def test_join_switched_to_broadcast(self):
        self.assertEqual(self.r['off']['join switch']['join'], 'SortMergeJoin')
        self.assertEqual(self.r['on']['join switch']['join'], 'BroadcastHashJoin')

    def test_skew_split(self):
        d = self.r['on']['skewed join']
        self.assertEqual(d['join'], 'SortMergeJoin(skew=true)')
        self.assertGreaterEqual(d['skewed'], 1)
        self.assertGreater(d['splits'], d['skewed'])
        self.assertEqual(self.r['off']['skewed join']['join'], 'SortMergeJoin')

    def test_hot_partition(self):
        # key 0 holds HOT_ROWS; each other key holds 600 rows, and some share key 0's partition
        self.assertGreaterEqual(self.r['largest'], lab.HOT_ROWS)
        self.assertEqual((self.r['largest'] - lab.HOT_ROWS) % 600, 0)

    def test_same_results(self):
        self.assertEqual(self.r['off']['checksums'], self.r['on']['checksums'])
        self.assertEqual(self.r['off']['skewed join']['rows_shuffled'], self.r['on']['skewed join']['rows_shuffled'])


if __name__ == '__main__':
    unittest.main()
