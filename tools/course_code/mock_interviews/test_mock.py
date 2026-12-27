import unittest

import mock as K


class MockTests(unittest.TestCase):
    def test_plan_is_45_minutes(self):
        self.assertEqual(sum(t for _, t in K.PLAN), 45)

    def test_timing_flags(self):
        cov, flags = K.timing(K.MOCKS['Rina, week 1'])
        self.assertEqual(cov, 56)
        self.assertIn('skipped estimates', flags)

    def test_progression(self):
        verdicts = [K.verdict(K.rubric(m)) for m in K.MOCKS.values()]
        self.assertEqual(verdicts, ['not yet', 'hire signal', 'strong hire signal'])

    def test_rubric_bounds(self):
        for m in K.MOCKS.values():
            self.assertTrue(all(1 <= v <= 4 for v in K.rubric(m).values()))

    def test_feedback_targets_weakest(self):
        fb = K.feedback(K.rubric(K.MOCKS['Rina, week 2']))
        self.assertEqual([d for d, _ in fb], ['failure modes', 'trade-offs'])
        self.assertEqual(K.feedback(K.rubric(K.MOCKS['Rina, week 3'])), [])


if __name__ == '__main__':
    unittest.main()
