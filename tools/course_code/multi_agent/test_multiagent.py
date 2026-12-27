import unittest

import multiagent as M


class MultiAgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ts = M.tables()

    def test_latency_falls_with_workers(self):
        times = [M.orchestrated(self.ts, w)['seconds'] for w in (2, 4, 8)]
        self.assertEqual(times, sorted(times, reverse=True))
        self.assertLess(times[0], M.single_agent(self.ts)['seconds'])

    def test_many_workers_cost_more_tokens(self):
        self.assertGreater(M.orchestrated(self.ts, 8)['tokens'], M.single_agent(self.ts)['tokens'])

    def test_chain_compounds_and_verifier_helps(self):
        a, _ = M.chain(5, 0.95)
        b, _ = M.chain(5, 0.95, verify=0.8)
        self.assertLess(a, 0.85)
        self.assertGreater(b, a)

    def test_table_ownership_has_no_conflicts(self):
        for w in (2, 3, 4, 6):
            self.assertEqual(M.split_conflicts(self.ts, w, 'table'), 0)

    def test_summary_limit_loses_findings(self):
        self.assertLess(M.summary_recall(self.ts, 4, 2), 1.0)
        self.assertEqual(M.summary_recall(self.ts, 4, 100), 1.0)

    def test_correlation_reduces_vote_gain(self):
        gain_ind = M.vote(5, 0.8, 0.0) - M.vote(1, 0.8, 0.0)
        gain_cor = M.vote(5, 0.8, 0.15) - M.vote(1, 0.8, 0.15)
        self.assertGreater(gain_ind, gain_cor)


if __name__ == '__main__':
    unittest.main()
