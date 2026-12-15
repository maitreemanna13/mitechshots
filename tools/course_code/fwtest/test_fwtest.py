import unittest
from pathlib import Path
from contract import CHECKS
from generate import META, onboarding_doc, select_sql
from readers import PLUGINS


class Framework(unittest.TestCase):
    def test_good_plugins_pass_contract(self):
        for name in ('file', 'table'):
            for check in CHECKS:
                with self.subTest(plugin=name, check=check.__name__):
                    self.assertTrue(check(PLUGINS[name]))

    def test_bad_plugins_caught(self):
        self.assertFalse(CHECKS[0](PLUGINS['api_tuple']))
        self.assertFalse(CHECKS[2](PLUGINS['forgetful']))
        self.assertFalse(CHECKS[3](PLUGINS['forgetful']))

    def test_golden_sql(self):
        golden = (Path(__file__).parent / 'golden' / 'claims_select.sql').read_text()
        self.assertEqual(select_sql(META), golden)

    def test_doc_marks_personal_data(self):
        self.assertIn('| claimant_email | text | contact | yes |', onboarding_doc(META))


if __name__ == '__main__':
    unittest.main()
