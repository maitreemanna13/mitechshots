"""Tests for checkpoint_model.py.  Run: python -m unittest test_checkpoint_model.py"""
import unittest

from checkpoint_model import (MAX_PARALLELISM, SOURCES, expected, ranges, restore_rescaled, run, split_state,
                              ttl_run)

TOTAL = sum(len(v) for v in SOURCES.values())


class CheckpointTests(unittest.TestCase):
    def test_no_failure_is_correct_in_both_modes(self):
        for aligned in (True, False):
            self.assertEqual(run(aligned)['state'], expected())

    def test_aligned_restore_correct_for_every_crash_point(self):
        for crash in range(1, TOTAL + 1):
            crashed = run(True, crash_after=crash)
            if crashed['checkpoint'] is None:
                continue                                # crashed before the checkpoint completed: restart from 0
            self.assertEqual(run(True, restore=crashed['checkpoint'])['state'], expected(), crash)

    def test_unaligned_restore_overcounts(self):
        crashed = run(False, crash_after=11)
        restored = run(False, restore=crashed['checkpoint'])['state']
        self.assertTrue(all(restored[k] >= v for k, v in expected().items()))
        self.assertNotEqual(restored, expected())

    def test_snapshot_matches_offsets(self):
        cp = run(True)['checkpoint']
        state = {}
        for c, n in cp['offsets'].items():
            for k, v in SOURCES[c][:n]:
                state[k] = state.get(k, 0) + v
        self.assertEqual(cp['state'], state)


class RescaleTests(unittest.TestCase):
    def test_ranges_partition_key_groups(self):
        for p in (1, 2, 3, 7):
            groups = [g for lo, hi in ranges(p) for g in range(lo, hi + 1)]
            self.assertEqual(groups, list(range(MAX_PARALLELISM)))

    def test_rescale_round_trip(self):
        state = {f'k{i}': i for i in range(200)}
        for a, b in ((2, 3), (3, 2), (4, 1)):
            new = restore_rescaled(split_state(state, a), b)
            self.assertEqual({k: v for p in new for g in p.values() for k, v in g.items()}, state)


class TtlTests(unittest.TestCase):
    def test_ttl_bounds_state_and_can_lose_it(self):
        events = [(m, f'a{m % 5}') for m in range(100)] + [(m, f'o{m}') for m in range(100)]
        events.sort()
        self.assertEqual(ttl_run(events, None)[2], 0)
        peak_short, _, lost_short = ttl_run(events, 3)
        peak_long, _, lost_long = ttl_run(events, 6)
        self.assertGreater(lost_short, 0)               # keys return every 5 minutes
        self.assertEqual(lost_long, 0)
        self.assertLess(peak_long, ttl_run(events, None)[0])


if __name__ == '__main__':
    unittest.main()
