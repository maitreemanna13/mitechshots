import unittest
from loads import STRATEGIES, run, wrong


def wrong_ids(**kw):
    return sorted({i for i, _ in wrong(run(**kw)[0])})


class Watermarks(unittest.TestCase):
    def test_full_is_right_but_reads_most(self):
        target, read = run('full')
        self.assertEqual((wrong(target), read), ([], 24))

    def test_each_strategy(self):
        self.assertEqual(wrong_ids(strategy='id'), [2, 3, 5])
        self.assertEqual(wrong_ids(strategy='gt'), [3, 5, 8])
        self.assertEqual(wrong_ids(strategy='ge'), [3, 5])
        self.assertEqual(wrong_ids(strategy='ge', lookback=10), [5])

    def test_saving_watermark_first_loses_rows(self):
        self.assertEqual(wrong_ids(strategy='ge', lookback=10, save_first=True, fail_run=1), [3, 5, 8])

    def test_saving_after_load_survives_the_same_failure(self):
        self.assertEqual(wrong_ids(strategy='ge', lookback=10, fail_run=1, key_compare=True), [])

    def test_key_compare_handles_deletes(self):
        self.assertEqual(wrong_ids(strategy='ge', lookback=10, key_compare=True), [])


if __name__ == '__main__':
    unittest.main()
