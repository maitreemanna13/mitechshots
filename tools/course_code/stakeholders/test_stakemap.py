import unittest

import stakemap as S


class StakeMapTests(unittest.TestCase):
    def test_quadrants(self):
        self.assertEqual(S.quadrant(5, 5), 'manage closely')
        self.assertEqual(S.quadrant(5, 1), 'keep satisfied')
        self.assertEqual(S.quadrant(1, 5), 'keep informed')
        self.assertEqual(S.quadrant(1, 1), 'monitor')

    def test_plans_respect_capacity_and_splits(self):
        for chosen, used in (S.plan_by(lambda r: -r[5]), S.plan_by(None, musts_first=True)):
            ids = {r[0] for r in chosen}
            self.assertLessEqual(used, S.CAPACITY)
            self.assertFalse({'R6', 'R6a'} <= ids)

    def test_aligned_plan_ships_all_must_haves(self):
        chosen, _ = S.plan_by(None, musts_first=True)
        ids = {r[0] for r in chosen}
        self.assertTrue(all(r[0] in ids for r in S.REQUIREMENTS if r[4]))

    def test_technical_plan_is_blocked(self):
        chosen, _ = S.plan_by(lambda r: -r[5])
        ok, _, blocked = S.approval(S.projected_support(chosen))
        self.assertFalse(ok)
        self.assertIn('CRO', blocked)

    def test_aligned_plan_is_approved_with_more_value(self):
        tech, _ = S.plan_by(lambda r: -r[5])
        aligned, _ = S.plan_by(None, musts_first=True)
        self.assertTrue(S.approval(S.projected_support(aligned))[0])
        self.assertGreater(sum(r[2] for r in aligned), sum(r[2] for r in tech))

    def test_support_is_clamped(self):
        support = S.projected_support([])
        self.assertTrue(all(-2 <= v <= 2 for v in support.values()))


if __name__ == '__main__':
    unittest.main()
