import unittest

from aws_local import clients, mock_aws

import iac as I


class IaC(unittest.TestCase):
    def setUp(self):
        self.m = mock_aws()
        self.m.start()
        self.cfg, self.b, self.p = I.load(), I.Backend(), I.Provider()

    def tearDown(self):
        self.m.stop()

    def test_order_respects_references(self):
        o = I.order(I.resources(self.cfg, 'dev'))
        self.assertLess(o.index('aws_s3_bucket.raw'), o.index('aws_s3_bucket_versioning.raw'))

    def test_apply_is_idempotent_and_detects_drift(self):
        I.apply(self.cfg, 'dev', self.b, self.p, 't')
        self.assertEqual(I.plan(self.cfg, 'dev', self.b.read('dev'), self.p), [])
        s3, = clients('s3')
        s3.put_bucket_versioning(Bucket='kestrel-dev-raw', VersioningConfiguration={'Status': 'Suspended'})
        steps = I.plan(self.cfg, 'dev', self.b.read('dev'), self.p)
        self.assertEqual([(a, r) for a, r, _ in steps], [('update', 'aws_s3_bucket_versioning.raw')])
        self.assertIn('drift', steps[0][2])

    def test_prevent_destroy_blocks_replace(self):
        I.apply(self.cfg, 'dev', self.b, self.p, 't')
        cfg = I.changed(self.cfg, lambda c: c['resource']['aws_dynamodb_table']['watermarks'].update({'hash_key': 'k'}))
        steps, msg = I.apply(cfg, 'dev', self.b, self.p, 't')
        self.assertTrue(msg.startswith('refused'))
        ddb, = clients('dynamodb')
        self.assertEqual(ddb.describe_table(TableName='kestrel-dev-watermarks')['Table']['KeySchema'][0]['AttributeName'], 'source')

    def test_lock_and_workspaces(self):
        self.b.lock('dev', 'ci')
        self.assertEqual(I.apply(self.cfg, 'dev', self.b, self.p, 'me')[1], 'state locked by ci')
        self.b.unlock('dev')
        I.apply(self.cfg, 'prod', self.b, self.p, 'ci')
        self.assertEqual(self.b.read('dev')['resources'], {})
        self.assertEqual(len(self.b.read('prod')['resources']), 4)


if __name__ == '__main__':
    unittest.main()
