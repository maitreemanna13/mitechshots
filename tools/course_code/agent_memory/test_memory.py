import random
import unittest

import memory as M


class MemoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ss = [M.session(s) for s in range(10)]

    def test_full_history_is_always_right(self):
        self.assertEqual(M.evaluate(M.full_history, self.ss)['right'], 1.0)

    def test_window_forgets_early_facts(self):
        r = M.evaluate(M.window, self.ss, budget=1500)
        self.assertGreater(r['unknown'], 0)
        self.assertEqual(r['stale'], 0)

    def test_perfect_summary_and_state_are_exact(self):
        self.assertEqual(M.evaluate(M.rolling_summary, self.ss, keep=1.0, overwrite=1.0)['right'], 1.0)
        self.assertEqual(M.evaluate(M.structured_state, self.ss, extract=1.0)['right'], 1.0)

    def test_state_context_is_bounded(self):
        r = M.evaluate(M.structured_state, self.ss)
        self.assertLess(r['end_tokens'], M.evaluate(M.full_history, self.ss)['end_tokens'] / 5)

    def test_scoped_recall_never_crosses_teams(self):
        for t, _ in M.recall('schema drift column', team='billing-data', k=5):
            self.assertEqual(t, 'billing-data')

    def test_truth_reflects_updates(self):
        s = M.session(3)
        changed = [(p['n'], k, v) for p in s for k, v in p['facts'].items() if p['n'] > 20]
        n, k, v = changed[0]
        later = [p for p in s if p['question'] == k and p['n'] > n]
        for p in later:
            self.assertNotEqual(p['truth'], M.FACTS[k][0])


if __name__ == '__main__':
    unittest.main()
