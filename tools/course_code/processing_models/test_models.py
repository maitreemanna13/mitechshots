import unittest

from models import day_arrivals, percentile, run_batches, run_per_record


class Arrivals(unittest.TestCase):
    def test_count(self):
        self.assertEqual(len(day_arrivals()), 86_400 + 3_600 * 14)

    def test_sorted(self):
        a = day_arrivals(per_second=2, peak=(0, 0, 0))
        self.assertEqual(a, sorted(a))
        self.assertEqual(len(a), 172_800)


class Batches(unittest.TestCase):
    def test_every_event_processed_once(self):
        a = [0, 1, 1, 7, 30, 31, 95]
        r = run_batches(a, 10, 2, 0.5)
        self.assertEqual(len(r['latencies']), len(a))

    def test_simple_schedule(self):
        # trigger every 10 s: events at 0 and 1 run at 10 (2 events: 2 + 1 = 3 s, end 13);
        # event at 10 is not before 10, so it runs at 20 (end 22.5)
        r = run_batches([0, 1, 10], 10, 2, 0.5)
        self.assertEqual(r['latencies'], [13, 12, 12.5])
        self.assertEqual(r['runs'], 2)
        self.assertEqual(r['busy'], 5.5)

    def test_skips_empty_triggers(self):
        r = run_batches([0, 1000], 10, 1, 0)
        self.assertEqual(r['runs'], 2)
        self.assertEqual(r['latencies'], [11, 11])

    def test_overrun_starts_immediately(self):
        # first run at 5 takes 3 + 10 * 0.5 = 8 s, ending at 13, past the trigger at 10
        a = [0] * 10 + [6]
        r = run_batches(a, 5, 3, 0.5)
        self.assertEqual(r['latencies'][-1], 13 + 3.5 - 6)

    def test_latency_never_below_cost(self):
        r = run_batches(day_arrivals(), 60, 3, 0.05)
        self.assertGreaterEqual(min(r['latencies']), 3.05)


class PerRecord(unittest.TestCase):
    def test_queue(self):
        r = run_per_record([0, 0, 0, 5], 1)
        self.assertEqual(r['latencies'], [1, 2, 3, 1])

    def test_backlog_when_overloaded(self):
        r = run_per_record([0] * 3 + [1] * 3, 0.5)     # 3 per second at 0.5 s each
        self.assertEqual(r['latencies'], [0.5, 1, 1.5, 1, 1.5, 2])


class Percentile(unittest.TestCase):
    def test_nearest_rank(self):
        v = list(range(1, 101))
        self.assertEqual(percentile(v, 50), 50)
        self.assertEqual(percentile(v, 99), 99)
        self.assertEqual(percentile(v, 100), 100)


if __name__ == '__main__':
    unittest.main()
