"""PyFlink DataStream job: bank.txn.v1 (Kafka) -> validate, deduplicate, 1-minute totals -> Kafka.

Needs the Kafka broker and Flink cluster from the setup section; submit with
    ./bin/flink run --python /opt/jobs/txn_job.py
The processing functions live in pipeline.py, which runs locally without Kafka (see processing_local.py).
"""
import os

from pyflink.common import WatermarkStrategy
from pyflink.common.restart_strategy import RestartStrategies
from pyflink.common.serialization import SimpleStringSchema
from pyflink.datastream import CheckpointingMode, StreamExecutionEnvironment
from pyflink.datastream.connectors.base import DeliveryGuarantee
from pyflink.datastream.connectors.kafka import (KafkaOffsetResetStrategy, KafkaOffsetsInitializer,
                                                 KafkaRecordSerializationSchema, KafkaSink, KafkaSource)

from pipeline import build

BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "kafka:29092")   # the in-container listener

env = StreamExecutionEnvironment.get_execution_environment()
env.set_parallelism(3)                                           # one source subtask per partition
env.enable_checkpointing(30_000, CheckpointingMode.EXACTLY_ONCE)
env.get_checkpoint_config().set_min_pause_between_checkpoints(10_000)
env.set_restart_strategy(RestartStrategies.fixed_delay_restart(3, 10_000))   # 3 attempts, 10 s apart
# env.add_jars("file:///opt/jars/flink-sql-connector-kafka-3.4.0-1.20.jar")  # if the jar is not in /opt/flink/lib

source = (KafkaSource.builder()
          .set_bootstrap_servers(BOOTSTRAP)
          .set_topics("bank.txn.v1")
          .set_group_id("flink-txn-job")
          # resume from the group's committed offsets; with none (first run), start at the earliest record.
          # committed_offsets() alone defaults to reset strategy NONE and fails when no offset is committed.
          .set_starting_offsets(KafkaOffsetsInitializer.committed_offsets(KafkaOffsetResetStrategy.EARLIEST))
          .set_value_only_deserializer(SimpleStringSchema())
          .set_property("commit.offsets.on.checkpoint", "true")  # for lag monitoring only
          .build())

# Watermarks are assigned after parsing (pipeline.build), because the event time is a JSON field.
raw = env.from_source(source, WatermarkStrategy.no_watermarks(), "bank.txn.v1").uid("kafka-source")

totals, invalid, late = build(raw)


def kafka_sink(topic, guarantee, prefix=None):
    b = (KafkaSink.builder()
         .set_bootstrap_servers(BOOTSTRAP)
         .set_record_serializer(KafkaRecordSerializationSchema.builder()
                                .set_topic(topic)
                                .set_value_serialization_schema(SimpleStringSchema())
                                .build())
         .set_delivery_guarantee(guarantee))
    if prefix:
        b = (b.set_transactional_id_prefix(prefix)
             # must not exceed the broker's transaction.max.timeout.ms (15 minutes by default)
             .set_property("transaction.timeout.ms", "900000"))
    return b.build()


totals.sink_to(kafka_sink("bank.txn.minute_totals", DeliveryGuarantee.EXACTLY_ONCE, "txn-totals")).uid("totals-sink")
invalid.sink_to(kafka_sink("bank.txn.dlq", DeliveryGuarantee.AT_LEAST_ONCE)).uid("dlq-sink")
late.sink_to(kafka_sink("bank.txn.late", DeliveryGuarantee.AT_LEAST_ONCE)).uid("late-sink")

env.execute("bank-txn-minute-totals")
