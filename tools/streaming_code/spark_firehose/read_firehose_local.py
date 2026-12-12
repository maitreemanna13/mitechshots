"""Firehose -> S3 -> Structured Streaming file source -> Bronze and Silver Delta tables.

Firehose is not a stream Spark can subscribe to: it writes objects to S3. Read those objects incrementally
with the file source (or Auto Loader on Databricks). This local run builds Firehose-shaped output in a
folder: GZIP newline-delimited JSON under the default YYYY/MM/dd/HH/ (UTC arrival time) prefix.

Bronze keeps every line as received, with the object it came from, so a schema change cannot lose data.
Silver parses with an explicit schema and MERGEs on transaction_id, which removes duplicates (Firehose
and its producers deliver at least once) and accepts late events whatever object they arrive in.

Run 1: two objects from 10:05 and 10:10.   Run 2 (restart, same checkpoint): an object from 11:00 with a
late event, and an object written later into the 10:00 folder (a re-drive) that repeats T1 and adds a new
field, channel.
"""
import gzip
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'spark_kafka'))
from common import spark_session, workdir, show
from events import txn

from delta.tables import DeltaTable
from pyspark.sql import functions as F, types as T

SCHEMA = T.StructType([                                     # explicit: no inference over S3 objects
    T.StructField('transaction_id', T.StringType()), T.StructField('customer_id', T.StringType()),
    T.StructField('transaction_amount', T.DecimalType(18, 2)), T.StructField('currency', T.StringType()),
    T.StructField('event_time', T.TimestampType())])


def firehose_object(root, hour, minute, n, lines):
    """Write one object as Firehose would: <root>/2026/12/01/<HH>/<stream>-1-<time>-<id>.gz"""
    folder = os.path.join(root, '2026', '12', '01', hour)
    os.makedirs(folder, exist_ok=True)
    name = f'bank-txn-to-s3-1-2026-12-01-{hour}-{minute}-00-{n:04d}.gz'
    with gzip.open(os.path.join(folder, name), 'wt', encoding='utf-8') as f:
        f.write(''.join(l + '\n' for l in lines))


def to_bronze_and_silver(spark, bronze_path, silver_path):
    def write(batch, batch_id):
        batch = batch.persist()
        (batch.write.format('delta').mode('append')
              .option('txnAppId', 'firehose-bronze').option('txnVersion', batch_id)    # replay-safe append
              .save(bronze_path))
        parsed = (batch.select(F.from_json('line', SCHEMA).alias('t'), 'source_object')
                       .select('t.*', 'source_object')
                       .where('transaction_id IS NOT NULL')
                       .dropDuplicates(['transaction_id']))          # MERGE needs one source row per key
        (DeltaTable.forPath(spark, silver_path).alias('s')
             .merge(parsed.alias('n'), 's.transaction_id = n.transaction_id')
             .whenNotMatchedInsertAll()
             .execute())
        files = sorted({r.source_object.split('/')[-1] for r in batch.select('source_object').collect()})
        print(f'batch {batch_id}: {batch.count()} lines from {", ".join(files)}')
        batch.unpersist()
    return write


def run(spark, root, base, label):
    print(f'== {label} ==')
    bronze = (spark.readStream
              .option('maxFilesPerTrigger', 1)                 # one object per micro-batch, to show the order
              .text(os.path.join(root, '*', '*', '*', '*'))     # YYYY/MM/dd/HH; .gz is decompressed by extension
              .select(F.col('value').alias('line'),
                      F.regexp_replace(F.input_file_name(), r'^.*?/2026/', '2026/').alias('source_object'),
                      F.current_timestamp().alias('ingested_at')))
    q = (bronze.writeStream.foreachBatch(to_bronze_and_silver(spark, os.path.join(base, 'bronze'),
                                                              os.path.join(base, 'silver')))
         .option('checkpointLocation', os.path.join(base, 'checkpoint'))
         .trigger(availableNow=True)
         .start())
    q.awaitTermination()


if __name__ == '__main__':
    spark = spark_session('read-firehose-output', delta=True)
    base = workdir('firehose_s3')
    root = os.path.join(base, 'bank-lake', 'raw', 'firehose')
    spark.createDataFrame([], T.StructType(SCHEMA.fields + [T.StructField('source_object', T.StringType())])).write.format('delta').save(
        os.path.join(base, 'silver'))

    firehose_object(root, '10', '05', 1, [txn('T1', 'C-101', 250.00, '10:00:10'), txn('T2', 'C-102', 900.00, '10:00:40')])
    firehose_object(root, '10', '10', 2, [txn('T6', 'C-101', 120.00, '10:01:20'),
                                          txn('T1', 'C-101', 250.00, '10:00:10', ingested='10:01:25')])
    run(spark, root, base, 'Run 1')

    firehose_object(root, '11', '00', 3, [txn('T8', 'C-103', 40.00, '10:00:20', ingested='11:00:00'),
                                          txn('T9', 'C-101', 310.00, '10:59:05')])
    late = txn('T10', 'C-102', 45.00, '10:04:40')[:-1] + ', "channel": "UPI"}'
    firehose_object(root, '10', '20', 4, [late, txn('T1', 'C-101', 250.00, '10:00:10')])
    run(spark, root, base, 'Run 2: restart; one new hour, one object added to an earlier hour')

    print('silver (one row per transaction):')
    rows = (spark.read.format('delta').load(os.path.join(base, 'silver')).orderBy('event_time')
            .withColumn('event_time', F.date_format('event_time', 'yyyy-MM-dd HH:mm:ss')).collect())
    show([r.asDict() for r in rows], ['transaction_id', 'customer_id', 'transaction_amount', 'event_time', 'source_object'])
    b = spark.read.format('delta').load(os.path.join(base, 'bronze'))
    print(f'bronze: {b.count()} lines kept; lines mentioning "channel": {b.where(F.col("line").contains("channel")).count()}')
    spark.stop()
