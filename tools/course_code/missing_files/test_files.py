import unittest

import files as F


class Files(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.landed = F.generate()
        cls.kinds = [k for k, _ in F.file_checks(cls.manifest, cls.landed)]

    def test_each_file_problem_found_once(self):
        for kind in ('missing', 'late', 'truncated', 'overlap', 'duplicate file'):
            self.assertEqual(self.kinds.count(kind), 1, kind)

    def test_ingest_is_idempotent(self):
        rows, skipped, reg = F.ingest(self.landed)
        self.assertEqual(len(skipped), 1)
        again, _, _ = F.ingest(self.landed, reg)
        self.assertEqual(again, [])

    def test_dedupe_keeps_latest_and_lookalikes(self):
        rows, _, _ = F.ingest(self.landed)
        clean = F.dedupe(rows)
        self.assertEqual(len(clean), len({r['txn_id'] for r in rows}))
        self.assertTrue(all(r['version'] == 2 for r in clean if any(
            x['txn_id'] == r['txn_id'] and x['version'] == 2 for x in rows)))
        self.assertEqual(F.record_checks(clean)['lookalike_groups'], 8)
        self.assertEqual(F.record_checks(clean)['exact_extra'], 0)


if __name__ == '__main__':
    unittest.main()
