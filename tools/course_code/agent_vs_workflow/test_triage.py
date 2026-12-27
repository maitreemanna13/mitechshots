import random
import unittest

import triage as T


class TriageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.incs = T.incidents(n=40)

    def test_workflow_exact_on_known_and_escalates_novel(self):
        for inc in self.incs:
            r = T.workflow(inc)
            if inc['kind'] in T.KNOWN:
                self.assertEqual(r['answer'], inc['truth'])
            else:
                self.assertTrue(r['escalated'])
                self.assertIsNone(r['answer'])

    def test_agent_without_slips_is_always_right(self):
        rnd = random.Random(1)
        for inc in self.incs:
            self.assertEqual(T.agent(inc, rnd, slip=0.0)['answer'], inc['truth'])

    def test_agent_respects_step_budget(self):
        rnd = random.Random(2)
        for inc in self.incs:
            self.assertLessEqual(T.agent(inc, rnd, slip=0.9, max_steps=5)['steps'], 6)

    def test_chatbot_without_evidence_is_poor(self):
        s = T.summary(T.evaluate(T.chatbot, self.incs))
        self.assertLess(s['known'], 0.5)


if __name__ == '__main__':
    unittest.main()
