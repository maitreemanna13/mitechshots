import unittest
from engine import ResultCache, broadcast_join, shuffle_join, spread

FACT = [{'id': i, 'k': i % 7} for i in range(700)]
DIM = [{'k': i, 'name': f'n{i}'} for i in range(7)]


def rows(parts):
    return sorted((r['id'], r['name']) for p in parts for r in p)


class JoinTests(unittest.TestCase):
    def test_both_joins_same_result(self):
        fp = spread(FACT, 4)
        b, _ = broadcast_join(fp, DIM, 'k', 10)
        s, _, _ = shuffle_join(fp, spread(DIM, 4, 1), 'k', 10, 10)
        self.assertEqual(rows(b), rows(s))
        self.assertEqual(len(rows(b)), 700)

    def test_salting_keeps_result(self):
        fp = spread(FACT, 4)
        s1, _, _ = shuffle_join(fp, spread(DIM, 4, 1), 'k', 10, 10)
        s8, _, _ = shuffle_join(fp, spread(DIM, 4, 1), 'k', 10, 10, salt=8)
        self.assertEqual(rows(s1), rows(s8))

    def test_broadcast_bytes(self):
        _, sent = broadcast_join(spread(FACT, 4), DIM, 'k', 10)
        self.assertEqual(sent, 7 * 10 * 4)


class CacheTests(unittest.TestCase):
    def test_new_version_misses(self):
        c = ResultCache()
        c.run('q', 1, lambda: 1)
        c.run('q', 1, lambda: 1)
        c.run('q', 2, lambda: 2)
        self.assertEqual((c.hits, c.misses), (1, 2))


if __name__ == '__main__':
    unittest.main()
