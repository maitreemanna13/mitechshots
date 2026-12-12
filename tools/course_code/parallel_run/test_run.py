import unittest
from changes import classify, impact
from parallel import agreed_difference, compare, gate


class Run(unittest.TestCase):
    def test_only_day_three_is_unexplained(self):
        self.assertEqual([d for d in range(1, 11) if compare(d)[2]], [3])

    def test_the_agreed_difference_grows_when_a_second_account_closes(self):
        self.assertGreater(agreed_difference(7) - agreed_difference(6), 39_000)

    def test_gate_restarts_after_a_bad_day(self):
        self.assertEqual(gate(range(1, 11))[0], 10)
        self.assertIsNone(gate(range(1, 10))[0])

    def test_a_shorter_gate_would_pass_earlier(self):
        self.assertEqual(gate(range(1, 11), needed=2)[0], 2)

    def test_finished_work_is_reopened_by_a_tighter_time(self):
        self.assertIn(('WP1', 'done'), impact('C1')[2])

    def test_kinds_of_change(self):
        self.assertEqual([classify(c) for c in ('C1', 'C2', 'C3', 'C4')],
                         ['incremental', 'simplification', 're-architecting', 'incremental'])


if __name__ == '__main__':
    unittest.main()
