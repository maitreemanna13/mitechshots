"""Parse, validate, enrich, window and deduplicate banking transactions with Structured Streaming.

Runs locally with no broker: a file source with maxFilesPerTrigger=1 stands in for the Kafka topic, so each
file is one micro-batch. Every transformation after CAST(value AS STRING) is the same code you would use
with format("kafka").
"""
import os

from pyspark.sql import functions as F, types as T

from common import spark_session, workdir, write_batches, show
from events import BATCHES, CUSTOMERS

TXN_SCHEMA = T.StructType([
    T.StructField('transaction_id', T.StringType()),
    T.StructField('customer_id', T.StringType()),
    T.StructField('account_id', T.StringType()),
    T.StructField('transaction_amount', T.DecimalType(18, 2)),
    T.StructField('currency', T.StringType()),
    T.StructField('transaction_type', T.StringType()),
    T.StructField('merchant_id', T.StringType()),
    T.StructField('transaction_status', T.StringType()),
    T.StructField('event_time', T.TimestampType()),
    T.StructField('ingestion_time', T.TimestampType()),
])
CURRENCIES = ['INR', 'USD', 'EUR', 'GBP']


def parse(raw):
    """raw has one string column, value: exactly what CAST(value AS STRING) gives you from Kafka."""
    return raw.select('value', F.from_json('value', TXN_SCHEMA).alias('t')).select('value', 't.*')


def validate_and_clean(df):
    currency = F.upper(F.trim('currency'))
    error = (F.when(F.col('transaction_id').isNull(), 'malformed_json')
             .when(F.col('transaction_amount').isNull(), 'missing_amount')
             .when(F.col('transaction_amount') <= 0, 'non_positive_amount')
             .when(~currency.isin(CURRENCIES), 'unknown_currency'))
    return (df.withColumn('dq_error', error)
              .withColumn('currency', currency)
              .withColumn('merchant_id', F.coalesce('merchant_id', F.lit('NONE')))
              .withColumn('amount_band', F.when(F.col('transaction_amount') >= 500, 'HIGH').otherwise('NORMAL'))
              .withColumn('ingest_lag_s', F.col('ingestion_time').cast('long') - F.col('event_time').cast('long')))


def to_dead_letter(bad):
    """Shape rejected rows for a Kafka sink: key, the original value, and the reason as a header."""
    return bad.select(F.col('transaction_id').alias('key'), 'value',
                      F.array(F.struct(F.lit('dq_error').alias('key'),
                                       F.col('dq_error').cast('binary').alias('value'))).alias('headers'))


def kafka_metadata(spark):
    print('== 1. Kafka source columns and headers (a DataFrame with the Kafka source schema) ==')
    rows = [(b'T1', BATCHES[0][0].encode(), 'bank.txn.v1', 2, 1041, '2026-12-01 10:00:11', 0,
             [('trace_id', b'4f1c'), ('source', b'atm')])]
    schema = ('key binary, value binary, topic string, partition int, offset long, timestamp string, '
              'timestampType int, headers array<struct<key: string, value: binary>>')
    kafka_df = spark.createDataFrame(rows, schema).withColumn('timestamp', F.to_timestamp('timestamp'))
    meta = kafka_df.select(
        F.col('key').cast('string').alias('key'), 'topic', 'partition', 'offset',
        F.col('timestamp').alias('kafka_ts'),
        F.expr("filter(headers, h -> h.key = 'trace_id')[0].value").cast('string').alias('trace_id'),
        F.from_json(F.col('value').cast('string'), TXN_SCHEMA).alias('t'))
    show(meta.select('key', 'topic', 'partition', 'offset', 'trace_id', 't.transaction_amount',
                     F.date_format('t.event_time', 'HH:mm:ss').alias('event_time')).collect(),
         ['key', 'topic', 'partition', 'offset', 'trace_id', 'transaction_amount', 'event_time'])


def clean_and_route(spark, src):
    print('\n== 2. Validate, cleanse, enrich (stream-static join) and route bad records ==')
    customers = spark.createDataFrame(CUSTOMERS, 'customer_id string, segment string, home_branch string')
    raw = spark.readStream.option('maxFilesPerTrigger', 1).text(src)
    enriched = validate_and_clean(parse(raw)).join(customers, 'customer_id', 'left')

    def route(batch, batch_id):
        batch.persist()
        good = batch.filter('dq_error IS NULL').orderBy('transaction_id').collect()
        bad = to_dead_letter(batch.filter('dq_error IS NOT NULL')).collect()
        print(f'-- batch {batch_id}: {len(good)} valid, {len(bad)} to the dead-letter topic')
        show(good, ['transaction_id', 'customer_id', 'transaction_amount', 'currency', 'amount_band', 'segment', 'home_branch'])
        for r in bad:
            print(f'  DLQ key={r.key} header dq_error={bytes(r.headers[0].value).decode()} value={r.value[:40]}...')
        batch.unpersist()

    q = (enriched.writeStream.foreachBatch(route)
         .option('checkpointLocation', os.path.join(os.path.dirname(src), 'chk_route'))
         .trigger(availableNow=True).start())
    q.awaitTermination()


def windows_watermark_dedup(spark, src):
    print('\n== 3. Deduplicate, then 1-minute tumbling windows with a 1-minute watermark ==')
    valid = validate_and_clean(parse(spark.readStream.option('maxFilesPerTrigger', 1).text(src))).filter('dq_error IS NULL')
    per_minute = (valid.withWatermark('event_time', '1 minute')
                  .dropDuplicatesWithinWatermark(['transaction_id'])
                  .groupBy(F.window('event_time', '1 minute'))
                  .agg(F.count('*').alias('txns'), F.sum('transaction_amount').alias('amount')))

    def emit(batch, batch_id):
        rows = batch.select(F.date_format('window.start', 'HH:mm').alias('window_start'),
                            F.date_format('window.end', 'HH:mm').alias('window_end'), 'txns', 'amount').orderBy('window_start').collect()
        print(f'-- batch {batch_id}: {len(rows)} window(s) final')
        if rows:
            show(rows, ['window_start', 'window_end', 'txns', 'amount'])

    q = (per_minute.writeStream.outputMode('append').foreachBatch(emit)
         .option('checkpointLocation', os.path.join(os.path.dirname(src), 'chk_win'))
         .trigger(availableNow=True).start())
    q.awaitTermination()
    print('-- progress per micro-batch (from query.recentProgress)')
    show([{'batchId': p['batchId'], 'numInputRows': p['numInputRows'],
           'watermark': p['eventTime']['watermark'][11:19] if p['eventTime']['watermark'] > '1970-01-02' else 'none yet',
           'stateRows': p['stateOperators'][-1]['numRowsTotal'] if p.get('stateOperators') else ''}
          for p in q.recentProgress], ['batchId', 'numInputRows', 'watermark', 'stateRows'])


def sliding_and_session(spark, src):
    print('\n== 4. Sliding and session windows (same functions, run as a batch query here) ==')
    valid = (validate_and_clean(parse(spark.read.text(src))).filter('dq_error IS NULL')
             .dropDuplicates(['transaction_id']))
    sliding = (valid.groupBy(F.window('event_time', '2 minutes', '1 minute'))
               .agg(F.count('*').alias('txns'))
               .select(F.date_format('window.start', 'HH:mm').alias('start'),
                       F.date_format('window.end', 'HH:mm').alias('end'), 'txns').orderBy('start'))
    print('-- sliding: 2-minute windows every minute (a transaction counts in two windows)')
    show(sliding.collect(), ['start', 'end', 'txns'])
    sessions = (valid.groupBy('customer_id', F.session_window('event_time', '90 seconds'))
                .agg(F.count('*').alias('txns'), F.sum('transaction_amount').alias('amount'))
                .select('customer_id', F.date_format('session_window.start', 'HH:mm:ss').alias('start'),
                        F.date_format('session_window.end', 'HH:mm:ss').alias('end'), 'txns', 'amount')
                .orderBy('customer_id', 'start'))
    print('-- session: a customer session closes after 90 seconds without a transaction')
    show(sessions.collect(), ['customer_id', 'start', 'end', 'txns', 'amount'])


def stream_stream_join(spark, base):
    print('\n== 5. Stream-stream join: authorisations to settlements within 5 minutes ==')
    auth_dir, settle_dir = os.path.join(base, 'auth'), os.path.join(base, 'settle')
    write_batches(auth_dir, [BATCHES[0][:2] + BATCHES[1][:1]])
    write_batches(settle_dir, [['{"settlement_id": "S1", "txn_id": "T1", "settle_time": "2026-12-01T10:02:00Z"}',
                                '{"settlement_id": "S2", "txn_id": "T2", "settle_time": "2026-12-01T10:03:10Z"}',
                                '{"settlement_id": "S3", "txn_id": "T6", "settle_time": "2026-12-01T10:09:00Z"}']])
    auth = (parse(spark.readStream.text(auth_dir)).select('transaction_id', 'transaction_amount', 'event_time')
            .withWatermark('event_time', '2 minutes'))
    settle = (spark.readStream.schema('settlement_id string, txn_id string, settle_time timestamp').json(settle_dir)
              .withWatermark('settle_time', '2 minutes'))
    joined = auth.join(settle, F.expr('txn_id = transaction_id AND settle_time BETWEEN event_time '
                                      'AND event_time + INTERVAL 5 MINUTES'))
    found = []
    shown = joined.select('transaction_id', 'settlement_id', F.date_format('event_time', 'HH:mm:ss').alias('event_time'),
                          F.date_format('settle_time', 'HH:mm:ss').alias('settle_time'))
    q = (shown.writeStream.foreachBatch(lambda b, i: found.extend(b.collect()))
         .option('checkpointLocation', os.path.join(base, 'chk_join')).trigger(availableNow=True).start())
    q.awaitTermination()
    show(sorted(found, key=lambda r: r.transaction_id), ['transaction_id', 'settlement_id', 'event_time', 'settle_time'])
    print('  T6 is not matched: it settled 7m40s after the authorisation, outside the 5-minute condition.')


def main():
    base = workdir('processing')
    src = os.path.join(base, 'transactions')
    write_batches(src, BATCHES)
    spark = spark_session('processing')
    kafka_metadata(spark)
    clean_and_route(spark, src)
    windows_watermark_dedup(spark, src)
    sliding_and_session(spark, src)
    stream_stream_join(spark, base)
    spark.stop()


if __name__ == '__main__':
    main()
