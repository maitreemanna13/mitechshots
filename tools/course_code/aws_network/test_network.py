import unittest

from aws_local import clients, mock_aws
import network as N


class Network(unittest.TestCase):
    def setUp(self):
        self.mock = mock_aws()
        self.mock.start()
        self.ec2, = clients('ec2')
        self.net = N.build(self.ec2)

    def tearDown(self):
        self.mock.stop()

    def target(self, addr):
        return N.kind(N.lookup(N.routes(self.ec2, self.net['route_table']), addr)[1])

    def test_s3_goes_through_nat_without_endpoint(self):
        self.assertEqual(self.target('198.51.100.7'), 'NAT gateway')

    def test_endpoint_wins_by_longest_prefix(self):
        N.add_s3_endpoint(self.ec2, self.net)
        self.assertEqual(self.target('198.51.100.7'), 'S3 gateway endpoint')
        self.assertEqual(self.target('203.0.113.9'), 'NAT gateway')

    def test_local_and_onprem(self):
        self.assertEqual(self.target('10.20.10.25'), 'inside the VPC')
        self.assertEqual(self.target('10.50.3.4'), 'transit gateway')

    def test_security_group_reference(self):
        sg = self.net['sg']
        self.assertTrue(N.allowed(self.ec2, sg['spark'], sg['redshift'], 5439))
        self.assertFalse(N.allowed(self.ec2, sg['bastion'], sg['redshift'], 5439))
        self.assertFalse(N.allowed(self.ec2, sg['spark'], sg['redshift'], 22))


class Pure(unittest.TestCase):
    def test_lookup_blackhole(self):
        self.assertEqual(N.lookup([], '10.0.0.1'), (None, 'blackhole'))

    def test_overlaps(self):
        self.assertEqual(N.overlaps({'a': '10.21.0.0/16', 'b': '10.21.128.0/17', 'c': '10.22.0.0/16'}), [('a', 'b')])

    def test_nat_cost(self):
        self.assertAlmostEqual(N.nat_cost(1), 46.08)


if __name__ == '__main__':
    unittest.main()
