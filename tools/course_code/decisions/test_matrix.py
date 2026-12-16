import unittest

import matrix as X


class Matrix(unittest.TestCase):
    def setUp(self):
        self.passed, self.rejected = X.gate(X.OPTIONS)

    def test_gates(self):
        self.assertEqual(self.rejected, {'Self-managed Trino on EC2': ['Lake Formation enforced']})

    def test_ranking(self):
        self.assertEqual([n for _, n in X.score(self.passed)],
                         ['Redshift Serverless', 'Athena', 'Redshift provisioned'])

    def test_ties_are_deterministic(self):
        opts = {'B': {'scores': {c: 3 for c in X.CRITERIA}}, 'A': {'scores': {c: 3 for c in X.CRITERIA}}}
        self.assertEqual([n for _, n in X.score(opts)], ['A', 'B'])

    def test_flip_is_strict(self):
        self.assertEqual(X.flip_point(self.passed, 'cost at our workload'), (0.21, 'Athena'))
        opts = {'A': {'scores': {c: 3 for c in X.CRITERIA}}, 'B': {'scores': {c: 3 for c in X.CRITERIA}}}
        self.assertIsNone(X.flip_point(opts, 'concurrency'))

    def test_costs(self):
        self.assertAlmostEqual(X.athena_month(3000, 2), 878.90625)
        self.assertAlmostEqual(X.serverless_month(10), 900)
        self.assertAlmostEqual(X.athena_month(1, 0.001), X.athena_month(1, 0.01))  # 10 MB minimum

    def test_crossover_consistent(self):
        q = X.crossover(2, 12)
        self.assertAlmostEqual(X.athena_month(q, 2), X.serverless_month(12))

    def test_library(self):
        spark, warehouse = X.run_library()
        self.assertTrue(spark[3].startswith('too close'))
        self.assertEqual(list(warehouse[1]), ['BigQuery'])
        self.assertEqual(warehouse[2][0][1], 'Snowflake on AWS')


if __name__ == '__main__':
    unittest.main()
