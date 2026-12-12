"""Send banking transactions to an Amazon Data Firehose stream with boto3.

- newline-delimited JSON: Firehose concatenates records without delimiters, so each record ends in "\\n"
  (or enable the AppendDelimiterToRecord processor on the stream instead);
- batches of at most 500 records and 4 MiB per PutRecordBatch call; records over 1,000 KiB are set aside;
- PutRecordBatch can succeed while some records fail: only those are retried, with capped exponential
  backoff and full jitter, for a bounded number of attempts;
- credentials come from the default provider chain (an IAM role on AWS), never from the code.

Run against the in-memory fake:  python producer.py
Against AWS: publish(boto3.client("firehose"), "bank-txn-to-s3", events)
"""
import json
import logging
import random
import sys
import time

MAX_RECORD = 1000 * 1024
MAX_BATCH_RECORDS = 500
MAX_BATCH_BYTES = 4 * 1024 * 1024
log = logging.getLogger("firehose-producer")


def to_record(event):
    """One event -> one Firehose record: compact JSON plus a newline."""
    return {"Data": (json.dumps(event, separators=(",", ":"), sort_keys=True) + "\n").encode("utf-8")}


def chunks(records):
    """Split records into PutRecordBatch requests within the count and size limits.
    Returns (batches, too_large): records over 1,000 KiB cannot be sent and are returned separately."""
    batches, current, size, too_large = [], [], 0, []
    for r in records:
        n = len(r["Data"])
        if n > MAX_RECORD:
            too_large.append(r)
            continue
        if current and (len(current) == MAX_BATCH_RECORDS or size + n > MAX_BATCH_BYTES):
            batches.append(current)
            current, size = [], 0
        current.append(r)
        size += n
    if current:
        batches.append(current)
    return batches, too_large


def backoff(attempt, base=0.1, cap=5.0, rand=random.random):
    """Full jitter: a random wait between 0 and min(cap, base * 2^attempt)."""
    return rand() * min(cap, base * 2 ** attempt)


def put_batch(client, stream, batch, max_attempts=5, sleep=time.sleep, rand=random.random):
    """Send one batch; retry only the records that failed. Returns (stats, records still failing)."""
    stats = {"sent": 0, "retried": 0, "attempts": 0}
    pending = batch
    for attempt in range(max_attempts):
        stats["attempts"] += 1
        resp = client.put_record_batch(DeliveryStreamName=stream, Records=pending)
        failed = [rec for rec, res in zip(pending, resp["RequestResponses"]) if "ErrorCode" in res]
        stats["sent"] += len(pending) - len(failed)
        if not failed:
            return stats, []
        codes = sorted({res["ErrorCode"] for res in resp["RequestResponses"] if "ErrorCode" in res})
        log.warning("attempt %d: %d of %d records failed (%s)", attempt + 1, len(failed), len(pending),
                    ", ".join(codes))
        stats["retried"] += len(failed)
        pending = failed
        if attempt + 1 < max_attempts:
            sleep(backoff(attempt, rand=rand))
    return stats, pending                       # give up: hand these to a dead-letter store


def publish(client, stream, events, **kw):
    """Send all events. Returns a summary and the records that could not be delivered."""
    batches, too_large = chunks([to_record(e) for e in events])
    summary = {"events": len(events), "requests": 0, "sent": 0, "retried": 0, "too_large": len(too_large)}
    undelivered = list(too_large)
    for batch in batches:
        stats, failed = put_batch(client, stream, batch, **kw)
        summary["requests"] += stats["attempts"]
        summary["sent"] += stats["sent"]
        summary["retried"] += stats["retried"]
        undelivered += failed
    return summary, undelivered


if __name__ == "__main__":
    from fake_firehose import FakeFirehose

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s", stream=sys.stdout)
    events = [{"transaction_id": f"T{i}", "account_id": f"A-10{i % 3 + 1}", "transaction_amount": 100 + i,
               "currency": "INR", "event_time": f"2026-12-01T10:00:{i:02d}Z"} for i in range(1, 9)]

    # 1. Partial failure: two records fail, then one of the two again.
    fh = FakeFirehose(fail=[{2, 5}, {0}], size_mb=1, interval_s=60)
    waits = []
    summary, undelivered = publish(fh, "bank-txn-to-s3", events, sleep=waits.append, rand=lambda: 1.0)
    print("summary   ", summary)
    print("waits     ", waits)
    print("requests  ", fh.calls)

    # 2. Buffering: no S3 object until the 60 s interval passes.
    print("objects before interval:", len(fh.objects))
    fh.advance(60)
    for key, count, reason in fh.flushes:
        print(f"delivered {key}  records={count}  ({reason})")
    first = next(iter(fh.objects.values())).decode().splitlines()
    print("first lines:", first[:2])
    print("lines in object:", len(first), " unique ids:", len({json.loads(l)['transaction_id'] for l in first}))

    # 3. Limits: 1,201 records need 3 requests; 2 MB is too large.
    batches, too_large = chunks([to_record({"n": i}) for i in range(1201)] + [{"Data": b"x" * 2_000_000}])
    print("batch sizes", [len(b) for b in batches], " too large:", len(too_large))
