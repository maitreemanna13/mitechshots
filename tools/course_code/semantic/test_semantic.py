import unittest
from semantic import build, compile_query, share_vs_replicate


class SemanticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = build(n_orders=20_000)

    def answer(self, metrics, dims=(), where=None, consumer='analyst'):
        sql, params, src = compile_query(metrics, dims, where, consumer)
        return self.db.execute(sql, params).fetchall(), src

    def test_routing_gives_the_same_answer_as_the_base_table(self):
        rows, src = self.answer(['revenue', 'orders', 'aov'], ['region'])
        self.assertEqual(src, 'agg_daily')
        base = self.db.execute('SELECT region, SUM(amount), COUNT(*), SUM(amount) * 1.0 / COUNT(*) '
                               'FROM orders GROUP BY region ORDER BY region').fetchall()
        for got, want in zip(rows, base):
            self.assertEqual(got[0], want[0])
            for g, w in zip(got[1:], want[1:]):
                self.assertAlmostEqual(g, w, places=6)

    def test_distinct_counts_go_to_the_base_table(self):
        self.assertEqual(self.answer(['customers'], ['region'])[1], 'orders')
        self.assertEqual(self.answer(['revenue'], ['customer_id'])[1], 'orders')

    def test_policy_cannot_be_bypassed(self):
        rows, _ = self.answer(['revenue'], ['region'], consumer='partner_north')
        self.assertEqual([r[0] for r in rows], ['north'])
        rows, _ = self.answer(['revenue'], [], where={'region': "south' OR '1'='1"}, consumer='partner_north')
        self.assertEqual(rows, [(None,)])

    def test_unknown_names_refused(self):
        with self.assertRaises(KeyError):
            compile_query(['margin'])
        with self.assertRaises(KeyError):
            compile_query(['revenue'], ['email'])
        with self.assertRaises(PermissionError):
            compile_query(['revenue'], consumer='stranger')

    def test_share_vs_replicate_break_even(self):
        share, repl = share_vs_replicate(2, 75, 150)
        self.assertEqual(share, repl)


if __name__ == '__main__':
    unittest.main()
