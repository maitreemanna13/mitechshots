# Verified facts register: Streaming Kafka Kinesis Reference

Every number or default quoted on the page must appear here with its source and verification date.
Facts not in this file are either general concepts (no version-specific value) or marked on the page as
"check your version".

## Apache Kafka (verified 2026-12-10)

Sources: https://kafka.apache.org/community/downloads/ ,
https://kafka.apache.org/44/configuration/producer-configs/ ,
https://kafka.apache.org/44/configuration/consumer-configs/ ,
https://kafka.apache.org/44/configuration/broker-configs/ ,
https://kafka.apache.org/44/getting-started/zk2kraft/ , https://kafka.apache.org/39/operations/kraft/

| Fact | Value |
|---|---|
| Latest release | 4.4.0, released 22 October 2026 (4.3.2 and 4.2.2 are patch lines) |
| Producer `acks` | `all` (valid: all, -1, 0, 1) |
| Producer `retries` | 2147483647 |
| Producer `enable.idempotence` | true |
| Producer `transactional.id` | null |
| Producer `batch.size` | 16384 |
| Producer `linger.ms` | 5 (changed from 0 to 5 in 4.0) |
| Producer `buffer.memory` | 33554432 |
| Producer `compression.type` | none |
| Producer `max.in.flight.requests.per.connection` | 5 |
| Producer `request.timeout.ms` | 30000 |
| Producer `delivery.timeout.ms` | 120000 |
| Producer `max.request.size` | 1048576 |
| Producer `partitioner.class` | null (built-in logic) |
| Producer `partitioner.ignore.keys` | false |
| Producer `transaction.timeout.ms` | 60000 |
| Consumer `group.protocol` | classic (valid: classic, consumer) |
| Consumer `group.remote.assignor` | null; applies only when group.protocol=consumer |
| Consumer `auto.offset.reset` | latest (valid: latest, earliest, none, by_duration:PnDTnHnMn.nS) |
| Consumer `enable.auto.commit` | true |
| Consumer `auto.commit.interval.ms` | 5000 |
| Consumer `max.poll.records` | 500 |
| Consumer `max.poll.interval.ms` | 300000 |
| Consumer `session.timeout.ms` | 45000; not supported when group.protocol=consumer |
| Consumer `heartbeat.interval.ms` | 3000; not supported when group.protocol=consumer (broker controls it) |
| Consumer `fetch.min.bytes` | 1 |
| Consumer `fetch.max.bytes` | 52428800 |
| Consumer `fetch.max.wait.ms` | 500 |
| Consumer `max.partition.fetch.bytes` | 1048576 |
| Consumer `isolation.level` | read_uncommitted |
| Consumer `partition.assignment.strategy` | RangeAssignor, CooperativeStickyAssignor |
| Broker `log.retention.hours` | 168 |
| Broker `log.retention.bytes` | -1 |
| Broker `log.segment.bytes` | 1073741824 |
| Broker `log.roll.hours` | 168 |
| Broker `min.insync.replicas` | 1 |
| Broker `default.replication.factor` | 1 |
| Broker `unclean.leader.election.enable` | false |
| Broker `message.max.bytes` | 1048588 |
| Broker `replica.lag.time.max.ms` | 30000 |
| Broker `group.consumer.session.timeout.ms` | 45000 |
| Broker `group.consumer.heartbeat.interval.ms` | 5000 |
| Broker `transaction.max.timeout.ms` | 900000 |
| ZooKeeper to KRaft | 4.4 docs list removed ZooKeeper features. Migration is documented in the 3.9 docs: brokers must run 3.9.1 with inter.broker.protocol.version=3.9; after finalising, reverting to ZooKeeper is impossible |

Not verbatim (from a summary of the page, re-check before quoting as exact): `num.partitions` 1,
`log.cleanup.policy` delete, `log.index.interval.bytes` 4096. The page presents these as defaults, but they
are not used in calculations.

## Client libraries

- confluent-kafka-python wraps librdkafka. Its default partitioner is `consistent_random` (CRC32), not the Java
  client's murmur2, so Java and Python producers place the same key on different partitions unless the Python
  client sets `partitioner=murmur2_random`. Verified 2026-12-11 (see the status statements below).

## Amazon Kinesis Data Streams (verified 2026-12-10)

Sources: https://docs.aws.amazon.com/streams/latest/dev/service-sizes-and-limits.html ,
https://docs.aws.amazon.com/streams/latest/dev/key-concepts.html ,
https://docs.aws.amazon.com/streams/latest/dev/how-do-i-size-a-stream.html

| Fact | Value |
|---|---|
| Write per shard | 1 MB/s or 1,000 records/s (including partition keys) |
| Shared-throughput read per shard | 2 MB/s, 5 GetRecords transactions/s |
| GetRecords per call | up to 10 MB and 10,000 records |
| Max record size | 1 MB by default; a stream's maximum record size can be raised to 10 MiB |
| PutRecords | 500 records per request; 10 MiB per request |
| Retention | minimum 24 hours, maximum 8760 hours (365 days) |
| Capacity modes | On-demand Standard (default), On-demand Advantage (account-level, minimum commitment 25 MiB/s ingest and 25 MiB/s retrieval), Provisioned |
| New on-demand stream | 4 MB/s write, 8 MB/s read; accommodates up to double the previous 30-day peak |
| On-demand maximum | 10 GB/s write in us-east-1, us-west-2 and eu-west-1; 200 MB/s elsewhere (increase by support ticket) |
| Registered (EFO) consumers | 20 per stream (On-demand Standard and Provisioned), 50 on On-demand Advantage |
| Mode switches | twice in 24 hours |
| EFO per-consumer throughput | not stated numerically on the pages checked: re-verify in Phase 5 |

Note: the PutRecord row of the limits table mentions 10 MiB per second, which conflicts with 1 MB/s per shard.
The page uses the per-shard figure that the documentation repeats in several places.

## Amazon Data Firehose (verified 2026-12-10)

Sources: https://docs.aws.amazon.com/firehose/latest/dev/what-is-this-service.html ,
https://docs.aws.amazon.com/firehose/latest/dev/limits.html

| Fact | Value |
|---|---|
| Name | Amazon Data Firehose (formerly Amazon Kinesis Data Firehose; the rename date is not on the pages checked) |
| Sources seen in docs | Direct PUT, Kinesis Data Streams, Amazon MSK |
| Destinations | S3, Redshift, OpenSearch Service, OpenSearch Serverless, Splunk, Apache Iceberg Tables, HTTP endpoints, and third-party providers including Datadog, Dynatrace, LogicMonitor, MongoDB, New Relic, Coralogix and Elastic (the docs say "such as", so the list may not be complete) |
| Buffer interval | 60 to 900 seconds |
| PutRecordBatch | 500 records or 4 MiB per call, whichever is smaller |
| Max record size | 1,000 KiB before base64 encoding |
| Direct PUT quota | 500,000 records/s, 2,000 requests/s and 5 MiB/s in the three large Regions; 100,000 records/s, 1,000 requests/s and 1 MiB/s elsewhere |

## Amazon Managed Service for Apache Flink / Kinesis Data Analytics (verified 2026-12-10)

Source: https://docs.aws.amazon.com/kinesisanalytics/latest/dev/discontinuation.html

- Kinesis Data Analytics for SQL applications:
  - no bug fixes from 1 September 2025;
  - no new applications from 15 October 2025;
  - deletion began on 27 January 2026.
  - AWS recommends Managed Service for Apache Flink or Flink Studio.
- Supported Flink runtimes: not listed on the page checked; to re-verify in Phase 4/5.

## Additional Kafka status statements (verified 2026-12-11)

- https://kafka.apache.org/44/getting-started/upgrade/ : "only supports KRaft mode - ZooKeeper mode has been
  removed"; "Clusters in ZooKeeper mode have to be migrated to KRaft mode before they can be upgraded to 4";
  "Queues for Kafka (KIP-932) is production-ready in Apache Kafka 4.2."
- https://kafka.apache.org/44/operations/consumer-rebalance-protocol/ : KIP-848 was early access in 3.7 and
  is GA (production-ready) in 4.0.
- https://kafka.apache.org/blog/2024/11/06/apache-kafka-3.9.0-release-announcement/ : "Tiered storage is now
  production-ready in Kafka 3.9."
- https://raw.githubusercontent.com/confluentinc/librdkafka/master/CONFIGURATION.md : `partitioner` default is
  `consistent_random` (CRC32 hash of the key); `murmur2_random` is the Java-compatible option.
