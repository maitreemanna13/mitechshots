import unittest
from datetime import date

from principles import EXCEPTIONS, PIPELINES, review, template_use, unused_exceptions
from principles_lab import CLAIMS_1, CLAIMS_2
from reference import connect, load, rebuild, rows


class Principles(unittest.TestCase):
    def test_exception_expires(self):
        v = {(n, r): x for n, r, _, x in review(date(2026, 10, 1))}
        self.assertEqual(v['claims_to_silver', 'P2'], 'exception EXPIRED')

    def test_last_agreed_day_is_included(self):
        v = {(n, r): x for n, r, _, x in review(date(2026, 9, 30))}
        self.assertEqual(v['claims_to_silver', 'P2'], 'exception until 2026-09-30')

    def test_fixed_pipeline_leaves_an_unused_exception(self):
        fixed = {**PIPELINES, 'claims_to_silver': dict(PIPELINES['claims_to_silver'], load='upsert')}
        self.assertEqual(unused_exceptions(date(2026, 7, 1), fixed, EXCEPTIONS), [('claims_to_silver', 'P2')])

    def test_template_use(self):
        self.assertEqual(template_use()['claims_to_silver'], 'behind (standard-ingest@1)')


class Reference(unittest.TestCase):
    def setUp(self):
        self.con = connect()

    def test_old_batch_after_new_batch_does_not_win(self):
        load(self.con, 'claims', 'b2', CLAIMS_2)
        load(self.con, 'claims', 'b1', CLAIMS_1)
        self.assertEqual(rows(self.con, 'claims')[0][2], 1800)

    def test_rerun_and_rebuild(self):
        for batch, lines in (('b1', CLAIMS_1), ('b2', CLAIMS_2)):
            load(self.con, 'claims', batch, lines)
        first = rows(self.con, 'claims')
        load(self.con, 'claims', 'b1', CLAIMS_1)
        self.assertEqual(rows(self.con, 'claims'), first)
        self.assertEqual(rebuild(self.con, 'claims'), first)

    def test_bad_lines_are_kept_once_with_a_reason(self):
        for _ in range(2):
            load(self.con, 'claims', 'b1', ['nonsense'])
        self.assertEqual(self.con.execute('SELECT count(*), min(reason) FROM quarantine').fetchone(), (1, 'not JSON'))


if __name__ == '__main__':
    unittest.main()
