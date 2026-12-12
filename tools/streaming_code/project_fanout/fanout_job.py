"""One independent Structured Streaming query per destination. Deploy each as its own job:

    spark-submit fanout_job.py delta        spark-submit fanout_job.py opensearch

Secrets and endpoints come from the environment, filled by the platform's secret store.
"""
import os
import sys

from pyspark.sql import SparkSession, functions as F

SCHEMA = 'transaction_id string, customer_id string, amount decimal(18,2), status string, version long, event_time timestamp'
ROOT = 's3://bank-stream'


def delta(batch, batch_id):
    (batch.write.format('delta').mode('append').option('txnAppId', 'fanout-delta-v1')
     .option('txnVersion', batch_id).save(f'{ROOT}/silver/transactions'))


def latest(batch):
    """One row per id: a bulk request must not carry two versions of the same document."""
    return (batch.groupBy('transaction_id').agg(F.max_by(F.struct('*'), 'version').alias('r')).select('r.*'))


def mongodb(batch, batch_id):
    (latest(batch).withColumnRenamed('transaction_id', '_id').write.format('mongodb').mode('append')
     .option('connection.uri', os.environ['MONGODB_URI']).option('database', 'bank').option('collection', 'transactions')
     .option('operationType', 'replace').option('idFieldList', '_id').option('upsertDocument', 'true').save())


def opensearch(batch, batch_id):
    (latest(batch).write.format('opensearch').mode('append')
     .option('opensearch.nodes', os.environ['OPENSEARCH_HOST']).option('opensearch.net.ssl', 'true')
     .option('opensearch.net.http.auth.user', os.environ['OPENSEARCH_USER'])
     .option('opensearch.net.http.auth.pass', os.environ['OPENSEARCH_PASSWORD'])
     .option('opensearch.mapping.id', 'transaction_id')
     .option('opensearch.mapping.version', 'version').option('opensearch.mapping.version.type', 'external_gte')
     .save('transactions'))


def topic(batch, batch_id):
    (batch.select(F.col('customer_id').alias('key'), F.to_json(F.struct('*')).alias('value')).write.format('kafka')
     .option('kafka.bootstrap.servers', os.environ['KAFKA_BOOTSTRAP']).option('topic', 'bank.txn.clean.v1').save())


SINKS = {'delta': (delta, '1 minute'), 'mongodb': (mongodb, '10 seconds'),
         'opensearch': (opensearch, '10 seconds'), 'topic': (topic, '5 seconds')}

if __name__ == '__main__':
    name = sys.argv[1]
    write, interval = SINKS[name]
    spark = SparkSession.builder.appName(f'fanout-{name}').getOrCreate()
    raw = (spark.readStream.format('kafka').option('kafka.bootstrap.servers', os.environ['KAFKA_BOOTSTRAP'])
           .option('subscribe', 'bank.txn.v1').option('startingOffsets', 'earliest')
           .option('maxOffsetsPerTrigger', 200_000).load())
    rows = raw.select(F.from_json(F.col('value').cast('string'), SCHEMA).alias('r')).select('r.*').filter('transaction_id IS NOT NULL')
    (rows.writeStream.queryName(f'fanout-{name}').foreachBatch(write)
     .option('checkpointLocation', f'{ROOT}/checkpoints/fanout-{name}')      # its own checkpoint: its own position
     .trigger(processingTime=interval).start().awaitTermination())
