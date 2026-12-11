"""Tests for files_lab.py.  Run: python -m unittest test_files_lab.py   (needs PySpark and Java)"""
import shutil
import tempfile
import unittest

import files_lab as lab
from spark_metrics import spark_session


class FilesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = spark_session("spark-files-test")
        cls.root = tempfile.mkdtemp(prefix="files_test_")
        cls.r = lab.experiments(cls.spark, cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_small_files_are_packed_into_fewer_tasks(self):
        small = self.r['files']['small']
        self.assertEqual(small['files'], lab.SMALL_FILES)
        self.assertLess(small['tasks'], small['files'])
        self.assertEqual(self.r['files']['compacted']['files'], 4)
        self.assertTrue(self.r['files']['same_rows'])

    def test_partition_pruning(self):
        p = self.r['pruning']
        self.assertEqual(p['no filter']['table_partitions'], lab.DAYS)
        self.assertEqual(p["day = '2026-01-15'"]['table_partitions'], 1)
        self.assertEqual(p["day between 01-10 and 01-16"]['table_partitions'], 7)
        self.assertEqual(p['dayofweek(day) in (1, 7)']['table_partitions'], 8)      # 8 weekend days

    def test_what_does_not_prune(self):
        p = self.r['pruning']
        self.assertEqual(p['store = 7 (not a partition column)']['table_partitions'], lab.DAYS)
        self.assertEqual(p['Python UDF on day']['table_partitions'], lab.DAYS)
        # same answer as the built-in expression, but every partition was read
        self.assertEqual(p['Python UDF on day']['rows_returned'], p['dayofweek(day) in (1, 7)']['rows_returned'])

    def test_cache(self):
        c = self.r['cache']
        self.assertEqual((c['uncached']['files'], c['uncached']['cache_scan']), (4, False))
        self.assertEqual((c['cached']['files'], c['cached']['cache_scan']), (0, True))


if __name__ == '__main__':
    unittest.main()
