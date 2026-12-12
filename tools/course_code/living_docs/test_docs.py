import unittest

from docs import context_view, database, description_gaps, dictionary, mermaid, runbook_gaps


class Docs(unittest.TestCase):
    def setUp(self):
        self.con = database()

    def test_new_column_shows_up_without_editing_documentation(self):
        self.con.execute('ALTER TABLE silver_claims ADD COLUMN currency TEXT')
        self.assertIn('| currency | TEXT | no | TODO |', dictionary(self.con))
        self.assertIn(('silver_claims', 'currency'), description_gaps(self.con)[0])

    def test_removed_column_is_stale(self):
        self.assertEqual(description_gaps(self.con)[1], [('silver_scans', 'depot')])

    def test_context_hides_internal_tables(self):
        self.assertEqual(context_view(), [('claims app', 'platform'), ('platform', 'finance'), ('scan gateway', 'platform')])

    def test_mermaid_labels_are_quoted(self):
        self.assertIn('["claims app"]', mermaid(context_view()))

    def test_runbook(self):
        self.assertIn('load_claims: no runbook entry', runbook_gaps())
        self.assertIn('load_drivers: entry for a job that does not exist', runbook_gaps())


if __name__ == '__main__':
    unittest.main()
