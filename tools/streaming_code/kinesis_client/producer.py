"""Publish transaction events to a Kinesis data stream with PutRecords, retrying only the records that failed.

Works with a boto3 Kinesis client (boto3.client("kinesis")) or, for the tests, fake_kinesis.FakeKinesis.

Limits used below (Kinesis Data Streams quotas page, checked 11 Dec 2026): PutRecords takes up to 500 records
and up to 10 MiB per request including partition keys; a shard accepts up to 1,000 records or 1 MB per second.
"""
import json
import random
import time

MAX_RECORDS_PER_REQUEST = 500
MAX_REQUEST_BYTES = 10 * 1024 * 1024


def to_entry(event):
    """One PutRecords entry. The account id is the partition key, so one account's events stay in order on one
    shard. The event id travels inside the data: Kinesis has no idempotent producer, so consumers use it to drop
    the duplicates that producer retries can create."""
    return {'Data': json.dumps(event, separators=(',', ':')).encode('utf-8'), 'PartitionKey': event['account_id']}


def chunks(entries):
    """Split entries into requests of at most 500 records and 10 MiB (data plus partition keys)."""
    batch, size = [], 0
    for e in entries:
        n = len(e['Data']) + len(e['PartitionKey'].encode('utf-8'))
        if batch and (len(batch) == MAX_RECORDS_PER_REQUEST or size + n > MAX_REQUEST_BYTES):
            yield batch
            batch, size = [], 0
        batch.append(e)
        size += n
    if batch:
        yield batch


def backoff(attempt, base=0.1, cap=5.0, rand=random.random):
    """Exponential backoff with full jitter: a random wait between 0 and min(cap, base * 2^attempt) seconds."""
    return min(cap, base * 2 ** attempt) * rand()


def put_with_retry(client, stream, entries, max_attempts=5, sleep=time.sleep, rand=random.random):
    """Send one request's worth of entries. PutRecords answers per record, in request order: a record with an
    ErrorCode failed (throttling or an internal failure) and only those are sent again. Returns a summary and
    the entries that still failed after max_attempts, for a dead-letter store."""
    pending, stats = list(entries), {'sent': 0, 'throttled': 0, 'internal': 0, 'attempts': 0}
    for attempt in range(max_attempts):
        stats['attempts'] += 1
        resp = client.put_records(StreamName=stream, Records=pending)
        retry = []
        for entry, result in zip(pending, resp['Records']):
            code = result.get('ErrorCode')
            if code is None:
                stats['sent'] += 1
            else:
                stats['throttled' if code == 'ProvisionedThroughputExceededException' else 'internal'] += 1
                retry.append(entry)
        if not retry:
            return stats, []
        pending = retry
        if attempt < max_attempts - 1:
            sleep(backoff(attempt, rand=rand))
    return stats, pending


def publish(client, stream, events, **kwargs):
    total, dead = {'sent': 0, 'throttled': 0, 'internal': 0, 'attempts': 0}, []
    for request in chunks(to_entry(e) for e in events):
        stats, failed = put_with_retry(client, stream, request, **kwargs)
        for k in total:
            total[k] += stats[k]
        dead += failed
    return total, dead


if __name__ == '__main__':
    from fake_kinesis import FakeKinesis

    events = [{'event_id': f'E{i}', 'account_id': f'A-10{i % 4 + 1}', 'amount': 100 + i} for i in range(1, 7)]
    kinesis = FakeKinesis(shard_count=2)
    kinesis.throttle = [{1, 3}, {0}]          # first call: records 2 and 4 throttled; second call: the first retry fails again
    waits = []
    stats, dead = publish(kinesis, 'bank-transactions', events, sleep=waits.append, rand=lambda: 1.0)
    print('summary   ', stats)
    print('waits (s) ', waits)
    print('dead      ', dead)
    for shard in kinesis.shards:
        print(shard.id, [(seq, key, json.loads(data)['event_id']) for seq, key, data in shard.records])
