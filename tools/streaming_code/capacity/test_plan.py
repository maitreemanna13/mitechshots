import unittest

from plan import Assumptions, PRICE, plan, tiered


class PlanTest(unittest.TestCase):
    def test_traffic_by_hand(self):
        r = plan(eps=100_000)                             # 100,000 x 1,000 B = 100 MB/s; x 86,400 s = 8.64 TB
        self.assertAlmostEqual(r['avg_mb'], 100)
        self.assertAlmostEqual(r['daily_tb'], 8.64)
        self.assertAlmostEqual(r['design_mb'], 390)       # 100 x 3 x 1.3

    def test_tb_per_day_and_events_agree(self):
        a, b = plan(tb_per_day=8.64), plan(eps=100_000)
        self.assertAlmostEqual(a['avg_eps'], b['avg_eps'])
        self.assertEqual(a['shards'], b['shards'])

    def test_shards_respect_every_limit(self):
        r = plan(eps=100_000)
        self.assertEqual(r['shards_bytes'], 372)          # ceil(390,000,000 / 1,048,576)
        self.assertEqual(r['shards_records'], 390)
        self.assertEqual(r['shards_read'], 558)           # ceil(371.93 x 3 / 2)
        self.assertEqual(r['shards'], 558)

    def test_brokers_carry_the_design_load(self):
        for eps in (10_000, 100_000, 1_000_000):
            r = plan(eps=eps)
            from plan import EXPRESS_MBPS
            cap_in, cap_out = EXPRESS_MBPS[r['broker_size']]
            self.assertGreaterEqual(r['brokers'] * cap_in, r['kafka_in'])
            self.assertGreaterEqual(r['brokers'] * cap_out, r['kafka_out'])
            self.assertEqual(r['brokers'] % 3, 0)
            self.assertEqual(r['partitions'] % r['brokers'], 0)

    def test_serverless_is_refused_above_its_quota(self):
        self.assertIsNotNone(plan(eps=10_000)['cost_serverless'])
        self.assertIsNone(plan(eps=1_000_000)['cost_serverless'])

    def test_advantage_has_a_floor(self):
        small = plan(eps=100)
        floor = 25 / 1024 * 86_400 * 30.4 * (PRICE['adv_in_gb'] + PRICE['adv_out_gb'])
        self.assertGreaterEqual(small['cost_advantage'], floor)

    def test_firehose_rounding(self):
        r = plan(eps=10_000)
        self.assertAlmostEqual(r['firehose_factor_single'], 5.12)      # a 1,000 B record is billed as 5 KB
        self.assertAlmostEqual(r['firehose_billing_factor'], 1.024)    # ten joined events fill two steps

    def test_tiers(self):
        self.assertAlmostEqual(tiered(600_000, PRICE['firehose_gb']), 500_000 * 0.034 + 100_000 * 0.030)

    def test_no_headroom_means_longer_recovery(self):
        tight = plan(eps=10_000, a=Assumptions(peak_factor=1.0, headroom=1.1))
        self.assertGreater(tight['catch_up_min'], plan(eps=10_000)['catch_up_min'])


if __name__ == '__main__':
    unittest.main()
