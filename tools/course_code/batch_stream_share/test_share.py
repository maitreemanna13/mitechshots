import unittest
from logic import SALES, DayTable, Export, Share, batch_average, stream_average_right, stream_average_wrong


class Integration(unittest.TestCase):
    def test_stream_matches_batch_only_with_sum_and_count(self):
        for size in (1, 2, 3, 4, 7):
            self.assertEqual(stream_average_right(SALES, size), batch_average(SALES))
        self.assertNotEqual(stream_average_wrong(SALES, 3), batch_average(SALES))

    def test_batch_makes_rows_final(self):
        d = DayTable()
        d.stream_write(9, 300)
        d.batch_replace({9: 1050})
        self.assertEqual(d.read(), [(9, (1050, 'final'))])

    def test_share_filters_and_revokes(self):
        src = list(SALES)
        s = Share(src, 'S1')
        self.assertEqual(len(s.read()), 4)
        s.active = False
        self.assertEqual(s.read(), [])

    def test_export_is_a_copy(self):
        src = list(SALES)
        e = Export([r for r in src if r[2] == 'S1'])
        src.clear()
        self.assertEqual(len(e.read()), 4)


if __name__ == '__main__':
    unittest.main()
