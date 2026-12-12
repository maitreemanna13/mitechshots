"""Tests for benchmark_lab.py.  Run: python -m unittest test_benchmark_lab.py   (needs PySpark and Java)"""
import shutil
import tempfile
import unittest

import benchmark_lab as lab
from spark_metrics import spark_session


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = spark_session("spark-benchmark-test")
        cls.root = tempfile.mkdtemp(prefix="bench_test_")
        cls.r = lab.experiments(cls.spark, cls.root)
        cls.b, cls.o = cls.r['work']['baseline'], cls.r['work']['optimised']

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_same_answer(self):
        self.assertEqual(self.r['answers']['baseline'], self.r['answers']['optimised'])
        self.assertEqual(len(self.r['answers']['optimised']), 4)

    def test_pruning(self):
        self.assertEqual((self.b['partitions_read'], self.o['partitions_read']), (lab.DAYS, 7))

    def test_no_python(self):
        self.assertEqual(self.b['python_rows'], lab.ORDERS)
        self.assertEqual(self.o['python_rows'], 0)

    def test_broadcast_removes_the_join_shuffle(self):
        self.assertGreater(self.b['shuffle_records'], lab.ORDERS * 7 // lab.DAYS)
        self.assertLess(self.o['shuffle_records'], 100)
        self.assertEqual(self.o['broadcast_rows'], lab.CUSTOMERS)

    def test_less_work_everywhere(self):
        for key in ('partitions_read', 'files_read', 'shuffle_records', 'shuffle_bytes', 'tasks'):
            self.assertLess(self.o[key], self.b[key], key)


if __name__ == '__main__':
    unittest.main()
