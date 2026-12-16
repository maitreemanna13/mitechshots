import unittest
from plan import plan
from units import Qty


class UnitTests(unittest.TestCase):
    def test_conversion(self):
        self.assertAlmostEqual(Qty(86.4, 'GB/day').to('MB/s'), 1.0)

    def test_mismatched_add_rejected(self):
        with self.assertRaises(TypeError):
            Qty(1, 'TB') + Qty(1, 'TB/day')

    def test_rate_times_time_is_size(self):
        self.assertAlmostEqual((Qty(1, 'MB/s') * Qty(1, 'h')).to('GB'), 3.6)

    def test_wrong_target_unit_rejected(self):
        with self.assertRaises(TypeError):
            Qty(1, 'TB').to('MB/s')


class PlanTests(unittest.TestCase):
    def test_base_plan(self):
        p = plan()
        self.assertAlmostEqual(p['peak ingest'][0], 347.2, places=1)
        self.assertAlmostEqual(p['lakehouse storage'][0], 1825.0)
        self.assertEqual(p['cores surviving a zone loss'][0], 38)

    def test_doubling_volume_doubles_storage(self):
        p = plan({'daily_volume': Qty(20, 'TB/day')})
        self.assertAlmostEqual(p['event-log storage'][0], 210.0)


if __name__ == '__main__':
    unittest.main()
