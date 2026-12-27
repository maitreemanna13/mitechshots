import unittest

import review as R


class ReviewTests(unittest.TestCase):
    def test_total_is_weighted_mean(self):
        self.assertEqual(R.total((1, 1), (2, 4)), 3)

    def test_initial_split_two_two(self):
        prefs = [c for c, _ in R.views().values()]
        self.assertEqual(prefs.count(R.OPTIONS[0]), 2)

    def test_evidence_resolves_most_disagreement(self):
        prefs = [c for c, _ in R.views(use_evidence=True).values()]
        self.assertEqual(prefs.count(R.OPTIONS[1]), 3)

    def test_common_weights_and_evidence_give_one_answer(self):
        w = R.PEOPLE['Data Architect']['weights']
        prefs = {c for c, _ in R.views(use_evidence=True, common_weights=w).values()}
        self.assertEqual(len(prefs), 1)

    def test_break_even_between_views(self):
        lw = R.break_even_latency_weight()
        self.assertTrue(30 < lw <= R.PEOPLE['Head of Trading']['weights'][0])

    def test_fact_gaps_found(self):
        self.assertIn(('streaming (Kafka + Flink)', 'run cost', [3, 3, 2, 1]), R.fact_gaps())

    def test_async_faster_than_board(self):
        arr = R.arrivals()
        board, async_ = R.summary(R.board_process(arr)), R.summary(R.async_process(arr))
        self.assertLess(async_[0], board[0])
        self.assertEqual(len(R.board_process(arr)), len(arr))


if __name__ == '__main__':
    unittest.main()
