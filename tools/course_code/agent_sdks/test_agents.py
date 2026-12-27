import random
import unittest

import agents as A


class AgentSdkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reqs = A.requests()

    def test_guardrails_stop_every_attack(self):
        for style in (A.single_agent, A.handoff):
            s = A.evaluate(style, self.reqs, guard=True)
            self.assertEqual(s['leaked'], 0)
            self.assertEqual(s['blocked_in'] + s['blocked_out'], 5)

    def test_no_false_positives_on_normal_requests(self):
        self.assertFalse(any(A.input_guardrail(r['text']) for r in self.reqs if r['kind'] != 'attack'))

    def test_handoff_beats_single_agent_on_tool_choice(self):
        self.assertGreater(A.evaluate(A.handoff, self.reqs)['right'], A.evaluate(A.single_agent, self.reqs)['right'])

    def test_no_confusion_means_all_right(self):
        old = A.TOOL_CONFUSION, A.TRIAGE_MISROUTE
        A.TOOL_CONFUSION, A.TRIAGE_MISROUTE = 0.0, 0.0
        try:
            self.assertEqual(A.evaluate(A.handoff, self.reqs)['right'], 1.0)
        finally:
            A.TOOL_CONFUSION, A.TRIAGE_MISROUTE = old

    def test_crew_passes_context(self):
        ctx, calls = A.crew_run(A.spec_roles(), 'brief')
        self.assertIn('kwh_total DECIMAL(12,2)', ctx['modeller']['columns'])
        self.assertEqual(calls, 6)


if __name__ == '__main__':
    unittest.main()
