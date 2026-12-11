"""Tests for keygroups.py and process.py.  Run: python -m unittest test_flink_model.py"""
import unittest

from keygroups import (default_max_parallelism, java_string_hash, key_group, key_group_ranges, murmur_hash,
                       subtask_for)
from process import MIN, run


class KeyGroupTests(unittest.TestCase):
    def test_java_string_hash(self):
        self.assertEqual(java_string_hash('hello'), 99162322)          # "hello".hashCode() in Java
        self.assertEqual(java_string_hash(''), 0)

    def test_murmur_non_negative(self):
        self.assertTrue(all(murmur_hash(i) >= 0 for i in range(-1000, 1000)))

    def test_default_max_parallelism(self):
        self.assertEqual([default_max_parallelism(p) for p in (1, 4, 100, 30000)], [128, 128, 256, 32768])

    def test_ranges_cover_all_groups_contiguously(self):
        for p in (1, 3, 4, 6, 128):
            r = key_group_ranges(128, p)
            self.assertEqual(r[0][0], 0)
            self.assertEqual(r[-1][1], 127)
            self.assertTrue(all(r[i][1] + 1 == r[i + 1][0] for i in range(p - 1)))

    def test_subtask_matches_range(self):
        for k in (f'k{i}' for i in range(500)):
            g, s = key_group(k, 128), subtask_for(k, 128, 6)
            lo, hi = key_group_ranges(128, 6)[s]
            self.assertTrue(lo <= g <= hi)

    def test_keys_of_one_group_move_together(self):
        by_group = {}
        for k in (f'k{i}' for i in range(2000)):
            by_group.setdefault(key_group(k, 128), set()).add(subtask_for(k, 128, 6))
        self.assertTrue(all(len(v) == 1 for v in by_group.values()))


class TimerTests(unittest.TestCase):
    def alerts(self, events, delay):
        return [line.split()[1] for line in run(events, delay) if line.startswith('ALERT')]

    def test_unconfirmed_alerts(self):
        self.assertEqual(self.alerts([('a', 'auth', 0)], 0), ['a'])
        self.assertEqual(self.alerts([('a', 'auth', 0), ('a', 'confirm', MIN)], 0), [])

    def test_confirm_after_deadline_does_not_cancel(self):
        self.assertEqual(self.alerts([('a', 'auth', 0), ('a', 'confirm', 6 * MIN)], 0), ['a'])

    def test_delay_absorbs_out_of_order_confirm(self):
        ev = [('a', 'auth', 0), ('b', 'x', 6 * MIN), ('a', 'confirm', 4 * MIN)]
        self.assertEqual(self.alerts(ev, 0), ['a'])
        self.assertEqual(self.alerts(ev, 2 * MIN), [])

    def test_same_alerts_for_any_delay_when_in_order(self):
        ev = [('a', 'auth', 0), ('b', 'auth', MIN), ('a', 'confirm', 2 * MIN), ('c', 'x', 20 * MIN)]
        self.assertEqual(self.alerts(ev, 0), self.alerts(ev, 3 * MIN))


if __name__ == '__main__':
    unittest.main()
