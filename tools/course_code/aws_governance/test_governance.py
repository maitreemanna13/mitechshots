import unittest

from aws_local import clients, mock_aws
import governance as G


class Governance(unittest.TestCase):
    def setUp(self):
        self.mock = mock_aws()
        self.mock.start()
        self.lf, self.glue = clients('lakeformation', 'glue')
        G.setup(self.lf, self.glue)

    def tearDown(self):
        self.mock.stop()

    def test_policies_round_trip_through_api(self):
        self.assertEqual(G.policies(self.lf, 'marketing'), [G.GRANTS['marketing']])

    def test_column_tag_overrides_table_tag(self):
        tags = G.effective_tags(self.lf, self.glue, 'claims')
        self.assertEqual(tags['ni_number'], {'domain': 'claims', 'sensitivity': 'pii'})
        self.assertEqual(tags['amount']['sensitivity'], 'internal')

    def test_analyst_never_sees_pii(self):
        cols = G.visible_columns(self.lf, self.glue, 'analyst', 'claims')
        self.assertNotIn('customer_name', cols)
        self.assertNotIn('ni_number', cols)
        self.assertIn('amount', cols)

    def test_domain_blocks_whole_table(self):
        self.assertEqual(G.visible_columns(self.lf, self.glue, 'marketing', 'claims'), [])
        self.assertEqual(G.visible_columns(self.lf, self.glue, 'marketing', 'policies'), ['product'])

    def test_row_filter(self):
        cols, rows = G.query(self.lf, self.glue, 'claims-ops', 'claims', G.claims_rows())
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(r['region'] == 'UK-North' for r in rows))
        self.assertIn('ni_number', cols)

    def test_untagged_column_leaks_until_tagged(self):
        G.add_column(self.glue, 'claims', 'phone')
        self.assertIn('phone', G.visible_columns(self.lf, self.glue, 'analyst', 'claims'))
        self.assertEqual(G.pii_suspects(self.lf, self.glue, 'claims'), ['phone'])
        G.tag_column(self.lf, 'claims', 'phone', 'pii')
        self.assertNotIn('phone', G.visible_columns(self.lf, self.glue, 'analyst', 'claims'))

    def test_matches_needs_every_key(self):
        self.assertFalse(G.matches({'domain': ['claims'], 'sensitivity': ['public']},
                                   {'domain': 'claims', 'sensitivity': 'pii'}))


if __name__ == '__main__':
    unittest.main()
