import unittest
from datetime import date, timedelta

import retain as R


class Retain(unittest.TestCase):
    def test_due(self):
        r = {'class': 'web_session', 'trigger': date(2026, 1, 1)}
        self.assertEqual(R.due(r), date(2026, 1, 1) + timedelta(days=90))
        self.assertIsNone(R.due({'class': 'transaction', 'trigger': None}))

    def test_sweep_totals(self):
        rows = R.generate()
        s = R.sweep(rows)
        self.assertEqual(s['keep'] + s['delete'] + s['held'], len(rows))
        self.assertGreater(s['held'], 0)

    def test_holds_never_deleted(self):
        r = {'customer': 'C0042', 'class': 'web_session', 'trigger': date(2020, 1, 1)}
        self.assertEqual(R.sweep([r])['held'], 1)

    def test_design_b_is_faster(self):
        self.assertEqual(R.erasure(R.COPIES_A)[:2], (35, 'nightly backups'))
        self.assertEqual(R.erasure(R.COPIES_B)[0], 1)


if __name__ == '__main__':
    unittest.main()
