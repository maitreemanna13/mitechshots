import unittest

import defence as D


class DefenceTests(unittest.TestCase):
    def test_reference_or_better_has_no_risk(self):
        rows = {r[3]: r[0] for r in D.challenge_risk()}
        self.assertEqual(rows['security'], 0)
        self.assertEqual(rows['lock-in'], 0)

    def test_risk_formula(self):
        rows = [r for r in D.challenge_risk() if r[1] == 'Head of Trading']
        self.assertEqual(rows[0][0], 3 * 3 * 2)

    def test_preparation_respects_budget_and_reduces_risk(self):
        prev = D.total_risk()
        for hours in (5, 10, 20):
            claims, used, _ = D.prepare(hours)
            self.assertLessEqual(used, hours)
            self.assertLessEqual(D.total_risk(claims), prev)
            prev = D.total_risk(claims)
        self.assertEqual(prev, 0)

    def test_greedy_starts_with_cheapest_big_win(self):
        _, _, done = D.prepare(2)
        self.assertEqual(done, [('cost', 'reference', 2)])

    def test_answer_first(self):
        self.assertEqual(D.answer_first(D.OUTLINE_GOOD), 1)
        self.assertGreater(D.answer_first(D.OUTLINE_BAD), 5)
        self.assertIsNone(D.answer_first(['background', 'design']))


if __name__ == '__main__':
    unittest.main()
