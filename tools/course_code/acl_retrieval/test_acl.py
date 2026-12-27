import unittest

import acl as A


class AclTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = A.corpus(n=150)
        cls.index = A.Index(cls.docs)

    def test_nested_expansion(self):
        self.assertIn('everyone', A.expand('chen'))
        self.assertNotIn('everyone', A.expand('chen', nested=False))
        self.assertEqual(A.expand('fatima') & {'hr', 'exec'}, {'hr', 'exec'})

    def test_prefilter_never_leaks_and_matches_ideal(self):
        r = A.evaluate('pre-filter', self.docs, self.index)
        self.assertEqual((r['leaks'], r['false_denials']), (0, 0))

    def test_no_filter_leaks(self):
        self.assertGreater(A.evaluate('no filter', self.docs, self.index)['leaks'], 0)

    def test_postfilter_safe_but_short(self):
        r = A.evaluate('post-filter', self.docs, self.index)
        self.assertEqual(r['leaks'], 0)
        self.assertGreater(r['short'], 0)

    def test_live_check_blocks_revoked_documents(self):
        live, changed = A.change_acls(self.docs)
        self.assertGreater(A.evaluate('pre-filter', self.docs, self.index, live=live)['leaks'], 0)
        self.assertEqual(A.evaluate('pre-filter + live check', self.docs, self.index, live=live)['leaks'], 0)

    def test_cache_key_with_groups_does_not_leak(self):
        cache = A.AnswerCache('question+groups')
        for user in A.USERS:
            ids = cache.get(user, 'salary review', lambda u, q: A.run('pre-filter', self.docs, self.index, u, q)[0])
            by_id = {d['id']: d for d in self.docs}
            self.assertTrue(all(A.can_read(user, by_id[i]) for i in ids))


if __name__ == '__main__':
    unittest.main()
