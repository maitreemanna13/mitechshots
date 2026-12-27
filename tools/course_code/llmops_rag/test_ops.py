import unittest

import ops as O


class OpsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reqs = O.day_traffic(n=3000)

    def test_percentile(self):
        xs = list(range(1, 101))
        self.assertEqual((O.percentile(xs, 50), O.percentile(xs, 95), O.percentile(xs, 100)), (50, 95, 100))

    def test_rate_limit_modes(self):
        reject = O.rate_limited(self.reqs, 20_000, 'reject')
        route = O.rate_limited(self.reqs, 20_000, 'route')
        self.assertGreater(reject['failed'], 0)
        self.assertLessEqual(route['failed'], reject['failed'])
        self.assertEqual(O.rate_limited(self.reqs, 10 ** 9, 'reject')['failed'], 0)

    def test_exact_cache_never_wrong_and_loose_semantic_is(self):
        sample = self.reqs[:600]
        self.assertEqual(O.cache_replay(sample, 'exact')[1], 0)
        hits, wrong = O.cache_replay(sample, 'semantic', 0.5)
        self.assertGreater(wrong, 0)
        self.assertGreater(hits, O.cache_replay(sample, 'exact')[0])

    def test_similarity(self):
        self.assertEqual(O.similarity('a b c', 'a b c'), 1.0)
        self.assertAlmostEqual(O.similarity('torque P-101', 'torque P-102'), 1 / 3)

    def test_drift_detected_after_change(self):
        rows = O.month_monitoring(change_day=18)
        day, _, _ = O.detect(rows, 'no_answer', direction=1, k=4)
        self.assertGreaterEqual(day, 18)
        self.assertIsNone(O.detect(O.month_monitoring(change_day=99), 'no_answer', direction=1, k=4)[0])

    def test_small_model_cheaper(self):
        self.assertLess(O.cost(2000, 200, 'small'), O.cost(2000, 200, 'large'))


if __name__ == '__main__':
    unittest.main()
