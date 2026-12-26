import unittest

import llmcost as L


class CostAndLatency(unittest.TestCase):
    def setUp(self):
        self.rq = L.assistant_requests()

    def test_cost_formula(self):
        self.assertAlmostEqual(L.cost(1_000_000, 0), 3.0)
        self.assertAlmostEqual(L.cost(1_000_000, 0, cached_read=1_000_000), 0.3)
        self.assertAlmostEqual(L.cost(1_000_000, 0, cached_write=1_000_000), 3.75)
        self.assertAlmostEqual(L.cost(0, 1_000_000, batch=True), 7.5)

    def test_waterfall_is_monotonic(self):
        costs = [c for _, c, _ in L.waterfall(self.rq)]
        self.assertEqual(len(self.rq), 3610)
        self.assertTrue(all(a > b for a, b in zip(costs, costs[1:])))
        self.assertAlmostEqual(costs[0], 133.617, places=2)
        self.assertAlmostEqual(costs[-1], 26.894, places=2)

    def test_cache_needs_traffic(self):
        sparse = self.rq[::40]
        self.assertEqual(L.cache_hits(sparse, 60).count(True), 0)
        self.assertGreater(sum(L.cache_hits(self.rq)) / len(self.rq), 0.99)
        self.assertEqual(sum(L.response_cache_hits(self.rq)), 467)

    def test_latency_and_budget(self):
        base = L.latency_profile(self.rq)
        best = L.latency_profile(self.rq, top_passages=True, concise=True, prompt_cache=True)
        self.assertLess(best['p95 full answer'], base['p95 full answer'] / 2)
        _, events = L.budget_guard([100] * 22, 2000)
        self.assertEqual(events, [(16, 'alert', 1600.0), (20, 'stop', 2000.0)])


if __name__ == '__main__':
    unittest.main()
