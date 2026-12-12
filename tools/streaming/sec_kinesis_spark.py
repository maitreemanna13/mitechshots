"""Phase 5b: PySpark Structured Streaming with Kinesis (brief section 7).

Facts: streams/SOURCES.md, "Phase 5". Local run: streaming_code/spark_kinesis (recorded output).
"""
import os

from ui import *
from ui import CODE_DIR
from sec_kinesis_streams import P5_VERIFIED, KAFKA

AWSLABS = 'https://github.com/awslabs/spark-sql-kinesis-connector'
EMR = 'https://docs.aws.amazon.com/emr/latest/ReleaseGuide'
GLUE = 'https://docs.aws.amazon.com/glue/latest/dg'
DBX = 'https://docs.databricks.com/aws/en'

PLATFORMS = [
 ['<strong style="white-space: nowrap;">Runtime</strong>', 'EMR 7.1.0 and later (EMR 7.14.0: Spark 3.5.8)', 'Glue streaming ETL jobs (Glue 4.0+ for timestamp start positions)', 'Databricks Runtime (EFO from 11.3 LTS, <code>streamARN</code> from 16.1)', 'Spark 3.2 and later, per the connector README'],
 ['<strong style="white-space: nowrap;">Connector</strong>', 'Built into the release image (the awslabs connector)', 'Built into Glue', 'Built into the Databricks Runtime', 'awslabs <code>spark-sql-kinesis-connector</code>, built from source (it is not on Maven Central)'],
 ['<strong style="white-space: nowrap;">Reader</strong>', '<code>readStream.format("aws-kinesis")</code>', '<code>glueContext.create_data_frame.from_options(connection_type="kinesis")</code>', '<code>readStream.format("kinesis")</code>', 'As EMR'],
 ['<strong style="white-space: nowrap;">Stream</strong>', '<code>kinesis.streamName</code> + <code>kinesis.endpointUrl</code> (required)', '<code>streamARN</code> (required)', '<code>streamName</code> or <code>streamARN</code>, not both', 'As EMR'],
 ['<strong style="white-space: nowrap;">Region</strong>', '<code>kinesis.region</code> (else inferred from the endpoint)', 'From the ARN; <code>endpointUrl</code> if needed', '<code>region</code>', 'As EMR'],
 ['<strong style="white-space: nowrap;">Start</strong>', '<code>kinesis.startingPosition</code>: <code>LATEST</code> (default), <code>TRIM_HORIZON</code>/<code>EARLIEST</code>, <code>AT_TIMESTAMP …</code>', '<code>startingPosition</code>: <code>latest</code> (default), <code>trim_horizon</code>/<code>earliest</code>, or a UTC timestamp', '<code>initialPosition</code>: <code>latest</code> (default), <code>trim_horizon</code>/<code>earliest</code>, <code>at_timestamp</code> (JSON)', 'As EMR'],
 ['<strong style="white-space: nowrap;">Auth</strong>', 'Default provider chain (the cluster\'s EC2 role); <code>kinesis.stsRoleArn</code> for another account', 'The job\'s IAM role; <code>awsSTSRoleARN</code> + <code>awsSTSSessionName</code> for another account', 'Unity Catalog service credential (<code>serviceCredential</code>), instance profile, or <code>roleArn</code>', 'Default provider chain or <code>kinesis.stsRoleArn</code>'],
 ['<strong style="white-space: nowrap;">Consumer</strong>', '<code>kinesis.consumerType</code>: <code>GetRecords</code> (default) or <code>SubscribeToShard</code> with <code>kinesis.consumerName</code>', 'Polling; EFO with <code>fanoutConsumerARN</code>', '<code>consumerMode</code>: <code>polling</code> (default) or <code>efo</code>', 'As EMR'],
 ['<strong style="white-space: nowrap;">Checkpoint</strong>', 'Spark checkpoint; connector metadata in the checkpoint folder or DynamoDB (<code>kinesis.metadataCommitterType</code>)', '<code>forEachBatch</code> option <code>checkpointLocation</code> (S3)', 'Spark checkpoint', 'As EMR'],
 ['<strong style="white-space: nowrap;">Discovery</strong>', '<code>kinesis.describeShardInterval</code> (1 s)', '<code>describeShardInterval</code> (1 s)', '<code>shardFetchInterval</code> (1 s); shards can be added without restarting', 'As EMR'],
 ['<strong style="white-space: nowrap;">Retries</strong>', '<code>kinesis.clientNumRetries</code> 5, 1 s to 10 s backoff', '<code>numRetries</code> 3, 1 s to 10 s', 'Halves the read rate after a rate-limit error ("Hit rate limit. Sleeping for 5 seconds.")', 'As EMR'],
 ['<strong style="white-space: nowrap;">Rate limit</strong>', '<code>kinesis.maxFetchRecordsPerShard</code> 100,000; <code>kinesis.getRecords.fetchIntervalMs</code> 200', '<code>maxFetchRecordsPerShard</code> 100,000; <code>idleTimeBetweenReadsInMs</code>', '<code>maxFetchRate</code> 1.0 MB/s per shard (max 2.0); <code>minFetchPeriod</code> 400 ms (min 200)', 'As EMR'],
 ['<strong style="white-space: nowrap;">Data loss</strong>', '<code>kinesis.failOnDataLoss</code> false', '<code>failOnDataLoss</code> false', '<code>failOnDataLoss</code> true (DBR 19+ per query)', 'As EMR'],
 ['<strong style="white-space: nowrap;">Deploy</strong>', '<code>spark-submit job.py</code> as an EMR step', 'A Glue streaming job (script in S3)', 'A job or notebook on a cluster', '<code>spark-submit --jars spark-streaming-sql-kinesis-connector_2.13-&lt;version&gt;.jar</code>'],
]

EMR_READ = '''from pyspark.sql import SparkSession

spark = SparkSession.builder.appName("kinesis-reader").getOrCreate()

records = (spark.readStream.format("aws-kinesis")
           .option("kinesis.region", "ap-south-1")
           .option("kinesis.streamName", "bank-transactions")
           .option("kinesis.endpointUrl", "https://kinesis.ap-south-1.amazonaws.com")
           .option("kinesis.startingPosition", "TRIM_HORIZON")       # only used when there is no checkpoint
           .option("kinesis.consumerType", "GetRecords")             # or SubscribeToShard + kinesis.consumerName
           .load())
records.printSchema()
# root
#  |-- data: binary
#  |-- streamName: string
#  |-- partitionKey: string
#  |-- sequenceNumber: string
#  |-- approximateArrivalTimestamp: timestamp
'''

GLUE_READ = '''import sys

from awsglue.context import GlueContext
from awsglue.job import Job
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext

args = getResolvedOptions(sys.argv, ["JOB_NAME", "TempDir"])
glueContext = GlueContext(SparkContext.getOrCreate())
job = Job(glueContext)
job.init(args["JOB_NAME"], args)

txns = glueContext.create_data_frame.from_options(
    connection_type="kinesis",
    connection_options={
        "streamARN": "arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions",
        "startingPosition": "TRIM_HORIZON",
        "classification": "json",
        "inferSchema": "false",
        "schema": "`transaction_id` STRING, `customer_id` STRING, `account_id` STRING, "
                  "`transaction_amount` DECIMAL(18,2), `currency` STRING, `event_time` TIMESTAMP",
        "addRecordTimestamp": "true",                 # adds __src_timestamp (Glue 4.0+)
    })


def process_batch(batch, batch_id):
    if batch.count() > 0:
        batch.write.mode("append").parquet("s3://bank-lake/curated/glue_txn/")


glueContext.forEachBatch(frame=txns, batch_function=process_batch,
                         options={"windowSize": "60 seconds",
                                  "checkpointLocation": args["TempDir"] + "/" + args["JOB_NAME"] + "/checkpoint/"})
job.commit()
'''

DBX_READ = '''records = (spark.readStream.format("kinesis")
           .option("streamARN", "arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions")
           .option("region", "ap-south-1")
           .option("serviceCredential", "kinesis-reader")       # Unity Catalog service credential (DBR 16.1+)
           .option("initialPosition", "trim_horizon")
           .option("consumerMode", "polling")                   # or "efo"
           .load())
# columns: partitionKey, data (binary), stream, shardId, sequenceNumber, approximateArrivalTimestamp
txns = records.selectExpr("partitionKey", "sequenceNumber", "CAST(data AS STRING) AS value")
'''

IAM_READ = '''{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadBankTransactions",
      "Effect": "Allow",
      "Action": ["kinesis:DescribeStreamSummary", "kinesis:ListShards",
                 "kinesis:GetShardIterator", "kinesis:GetRecords"],
      "Resource": ["arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions",
                   "arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions/*"]
    }
  ]
}'''

JOB_MODULE = '''"""kinesis_job.py: shared by every pipeline below (EMR or open-source Spark with the awslabs connector).
On Glue or Databricks replace read_kinesis(); decode() and everything after it stay the same."""
import os

from kinesis_rows import decode            # from the tested example: parse, validate, dedup key

REGION = os.environ.get("AWS_REGION", "ap-south-1")
CHECKPOINTS = os.environ.get("CHECKPOINT_ROOT", "s3://bank-lake/checkpoints/kinesis")


def read_kinesis(spark, stream="bank-transactions", start="TRIM_HORIZON"):
    return (spark.readStream.format("aws-kinesis")
            .option("kinesis.region", REGION)
            .option("kinesis.streamName", stream)
            .option("kinesis.endpointUrl", f"https://kinesis.{REGION}.amazonaws.com")
            .option("kinesis.startingPosition", start)
            .load())


def transactions(spark):
    """Decoded, validated, deduplicated within a 10-minute watermark."""
    return (decode(read_kinesis(spark))
            .withWatermark("event_time", "10 minutes")
            .dropDuplicatesWithinWatermark(["dedup_key"]))


def checkpoint(name):
    return f"{CHECKPOINTS}/{name}"
'''

PIPES = []    # (id, title, processing, sink, guarantee, code)

PIPES.append(('console', 'Kinesis → JSON parsing → console', 'Decode and parse', 'console', 'None (debugging)', '''
from pyspark.sql import SparkSession
from kinesis_job import transactions, checkpoint

spark = SparkSession.builder.appName("kinesis-console").getOrCreate()
query = (transactions(spark)
         .select("sequence_number", "partition_key", "transaction_id", "transaction_amount", "dq_error")
         .writeStream.format("console").option("truncate", "false")
         .option("checkpointLocation", checkpoint("console"))
         .start())
query.awaitTermination()
'''))

PIPES.append(('s3-raw', 'Kinesis → raw ingestion → S3', 'None: records kept as received, with their position', 'json files', 'Exactly-once files (file sink log)', '''
from pyspark.sql import SparkSession, functions as F
from kinesis_job import read_kinesis, checkpoint

spark = SparkSession.builder.appName("kinesis-raw-s3").getOrCreate()
raw = (read_kinesis(spark)
       .select(F.col("data").cast("string").alias("payload"), "partitionKey", "sequenceNumber",
               "approximateArrivalTimestamp",
               F.to_date("approximateArrivalTimestamp").alias("arrival_date")))
query = (raw.writeStream.format("json").partitionBy("arrival_date")
         .option("path", "s3://bank-lake/raw/kinesis/bank-transactions/")
         .option("checkpointLocation", checkpoint("raw_s3"))
         .trigger(processingTime="1 minute")
         .start())
query.awaitTermination()
'''))

PIPES.append(('s3-parquet', 'Kinesis → transformation → S3 Parquet', 'Validate, clean, keep good rows', 'parquet files', 'Exactly-once files (file sink log)', '''
from pyspark.sql import SparkSession, functions as F
from kinesis_job import transactions, checkpoint

spark = SparkSession.builder.appName("kinesis-parquet").getOrCreate()
curated = (transactions(spark).filter("dq_error IS NULL")
           .select("transaction_id", "customer_id", "account_id", "transaction_amount", "currency",
                   "amount_band", "event_time", "sequence_number",
                   F.to_date("event_time").alias("event_date")))
query = (curated.writeStream.format("parquet").partitionBy("event_date")
         .option("path", "s3://bank-lake/curated/transactions/")
         .option("checkpointLocation", checkpoint("curated_parquet"))
         .trigger(processingTime="1 minute")
         .start())
query.awaitTermination()
'''))

PIPES.append(('delta', 'Kinesis → data validation → Delta Lake', 'Route good rows and rejects to two Delta tables', 'delta (foreachBatch)', 'Exactly-once per batch with txnVersion', '''
from pyspark.sql import SparkSession
from kinesis_job import transactions, checkpoint

spark = SparkSession.builder.appName("kinesis-delta").getOrCreate()


def write_batch(batch, batch_id):
    batch.persist()
    for table, condition in (("bank.txn_silver", "dq_error IS NULL"), ("bank.txn_rejects", "dq_error IS NOT NULL")):
        (batch.filter(condition).write.format("delta")
              .option("txnAppId", "kinesis-delta").option("txnVersion", batch_id)   # a replayed batch is skipped
              .mode("append").saveAsTable(table))
    batch.unpersist()


query = (transactions(spark).writeStream.foreachBatch(write_batch)
         .option("checkpointLocation", checkpoint("delta"))
         .start())
query.awaitTermination()
'''))

PIPES.append(('mongodb', 'Kinesis → aggregation → MongoDB', 'Per-customer totals in 1-hour event-time windows', 'mongodb', 'At-least-once; replace by _id', '''
import os
from pyspark.sql import SparkSession, functions as F
from kinesis_job import transactions, checkpoint

spark = SparkSession.builder.appName("kinesis-mongo").getOrCreate()
hourly = (transactions(spark).filter("dq_error IS NULL")
          .groupBy("customer_id", F.window("event_time", "1 hour"))
          .agg(F.count("*").alias("txn_count"), F.sum("transaction_amount").alias("total_amount"))
          .select(F.concat_ws("|", "customer_id", F.date_format("window.start", "yyyy-MM-dd'T'HH:mm")).alias("_id"),
                  "customer_id", F.col("window.start").alias("hour"), "txn_count", "total_amount"))
query = (hourly.writeStream.format("mongodb")
         .option("spark.mongodb.connection.uri", os.environ["MONGODB_URI"])      # from a secret store
         .option("spark.mongodb.database", "bank")
         .option("spark.mongodb.collection", "hourly_customer_totals")
         .option("checkpointLocation", checkpoint("mongo"))
         .outputMode("append")
         .start())
query.awaitTermination()
'''))

PIPES.append(('redshift', 'Kinesis → transformation → Amazon Redshift', 'Clean rows, staged through S3 per batch', 'Redshift connector (foreachBatch)', 'At-least-once; MERGE from staging', '''
import os
from pyspark.sql import SparkSession, functions as F
from kinesis_job import transactions, checkpoint

spark = SparkSession.builder.appName("kinesis-redshift").getOrCreate()


def load_batch(batch, batch_id):
    (batch.filter("dq_error IS NULL")
          .select("transaction_id", "customer_id", "account_id", "transaction_amount", "currency",
                  "event_time", "sequence_number")
          .withColumn("batch_id", F.lit(batch_id))
          .write.format("io.github.spark_redshift_community.spark.redshift")
          .option("url", os.environ["REDSHIFT_JDBC_URL"])             # jdbc:redshift:iam://host:5439/dev
          .option("dbtable", "staging.kinesis_transactions")
          .option("tempdir", "s3a://example-bank-redshift-temp/kinesis/")
          .option("aws_iam_role", os.environ["REDSHIFT_COPY_ROLE_ARN"])
          .mode("append").save())


query = (transactions(spark).writeStream.foreachBatch(load_batch)
         .trigger(processingTime="15 minutes")                        # few, larger loads
         .option("checkpointLocation", checkpoint("redshift"))
         .start())
query.awaitTermination()
'''))

PIPES.append(('kafka', 'Kinesis → event enrichment → Kafka', 'Join with customer profiles, write JSON to a topic', 'kafka', 'At-least-once; transaction_id is the key', '''
import os
from pyspark.sql import SparkSession, functions as F
from kinesis_job import transactions, checkpoint

spark = SparkSession.builder.appName("kinesis-to-kafka").getOrCreate()
profiles = spark.read.parquet("s3://bank-lake/reference/customers/")     # customer_id, segment, home_branch
enriched = (transactions(spark).filter("dq_error IS NULL").join(profiles, "customer_id", "left")
            .select(F.col("transaction_id").alias("key"),
                    F.to_json(F.struct("transaction_id", "customer_id", "transaction_amount", "currency",
                                       "segment", "home_branch", "event_time")).alias("value")))
query = (enriched.writeStream.format("kafka")
         .option("kafka.bootstrap.servers", os.environ["KAFKA_BOOTSTRAP"])
         .option("topic", "bank.txn.enriched.v1")
         .option("checkpointLocation", checkpoint("kafka_enriched"))
         .start())
query.awaitTermination()
'''))

PIPES.append(('kinesis-out', 'Kinesis → transformation → Kinesis output stream', 'Clean rows to a second stream, keyed by account', 'aws-kinesis sink', 'At-least-once (consumers deduplicate)', '''
from pyspark.sql import SparkSession, functions as F
from kinesis_job import REGION, transactions, checkpoint

spark = SparkSession.builder.appName("kinesis-to-kinesis").getOrCreate()
clean = (transactions(spark).filter("dq_error IS NULL")
         .select(F.col("account_id").alias("partitionKey"),              # the sink needs partitionKey and data
                 F.to_json(F.struct("transaction_id", "customer_id", "account_id", "transaction_amount",
                                    "currency", "event_time")).alias("data")))
query = (clean.writeStream.format("aws-kinesis")
         .option("kinesis.region", REGION)
         .option("kinesis.streamName", "bank-transactions-clean")
         .option("kinesis.endpointUrl", f"https://kinesis.{REGION}.amazonaws.com")
         .option("checkpointLocation", checkpoint("kinesis_clean"))
         .outputMode("append")
         .start())
query.awaitTermination()
'''))

PIPES.append(('dynamodb', 'Kinesis → aggregation → DynamoDB', 'Running per-account totals, upserted each batch', 'boto3 (foreachBatch)', 'At-least-once; conditional, idempotent writes', '''
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError
from pyspark.sql import SparkSession, functions as F
from kinesis_job import REGION, transactions, checkpoint

spark = SparkSession.builder.appName("kinesis-dynamodb").getOrCreate()


def write_partition(rows):
    table = boto3.resource("dynamodb", region_name=REGION).Table("account_daily_totals")
    for r in rows:
        # one item per account and day; last_batch makes a replay safe
        try:
            table.update_item(
                Key={"account_id": r.account_id, "day": r.day},
                UpdateExpression="ADD txn_count :n, total_amount :a SET last_batch = :b",
                ConditionExpression="attribute_not_exists(last_batch) OR last_batch < :b",
                ExpressionAttributeValues={":n": r.txn_count, ":a": Decimal(str(r.amount)), ":b": r.batch_id})
        except ClientError as e:
            # this batch was already applied to this item: skip it
            if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
                raise


def upsert_batch(batch, batch_id):
    (batch.filter("dq_error IS NULL")
          .groupBy("account_id", F.date_format("event_time", "yyyy-MM-dd").alias("day"))
          .agg(F.count("*").alias("txn_count"), F.sum("transaction_amount").alias("amount"))
          .withColumn("batch_id", F.lit(batch_id))
          .foreachPartition(write_partition))


query = (transactions(spark).writeStream.foreachBatch(upsert_batch)
         .option("checkpointLocation", checkpoint("dynamodb"))
         .start())
query.awaitTermination()
'''))

PIPES.append(('opensearch', 'Kinesis → search indexing → OpenSearch', 'Index each transaction by id', 'opensearch', 'At-least-once; document id = transaction_id', '''
import os
from pyspark.sql import SparkSession
from kinesis_job import REGION, transactions, checkpoint

spark = SparkSession.builder.appName("kinesis-opensearch").getOrCreate()
docs = (transactions(spark).filter("dq_error IS NULL")
        .select("transaction_id", "customer_id", "account_id", "transaction_amount", "currency", "event_time"))
query = (docs.writeStream.format("opensearch")
         .option("opensearch.nodes", os.environ["OPENSEARCH_ENDPOINT"])
         .option("opensearch.port", "443").option("opensearch.net.ssl", "true")
         .option("opensearch.nodes.wan.only", "true")
         .option("opensearch.aws.sigv4.enabled", "true").option("opensearch.aws.sigv4.region", REGION)
         .option("opensearch.mapping.id", "transaction_id")
         .option("opensearch.write.operation", "upsert")
         .option("checkpointLocation", checkpoint("opensearch"))
         .start("bank-transactions"))
query.awaitTermination()
'''))

OFFSETS = [
 ['Position', 'Offset: a dense 64-bit counter per partition (0, 1, 2…)', 'Sequence number: an opaque string of up to 129 digits per shard, increasing but with gaps'],
 ['Arithmetic', '"offset + 1" is the next record; lag = end offset − committed offset', 'No arithmetic; lag comes from <code>MillisBehindLatest</code> or <code>GetRecords.IteratorAgeMilliseconds</code>'],
 ['Who stores it', 'The broker, in <code>__consumer_offsets</code> (optional for Spark, which uses its checkpoint)', 'The consumer: Spark/Flink checkpoint, KCL\'s DynamoDB table, Lambda internally'],
 ['Start options', 'earliest, latest, per-partition offsets, timestamps', 'TRIM_HORIZON, LATEST, AT_TIMESTAMP, AT/AFTER_SEQUENCE_NUMBER'],
 ['Topology changes', 'Partitions can only be added; existing data stays put', 'Shards split and merge; parents close, children take new writes'],
 ['Retention', 'Time or size per topic, can be unlimited (with tiered storage)', '24 hours to 365 days'],
]


def spark_section():
    src, out_text = recorded('spark_kinesis', 'processing_local.py')
    shared = open(os.path.join(CODE_DIR, 'spark_kinesis', 'kinesis_rows.py'), encoding='utf-8').read()
    blocks = [
     p('Apache Spark itself has no Structured Streaming source for Kinesis: its only Kinesis integration is the old '
       'DStream receiver (<code>spark-streaming-kinesis-asl</code>). Which connector you use, and its option names, '
       'therefore depend on where Spark runs. The same option written for Databricks will not work on EMR, so each '
       'platform is shown separately below. After the reader, the processing code is identical.'),
     h3('Platform comparison'),
     table(['', 'Amazon EMR', 'AWS Glue streaming', 'Databricks', 'Open-source Spark'], PLATFORMS),
     h3('Amazon EMR (and open-source Spark with the awslabs connector)'),
     code(EMR_READ, 'static', 'python', 'read_emr.py'),
     ul(['Known limits from the connector README: speculative execution must stay off, and <code>Trigger.AvailableNow</code> '
         'and continuous processing are not supported.',
         'With <code>SubscribeToShard</code> the connector registers the consumer at start and deregisters it on a '
         'graceful <code>query.stop()</code>; after a crash the registration can remain and keep costing.',
         'If two queries read the same stream in one application, cache the micro-batch (<code>persist()</code>) so the '
         'shards are read once.']),
     p('Minimum IAM permissions for a polling reader (from the connector README; EFO adds '
       '<code>SubscribeToShard</code> and the consumer registration actions):'),
     code(IAM_READ, 'static', 'json', 'kinesis-read-policy.json'),
     h3('AWS Glue streaming ETL'),
     p('Glue reads the stream and parses it with the <code>classification</code> you give, so the DataFrame already has '
       'your columns rather than a binary <code>data</code> column. Processing happens in <code>forEachBatch</code>, '
       'which also owns the checkpoint location.'),
     code(GLUE_READ, 'static', 'python', 'glue_kinesis_job.py'),
     h3('Databricks'),
     code(DBX_READ, 'static', 'python', 'databricks_kinesis.py'),
     note('Databricks streams can add shards without a restart, support <code>Trigger.AvailableNow</code> with Kinesis '
          '(DBR 13.3 LTS and later), and by default fail the query when records expired before they were read '
          '(<code>failOnDataLoss</code> true). On EMR and Glue the default is false.'),
     h3('Processing, deduplication and recovery (tested locally)'),
     p('The shared module turns connector rows into validated transactions. It reuses the Kafka chapter\'s schema and '
       'rules, and adds a <code>dedup_key</code>: the transaction id, or the sequence number for records too broken to '
       'have one.'),
     code(shared, 'local-spark-kinesis', 'python', 'kinesis_rows.py'),
     p('The run below feeds the Kafka chapter\'s ten sample events through it as Kinesis records, stops, and starts '
       'again from the checkpoint after two more records arrive: a producer retry of T9 (same event, new sequence '
       'number 2001) and a new T10.'),
     code(src, 'local-spark-kinesis', 'python', 'processing_local.py'),
     out(out_text),
     ul(['Batch 0 keeps the malformed record (no transaction id, keyed by its sequence number) and the record without an '
         'amount, each with its <code>dq_error</code>, so a sink can route them to a reject table.',
         'Batch 1 has two rows, not three: sequence 1007 is a redelivery of T1 and is dropped by the deduplication state.',
         'Batch 3 is empty: Spark ran it only to advance the watermark.',
         'After the restart, batch 4 contains only T10. T9\'s retry (sequence 2001) is dropped because T9\'s id was '
         'restored from the checkpoint\'s state store. Positions also came from the checkpoint, so nothing was read twice.']),
     callout('Recovery behaviour',
             'Spark stores the shard positions it has committed in the checkpoint (the EMR connector keeps its shard '
             'metadata next to it, or in DynamoDB). After a failure the last micro-batch is re-read and re-written, so '
             'sinks must be idempotent or transactional: the pipelines below use file-sink logs, Delta '
             '<code>txnVersion</code>, document ids or conditional writes. If the job stays down longer than the stream\'s '
             'retention, the missing records are gone; <code>failOnDataLoss</code> decides whether the query fails or '
             'skips them.', 'key'),
     h3('Ten pipelines'),
     p('Each pipeline imports this small module, so only the processing and the sink differ:'),
     code(JOB_MODULE, 'static', 'python', 'kinesis_job.py'),
     table(['Pipeline', 'Processing', 'Sink', 'Guarantee and idempotency'],
           [[f'<a href="#sk-{i}">{t}</a>', proc, f'<code>{sink}</code>', g] for i, t, proc, sink, g, _ in PIPES]),
    ]
    for i, t, proc, sink, g, c in PIPES:
        blocks.append(f'<h3 id="sk-{i}" style="font-size: 19px; margin: 26px 0 6px;">{t}</h3>')
        blocks.append(code(c.lstrip('\n'), 'static', 'python', f'kinesis_{i.replace("-", "_")}.py'))
    blocks += [
     p(f'Dependencies, authentication and per-sink caveats (Redshift staging and MERGE, MongoDB replace by '
       f'<code>_id</code>, OpenSearch document ids, DynamoDB throughput) are the same as for Kafka and are explained '
       f'with each sink in <a href="{KAFKA}#spark-kafka-sinks">PySpark streaming destinations</a>. On EMR 7.x use the '
       f'Spark 3.5 builds of each connector (for example MongoDB connector 10.x), not the Spark 4 builds listed there.'),
     h3('Kafka offsets versus Kinesis sequence numbers'),
     table(['', 'Kafka offset', 'Kinesis sequence number'], OFFSETS),
     refs([('Spark structured streaming Kinesis connector on EMR', EMR + '/emr-spark-structured-streaming-kinesis.html'),
           ('Amazon EMR 7.14.0 release', EMR + '/emr-7140-release.html'),
           ('awslabs spark-sql-kinesis-connector (README)', AWSLABS),
           ('AWS Glue Kinesis connections', GLUE + '/aws-glue-programming-etl-connect-kinesis-home.html'),
           ('AWS Glue enhanced fan-out', GLUE + '/aws-glue-programming-etl-connect-kinesis-efo.html'),
           ('AWS Glue streaming ETL jobs', GLUE + '/add-job-streaming.html'),
           ('AWS Glue versions', GLUE + '/release-notes.html'),
           ('Databricks: Connect to Amazon Kinesis', DBX + '/connect/streaming/kinesis'),
           ('Databricks Kinesis options', DBX + '/spark/api-options'),
           ('Spark Streaming + Kinesis (DStreams)', 'https://spark.apache.org/docs/4.1.4/streaming-kinesis-integration.html')],
          P5_VERIFIED),
    ]
    return ('spark-kinesis', 'PySpark Structured Streaming with Kinesis', blocks)
