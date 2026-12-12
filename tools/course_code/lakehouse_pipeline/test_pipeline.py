"""Tests for the orders pipeline. Needs PySpark 3.5, delta-spark 3.2 and Java."""
import shutil
import tempfile
import unittest

from orders import FILES, order
from pipeline import Pipeline, land, session


class PipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = session('test_pipeline')

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix='test_pipeline_')
        self.addCleanup(shutil.rmtree, self.root, True)
        self.p = Pipeline(self.spark, self.root)

    def run_all(self):
        self.p.ingest()
        self.p.build_silver()
        return self.p.build_gold()

    def gold(self):
        return self.p.rows(f"SELECT CAST(order_date AS STRING), country, orders, revenue FROM {self.p.t('gold')} "
                           "ORDER BY 1, 2")

    def test_files_in_any_number_of_runs_give_the_same_gold(self):
        for n in sorted(FILES):
            land(self.root, n, FILES[n])
            self.run_all()
        self.assertEqual(self.gold(), [('2026-03-01', 'FR', 1, 20.0), ('2026-03-01', 'GB', 2, 45.0),
                                       ('2026-03-02', 'DE', 1, 40.0), ('2026-03-03', 'GB', 1, 60.0)])
        r = self.p.reconcile()
        self.assertTrue(r['silver matches bronze'] and r['gold matches silver'])
        self.assertEqual(self.run_all(), [])                           # nothing new: nothing rewritten

    def test_late_older_change_is_ignored(self):
        land(self.root, 'a.json', [order(1, 'c1', 'GB', 10.0, 1, 200)])
        self.run_all()
        land(self.root, 'b.json', [order(1, 'c1', 'GB', 99.0, 1, 100)])
        self.run_all()
        self.assertEqual(self.gold(), [('2026-03-01', 'GB', 1, 10.0)])

    def test_failure_after_merge_does_not_duplicate(self):
        land(self.root, 'a.json', FILES['orders-0301.json'] + ['not json'])

        def fail():
            raise RuntimeError('lost')
        self.p.silver_hook = fail
        with self.assertRaises(Exception):
            self.run_all()
        self.p.silver_hook = None
        self.run_all()
        self.assertEqual((self.p.count('silver'), self.p.count('quarantine')), (3, 1))


if __name__ == '__main__':
    unittest.main()
