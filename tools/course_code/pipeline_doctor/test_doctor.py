import random
import unittest

import doctor as D


class DoctorTests(unittest.TestCase):
    def fresh(self, approver=lambda n, a: True):
        db = D.make_db()
        return db, D.Tools(db, approver)

    def test_every_kind_reaches_expected_outcome(self):
        db, tools = self.fresh()
        for job, kind, _ in D.INCIDENTS:
            D.run_agent(tools, job, random.Random(0))
            self.assertTrue(D.grade(db, job, kind), job)

    def test_invalid_arguments_rejected_before_approval(self):
        _, tools = self.fresh()
        self.assertIn('error', tools.call('rerun', job=3))
        self.assertEqual(tools.approvals, 0)

    def test_reads_need_no_approval(self):
        _, tools = self.fresh(approver=lambda n, a: False)
        self.assertEqual(tools.call('get_run', job='billing_gold')['status'], 'failed')
        self.assertEqual(tools.approvals, 0)

    def test_rejection_hands_over(self):
        db, tools = self.fresh(approver=lambda n, a: n != 'dedupe_staging')
        D.run_agent(tools, 'billing_gold', random.Random(0))
        self.assertEqual(db.execute("SELECT team FROM tickets").fetchone()[0], 'data-platform')

    def test_resume_does_not_repeat_writes(self):
        db, tools = self.fresh()
        cps, trace = {}, []
        with self.assertRaises(RuntimeError):
            D.run_agent(tools, 'usage_gold', random.Random(0), checkpoints=cps, crash_after=3, trace=trace)
        D.run_agent(tools, 'usage_gold', random.Random(0), checkpoints=cps, trace=trace)
        self.assertEqual(sum(t[1] == 'dedupe_staging' for t in trace), 1)
        self.assertTrue(D.grade(db, 'usage_gold', 'dupes'))

    def test_budget_caps_steps(self):
        _, tools = self.fresh()
        out = D.run_agent(tools, 'billing_gold', random.Random(0), slip=1.0, budget=5)
        self.assertEqual(out, {'status': 'budget', 'steps': 5})

    def test_slips_lower_pass_hat_k_more_than_pass_at_1(self):
        clean, slipped = D.evaluate(slip=0.0), D.evaluate(slip=0.25)
        self.assertEqual(clean['pass^k'], 1.0)
        self.assertLess(slipped['pass^k'], slipped['pass@1'])


if __name__ == '__main__':
    unittest.main()
