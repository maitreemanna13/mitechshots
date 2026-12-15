import ast
import unittest
from generate import generate
from inspect_dag import edges
from meta import DATASETS, GROUPS


class Generated(unittest.TestCase):
    def setUp(self):
        self.files = generate(DATASETS, GROUPS)

    def test_python_parses(self):
        for path, text in self.files.items():
            if path.endswith('.py'):
                ast.parse(text)

    def test_edges_follow_metadata(self):
        tasks, found = edges(self.files['dags/nightly_core.py'])
        self.assertEqual(len(tasks), 10)
        self.assertIn(('publish_policies', 'load_claims'), found)
        self.assertIn(('publish_policies', 'load_payments'), found)
        self.assertNotIn(('publish_claims', 'load_policies'), found)

    def test_hourly_group_separate(self):
        tasks, _ = edges(self.files['dags/hourly_quotes.py'])
        self.assertEqual(tasks, ['check_quotes', 'dbt_hourly_quotes', 'load_quotes', 'publish_quotes'])

    def test_deterministic(self):
        self.assertEqual(self.files, generate(DATASETS, GROUPS))


if __name__ == '__main__':
    unittest.main()
