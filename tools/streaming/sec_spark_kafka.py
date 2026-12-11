"""Group 4 (part 1): PySpark Structured Streaming with Kafka: setup, reading, processing, tuning, practice."""
from ui import *

# ---------------------------------------------------------------- 4.1 setup

VERSIONS = [
 ['Apache Spark / PySpark', '<strong>4.1.4</strong> (27 October 2026)', 'The newest line that Delta Lake 4.3, Iceberg 1.12 and the Redshift connector support. Spark 4.3.0 (30 October 2026) is newer, but check every connector you need before moving to it.'],
 ['Scala binary version', '2.13', 'Spark 4 is built with Scala 2.13 only; every connector artifact must end in <code>_2.13</code>.'],
 ['Java', '17 (Spark 4.1 runs on 17 or 21)', 'Kafka 4.x also needs Java 17 or later.'],
 ['Python', '3.10 or later (3.11+ for Spark 4.3)', 'PySpark 4.1.4 on PyPI requires Python ≥ 3.10.'],
 ['Kafka broker', '4.4.0, image <code>apache/kafka:4.4.0</code>', 'KRaft only; ZooKeeper was removed in 4.0. The Spark connector works with brokers from 0.10.0.'],
 ['Kafka connector', '<code>org.apache.spark:spark-sql-kafka-0-10_2.13:4.1.4</code>', 'Version must match your Spark version exactly.'],
 ['Avro functions', '<code>org.apache.spark:spark-avro_2.13:4.1.4</code>', 'Only if you decode Avro.'],
 ['Delta Lake', '<code>io.delta:delta-spark_2.13:4.3.1</code>, pip <code>delta-spark==4.3.1</code>', 'Delta 4.3.x supports Spark 4.0.x and 4.1.x.'],
 ['Apache Iceberg', '<code>org.apache.iceberg:iceberg-spark-runtime-4.1_2.13:1.12.0</code>', 'Iceberg 1.12.0 supports Spark 3.5, 4.0 and 4.1.'],
 ['MongoDB connector', '<code>org.mongodb.spark:mongo-spark-connector_2.13:11.2.0</code>', 'Connector 11.x needs Spark 4.0 or later.'],
 ['OpenSearch connector', '<code>org.opensearch.client:opensearch-spark-40_2.13:2.0.0</code>', 'The project README lists this artifact for Spark 4.x.'],
 ['PostgreSQL JDBC', '<code>org.postgresql:postgresql:42.7.15</code>', 'Current driver for Java 8 and later.'],
]

COMPOSE = '''
# docker-compose.yml: one Kafka 4.4 node in KRaft mode (broker and controller in one process).
# Environment block as documented for the official apache/kafka image; for local development only.
services:
  kafka:
    image: apache/kafka:4.4.0
    container_name: kafka
    ports:
      - "9092:9092"
    environment:
      KAFKA_NODE_ID: 1
      KAFKA_PROCESS_ROLES: broker,controller
      KAFKA_LISTENERS: PLAINTEXT://localhost:9092,CONTROLLER://localhost:9093
      KAFKA_ADVERTISED_LISTENERS: PLAINTEXT://localhost:9092
      KAFKA_CONTROLLER_LISTENER_NAMES: CONTROLLER
      KAFKA_LISTENER_SECURITY_PROTOCOL_MAP: CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT
      KAFKA_CONTROLLER_QUORUM_VOTERS: 1@localhost:9093
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_MIN_ISR: 1
      KAFKA_GROUP_INITIAL_REBALANCE_DELAY_MS: 0
      KAFKA_NUM_PARTITIONS: 3
'''

TOPICS = '''
docker compose up -d

# the CLI scripts live in /opt/kafka/bin inside the apache/kafka image
docker exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 \\
  --create --topic bank.txn.v1 --partitions 3 --replication-factor 1
docker exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 \\
  --create --topic bank.txn.validated --partitions 3 --replication-factor 1
docker exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 \\
  --create --topic bank.txn.dlq --partitions 3 --replication-factor 1
docker exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
'''

REQUIREMENTS = '''
# requirements.txt
pyspark==4.1.4
delta-spark==4.3.1        # only for the Delta Lake examples
confluent-kafka==2.15.1   # the sample producer
psycopg2-binary           # the PostgreSQL example (pin the version you test with)
boto3                     # the DynamoDB example (pin the version you test with)
'''

ENV = '''
# Linux and macOS (PowerShell: $env:NAME = "value")
export JAVA_HOME=/path/to/jdk-17
export PYSPARK_PYTHON=python3            # executors use the same interpreter as the driver
export KAFKA_BOOTSTRAP=localhost:9092
export CHECKPOINT_ROOT=/tmp/bank-chk     # one sub-folder per query; never share one between queries
'''

EVENT = '''
{
  "transaction_id": "T1",
  "customer_id": "C-101",
  "account_id": "A-101",
  "transaction_amount": 250.00,
  "currency": "INR",
  "transaction_type": "DEBIT",
  "merchant_id": "M-ACME",
  "transaction_status": "APPROVED",
  "event_time": "2026-12-01T10:00:10Z",
  "ingestion_time": "2026-12-01T10:00:10Z"
}
'''

PRODUCER = '''
"""Send sample banking transactions to bank.txn.v1 on the local broker."""
import json
import os
import random
import uuid
from datetime import datetime, timedelta, timezone

from confluent_kafka import Producer

producer = Producer({
    "bootstrap.servers": os.environ.get("KAFKA_BOOTSTRAP", "localhost:9092"),
    "enable.idempotence": True,          # no duplicates from producer retries
    "acks": "all",
    "linger.ms": 20,
})


def on_delivery(err, msg):
    if err is not None:
        print(f"delivery failed for key {msg.key()}: {err}")


for i in range(1000):
    now = datetime.now(timezone.utc)
    event_time = now - timedelta(seconds=random.choice([0, 0, 0, 5, 30, 150]))   # some events arrive late
    customer = f"C-{random.randint(101, 120)}"
    event = {
        "transaction_id": str(uuid.uuid4()),
        "customer_id": customer,
        "account_id": "A-" + customer[2:],
        "transaction_amount": round(random.uniform(10, 2000), 2),
        "currency": random.choice(["INR", "INR", "USD", "EUR"]),
        "transaction_type": random.choice(["DEBIT", "CREDIT"]),
        "merchant_id": f"M-{random.randint(1, 50):03d}",
        "transaction_status": random.choice(["APPROVED", "APPROVED", "DECLINED"]),
        "event_time": event_time.isoformat().replace("+00:00", "Z"),
        "ingestion_time": now.isoformat().replace("+00:00", "Z"),
    }
    producer.produce("bank.txn.v1", key=event["account_id"], value=json.dumps(event),
                     headers=[("source", b"demo-producer")], on_delivery=on_delivery)
    producer.poll(0)

producer.flush(10)
'''

SUBMIT = '''
# a query that only needs Kafka
spark-submit --master "local[4]" \\
  --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.1.4 \\
  read_transactions.py

# Kafka plus Delta Lake
spark-submit --master "local[4]" \\
  --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.1.4,io.delta:delta-spark_2.13:4.3.1 \\
  --conf spark.sql.extensions=io.delta.sql.DeltaSparkSessionExtension \\
  --conf spark.sql.catalog.spark_catalog=org.apache.spark.sql.delta.catalog.DeltaCatalog \\
  cdc_to_delta.py
'''

CLEANUP = '''
docker compose down -v          # stops Kafka and deletes its data volume
rm -rf "$CHECKPOINT_ROOT"       # a new run with old checkpoints resumes from old offsets
'''

COMMON = '''
"""bank_stream.py: shared by every pipeline below (Spark session, schema, Kafka reader)."""
import os

from pyspark.sql import SparkSession, functions as F, types as T

BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "localhost:9092")
CHECKPOINT_ROOT = os.environ.get("CHECKPOINT_ROOT", "/tmp/bank-chk")

spark = SparkSession.builder.appName(os.environ.get("APP_NAME", "bank-stream")).getOrCreate()

TXN_SCHEMA = T.StructType([
    T.StructField("transaction_id", T.StringType()),
    T.StructField("customer_id", T.StringType()),
    T.StructField("account_id", T.StringType()),
    T.StructField("transaction_amount", T.DecimalType(18, 2)),
    T.StructField("currency", T.StringType()),
    T.StructField("transaction_type", T.StringType()),
    T.StructField("merchant_id", T.StringType()),
    T.StructField("transaction_status", T.StringType()),
    T.StructField("event_time", T.TimestampType()),
    T.StructField("ingestion_time", T.TimestampType()),
])


def read_kafka(topic="bank.txn.v1", options=None):
    """The raw Kafka source: key, value, topic, partition, offset, timestamp, timestampType."""
    reader = (spark.readStream.format("kafka")
              .option("kafka.bootstrap.servers", BOOTSTRAP)
              .option("subscribe", topic)
              .option("startingOffsets", "earliest"))     # used only when the checkpoint is new
    for key, value in (options or {}).items():
        reader = reader.option(key, value)
    return reader.load()


def read_transactions(topic="bank.txn.v1", options=None):
    """Parsed transactions plus the Kafka coordinates; unparseable records are dropped here."""
    parsed = read_kafka(topic, options).select(
        "partition", "offset", F.col("timestamp").alias("kafka_ts"),
        F.from_json(F.col("value").cast("string"), TXN_SCHEMA).alias("t"))
    return parsed.select("partition", "offset", "kafka_ts", "t.*").filter("transaction_id IS NOT NULL")


def checkpoint(name):
    return f"{CHECKPOINT_ROOT}/{name}"
'''


def setup_section():
    blocks = [
     p('This chapter uses Spark <strong>Structured Streaming</strong>, the DataFrame API. The older DStream API (<code>pyspark.streaming</code>) is legacy and is not used. Every example works on the same banking transactions, so you can follow one event from the topic to each destination.'),
     h3('Versions that work together'),
     table(['Component', 'Version used here', 'Why'], VERSIONS),
     callout('Pick the Spark version your sinks support', 'The newest Spark is not always the right one. On 11 December 2026 Spark 4.3.0 was out, but the Delta Lake 4.3 compatibility table, the Iceberg 1.12 runtime jars and the AWS Redshift connector all stop at Spark 4.1. Choose the newest Spark that every connector in the pipeline lists, and pin all versions together.', 'key'),
     h3('Local Kafka with Docker Compose'),
     code(COMPOSE, 'static', 'yaml', 'docker-compose.yml'),
     code(TOPICS, 'illustrative', 'bash', 'start Kafka and create the topics'),
     h3('Python environment and variables'),
     code(REQUIREMENTS, 'illustrative', 'text', 'requirements.txt'),
     code(ENV, 'illustrative', 'bash', 'environment variables'),
     h3('The sample event and a producer'),
     code(EVENT, 'illustrative', 'json', 'one transaction on bank.txn.v1'),
     code(PRODUCER, 'static', 'python', 'produce_transactions.py'),
     note('Events are keyed by <code>account_id</code>, so all events for one account land in the same partition and keep their order. About one in six events is given an older <code>event_time</code>, so the watermark examples have late data to handle.'),
     h3('The shared module used by every pipeline'),
     code(COMMON, 'static', 'python', 'bank_stream.py'),
     h3('Running and cleaning up'),
     code(SUBMIT, 'illustrative', 'bash', 'spark-submit'),
     code(CLEANUP, 'illustrative', 'bash', 'cleanup'),
     callout('How the examples on this page were checked', 'A Kafka broker could not be run on the machine that built this page, so Kafka-facing code is marked <em>static-checked</em>: it compiles and uses only documented options. The processing, CDC and multi-sink logic was <em>run</em> on local Spark 3.5.0 and Delta Lake 3.2.0, with a file source in place of the Kafka source; those blocks show the recorded output. The APIs used exist in Spark 4.1.'),
     refs([('Spark downloads and releases', 'https://spark.apache.org/downloads.html'),
           ('Spark 4.1.4 overview (Java, Scala, Python versions)', 'https://spark.apache.org/docs/4.1.4/'),
           ('PySpark 4.1.4 on PyPI', 'https://pypi.org/project/pyspark/4.1.4/'),
           ('Kafka quickstart (Docker)', 'https://kafka.apache.org/quickstart'),
           ('apache/kafka image', 'https://hub.docker.com/r/apache/kafka'),
           ('Delta Lake releases and compatibility', 'https://docs.delta.io/latest/releases.html'),
           ('Iceberg releases', 'https://iceberg.apache.org/releases/'),
           ('MongoDB Spark connector', 'https://www.mongodb.com/docs/spark-connector/current/'),
           ('opensearch-hadoop', 'https://github.com/opensearch-project/opensearch-hadoop'),
           ('PostgreSQL JDBC driver', 'https://jdbc.postgresql.org/download/')], '11 December 2026'),
    ]
    return ('spark-kafka-setup', 'PySpark with Kafka: Local Setup', blocks)


# ---------------------------------------------------------------- 4.2 reading

SCHEMA = [
 ['<code>key</code>', 'binary', 'The record key. <code>CAST(key AS STRING)</code> for text keys.'],
 ['<code>value</code>', 'binary', 'The payload. Cast to string for JSON, or decode with <code>from_avro</code> / <code>from_protobuf</code>.'],
 ['<code>topic</code>', 'string', 'Useful when one query reads several topics.'],
 ['<code>partition</code>', 'int', 'Partition number.'],
 ['<code>offset</code>', 'long', 'Position in the partition. With the partition, a unique id for the record.'],
 ['<code>timestamp</code>', 'timestamp', 'The record timestamp: producer time or broker append time, depending on the topic.'],
 ['<code>timestampType</code>', 'int', '0 = CreateTime (set by the producer), 1 = LogAppendTime (set by the broker).'],
 ['<code>headers</code>', 'array&lt;struct&lt;key: string, value: binary&gt;&gt;', 'Only when <code>includeHeaders</code> is <code>true</code> (default <code>false</code>).'],
]

OPTIONS = [
 ['<code>subscribe</code> / <code>subscribePattern</code> / <code>assign</code>', '(one required)', 'Topic list, a Java regex, or explicit partitions as JSON. Exactly one of the three.'],
 ['<code>startingOffsets</code>', 'streaming <code>latest</code>, batch <code>earliest</code>', '<code>earliest</code>, <code>latest</code>, or JSON per partition (−2 = earliest, −1 = latest). <strong>Only used when a new query starts</strong>; a restart resumes from the checkpoint.'],
 ['<code>startingTimestamp</code> / <code>startingOffsetsByTimestamp</code>', 'none', 'Start from the first offset whose timestamp is ≥ the given time (ms). Precedence: <code>startingTimestamp</code> &gt; <code>startingOffsetsByTimestamp</code> &gt; <code>startingOffsets</code>.'],
 ['<code>endingOffsets</code> / <code>endingTimestamp</code>', 'batch <code>latest</code>', 'Batch queries only.'],
 ['<code>maxOffsetsPerTrigger</code>', 'none', 'Caps records per micro-batch, split across partitions by volume. The main back-pressure control.'],
 ['<code>minOffsetsPerTrigger</code> + <code>maxTriggerDelay</code>', 'none, <code>15m</code>', 'Wait until enough data is available, but no longer than the delay.'],
 ['<code>minPartitions</code>', 'none', 'Split large Kafka partitions into more Spark tasks.'],
 ['<code>failOnDataLoss</code>', '<code>true</code>', 'Fail if offsets were deleted (retention) or a topic vanished. Keep <code>true</code> in production.'],
 ['<code>includeHeaders</code>', '<code>false</code>', 'Adds the <code>headers</code> column.'],
 ['<code>groupIdPrefix</code> / <code>kafka.group.id</code>', '<code>spark-kafka-source</code> / none', 'Spark generates a unique group id per query. Set <code>kafka.group.id</code> only if ACLs require it, and never share it between queries.'],
 ['<code>kafka.*</code>', '', 'Any Kafka consumer setting with the <code>kafka.</code> prefix (security, timeouts). Spark rejects <code>group.id</code>, <code>auto.offset.reset</code>, the deserializers, <code>enable.auto.commit</code> and <code>interceptor.classes</code>.'],
]

READ_ONE = '''
from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.appName("read-transactions").getOrCreate()

raw = (spark.readStream.format("kafka")
       .option("kafka.bootstrap.servers", "localhost:9092")
       .option("subscribe", "bank.txn.v1")
       .option("startingOffsets", "earliest")       # first start only; later runs resume from the checkpoint
       .option("includeHeaders", "true")
       .option("maxOffsetsPerTrigger", 10000)
       .load())

decoded = raw.select(
    F.col("key").cast("string").alias("key"),
    F.col("value").cast("string").alias("json"),
    "topic", "partition", "offset",
    F.col("timestamp").alias("kafka_ts"), "timestampType",
    # filter() is safe when a header key appears twice; a map would fail on the duplicate key
    F.expr("filter(headers, h -> h.key = 'source')[0].value").cast("string").alias("source_header"),
)

query = (decoded.writeStream.format("console").option("truncate", "false")
         .option("checkpointLocation", "/tmp/bank-chk/read-transactions")
         .start())
query.awaitTermination()
'''

READ_VARIANTS = '''
from pyspark.sql import SparkSession

spark = SparkSession.builder.appName("read-variants").getOrCreate()


def kafka():
    """A fresh reader each time: option() changes the reader it is called on."""
    return spark.readStream.format("kafka").option("kafka.bootstrap.servers", "localhost:9092")


several = kafka().option("subscribe", "bank.txn.v1,bank.card.v1").load()
by_pattern = kafka().option("subscribePattern", r"bank\\..*\\.v1").load()          # new matching topics are picked up
two_partitions = kafka().option("assign", '{"bank.txn.v1": [0, 2]}').load()

from_latest = kafka().option("subscribe", "bank.txn.v1").option("startingOffsets", "latest").load()
from_offsets = (kafka().option("assign", '{"bank.txn.v1": [0, 1, 2]}')
                .option("startingOffsets", '{"bank.txn.v1": {"0": 1500, "1": -2, "2": -1}}')   # -2 earliest, -1 latest
                .load())
from_time = (kafka().option("subscribe", "bank.txn.v1")
             .option("startingTimestamp", "1796119200000")       # 2026-12-01 10:00 UTC, in milliseconds
             .load())

# batch: replay one day of history once, then stop
history = (spark.read.format("kafka")
           .option("kafka.bootstrap.servers", "localhost:9092")
           .option("subscribe", "bank.txn.v1")
           .option("startingTimestamp", "1796083200000")          # 2026-12-01 00:00 UTC
           .option("endingTimestamp", "1796169600000")            # 2026-12-02 00:00 UTC
           .load())
print(history.groupBy("partition").count().collect())
'''


def read_section():
    src, output = recorded('spark_kafka', 'processing.py')
    meta_out = output.split('\n\n')[0]
    blocks = [
     p('The Kafka source returns raw records. Every column except the payload is metadata you can keep for auditing and idempotency: <code>(topic, partition, offset)</code> identifies a record uniquely.'),
     table(['Column', 'Type', 'Meaning'], SCHEMA),
     h3('Reading one topic, with headers and metadata'),
     code(READ_ONE, 'static', 'python', 'read_transactions.py'),
     h3('Several topics, patterns, partitions, offsets and timestamps'),
     code(READ_VARIANTS, 'static', 'python', 'read_variants.py'),
     h3('Source options'),
     table(['Option', 'Default', 'What it does'], OPTIONS),
     callout('Spark tracks offsets in its checkpoint, not in the consumer group', 'The Kafka source does not commit offsets to Kafka. Progress lives in the query\'s <code>checkpointLocation</code> (the <code>offsets</code> and <code>commits</code> folders). Consequences: <code>kafka-consumer-groups.sh</code> shows no lag for a Spark query; changing <code>startingOffsets</code> on an existing checkpoint has no effect; and to reprocess from the beginning you start the query with a <em>new</em> checkpoint location.', 'warn'),
     h3('Decoding the binary value'),
     p('Cast <code>value</code> to a string and parse it with <code>from_json</code> and an <strong>explicit schema</strong>. Do not derive the schema from sample data at start-up: a different sample gives a different table. Records that do not match become nulls, so test for a required field to catch them (next section). The block below runs the same column expressions on a DataFrame with the Kafka source schema:'),
     out(meta_out, 'Output from processing.py, part 1'),
     refs([('Structured Streaming + Kafka integration (Spark 4.1.4)', 'https://spark.apache.org/docs/4.1.4/streaming/structured-streaming-kafka-integration.html'),
           ('Structured Streaming programming guide', 'https://spark.apache.org/docs/latest/streaming/index.html')], '11 December 2026'),
    ]
    return ('spark-kafka-read', 'Reading Kafka Topics with PySpark', blocks)


# ---------------------------------------------------------------- 4.3 processing

AVRO = '''
"""Decode Confluent-framed Avro: 1 magic byte + 4-byte schema id + Avro body."""
import json
import os
import urllib.request

from pyspark.sql import SparkSession, functions as F
from pyspark.sql.avro.functions import from_avro      # needs org.apache.spark:spark-avro_2.13:4.1.4

spark = SparkSession.builder.appName("avro-transactions").getOrCreate()
REGISTRY = os.environ.get("SCHEMA_REGISTRY_URL", "http://localhost:8081")

with urllib.request.urlopen(f"{REGISTRY}/subjects/bank.txn.avro-value/versions/latest") as r:
    latest = json.load(r)                               # {"subject", "version", "id", "schema"}

raw = (spark.readStream.format("kafka")
       .option("kafka.bootstrap.servers", "localhost:9092")
       .option("subscribe", "bank.txn.avro").load())

framed = raw.select(
    F.conv(F.hex(F.substring("value", 2, 4)), 16, 10).cast("int").alias("schema_id"),
    F.expr("substring(value, 6, length(value) - 5)").alias("avro_body"))

# from_avro decodes with the schema you pass, so only decode records written with that schema id
txns = (framed.filter(F.col("schema_id") == latest["id"])
        .select(from_avro("avro_body", latest["schema"], {"mode": "PERMISSIVE"}).alias("t"))
        .select("t.*"))
'''

PROC_TIME = '''
from pyspark.sql import functions as F
from bank_stream import read_transactions, checkpoint

# processing time: when Spark saw the record, not when it happened
per_minute_seen = (read_transactions()
                   .withColumn("seen_at", F.current_timestamp())
                   .groupBy(F.window("seen_at", "1 minute"))
                   .count())

query = (per_minute_seen.writeStream.outputMode("update").format("console")
         .trigger(processingTime="30 seconds")
         .option("checkpointLocation", checkpoint("per-minute-seen")).start())
'''

DLQ = '''
from pyspark.sql import functions as F
from bank_stream import read_kafka, TXN_SCHEMA, BOOTSTRAP, checkpoint

parsed = read_kafka().select("key", "value", F.from_json(F.col("value").cast("string"), TXN_SCHEMA).alias("t"))
bad = parsed.filter("t.transaction_id IS NULL OR t.transaction_amount IS NULL")

dead_letters = bad.select(
    "key", "value",                                                # the original bytes, unchanged
    F.array(F.struct(F.lit("dq_error").alias("key"),
                     F.lit("unparseable_or_missing_amount").cast("binary").alias("value"))).alias("headers"))

query = (dead_letters.writeStream.format("kafka")
         .option("kafka.bootstrap.servers", BOOTSTRAP)
         .option("topic", "bank.txn.dlq")
         .option("checkpointLocation", checkpoint("dlq")).start())
'''

WINDOWS = [
 ['Tumbling', '<code>window("event_time", "1 minute")</code>', 'Fixed, non-overlapping buckets. Each event is in one window.'],
 ['Sliding', '<code>window("event_time", "2 minutes", "1 minute")</code>', 'Overlapping windows; an event counts in several.'],
 ['Session', '<code>session_window("event_time", "90 seconds")</code>', 'Per key, a window that closes after a gap with no events. Its length is data-driven.'],
]

JOINS = [
 ['Stream–static', 'Inner, left outer', 'No watermark needed. The static side is re-read each micro-batch if it is a file or table source.'],
 ['Stream–stream inner', 'Inner', 'Watermarks and a time-range condition are optional, but without them state grows forever.'],
 ['Stream–stream outer / semi', 'Left, right, full outer; left semi', 'Watermarks and an event-time condition are <strong>required</strong>. Unmatched rows are emitted only after the watermark passes.'],
]


def processing_section():
    src, output = recorded('spark_kafka', 'processing.py')
    rest = output.split('\n\n', 1)[1]
    blocks = [
     p('The program below runs the full processing chain on the banking events: parse with an explicit schema, validate, cleanse, convert types, derive columns, enrich with a stream–static join, route bad records to a dead-letter topic, deduplicate, window with a watermark, and join two streams. It ran on local Spark with a file source standing in for Kafka (one file per micro-batch), so every line after <code>CAST(value AS STRING)</code> is the code you would run against a topic.'),
     h3('The sample input'),
     p('Three micro-batches. Batch 0 has a record cut off mid-JSON (T3), a missing amount (T4) and a lower-case currency (T5). Batch 1 redelivers T1. Batch 2 brings T8, which happened at 10:00:20 but arrived at 10:03:00.'),
     code(src, 'local', 'python', 'tools/streaming_code/spark_kafka/processing.py'),
     out(rest, 'Recorded output, parts 2 to 5'),
     h3('What the output shows'),
     ul(['<strong>Validation and the dead-letter queue.</strong> T3 could not be parsed and T4 had no amount; both went to the dead-letter rows with the reason in a header and the original bytes as the value, so they can be fixed and replayed. T5\'s currency was upper-cased; T2\'s missing merchant became <code>NONE</code>.',
         '<strong>Stream–static join.</strong> Segment and home branch come from a static customer table joined to every micro-batch.',
         '<strong>Deduplication.</strong> T1 arrived twice, but the 10:00 window counts it once: <code>dropDuplicatesWithinWatermark</code> keeps a key in state until the watermark passes it.',
         '<strong>Watermark and append mode.</strong> A window is written once, when the watermark passes its end: 10:00–10:01 in batch 2 (watermark 10:01:30) and 10:01–10:02 in batch 3, a batch with no new data that Spark ran only to advance the watermark. The watermark for a batch is the maximum event time seen before it, minus the 1-minute delay.',
         '<strong>Late data is not a hard cutoff.</strong> T8 was 2 minutes 40 seconds late, more than the 1-minute delay, yet it was counted in the 10:00 window, because that window was still open in state when T8\'s batch ran. Spark guarantees not to drop data within the delay; data later than that "may or may not get aggregated". If the business needs a strict cutoff, filter on <code>ingestion_time - event_time</code> yourself.',
         '<strong>Session windows</strong> are per customer and data-driven: C-101 has a 10:00:10–10:02:50 session (two events within 90 seconds) and a separate one at 10:03:05.',
         '<strong>Stream–stream join.</strong> T1 and T2 matched their settlements; T6 did not, because it settled outside the 5-minute condition. The watermarks let Spark discard join state that can no longer match.']),
     h3('Windows and joins at a glance'),
     table(['Window', 'Function', 'Behaviour'], WINDOWS),
     table(['Join', 'Types supported', 'Watermark'], JOINS),
     note('Since Spark 2.4, stream–stream joins are supported only in append output mode. Inner joins do not need a watermark, but without one Spark keeps every row in state for ever.'),
     h3('Avro with a schema registry'),
     code(AVRO, 'static', 'python', 'avro_transactions.py'),
     callout('One schema per decode', '<code>from_avro</code> decodes bytes with the schema you pass. Records written with a different schema id will decode wrongly or fail, so the example filters by schema id. When producers can be on several schema versions at once, decode each id with its own schema and union the results, or use a registry-aware deserializer. <code>mode</code> is <code>FAILFAST</code> by default; <code>PERMISSIVE</code> turns corrupt records into nulls you can route to a dead-letter topic.', 'warn'),
     h3('Processing time and dead-letter routing to Kafka'),
     code(PROC_TIME, 'static', 'python', 'per_minute_seen.py'),
     code(DLQ, 'static', 'python', 'dead_letters.py'),
     refs([('Structured Streaming: operations on streaming DataFrames', 'https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html'),
           ('Avro data source and from_avro', 'https://spark.apache.org/docs/4.1.4/sql-data-sources-avro.html'),
           ('Kafka integration guide', 'https://spark.apache.org/docs/4.1.4/streaming/structured-streaming-kafka-integration.html')], '11 December 2026'),
    ]
    return ('spark-kafka-processing', 'Parsing and Processing Streams in PySpark', blocks)


# ---------------------------------------------------------------- 4.7 tuning

KNOBS = [
 ['Trigger', 'Default (next batch as soon as the last finishes), <code>processingTime="1 minute"</code>, or <code>availableNow=True</code> (process everything available, in several batches, then stop). <code>once</code> is deprecated in favour of <code>availableNow</code>.', 'Longer intervals mean bigger batches, fewer files and fewer commits.'],
 ['<code>maxOffsetsPerTrigger</code>', 'Upper limit on records per batch.', 'Set it so one batch finishes well inside the trigger interval, and so a restart after downtime does not try to read a day of backlog in one batch.'],
 ['<code>minOffsetsPerTrigger</code> + <code>maxTriggerDelay</code>', 'Wait for a minimum amount of data.', 'Fewer tiny batches on quiet topics.'],
 ['Partition mapping', 'By default one Spark task per Kafka partition per batch.', '<code>minPartitions</code> splits big partitions into more tasks; more Kafka partitions raise the parallelism ceiling.'],
 ['<code>spark.sql.shuffle.partitions</code>', 'Partitions after a shuffle (aggregations, joins, deduplication) and the number of state-store partitions.', '<strong>Cannot be changed after the query has run</strong> with a checkpoint. Size it for future volume before the first start.'],
 ['State store', 'The default keeps state in executor memory. <code>spark.sql.streaming.stateStore.providerClass = org.apache.spark.sql.execution.streaming.state.RocksDBStateStoreProvider</code> (Spark 3.2+) keeps it in RocksDB on local disk.', 'Use RocksDB when state is large. <code>spark.sql.streaming.stateStore.rocksdb.changelogCheckpointing.enabled=true</code> checkpoints only changes (off by default). The provider cannot be changed after the first run.'],
 ['Watermark', 'Bounds state for aggregations, deduplication and joins.', 'Too short drops valid late events; too long keeps more state and delays results.'],
]

METRICS = [
 ['<code>inputRowsPerSecond</code>', 'Arrival rate in the last trigger.'],
 ['<code>processedRowsPerSecond</code>', 'Processing rate. If it stays below the input rate, the backlog grows.'],
 ['<code>durationMs.triggerExecution</code>', 'Batch duration. Compare with the trigger interval.'],
 ['<code>stateOperators[].numRowsTotal</code>, <code>memoryUsedBytes</code>', 'State size. Steady growth means the watermark is not bounding state.'],
 ['<code>sources[].metrics</code>: <code>minOffsetsBehindLatest</code>, <code>maxOffsetsBehindLatest</code>, <code>avgOffsetsBehindLatest</code>', 'Kafka lag per query: offsets between the batch end and the latest offsets. This is the lag to alert on, because the consumer group shows none.'],
 ['<code>sources[].startOffset</code> / <code>endOffset</code>', 'Exact offsets per partition for the batch.'],
]

MONITOR = '''
import json
import time

from bank_stream import read_transactions, checkpoint

query = (read_transactions().writeStream.format("console")
         .option("checkpointLocation", checkpoint("monitored")).start())

while query.isActive:
    p = query.lastProgress                       # a dict in Python; None before the first batch
    if p:
        kafka = p["sources"][0]
        print(json.dumps({
            "batch": p["batchId"],
            "in_rps": p.get("inputRowsPerSecond"),
            "done_rps": p.get("processedRowsPerSecond"),
            "batch_ms": p["durationMs"].get("triggerExecution"),
            "max_behind": kafka.get("metrics", {}).get("maxOffsetsBehindLatest"),
        }))
    time.sleep(30)
'''

PROBLEMS = [
 ['Backlog grows', 'Processed rate below input rate; offsets-behind rising.', 'More Kafka partitions and executors; check for a slow sink; set <code>maxOffsetsPerTrigger</code> so batches stay short.'],
 ['Data skew', 'One task in each batch takes far longer (Spark UI, stage view).', 'A hot key or partition. Salt the key for aggregations, fix the producer\'s partitioning, or split with <code>minPartitions</code>.'],
 ['State grows without limit', '<code>numRowsTotal</code> keeps rising.', 'Add or shorten the watermark; use <code>dropDuplicatesWithinWatermark</code> instead of <code>dropDuplicates</code>; add time conditions to stream–stream joins.'],
 ['Memory pressure', 'Executor OOM or long GC, often in stateful queries.', 'RocksDB state store; fewer cores per executor; more <code>spark.sql.shuffle.partitions</code> only on a new checkpoint.'],
 ['Small files', 'Thousands of tiny Parquet files per hour.', 'Longer trigger interval; fewer output partitions per batch; compact on a schedule (Delta <code>OPTIMIZE</code>, Iceberg <code>rewrite_data_files</code>).'],
 ['Slow sink', 'Most of the batch time is in the write.', 'Batch the writes (bulk APIs), more connections in parallel, or land in a lake table and load the database separately.'],
 ['Checkpoint grows', 'Large <code>state</code> folder, slow restarts.', 'Bounded state (watermarks), RocksDB changelog checkpointing; avoid very short triggers, since every batch adds checkpoint files.'],
]

CHANGES = [
 ['Add or remove a rate limit (<code>maxOffsetsPerTrigger</code>)', 'Allowed'],
 ['Change the topics subscribed', 'Generally not allowed: results are unpredictable'],
 ['Change the number or type of sources', 'Not allowed'],
 ['File sink → Kafka sink', 'Allowed (Kafka sees only new data)'],
 ['Kafka sink → file sink', 'Not allowed'],
 ['Add, remove or change a stateful operation (aggregation, dedup, join)', 'Not allowed: start with a new checkpoint'],
 ['Change <code>spark.sql.shuffle.partitions</code>, the state store provider or the multiple-watermark policy', 'Not modifiable after the query has run'],
]


def tuning_section():
    blocks = [
     p('A Structured Streaming query is a loop of micro-batches. Each batch: plans the offset range to read, reads it from Kafka (one task per partition by default), runs the query, writes to the sink, and records the batch in the checkpoint. Tuning means keeping each batch shorter than the trigger interval while the sink keeps up.'),
     h3('The controls'),
     table(['Control', 'What it does', 'Advice'], KNOBS),
     h3('Reading progress'),
     table(['Field', 'Use'], METRICS),
     code(MONITOR, 'static', 'python', 'monitor_query.py'),
     note('The <code>OffsetsBehindLatest</code> names come from the Kafka source in Spark\'s code (<code>KafkaMicroBatchStream</code>); the user guide\'s example progress output does not show them, so read them defensively as above.'),
     h3('Consumer-group offsets and checkpoint offsets'),
     p('A normal Kafka consumer commits its position to the group coordinator, and tools read lag from there. Spark does not commit offsets to Kafka: the checkpoint is the only record of progress. Back up and protect the checkpoint like data. Never point two queries at the same checkpoint folder. To replay, start the query with a new checkpoint and the <code>startingOffsets</code> you want; on an existing checkpoint <code>startingOffsets</code> is ignored.'),
     h3('What you may change between restarts'),
     table(['Change', 'From the same checkpoint'], CHANGES),
     h3('Diagnosing slow or growing queries'),
     table(['Symptom', 'How it shows', 'What to do'], PROBLEMS),
     callout('The Kafka sink is at-least-once', 'Spark\'s documentation is explicit: Kafka only supports at-least-once writes from Spark, so when a batch is retried some records may be written twice, and Structured Streaming cannot prevent it. Do not describe a Spark → Kafka pipeline as exactly-once. Put a unique id in every record and deduplicate downstream (for example with <code>dropDuplicatesWithinWatermark</code> on the id, or an idempotent upsert in the final store).', 'warn'),
     ul(['<strong>Executor sizing.</strong> Start with 4–5 cores per executor and total cores close to the number of Kafka partitions; add memory for state and for wide rows, not by default.',
         '<strong>Shuffle partitions.</strong> The default 200 is too many for small streams (200 tiny tasks per batch) and may be too few for huge state. Choose a number that matches cores and expected state size before the first run.',
         '<strong>Checkpoint storage.</strong> Checkpoints need a store with fast atomic rename (HDFS). On Amazon S3 with Hadoop 3.3.1 or later, Spark documents the <code>AbortableStreamBasedCheckpointFileManager</code> for S3A; on EMR many teams keep checkpoints on HDFS or follow the platform\'s guidance.']),
     refs([('Structured Streaming: performance tips', 'https://spark.apache.org/docs/latest/streaming/performance-tips.html'),
           ('Structured Streaming: recovery semantics after changes', 'https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html'),
           ('Kafka integration guide: offsets, sink semantics', 'https://spark.apache.org/docs/4.1.4/streaming/structured-streaming-kafka-integration.html'),
           ('Spark and cloud object stores (checkpointing)', 'https://spark.apache.org/docs/latest/cloud-integration.html'),
           ('Kafka source metrics in the Spark code', 'https://github.com/apache/spark/blob/master/connector/kafka-0-10-sql/src/main/scala/org/apache/spark/sql/kafka010/KafkaMicroBatchStream.scala')], '11 December 2026'),
    ]
    return ('spark-kafka-tuning', 'Spark Streaming Performance Tuning', blocks)


# ---------------------------------------------------------------- practice

PRACTICE = [
 ('Beginner', 'Concept', 'Which columns does the Kafka source give you, and which two identify a record uniquely within a topic?',
  '<code>key</code>, <code>value</code>, <code>topic</code>, <code>partition</code>, <code>offset</code>, <code>timestamp</code>, <code>timestampType</code>, and <code>headers</code> when <code>includeHeaders</code> is on. <code>partition</code> plus <code>offset</code> identify a record within a topic.'),
 ('Beginner', 'Concept', 'You set <code>startingOffsets</code> to <code>earliest</code> on a query that has been running for a week and restart it. What happens?',
  'Nothing changes: the query resumes from the offsets in its checkpoint. <code>startingOffsets</code> is used only when a query starts with a new checkpoint.'),
 ('Beginner', 'Code', 'Why parse JSON with an explicit schema instead of letting Spark infer it?',
  '<code>from_json</code> always needs a schema, and deriving one from sample records at start-up is fragile: a different sample gives different types, and the query\'s output schema would change between runs. A declared schema gives stable types, and records that do not match become nulls you can detect and route to a dead-letter topic.'),
 ('Beginner', 'Concept', 'Which trigger processes everything available and then stops, and what did it replace?',
  '<code>trigger(availableNow=True)</code>. It replaced the deprecated <code>once</code> trigger, and unlike it, splits the work into several micro-batches that respect rate limits such as <code>maxOffsetsPerTrigger</code>.'),
 ('Intermediate', 'Debugging', '<code>kafka-consumer-groups.sh</code> shows no lag for your Spark query, yet results are an hour behind. Why, and where do you look?',
  'Spark does not commit offsets to a consumer group, so the tool has nothing to show. Look at the query progress: <code>sources[].metrics</code> (<code>maxOffsetsBehindLatest</code>), input versus processed rows per second, and batch duration.'),
 ('Intermediate', 'Concept', 'With a 10-minute watermark, can an event that is 15 minutes late still be counted?',
  'Yes, it may be. Spark guarantees not to drop data less late than the delay; data later than that may or may not be aggregated, depending on whether its window is still in state. The example on this page shows a 2m40s-late event counted with a 1-minute delay. Use an explicit filter for a strict cutoff.'),
 ('Intermediate', 'Design', 'Which output mode do you use for a windowed aggregation written to Parquet files, and why?',
  'Append. File sinks accept only append, and in append mode an aggregated window is written once, after the watermark passes its end, so each window is final when written.'),
 ('Intermediate', 'Code', 'Your header lookup uses <code>map_from_entries(headers)</code> and the job fails on some records. What is the likely cause?',
  'Kafka allows repeated header keys. Building a map fails on a duplicate key with the default deduplication policy. Use <code>filter(headers, h -&gt; h.key = \'x\')</code> and take the first or last element.'),
 ('Advanced', 'Design', 'You must reprocess the last 3 days after a bug fix without stopping the live query. How?',
  'Run a separate batch query with <code>spark.read.format("kafka")</code>, <code>startingTimestamp</code> and <code>endingTimestamp</code>, writing idempotently (MERGE on the business key) to the same table. Do not reuse or edit the live query\'s checkpoint. Check that topic retention still covers the 3 days.'),
 ('Advanced', 'Debugging', 'After a restart a query fails with an error about state schema. You had added a column to the deduplication key. What now?',
  'Changing a stateful operation is not allowed with the same checkpoint. Start the new version with a new checkpoint, and choose its starting point (offsets or timestamp) so that nothing is lost; make the sink idempotent to absorb the overlap.'),
 ('Advanced', 'Performance', 'Each micro-batch takes 3 minutes against a 1-minute trigger and the stage view shows one task far slower than the rest. What do you check first?',
  'Skew: one Kafka partition (or one key after a shuffle) carries most of the data. Check per-partition input, the producer\'s key choice, and hot keys in aggregations. Fix with better keys, salting, or <code>minPartitions</code> for the read side.'),
 ('Advanced', 'Semantics', 'A pipeline reads Kafka and writes back to Kafka. A colleague calls it exactly-once. Is it?',
  'No. Spark\'s Kafka sink is at-least-once: a retried batch can write records twice. Consumers must deduplicate by a unique id, or the final store must apply events idempotently.'),
 ('Architect', 'Design', 'Your stateful query needs 40 GB of state across 64 shuffle partitions. What do you configure before the first start, and why then?',
  'The RocksDB state store provider, changelog checkpointing, and the number of shuffle partitions, because none can be changed on an existing checkpoint. Also a watermark that bounds the state, and checkpoint storage with reliable rename.'),
 ('Architect', 'Trade-off', 'When would you choose a 5-minute trigger over the default continuous micro-batching for a Kafka → lake pipeline?',
  'When downstream freshness of a few minutes is acceptable: bigger batches give fewer, larger files, fewer table commits and less metadata, and lower cost. Keep the default for latency-sensitive paths such as alerting.'),
 ('Architect', 'Operations', 'How do you upgrade Spark from 3.5 to 4.1 for a running stateful query?',
  'Test restoring a copy of the checkpoint with the new version first. Keep the query identical (same stateful operators and shuffle partitions); upgrade connectors to their Spark 4 / Scala 2.13 builds at the same time. If the checkpoint is not compatible, run old and new side by side, start the new query from a chosen offset with a new checkpoint, and switch over when they agree.'),
]


def practice_section():
    blocks = [
     p('Fifteen questions on Spark Structured Streaming with Kafka: four beginner, four intermediate, four advanced and three architect.'),
     *[qa(i, l, k, q, a) for i, (l, k, q, a) in enumerate(PRACTICE, 1)],
    ]
    return ('spark-kafka-practice', 'Practice: PySpark with Kafka', blocks)
