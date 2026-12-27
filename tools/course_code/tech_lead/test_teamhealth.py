import unittest

import teamhealth as T


class TeamHealthTests(unittest.TestCase):
    def setUp(self):
        self.ch = T.make_quarter()

    def test_quarter_is_deterministic(self):
        self.assertEqual(self.ch, T.make_quarter())
        self.assertEqual(len(self.ch), sum(n for _, n in T.COMPONENTS.values()))

    def test_single_expert_component_has_bus_factor_one(self):
        self.assertEqual(T.bus_factor(self.ch, 'semantic-layer'), 1)
        self.assertEqual(T.knows(self.ch, 'semantic-layer'), {'Hana'})

    def test_bus_factor_counts_people_above_share(self):
        changes = [{'author': a, 'component': 'x'} for a in 'AAAAABBBBC']
        self.assertEqual(T.bus_factor(changes, 'x'), 2)
        self.assertEqual(T.bus_factor(changes, 'x', min_share=0.1), 3)

    def test_rotation_spreads_reviews_and_cuts_lead_time(self):
        rot = T.make_quarter(rotation=True)
        self.assertLess(T.review_concentration(rot)[1], T.review_concentration(self.ch)[1] / 2)
        self.assertLess(T.delivery(rot)[0], T.delivery(self.ch)[0])

    def test_pairing_plan_reaches_two_knowers(self):
        plan = T.pairing_plan(self.ch)
        for comp in T.COMPONENTS:
            learners = {l for c, _, l in plan if c == comp}
            self.assertGreaterEqual(len(T.knows(self.ch, comp) | learners), 2)
        self.assertNotIn('Asha', {l for _, _, l in plan})        # the overloaded reviewer is not asked to learn more

    def test_adr_coverage_returns_rates(self):
        n, cov, f_adr, f_no = T.adr_coverage(self.ch)
        self.assertGreater(n, 0)
        self.assertTrue(0 <= cov <= 1 and f_adr < f_no)


if __name__ == '__main__':
    unittest.main()
