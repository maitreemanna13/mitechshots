import copy
import unittest

import stories as S


class StoryTests(unittest.TestCase):
    def setUp(self):
        self.saved = copy.deepcopy(S.STORIES)

    def tearDown(self):
        S.STORIES.clear()
        S.STORIES.update(self.saved)

    def test_best_each_overuses(self):
        self.assertGreater(max(S.reuse(S.best_each()).values()), S.MAX_USES)

    def test_assign_respects_cap(self):
        self.assertLessEqual(max(S.reuse(S.assign()).values()), S.MAX_USES)

    def test_cap_costs_nothing_here(self):
        self.assertEqual(S.strength(S.assign()), S.strength(S.best_each()))

    def test_gap_is_inclusion(self):
        self.assertEqual(S.gaps(S.assign()), ['inclusion'])

    def test_new_stories_close_gaps(self):
        S.STORIES['S9 made hiring panels fairer'] = {'inclusion': 3, 'hiring': 2}
        self.assertEqual(S.gaps(S.assign()), [])


if __name__ == '__main__':
    unittest.main()
