import unittest

import capstone as C


class CapstoneTests(unittest.TestCase):
    def test_weights_sum_to_100(self):
        self.assertEqual(sum(C.WEIGHTS.values()), 100)

    def test_perfect_and_empty(self):
        self.assertEqual(C.weighted({k: 4 for k in C.WEIGHTS}), 100.0)
        self.assertEqual(C.grade({})[1], 'fail (gate)')

    def test_gate_overrides_score(self):
        sub = {k: 4 for k in C.WEIGHTS}
        sub['security'] = 1
        self.assertGreater(C.weighted(sub), C.DISTINCTION)
        self.assertEqual(C.grade(sub)[1], 'fail (gate)')

    def test_balanced_passes_extremes_fail(self):
        self.assertEqual(C.grade(C.SUBMISSIONS['balanced'])[1], 'pass')
        self.assertTrue(C.grade(C.SUBMISSIONS['code-first'])[1].startswith('fail'))
        self.assertTrue(C.grade(C.SUBMISSIONS['slides-first'])[1].startswith('fail'))

    def test_improvement_fixes_gates_first(self):
        plan, new = C.best_improvement(C.SUBMISSIONS['code-first'], 20, C.HOURS_PER_LEVEL)
        self.assertEqual(set(plan[:2]), {'adrs', 'security'})
        self.assertEqual(C.failed_gates(new), [])

    def test_improvement_respects_budget(self):
        plan, _ = C.best_improvement(C.SUBMISSIONS['slides-first'], 20, C.HOURS_PER_LEVEL)
        self.assertLessEqual(sum(C.HOURS_PER_LEVEL[k] for k in plan), 20)


if __name__ == '__main__':
    unittest.main()
