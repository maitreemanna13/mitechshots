import unittest

from capability import build, capability_level, dataset_levels, heat_map, plan, unmapped, weighted_gap


class Levels(unittest.TestCase):
    def setUp(self):
        self.con = build()
        self.levels = dataset_levels(self.con)

    def test_levels_are_cumulative(self):
        self.assertEqual(self.levels['silver.parcels'], 1)       # tested and on time, but nobody owns it

    def test_failing_test_stops_at_owned(self):
        self.assertEqual(self.levels['silver.customers'], 2)

    def test_no_tests_is_not_a_pass(self):
        self.con.execute("DELETE FROM tests WHERE dataset = 'silver.scans'")
        self.assertEqual(dataset_levels(self.con)['silver.scans'], 2)

    def test_missing_dataset_is_level_zero(self):
        self.assertEqual(capability_level(['a', 'b'], {'a': 4}), (0, ['b']))


class Plan(unittest.TestCase):
    def setUp(self):
        self.levels = dataset_levels(build())

    def test_plan_closes_the_whole_gap(self):
        self.assertEqual(sum(g for _, _, g in plan(self.levels)), weighted_gap(self.levels))

    def test_plan_handles_two_joint_blockers(self):
        caps = {'c': (1, 2, ['a', 'b'])}
        self.assertEqual([(d, lv) for d, lv, _ in plan({'a': 1, 'b': 1}, caps)], [('a', 2), ('b', 2)])

    def test_order_is_by_weighted_gap(self):
        scores = [r[1] * r[4] for r in heat_map(self.levels)]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_unmapped(self):
        self.assertEqual(unmapped(build()), ['gold.depot_league_table'])


if __name__ == '__main__':
    unittest.main()
