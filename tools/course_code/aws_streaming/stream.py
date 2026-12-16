"""Kinesis Data Streams with boto3 against moto: shard sizing, hot keys, checkpointed consumers and idempotent sinks.

Shard limits used (AWS documentation, checked 2026-12-16): per shard, writes up to 1 MB/s or 1,000 records/s;
reads 2 MB/s shared by all classic consumers, or 2 MB/s per consumer with enhanced fan-out.
PutRecords takes at most 500 records per call. Assumption: the 70% headroom target is this course's choice.
"""
import json
import math
from collections import Counter

WRITE_MB, WRITE_RECORDS, READ_MB = 1.0, 1000, 2.0
STREAM, CHECKPOINTS = 'claims-events', 'stream-checkpoints'
STAGES = ['opened', 'assessed', 'approved', 'paid']


def shards_needed(events_per_s, avg_kb, consumers, fan_out=False, headroom=0.7):
    """Smallest shard count that keeps writes and reads under `headroom` of the limits."""
    mb = events_per_s * avg_kb / 1024
    write = max(mb / WRITE_MB, events_per_s / WRITE_RECORDS)
    read = mb / READ_MB if fan_out else mb * consumers / READ_MB
    return math.ceil(max(write, read) / headroom)


def events(claims=400, hot_share=0.0):
    """Four stage events per claim. With hot_share > 0 that share of events uses one bulk key instead."""
    out, n = [], 0
    for stage_no, stage in enumerate(STAGES, start=1):
        for c in range(1, claims + 1):
            n += 1
            key = f'C{c:04d}'
            if hot_share and (n * 7919) % 100 < hot_share * 100:
                key = 'BULK-IMPORT'
            out.append({'event_id': f'E{n:05d}', 'claim_id': f'C{c:04d}', 'key': key,
                        'version': stage_no, 'stage': stage})
    return out


def create(kinesis, dynamodb, shards=4):
    kinesis.create_stream(StreamName=STREAM, ShardCount=shards)
    dynamodb.create_table(TableName=CHECKPOINTS, KeySchema=[{'AttributeName': 'shard', 'KeyType': 'HASH'}],
                          AttributeDefinitions=[{'AttributeName': 'shard', 'AttributeType': 'S'}],
                          BillingMode='PAY_PER_REQUEST')


def produce(kinesis, evs):
    """PutRecords in batches of 500. Returns records per shard and failed records."""
    per_shard, failed = Counter(), 0
    for i in range(0, len(evs), 500):
        batch = evs[i:i + 500]
        resp = kinesis.put_records(StreamName=STREAM, Records=[
            {'Data': json.dumps(e).encode(), 'PartitionKey': e['key']} for e in batch])
        failed += resp['FailedRecordCount']
        per_shard.update(r['ShardId'] for r in resp['Records'] if 'ShardId' in r)
    return per_shard, failed


class AppendSink:
    """Appends every record it is given: retries create duplicates."""
    def __init__(self):
        self.rows = []

    def write(self, e):
        self.rows.append(e)


class StateSink:
    """Keeps the latest stage per claim, applying an event only if its version is newer: safe to replay."""
    def __init__(self):
        self.state, self.ignored = {}, 0

    def write(self, e):
        cur = self.state.get(e['claim_id'])
        if cur and cur['version'] >= e['version']:
            self.ignored += 1
            return
        self.state[e['claim_id']] = {'version': e['version'], 'stage': e['stage']}


class Crash(Exception):
    pass


def consume(kinesis, dynamodb, sinks, batch=100, crash_at=None):
    """Read every shard from its checkpoint. Checkpoint after each batch. Optionally crash mid-batch."""
    seen = 0
    shards = kinesis.describe_stream(StreamName=STREAM)['StreamDescription']['Shards']
    for shard in shards:
        sid = shard['ShardId']
        cp = dynamodb.get_item(TableName=CHECKPOINTS, Key={'shard': {'S': sid}}).get('Item')
        args = ({'ShardIteratorType': 'AFTER_SEQUENCE_NUMBER', 'StartingSequenceNumber': cp['seq']['S']}
                if cp else {'ShardIteratorType': 'TRIM_HORIZON'})
        it = kinesis.get_shard_iterator(StreamName=STREAM, ShardId=sid, **args)['ShardIterator']
        while True:
            resp = kinesis.get_records(ShardIterator=it, Limit=batch)
            if not resp['Records']:
                break
            for r in resp['Records']:
                e = json.loads(r['Data'])
                for s in sinks:
                    s.write(e)
                seen += 1
                if crash_at is not None and seen == crash_at:
                    raise Crash(f'crashed after {seen} records, before the checkpoint')
            dynamodb.put_item(TableName=CHECKPOINTS, Item={'shard': {'S': sid},
                                                           'seq': {'S': resp['Records'][-1]['SequenceNumber']}})
            it = resp['NextShardIterator']
    return seen
