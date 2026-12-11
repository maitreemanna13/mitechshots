"""An educational polling consumer for a Kinesis data stream, using GetShardIterator and GetRecords.

It shows the moving parts a real consumer library manages for you: one iterator per shard, a checkpoint per
shard, recovery from an expired iterator, parents read before children after resharding, and duplicate
handling. It is NOT a production consumer: it runs in one process, has no leases, no load balancing across
workers and no enhanced fan-out. For production use the Kinesis Client Library (KCL), a Lambda event source
mapping, or a Spark or Flink connector.

Works with a boto3 Kinesis client or, for the tests, fake_kinesis.FakeKinesis.
"""
import json

SHARD_END = 'SHARD_END'


def error_code(exc):
    return getattr(exc, 'response', {}).get('Error', {}).get('Code')


class Checkpoints:
    """shard id -> last processed sequence number, or SHARD_END once a closed shard is fully read.
    A dict here; KCL keeps the same information in a DynamoDB lease table (the 'checkpoint' attribute)."""

    def __init__(self, data=None):
        self.data = dict(data or {})

    def get(self, shard_id):
        return self.data.get(shard_id)

    def set(self, shard_id, value):
        self.data[shard_id] = value


class Deduplicator:
    """Drops events already seen, by event id. Duplicates come from producer retries (same data, new sequence
    number) and from consumer restarts (the records after the last checkpoint are read again). A real
    consumer keeps these ids in a store with a TTL, or writes idempotently (upsert by id)."""

    def __init__(self):
        self.seen = set()

    def first_time(self, event_id):
        if event_id in self.seen:
            return False
        self.seen.add(event_id)
        return True


def new_iterator(client, stream, shard_id, checkpoints, start='TRIM_HORIZON'):
    seq = checkpoints.get(shard_id)
    if seq:                                     # resume just after the last processed record
        return client.get_shard_iterator(StreamName=stream, ShardId=shard_id,
                                         ShardIteratorType='AFTER_SEQUENCE_NUMBER',
                                         StartingSequenceNumber=seq)['ShardIterator']
    return client.get_shard_iterator(StreamName=stream, ShardId=shard_id, ShardIteratorType=start)['ShardIterator']


def read_shard(client, stream, shard_id, checkpoints, process, limit=100, start='TRIM_HORIZON'):
    """Read one shard until it is caught up (or, for a closed shard, until its end). Checkpoints after each
    processed batch, so a crash re-reads at most one batch: at-least-once."""
    iterator = new_iterator(client, stream, shard_id, checkpoints, start)
    while True:
        try:
            resp = client.get_records(ShardIterator=iterator, Limit=limit)
        except Exception as exc:
            if error_code(exc) != 'ExpiredIteratorException':
                raise
            # iterators expire 5 minutes after they are issued:
            # get a fresh one from the checkpoint
            iterator = new_iterator(client, stream, shard_id, checkpoints, start)
            continue
        records = resp['Records']
        if records:
            process(shard_id, records)
            checkpoints.set(shard_id, records[-1]['SequenceNumber'])
        if resp.get('NextShardIterator') is None:              # closed shard, fully read
            checkpoints.set(shard_id, SHARD_END)
            return [c['ShardId'] for c in resp.get('ChildShards', [])]
        if not records and resp.get('MillisBehindLatest', 0) == 0:
            return []                                           # caught up; a real loop would keep polling
        iterator = resp['NextShardIterator']


def read_stream(client, stream, checkpoints, process, **kwargs):
    """One pass over every shard, in an order that keeps per-key ordering across a reshard: a child shard is
    read only after all of its parents reached SHARD_END (or have expired out of the stream)."""
    shards = {s['ShardId']: s for s in client.list_shards(StreamName=stream)['Shards']}
    done, progress = set(), True
    while progress:
        progress = False
        for sid, s in shards.items():
            if sid in done or checkpoints.get(sid) == SHARD_END:
                done.add(sid)
                continue
            parents = [p for p in (s.get('ParentShardId'), s.get('AdjacentParentShardId')) if p in shards]
            if any(checkpoints.get(p) != SHARD_END for p in parents):
                continue                                        # parent not finished yet
            read_shard(client, stream, sid, checkpoints, process, **kwargs)
            done.add(sid)
            progress = True


if __name__ == '__main__':
    from fake_kinesis import FakeKinesis
    from producer import publish

    now = [0.0]
    kinesis = FakeKinesis(shard_count=1, clock=lambda: now[0])
    publish(kinesis, 'bank-transactions', [
        {'event_id': 'E1', 'account_id': 'A-101', 'amount': 250},
        {'event_id': 'E2', 'account_id': 'A-103', 'amount': 900},
        {'event_id': 'E1', 'account_id': 'A-101', 'amount': 250},      # producer retry: same event, new sequence number
    ])
    shard0 = kinesis.shards[0]
    kinesis.split_shard('bank-transactions', shard0.id, str(2 ** 127))   # reshard: two children
    publish(kinesis, 'bank-transactions', [
        {'event_id': 'E3', 'account_id': 'A-101', 'amount': 120},
        {'event_id': 'E4', 'account_id': 'A-103', 'amount': 60},
    ])

    dedup, seen = Deduplicator(), []

    def process(shard_id, records):
        for r in records:
            e = json.loads(r['Data'])
            status = 'new' if dedup.first_time(e['event_id']) else 'duplicate, skipped'
            seen.append((shard_id[-1], r['SequenceNumber'], e['event_id'], e['account_id'], status))

    cps = Checkpoints()
    read_stream(kinesis, 'bank-transactions', cps, process)
    print('shard  seq   event  account  result')
    for row in seen:
        print(f'{row[0]:<6} {row[1]:<5} {row[2]:<6} {row[3]:<8} {row[4]}')
    print('checkpoints', cps.data)
