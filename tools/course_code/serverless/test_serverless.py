import unittest
from functions import Idempotent, Naive, chunks_needed, events, monthly_cost, waves


class Serverless(unittest.TestCase):
    def test_naive_counts_twice(self):
        n = Naive()
        for e in events():
            n.handle(e)
        self.assertEqual(n.total(), 120 + 80 + 90 + 100 + 80 + 110)

    def test_idempotent_keeps_newest(self):
        s = Idempotent()
        for e in events():
            s.handle(e)
        self.assertEqual(s.total(), 420)
        self.assertEqual(s.table['sales/2026-12-02.csv'], ('v2', 90))

    def test_same_result_in_any_order(self):
        s1, s2 = Idempotent(), Idempotent()
        for e in events():
            s1.handle(e)
        for e in reversed(events()):
            s2.handle(e)
        self.assertEqual(s1.table, s2.table)

    def test_limits(self):
        self.assertEqual(chunks_needed(40, 15), 4)
        self.assertEqual(waves(1000, 100, 20), (20, 50, 80))

    def test_break_even(self):
        per_use, cluster = monthly_cost(2000, 60, 2, 0.0001, 24, 1.0)
        self.assertEqual((per_use, cluster), (720.0, 720.0))


if __name__ == '__main__':
    unittest.main()
