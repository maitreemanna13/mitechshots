import unittest

import runbook as R


class Runbook(unittest.TestCase):
    def test_parallel_steps(self):
        s = R.schedule(R.STRATEGIES['CDC, short freeze'])
        self.assertEqual(s['start reverse CDC'][0], s['switch connections'][0])
        self.assertEqual(s['smoke test'], (60, 75))

    def test_downtime(self):
        self.assertEqual(R.downtime(R.STRATEGIES['big bang (offline copy)']), 405)
        self.assertEqual(R.downtime(R.STRATEGIES['CDC, short freeze']), 75)
        self.assertEqual(R.downtime(R.STRATEGIES['CDC, reports first']), 75)  # read-only step is outside the freeze

    def test_go_no_go(self):
        self.assertFalse(R.go_no_go(R.STRATEGIES['big bang (offline copy)'])[3])
        self.assertTrue(R.go_no_go(R.STRATEGIES['CDC, short freeze'])[3])

    def test_rollback_grows_with_progress(self):
        steps = R.STRATEGIES['CDC, short freeze']
        self.assertEqual(R.rollback(steps, 'reconcile'), 5)
        self.assertEqual(R.rollback(steps, 'smoke test'), 30)

    def test_reverse_cdc(self):
        self.assertEqual(R.after_go_live(48, True), 0)
        self.assertEqual(R.after_go_live(2, False), 1200)


if __name__ == '__main__':
    unittest.main()
