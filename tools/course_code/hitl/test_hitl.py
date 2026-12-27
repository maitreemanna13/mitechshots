import unittest

import hitl as H


class HitlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ps = H.proposals()

    def test_review_reduces_harm(self):
        auto = H.evaluate(self.ps, H.POLICIES['auto-execute all'])['harm']
        for name in ('rules: prod, delete, grant', 'risk score >= 0.5', 'review everything'):
            self.assertLess(H.evaluate(self.ps, H.POLICIES[name])['harm'], auto)

    def test_fatigue_lowers_catch_rate(self):
        self.assertGreater(H.catch_rate(20), H.catch_rate(100))
        self.assertEqual(H.catch_rate(500), 0.60)

    def test_agent_is_overconfident(self):
        for c, acc in H.calibration(self.ps).items():
            self.assertLess(acc, c)

    def test_recalibration_sends_more_to_review(self):
        pol = H.POLICIES['risk score >= 0.5']
        self.assertGreater(H.evaluate(H.recalibrated(self.ps), pol)['reviews'], H.evaluate(self.ps, pol)['reviews'])

    def test_reads_never_harm(self):
        self.assertEqual(H.IMPACT['read'], 0)


if __name__ == '__main__':
    unittest.main()
