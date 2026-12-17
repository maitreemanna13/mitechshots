import shutil
import tempfile
import unittest

import gitflow as G


@unittest.skipIf(shutil.which('git') is None, 'git not installed')
class GitFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.o = G.run()

    def test_trunk_leaves_only_main(self):
        self.assertEqual(self.o['trunk']['branches'], ['main'])
        self.assertTrue(all(age < 24 for _, age in self.o['trunk']['ages']))

    def test_long_lived_diverges_and_conflicts(self):
        self.assertEqual(self.o['long']['ahead_behind'], (10, 7))
        code, files, markers, line = self.o['conflict']
        self.assertNotEqual(code, 0)
        self.assertEqual(files, ['models/fct_shipments.sql'])
        self.assertIn('is_test = false', line)

    def test_hotfix_and_revert(self):
        self.assertEqual(self.o['hotfix'], (True, True))
        same, added, described = self.o['revert']
        self.assertTrue(same)
        self.assertEqual((added, described), (1, 'v1.4.1'))

    def test_history_is_repeatable(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            r1, _ = G.trunk_based(a)
            r2, _ = G.trunk_based(b)
            self.assertEqual(r1.git('rev-parse', 'HEAD').stdout, r2.git('rev-parse', 'HEAD').stdout)


if __name__ == '__main__':
    unittest.main()
