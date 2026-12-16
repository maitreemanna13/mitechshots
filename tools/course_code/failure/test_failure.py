import unittest
from detector import Adaptive, FixedTimeout, heartbeat_gaps, run
from stream import AppendSink, UpsertSink, run_job

EVENTS = [{'event_id': f'E{i}', 'amount': 1} for i in range(100)]


class DetectorTests(unittest.TestCase):
    def test_trace_is_repeatable(self):
        self.assertEqual(heartbeat_gaps(50, 1), heartbeat_gaps(50, 1))

    def test_longer_timeout_fewer_alarms(self):
        gaps = heartbeat_gaps(5_000, 2)
        self.assertGreaterEqual(run(FixedTimeout(150), gaps, False)[0], run(FixedTimeout(1_000), gaps, False)[0])

    def test_adaptive_learns_slow_node(self):
        self.assertEqual(run(Adaptive(), [250.0, 260.0, 240.0] * 100, False)[0], 0)


class StreamTests(unittest.TestCase):
    def test_replay_duplicates_in_append_sink(self):
        sink = AppendSink()
        cp, replayed = run_job(EVENTS, sink, 10, crash_after=35)
        self.assertEqual((cp, replayed, sink.count()), (30, 5, 105))

    def test_upsert_sink_exactly_once_effect(self):
        sink = UpsertSink()
        run_job(EVENTS, sink, 10, crash_after=35)
        self.assertEqual(sink.count(), 100)


if __name__ == '__main__':
    unittest.main()
