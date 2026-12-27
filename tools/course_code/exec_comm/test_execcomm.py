import unittest

import execcomm as E


class ExecCommTests(unittest.TestCase):
    def test_syllables(self):
        self.assertEqual(E.syllables('data'), 2)
        self.assertEqual(E.syllables('approve'), 2)
        self.assertEqual(E.syllables('the'), 1)

    def test_executive_draft_scores_better(self):
        a, b = E.analyse(E.DRAFT_TECHNICAL), E.analyse(E.DRAFT_EXECUTIVE)
        self.assertGreater(b['reading ease'], a['reading ease'] + 20)
        self.assertLess(b['jargon per 100 words'], a['jargon per 100 words'])
        self.assertTrue(b['ask in first sentence'])
        self.assertFalse(a['ask in first sentence'])
        self.assertLess(b['first business number at word'], a['first business number at word'])

    def test_business_units(self):
        self.assertEqual(E.analyse('We save 1.1m and 3 days.')['business numbers'], 2)

    def test_rag(self):
        self.assertEqual(E.rag(0, 0, 1), 'green')
        self.assertEqual(E.rag(1, 0, 1), 'amber')
        self.assertEqual(E.rag(3, 0, 1), 'red')

    def test_status_worst_first(self):
        worst, lines = E.status({'late_regulatory_reports': 3, 'open_high_risks': 1})
        self.assertEqual(worst, 'red')
        self.assertEqual(lines[0][0], 'red')

    def test_headline(self):
        self.assertTrue(E.headline('amber', [('amber', 'Spend +4% against budget')]).startswith('Overall AMBER: spend'))


if __name__ == '__main__':
    unittest.main()
