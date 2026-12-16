import unittest
from avail import budget_left, downtime_minutes, parallel, rpo_rto, series


class AvailTests(unittest.TestCase):
    def test_series_lowers(self):
        self.assertAlmostEqual(series(0.99, 0.99), 0.9801)
        self.assertLess(series(0.999, 0.99), 0.99)

    def test_parallel_raises(self):
        self.assertAlmostEqual(parallel(0.99, 2), 0.9999)
        self.assertEqual(parallel(0.9, 1), 0.9)

    def test_budget(self):
        self.assertAlmostEqual(budget_left(0.999, 0), 43.2)
        self.assertAlmostEqual(downtime_minutes(0.999), 43.2)

    def test_sync_replica_no_loss(self):
        self.assertEqual(rpo_rto('sync replica in another zone')[0], 0)


if __name__ == '__main__':
    unittest.main()
