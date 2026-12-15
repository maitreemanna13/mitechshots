import unittest
from checker import HISTORIES, linearizable, sequential
from replicas import converged, dashboard, loader


class Consistency(unittest.TestCase):
    def test_models(self):
        got = [(linearizable(h), sequential(h)) for h in HISTORIES.values()]
        self.assertEqual(got, [(True, True), (False, True), (False, False)])

    def test_tokens_remove_violations(self):
        self.assertEqual(loader(True)[0], 0)
        self.assertEqual(dashboard(True)[0], 0)
        self.assertGreater(loader(False)[0], 0)
        self.assertGreater(dashboard(False)[0], 0)

    def test_eventual(self):
        self.assertFalse(converged(45))
        self.assertTrue(converged(48))


if __name__ == '__main__':
    unittest.main()
