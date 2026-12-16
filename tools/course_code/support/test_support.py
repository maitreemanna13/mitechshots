import unittest
from support import BUDGET_999, MODELS, business_hours, incidents, run, tco, wait_for_business

BY = {m.name: m for m in MODELS}


class SupportTests(unittest.TestCase):
    def test_business_hours(self):
        self.assertTrue(business_hours(9 * 60))                 # Monday 09:00
        self.assertFalse(business_hours(5 * 24 * 60 + 600))     # Saturday 10:00
        self.assertEqual(wait_for_business(17 * 60), 16 * 60)    # Monday 17:00 to Tuesday 09:00

    def test_incident_mix(self):
        sevs = [s for _, s in incidents()]
        self.assertEqual((sevs.count(1), sevs.count(2), sevs.count(3)), (7, 29, 84))

    def test_on_call_cuts_resolution_time(self):
        self.assertLess(run(BY['24x7 on-call'])['sev 1 minutes'], run(BY['business hours only'])['sev 1 minutes'] / 5)

    def test_hybrid_pages_less(self):
        self.assertLess(run(BY['on-call for sev 1-2'])['out-of-hours pages'], run(BY['24x7 on-call'])['out-of-hours pages'])
        self.assertEqual(run(BY['on-call for sev 1-2'])['sev 1 minutes'], run(BY['24x7 on-call'])['sev 1 minutes'])

    def test_faster_fix_meets_budget(self):
        self.assertGreater(run(BY['24x7 on-call'])['sev 1 minutes'], BUDGET_999)
        self.assertLess(run(BY['24x7 on-call'], fix={1: 30})['sev 1 minutes'], BUDGET_999)

    def test_tco(self):
        self.assertAlmostEqual(tco(8, 120, 0.1), 240)


if __name__ == '__main__':
    unittest.main()
