import unittest
from aws_local import clients, mock_aws
from ingest import BRONZE, RAW, bronze_rows, choose_compute, handler, s3_event, setup, validate


class IngestTests(unittest.TestCase):
    def setUp(self):
        self.mock = mock_aws()
        self.mock.start()
        self.s3, self.ddb, self.glue = clients('s3', 'dynamodb', 'glue')
        setup(self.s3, self.ddb, self.glue)

    def tearDown(self):
        self.mock.stop()

    def put(self, key, body):
        return s3_event(RAW, key, self.s3.put_object(Bucket=RAW, Key=key, Body=body.encode())['ETag'])

    def test_duplicate_event_skipped(self):
        e = self.put('claims/2026-12-14/a.csv', 'claim_id,policy_id,amount,claim_date\nC1,P1,1,2026-12-14\n')
        self.assertEqual(handler(e, self.s3, self.ddb, self.glue)[0]['status'], 'processed')
        self.assertEqual(handler(e, self.s3, self.ddb, self.glue)[0]['status'], 'skipped duplicate')
        self.assertEqual(bronze_rows(self.s3, '2026-12-14'), 1)

    def test_crash_then_retry_has_no_duplicates(self):
        e = self.put('claims/2026-12-14/a.csv', 'claim_id,policy_id,amount,claim_date\nC1,P1,1,x\nC2,P1,2,x\n')
        with self.assertRaises(RuntimeError):
            handler(e, self.s3, self.ddb, self.glue, crash_before_ledger=True)
        handler(e, self.s3, self.ddb, self.glue)
        self.assertEqual(bronze_rows(self.s3, '2026-12-14'), 2)

    def test_new_version_of_same_key_is_processed(self):
        key = 'claims/2026-12-14/a.csv'
        handler(self.put(key, 'claim_id,policy_id,amount,claim_date\nC1,P1,1,x\n'), self.s3, self.ddb, self.glue)
        r = handler(self.put(key, 'claim_id,policy_id,amount,claim_date\nC1,P1,9,x\n'), self.s3, self.ddb, self.glue)
        self.assertEqual(r[0]['status'], 'processed')        # new ETag, new ledger entry; output overwritten

    def test_url_encoded_keys(self):
        key = 'claims/2026-12-14/file one.csv'
        self.s3.put_object(Bucket=RAW, Key=key, Body=b'claim_id,policy_id,amount,claim_date\nC1,P1,1,x\n')
        e = s3_event(RAW, 'claims/2026-12-14/file+one.csv', self.s3.head_object(Bucket=RAW, Key=key)['ETag'])
        self.assertEqual(handler(e, self.s3, self.ddb, self.glue)[0]['status'], 'processed')

    def test_validation_and_compute(self):
        self.assertEqual(validate({'claim_id': '', 'amount': 'x'}), ['missing claim_id', 'amount not numeric'])
        self.assertEqual(choose_compute(5, 1, False, 100), 'Lambda')
        self.assertEqual(choose_compute(16, 1, False, 1), 'containers (ECS on Fargate or AWS Batch)')


if __name__ == '__main__':
    unittest.main()
