import unittest

import budget as B


class BudgetTests(unittest.TestCase):
    def test_worked_example(self):
        d = B.design('medium', 5, False)
        self.assertEqual(d['tokens_in'], 2410)
        self.assertAlmostEqual(d['cost'], 2410 * 0.8e-6 + 150 * 4e-6)

    def test_recall_rises_with_k_and_rerank(self):
        self.assertLess(B.recall(3, False), B.recall(5, False))
        self.assertLess(B.recall(5, False), B.recall(5, True))
        self.assertLessEqual(B.recall(20, True), 0.98)

    def test_cheapest_feasible(self):
        _, best = B.search()
        self.assertEqual((best['model'], best['k'], best['rerank']), ('medium', 5, True))

    def test_reranker_cheaper_than_more_chunks(self):
        self.assertLess(B.design('medium', 5, True)['cost'], B.design('medium', 8, False)['cost'])

    def test_agent_needs_relaxed_limits(self):
        self.assertIsNone(B.search(steps=4)[1])
        self.assertIsNotNone(B.search(steps=4, limits=dict(B.LIMITS, p95_s=10.0, cost=0.03))[1])


if __name__ == '__main__':
    unittest.main()
