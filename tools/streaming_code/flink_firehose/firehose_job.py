"""PyFlink DataStream job: bank.txn.v1 (Kafka) -> validate, deduplicate, 1-minute totals -> Firehose -> S3.

Reuses the Kafka chapter's processing (pipeline.build) and PyFlink's KinesisFirehoseSink.
Run:  flink run --python firehose_job.py   with flink-sql-connector-kafka-3.4.0-1.20.jar and
      flink-sql-connector-aws-kinesis-firehose-5.1.0-1.20.jar in /opt/flink/lib
Credentials come from the default AWS provider chain. The role needs firehose:PutRecordBatch on the stream.
"""
import os
import sys

from pyflink.common import Types, WatermarkStrategy
from pyflink.common.serialization import SimpleStringSchema
from pyflink.datastream import CheckpointingMode, StreamExecutionEnvironment
from pyflink.datastream.connectors.kafka import KafkaOffsetsInitializer, KafkaSource
from pyflink.datastream.connectors.kinesis import KinesisFirehoseSink

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "flink_kafka"))
from pipeline import build                       # noqa: E402

env = StreamExecutionEnvironment.get_execution_environment()
env.set_parallelism(2)
env.enable_checkpointing(60_000, CheckpointingMode.EXACTLY_ONCE)

source = (KafkaSource.builder()
          .set_bootstrap_servers(os.environ.get("KAFKA_BOOTSTRAP", "kafka:29092"))
          .set_topics("bank.txn.v1")
          .set_group_id("flink-firehose")
          .set_starting_offsets(KafkaOffsetsInitializer.earliest())
          .set_value_only_deserializer(SimpleStringSchema())
          .build())
raw = env.from_source(source, WatermarkStrategy.no_watermarks(), "bank.txn.v1").uid("kafka-source")
totals, invalid, late = build(raw)


def firehose_sink(stream):
    return (KinesisFirehoseSink.builder()
            .set_firehose_client_properties({"aws.region": os.environ.get("AWS_REGION", "ap-south-1")})
            .set_serialization_schema(SimpleStringSchema())
            .set_delivery_stream_name(stream)
            .set_fail_on_error(False)                       # resend failed records instead of failing the job
            .set_max_batch_size(500)                        # the PutRecordBatch limit
            .set_max_batch_size_in_bytes(4 * 1024 * 1024)
            .set_max_record_size_in_bytes(1000 * 1024)
            .set_max_time_in_buffer_ms(5000)
            .build())


def lines(stream):
    """Firehose joins records without a delimiter, so end each one with a newline."""
    return stream.map(lambda s: s + "\n", output_type=Types.STRING())


lines(totals).sink_to(firehose_sink("bank-minute-totals")).uid("totals-firehose")
lines(invalid).sink_to(firehose_sink("bank-txn-rejects")).uid("rejects-firehose")
lines(late).sink_to(firehose_sink("bank-txn-late")).uid("late-firehose")

env.execute("kafka-to-firehose")
