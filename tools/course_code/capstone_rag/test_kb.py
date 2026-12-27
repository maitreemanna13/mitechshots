import unittest

import kb as K


class KbTests(unittest.TestCase):
    def setUp(self):
        self.fixed = K.BM25(K.build(K.chunk_fixed))
        self.sections = K.BM25(K.build(K.chunk_sections))

    def test_naive_pipeline_leaks(self):
        self.assertGreater(K.evaluate(self.fixed, 'none', False)['leaks'], 0)

    def test_access_filters_stop_leaks(self):
        for acl in ('pre', 'post'):
            self.assertEqual(K.evaluate(self.fixed, acl, False)['leaks'], 0)

    def test_post_filter_starves_context(self):
        q = 'How many days of annual leave do employees get?'
        self.assertLess(len(K.retrieve(self.fixed, 'ben', q, 'post')), len(K.retrieve(self.fixed, 'ben', q, 'pre')))

    def test_current_only_removes_stale(self):
        self.assertGreater(K.evaluate(self.fixed, 'pre', False)['stale'], 0)
        self.assertEqual(K.evaluate(self.fixed, 'pre', True)['stale'], 0)

    def test_final_pipeline_answers_all(self):
        r = K.evaluate(self.sections, 'pre', True)
        self.assertEqual(r['correct'], sum(1 for q in K.QUESTIONS if q[2]))
        self.assertEqual(r['refused_ok'], sum(1 for q in K.QUESTIONS if q[2] is None))

    def test_answer_refuses_without_access(self):
        q = 'What is the due diligence budget for Project Falcon?'
        self.assertTrue(K.answer(self.sections, 'ben', q).startswith('No answer'))
        self.assertIn('[project-falcon]', K.answer(self.sections, 'dara', q))


if __name__ == '__main__':
    unittest.main()
