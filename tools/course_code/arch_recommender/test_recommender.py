import unittest

import recommender as R


class Recommender(unittest.TestCase):
    def test_extraction_and_questions(self):
        req = R.extract(R.BRIEFS[4])
        self.assertEqual((req['freshness_seconds'], req['sources'], req['budget_per_month']), (3600, ['events'], None))
        self.assertEqual(R.validate_requirements(req), ([], ['What is the monthly budget?']))
        self.assertEqual(R.extract(R.BRIEFS[0])['residency'], 'eu')

    def test_hard_constraints(self):
        options, rejected, addons = R.score(R.extract(R.BRIEFS[1]))
        self.assertEqual([o['pattern'] for o in options], ['streaming'])
        self.assertEqual(len(rejected), 3)
        self.assertEqual(addons, ['pii-controls'])

    def test_draft_checks_catch_bad_drafts(self):
        ctx = {'client': 'X', 'pattern': 'streaming', 'addons': [], 'freshness_seconds': 5}
        bad = '## Recommendation\nNightly batch with Airflow [kb/streaming].\n## Why\n.\n## Risks\n.\n## Open questions\n.'
        problems = R.check_draft(bad, ctx)
        self.assertIn('Airflow is not part of the chosen pattern', problems)
        self.assertIn('claims batch timing for a seconds-level requirement', problems)
        self.assertEqual(R.check_draft(bad.replace('Nightly batch with Airflow', 'Kafka and Flink'), ctx), [])

    def test_end_to_end_evaluation(self):
        model = R.LocalModel({k: list(v) for k, v in R.FAULTS.items()})
        audit = []
        results = [R.recommend(b, model, audit) for b in R.BRIEFS]
        matches = sum(r['options'][0]['pattern'] == R.EXPERT[r['client']] for r in results)
        self.assertEqual(matches, 6)
        self.assertEqual(sum(r['status'] == 'human review' for r in results), 3)
        self.assertEqual(model.calls, 9)
        self.assertTrue(all(not r['issues'] for r in results))


if __name__ == '__main__':
    unittest.main()
