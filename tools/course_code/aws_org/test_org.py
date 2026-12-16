import unittest

from aws_local import clients, mock_aws
import org as O


class Org(unittest.TestCase):
    def setUp(self):
        self.mock = mock_aws()
        self.mock.start()
        self.org, = clients('organizations')
        self.ous, self.acc = O.build(self.org)

    def tearDown(self):
        self.mock.stop()

    def test_tree_has_nested_ous(self):
        lines = [l.strip() for l in O.tree(self.org)]
        self.assertIn('OU Prod', lines)
        self.assertIn('account claims-lake-prod', lines)

    def test_path(self):
        path = O.path_to_root(self.org, self.acc['claims-lake-prod'])
        self.assertEqual(len(path), 4)  # root, Workloads, Prod, account

    def test_region_lock_with_global_exemption(self):
        a = self.acc['claims-lake-prod']
        self.assertEqual(O.decide(self.org, a, 's3:CreateBucket', region='us-east-1'), ('DENY', 'region-lock'))
        self.assertEqual(O.decide(self.org, a, 'iam:CreateRole', region='us-east-1')[0], 'ALLOW')

    def test_ou_specific(self):
        self.assertEqual(O.decide(self.org, self.acc['sandbox-data-sci'], 'redshift:CreateCluster'),
                         ('DENY', 'sandbox-limits'))
        self.assertEqual(O.decide(self.org, self.acc['claims-lake-dev'], 'redshift:CreateCluster')[0], 'ALLOW')


class Plan(unittest.TestCase):
    def test_critical_path(self):
        start, finish, total, critical = O.schedule()
        self.assertEqual(total, 14)
        self.assertEqual(critical[0], 'organisation and SCPs')
        self.assertEqual(critical[-1], 'go-live review')
        for t, (weeks, deps) in O.TASKS.items():
            self.assertTrue(all(finish[d] <= start[t] for d in deps))


if __name__ == '__main__':
    unittest.main()
