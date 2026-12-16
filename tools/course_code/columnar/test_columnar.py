import unittest
from colstore import ColumnFile, RowFile, make_claims

ROWS = make_claims(2_000)


class ColumnarTests(unittest.TestCase):
    def test_same_answer_both_layouts(self):
        full, _, _, _ = ColumnFile(ROWS, 500).scan(['claim_id', 'amount'], ('status', 'paid', 'paid'))
        direct = [{'claim_id': r['claim_id'], 'amount': r['amount']} for r in ROWS if r['status'] == 'paid']
        self.assertEqual(full, direct)

    def test_fewer_columns_fewer_bytes(self):
        cf = ColumnFile(ROWS, 500)
        self.assertLess(cf.scan(['amount'])[1], cf.scan(['amount', 'notes'])[1])
        self.assertLess(cf.scan(['amount'])[1], RowFile(ROWS).bytes_read(['amount']))

    def test_skipping_never_loses_rows(self):
        cf = ColumnFile(ROWS, 100)
        rows, _, read, skipped = cf.scan(['claim_id'], ('claim_date', '2026-06-01', '2026-06-30'))
        self.assertEqual(len(rows), sum(1 for r in ROWS if r['claim_date'].startswith('2026-06')))
        self.assertGreater(skipped, 0)
        self.assertEqual(read + skipped, 20)


if __name__ == '__main__':
    unittest.main()
