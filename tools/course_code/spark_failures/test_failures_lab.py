"""Tests for failures_lab.py.  Run: python -m unittest test_failures_lab.py   (needs PySpark and Java)"""
import shutil
import tempfile
import unittest

import failures_lab as lab


class FailureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.mkdtemp(prefix="failures_test_")
        cls.r = lab.experiments(cls.root)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_permissive_keeps_and_flags_bad_lines(self):
        p = self.r['modes']['PERMISSIVE']
        self.assertEqual((p['rows'], p['good'], p['quarantined']),
                         (len(lab.GOOD_LINES) + len(lab.BAD_LINES), len(lab.GOOD_LINES), len(lab.BAD_LINES)))

    def test_dropmalformed_depends_on_columns_parsed(self):
        d = self.r['modes']['DROPMALFORMED']
        self.assertEqual(d['collected'], len(lab.GOOD_LINES))
        self.assertEqual(d['count'], len(lab.GOOD_LINES) + 1)      # the wrong-type line is not parsed by count()

    def test_failfast(self):
        self.assertTrue(self.r['modes']['FAILFAST']['result'].startswith('failed'))

    def test_missing_files(self):
        self.assertTrue(self.r['missing']['false'].startswith('failed'))
        self.assertEqual(self.r['missing']['true'], '300 rows')

    def test_corrupt_files(self):
        self.assertTrue(self.r['corrupt']['false'].startswith('failed'))
        self.assertEqual(self.r['corrupt']['true'], '400 rows')

    def test_retries(self):
        self.assertEqual(self.r['retries'][2], {'result': 'succeeded, sum 4,950', 'failed_attempts': 1})
        self.assertTrue(self.r['retries'][1]['result'].startswith('failed'))


if __name__ == '__main__':
    unittest.main()
