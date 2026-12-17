import unittest
from datetime import date

import recover as R


class Recovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = R.compare()

    def test_classified_beats_naive(self):
        ok = {p: sum(r['outcome'] == 'ok' for r in rs) for p, rs in self.res.items()}
        self.assertGreater(ok['classified'], ok['naive'])
        self.assertLess(sum(r['throttles'] for r in self.res['classified']),
                        sum(r['throttles'] for r in self.res['naive']))

    def test_permanent_error_not_retried(self):
        r = self.res['classified'][R.AUTH_NIGHT - 1]
        self.assertEqual((r['outcome'], r['attempts']), ('failed', 1))
        self.assertEqual(self.res['naive'][R.AUTH_NIGHT - 1]['attempts'], 5)

    def test_poison_records_quarantined(self):
        r = self.res['classified'][R.POISON_NIGHT - 1]
        self.assertEqual((r['outcome'], r['quarantined'], r['rows']), ('ok', 3, 49_997))
        self.assertEqual(self.res['naive'][R.POISON_NIGHT - 1]['outcome'], 'failed')

    def test_backfill_targeted_idempotent_and_correct(self):
        changed = {date(2026, 11, 9), date(2026, 11, 10), date(2026, 11, 11)}
        s = R.silver(R.daily_source())
        cur = {'silver': s, 'weekly': R.weekly(s), 'rolling': R.rolling7(s)}
        new = R.daily_source(corrected=changed)
        rebuilt, imp = R.backfill(cur, new, changed)
        self.assertEqual(sum(len(v) for v in imp.values()), 13)
        fs = R.silver(new)
        self.assertAlmostEqual(rebuilt['rolling'][date(2026, 11, 17)], R.rolling7(fs)[date(2026, 11, 17)])
        self.assertEqual(R.backfill(rebuilt, new, changed)[0], rebuilt)


if __name__ == '__main__':
    unittest.main()
