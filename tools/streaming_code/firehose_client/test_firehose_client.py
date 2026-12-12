import json
import unittest

from fake_firehose import ClientError, FakeFirehose
from producer import MAX_BATCH_BYTES, backoff, chunks, publish, put_batch, to_record


def events(n):
    return [{"transaction_id": f"T{i}", "transaction_amount": i} for i in range(n)]


class Records(unittest.TestCase):
    def test_record_is_newline_terminated_json(self):
        data = to_record({"b": 1, "a": "x"})["Data"]
        self.assertTrue(data.endswith(b"\n"))
        self.assertEqual(json.loads(data), {"a": "x", "b": 1})

    def test_chunks_respect_record_count(self):
        batches, _ = chunks([to_record(e) for e in events(1201)])
        self.assertEqual([len(b) for b in batches], [500, 500, 201])

    def test_chunks_respect_request_bytes(self):
        big = [{"Data": b"x" * (900 * 1024)} for _ in range(6)]       # 6 x 900 KiB > 4 MiB
        batches, _ = chunks(big)
        self.assertTrue(all(sum(len(r["Data"]) for r in b) <= MAX_BATCH_BYTES for b in batches))
        self.assertEqual([len(b) for b in batches], [4, 2])

    def test_oversized_record_is_set_aside(self):
        batches, too_large = chunks([{"Data": b"x" * (1000 * 1024 + 1)}, to_record({"ok": 1})])
        self.assertEqual((len(batches[0]), len(too_large)), (1, 1))

    def test_fake_rejects_oversized_batch(self):
        with self.assertRaises(ClientError) as e:
            FakeFirehose().put_record_batch(DeliveryStreamName="s", Records=[{"Data": b"x"}] * 501)
        self.assertEqual(e.exception.response["Error"]["Code"], "InvalidArgumentException")


class Retries(unittest.TestCase):
    def test_only_failed_records_are_retried(self):
        fh = FakeFirehose(fail=[{1, 3}])
        stats, failed = put_batch(fh, "s", [to_record(e) for e in events(5)], sleep=lambda s: None)
        self.assertEqual(fh.calls, [("PutRecordBatch", 5), ("PutRecordBatch", 2)])
        self.assertEqual((stats["sent"], stats["retried"], failed), (5, 2, []))

    def test_gives_up_after_max_attempts(self):
        fh = FakeFirehose(fail=[{0}] * 10)
        stats, failed = put_batch(fh, "s", [to_record(e) for e in events(2)], max_attempts=3, sleep=lambda s: None)
        self.assertEqual((stats["attempts"], len(failed)), (3, 1))

    def test_backoff_is_capped(self):
        self.assertEqual([backoff(a, rand=lambda: 1.0) for a in range(8)], [0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 5.0, 5.0])

    def test_every_event_delivered_once_after_partial_failures(self):
        fh = FakeFirehose(fail=[{0, 2}, {1}], interval_s=60)
        summary, undelivered = publish(fh, "s", events(6), sleep=lambda s: None)
        fh.advance(60)
        ids = [json.loads(l)["transaction_id"] for o in fh.objects.values() for l in o.decode().splitlines()]
        self.assertEqual((sorted(ids), undelivered), (sorted(f"T{i}" for i in range(6)), []))

    def test_blind_resend_duplicates(self):
        # The documented risk: re-invoking Put after an unclear outcome can duplicate records.
        fh = FakeFirehose(interval_s=60)
        batch = [to_record(e) for e in events(3)]
        fh.put_record_batch(DeliveryStreamName="s", Records=batch)     # succeeded, but the caller timed out
        fh.put_record_batch(DeliveryStreamName="s", Records=batch)     # so it sends the batch again
        fh.advance(60)
        lines = next(iter(fh.objects.values())).decode().splitlines()
        self.assertEqual((len(lines), len(set(lines))), (6, 3))


class Buffering(unittest.TestCase):
    def test_interval_triggers_delivery(self):
        fh = FakeFirehose(interval_s=60)
        fh.put_record(DeliveryStreamName="s", Record=to_record({"a": 1}))
        fh.advance(59)
        self.assertEqual(fh.objects, {})
        fh.advance(1)
        self.assertEqual(len(fh.objects), 1)

    def test_size_triggers_delivery_first(self):
        fh = FakeFirehose(size_mb=1, interval_s=900)
        for _ in range(3):
            fh.put_record(DeliveryStreamName="s", Record={"Data": b"x" * (400 * 1024)})
        self.assertEqual([(n, why) for _, n, why in fh.flushes], [(3, "size")])

    def test_object_key_has_utc_hour_prefix(self):
        fh = FakeFirehose(name="bank-txn-to-s3", prefix="raw/txn/", interval_s=60)
        fh.put_record(DeliveryStreamName="s", Record=to_record({"a": 1}))
        fh.advance(60)
        self.assertEqual(next(iter(fh.objects)), "raw/txn/2026/12/01/10/bank-txn-to-s3-1-2026-12-01-10-01-00-0001")


if __name__ == "__main__":
    unittest.main()
