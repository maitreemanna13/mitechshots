import unittest

from aws_local import clients, mock_aws
import envelope as E
import policy as P

S3 = 'arn:aws:s3:::'
OK = {'aws:SecureTransport': 'true', 'aws:RequestedRegion': 'eu-west-2', 's3:x-amz-server-side-encryption': 'aws:kms'}
OBJ = S3 + 'calder-raw/claims/d.jsonl'


class Policies(unittest.TestCase):
    def test_allowed_put(self):
        self.assertEqual(P.decide('ingest-role', 's3:PutObject', OBJ, OK)[0], 'ALLOW')

    def test_explicit_deny_beats_allow(self):
        decision, why = P.decide('ingest-role', 's3:PutObject', OBJ, {**OK, 'aws:SecureTransport': 'false'})
        self.assertEqual(decision, 'DENY')
        self.assertIn('explicit deny', why)

    def test_scp_region_deny(self):
        self.assertIn('SCP', P.decide('ingest-role', 's3:GetObject', OBJ, {**OK, 'aws:RequestedRegion': 'us-east-1'})[1])

    def test_implicit_deny(self):
        self.assertEqual(P.decide('analyst-role', 's3:GetObject', OBJ, OK),
                         ('DENY', 'implicit deny (nothing allows it)'))

    def test_prefix_scoping(self):
        self.assertEqual(P.decide('ingest-role', 's3:PutObject', S3 + 'calder-raw/policies/x', OK)[0], 'DENY')

    def test_unmodelled_operator_is_loud(self):
        with self.assertRaises(ValueError):
            P._condition_ok({'IpAddress': {'aws:SourceIp': '10.0.0.0/8'}}, {})

    def test_unused_permissions(self):
        self.assertEqual(P.unused('ingest-role', [('ingest-role', 's3:PutObject')]),
                         ['kms:Decrypt', 'kms:GenerateDataKey', 's3:GetObject', 's3:ListBucket'])

    def test_iam_rejects_missing_resource(self):
        import json
        with mock_aws():
            iam, = clients('iam')
            with self.assertRaises(iam.exceptions.MalformedPolicyDocumentException):
                iam.create_policy(PolicyName='x', PolicyDocument=json.dumps(
                    {'Version': '2012-10-17', 'Statement': [{'Effect': 'Allow', 'Action': 's3:GetObject'}]}))


class Envelope(unittest.TestCase):
    def setUp(self):
        self.mock = mock_aws()
        self.mock.start()
        self.kms, = clients('kms')
        self.key = self.kms.create_key()['KeyMetadata']['KeyId']
        self.ctx = {'dataset': 'claims'}

    def tearDown(self):
        self.mock.stop()

    def test_round_trip_one_call(self):
        counted = E.Counter(self.kms)
        rows = E.records(50)
        blob = E.encrypt_file(counted, self.key, rows, self.ctx)
        self.assertEqual(counted.calls, 1)
        self.assertEqual(E.decrypt_file(self.kms, blob, self.ctx), rows)

    def test_wrong_context_fails(self):
        blob = E.encrypt_file(self.kms, self.key, E.records(5), self.ctx)
        with self.assertRaises(self.kms.exceptions.InvalidCiphertextException):
            E.decrypt_file(self.kms, blob, {'dataset': 'policy'})

    def test_tamper_detected(self):
        from cryptography.exceptions import InvalidTag
        blob = E.encrypt_file(self.kms, self.key, E.records(5), self.ctx)
        blob['body'] = bytes([blob['body'][0] ^ 1]) + blob['body'][1:]
        with self.assertRaises(InvalidTag):
            E.decrypt_file(self.kms, blob, self.ctx)


if __name__ == '__main__':
    unittest.main()
