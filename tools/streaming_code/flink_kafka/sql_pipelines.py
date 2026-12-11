"""Flink SQL for the Kafka source and every destination, as shown on the page.

check_plans.py validates each statement with EXPLAIN against the real 1.20 connector jars: the
connector factories check every option key and value, but nothing connects to Kafka, databases or AWS.
Placeholders such as ${PG_PASSWORD} are filled from the environment by the submitting script, never
written into the SQL file.
"""

KAFKA_SOURCE = """
CREATE TABLE bank_txn (
  transaction_id     STRING,
  customer_id        STRING,
  transaction_amount DOUBLE,
  currency           STRING,
  transaction_type   STRING,
  merchant_id        STRING,
  event_time         STRING,
  -- event time from the JSON field; the watermark allows 30 seconds of out-of-order arrival
  event_ts AS TO_TIMESTAMP(REPLACE(REPLACE(event_time, 'T', ' '), 'Z', '')),
  WATERMARK FOR event_ts AS event_ts - INTERVAL '30' SECOND
) WITH (
  'connector' = 'kafka',
  'topic' = 'bank.txn.v1',
  'properties.bootstrap.servers' = 'kafka:29092',
  'properties.group.id' = 'flink-sql-txn',
  'scan.startup.mode' = 'group-offsets',
  'properties.auto.offset.reset' = 'earliest',
  'format' = 'json',
  'json.ignore-parse-errors' = 'true'
)
"""

MINUTE_TOTALS = """
SELECT customer_id, window_start, window_end,
       COUNT(*) AS txn_count, ROUND(SUM(transaction_amount), 2) AS amount
FROM TABLE(TUMBLE(TABLE bank_txn, DESCRIPTOR(event_ts), INTERVAL '1' MINUTE))
WHERE transaction_amount > 0
GROUP BY customer_id, window_start, window_end
"""

# ---- destinations -------------------------------------------------------------------------------

KAFKA_SINK = """
CREATE TABLE minute_totals_kafka (
  customer_id STRING, window_start TIMESTAMP(3), window_end TIMESTAMP(3),
  txn_count BIGINT, amount DOUBLE
) WITH (
  'connector' = 'kafka',
  'topic' = 'bank.txn.minute_totals',
  'properties.bootstrap.servers' = 'kafka:29092',
  'format' = 'json',
  'sink.delivery-guarantee' = 'exactly-once',
  'sink.transactional-id-prefix' = 'sql-minute-totals',
  'properties.transaction.timeout.ms' = '900000'
)
"""

UPSERT_KAFKA_SINK = """
CREATE TABLE customer_totals (
  customer_id STRING, txn_count BIGINT, amount DOUBLE,
  PRIMARY KEY (customer_id) NOT ENFORCED
) WITH (
  'connector' = 'upsert-kafka',
  'topic' = 'bank.customer.totals',
  'properties.bootstrap.servers' = 'kafka:29092',
  'key.format' = 'json',
  'value.format' = 'json'
)
"""

S3_SINK = """
CREATE TABLE minute_totals_s3 (
  customer_id STRING, window_start TIMESTAMP(3), window_end TIMESTAMP(3),
  txn_count BIGINT, amount DOUBLE, dt STRING
) PARTITIONED BY (dt) WITH (
  'connector' = 'filesystem',
  'path' = 's3://bank-lake/streaming/minute_totals',
  'format' = 'parquet',
  'sink.rolling-policy.file-size' = '128MB',
  'sink.rolling-policy.rollover-interval' = '15 min',
  'sink.partition-commit.trigger' = 'process-time',
  'sink.partition-commit.delay' = '1 min',
  'sink.partition-commit.policy.kind' = 'success-file'
)
"""

JDBC_SINK = """
CREATE TABLE customer_totals_pg (
  customer_id STRING, txn_count BIGINT, amount DOUBLE,
  PRIMARY KEY (customer_id) NOT ENFORCED          -- upsert: INSERT .. ON CONFLICT .. DO UPDATE
) WITH (
  'connector' = 'jdbc',
  'url' = 'jdbc:postgresql://postgres:5432/bank',
  'table-name' = 'customer_totals',
  'username' = 'flink',
  'password' = '${PG_PASSWORD}',
  'sink.buffer-flush.max-rows' = '500',
  'sink.buffer-flush.interval' = '2s',
  'sink.max-retries' = '3'
)
"""

MONGO_SINK = """
CREATE TABLE customer_totals_mongo (
  _id STRING, txn_count BIGINT, amount DOUBLE,
  PRIMARY KEY (_id) NOT ENFORCED                  -- upsert by document id
) WITH (
  'connector' = 'mongodb',
  'uri' = '${MONGO_URI}',
  'database' = 'bank',
  'collection' = 'customer_totals',
  'sink.buffer-flush.max-rows' = '500',
  'sink.buffer-flush.interval' = '2s',
  'sink.max-retries' = '3',
  'sink.delivery-guarantee' = 'at-least-once'
)
"""

KINESIS_SINK = """
CREATE TABLE alerts_kinesis (
  customer_id STRING, window_end TIMESTAMP(3), amount DOUBLE
) PARTITIONED BY (customer_id) WITH (
  'connector' = 'kinesis',
  'stream.arn' = 'arn:aws:kinesis:ap-south-1:123456789012:stream/bank-alerts',
  'aws.region' = 'ap-south-1',
  'format' = 'json'
)
"""

FIREHOSE_SINK = """
CREATE TABLE minute_totals_firehose (
  customer_id STRING, window_start TIMESTAMP(3), window_end TIMESTAMP(3),
  txn_count BIGINT, amount DOUBLE
) WITH (
  'connector' = 'firehose',
  'delivery-stream' = 'bank-minute-totals',
  'aws.region' = 'ap-south-1',
  'format' = 'json'
)
"""

ICEBERG_CATALOG = """
CREATE CATALOG lake WITH (
  'type' = 'iceberg',
  'catalog-type' = 'glue',
  'warehouse' = 's3://bank-lake/iceberg',
  'io-impl' = 'org.apache.iceberg.aws.s3.S3FileIO'
)
"""

ICEBERG_TABLE = """
CREATE TABLE IF NOT EXISTS lake.bank.customer_totals (
  customer_id STRING, txn_count BIGINT, amount DOUBLE,
  PRIMARY KEY (customer_id) NOT ENFORCED
) WITH ('format-version' = '2', 'write.upsert.enabled' = 'true')
"""

CUSTOMER_TOTALS = """
SELECT customer_id, COUNT(*) AS txn_count, ROUND(SUM(transaction_amount), 2) AS amount
FROM bank_txn WHERE transaction_amount > 0 GROUP BY customer_id
"""

INSERTS = {
    'minute_totals_kafka': f"INSERT INTO minute_totals_kafka {MINUTE_TOTALS}",
    'customer_totals': f"INSERT INTO customer_totals {CUSTOMER_TOTALS}",
    'minute_totals_s3': "INSERT INTO minute_totals_s3 SELECT *, DATE_FORMAT(window_start, 'yyyy-MM-dd') "
                        f"FROM ({MINUTE_TOTALS})",
    'customer_totals_pg': f"INSERT INTO customer_totals_pg {CUSTOMER_TOTALS}",
    'customer_totals_mongo': f"INSERT INTO customer_totals_mongo {CUSTOMER_TOTALS}",
    'alerts_kinesis': "INSERT INTO alerts_kinesis SELECT customer_id, window_end, amount "
                      f"FROM ({MINUTE_TOTALS}) WHERE amount >= 50000",
    'minute_totals_firehose': f"INSERT INTO minute_totals_firehose {MINUTE_TOTALS}",
}
SINKS = {'minute_totals_kafka': KAFKA_SINK, 'customer_totals': UPSERT_KAFKA_SINK, 'minute_totals_s3': S3_SINK,
         'customer_totals_pg': JDBC_SINK, 'customer_totals_mongo': MONGO_SINK, 'alerts_kinesis': KINESIS_SINK,
         'minute_totals_firehose': FIREHOSE_SINK}
