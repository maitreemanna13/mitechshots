import unittest

import framework as F


class FrameworkTest(unittest.TestCase):
    def setUp(self):
        self.live, self.results = F.run()

    def test_where_each_change_stopped(self):
        self.assertEqual(F.caught_by(self.results), {
            'PR-301': '-', 'PR-302': 'policy and secret scan', 'PR-303': 'contract check',
            'PR-304': 'deploy test + data tests', 'PR-305': '-', 'PR-306': 'post-switch checks'})
        self.assertEqual(self.live, '1.6.0')

    def test_four_eyes(self):
        lone = dict(F.CHANGES[0], second_approver=None)
        _, res = F.run([lone])
        self.assertEqual((res[0]['outcome'], res[0]['stopped_at']), ('stopped', 'approval'))

    def test_summary_and_reconcile(self):
        s = F.summary(self.results)
        self.assertEqual((s['prod deployments'], s['rolled back'], s['defects that escaped']), (3, 1, 1))
        self.assertEqual(F.reconcile(self.results), [('PR-305', -0.015)])
        live, fix = F.run([F.FIX], start_version=self.live)
        self.assertEqual((live, fix[0]['outcome']), ('1.6.1', 'released'))

    def test_artefact_is_stable(self):
        self.assertEqual(F.artefact(F.CHANGES[0]), F.artefact(dict(F.CHANGES[0])))
        self.assertEqual(len(F.artefact(F.CHANGES[0])), 12)


if __name__ == '__main__':
    unittest.main()
