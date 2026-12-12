"""Tests for windows.py.  Run: python -m unittest test_windows.py"""
import unittest

from windows import sessions, sliding, tumbling


class WindowTests(unittest.TestCase):
    def test_tumbling(self):
        self.assertEqual(tumbling(290, 300), [(0, 300)])
        self.assertEqual(tumbling(300, 300), [(300, 600)])          # windows are [start, end)

    def test_sliding_count_and_membership(self):
        w = sliding(290, 300, 60)
        self.assertEqual(len(w), 5)                                   # size / slide windows per event
        self.assertTrue(all(s <= 290 < e for s, e in w))

    def test_sessions(self):
        self.assertEqual(sessions([0, 50, 100], 60), [(0, 160)])
        self.assertEqual(sessions([0, 60], 60), [(0, 60), (60, 120)])  # a gap of exactly 60 starts a new session
        self.assertEqual(sessions([100, 0], 30), [(0, 30), (100, 130)])


if __name__ == '__main__':
    unittest.main()
