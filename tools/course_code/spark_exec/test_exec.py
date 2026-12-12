"""Tests for exec_lab.py.  Run: python -m unittest test_exec.py   (needs PySpark and Java)"""
import unittest

import exec_lab as lab


class ExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = lab.spark_session("spark-exec-test")
        rows, cls.plans, cls.partitions = lab.experiments(cls.spark)
        cls.rows = {r['label'].split(' ', 1)[0]: r for r in rows}

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()

    def counts(self, n):
        r = self.rows[str(n)]
        return r['jobs'], r['stages_run'], r['stages_skipped'], r['tasks']

    def test_transformations_are_lazy(self):
        self.assertEqual(self.counts(1), (0, 0, 0, 0))

    def test_narrow_work_is_one_stage(self):
        self.assertEqual(self.counts(2), (1, 1, 0, lab.INPUT_PARTITIONS))

    def test_shuffle_adds_a_stage_of_shuffle_partitions(self):
        self.assertEqual(self.counts(4), (1, 2, 0, lab.INPUT_PARTITIONS + lab.SHUFFLE_PARTITIONS))

    def test_repartition_shuffles_coalesce_does_not(self):
        self.assertEqual(self.plans['repartition(4)'], 1)
        self.assertEqual(self.plans['coalesce(2)'], 0)
        self.assertEqual(self.counts(6), (1, 2, 0, 3))

    def test_join_shuffles_both_sides(self):
        self.assertEqual(self.plans['join'], 2)
        self.assertEqual(self.counts(8), (1, 4, 0, 33))

    def test_cache_skips_upstream_stage(self):
        self.assertEqual(self.counts(9), (1, 2, 0, 24))
        self.assertEqual(self.counts(10), (1, 1, 1, 16))

    def test_results(self):
        self.assertEqual(self.rows['3']['result'], 500_000)
        self.assertEqual(self.rows['7']['result'], [999_999, 999_998, 999_997])

    def test_partitions(self):
        self.assertEqual(self.partitions, {'input': 8, 'after groupBy': 16, 'after repartition(4)': 4,
                                           'after coalesce(2)': 2})


if __name__ == '__main__':
    unittest.main()
