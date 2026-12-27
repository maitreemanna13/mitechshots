import unittest

import dataops as D


class DataOpsTests(unittest.TestCase):
    def test_month_is_deterministic(self):
        self.assertEqual(D.make_month(), D.make_month())
        roots, events = D.make_month()
        self.assertEqual(len(roots), sum(spec[4] for spec in D.ROOTS.values()))
        self.assertGreater(len(events), len(roots))

    def test_correlator_removes_most_duplicates(self):
        a, b = D.run('supervisor + 4 specialists'), D.run('+ incident correlator')
        self.assertEqual(a['duplicates'], a['events'] - a['roots'])
        self.assertLess(b['duplicates'], a['duplicates'] / 4)

    def test_specialists_beat_generalist(self):
        g, s = D.run('single generalist agent'), D.run('supervisor + 4 specialists')
        self.assertGreater(s['resolved'], g['resolved'])
        self.assertLess(s['tokens'], g['tokens'])

    def test_verifier_cuts_wrong_actions_at_cost_of_escalations(self):
        c, v = D.run('+ incident correlator'), D.run('+ verifier and risk approvals')
        self.assertLess(v['wrong'], c['wrong'] / 5)
        self.assertGreater(v['escalations'], c['escalations'])

    def test_down_specialist_escalates_not_guesses(self):
        m0 = D.run('+ verifier and risk approvals')
        m1 = D.run('+ verifier and risk approvals', down=('cost',), down_share=1.0)
        self.assertGreaterEqual(m1['escalations'], m0['escalations'])
        self.assertLessEqual(m1['wrong'], m0['wrong'] + 1)

    def test_every_design_saves_human_time(self):
        base = D.manual_hours()
        for name in D.DESIGNS:
            self.assertLess(D.run(name)['human_hours'], base)


if __name__ == '__main__':
    unittest.main()
