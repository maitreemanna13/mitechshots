"""Kinesis -> iot_rules.build -> Firehose (windows) and a second Kinesis stream (device events).

Table API for the connectors, DataStream API for the stateful logic. main(t_env, run=False) only plans the job.
"""
from pyflink.common import Row, Types
from pyflink.datastream import StreamExecutionEnvironment
from pyflink.table import StreamTableEnvironment

from iot_rules import READING, build

SOURCE = """
CREATE TABLE gateway_batches (
  gateway_id STRING,
  readings ARRAY<ROW<device_id STRING, temperature DOUBLE, battery INT, ts_ms BIGINT>>
) WITH (
  'connector' = 'kinesis',
  'stream.arn' = 'arn:aws:kinesis:ap-south-1:123456789012:stream/iot-readings',
  'aws.region' = 'ap-south-1',
  'source.init.position' = 'LATEST',
  'source.reader.type' = 'POLLING',
  'format' = 'json',
  'json.ignore-parse-errors' = 'true'
)"""
WINDOW_SINK = """
CREATE TABLE device_minutes (
  device_id STRING, window_start TIMESTAMP_LTZ(3), readings BIGINT, avg_temp DOUBLE, max_temp DOUBLE, min_battery INT, revision INT
) WITH (
  'connector' = 'firehose', 'delivery-stream' = 'iot-device-minutes', 'aws.region' = 'ap-south-1', 'format' = 'json'
)"""
EVENT_SINK = """
CREATE TABLE device_events (
  device_id STRING, kind STRING, detail STRING, event_ts TIMESTAMP_LTZ(3)
) PARTITIONED BY (device_id) WITH (
  'connector' = 'kinesis',
  'stream.arn' = 'arn:aws:kinesis:ap-south-1:123456789012:stream/iot-device-events',
  'aws.region' = 'ap-south-1', 'format' = 'json'
)"""


def main(t_env, run=True):
    for ddl in (SOURCE, WINDOW_SINK, EVENT_SINK):
        t_env.execute_sql(ddl)
    valid = t_env.sql_query(                                    # one Kinesis record holds about 80 readings
        "SELECT r.device_id, r.temperature, r.battery, r.ts_ms FROM gateway_batches "
        "CROSS JOIN UNNEST(readings) AS r (device_id, temperature, battery, ts_ms) "
        "WHERE r.device_id IS NOT NULL AND r.temperature IS NOT NULL AND r.battery IS NOT NULL AND r.ts_ms IS NOT NULL")
    readings = t_env.to_data_stream(valid).map(lambda r: Row(r[0], r[1], r[2], r[3]), output_type=READING)
    windows, events, _late = build(readings)
    t_env.create_temporary_view("w", windows)
    t_env.create_temporary_view("e", events)
    statements = t_env.create_statement_set()
    statements.add_insert_sql("INSERT INTO device_minutes SELECT device_id, TO_TIMESTAMP_LTZ(window_start, 3), readings, "
                              "avg_temp, max_temp, min_battery, revision FROM w")
    statements.add_insert_sql("INSERT INTO device_events SELECT device_id, kind, detail, TO_TIMESTAMP_LTZ(ts, 3) FROM e")
    if not run:
        return statements.explain()
    statements.execute()


if __name__ == "__main__":
    env = StreamExecutionEnvironment.get_execution_environment()
    env.enable_checkpointing(60_000)                            # Managed Flink applies its own checkpoint settings
    main(StreamTableEnvironment.create(env))
