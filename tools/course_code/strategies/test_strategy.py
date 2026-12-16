import unittest

import strategy as S


class Strategy(unittest.TestCase):
    def test_rules(self):
        got = {w['name']: S.choose(w)[0] for w in S.WORKLOADS}
        self.assertEqual(got['legacy fraud rules'], 'retire')
        self.assertEqual(got['mainframe policy feed'], 'retain')
        self.assertEqual(got['marketing campaign tool'], 'repurchase')
        self.assertEqual(got['claims warehouse'], 'refactor')

    def test_rule_order(self):
        w = {'used': False, 'onprem': True, 'saas': True, 'value': 1, 'change': True, 'complexity': 5}
        self.assertEqual(S.choose(w)[0], 'retire')  # unused beats everything

    def test_penalty_only_after_exit(self):
        c = S.cumulative('refactor directly')
        self.assertEqual(c[11], 900 + 12 * 120)
        self.assertEqual(c[14] - c[11], 3 * (120 + 60))

    def test_breakevens(self):
        self.assertEqual(S.breakeven('rehost, then refactor', 'refactor directly'), 13)
        self.assertIsNone(S.breakeven('rehost, then refactor', 'rehost only'))
        self.assertEqual(S.breakeven('rehost, then refactor', 'rehost only', 60), 43)

    def test_later_exit_changes_answer(self):
        self.assertLess(S.cumulative('refactor directly', exit_month=18)[35],
                        S.cumulative('rehost, then refactor', exit_month=18)[35])


if __name__ == '__main__':
    unittest.main()
