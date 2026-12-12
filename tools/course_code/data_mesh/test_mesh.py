import unittest
from governance import readers, review
from products import PRODUCTS, build


class Mesh(unittest.TestCase):
    def test_each_rule_finds_its_case(self):
        found = review(build(), PRODUCTS)
        self.assertEqual(found['orders.daily_sales'], [])
        self.assertEqual(found['stock.levels'], ['no owner'])
        self.assertEqual(len(found['loyalty.members']), 2)
        self.assertIn('tmp.cost_upload', found['finance.margin'][0])

    def test_hidden_personal_data_is_found(self):
        hidden = {'x': {**PRODUCTS['loyalty.members'], 'personal': ['member_no'], 'fresh_hours': 99}}
        self.assertIn('personal columns not declared: email', review(build(), hidden)['x'])

    def test_domains_cannot_be_joined_without_a_shared_id(self):
        q = 'SELECT count(*) FROM daily_sales s JOIN members m ON m.{} = s.customer_id'
        self.assertEqual(build().execute(q.format('member_no')).fetchone()[0], 0)
        self.assertEqual(build(True).execute(q.format('customer_id')).fetchone()[0], 3)

    def test_readers(self):
        self.assertEqual(readers(PRODUCTS, 'orders.daily_sales'), ['finance.margin'])


if __name__ == '__main__':
    unittest.main()
