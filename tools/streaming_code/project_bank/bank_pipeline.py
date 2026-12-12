"""Project 1: Kafka -> PySpark -> Delta (Bronze, Silver, Gold) -> MongoDB, for banking transactions.

Every function takes a DataFrame with the Kafka source's columns (topic, partition, offset, timestamp, key,
value), so the same code runs on a Kafka stream in production and on a file source in run_local.py.
"""
from delta.tables import DeltaTable
from pyspark.sql import functions as F

SCHEMA = ('transaction_id string, customer_id string, account_id string, transaction_amount decimal(18,2), '
          'currency string, transaction_type string, transaction_status string, event_time timestamp')
APP = 'bank-txn-v1'                      # stable for the life of the query: part of the idempotency key
LATE_AFTER_S = 15 * 60                   # later than this is still accepted, but reported


def create_tables(spark, paths):
    kafka = 'topic string, partition int, offset bigint, kafka_ts timestamp, key string, value string'
    silver = SCHEMA + ', event_date date, late boolean, partition int, offset bigint'
    for name, ddl, part in [
            ('bronze', kafka + ', batch_id bigint', ''),
            ('silver', silver, 'PARTITIONED BY (event_date)'),
            ('quarantine', kafka + ', dq_error string', ''),
            ('gold', 'account_id string, event_date date, currency string, txns bigint, debit decimal(28,2), credit decimal(28,2), '
                     'updated_by_batch bigint', '')]:
        spark.sql(f'CREATE TABLE IF NOT EXISTS delta.`{paths[name]}` ({ddl}) USING delta {part}')


def to_bronze(batch, batch_id, path):
    """Raw copy of the topic. txnAppId and txnVersion make a retried micro-batch a no-op."""
    (batch.withColumn('batch_id', F.lit(batch_id).cast('bigint')).write.format('delta').mode('append')
     .option('txnAppId', APP + '-bronze').option('txnVersion', batch_id).save(path))


def parse(batch):
    t = batch.withColumn('t', F.from_json('value', SCHEMA)).select('*', 't.*').drop('t')
    error = (F.when(F.col('transaction_id').isNull(), 'malformed_json')
             .when(F.col('account_id').isNull(), 'missing_account')
             .when(F.col('transaction_amount').isNull() | (F.col('transaction_amount') <= 0), 'bad_amount')
             .when(~F.upper('currency').isin('INR', 'USD', 'EUR'), 'unknown_currency')
             .when(F.col('event_time') > F.col('kafka_ts') + F.expr('INTERVAL 5 MINUTES'), 'event_time_in_future'))
    return (t.withColumn('dq_error', error).withColumn('currency', F.upper('currency'))
            .withColumn('event_date', F.to_date('event_time'))
            .withColumn('late', F.unix_timestamp('kafka_ts') - F.unix_timestamp('event_time') > LATE_AFTER_S))


def to_silver(spark, parsed, batch_id, paths):
    """Insert each transaction once, however often Kafka delivers it. Returns the (account, day) pairs it touched."""
    bad = parsed.filter('dq_error IS NOT NULL').select('topic', 'partition', 'offset', 'kafka_ts', 'key', 'value', 'dq_error')
    (bad.write.format('delta').mode('append').option('txnAppId', APP + '-quarantine')
     .option('txnVersion', batch_id).save(paths['quarantine']))
    cols = [f.name for f in spark.read.format('delta').load(paths['silver']).schema]
    good = parsed.filter('dq_error IS NULL').dropDuplicates(['transaction_id']).select(cols)   # MERGE needs one row per key
    (DeltaTable.forPath(spark, paths['silver']).alias('t')
     .merge(good.alias('s'), 't.event_date = s.event_date AND t.transaction_id = s.transaction_id')
     .whenNotMatchedInsertAll().execute())
    return good.select('account_id', 'event_date').distinct()


def to_gold(spark, touched, batch_id, paths):
    """Recompute the touched account-days from Silver. A late or repeated transaction cannot double-count."""
    daily = (spark.read.format('delta').load(paths['silver']).join(F.broadcast(touched), ['account_id', 'event_date'])
             .filter("transaction_status = 'APPROVED'")
             .groupBy('account_id', 'event_date', 'currency')                     # never add rupees to dollars
             .agg(F.count('*').alias('txns'),
                  F.coalesce(F.sum(F.when(F.col('transaction_type') == 'DEBIT', F.col('transaction_amount'))), F.lit(0)).cast('decimal(28,2)').alias('debit'),
                  F.coalesce(F.sum(F.when(F.col('transaction_type') == 'CREDIT', F.col('transaction_amount'))), F.lit(0)).cast('decimal(28,2)').alias('credit'))
             .withColumn('updated_by_batch', F.lit(batch_id).cast('bigint')))
    (DeltaTable.forPath(spark, paths['gold']).alias('t')
     .merge(daily.alias('s'), 't.account_id = s.account_id AND t.event_date = s.event_date AND t.currency = s.currency')
     .whenMatchedUpdateAll().whenNotMatchedInsertAll().execute())
    return daily


def make_processor(spark, paths, write_documents):
    def process(batch, batch_id):
        batch = batch.persist()
        try:
            to_bronze(batch, batch_id, paths['bronze'])
            touched = to_silver(spark, parse(batch), batch_id, paths).persist()
            write_documents(to_gold(spark, touched, batch_id, paths))      # last, and idempotent: a failure retries the batch
            touched.unpersist()
        finally:
            batch.unpersist()
    return process


def net(df, expression):
    return {r.currency: str(r.net) for r in df.groupBy('currency').agg(F.sum(F.expr(expression)).alias('net')).orderBy('currency').collect()}


def reconcile(spark, paths):
    """Every offset read must be accounted for: in Silver, in quarantine, or a duplicate of a Silver row."""
    read = lambda name: spark.read.format('delta').load(paths[name])
    bronze, silver, quarantine = read('bronze'), read('silver'), read('quarantine')
    span = bronze.groupBy('partition').agg((F.max('offset') - F.min('offset') + 1 - F.countDistinct('offset')).alias('gap'))
    ids = bronze.select(F.get_json_object('value', '$.transaction_id').alias('transaction_id'), 'partition', 'offset')
    rejected = quarantine.select('partition', 'offset')
    valid = ids.join(rejected, ['partition', 'offset'], 'left_anti')
    return dict(bronze=bronze.count(), silver=silver.count(), quarantined=rejected.count(),
                duplicates=valid.count() - valid.select('transaction_id').distinct().count(),
                missing=valid.join(silver, 'transaction_id', 'left_anti').count(),
                offset_gaps=span.agg(F.sum('gap')).first()[0],
                late=silver.filter('late').count(),
                silver_net=net(silver.filter("transaction_status = 'APPROVED'"),
                               "IF(transaction_type = 'CREDIT', transaction_amount, -transaction_amount)"),
                gold_net=net(read('gold'), 'credit - debit'))
