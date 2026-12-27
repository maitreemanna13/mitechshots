import unittest

import mentor as M


class MentorTests(unittest.TestCase):
    def test_coverage_counts_level_three_plus(self):
        self.assertEqual(M.coverage()['cost management'], 0)
        self.assertEqual(M.coverage()['data modelling'], 2)

    def test_gaps(self):
        self.assertEqual(M.gaps(), {'spark tuning': 1, 'streaming': 1, 'cloud security': 1, 'cost management': 2})

    def test_internal_mentors_are_level_four_and_capacity_limited(self):
        load = {}
        for skill, mentor, mentee in M.pairs():
            if mentor in M.TEAM:
                self.assertEqual(M.level(mentor, skill), 4)
                load[mentor] = load.get(mentor, 0) + 1
            self.assertLess(M.level(mentee, skill), 3)
        self.assertTrue(all(n <= M.MAX_MENTEES for n in load.values()))

    def test_external_mentor_when_no_one_can_teach(self):
        mentors = {m for s, m, _ in M.pairs() if s == 'cost management'}
        self.assertEqual(mentors, {M.EXTERNAL['cost management']})

    def test_levels_never_exceed_four(self):
        levels = M.simulate(M.pairs(), 'mentoring + stretch task', quarters=10)
        self.assertTrue(all(x <= 4 for v in levels.values() for x in v))

    def test_mentoring_closes_more_gaps(self):
        plan = M.pairs()
        self.assertGreater(M.expected_runs(plan, 'mentoring + stretch task', trials=200),
                           M.expected_runs(plan, 'course only', trials=200))


if __name__ == '__main__':
    unittest.main()
