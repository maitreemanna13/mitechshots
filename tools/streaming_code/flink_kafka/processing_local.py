"""Run pipeline.build() on a local PyFlink mini cluster, with the page's sample events in place of Kafka.

The events are the same ten records the PySpark examples use: a cut-off record, a missing amount, a
redelivered duplicate and a record that arrives 2 minutes 40 seconds late. Flink's datagen connector
releases one event index per second, so events arrive over time as they would from Kafka and the
watermark advances between them.
"""
import os
import sys

from pyflink.common import Configuration, Types
from pyflink.datastream import StreamExecutionEnvironment
from pyflink.table import StreamTableEnvironment

from pipeline import build

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "spark_kafka"))
from events import BATCHES                                     # noqa: E402  (shared sample data)

EVENTS = [e for batch in BATCHES for e in batch]                # arrival order

# Python functions get records in bundles and pass watermarks on when a bundle finishes; one-record
# bundles keep the watermark close behind the records, as with a steady Kafka stream.
config = Configuration()
config.set_integer("python.fn-execution.bundle.size", 1)
env = StreamExecutionEnvironment.get_execution_environment(config)
env.set_parallelism(1)
t_env = StreamTableEnvironment.create(env)

# stand-in for the Kafka source: indexes 0..9, one per second
t_env.execute_sql(f"""
    CREATE TABLE arrivals (i INT) WITH (
      'connector' = 'datagen', 'rows-per-second' = '1',
      'fields.i.kind' = 'sequence', 'fields.i.start' = '0', 'fields.i.end' = '{len(EVENTS) - 1}')""")
raw = t_env.to_data_stream(t_env.from_path("arrivals")).map(lambda r: EVENTS[r[0]], output_type=Types.STRING())

totals, invalid, late = build(raw)
totals.map(lambda s: "total   " + s, output_type=Types.STRING()).print()
invalid.map(lambda s: "invalid " + s, output_type=Types.STRING()).print()
late.map(lambda s: "late    " + s, output_type=Types.STRING()).print()

env.execute("processing-local")
