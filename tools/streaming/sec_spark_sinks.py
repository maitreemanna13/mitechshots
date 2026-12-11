"""Group 4 (part 2): Kafka -> PySpark -> 12 destinations, the CDC pipeline to Delta Lake, and multi-sink writes."""
from ui import *

FB = '#fbe6d4'


def pipe(dest, processing, mechanism, native):
    """A small left-to-right diagram: Kafka -> Spark -> write path -> destination."""
    title = f'Kafka to {dest}'
    caption = ('A streaming sink: <code>writeStream.format(…)</code> writes each micro-batch directly.' if native else
               'No streaming sink for this destination: your code writes each micro-batch from <code>foreachBatch</code>.')
    return figure(svg(760, 100, title, f'Kafka topic bank.txn.v1 is read by Spark Structured Streaming ({processing}), '
                      f'written through {mechanism} to {dest}.',
                      box(10, 20, 130, 60, 'Kafka', 'bank.txn.v1') +
                      box(180, 20, 160, 60, 'Spark', processing, size=13) +
                      box(380, 20, 200, 60, mechanism, 'streaming sink' if native else 'your code + client library',
                          FB if not native else CARD, RUST if not native else BORDER, size=12.5) +
                      box(620, 20, 130, 60, dest, size=13) +
                      arrow(140, 50, 178, 50) + arrow(340, 50, 378, 50) + arrow(580, 50, 618, 50)), caption)


OVERVIEW = [
 ['Console', 'Native <code>format("console")</code>', 'None (not fault-tolerant)', 'Debugging only'],
 ['Kafka topic', 'Native <code>format("kafka")</code>', 'At-least-once', 'Unique id in the record; consumers deduplicate'],
 ['S3 JSON / Parquet', 'Native file sink', 'Exactly-once for Spark readers (via <code>_spark_metadata</code>)', 'Built in'],
 ['Delta Lake (append)', 'Native <code>format("delta")</code>', 'Exactly-once per batch', 'Built in'],
 ['Delta Lake (MERGE)', '<code>foreachBatch</code> + MERGE', 'Effectively once if the MERGE is idempotent', 'Business key + version (LSN) guard'],
 ['Apache Iceberg', 'Native <code>format("iceberg")</code> (runtime jar)', 'Atomic snapshot commit per batch', 'Append-only; MERGE in <code>foreachBatch</code> for upserts'],
 ['MongoDB', 'Native <code>format("mongodb")</code> (connector)', 'At-least-once writes', 'Deterministic <code>_id</code> with replace/upsert'],
 ['PostgreSQL', '<code>foreachBatch</code> (no streaming JDBC sink)', 'At-least-once', '<code>INSERT … ON CONFLICT</code> on the key'],
 ['Amazon Redshift', '<code>foreachBatch</code> + connector (batch writes via S3 staging)', 'At-least-once', 'Stage, then MERGE in Redshift'],
 ['Amazon OpenSearch', 'Native <code>format("opensearch")</code> (connector)', 'At-least-once', '<code>opensearch.mapping.id</code> as the document id'],
 ['Amazon DynamoDB', '<code>foreachBatch</code> + boto3 (no Spark streaming sink)', 'At-least-once', 'Conditional put on a version attribute'],
]

PIPELINES = []      # (id, title, dest, processing, mechanism, native, intro, code, facts, sample_in, expected, limits)

PIPELINES.append(('console', 'Kafka → console', 'Console', 'JSON parsing', 'console sink', True,
 'For development: print parsed records each micro-batch.',
 '''
from bank_stream import read_transactions, checkpoint

query = (read_transactions()
         .select("transaction_id", "customer_id", "transaction_amount", "currency", "event_time")
         .writeStream.format("console")
         .option("truncate", "false").option("numRows", 20)
         .outputMode("append")
         .trigger(processingTime="10 seconds")
         .option("checkpointLocation", checkpoint("console"))
         .start())
query.awaitTermination()
''',
 [['Dependency', '<code>spark-sql-kafka-0-10_2.13:4.1.4</code>'], ['Authentication', 'None for local Kafka; see the security chapter for SASL/IAM options passed as <code>kafka.*</code>.'],
  ['Output mode / trigger', 'Append; every 10 seconds.'], ['Guarantee', 'None: the console sink is not fault-tolerant.'],
  ['Deploy', '<code>spark-submit --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.1.4 console.py</code>']],
 '{"transaction_id": "T1", "customer_id": "C-101", "transaction_amount": 250.00, "currency": "INR", ...}',
 '-------------------------------------------\nBatch: 0\n-------------------------------------------\n+--------------+-----------+------------------+--------+-------------------+\n|transaction_id|customer_id|transaction_amount|currency|event_time         |\n+--------------+-----------+------------------+--------+-------------------+\n|T1            |C-101      |250.00            |INR     |2026-12-01 10:00:10|',
 'Driver output only; rows are collected to the driver, so keep it to development.'))

PIPELINES.append(('kafka', 'Kafka → validated Kafka topic', 'Kafka', 'validate, filter', 'kafka sink', True,
 'Keep valid transactions on a clean topic, keyed by account so downstream order per account is preserved.',
 '''
from pyspark.sql import functions as F
from bank_stream import read_transactions, checkpoint, BOOTSTRAP, TXN_SCHEMA

valid = read_transactions().filter(
    "transaction_amount > 0 AND upper(currency) IN ('INR', 'USD', 'EUR', 'GBP')")

records = valid.select(
    F.col("account_id").alias("key"),
    F.to_json(F.struct(*TXN_SCHEMA.fieldNames())).alias("value"),
    F.array(F.struct(F.lit("pipeline").alias("key"),
                     F.lit("validator-v1").cast("binary").alias("value"))).alias("headers"))

query = (records.writeStream.format("kafka")
         .option("kafka.bootstrap.servers", BOOTSTRAP)
         .option("topic", "bank.txn.validated")
         .option("kafka.acks", "all")
         .option("checkpointLocation", checkpoint("validated"))
         .start())
query.awaitTermination()
''',
 [['Dependency', '<code>spark-sql-kafka-0-10_2.13:4.1.4</code>'], ['Authentication', 'Producer security settings with the <code>kafka.</code> prefix (for example <code>kafka.security.protocol</code>, <code>kafka.sasl.mechanism</code>).'],
  ['Output mode / trigger', 'Append; default trigger.'], ['Errors and retries', 'A failed batch fails the query; on restart the batch is re-run.'],
  ['Guarantee / idempotency', 'At-least-once: a re-run batch can write records again. Consumers deduplicate on <code>transaction_id</code>.'],
  ['Performance', 'Producer batching via <code>kafka.linger.ms</code> and <code>kafka.batch.size</code>; columns: <code>value</code> required, <code>key</code>, <code>headers</code>, <code>topic</code>, <code>partition</code> optional.']],
 '{"transaction_id": "T4", "transaction_amount": null, ...}   {"transaction_id": "T5", "transaction_amount": 75.50, "currency": "usd", ...}',
 'bank.txn.validated  key=A-103  value={"transaction_id":"T5","customer_id":"C-103",...,"currency":"usd",...}\n(T4 is filtered out: a null amount fails the condition)',
 'Not exactly-once. Serializers cannot be configured: key and value must already be string or binary.'))

PIPELINES.append(('s3json', 'Kafka → S3 raw JSON', 'Amazon S3', 'raw ingestion', 'file sink', True,
 'Land every record as received, with its Kafka coordinates, so the lake can always be rebuilt from raw data.',
 '''
from pyspark.sql import functions as F
from bank_stream import read_kafka

raw = read_kafka().select(
    F.col("key").cast("string").alias("key"),
    F.col("value").cast("string").alias("value"),
    "topic", "partition", "offset", F.col("timestamp").alias("kafka_ts"),
    F.to_date("timestamp").alias("ingest_date"))

query = (raw.writeStream.format("json")
         .option("path", "s3a://example-bank-raw/bank.txn.v1/")
         .option("checkpointLocation", "s3a://example-bank-raw/_checkpoints/bank.txn.v1-json/")
         .partitionBy("ingest_date")
         .outputMode("append")
         .trigger(processingTime="1 minute")
         .start())
query.awaitTermination()
''',
 [['Dependency', '<code>hadoop-aws</code> at the same version as the Hadoop jars in your Spark build (already present on EMR and Glue).'],
  ['Authentication', 'The S3A credential provider chain: an instance profile or IAM role on EMR/Glue/EKS, or environment credentials locally. Never put keys in code.'],
  ['Checkpoint', 'Needs fast atomic rename. On S3A, Spark documents <code>spark.sql.streaming.checkpointFileManagerClass=org.apache.spark.internal.io.cloud.AbortableStreamBasedCheckpointFileManager</code> (Hadoop 3.3.1+); HDFS is the safe default on EMR.'],
  ['Output mode / trigger', 'Append only (file sinks); 1 minute to limit small files.'],
  ['Guarantee', 'Exactly-once for readers that use Spark: committed files are listed in <code>_spark_metadata</code>. Tools that list S3 directly (Athena, other engines) do not read that log and can see files from a failed batch.'],
  ['Deploy', '<code>spark-submit --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.1.4 --conf spark.sql.streaming.checkpointFileManagerClass=… s3_raw.py</code>']],
 'Kafka record: partition 2, offset 1041, key "A-101", value {"transaction_id": "T1", ...}',
 's3://example-bank-raw/bank.txn.v1/ingest_date=2026-12-01/part-00000-….json\n{"key":"A-101","value":"{\\"transaction_id\\": \\"T1\\", ...}","topic":"bank.txn.v1","partition":2,"offset":1041,"kafka_ts":"2026-12-01T10:00:11.000Z"}',
 'Many small files at short triggers; the value is stored as text, so parse it again downstream.'))

PIPELINES.append(('s3parquet', 'Kafka → S3 Parquet', 'Amazon S3', 'transform', 'file sink', True,
 'Typed, partitioned Parquet for Athena or Spark SQL.',
 '''
from pyspark.sql import functions as F
from bank_stream import read_transactions

curated = (read_transactions()
           .withColumn("currency", F.upper("currency"))
           .withColumn("event_date", F.to_date("event_time"))
           .withColumn("is_high_value", F.col("transaction_amount") >= 500))

query = (curated.writeStream.format("parquet")
         .option("path", "s3a://example-bank-curated/transactions/")
         .option("checkpointLocation", "s3a://example-bank-curated/_checkpoints/transactions-parquet/")
         .partitionBy("event_date")
         .outputMode("append")
         .trigger(processingTime="5 minutes")
         .start())
query.awaitTermination()
''',
 [['Dependency / auth / checkpoint', 'As for raw JSON.'], ['Output mode / trigger', 'Append; 5 minutes, so files are larger.'],
  ['Guarantee', 'Exactly-once through <code>_spark_metadata</code> for Spark readers.'],
  ['Performance', 'Partition by a low-cardinality column (date, not customer). Compact periodically, or use a table format (Delta, Iceberg) that can.']],
 '{"transaction_id": "T5", "transaction_amount": 75.50, "currency": "usd", "event_time": "2026-12-01T10:00:55Z", ...}',
 's3://example-bank-curated/transactions/event_date=2026-12-01/part-….snappy.parquet\nT5 | C-103 | 75.50 | USD | is_high_value=false',
 'No updates or deletes; schema changes need care because old files keep the old schema.'))

PIPELINES.append(('delta', 'Kafka → Delta Lake bronze', 'Delta Lake', 'bronze ingestion', 'delta sink', True,
 'The first table of a medallion design: raw records plus ingestion metadata, appended in commits.',
 '''
from pyspark.sql import functions as F
from bank_stream import read_kafka, checkpoint

bronze = read_kafka().select(
    F.col("key").cast("string").alias("key"),
    F.col("value").cast("string").alias("value"),
    "topic", "partition", "offset", F.col("timestamp").alias("kafka_ts"),
    F.current_timestamp().alias("_ingested_at"))

query = (bronze.writeStream.format("delta")
         .outputMode("append")
         .option("checkpointLocation", checkpoint("bronze_txn"))
         .trigger(processingTime="1 minute")
         .start("s3a://example-bank-lake/bronze/bank_txn"))
query.awaitTermination()
''',
 [['Dependency', '<code>io.delta:delta-spark_2.13:4.3.1</code> and the two session settings: <code>spark.sql.extensions=io.delta.sql.DeltaSparkSessionExtension</code>, <code>spark.sql.catalog.spark_catalog=org.apache.spark.sql.delta.catalog.DeltaCatalog</code>.'],
  ['Output mode / trigger', 'Append (or complete, which rewrites the table each batch); 1 minute.'],
  ['Guarantee', 'Each micro-batch is one Delta commit, and a re-run batch is not committed twice.'],
  ['Performance', 'Run <code>OPTIMIZE</code> on a schedule; keep the checkpoint next to, not inside, the table path.']],
 'partition 2, offset 1041, key "A-101", value {"transaction_id": "T1", ...}',
 'bronze.bank_txn  key=A-101  partition=2  offset=1041  value={"transaction_id": "T1", ...}  _ingested_at=2026-12-01 10:00:12',
 'Bronze keeps duplicates by design; deduplicate in silver.'))

PIPELINES.append(('delta-merge', 'Kafka → Delta Lake MERGE (CDC)', 'Delta Lake', 'CDC: SCD 1 and 2', 'foreachBatch + MERGE', False,
 'Applying change events needs MERGE, which is not a streaming sink, so it runs inside <code>foreachBatch</code>. The full, tested pipeline is in the next chapter, <a href="#spark-kafka-cdc-delta">Kafka to Delta Lake CDC Pipeline</a>.',
 None, [], '', '', ''))

PIPELINES.append(('iceberg', 'Kafka → Apache Iceberg', 'Iceberg', 'streaming ingestion', 'iceberg sink', True,
 'An Iceberg table written by a streaming query; each micro-batch becomes a snapshot.',
 '''
from pyspark.sql import SparkSession, functions as F

spark = (SparkSession.builder.appName("txn-to-iceberg")
         .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
         .config("spark.sql.catalog.lake", "org.apache.iceberg.spark.SparkCatalog")
         .config("spark.sql.catalog.lake.type", "hadoop")
         .config("spark.sql.catalog.lake.warehouse", "s3a://example-bank-lake/iceberg")
         .getOrCreate())

spark.sql("""CREATE TABLE IF NOT EXISTS lake.bank.transactions (
               transaction_id STRING, customer_id STRING, account_id STRING,
               transaction_amount DECIMAL(18,2), currency STRING, event_time TIMESTAMP)
             USING iceberg PARTITIONED BY (days(event_time))""")

from bank_stream import read_transactions, checkpoint     # reuses the session created above

query = (read_transactions()
         .select("transaction_id", "customer_id", "account_id", "transaction_amount", "currency", "event_time")
         .writeStream.format("iceberg")
         .outputMode("append")
         .trigger(processingTime="1 minute")
         .option("fanout-enabled", "true")                   # rows need not be sorted by partition
         .option("checkpointLocation", checkpoint("iceberg_txn"))
         .toTable("lake.bank.transactions"))
query.awaitTermination()
''',
 [['Dependency', '<code>org.apache.iceberg:iceberg-spark-runtime-4.1_2.13:1.12.0</code>; for the AWS Glue catalog and S3FileIO also <code>org.apache.iceberg:iceberg-aws-bundle:1.12.0</code>.'],
  ['Output mode / trigger', 'Append or complete. Iceberg recommends a trigger interval of at least 1 minute.'],
  ['Guarantee', 'Each micro-batch is committed atomically as one snapshot: readers see all of a batch or none of it.'],
  ['Maintenance', 'Frequent commits create many snapshots and small files. Schedule <code>expire_snapshots</code>, <code>rewrite_data_files</code> and <code>rewrite_manifests</code> (Spark procedures, <code>CALL lake.system.…</code>).']],
 '{"transaction_id": "T1", "event_time": "2026-12-01T10:00:10Z", ...}',
 'lake.bank.transactions  (snapshot per batch)  partition event_time_day=2026-12-01  T1 | C-101 | 250.00 | INR',
 'The hadoop catalog suits a demo; production on AWS usually uses the Glue or REST catalog, configured as in the Iceberg AWS documentation.'))

PIPELINES.append(('mongodb', 'Kafka → MongoDB (aggregation)', 'MongoDB', 'hourly totals', 'mongodb sink', True,
 'Hourly totals per customer, written as one document per customer and hour.',
 '''
import os
from pyspark.sql import functions as F
from bank_stream import read_transactions, checkpoint

hourly = (read_transactions()
          .withWatermark("event_time", "10 minutes")
          .groupBy("customer_id", F.window("event_time", "1 hour"))
          .agg(F.count("*").alias("txn_count"), F.sum("transaction_amount").alias("total_amount"))
          .select(F.concat_ws("|", "customer_id", F.date_format("window.start", "yyyy-MM-dd'T'HH:mm")).alias("_id"),
                  "customer_id", F.col("window.start").alias("hour"), "txn_count", "total_amount"))

query = (hourly.writeStream.format("mongodb")
         .option("spark.mongodb.connection.uri", os.environ["MONGODB_URI"])   # from a secret store
         .option("spark.mongodb.database", "bank")
         .option("spark.mongodb.collection", "hourly_customer_totals")
         .option("checkpointLocation", checkpoint("mongo_hourly"))
         .outputMode("append")              # each window written once, when final
         .start())
query.awaitTermination()
''',
 [['Dependency', '<code>org.mongodb.spark:mongo-spark-connector_2.13:11.2.0</code>'], ['Authentication', 'Credentials inside the connection URI, read from the environment or a secret manager; use TLS.'],
  ['Output mode', 'Append with a watermark, so each hourly document is written once with its final values.'],
  ['Idempotency', 'The connector\'s defaults are <code>operationType=replace</code> on <code>_id</code> with <code>upsertDocument=true</code>, so a re-run batch replaces the same documents instead of adding new ones.'],
  ['Performance', 'Writes are batched (<code>maxBatchSize</code>, default 512).']],
 'T1 (C-101, 250.00, 10:00:10), T6 (C-101, 120.00, 10:01:20)',
 '{"_id": "C-101|2026-12-01T10:00", "customer_id": "C-101", "hour": ISODate("2026-12-01T10:00:00Z"), "txn_count": 2, "total_amount": NumberDecimal("370.00")}',
 'Results appear only after the watermark passes the hour end (here up to 70 minutes later). For live running totals use update mode in a <code>foreachBatch</code> upsert instead.'))

PIPELINES.append(('postgres', 'Kafka → PostgreSQL', 'PostgreSQL', 'transform', 'foreachBatch', False,
 'Spark has no streaming JDBC sink, so each micro-batch is upserted from <code>foreachBatch</code>.',
 '''
import os

import psycopg2
from psycopg2.extras import execute_values
from pyspark.sql import Window, functions as F
from bank_stream import read_transactions, checkpoint

UPSERT = """
INSERT INTO bank.transactions
  (transaction_id, customer_id, account_id, amount, currency, status, event_time, kafka_partition, kafka_offset)
VALUES %s
ON CONFLICT (transaction_id) DO UPDATE SET
  status = EXCLUDED.status, amount = EXCLUDED.amount, event_time = EXCLUDED.event_time,
  kafka_partition = EXCLUDED.kafka_partition, kafka_offset = EXCLUDED.kafka_offset
WHERE bank.transactions.kafka_offset < EXCLUDED.kafka_offset      -- never overwrite with an older record
"""


def write_partition(rows):
    conn = psycopg2.connect(os.environ["PG_DSN"])                   # from a secret store
    try:
        with conn, conn.cursor() as cur:                           # one transaction per partition
            execute_values(cur, UPSERT, [
                (r.transaction_id, r.customer_id, r.account_id, r.transaction_amount, r.currency,
                 r.transaction_status, r.event_time, r.partition, r.offset) for r in rows], page_size=500)
    finally:
        conn.close()


def upsert_batch(batch, batch_id):
    # one row per id per batch: ON CONFLICT cannot update the same row twice in one statement
    latest = Window.partitionBy("transaction_id").orderBy(F.col("offset").desc())
    (batch.withColumn("rn", F.row_number().over(latest)).filter("rn = 1").drop("rn")
          .foreachPartition(write_partition))


query = (read_transactions().writeStream.foreachBatch(upsert_batch)
         .option("checkpointLocation", checkpoint("postgres_txn"))
         .trigger(processingTime="30 seconds")
         .start())
query.awaitTermination()
''',
 [['Dependency', '<code>psycopg2</code> on every executor. (Spark\'s own <code>write.format("jdbc")</code> with <code>org.postgresql:postgresql:42.7.15</code> can only append or overwrite, not upsert.)'],
  ['Authentication', '<code>PG_DSN</code> from a secret store; TLS with <code>sslmode=verify-full</code>.'],
  ['Errors and retries', 'An exception fails the batch; on restart Spark re-runs it with the same rows.'],
  ['Idempotency', 'Primary key on <code>transaction_id</code> plus the offset guard: re-running a batch changes nothing.'],
  ['Performance', 'One connection per partition; <code>execute_values</code> sends rows in pages. Watch the database\'s connection limit = number of concurrent tasks.']],
 'T1 at offset 1041, then T1 again at offset 1188 with status SETTLED',
 'bank.transactions: T1 | C-101 | 250.00 | INR | SETTLED | kafka_offset 1188  (one row)',
 'Ordering by offset works because all events for an account share a partition; across partitions offsets are not comparable.'))

PIPELINES.append(('redshift', 'Kafka → Amazon Redshift (aggregation)', 'Redshift', 'hourly totals', 'foreachBatch + connector', False,
 'Redshift loads are batch operations through S3 staging, so each micro-batch is written with the Redshift connector from <code>foreachBatch</code>.',
 '''
import os
from pyspark.sql import functions as F
from bank_stream import read_transactions, checkpoint

hourly = (read_transactions()
          .withWatermark("event_time", "10 minutes")
          .groupBy("customer_id", F.window("event_time", "1 hour"))
          .agg(F.count("*").alias("txn_count"), F.sum("transaction_amount").alias("total_amount"))
          .select("customer_id", F.col("window.start").alias("hour"), "txn_count", "total_amount"))


def load_batch(batch, batch_id):
    (batch.withColumn("batch_id", F.lit(batch_id))
          .write.format("io.github.spark_redshift_community.spark.redshift")
          .option("url", os.environ["REDSHIFT_JDBC_URL"])         # jdbc:redshift:iam://host:5439/dev
          .option("dbtable", "staging.hourly_customer_totals")
          .option("tempdir", "s3a://example-bank-redshift-temp/hourly/")
          .option("aws_iam_role", os.environ["REDSHIFT_COPY_ROLE_ARN"])
          .mode("append")
          .save())


query = (hourly.writeStream.foreachBatch(load_batch)
         .outputMode("append")
         .trigger(processingTime="15 minutes")                    # Redshift prefers few, larger loads
         .option("checkpointLocation", checkpoint("redshift_hourly"))
         .start())
query.awaitTermination()
''',
 [['Dependency', 'The Amazon Redshift integration for Apache Spark (on EMR 6.9.0 and later it is built in; elsewhere add the connector and the Redshift JDBC driver). AWS lists Spark 3.3–4.1 support.'],
  ['Authentication', '<code>jdbc:redshift:iam://</code> URL and an IAM role (<code>aws_iam_role</code>) that Redshift uses to read the staged files.'],
  ['Idempotency', 'A re-run batch is appended again. Load into a staging table with <code>batch_id</code>, then <code>MERGE</code> into the final table on <code>(customer_id, hour)</code> in a scheduled Redshift SQL step.'],
  ['Cost', 'The <code>tempdir</code> files are not cleaned up automatically: add an S3 lifecycle rule.'],
  ['Alternative', 'Redshift <strong>streaming ingestion</strong> reads Amazon MSK or Kinesis directly into a materialized view, with no Spark job. Prefer it when no Spark-side processing is needed.']],
 'T1 (C-101, 250.00, 10:00:10), T6 (C-101, 120.00, 10:01:20)',
 'staging.hourly_customer_totals: C-101 | 2026-12-01 10:00 | 2 | 370.00 | batch_id 14',
 'Each load is a COPY-style bulk operation with seconds of overhead; small frequent batches are slow and costly.'))

PIPELINES.append(('opensearch', 'Kafka → Amazon OpenSearch (search indexing)', 'OpenSearch', 'index documents', 'opensearch sink', True,
 'Make transactions searchable by customer, merchant and status within seconds.',
 '''
import os
from bank_stream import read_transactions, checkpoint

docs = read_transactions().select("transaction_id", "customer_id", "account_id", "merchant_id",
                                  "transaction_amount", "currency", "transaction_status", "event_time")

query = (docs.writeStream.format("opensearch")
         .option("opensearch.nodes", os.environ["OPENSEARCH_ENDPOINT"])   # domain endpoint host
         .option("opensearch.port", "443")
         .option("opensearch.net.ssl", "true")
         .option("opensearch.nodes.wan.only", "true")                     # managed service: no node discovery
         .option("opensearch.aws.sigv4.enabled", "true")                  # sign requests with the IAM role
         .option("opensearch.aws.sigv4.region", os.environ.get("AWS_REGION", "ap-south-1"))
         .option("opensearch.mapping.id", "transaction_id")               # document id: re-index replaces
         .option("opensearch.write.operation", "upsert")
         .option("checkpointLocation", checkpoint("opensearch_txn"))
         .start("bank-transactions"))
query.awaitTermination()
''',
 [['Dependency', '<code>org.opensearch.client:opensearch-spark-40_2.13:2.0.0</code>; for SigV4 also the AWS SDK v2 jars the project\'s user guide lists.'],
  ['Authentication', 'SigV4 with the job\'s IAM role (or basic auth with <code>opensearch.net.http.auth.user</code> for fine-grained access control).'],
  ['Idempotency', 'The document id comes from <code>transaction_id</code>, so a re-run batch overwrites the same documents.'],
  ['Alternative', 'Amazon OpenSearch Ingestion can read Amazon MSK directly when no Spark processing is needed.']],
 '{"transaction_id": "T1", "customer_id": "C-101", "merchant_id": "M-ACME", ...}',
 'GET bank-transactions/_doc/T1 → {"found": true, "_source": {"customer_id": "C-101", "merchant_id": "M-ACME", ...}}',
 'Index mappings should be created up front; dynamic mapping may pick types you do not want.'))

PIPELINES.append(('dynamodb', 'Kafka → Amazon DynamoDB (key-based updates)', 'DynamoDB', 'latest per account', 'foreachBatch + boto3', False,
 'Keep the latest transaction per account in a table for low-latency lookups. There is no Spark streaming sink for DynamoDB, so each partition writes with boto3.',
 '''
import os

import boto3
from pyspark.sql import Window, functions as F
from bank_stream import read_transactions, checkpoint

REGION = os.environ.get("AWS_REGION", "ap-south-1")


def write_partition(rows):
    table = boto3.resource("dynamodb", region_name=REGION).Table("account_latest_txn")
    conflict = table.meta.client.exceptions.ConditionalCheckFailedException
    for r in rows:
        try:
            table.put_item(
                Item={"account_id": r.account_id, "transaction_id": r.transaction_id,
                      "amount": r.transaction_amount, "currency": r.currency,           # Decimal, as boto3 needs
                      "status": r.transaction_status, "event_time": r.event_time.isoformat(),
                      "kafka_offset": r.offset},
                ConditionExpression="attribute_not_exists(account_id) OR kafka_offset < :o",
                ExpressionAttributeValues={":o": r.offset})
        except conflict:
            pass                                     # an equal or newer version is already stored


def upsert_batch(batch, batch_id):
    newest = Window.partitionBy("account_id").orderBy(F.col("offset").desc())
    (batch.withColumn("rn", F.row_number().over(newest)).filter("rn = 1").drop("rn")
          .foreachPartition(write_partition))


query = (read_transactions().writeStream.foreachBatch(upsert_batch)
         .option("checkpointLocation", checkpoint("dynamodb_latest"))
         .start())
query.awaitTermination()
''',
 [['Dependency', '<code>boto3</code> on every executor.'], ['Authentication', 'The executor\'s IAM role (EMR instance profile, EKS IRSA, Glue job role) with <code>dynamodb:PutItem</code> on the table.'],
  ['Idempotency and order', 'The condition keeps the item with the highest offset, so re-runs and out-of-order retries cannot go backwards.'],
  ['Throughput', 'One request per item. Without conditions, <code>Table.batch_writer()</code> groups puts into <code>BatchWriteItem</code> calls (up to 25 items or 16 MB) and resends unprocessed items, but <code>BatchWriteItem</code> cannot carry conditions.'],
  ['Errors', 'Throttling raises after the SDK\'s retries; the batch fails and is re-run. Size table capacity (or on-demand) for the peak.']],
 'T1 (A-101, offset 1041), T6 (A-101, offset 1102)',
 'account_latest_txn: {"account_id": "A-101", "transaction_id": "T6", "amount": 120.00, "kafka_offset": 1102}',
 'Per-item conditional writes cost one write unit each and are slower than batches; that is the price of ordering.'))


def sinks_section():
    blocks = [
     p('Structured Streaming has a few built-in sinks (file, Kafka, console, memory, <code>foreach</code>, <code>foreachBatch</code>), and connectors add more (Delta, Iceberg, MongoDB, OpenSearch). Anything else is written from <code>foreachBatch</code>, where each micro-batch is an ordinary DataFrame. Check that a format exists before writing <code>writeStream.format("…")</code>: there is no streaming JDBC, Redshift or DynamoDB format.'),
     table(['Destination', 'How it is written', 'Guarantee', 'Idempotency'], OVERVIEW),
     callout('Every pipeline here is static-checked', 'The code below compiles and uses the options documented by each project, but was not run against the real service: each needs a broker, an AWS account or a database. Sample input and expected output show what each pipeline is designed to produce; they are not recorded output.', 'warn'),
     p('All pipelines import <code>bank_stream.py</code> from the <a href="#spark-kafka-setup">setup chapter</a>, which creates the session and reads <code>bank.txn.v1</code>.'),
    ]
    for pid, title, dest, proc, mech, native, intro, src, facts, sin, sout, limits in PIPELINES:
        blocks += [h3(title), p(intro)]
        if src is None:
            continue
        blocks += [pipe(dest, proc, mech, native), code(src, 'static', 'python', f'{pid}.py'),
                   table(['Aspect', 'Details'], facts + [['Limitations', limits]]),
                   out(sin, 'Sample input'), out(sout, 'Expected output (not recorded)')]
    blocks.append(refs([
        ('Structured Streaming: output sinks and foreachBatch', 'https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html'),
        ('Kafka integration: writing to Kafka', 'https://spark.apache.org/docs/4.1.4/streaming/structured-streaming-kafka-integration.html'),
        ('Spark and cloud object stores', 'https://spark.apache.org/docs/latest/cloud-integration.html'),
        ('Delta Lake: table streaming reads and writes', 'https://docs.delta.io/latest/delta-streaming.html'),
        ('Iceberg: Spark Structured Streaming', 'https://iceberg.apache.org/docs/latest/spark-structured-streaming/'),
        ('Iceberg: Spark procedures', 'https://iceberg.apache.org/docs/latest/spark-procedures/'),
        ('MongoDB Spark connector: streaming write', 'https://www.mongodb.com/docs/spark-connector/current/streaming-mode/streaming-write/'),
        ('MongoDB Spark connector: write configuration', 'https://www.mongodb.com/docs/spark-connector/current/streaming-mode/streaming-write-config/'),
        ('Spark JDBC data source', 'https://spark.apache.org/docs/latest/sql-data-sources-jdbc.html'),
        ('Amazon Redshift integration for Apache Spark', 'https://docs.aws.amazon.com/redshift/latest/mgmt/spark-redshift-connector.html'),
        ('Redshift streaming ingestion', 'https://docs.aws.amazon.com/redshift/latest/dg/materialized-view-streaming-ingestion.html'),
        ('opensearch-hadoop user guide', 'https://github.com/opensearch-project/opensearch-hadoop/blob/main/USER_GUIDE.md'),
        ('DynamoDB PutItem (ConditionExpression)', 'https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_PutItem.html'),
        ('DynamoDB BatchWriteItem', 'https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_BatchWriteItem.html'),
        ('boto3 Table.batch_writer', 'https://docs.aws.amazon.com/boto3/latest/reference/services/dynamodb/table/batch_writer.html')], '11 December 2026'))
    return ('spark-kafka-sinks', 'Writing Kafka Streams to 12 Destinations', blocks)


# ---------------------------------------------------------------- 4.5 CDC to Delta

CDC_FLOW = svg(860, 152, 'CDC from PostgreSQL to Delta Lake',
               'PostgreSQL WAL is read by Debezium into Kafka topic corebank.public.accounts. A Spark streaming query reads '
               'the topic; in foreachBatch it appends raw records to a bronze Delta table, then merges the changes into an '
               'SCD Type 1 table and an SCD Type 2 history table.',
               box(10, 45, 120, 60, 'PostgreSQL', 'WAL') + box(165, 45, 120, 60, 'Debezium', 'Kafka Connect') +
               box(320, 45, 140, 60, 'Kafka', 'corebank.public.accounts', size=13) +
               box(495, 45, 120, 60, 'Spark', 'foreachBatch') +
               box(660, 5, 190, 40, 'bronze: raw records', 'append', size=12.5) +
               box(660, 55, 190, 40, 'silver SCD1: current state', 'MERGE', fill=FB, stroke=RUST, size=12.5) +
               box(660, 105, 190, 40, 'silver SCD2: history', 'MERGE', fill=FB, stroke=RUST, size=12.5) +
               arrow(130, 75, 163, 75) + arrow(285, 75, 318, 75) + arrow(460, 75, 493, 75) +
               arrow(615, 70, 658, 25) + arrow(615, 75, 658, 75) + arrow(615, 80, 658, 125))

CDC_STEPS = [
 ['Event structure', 'Debezium envelope: <code>before</code>, <code>after</code>, <code>source</code> (with <code>lsn</code>, <code>ts_ms</code>, <code>snapshot</code>), <code>op</code> (<code>r</code>, <code>c</code>, <code>u</code>, <code>d</code>), <code>ts_ms</code>. The JSON converter with schemas disabled gives just this object.'],
 ['Bronze', 'Raw key and value strings with partition and offset, appended with <code>txnAppId</code>/<code>txnVersion</code> so a retried batch is skipped.'],
 ['Silver transformation', 'Parse the envelope; take <code>after</code> for r/c/u and <code>before</code> for d; add <code>_op</code>, <code>_lsn</code>, <code>_source_ts</code>.'],
 ['Tombstones', 'Debezium follows a delete with a record whose value is null, for log compaction. It carries no data: drop it after bronze.'],
 ['Ordering in a batch', 'Several changes to one key in one micro-batch are ordered by <code>(LSN, Kafka offset)</code>, which is deterministic. SCD1 keeps the last; SCD2 keeps every one as a version.'],
 ['Out-of-order and duplicates', 'Each table stores the last applied <code>_lsn</code> per key; a change with an LSN not greater than it is ignored. Replays and late events cannot go backwards.'],
 ['Deletes', 'SCD1 marks the row <code>_deleted</code> instead of removing it, so a late older update cannot bring it back; SCD2 closes the current version and inserts nothing.'],
 ['SCD Type 2 MERGE', 'One MERGE with a staged source: a "closer" row per key (merge key = business key) ends the stored current version, and version rows (merge key NULL) never match and are inserted. The old row is closed and the new current row inserted in the same commit.'],
 ['Schema evolution', 'New nullable columns are added with <code>ALTER TABLE … ADD COLUMNS</code> before the MERGE; a type change fails loudly. Delta also offers automatic evolution (<code>spark.databricks.delta.schema.autoMerge.enabled</code>) for <code>updateAll</code>/<code>insertAll</code> merges.'],
 ['Checkpoint and restart', 'The query\'s checkpoint holds the Kafka offsets. After a restart Spark re-runs the last uncommitted batch with the same id and data; every write above is idempotent, so that is safe.'],
 ['Audit columns', '<code>_op</code>, <code>_lsn</code>, <code>_source_ts</code>, <code>_batch_id</code>; add <code>_processed_at</code> in production.'],
 ['Reconciliation', 'Compare the silver tables with the source: row counts and a checksum per key range, or (as below) a replay of the events.'],
]

CDC_KAFKA = '''
"""Production wiring: the same micro-batch logic, fed by Kafka instead of files."""
from pyspark.sql import SparkSession, functions as F

from cdc_delta import make_processor, AFTER_V2      # the tested functions shown above

spark = SparkSession.builder.appName("accounts-cdc").getOrCreate()
paths = {"bronze": "s3a://example-bank-lake/bronze/accounts_cdc",
         "scd1": "s3a://example-bank-lake/silver/accounts",
         "scd2": "s3a://example-bank-lake/silver/accounts_history"}

records = (spark.readStream.format("kafka")
           .option("kafka.bootstrap.servers", "localhost:9092")
           .option("subscribe", "corebank.public.accounts")
           .option("startingOffsets", "earliest")          # include the snapshot (op = r) on first start
           .option("maxOffsetsPerTrigger", 50000)
           .option("failOnDataLoss", "true")
           .load()
           .select("partition", "offset",
                   F.col("key").cast("string").alias("key"),
                   F.col("value").cast("string").alias("value")))   # null for tombstones

query = (records.writeStream.foreachBatch(make_processor(spark, paths, AFTER_V2, log=[]))
         .option("checkpointLocation", "s3a://example-bank-lake/_checkpoints/accounts_cdc")
         .trigger(processingTime="1 minute")
         .start())
query.awaitTermination()
'''


def cdc_delta_section():
    src, output = recorded('spark_kafka', 'cdc_delta.py')
    blocks = [
     p('This pipeline keeps two Delta tables in step with a PostgreSQL <code>accounts</code> table: the current state (SCD Type 1) and the full history (SCD Type 2). Debezium publishes every change to Kafka; Spark applies each micro-batch with MERGE inside <code>foreachBatch</code>.'),
     figure(CDC_FLOW, 'Bronze keeps the raw records for replay; the two silver tables are rebuilt from bronze if the logic changes.'),
     table(['Concern', 'How this pipeline handles it'], CDC_STEPS),
     h3('Tested: the complete micro-batch logic'),
     p('The run below feeds three micro-batches: a snapshot of three accounts; two updates to A-1 in one batch, a new account, and a delete of A-3 followed by its tombstone; then a late, older update to A-1, an update to A-2 carrying a new <code>branch</code> column, and a redelivered create of A-4. Between runs the query is stopped and restarted from its checkpoint, with the parse schema upgraded. Finally batch 1 is run again by hand, as if the job had crashed before committing it.'),
     code(src, 'local', 'python', 'tools/streaming_code/spark_kafka/cdc_delta.py'),
     out(output, 'Recorded output'),
     h3('Reading the output'),
     ul(['<strong>Two changes in one batch.</strong> A-1 changed to 1200 (LSN 110) and then 1150 (LSN 112) in batch 1. SCD1 holds 1150; SCD2 holds both versions, the 1200 version closed at the time of the second change.',
         '<strong>Delete.</strong> A-3 is soft-deleted in SCD1 and its SCD2 version is closed with no new current row. The tombstone was dropped (batch log: 5 records, 1 tombstone, 4 changes).',
         '<strong>Late and duplicate events.</strong> The LSN 109 update for A-1 and the redelivered A-4 create changed nothing.',
         '<strong>Schema evolution.</strong> The second run added the <code>branch</code> column to both tables; older rows have NULL.',
         '<strong>Restart.</strong> Run 2 processed only the new file: the checkpoint remembered that batches 0 and 1 were done.',
         '<strong>Retry.</strong> Re-running batch 1 left every table unchanged: bronze skipped the write by <code>txnVersion</code>, and the MERGEs found nothing newer.',
         '<strong>Reconciliation.</strong> Both silver tables match a replay of the source events in LSN order.']),
     callout('A common SCD Type 2 mistake', 'A MERGE that only has <code>whenMatchedUpdate</code> (close the old row) and <code>whenNotMatchedInsert</code> on the business key cannot also insert the new version of an existing key, because that key <em>matched</em>. The result is a closed row and no current row. The staged-union pattern above (closer rows with the key, version rows with a NULL merge key) does both in one atomic MERGE.', 'warn'),
     h3('Wiring it to Kafka'),
     code(CDC_KAFKA, 'static', 'python', 'accounts_cdc_job.py'),
     note('LSN ordering assumes one PostgreSQL timeline. After a failover or a fresh snapshot, LSNs can restart or repeat; plan a reconciliation or a re-snapshot into new tables. For MySQL, order by binlog file and position instead.'),
     refs([('Delta Lake: MERGE, SCD Type 2 example and schema evolution', 'https://docs.delta.io/latest/delta-update.html'),
           ('Delta Lake: idempotent writes in foreachBatch (txnAppId, txnVersion)', 'https://docs.delta.io/latest/delta-streaming.html'),
           ('Debezium PostgreSQL connector: change events', 'https://debezium.io/documentation/reference/stable/connectors/postgresql.html'),
           ('Structured Streaming: foreachBatch', 'https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html')], '11 December 2026'),
    ]
    return ('spark-kafka-cdc-delta', 'Kafka to Delta Lake CDC Pipeline', blocks)


# ---------------------------------------------------------------- 4.6 multi-sink

APPROACH_A = '''
"""Approach A: three independent queries, each with its own checkpoint."""
import os
from pyspark.sql import functions as F
from bank_stream import spark, read_transactions, checkpoint, BOOTSTRAP, TXN_SCHEMA

to_delta = (read_transactions().writeStream.format("delta")
            .option("checkpointLocation", checkpoint("a_delta"))
            .start("s3a://example-bank-lake/silver/transactions"))

to_mongo = (read_transactions().select(F.col("transaction_id").alias("_id"), "*")
            .writeStream.format("mongodb")
            .option("spark.mongodb.connection.uri", os.environ["MONGODB_URI"])
            .option("spark.mongodb.database", "bank").option("spark.mongodb.collection", "transactions")
            .option("checkpointLocation", checkpoint("a_mongo")).start())

to_kafka = (read_transactions()
            .select(F.col("account_id").alias("key"), F.to_json(F.struct(*TXN_SCHEMA.fieldNames())).alias("value"))
            .writeStream.format("kafka").option("kafka.bootstrap.servers", BOOTSTRAP)
            .option("topic", "bank.txn.validated")
            .option("checkpointLocation", checkpoint("a_kafka")).start())

spark.streams.awaitAnyTermination()        # one failing query does not stop the others; monitor each
'''

COMPARE = [
 ['Reads from Kafka', 'Once per query (three times here)', 'Once'],
 ['Progress and checkpoints', 'Independent: each sink has its own offsets', 'Shared: one batch id for all sinks'],
 ['A failing sink', 'Only its query stops; others continue', 'The whole batch fails and is re-run for every sink'],
 ['Resources', 'More consumers, more parsing, more tasks', 'Parse once; <code>persist()</code> the batch'],
 ['Consistency between sinks', 'Sinks drift apart in time', 'Sinks move together batch by batch (not atomically)'],
 ['Best when', 'Sinks have different latency or reliability needs', 'Sinks must stay aligned, or the source read is expensive'],
]


def multisink_section():
    src, output = recorded('spark_kafka', 'multisink.py')
    blocks = [
     p('There are two ways to send one stream to several destinations. Neither gives an atomic write across sinks: Spark has no transaction that spans Delta, MongoDB and Kafka. What you can guarantee is that every sink ends up with every record once, by making each write idempotent and letting Spark re-run failed batches.'),
     h3('Approach A: independent streaming queries'),
     code(APPROACH_A, 'static', 'python', 'approach_a.py'),
     h3('Approach B: one query, foreachBatch fan-out'),
     p('One query reads the topic once; <code>foreachBatch</code> receives each micro-batch and its <code>batch_id</code> and writes it to each sink in turn. The test below makes the second sink fail after the first has succeeded, then restarts the query.'),
     code(src, 'local', 'python', 'tools/streaming_code/spark_kafka/multisink.py'),
     out(output, 'Recorded output'),
     h3('What happened, and why the recovery is reliable'),
     ul(['<strong>Run 1.</strong> Batch 1 wrote to Delta, then the document store failed. The exception failed the query. The checkpoint had logged batch 1\'s offsets but not its commit.',
         '<strong>Run 2.</strong> Spark re-ran batch 1 with the <em>same</em> batch id and the same records. The idempotent Delta write was skipped (<code>txnAppId</code> + <code>txnVersion</code>), the document store upsert completed, and batch 2 followed.',
         '<strong>The plain-append table</strong> received batch 1 twice: that is what a non-idempotent sink does on every retry.',
         '<strong>Idempotency is not deduplication.</strong> T1 was sent twice by the source, in batches 0 and 1. <code>txnVersion</code> skips a replayed batch, not a repeated event; a keyed store (here the document store, or a MERGE on <code>transaction_id</code>) removes those too.']),
     table(['', 'Approach A: separate queries', 'Approach B: foreachBatch fan-out'], COMPARE),
     h3('Rules for foreachBatch fan-out'),
     ul(['<code>persist()</code> the batch at the start and <code>unpersist()</code> at the end; otherwise each sink recomputes it, and may read different data.',
         'Make every write idempotent and keyed on the batch id or a business key: Delta <code>txnAppId</code>/<code>txnVersion</code>, MERGE or upsert on a key, deterministic document ids.',
         'Let exceptions propagate. Catching and logging them marks the batch done and loses data in the failed sink.',
         'Order sinks from most to least important, or write the system of record first. Writes are sequential unless you parallelise them yourself.',
         'If a sink cannot be idempotent, record <code>(batch_id, sink)</code> in a small ledger table after each successful write and skip it on retry.',
         'For sinks that may be down for long periods, write to Delta (or Kafka) first and feed the slow sink from there with its own query: that is Approach A again, one hop later.']),
     refs([('Structured Streaming: foreachBatch', 'https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html'),
           ('Delta Lake: idempotent table writes in foreachBatch', 'https://docs.delta.io/latest/delta-streaming.html')], '11 December 2026'),
    ]
    return ('spark-kafka-multisink', 'Writing to Multiple Destinations', blocks)
