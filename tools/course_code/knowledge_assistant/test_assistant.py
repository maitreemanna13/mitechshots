import unittest

import assistant as A


class AssistantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = A.corpus()
        cls.qs = A.questions(cls.docs)

    def test_acl_filter_removes_all_leaks(self):
        s = A.scorecard(A.Assistant(self.docs, retrieval='hybrid', acl=True), self.docs, self.qs)
        self.assertEqual(s['leaks'], 0)
        self.assertGreater(A.scorecard(A.Assistant(self.docs, retrieval='hybrid'), self.docs, self.qs)['leaks'], 0)

    def test_users_only_ask_about_readable_notes(self):
        acl = {d['id']: d['acl'] for d in self.docs}
        us = A.users()
        for q in self.qs:
            self.assertTrue(all(acl[i] & us[q['user']] for i in q['rel']))

    def test_abstention_on_unknown_codes(self):
        bot = A.Assistant(self.docs, retrieval='hybrid', rerank=20, acl=True, abstain=1.0)
        self.assertEqual(bot.ask('tech-north', 'what does fault E-99999 mean'), [])
        self.assertTrue(bot.ask('tech-north', 'bearing vibration'))

    def test_each_release_improves_ndcg(self):
        scores = [A.scorecard(A.Assistant(self.docs, **kw), self.docs, self.qs)['ndcg'] for kw in
                  (dict(), dict(retrieval='hybrid'), dict(retrieval='hybrid', rerank=20))]
        self.assertEqual(scores, sorted(scores))


if __name__ == '__main__':
    unittest.main()
