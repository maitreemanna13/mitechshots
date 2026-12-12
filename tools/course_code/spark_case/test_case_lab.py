"""Tests for case_lab.py.  Run: python -m unittest test_case_lab.py   (needs PySpark and Java)"""
import shutil
import tempfile
import unittest

import case_lab as lab
from spark_metrics import spark_session


class CaseStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = spark_session("spark-case-test", shuffle_partitions=lab.SHUFFLE_PARTITIONS)
        cls.root = tempfile.mkdtemp(prefix="case_test_")
        cls.s = lab.experiments(cls.spark, cls.root)['steps']
        cls.v = [cls.s[name] for name in lab.STEPS]

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_same_output_at_every_step(self):
        self.assertEqual(len({d['checksum'] for d in self.v}), 1)

    def test_v1_prunes(self):
        self.assertEqual((self.v[0]['partitions_read'], self.v[1]['partitions_read']), (lab.DAYS, 7))

    def test_v2_no_python(self):
        self.assertEqual(self.v[0]['python_rows'], lab.TRANSACTIONS + lab.TRANSACTIONS * 7 // lab.DAYS)
        self.assertEqual(self.v[2]['python_rows'], 0)

    def test_v3_removes_skewed_join_task(self):
        hot_in_window = lab.TRANSACTIONS * 7 // lab.DAYS * lab.HOT_SHARE
        self.assertGreater(self.v[2]['busiest_task'], hot_in_window * 0.9)
        self.assertLess(self.v[3]['busiest_task'], 100)
        self.assertLess(self.v[3]['rows_shuffled'], 1000)

    def test_v4_output_files(self):
        self.assertGreater(self.v[3]['output_files'], 10)
        self.assertEqual(self.v[4]['output_files'], 2)


if __name__ == '__main__':
    unittest.main()
