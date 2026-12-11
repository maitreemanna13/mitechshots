import json
import unittest

from pipeline import EVENTS, Collection, WindowJob, checksum, run, to_json

RECORDS = [to_json(e) for e in EVENTS]


def upsert_into(coll):
    return lambda d: coll.replace_one({'_id': d['_id']}, d, upsert=True)


class Windows(unittest.TestCase):
    def setUp(self):
        self.coll = Collection()
        self.job, self.emitted = run(RECORDS, upsert_into(self.coll))

    def test_totals(self):
        got = {d['_id']: (d['total'], d['n']) for d in self.coll.find()}
        self.assertEqual(got['acct-1|2026-01-01 10:00'], ('22.75', 3))
        self.assertEqual(got['acct-3|2026-01-01 10:01'], ('99.00', 1))
        self.assertEqual(len(got), 6)

    def test_duplicate_and_late(self):
        self.assertEqual(self.job.state['dups'], 1)
        self.assertEqual(self.job.state['late'], 1)

    def test_last_window_open_until_end_of_input(self):
        self.assertEqual(list(self.job.state['windows']), [('acct-1', 36180)])
        closed = self.job.fire(upsert_into(self.coll), end_of_input=True)
        self.assertEqual([(d['_id'], d['total']) for d in closed], [('acct-1|2026-01-01 10:03', '8.00')])

    def test_behind_watermark_but_open_window_counts(self):
        job = WindowJob()
        for r in RECORDS[:4]:
            job.process(r, lambda d: None)
        self.assertEqual(job.watermark, 36032)             # 10:00:32
        job.process(RECORDS[5], lambda d: None)            # e05 at 10:00:10
        self.assertEqual(job.state['windows'][('acct-1', 36000)], ('22.75', 3))


class Replay(unittest.TestCase):
    def test_upsert_is_idempotent(self):
        ref = Collection()
        run(RECORDS, upsert_into(ref))
        for crash in range(1, len(RECORDS) + 1):
            coll = Collection()
            run(RECORDS, upsert_into(coll), checkpoint_every=4, crash_after=crash)
            self.assertEqual(checksum(coll.find()), checksum(ref.find()), crash)

    def test_insert_same_id_fails_on_replay(self):
        coll = Collection()
        with self.assertRaises(KeyError):
            run(RECORDS, coll.insert_one, checkpoint_every=4, crash_after=10)

    def test_producer_format(self):
        v = json.loads(RECORDS[0])
        self.assertEqual(v['event_time'], '2026-01-01 10:00:05')


if __name__ == '__main__':
    unittest.main()
