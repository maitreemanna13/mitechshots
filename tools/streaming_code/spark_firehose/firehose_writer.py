"""Write a Structured Streaming micro-batch to Amazon Data Firehose with boto3 (there is no Spark Firehose sink).

Use from foreachBatch:  query = df.writeStream.foreachBatch(writer("bank-txn-to-s3")).option(...).start()

- foreachPartition: each executor task sends its own partition; nothing is collected to the driver;
- one boto3 client per partition, created on the executor (clients cannot be pickled from the driver);
- requests of at most 500 records and 4 MiB, built while iterating, so a partition is never held in memory;
- PutRecordBatch partial failures: only the failed records are resent, with capped, jittered backoff;
- bounded: after MAX_ATTEMPTS the task raises, the micro-batch fails, and Spark does not advance the
  checkpoint. On restart the whole micro-batch is sent again, so records that were already accepted are
  delivered twice. Firehose has no idempotent put: deduplicate downstream on a business key.
- credentials: the executor's IAM role through the default provider chain.
"""
import json
import os
import random
import time

MAX_RECORDS = int(os.environ.get("FIREHOSE_MAX_RECORDS", "500"))    # per request; the API limit is 500
MAX_BYTES = 4 * 1024 * 1024                                         # per request
MAX_RECORD = 1000 * 1024                                            # per record, before base64
MAX_ATTEMPTS = int(os.environ.get("FIREHOSE_MAX_ATTEMPTS", "5"))
BACKOFF_BASE = float(os.environ.get("FIREHOSE_BACKOFF_BASE", "0.2"))


def make_client():
    fake = os.environ.get("FIREHOSE_FAKE_DIR")
    if fake:                                       # local runs only: a file-backed stand-in
        from local_fake import FileFirehose
        return FileFirehose(fake)
    import boto3
    return boto3.client("firehose", region_name=os.environ.get("AWS_REGION", "ap-south-1"))


def send(client, stream, records):
    """Send one request's records; retry only failures. Raises when records are still failing."""
    pending = records
    for attempt in range(MAX_ATTEMPTS):
        resp = client.put_record_batch(DeliveryStreamName=stream, Records=pending)
        if resp["FailedPutCount"] == 0:
            return
        pending = [r for r, res in zip(pending, resp["RequestResponses"]) if "ErrorCode" in res]
        time.sleep(random.random() * min(5.0, BACKOFF_BASE * 2 ** attempt))
    raise RuntimeError(f"{len(pending)} record(s) still failing after {MAX_ATTEMPTS} attempts")


def send_partition(rows, stream):
    client = make_client()
    batch, size = [], 0
    for row in rows:
        data = (row.json + "\n").encode("utf-8")
        if len(data) > MAX_RECORD:
            raise ValueError("record over 1,000 KiB: store it in S3 and send a reference instead")
        if batch and (len(batch) == MAX_RECORDS or size + len(data) > MAX_BYTES):
            send(client, stream, batch)
            batch, size = [], 0
        batch.append({"Data": data})
        size += len(data)
    if batch:
        send(client, stream, batch)


def writer(stream):
    def write_batch(df, batch_id):
        df.selectExpr("to_json(struct(*)) AS json").foreachPartition(lambda rows: send_partition(rows, stream))
    return write_batch
