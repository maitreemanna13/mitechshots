"""Tests for reference.py.  Run: python -m unittest test_reference.py"""
import unittest

from reference import left_outer


class ReferenceJoinTests(unittest.TestCase):
    def test_range_condition(self):
        auths = [('A', 'c', '10:00'), ('B', 'c', '10:00')]
        caps = [('A', 5, '10:10'), ('B', 6, '10:11')]
        self.assertEqual(left_outer(auths, caps), ['A 10:00 -> captured 5 at 10:10', 'B 10:00 -> NO CAPTURE'])

    def test_capture_before_auth_does_not_match(self):
        self.assertEqual(left_outer([('A', 'c', '10:05')], [('A', 1, '10:04')]), ['A 10:05 -> NO CAPTURE'])

    def test_unknown_capture_ignored(self):
        self.assertEqual(left_outer([], [('Z', 1, '10:00')]), [])


if __name__ == '__main__':
    unittest.main()
