"""Tests for gap_analysis.py.  Run:  python -m unittest test_gap.py"""
import unittest

from gap_analysis import gap_matrix, traceability, waves


class GapTests(unittest.TestCase):
    def test_statuses(self):
        b = {"a": {"abb": "A", "sbb": "x"}, "b": {"abb": "B", "sbb": "y"}, "c": {"abb": "C", "sbb": "z"}}
        t = {"a": {"abb": "A", "sbb": "x"}, "b": {"abb": "B", "sbb": "y2"}, "d": {"abb": "D", "sbb": "w"}}
        self.assertEqual({r[0]: r[2] for r in gap_matrix(b, t)},
                         {"a": "retained", "b": "changed", "c": "eliminated", "d": "new"})

    def test_unclosed_gap_and_missing_driver(self):
        gaps = [("d", "D", "new", "-", "w"), ("a", "A", "retained", "x", "x")]
        wps = {"WP1": {"name": "n", "closes": [], "drivers": [], "after": []}}
        problems = traceability(gaps, wps, {})
        self.assertEqual(len(problems), 2)
        self.assertIn("gap 'd'", problems[0])

    def test_waves_respect_dependencies(self):
        wps = {"A": {"after": []}, "B": {"after": ["A"]}, "C": {"after": ["A"]}, "D": {"after": ["B", "C"]}}
        self.assertEqual(waves(wps), [["A"], ["B", "C"], ["D"]])

    def test_cycle_is_reported(self):
        with self.assertRaises(ValueError):
            waves({"A": {"after": ["B"]}, "B": {"after": ["A"]}})


if __name__ == "__main__":
    unittest.main()
