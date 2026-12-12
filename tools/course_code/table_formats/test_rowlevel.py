import unittest

from rowlevel import simulate


class RowLevel(unittest.TestCase):
    def test_cow_rewrites_touched_files(self):
        r = simulate(10, 100, 3, 2, 'cow')
        self.assertEqual(r, {'written': 600, 'files_per_read': 10, 'merged_rows_per_read': 0})

    def test_mor_writes_changes_only(self):
        r = simulate(10, 100, 3, 2, 'mor')
        self.assertEqual(r['written'], 12)               # 3 new versions + 3 delete records, twice
        self.assertEqual(r['files_per_read'], 16)        # 10 data files + 6 change files
        self.assertEqual(r['merged_rows_per_read'], 600)

    def test_compaction_resets(self):
        r = simulate(10, 100, 3, 4, 'mor', compact_every=2)
        self.assertEqual(r['files_per_read'], 16)
        self.assertEqual(r['written'], 4 * 6 + 2 * 600)

    def test_dirty_capped_at_file_count(self):
        r = simulate(10, 100, 50, 3, 'mor')
        self.assertEqual(r['merged_rows_per_read'], 1000)


if __name__ == '__main__':
    unittest.main()
