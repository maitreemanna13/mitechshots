import unittest

import cdc as C


class Cdc(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = C.run()

    def test_cdc_from_before_backfill_converges(self):
        self.assertEqual(self.res['cdc_from_start'][1], (0, 0, 0))

    def test_cdc_started_late_loses_changes(self):
        missing, extra, different = self.res['cdc_from_end'][1]
        self.assertGreater(missing + extra + different, 0)

    def test_watermark_misses_only_deletes(self):
        missing, extra, different = self.res['watermark'][1]
        self.assertEqual((missing, different), (0, 0))
        self.assertGreater(extra, 0)

    def test_replay_is_idempotent(self):
        self.assertEqual(self.res['replayed'][1], (0, 0, 0))

    def test_backfill_is_bounded(self):
        self.assertEqual(self.res['chunks'], 10)


if __name__ == '__main__':
    unittest.main()
