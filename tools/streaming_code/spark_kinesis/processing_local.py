"""Decode, validate and deduplicate Kinesis records with Structured Streaming, then restart from the checkpoint.

Runs locally with no AWS account: a file source with the Kinesis connector's columns stands in for the stream
(see kinesis_rows.py). Run 1 processes three micro-batches and stops. Run 2 starts again with the same
checkpoint after more records arrive, and processes only those, still remembering which transaction ids it
has already seen.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'spark_kafka'))
from common import spark_session, workdir, write_batches, show
from events import BATCHES, txn
from kinesis_rows import decode, local_source, kinesis_record

# The Kafka chapter's three batches, as Kinesis records: same JSON, new positions.
seq = iter(range(1001, 2000))
RECORDS = [[kinesis_record(v, str(next(seq)), f'10:0{b}:{30 + i:02d}') for i, v in enumerate(batch)]
           for b, batch in enumerate(BATCHES)]
# Arrives while the job is stopped: a producer retry of T9 (same event, new sequence number) and a new T10.
LATER = [kinesis_record(txn('T9', 'C-101', 310.00, '10:03:05'), '2001', '10:05:01'),
         kinesis_record(txn('T10', 'C-102', 45.00, '10:04:40'), '2002', '10:05:02')]


def run(spark, src, checkpoint, label):
    print(f'== {label} ==')
    stream = (decode(local_source(spark, src))
              .withWatermark('event_time', '10 minutes')
              .dropDuplicatesWithinWatermark(['dedup_key']))       # Spark 3.5+: state kept in the checkpoint

    def report(batch, batch_id):
        rows = batch.orderBy('sequence_number').collect()
        print(f'batch {batch_id}: {len(rows)} new record(s)')
        show([r.asDict() for r in rows], ['sequence_number', 'partition_key', 'transaction_id', 'transaction_amount',
                                          'currency', 'dq_error'])

    q = (stream.writeStream.foreachBatch(report)
         .option('checkpointLocation', checkpoint)
         .trigger(availableNow=True)                 # local stand-in only: the open-source Kinesis connector does not support it
         .start())
    q.awaitTermination()


if __name__ == '__main__':
    spark = spark_session('kinesis-processing')
    base = workdir('kinesis')
    src, chk = os.path.join(base, 'stream'), os.path.join(base, 'checkpoint')
    write_batches(src, RECORDS)
    run(spark, src, chk, 'Run 1: first start')
    write_batches(os.path.join(base, 'later'), [LATER])
    os.replace(os.path.join(base, 'later', 'part-000.json'), os.path.join(src, 'part-003.json'))
    run(spark, src, chk, 'Run 2: restart with the same checkpoint')
    spark.stop()
