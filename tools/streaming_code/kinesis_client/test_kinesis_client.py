import json
import unittest

from consumer import SHARD_END, Checkpoints, Deduplicator, read_shard, read_stream
from fake_kinesis import ClientError, FakeKinesis
from producer import MAX_RECORDS_PER_REQUEST, backoff, chunks, publish, put_with_retry, to_entry

STREAM = 'bank-transactions'


def events(n, accounts=3):
    return [{'event_id': f'E{i}', 'account_id': f'A-{100 + i % accounts}', 'amount': i} for i in range(n)]


def ids(records):
    return [json.loads(r['Data'])['event_id'] for r in records]


class ProducerTests(unittest.TestCase):
    def test_same_partition_key_goes_to_same_shard(self):
        k = FakeKinesis(shard_count=4)
        publish(k, STREAM, [{'event_id': f'E{i}', 'account_id': 'A-101', 'amount': i} for i in range(5)])
        self.assertEqual(sorted(len(s.records) for s in k.shards), [0, 0, 0, 5])

    def test_only_failed_records_are_retried(self):
        k = FakeKinesis()
        k.throttle = [{1, 3}]
        calls = []
        original = k.put_records
        k.put_records = lambda **kw: calls.append(len(kw['Records'])) or original(**kw)
        stats, dead = put_with_retry(k, STREAM, [to_entry(e) for e in events(6)], sleep=lambda s: None)
        self.assertEqual(calls, [6, 2])
        self.assertEqual((stats['sent'], stats['throttled'], dead), (6, 2, []))

    def test_gives_up_after_max_attempts(self):
        k = FakeKinesis()
        k.throttle = [{0}, {0}, {0}]
        stats, dead = put_with_retry(k, STREAM, [to_entry(e) for e in events(2)], max_attempts=3, sleep=lambda s: None)
        self.assertEqual((stats['sent'], stats['attempts'], len(dead)), (1, 3, 1))
        self.assertEqual(json.loads(dead[0]['Data'])['event_id'], 'E0')

    def test_backoff_grows_and_is_capped(self):
        self.assertEqual([backoff(a, rand=lambda: 1.0) for a in range(8)], [0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 5.0, 5.0])
        self.assertEqual(backoff(3, rand=lambda: 0.5), 0.4)

    def test_chunks_respect_record_count(self):
        sizes = [len(c) for c in chunks(to_entry(e) for e in events(1201))]
        self.assertEqual(sizes, [MAX_RECORDS_PER_REQUEST, MAX_RECORDS_PER_REQUEST, 201])

    def test_chunks_respect_request_bytes(self):
        big = [{'Data': b'x' * (4 * 1024 * 1024), 'PartitionKey': 'k'} for _ in range(3)]
        self.assertEqual([len(c) for c in chunks(big)], [2, 1])


class ConsumerTests(unittest.TestCase):
    def setUp(self):
        self.now = [0.0]
        self.k = FakeKinesis(clock=lambda: self.now[0])
        publish(self.k, STREAM, events(5))
        self.shard = self.k.shards[0].id

    def test_resumes_after_crash_without_loss(self):
        cps, got = Checkpoints(), []

        def crash_on_second_batch(shard_id, records):
            if got:
                raise RuntimeError('consumer crashed')
            got.extend(ids(records))

        with self.assertRaises(RuntimeError):
            read_shard(self.k, STREAM, self.shard, cps, crash_on_second_batch, limit=2)
        self.assertEqual(got, ['E0', 'E1'])
        read_shard(self.k, STREAM, self.shard, cps, lambda s, r: got.extend(ids(r)), limit=2)
        self.assertEqual(got, ['E0', 'E1', 'E2', 'E3', 'E4'])

    def test_expired_iterator_is_replaced_from_checkpoint(self):
        cps, got, paused = Checkpoints(), [], []
        original = self.k.get_records

        def slow_get_records(**kw):            # one pause longer than 5 minutes, after the first batch
            if got and not paused:
                paused.append(True)
                self.now[0] += 301
            return original(**kw)

        self.k.get_records = slow_get_records
        read_shard(self.k, STREAM, self.shard, cps, lambda s, r: got.extend(ids(r)), limit=2)
        self.assertEqual(got, ['E0', 'E1', 'E2', 'E3', 'E4'])
        self.assertEqual(paused, [True])

    def test_expired_iterator_error_code(self):
        it = self.k.get_shard_iterator(StreamName=STREAM, ShardId=self.shard, ShardIteratorType='TRIM_HORIZON')
        self.now[0] = 301
        with self.assertRaises(ClientError) as ctx:
            self.k.get_records(ShardIterator=it['ShardIterator'])
        self.assertEqual(ctx.exception.response['Error']['Code'], 'ExpiredIteratorException')

    def test_parent_is_read_before_children_after_split(self):
        self.k.split_shard(STREAM, self.shard, str(2 ** 127))
        publish(self.k, STREAM, [{'event_id': 'LATE', 'account_id': 'A-100', 'amount': 1}])
        order = []
        cps = Checkpoints()
        read_stream(self.k, STREAM, cps, lambda s, r: order.extend((s, i) for i in ids(r)))
        self.assertEqual([i for _, i in order], ['E0', 'E1', 'E2', 'E3', 'E4', 'LATE'])
        self.assertEqual(cps.get(self.shard), SHARD_END)

    def test_duplicates_are_dropped_by_event_id(self):
        publish(self.k, STREAM, [events(1)[0]])        # a producer retry of E0
        dedup, kept = Deduplicator(), []
        read_shard(self.k, STREAM, self.shard, Checkpoints(),
                   lambda s, r: kept.extend(i for i in ids(r) if dedup.first_time(i)))
        self.assertEqual(kept, ['E0', 'E1', 'E2', 'E3', 'E4'])


if __name__ == '__main__':
    unittest.main()
