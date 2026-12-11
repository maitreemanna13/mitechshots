import unittest
from sizing import Workload, size


class Sizing(unittest.TestCase):
    def test_10k_events(self):
        r = size(Workload('t', events_per_sec=10_000))
        self.assertAlmostEqual(r['avg_mb_s'], 10.0)
        self.assertAlmostEqual(r['peak_wire'], 15.0)          # 10 x 3 peak x 0.5 compression
        self.assertAlmostEqual(r['net_in'], 45.0)             # 15 x RF 3
        self.assertAlmostEqual(r['net_out'], 75.0)            # 15 x (2 replica fetches + 3 groups)
        self.assertGreaterEqual(r['brokers'], 3)

    def test_tb_per_day_converts(self):
        r = size(Workload('t', tb_per_day=1))
        self.assertAlmostEqual(r['daily_tb'], 1.0)
        self.assertAlmostEqual(r['stored_tb'], 1 * 0.5 * 3 * 7)

    def test_tiered_storage_shrinks_local(self):
        full = size(Workload('t', tb_per_day=5, retention_days=30))
        tiered = size(Workload('t', tb_per_day=5, retention_days=30, local_retention_days=1))
        self.assertLess(tiered['stored_tb'], full['stored_tb'])
        self.assertAlmostEqual(tiered['remote_tb'], 5 * 0.5 * 30)

    def test_partitions_divisible_by_brokers(self):
        r = size(Workload('t', events_per_sec=100_000))
        self.assertEqual(r['partitions'] % r['brokers'], 0)


if __name__ == '__main__':
    unittest.main()
