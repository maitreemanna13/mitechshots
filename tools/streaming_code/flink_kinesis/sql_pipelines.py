"""Flink SQL for the Kinesis pipelines on the page: one Kinesis source table, two processing views and a sink
table per destination. Connector options follow the Flink 1.20 connector docs and are validated by
check_plans.py against the real jars (Kinesis, DynamoDB and Firehose 5.1.0-1.20, Kafka 3.4.0-1.20,
OpenSearch 1.2.0-1.19).

Secrets are never written here: ${...} placeholders are filled from the environment or a secret store.
"""

# Source: the 'kinesis' identifier in flink-sql-connector-aws-kinesis-streams 5.x is the new (FLIP-27) source.
KINESIS_SOURCE = """
CREATE TABLE bank_txn (
  transaction_id     STRING,
  customer_id        STRING,
  account_id         STRING,
  transaction_amount DOUBLE,
  currency           STRING,
  transaction_status STRING,
  event_time         STRING,
  event_ts AS TO_TIMESTAMP(REPLACE(REPLACE(event_time, 'T', ' '), 'Z', '')),
  proc_ts AS PROCTIME(),
  WATERMARK FOR event_ts AS event_ts - INTERVAL '30' SECOND
) WITH (
  'connector' = 'kinesis',
  'stream.arn' = 'arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions',
  'aws.region' = 'ap-south-1',
  'source.init.position' = 'TRIM_HORIZON',
  'source.reader.type' = 'POLLING',
  'format' = 'json',
  'json.ignore-parse-errors' = 'true'
)
"""

# Producer retries put the same event in the stream twice, with different sequence numbers. Keep the first
# row per transaction id, in arrival (processing-time) order: that keeps the result append-only, so the
# Kinesis, S3 and Kafka sinks can take it. (Ordering by event_ts instead plans as an updating stream, which
# those sinks reject.) Bound the per-id state with table.exec.state.ttl.
DEDUP = """
CREATE TEMPORARY VIEW txn_unique AS
SELECT transaction_id, customer_id, account_id, transaction_amount, currency, transaction_status, event_ts
FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY transaction_id ORDER BY proc_ts ASC) AS rn
  FROM bank_txn
  WHERE transaction_id IS NOT NULL AND transaction_amount > 0
)
WHERE rn = 1
"""

MINUTE_TOTALS = """
SELECT customer_id, window_start, window_end, COUNT(*) AS txn_count, SUM(transaction_amount) AS amount
FROM TABLE(TUMBLE(TABLE txn_unique, DESCRIPTOR(event_ts), INTERVAL '1' MINUTE))
GROUP BY customer_id, window_start, window_end
"""

CONSOLE_SINK = """
CREATE TABLE txn_console (
  transaction_id STRING, customer_id STRING, transaction_amount DOUBLE, event_ts TIMESTAMP(3)
) WITH ('connector' = 'print')
"""

KINESIS_SINK = """
CREATE TABLE txn_clean_kinesis (
  transaction_id STRING, customer_id STRING, account_id STRING, transaction_amount DOUBLE,
  currency STRING, event_ts TIMESTAMP(3)
) PARTITIONED BY (account_id) WITH (
  'connector' = 'kinesis',
  'stream.arn' = 'arn:aws:kinesis:ap-south-1:123456789012:stream/bank-transactions-clean',
  'aws.region' = 'ap-south-1',
  'format' = 'json'
)
"""

S3_SINK = """
CREATE TABLE txn_raw_s3 (
  transaction_id STRING, customer_id STRING, account_id STRING, transaction_amount DOUBLE,
  currency STRING, event_ts TIMESTAMP(3), dt STRING
) PARTITIONED BY (dt) WITH (
  'connector' = 'filesystem',
  'path' = 's3://bank-lake/raw/kinesis_txn/',
  'format' = 'json',
  'sink.rolling-policy.rollover-interval' = '5 min'
)
"""

KAFKA_SINK = """
CREATE TABLE txn_clean_kafka (
  transaction_id STRING, customer_id STRING, account_id STRING, transaction_amount DOUBLE,
  currency STRING, event_ts TIMESTAMP(3)
) WITH (
  'connector' = 'kafka',
  'topic' = 'bank.txn.clean.v1',
  'properties.bootstrap.servers' = 'kafka:29092',
  'key.format' = 'raw',
  'key.fields' = 'account_id',
  'value.format' = 'json',
  'sink.delivery-guarantee' = 'at-least-once'
)
"""

# The SQL DynamoDB connector is sink-only. PARTITIONED BY deduplicates within a write batch: only the latest
# row per key is sent.
DYNAMODB_SINK = """
CREATE TABLE minute_totals_ddb (
  customer_id STRING, window_start STRING, txn_count BIGINT, amount DOUBLE
) PARTITIONED BY (customer_id, window_start) WITH (
  'connector' = 'dynamodb',
  'table-name' = 'customer_minute_totals',
  'aws.region' = 'ap-south-1'
)
"""

# No OpenSearch connector release targets Flink 1.20; AWS's Managed Flink connector table lists the 1.19
# build (1.2.0-1.19) for 1.20 applications. With a primary key the sink runs in upsert mode.
OPENSEARCH_SINK = """
CREATE TABLE txn_search (
  transaction_id STRING, customer_id STRING, account_id STRING, transaction_amount DOUBLE,
  currency STRING, transaction_status STRING, event_ts TIMESTAMP(3),
  PRIMARY KEY (transaction_id) NOT ENFORCED
) WITH (
  'connector' = 'opensearch',
  'hosts' = 'https://search-bank.ap-south-1.es.amazonaws.com:443',
  'index' = 'bank-transactions',
  'username' = '${OPENSEARCH_USER}',
  'password' = '${OPENSEARCH_PASSWORD}'
)
"""

FIREHOSE_SINK = """
CREATE TABLE minute_totals_firehose (
  customer_id STRING, window_start TIMESTAMP(3), window_end TIMESTAMP(3), txn_count BIGINT, amount DOUBLE
) WITH (
  'connector' = 'firehose',
  'delivery-stream' = 'bank-minute-totals',
  'aws.region' = 'ap-south-1',
  'format' = 'json'
)
"""

CLEAN = ("SELECT transaction_id, customer_id, account_id, transaction_amount, currency, event_ts "
         "FROM txn_unique")

INSERTS = {
    'txn_console': "INSERT INTO txn_console SELECT transaction_id, customer_id, transaction_amount, event_ts FROM txn_unique",
    'txn_clean_kinesis': "INSERT INTO txn_clean_kinesis " + CLEAN,
    'txn_raw_s3': ("INSERT INTO txn_raw_s3 SELECT transaction_id, customer_id, account_id, transaction_amount, "
                   "currency, event_ts, DATE_FORMAT(event_ts, 'yyyy-MM-dd') FROM txn_unique"),
    'txn_clean_kafka': "INSERT INTO txn_clean_kafka " + CLEAN,
    'minute_totals_ddb': ("INSERT INTO minute_totals_ddb SELECT customer_id, DATE_FORMAT(window_start, "
                          "'yyyy-MM-dd HH:mm'), txn_count, amount FROM (" + MINUTE_TOTALS + ")"),
    'txn_search': ("INSERT INTO txn_search SELECT transaction_id, customer_id, account_id, transaction_amount, "
                   "currency, transaction_status, event_ts FROM txn_unique"),
    'minute_totals_firehose': "INSERT INTO minute_totals_firehose " + MINUTE_TOTALS,
}

SINKS = {'txn_console': CONSOLE_SINK, 'txn_clean_kinesis': KINESIS_SINK, 'txn_raw_s3': S3_SINK,
         'txn_clean_kafka': KAFKA_SINK, 'minute_totals_ddb': DYNAMODB_SINK, 'txn_search': OPENSEARCH_SINK,
         'minute_totals_firehose': FIREHOSE_SINK}
