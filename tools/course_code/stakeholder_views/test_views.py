import unittest
from model import FLOWS, across_borders, build, coverage, engagement, longest_chain, owners, sources_of


class Views(unittest.TestCase):
    def setUp(self):
        self.con = build()

    def test_sources_are_systems_and_not_steps(self):
        self.assertEqual(sources_of(self.con, 'liquidity report'), ['core PL', 'core UK', 'treasury'])

    def test_only_personal_data_across_borders(self):
        self.assertEqual([r[0] for r in across_borders(self.con)], ['core PL', 'customer model'])
        self.assertEqual(across_borders(self.con)[1][-1], 'MISSING')

    def test_a_flow_without_owner_comes_first(self):
        self.assertEqual(owners(self.con)[0], ('positions > liquidity report', 'NOBODY'))

    def test_longest_chain(self):
        self.assertEqual(longest_chain(self.con, 'liquidity report'), (85, 'core UK > account model > liquidity report'))

    def test_unanswered_and_unasked(self):
        missing, unused = coverage()
        self.assertEqual((len(missing), unused), (1, ['server inventory']))

    def test_a_new_flow_changes_all_views(self):
        con = build(FLOWS + [('core DE', 'account model', 'accounts', 1, 'DE', 'UK', 120, 'DE accounts', None)])
        self.assertIn('core DE', sources_of(con, 'liquidity report'))
        self.assertEqual(longest_chain(con, 'liquidity report')[0], 165)

    def test_engagement(self):
        self.assertEqual(engagement('low', 'low'), 'monitor')


if __name__ == '__main__':
    unittest.main()
