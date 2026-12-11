"""Tests for group_model.py.  Run: python -m unittest test_group_model.py"""
import unittest

from group_model import Broker, moved, range_assign, round_robin_assign, run_with_crash, sticky_assign

TOPICS = {'a': 6, 'b': 6}
THREE, FOUR = ['c1', 'c2', 'c3'], ['c1', 'c2', 'c3', 'c4']


def every_partition_once(assignment):
    tps = [tp for v in assignment.values() for tp in v]
    return len(tps) == len(set(tps)) == 12


class AssignorTests(unittest.TestCase):
    def test_all_assignors_cover_each_partition_once(self):
        for fn in (range_assign, round_robin_assign):
            self.assertTrue(every_partition_once(fn(FOUR, TOPICS)))
        self.assertTrue(every_partition_once(sticky_assign(FOUR, TOPICS, {})))

    def test_range_is_uneven_across_topics(self):
        sizes = sorted(len(v) for v in range_assign(FOUR, TOPICS).values())
        self.assertEqual(sizes, [2, 2, 4, 4])

    def test_more_consumers_than_partitions_leaves_idle(self):
        r = range_assign([f'c{i}' for i in range(7)], {'a': 6})
        self.assertEqual(sum(1 for v in r.values() if not v), 1)

    def test_sticky_is_balanced_and_moves_least(self):
        before = sticky_assign(THREE, TOPICS, {})
        after = sticky_assign(FOUR, TOPICS, before)
        self.assertEqual(sorted(len(v) for v in after.values()), [3, 3, 3, 3])
        self.assertEqual(moved(before, after), 3)       # the minimum: the new member needs 3
        self.assertLess(moved(before, after), moved(round_robin_assign(THREE, TOPICS),
                                                    round_robin_assign(FOUR, TOPICS)))

    def test_sticky_after_member_leaves_keeps_survivors(self):
        before = sticky_assign(FOUR, TOPICS, {})
        after = sticky_assign(THREE, TOPICS, before)
        for m in THREE:
            self.assertTrue(set(before[m]) <= set(after[m]))


class DeliveryTests(unittest.TestCase):
    RECORDS = [f'r{i}' for i in range(10)]

    def test_at_most_once_loses(self):
        sink = run_with_crash(self.RECORDS, 'at-most-once', 6)
        self.assertNotIn('r6', sink)
        self.assertEqual(len(sink), len(set(sink)))

    def test_at_least_once_duplicates(self):
        sink = run_with_crash(self.RECORDS, 'at-least-once', 6)
        self.assertEqual(set(sink), set(self.RECORDS))
        self.assertEqual(sink.count('r6'), 2)

    def test_idempotent_sink_exactly_once_effect(self):
        self.assertEqual(run_with_crash(self.RECORDS, 'idempotent', 6), self.RECORDS)

    def test_idempotent_producer(self):
        for idem, expected in ((False, 3), (True, 2)):
            b = Broker(idem)
            b.write(1, 0, 'x')
            b.write(1, 1, 'y')
            b.write(1, 1, 'y')
            self.assertEqual(len(b.log), expected)


if __name__ == '__main__':
    unittest.main()
