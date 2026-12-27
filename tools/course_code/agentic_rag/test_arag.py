import random
import unittest

import arag as A


class AgenticRagTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs, facts, s, g = A.knowledge()
        cls.qs = A.questions(facts, s, g)

    def test_agent_perfect_without_slips(self):
        self.assertEqual(A.evaluate(A.agent, self.qs, self.docs, slip=0.0)['overall'], 1.0)

    def test_agent_never_wrong_only_abstains(self):
        for slip in (0.05, 0.3):
            self.assertEqual(A.evaluate(A.agent, self.qs, self.docs, slip=slip)['wrong'], 0)

    def test_one_shot_answers_unanswerable(self):
        s = A.evaluate(A.one_shot, self.qs, self.docs)
        self.assertEqual(s['by_type']['unanswerable'], 0.0)

    def test_multi_hop_needs_two_searches(self):
        qa = next(q for q in self.qs if q['type'] == 'multi-hop')
        self.assertEqual(A.agent(qa, self.docs, random.Random(0), slip=0.0)['searches'], 2)

    def test_search_always_returns_k(self):
        self.assertEqual(len(A.search(self.docs, 'zzz unrelated words')), 3)


if __name__ == '__main__':
    unittest.main()
