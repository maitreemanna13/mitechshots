import random
import unittest

import basics as B


class BasicsTest(unittest.TestCase):
    def setUp(self):
        self.train, self.test = B.make_data(400, 1), B.make_data(200, 2)
        self.vocab = B.Vocab([t for t, _ in self.train])
        self.X = self.vocab.bag([t for t, _ in self.train])
        self.Y = B.one_hot([l for _, l in self.train])

    def test_rules_first_match(self):
        self.assertEqual(B.rule_predict('permission denied for orders column amount'), 'schema')  # rule order bug
        self.assertEqual(B.rule_predict('something new'), 'unknown')

    def test_learned_models(self):
        W, b = B.train_logreg(self.X, self.Y)
        Xt = self.vocab.bag([t for t, _ in self.test])
        pred = [B.CLASSES[i] for i in (Xt @ W + b).argmax(1)]
        self.assertEqual(B.accuracy(pred, [l for _, l in self.test]), 1.0)
        unseen = [B.CLASSES[i] for i in (self.vocab.bag([t for t, _ in B.UNSEEN]) @ W + b).argmax(1)]
        self.assertLess(B.accuracy(unseen, [l for _, l in B.UNSEEN]), 1.0)

    def test_softmax(self):
        import numpy as np
        p = B.softmax(np.array([[1.0, 2.0, 3.0, 1000.0]]))
        self.assertAlmostEqual(float(p.sum()), 1.0)

    def test_bigram(self):
        lm = B.Bigram(['a b c', 'a b d'])
        self.assertEqual(lm.next_probs('b'), {'c': 0.5, 'd': 0.5})
        self.assertEqual(lm.generate(random.Random(1), 0.2, start='c'), '')


if __name__ == '__main__':
    unittest.main()
