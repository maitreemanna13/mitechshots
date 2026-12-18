import unittest

import rag as R


class RagBasics(unittest.TestCase):
    def setUp(self):
        self.ix = R.Index(R.chunk(R.DOCS))

    def test_retrieval_and_answers(self):
        rows = R.run(R.QUESTIONS, self.ix, 3)
        self.assertEqual(sum(r['hit'] for r in rows), 10)
        self.assertEqual(sum(r['correct'] for r in rows), 10)
        self.assertTrue(all(r['answer']['citation'].startswith(r['gold']) for r in rows))

    def test_context_cost(self):
        small = sum(r['context_tokens'] for r in R.run(R.QUESTIONS, self.ix, 3))
        full = sum(r['context_tokens'] for r in R.run(R.QUESTIONS, self.ix, len(R.DOCS)))
        self.assertGreater(full, 3 * small)

    def test_abstains_out_of_scope(self):
        for q in R.OUT_OF_SCOPE:
            self.assertIsNone(R.answer(q, self.ix.search(q, 3), self.ix.weight)['text'])
        q = R.OUT_OF_SCOPE[0]
        self.assertIsNotNone(R.answer(q, self.ix.search(q, 3), self.ix.weight, min_coverage=0.0)['text'])

    def test_counting_and_routing(self):
        self.assertEqual(R.count_by_metadata(R.DOCS, 'runbook', 'P-101'), ['rb-p101-vibration', 'rb-pump-trip'])
        self.assertEqual(R.route('Is P-101 running right now?'), 'live system tool')
        self.assertEqual(R.route('How many runbooks mention P-101?'), 'metadata query')


if __name__ == '__main__':
    unittest.main()
