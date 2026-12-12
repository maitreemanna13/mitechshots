"""Kafka job: bank.card.txn.v1 -> fraud_rules.build -> fraud.alerts.v1, exactly once into Kafka."""
import os

from pyflink.common import WatermarkStrategy
from pyflink.common.serialization import SimpleStringSchema
from pyflink.datastream import CheckpointingMode, EmbeddedRocksDBStateBackend, StreamExecutionEnvironment
from pyflink.datastream.connectors.base import DeliveryGuarantee
from pyflink.datastream.connectors.kafka import (KafkaOffsetResetStrategy, KafkaOffsetsInitializer,
                                                 KafkaRecordSerializationSchema, KafkaSink, KafkaSource)

from fraud_rules import build

BOOTSTRAP = os.environ.get("KAFKA_BOOTSTRAP", "kafka:29092")

env = StreamExecutionEnvironment.get_execution_environment()
env.set_parallelism(6)                                                        # at most the topic's partition count
env.enable_checkpointing(10_000, CheckpointingMode.EXACTLY_ONCE)              # alerts appear at each checkpoint
env.set_state_backend(EmbeddedRocksDBStateBackend(enable_incremental_checkpointing=True))

source = (KafkaSource.builder().set_bootstrap_servers(BOOTSTRAP).set_topics("bank.card.txn.v1")
          .set_group_id("fraud-rules")
          .set_starting_offsets(KafkaOffsetsInitializer.committed_offsets(KafkaOffsetResetStrategy.LATEST))
          .set_value_only_deserializer(SimpleStringSchema()).build())


def sink(topic, guarantee, prefix=None):
    b = (KafkaSink.builder().set_bootstrap_servers(BOOTSTRAP).set_delivery_guarantee(guarantee)
         .set_record_serializer(KafkaRecordSerializationSchema.builder().set_topic(topic)
                                .set_value_serialization_schema(SimpleStringSchema()).build()))
    if prefix:
        b = b.set_transactional_id_prefix(prefix).set_property("transaction.timeout.ms", "900000")
    return b.build()


alerts, rejected = build(env.from_source(source, WatermarkStrategy.no_watermarks(), "bank.card.txn.v1").uid("source"))
alerts.sink_to(sink("fraud.alerts.v1", DeliveryGuarantee.EXACTLY_ONCE, "fraud-alerts")).uid("alerts-sink")
rejected.sink_to(sink("bank.card.txn.dlq", DeliveryGuarantee.AT_LEAST_ONCE)).uid("dlq-sink")
env.execute("fraud-rules")
