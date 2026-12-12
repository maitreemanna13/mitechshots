"""Kafka-style JSON -> Structured Streaming -> foreachBatch -> Firehose, with a failure and a restart.

Runs locally: a file source stands in for the Kafka topic (the Kafka chapter's sample events) and
FIREHOSE_FAKE_DIR switches firehose_writer to a file-backed fake Firehose (local_fake.py).
Requests carry 2 records here (FIREHOSE_MAX_RECORDS=2) so that one micro-batch needs several requests.

Run 1: T2 is throttled once and retried; then Firehose is unavailable for T7, the task gives up after
       3 attempts, the micro-batch fails, and the query stops without committing that batch.
Run 2: Firehose is back. The query restarts from the checkpoint and sends the failed micro-batch again.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'spark_kafka'))
from common import spark_session, workdir, write_batches
from events import BATCHES
from processing import parse, validate_and_clean

base = workdir('firehose')
fake = os.path.join(base, 'firehose')
os.makedirs(fake)
os.environ.update(FIREHOSE_FAKE_DIR=fake, FIREHOSE_MAX_RECORDS='2', FIREHOSE_MAX_ATTEMPTS='3',
                  FIREHOSE_BACKOFF_BASE='0.01')
from firehose_writer import writer                       # noqa: E402  (reads the settings above)


def run(spark, src, checkpoint, label):
    print(f'== {label} ==')
    clean = (validate_and_clean(parse(spark.readStream.option('maxFilesPerTrigger', 1).text(src)))
             .filter('dq_error IS NULL')
             .select('transaction_id', 'customer_id', 'transaction_amount', 'currency', 'event_time'))
    q = (clean.writeStream.foreachBatch(writer('bank-txn-to-s3'))
         .option('checkpointLocation', checkpoint)
         .trigger(availableNow=True)
         .start())
    try:
        q.awaitTermination()
    except Exception as e:                               # StreamingQueryException
        cause = next((l.strip() for l in str(e).splitlines() if l.strip().startswith('RuntimeError:')),
                     str(e).splitlines()[0])
        print('query stopped:', cause)
    log = os.path.join(fake, 'requests.log')
    for line in open(log, encoding='utf-8'):
        print('  ' + line.rstrip())
    os.remove(log)
    committed = sorted(os.listdir(os.path.join(checkpoint, 'commits')))
    print('committed micro-batches:', [c for c in committed if not c.startswith('.')])


if __name__ == '__main__':
    spark = spark_session('spark-to-firehose')
    spark.sparkContext.addPyFile(os.path.join(HERE, 'firehose_writer.py'))
    spark.sparkContext.addPyFile(os.path.join(HERE, 'local_fake.py'))
    src, chk = os.path.join(base, 'topic'), os.path.join(base, 'checkpoint')
    write_batches(src, BATCHES)

    open(os.path.join(fake, 'OUTAGE'), 'w').close()
    run(spark, src, chk, 'Run 1: T2 throttled once; Firehose unavailable for T7')
    os.remove(os.path.join(fake, 'OUTAGE'))
    run(spark, src, chk, 'Run 2: restart from the checkpoint')
    spark.stop()

    ids = [json.loads(l)['transaction_id'] for l in open(os.path.join(fake, 'delivered.jsonl'), encoding='utf-8')]
    dupes = {t: ids.count(t) for t in sorted(set(ids)) if ids.count(t) > 1}
    print(f'delivered {len(ids)} records, {len(set(ids))} distinct transaction ids; duplicates: {dupes}')
