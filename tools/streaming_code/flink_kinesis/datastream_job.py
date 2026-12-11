"""Kinesis -> PyFlink DataStream -> console, with the same processing as the Kafka chapter's job.

PyFlink 1.20 wraps only the legacy Kinesis source, FlinkKinesisConsumer (from flink-sql-connector-kinesis
5.1.0-1.20). It is deprecated in favour of the FLIP-27 KinesisStreamsSource, which has no Python wrapper:
from Python, the Table API / SQL 'kinesis' table (sql_pipelines.py) is the way to use the new source.
AWS notes that FlinkKinesisConsumer can process records out of order during resharding.

Run:  flink run --python datastream_job.py --jarfile flink-sql-connector-kinesis-5.1.0-1.20.jar
Credentials come from the default AWS provider chain (on Managed Flink: the application's IAM role).
"""
import os
import sys

from pyflink.common import Types
from pyflink.common.serialization import SimpleStringSchema
from pyflink.datastream import CheckpointingMode, StreamExecutionEnvironment
from pyflink.datastream.connectors.kinesis import FlinkKinesisConsumer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "flink_kafka"))
from pipeline import build                       # noqa: E402  parse, validate, event time, dedup, 1-minute totals

env = StreamExecutionEnvironment.get_execution_environment()
env.enable_checkpointing(60_000, CheckpointingMode.EXACTLY_ONCE)    # shard positions are stored in checkpoints

consumer = FlinkKinesisConsumer(
    "bank-transactions",                         # stream name (this legacy API takes names, not ARNs)
    SimpleStringSchema(),
    {
        "aws.region": os.environ.get("AWS_REGION", "ap-south-1"),
        "flink.stream.initpos": "TRIM_HORIZON",  # ignored when the job restores from a checkpoint or savepoint
        "flink.shard.idle.interval": "60000",    # an idle shard must not hold the watermark back
    })

raw = env.add_source(consumer, "kinesis-source", type_info=Types.STRING()).uid("kinesis-source")
totals, invalid, late = build(raw)
totals.map(lambda s: "total   " + s, output_type=Types.STRING()).print()
invalid.map(lambda s: "invalid " + s, output_type=Types.STRING()).print()
late.map(lambda s: "late    " + s, output_type=Types.STRING()).print()

env.execute("kinesis-txn-console")
