import unittest
from platform_data import DRAFT, FINAL, REQUIREMENTS, REVISED
from review import cost, review, summary


class CaseTests(unittest.TestCase):
    def test_draft_findings(self):
        self.assertEqual(summary(DRAFT), {'PASS': 5, 'FAIL': 5, 'MISSING': 1})
        missing = [r[0] for r in review(DRAFT) if r[2] == 'MISSING']
        self.assertEqual(missing, ['R8'])

    def test_revised_fails_only_on_cost(self):
        fails = [r[0] for r in review(REVISED) if r[2] != 'PASS']
        self.assertEqual(fails, ['R11'])
        self.assertEqual(cost(REVISED), 1040)

    def test_final_passes_everything(self):
        self.assertEqual(summary(FINAL)['PASS'], len(REQUIREMENTS))
        self.assertEqual(cost(FINAL), 1000)

    def test_missing_measure_is_reported_not_passed(self):
        rows = review({'only cost': {'cost': 1}})
        self.assertTrue(all(r[2] == 'MISSING' for r in rows if r[0] != 'R11'))


if __name__ == '__main__':
    unittest.main()
