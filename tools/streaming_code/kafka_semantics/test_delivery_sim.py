import unittest
from delivery_sim import producer_retry, consume


class DeliverySemantics(unittest.TestCase):
    def test_retry_without_idempotence_duplicates(self):
        self.assertEqual(producer_retry(False)[1], ["T1", "T2", "T2", "T3"])

    def test_retry_with_idempotence_no_duplicate(self):
        self.assertEqual(producer_retry(True)[1], ["T1", "T2", "T3"])

    def test_at_least_once_duplicates_but_no_loss(self):
        ids = consume("commit-after", crash_after=4)[1]
        self.assertEqual(sorted(set(ids)), [f"T{i}" for i in range(1, 7)])
        self.assertEqual(ids.count("T4"), 2)      # T4 processed, crash before commit, reprocessed

    def test_at_most_once_loses(self):
        ids = consume("commit-before", crash_after=4)[1]
        self.assertNotIn("T5", ids)
        self.assertNotIn("T6", ids)

    def test_idempotent_sink_exact_state(self):
        ids = consume("commit-after", crash_after=4, sink_mode="upsert")[1]
        self.assertEqual(ids, [f"T{i}" for i in range(1, 7)])


if __name__ == "__main__":
    unittest.main()
