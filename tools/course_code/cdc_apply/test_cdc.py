"""Tests for events.py and apply.py.  Run: python -m unittest test_cdc.py"""
import random
import unittest

from apply import apply_guarded, apply_history, apply_naive, connect, current
from events import generate, unwrap


class EventTests(unittest.TestCase):
    def test_envelope_and_tombstones(self):
        events, _ = generate()
        deletes = [i for i, (_, v) in enumerate(events) if v and v['op'] == 'd']
        for i in deletes:
            self.assertIsNone(events[i + 1][1])            # tombstone follows each delete
            self.assertIsNone(events[i][1]['after'])
        lsns = [v['source']['lsn'] for _, v in events if v]
        self.assertEqual(lsns, sorted(lsns))

    def test_unwrap(self):
        events, _ = generate()
        self.assertEqual(unwrap(events[0][1])['__op'], 'r')
        self.assertIsNone(unwrap(None))


class ApplyTests(unittest.TestCase):
    def setUp(self):
        self.events, self.source = generate()

    def test_in_order_both_correct(self):
        for fn, g in ((apply_naive, False), (apply_guarded, True)):
            db = connect()
            fn(db, self.events)
            self.assertEqual(current(db, g), self.source)

    def test_replayed_range_breaks_naive_only(self):
        stream = self.events + self.events[3:9]
        db = connect()
        apply_naive(db, stream)
        self.assertNotEqual(current(db), self.source)
        db = connect()
        apply_guarded(db, stream)
        self.assertEqual(current(db, True), self.source)

    def test_guarded_converges_for_any_duplication(self):
        rng = random.Random(7)
        for _ in range(20):
            stream = list(self.events)
            for _ in range(5):                           # replay random earlier ranges
                a = rng.randrange(len(self.events))
                stream += self.events[a:a + rng.randrange(1, 6)]
            db = connect()
            apply_guarded(db, stream)
            self.assertEqual(current(db, True), self.source)

    def test_history_idempotent(self):
        db = connect()
        apply_history(db, self.events)
        n = db.execute('SELECT COUNT(*) FROM customers_history').fetchone()[0]
        apply_history(db, self.events)
        self.assertEqual(db.execute('SELECT COUNT(*) FROM customers_history').fetchone()[0], n)
        open_ids = {r[0] for r in db.execute('SELECT id FROM customers_history WHERE valid_to IS NULL')}
        self.assertEqual(open_ids, set(self.source))


if __name__ == '__main__':
    unittest.main()
