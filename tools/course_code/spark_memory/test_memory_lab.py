"""Tests for memory_lab.py.  Run: python -m unittest test_memory_lab.py   (needs PySpark and Java)"""
import unittest

import memory_lab as lab
from spark_metrics import spark_session


class LayoutTests(unittest.TestCase):
    def test_overhead_minimum_and_factor(self):
        self.assertEqual(lab.layout(2048, 2)['overhead'], 384)          # 10% of 2 GB is below the 384 MB floor
        self.assertEqual(lab.layout(16384, 5)['overhead'], 1638)

    def test_regions_add_up_to_heap(self):
        for _, kw in lab.EXECUTORS:
            d = lab.layout(**kw)
            self.assertAlmostEqual(d['reserved'] + d['user'] + d['unified'], d['heap'], delta=1)

    def test_container_includes_python_memory(self):
        a = lab.layout(16384, 5)
        b = lab.layout(16384, 5, pyspark_mb=2048)
        self.assertEqual(b['container'] - a['container'], 2048)
        self.assertEqual(a['unified'], b['unified'])                    # Python memory is outside the JVM heap

    def test_more_cores_less_per_task(self):
        self.assertGreater(lab.layout(16384, 4)['per_task_max'], lab.layout(16384, 8)['per_task_max'])


class SparkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = spark_session("spark-memory-test", spark__driver__maxResultSize=lab.MAX_RESULT)

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()

    def test_calculator_matches_spark(self):
        self.assertTrue(lab.unified_matches_spark(self.spark))

    def test_max_result_size(self):
        r = lab.driver_results(self.spark)
        self.assertIn('maxResultSize', r['collect'])
        self.assertEqual(r['aggregate'], {'n': lab.ROWS, 'distinct': lab.ROWS})
        self.assertEqual(r['streamed'], lab.ROWS)

    def test_cache(self):
        c = lab.cache_state(self.spark)
        self.assertEqual((c['cached'], c['partitions'], c['plan_reads_cache'], c['after_unpersist']),
                         (8, 8, True, 0))


if __name__ == '__main__':
    unittest.main()
