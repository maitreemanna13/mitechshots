"""Project 3: Flink SQL for Kinesis orders -> validate, deduplicate, enrich -> Firehose.

PROFILES is an append-only stream of customer changes. The ROW_NUMBER view turns it into a versioned table, and
FOR SYSTEM_TIME AS OF joins each order to the profile that was valid at the order's event time.
"""

SETTINGS = {
    # This one TTL covers the order ids and the customer profiles. The profile producer therefore republishes every
    # profile nightly; otherwise a customer idle for longer than the TTL would come out as 'unknown'.
    'table.exec.state.ttl': '36 h',
    'table.exec.source.idle-timeout': '60 s',        # quiet profile shards must not hold back the join
}


def kinesis(stream):
    return f"""'connector' = 'kinesis',
  'stream.arn' = 'arn:aws:kinesis:ap-south-1:123456789012:stream/{stream}',
  'aws.region' = 'ap-south-1',
  'source.init.position' = 'TRIM_HORIZON',
  'source.reader.type' = 'POLLING',
  'format' = 'json',
  'json.ignore-parse-errors' = 'true'"""


ORDERS = """
CREATE TABLE orders (
  order_id STRING, customer_id STRING, sku STRING, quantity INT, unit_price DECIMAL(12, 2), event_time STRING,
  event_ts AS TO_TIMESTAMP(REPLACE(REPLACE(event_time, 'T', ' '), 'Z', '')),
  proc_ts AS PROCTIME(),
  WATERMARK FOR event_ts AS event_ts - INTERVAL '30' SECOND
) WITH (
  {options}
)"""

PROFILES = """
CREATE TABLE profile_changes (
  customer_id STRING, tier STRING, region STRING, updated_at STRING,
  updated_ts AS TO_TIMESTAMP(REPLACE(REPLACE(updated_at, 'T', ' '), 'Z', '')),
  WATERMARK FOR updated_ts AS updated_ts - INTERVAL '5' SECOND
) WITH (
  {options}
)"""

VIEWS = ["""
CREATE TEMPORARY VIEW profiles AS
SELECT customer_id, tier, region, updated_ts FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY updated_ts DESC) AS rn FROM profile_changes)
WHERE rn = 1""", """
CREATE TEMPORARY VIEW checked AS
SELECT *, CASE WHEN order_id IS NULL THEN 'missing_order_id'
               WHEN event_ts IS NULL THEN 'bad_event_time'
               WHEN quantity IS NULL OR quantity <= 0 THEN 'bad_quantity'
               WHEN unit_price IS NULL OR unit_price < 0 THEN 'bad_price' END AS dq_error
FROM orders""", """
CREATE TEMPORARY VIEW unique_orders AS
SELECT order_id, customer_id, sku, quantity, unit_price, event_ts FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY proc_ts) AS rn FROM checked WHERE dq_error IS NULL)
WHERE rn = 1"""]

ENRICHED = """
SELECT o.order_id, o.customer_id, o.sku, o.quantity, o.unit_price, o.quantity * o.unit_price AS amount,
       COALESCE(p.tier, 'unknown') AS tier, COALESCE(p.region, 'unknown') AS region,
       DATE_FORMAT(o.event_ts, 'yyyy-MM-dd HH:mm:ss') AS event_ts, DATE_FORMAT(o.event_ts, 'yyyy-MM-dd') AS dt
FROM unique_orders AS o
LEFT JOIN profiles FOR SYSTEM_TIME AS OF o.event_ts AS p ON o.customer_id = p.customer_id"""

REJECTED = """
SELECT order_id, customer_id, dq_error, CAST(CURRENT_TIMESTAMP AS STRING) AS rejected_at FROM checked WHERE dq_error IS NOT NULL"""

SINKS = {
    'orders_firehose': ("""
CREATE TABLE orders_firehose (
  order_id STRING, customer_id STRING, sku STRING, quantity INT, unit_price DECIMAL(12, 2), amount DECIMAL(23, 2),
  tier STRING, region STRING, event_ts STRING, dt STRING
) WITH ('connector' = 'firehose', 'delivery-stream' = 'orders-enriched', 'aws.region' = 'ap-south-1', 'format' = 'json',
  'json.encode.decimal-as-plain-number' = 'true')""",
                        ENRICHED),
    'rejected_firehose': ("""
CREATE TABLE rejected_firehose (
  order_id STRING, customer_id STRING, dq_error STRING, rejected_at STRING
) WITH ('connector' = 'firehose', 'delivery-stream' = 'orders-rejected', 'aws.region' = 'ap-south-1', 'format' = 'json',
  'json.encode.decimal-as-plain-number' = 'true')""",
                          REJECTED),
}


def create(t_env, orders_options, profiles_options):
    for k, v in SETTINGS.items():
        t_env.get_config().set(k, v)
    t_env.execute_sql(ORDERS.format(options=orders_options))
    t_env.execute_sql(PROFILES.format(options=profiles_options))
    for v in VIEWS:
        t_env.execute_sql(v)


def statements(t_env):
    s = t_env.create_statement_set()
    for name, (ddl, query) in SINKS.items():
        t_env.execute_sql(ddl)
        s.add_insert_sql(f'INSERT INTO {name} {query}')
    return s
