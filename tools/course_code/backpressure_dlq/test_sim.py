"""Tests for sim.py.  Run: python -m unittest test_sim.py"""
import unittest

from sim import blocking, flow, make_messages, order_violations, overtaken, replay_into, retry_topics


class FlowTests(unittest.TestCase):
    def test_backlog_location_and_drain(self):
        arrivals = [100] * 2 + [300] * 5 + [100] * 30
        free, t_free = flow(arrivals, 200)
        bounded, t_bounded = flow(arrivals, 200, max_in_flight=250)
        self.assertEqual(max(l for l, _ in free), 0)              # everything pulled into memory
        self.assertEqual(max(m for _, m in free), 500)
        self.assertLessEqual(max(m for _, m in bounded), 250)      # memory bounded; backlog stays in Kafka
        self.assertEqual(t_free, t_bounded)                        # same capacity, same drain time
        self.assertEqual(t_free, 6 + 500 // 100)


class RetryTests(unittest.TestCase):
    def setUp(self):
        self.msgs, self.failures = make_messages()

    def check_all_accounted(self, applied, dlq):
        ids = sorted([i for _, i, _ in applied] + dlq)
        self.assertEqual(ids, list(range(20)))

    def test_every_strategy_accounts_for_every_message(self):
        for fn in (lambda: blocking(self.msgs, self.failures), lambda: retry_topics(self.msgs, self.failures),
                   lambda: retry_topics(self.msgs, self.failures, park_keys=True)):
            _, applied, dlq = fn()
            self.check_all_accounted(applied, dlq)
            self.assertEqual(dlq, [9])

    def test_order(self):
        self.assertEqual(order_violations(blocking(self.msgs, self.failures)[1]), 0)
        self.assertGreater(order_violations(retry_topics(self.msgs, self.failures)[1]), 0)
        self.assertEqual(order_violations(retry_topics(self.msgs, self.failures, park_keys=True)[1]), 0)

    def test_non_blocking_is_faster(self):
        self.assertLess(retry_topics(self.msgs, self.failures)[0], blocking(self.msgs, self.failures)[0])

    def test_overtaken(self):
        self.assertEqual(overtaken([(1, 2, 'k'), (2, 1, 'k'), (3, 3, 'k')]), [1])


class ReplayTests(unittest.TestCase):
    def test_idempotent_replay(self):
        sink = {1, 2}
        self.assertEqual(replay_into(sink, [2, 3]), 1)
        self.assertEqual(replay_into(sink, [1, 2, 3]), 0)


if __name__ == '__main__':
    unittest.main()
