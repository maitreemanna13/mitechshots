import unittest

import numpy as np

import tfm as T


class TransformerBasicsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vocab, cls.rules = T.train_bpe(T.corpus(), 200)

    def test_round_trip_any_text(self):
        for s in ['select * from orders;', 'unseen words like zyxwv', 'caf\u00e9 \u092d\u0941\u0917\u0924\u093e\u0928']:
            self.assertEqual(T.decode(T.encode(s, self.rules), self.vocab), s)

    def test_known_text_is_cheaper(self):
        known = len(T.encode('select region from orders;', self.rules))
        unknown = len(T.encode('qwzx vbnm plkj hgfd;', self.rules))
        self.assertLess(known, unknown)

    def test_attention(self):
        words, Q, K, V = T.toy_sentence()
        _, W = T.attention(Q, K, V)
        self.assertTrue(np.allclose(W.sum(axis=1), 1))
        self.assertEqual(words[int(W[words.index('it')].argmax())], 'job')
        _, Wc = T.attention(Q, K, V, causal=True)
        self.assertTrue(np.allclose(np.triu(Wc, 1), 0))

    def test_scaling_and_position(self):
        raw, scaled = T.saturation(512)
        self.assertGreater(raw, scaled)
        self.assertEqual(T.positional(5, 8).shape, (5, 8))

    def test_budget_and_kv(self):
        kept, used = T.fit_budget([('a', 'x' * 10), ('b', 'y' * 50), ('c', 'z' * 5)], 20, len)
        self.assertEqual((kept, used), (['a', 'c'], 15))
        self.assertEqual(T.kv_cache_bytes(1, 1, 1, 1), 4)


if __name__ == '__main__':
    unittest.main()
