import unittest
from contexts import CONTEXT_MAP, active, change_impact, contexts_in, translate


class Contexts(unittest.TestCase):
    def test_three_definitions(self):
        self.assertEqual([len(active(c)) for c in ('sales', 'billing', 'support')], [5, 5, 3])

    def test_mixed_table(self):
        self.assertEqual(sorted(contexts_in(['customer_id', 'account_balance', 'open_tickets'])), ['billing', 'sales', 'support'])
        self.assertEqual(list(contexts_in(['invoice_id', 'payment_due'])), ['billing'])

    def test_translation(self):
        self.assertEqual(translate('ID=4;ST=2;CUSTTYP=B2'), {'customer_id': 'P04', 'status': 'customer', 'kind': 'business'})
        with self.assertRaises(ValueError):
            translate('ID=11;ST=7;CUSTTYP=B1')

    def test_impact(self):
        impact = change_impact('billing', CONTEXT_MAP)
        self.assertEqual(len(impact), 3)
        self.assertEqual(sum('translation' in p for p in impact), 1)


if __name__ == '__main__':
    unittest.main()
