import unittest

import boto3

from aws_local import REGION, mock_aws
from claims_table import claim_by_id, create, customer_claims, customer_claims_by_scan, load, open_queue
from scan_model import MIN_BILLED, billed, claims, scanned


class ScanModelTests(unittest.TestCase):
    rows = claims(days=5, per_day=500)

    def test_pruning_and_projection_reduce_bytes(self):
        allcsv = scanned(self.rows, 'csv')
        day = scanned(self.rows, 'col', {'2026-11-02'})
        two_cols = scanned(self.rows, 'col', {'2026-11-02'}, {'region', 'amount'})
        self.assertLess(day, allcsv / 4)
        self.assertLess(two_cols, day / 3)

    def test_minimum_billing(self):
        self.assertEqual(billed(1), MIN_BILLED)
        self.assertEqual(billed(MIN_BILLED + 1), MIN_BILLED + 1)


class DynamoTests(unittest.TestCase):
    def test_query_matches_scan_and_reads_less(self):
        rows = [dict(r, customer_id=f'U{i % 20:03d}') for i, r in enumerate(claims(days=10, per_day=20))]
        with mock_aws():
            t = create(boto3.resource('dynamodb', region_name=REGION))
            load(t, rows)
            q, q_read = customer_claims(t, 'U003', '2026-11-01', '2026-11-05')
            s, s_read = customer_claims_by_scan(t, 'U003', '2026-11-01', '2026-11-05')
            self.assertEqual(sorted(i['SK'] for i in q), sorted(i['SK'] for i in s))
            self.assertEqual(q_read, len(q))
            self.assertEqual(s_read, 2 * len(rows))
            items, _ = open_queue(t, limit=3)
            self.assertTrue(all(i['status'] == 'open' for i in items))
            self.assertEqual([i['GSI1SK'] for i in items], sorted(i['GSI1SK'] for i in items))
            self.assertEqual(claim_by_id(t, rows[0]['claim_id'])['customer_id'], 'U000')


if __name__ == '__main__':
    unittest.main()
