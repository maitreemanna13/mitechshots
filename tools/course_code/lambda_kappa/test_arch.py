import unittest
from events import LOG, total
from kappa_arch import catch_up_hours, may_switch, run
from lambda_arch import by_offset, by_time, overlap, query


class Architectures(unittest.TestCase):
    def test_any_offset_split_is_right_with_the_same_rules(self):
        for end in range(-1, 8):
            self.assertEqual(query(by_offset(end)), total(LOG))

    def test_splitting_by_time_loses_the_late_event(self):
        got = query(by_time(60))
        self.assertEqual(total(LOG)['DE'] - got['DE'], 400)

    def test_overlap_counts_twice(self):
        self.assertNotEqual(query(overlap(3, 2)), total(LOG))

    def test_two_code_bases_disagree_until_the_batch_runs(self):
        self.assertNotEqual(query(by_offset(3, speed_signed=False)), total(LOG))
        self.assertEqual(query(by_offset(7, speed_signed=False)), total(LOG))

    def test_kappa_needs_the_whole_log(self):
        self.assertEqual(run(2), total(LOG))
        self.assertNotEqual(run(2, first_kept=3), total(LOG))
        self.assertFalse(may_switch(3, 7))

    def test_catch_up(self):
        self.assertIsNone(catch_up_hours(100, 10, 10))
        self.assertAlmostEqual(catch_up_hours(3600, 2, 1), 1.0)


if __name__ == '__main__':
    unittest.main()
