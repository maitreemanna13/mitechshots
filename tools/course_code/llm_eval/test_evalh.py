import unittest

import evalh as E


class EvaluationHarness(unittest.TestCase):
    def setUp(self):
        self.items = E.make_items()
        self.v1, self.v2 = E.run(self.items, 'v1 chatty'), E.run(self.items, 'v2 grounded')

    def test_grounding_check(self):
        ctx = 'The orders pipeline runs at 01:00 UTC. It is built with dbt.'
        self.assertEqual(E.unsupported('The orders pipeline runs at 01:00 UTC.', ctx), [])
        self.assertEqual(E.unsupported('It is built with Dagster.', ctx)[0][1], ['Dagster'])
        self.assertEqual(E.unsupported('It runs at 07:00 UTC.', ctx)[0][1], ['07:00'])

    def test_detector_has_misses_and_false_alarms(self):
        tp, fn, fp, missed = E.detector_quality(self.v1)
        self.assertEqual((tp, fn, fp), (24, 1, 2))
        self.assertEqual(missed, ['Users are very happy with it.'])

    def test_versions_and_bootstrap(self):
        s1, s2 = E.summary(self.v1), E.summary(self.v2)
        self.assertAlmostEqual(s1['hallucination rate (true)'], 25 / 72)
        self.assertAlmostEqual(s2['abstained when not in context'], 10 / 12)
        lo, hi = E.bootstrap_diff(self.v1, self.v2, E.correct_rate)
        self.assertTrue(lo < 0 < hi)
        lo, hi = E.bootstrap_diff(self.v1, self.v2, E.hallucination_rate)
        self.assertTrue(hi < 0)

    def test_judges_and_gate(self):
        self.assertEqual(E.judge_study(self.v1, self.v2, E.naive_judge), (36, 6, 13, 25))
        self.assertEqual(E.judge_study(self.v1, self.v2, E.rubric_judge), (36, 34, 34, 34))
        s1, s2 = E.summary(self.v1), E.summary(self.v2)
        self.assertEqual(E.release_gate(s1, s1)[0], 'FAIL')
        self.assertEqual(E.release_gate(s1, s2), ('PASS', []))


if __name__ == '__main__':
    unittest.main()
