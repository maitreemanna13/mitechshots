import random
import unittest

import planner as P


class PlannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = P.jobs(n=30)

    def test_static_plan_duplicates_loaded_dates(self):
        s = P.evaluate(P.static_plan, self.js)
        loaded = sum(v == 'loaded' for j in self.js for v in j['dates'].values())
        self.assertEqual(s['dup'], loaded)

    def test_patterns_are_perfect_without_slips(self):
        for fn in (P.plan_execute, P.react, P.reflect):
            self.assertEqual(P.evaluate(fn, self.js, slip=0.0)['success'], 1.0)

    def test_reflection_not_worse_than_base(self):
        for base, fn in (('react', P.react), ('plan', P.plan_execute)):
            self.assertGreaterEqual(P.evaluate(P.reflect, self.js, base=base)['success'],
                                    P.evaluate(fn, self.js)['success'])

    def test_plan_uses_fewer_model_calls_than_react(self):
        self.assertLess(P.evaluate(P.plan_execute, self.js)['calls'], P.evaluate(P.react, self.js)['calls'])

    def test_drift_needs_fix_before_load(self):
        wh = P.Warehouse({d: 'drift' for d in P.DATES})
        self.assertTrue(wh.load(P.DATES[0]).startswith('error'))
        wh.fix_cast(P.DATES[0])
        self.assertEqual(wh.load(P.DATES[0]), 'ok')

    def test_budget_stops_react(self):
        r = P.react(self.js[0], random.Random(1), slip=0.0, max_steps=2)
        self.assertLessEqual(r['calls'], 3)


if __name__ == '__main__':
    unittest.main()
