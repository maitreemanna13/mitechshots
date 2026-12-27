import unittest

import rfp as R


class RfpTests(unittest.TestCase):
    def setUp(self):
        self.rows = R.criterion_scores()

    def test_weights_sum_to_100(self):
        self.assertEqual(sum(w for w, _ in R.CRITERIA.values()), 100)

    def test_cheapest_gets_full_cost_score(self):
        self.assertEqual(self.rows['Vendor C']['three-year cost'], 5)

    def test_knock_out_excludes_vendor_d(self):
        self.assertEqual(R.knocked_out(self.rows)['Vendor D'], ['security and compliance'])
        self.assertNotIn('Vendor D', [v for _, v in R.ranking(self.rows)])

    def test_trimmed_mean_resists_one_biased_rater(self):
        biased = R.with_bias(R.SCORES, 'architect', 'Vendor C', 2)
        self.assertEqual(R.ranking(R.criterion_scores(biased))[0][1], 'Vendor C')
        self.assertEqual(R.ranking(R.criterion_scores(biased, agg=R.trimmed_mean))[0][1], 'Vendor A')

    def test_poc_changes_the_winner(self):
        self.assertEqual(R.ranking(self.rows)[0][1], 'Vendor A')
        self.assertEqual(R.ranking(R.with_poc(self.rows))[0][1], 'Vendor B')

    def test_sensitivity_is_deterministic_and_sums_to_one(self):
        a, b = R.sensitivity(self.rows, trials=300), R.sensitivity(self.rows, trials=300)
        self.assertEqual(a, b)
        self.assertAlmostEqual(sum(a.values()), 1.0)

    def test_disagreement_flags_vendor_b_security(self):
        flagged = [(v, c) for v, c, _ in R.disagreements()]
        self.assertEqual(flagged, [('Vendor B', 'security and compliance')])


if __name__ == '__main__':
    unittest.main()
