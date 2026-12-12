import json
import unittest
from itertools import permutations

from apply_cdc import apply_changes, live_rows
from offset_gaps import offset_gaps
from pack_records import STEP, billed_bytes, pack
from sessions import sessions
from skew_report import skew_report
from tumbling import tumbling_counts


class Exercises(unittest.TestCase):
    def test_skew_finds_the_hot_key(self):
        ratio, key, share = skew_report(["a"] * 90 + [f"k{i}" for i in range(10)], 10)
        self.assertEqual((key, share), ("a", 0.9))
        self.assertGreaterEqual(ratio, 9)

    def test_skew_rejects_empty_input(self):
        with self.assertRaises(ValueError):
            skew_report([], 4)

    def test_cdc_result_does_not_depend_on_arrival_order(self):
        events = [{"id": 1, "op": "c", "lsn": 1, "row": "a"}, {"id": 1, "op": "u", "lsn": 2, "row": "b"},
                  {"id": 1, "op": "d", "lsn": 3}, {"id": 1, "op": "c", "lsn": 4, "row": "c"}]
        for order in permutations(events):
            self.assertEqual(live_rows(apply_changes({}, order + order)), {1: "c"})

    def test_cdc_late_update_does_not_undo_a_delete(self):
        t = apply_changes({}, [{"id": 1, "op": "d", "lsn": 9}, {"id": 1, "op": "u", "lsn": 8, "row": "x"}])
        self.assertEqual(live_rows(t), {})

    def test_window_counts_events_within_the_delay(self):
        results, late = tumbling_counts([(10, "a"), (65, "a"), (59, "a"), (70, "a")], 60, 10)
        self.assertEqual((results, late), ([(0, "a", 2)], []))

    def test_window_reports_late_events(self):
        results, late = tumbling_counts([(10, "a"), (70, "a"), (59, "a")], 60, 10)
        self.assertEqual((results, late), ([(0, "a", 1)], [(59, "a")]))

    def test_session_gap_is_inclusive(self):
        self.assertEqual(len(sessions([("u", 0), ("u", 1800)])), 1)
        self.assertEqual(len(sessions([("u", 0), ("u", 1801)])), 2)
        self.assertEqual(sessions([]), [])

    def test_gaps_at_the_start_middle_and_end(self):
        self.assertEqual(offset_gaps([(0, 11), (0, 13), (0, 13)], {0: (10, 15)}), {0: [(10, 10), (12, 12), (14, 14)]})
        self.assertEqual(offset_gaps([], {3: (5, 7)}), {3: [(5, 6)]})
        self.assertEqual(offset_gaps([(0, 0)], {0: (0, 1)}), {})

    def test_pack_loses_nothing_and_respects_the_limit(self):
        events = [{"id": i, "text": "é" * (i % 50)} for i in range(500)]
        records = pack(events)
        self.assertTrue(all(len(r) <= STEP for r in records))
        self.assertEqual([json.loads(line) for r in records for line in r.decode().splitlines()], events)
        self.assertLess(billed_bytes(records), billed_bytes(pack(events, limit=400)))

    def test_pack_refuses_a_large_event(self):
        with self.assertRaises(ValueError):
            pack([{"text": "x" * STEP}])


if __name__ == "__main__":
    unittest.main()
