import unittest
from cdc_apply import apply, SNAPSHOT, STREAM, REPLAY, envelope


def final(events_list):
    t, v = {}, {}
    for evs in events_list:
        t, v, _ = apply(evs, t, v)
    return {k: r["balance"] for k, r in t.items()}


class CdcApply(unittest.TestCase):
    def test_stream_result(self):
        self.assertEqual(final([SNAPSHOT, STREAM]), {"ACC-1": 300, "ACC-3": 0})

    def test_replay_is_idempotent(self):
        self.assertEqual(final([SNAPSHOT, STREAM, REPLAY]), final([SNAPSHOT, STREAM]))

    def test_late_update_cannot_resurrect_deleted_row(self):
        self.assertNotIn("ACC-2", final([SNAPSHOT, STREAM, REPLAY]))

    def test_unknown_op_fails_loudly(self):
        with self.assertRaises(ValueError):
            apply([envelope("x", "ACC-9", 1, after={"balance": 1})])


if __name__ == "__main__":
    unittest.main()
