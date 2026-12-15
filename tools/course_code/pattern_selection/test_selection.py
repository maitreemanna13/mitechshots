import unittest
from collections import Counter
from domains import domains
from selector import choose, templates, wave


class Selection(unittest.TestCase):
    def setUp(self):
        self.ds = {d['name']: d for d in domains()}
        self.choices = {n: choose(d) for n, d in self.ds.items()}

    def test_fifty_domains(self):
        self.assertEqual(len(self.ds), 50)

    def test_regulated_get_separate_workspaces(self):
        for n, c in self.choices.items():
            self.assertEqual(c['isolation'] == 'separate workspace', self.ds[n]['regulated'])

    def test_no_owner_blocks_and_comes_first(self):
        blocked = [n for n, c in self.choices.items() if c['ownership'].startswith('blocked')]
        self.assertEqual(len(blocked), 6)
        self.assertTrue(all(wave(self.ds[n], self.choices[n]) == 0 for n in blocked))

    def test_asking_readers_reduces_streaming(self):
        before = Counter(c['ingestion'] for c in self.choices.values())['streaming']
        after = Counter(choose(d, True)['ingestion'] for d in self.ds.values())['streaming']
        self.assertEqual((before, after), (10, 3))

    def test_checking_never_asks_for_faster(self):
        order = {'batch': 0, 'cdc': 1, 'streaming': 2}
        for d in self.ds.values():
            self.assertLessEqual(order[choose(d, True)['ingestion']], order[choose(d)['ingestion']])

    def test_templates_cover_all(self):
        self.assertEqual(sum(templates(self.choices).values()), 50)


if __name__ == '__main__':
    unittest.main()
