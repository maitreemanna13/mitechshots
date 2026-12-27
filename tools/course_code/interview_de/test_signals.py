import unittest

import signals as S


class SignalTests(unittest.TestCase):
    def test_levels_of_samples(self):
        self.assertEqual([S.level(a)[0] for a in S.ANSWERS.values()], ['below senior', 'senior', 'lead', 'principal'])

    def test_ownership_needs_capital_i(self):
        self.assertIn('ownership', S.found('I designed it.'))
        self.assertNotIn('ownership', S.found('i designed it.'))

    def test_impact_needs_a_number(self):
        self.assertNotIn('impact', S.found('It reduced incidents a lot.'))
        self.assertIn('impact', S.found('It reduced incidents by 40%.'))

    def test_vague_words(self):
        self.assertEqual(S.vague_words('A robust and scalable design.'), ['robust', 'scalable'])

    def test_we_ratio(self):
        self.assertEqual(S.we_ratio('We did it and I led it.'), (1, 1))


if __name__ == '__main__':
    unittest.main()
