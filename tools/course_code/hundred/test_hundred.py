import unittest
from collections import Counter
from catalogue import build
from plan import group, levels, night, ready, rules, strategy, waves


class Hundred(unittest.TestCase):
    def setUp(self):
        self.src = build()
        self.live = [s for s in self.src if not ready(s)]

    def test_estate(self):
        self.assertEqual(len(self.src), 100)
        self.assertEqual(len(self.live), 86)

    def test_strategies_cover_all(self):
        c = Counter(strategy(s) for s in self.live)
        self.assertEqual(sum(c.values()), 86)
        self.assertEqual(c['CDC requested'], 7)

    def test_rules(self):
        self.assertEqual(sum(len(rules(s)) for s in self.live), 361)

    def test_waves(self):
        self.assertEqual(waves([5, 56], 8), 8)
        nightly = [s for s in self.live if group(s) == 'nightly']
        self.assertEqual([len(x) for x in levels(nightly)], [5, 56])

    def test_blocking(self):
        nightly = [s for s in self.live if group(s) == 'nightly']
        counts, out = night(nightly, {'S002': 'data'})
        self.assertEqual(out['S007'], 'blocked')
        self.assertEqual(out['S003'], 'ok')


if __name__ == '__main__':
    unittest.main()
