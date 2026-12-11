"""Tests for stream_lab.py.  Run: python -m unittest test_stream_lab.py  (needs PySpark and Java)"""
import os
import shutil
import tempfile
import unittest

from stream_lab import SCHEMA, Targets, session, write_files


class FakeRow:
    def __init__(self, pid, amount):
        self.payment_id, self.amount = pid, amount


class FakeBatch:
    def __init__(self, rows):
        self.rows = rows

    def select(self, *cols):
        return self

    def collect(self):
        return self.rows


class SinkTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.t = Targets(os.path.join(self.dir, 's.db'))

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_replayed_batch_is_ignored_by_idempotent_sink_only(self):
        batch = FakeBatch([FakeRow('a', 1), FakeRow('b', 2)])
        self.t.write(batch, 0)
        self.t.write(batch, 0)                        # the same batch ID again, as after a restart
        self.assertEqual(self.t.counts(), {'naive': (4, 2), 'idem': (2, 2)})

    def test_crash_raises_after_write(self):
        self.t.crash_on = 3
        with self.assertRaises(RuntimeError):
            self.t.write(FakeBatch([FakeRow('a', 1)]), 3)
        self.assertEqual(self.t.counts()['idem'], (1, 1))


class StreamTests(unittest.TestCase):
    def test_available_now_processes_each_file_once(self):
        spark = session()
        base = tempfile.mkdtemp()
        try:
            inp, ck = os.path.join(base, 'in'), os.path.join(base, 'ck')
            os.makedirs(inp)
            write_files(inp, 0, 2)
            seen = []

            def run():
                q = (spark.readStream.schema(SCHEMA).option('maxFilesPerTrigger', 1).json(inp).writeStream
                     .foreachBatch(lambda df, bid: seen.append((bid, df.count())))
                     .option('checkpointLocation', ck).trigger(availableNow=True).start())
                q.awaitTermination()
            run()
            run()                                      # nothing new: no batches
            self.assertEqual(seen, [(0, 4), (1, 4)])
        finally:
            spark.stop()
            shutil.rmtree(base, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
