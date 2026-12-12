"""Tests for pipeline.py.  Run: python -m unittest test_pipeline.py"""
import unittest

from pipeline import Crash, Durable, crash_everywhere, output, run

RECORDS = [f'r{i}' for i in range(5)]


class NoCrashTests(unittest.TestCase):
    def test_every_strategy_correct_without_failure(self):
        for s in ('commit-first', 'write-first', 'idempotent', 'random-id', 'same-txn', 'two-phase'):
            d = Durable()
            run(s, RECORDS, d)
            self.assertEqual(output(s, d), sorted(RECORDS), s)


class CrashTests(unittest.TestCase):
    def test_guarantees(self):
        exact = ('idempotent', 'same-txn', 'two-phase')
        for s in exact:
            r = crash_everywhere(s, RECORDS)
            self.assertEqual(r['correct'], r['crash points'], s)
        self.assertGreater(crash_everywhere('commit-first', RECORDS)['losses'], 0)
        self.assertEqual(crash_everywhere('commit-first', RECORDS)['duplicates'], 0)
        self.assertGreater(crash_everywhere('write-first', RECORDS)['duplicates'], 0)
        self.assertEqual(crash_everywhere('write-first', RECORDS)['losses'], 0)
        self.assertGreater(crash_everywhere('random-id', RECORDS)['duplicates'], 0)
        self.assertGreater(crash_everywhere('two-phase-no-recovery-commit', RECORDS)['losses'], 0)

    def test_two_phase_output_invisible_until_commit(self):
        d = Durable()
        try:
            run('two-phase', RECORDS, d, crash_after=4)      # open + 3 rows written, not committed
        except Crash:
            pass
        self.assertEqual(output('two-phase', d), [])


if __name__ == '__main__':
    unittest.main()
