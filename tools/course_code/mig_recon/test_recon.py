import unittest

import recon as R


class Recon(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        old_rows = R.legacy()
        new_rows, _ = R.plant_defects(old_rows)
        cls.report = {r['day']: r for r in R.reconcile(R.load(old_rows), R.load(new_rows))}

    def test_identical_days_are_clean(self):
        self.assertTrue(all(r['clean'] and not r['hash'] for d, r in self.report.items()
                            if d not in ('2026-11-05', '2026-11-07', '2026-11-09')))

    def test_compensating_errors_need_hashes(self):
        r = self.report['2026-11-09']
        self.assertEqual((r['count'], r['aggregate'], r['hash']), (False, False, True))
        self.assertEqual([f[1] for f in r['findings']], ['amount differs', 'amount differs'])

    def test_tolerance_is_accepted_but_status_is_not(self):
        kinds = [f[1] for f in self.report['2026-11-07']['findings']]
        self.assertEqual(kinds.count('accepted (tolerance)'), 5)
        self.assertEqual(kinds.count('status differs'), 2)
        self.assertIn('duplicated in new', kinds)

    def test_drill_examines_few_rows(self):
        self.assertLess(self.report['2026-11-09']['examined'], 0.05 * 4000)

    def test_exit(self):
        self.assertEqual(R.exit_ready(list(self.report.values())), (False, 2))


if __name__ == '__main__':
    unittest.main()
