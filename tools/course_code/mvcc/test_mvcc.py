import unittest
from anomalies import ANOMALIES
from engine import LEVELS


class Mvcc(unittest.TestCase):
    def test_matrix(self):
        got = {name: [fn(lvl)[0] for lvl in LEVELS] for name, fn in ANOMALIES}
        self.assertEqual(got['dirty read'], [True, False, False, False])
        self.assertEqual(got['non-repeatable read'], [True, True, False, False])
        self.assertEqual(got['lost update'], [True, True, False, False])
        self.assertEqual(got['write skew'], [False, True, True, False])

    def test_serializable_aborts(self):
        fn = dict(ANOMALIES)['write skew']
        self.assertIn('aborted', fn('serializable')[1])


if __name__ == '__main__':
    unittest.main()
