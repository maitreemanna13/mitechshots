import unittest
from datetime import timedelta

import truth as T


class Truth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.acc = T.generate()

    def test_bridge_adds_up(self):
        _, _, _, steps, final = T.bridge(self.acc)
        self.assertEqual(sum(v for _, v in steps), final)

    def test_snapshot_sees_only_past(self):
        a = ('retail', 'R1', 1, True, T.TODAY, T.TODAY - timedelta(days=50))
        old = T.as_of(a, T.TODAY - timedelta(days=9))
        self.assertEqual(old[4], T.TODAY - timedelta(days=50))
        self.assertEqual(T.as_of(a, T.TODAY), a)

    def test_duplicates_removed(self):
        _, _, agreed, _, final = T.bridge(self.acc)
        self.assertLess(final, sum(agreed.values()))

    def test_roadmap_respects_dependencies(self):
        q = T.schedule()
        for name, deps, _ in T.ROADMAP:
            self.assertTrue(all(q[d] < q[name] for d in deps))


if __name__ == '__main__':
    unittest.main()
