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
| Buffer interval | 60 to 900 seconds on this page; the buffering page says 0 to 900 (see Phase 6) |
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

## Phase 2: Connect, CDC, schemas, security, monitoring (verified 2026-12-11)

Kafka 4.4 docs:
- Connect configs: https://kafka.apache.org/44/configuration/kafka-connect-configs/
  - errors.tolerance none (values none, all); errors.retry.timeout 0 (-1 = forever);
    errors.retry.delay.max.ms 60000; errors.log.enable false; errors.log.include.messages false.
  - DLQ settings are listed for sink connectors only: topic name empty by default, RF 3, context headers false.
  - exactly.once.source.support disabled (values disabled, enabled, preparing). Use preparing then enabled on
    existing clusters.
- Connect user guide and administration: https://kafka.apache.org/44/kafka-connect/user-guide/ and
  https://kafka.apache.org/44/kafka-connect/administration/
  - Stop API introduced in 3.5.0.
  - Offsets can be modified only while the connector is stopped.
  - Internal topics: config single partition and compacted; offset and status compacted.
- Connect REST OpenAPI: https://kafka.apache.org/44/generated/connect_rest.yaml
  - /connectors/{connector}/offsets supports GET, PATCH and DELETE; /stop is PUT.
  - The version for PATCH and DELETE (3.6, KIP-875) is from general knowledge, not this page.
- Security: https://kafka.apache.org/44/security/authentication-using-sasl/ and /authorization-and-acls/
  - Mechanisms: GSSAPI, PLAIN, SCRAM-SHA-256/512, OAUTHBEARER.
  - Security protocols: SASL_PLAINTEXT and SASL_SSL.
  - KRaft SCRAM credentials via kafka-storage.sh format --add-scram or kafka-configs.sh.
  - StandardAuthorizer; super.users separated by semicolons.
  - With no ACLs, only super users have access.
- Config providers: EnvVarConfigProvider, FileConfigProvider and DirectoryConfigProvider are built in
  (https://kafka.apache.org/44/configuration/configuration-providers/).
- Broker setting auto.leader.rebalance.enable defaults to true.
- Monitoring MBeans (https://kafka.apache.org/44/operations/monitoring/):
  - UnderReplicatedPartitions, OfflinePartitionsCount, ActiveControllerCount;
  - IsrShrinks/ExpandsPerSec, RequestHandlerAvgIdlePercent, NetworkProcessorAvgIdlePercent;
  - BytesInPerSec, RequestMetrics TotalTimeMs;
  - raft-metrics;
  - consumer records-lag-max, producer record-error-rate and request-latency-avg.
- Not verified: the authorizer logger's default levels. The page names the logger only.

Debezium (https://debezium.io/releases/ and the stable connector docs):
- Release, licence and requirements:
  - latest stable 3.7.1.Final; Apache 2.0;
  - Java 17+ for connectors; Kafka Connect 3.1 and later.
- PostgreSQL connector:
  - snapshot.mode default initial;
  - publication.autocreate.mode default all_tables;
  - REPLICATION privilege needed;
  - wal_level=logical;
  - slots retain WAL during outages, so monitor them.
- MySQL connector:
  - binlog_format ROW and binlog_row_image FULL required;
  - GTIDs recommended;
  - never partition the schema history topic;
  - snapshot.mode default initial.
- Change events:
  - envelope fields before, after, source, op, ts_ms (plus ts_us and ts_ns);
  - a delete produces a d event plus a tombstone;
  - op t means truncate.
- ExtractNewRecordState: delete.tombstone.handling.mode default tombstone
  (values drop, tombstone, rewrite, rewrite-with-tombstone, delete-to-tombstone).
- JDBC sink:
  - class io.debezium.connector.jdbc.JdbcSinkConnector;
  - insert.mode insert, update or upsert;
  - primary.key.mode none, kafka, record_key, record_value or record_header;
  - delete.enabled default false;
  - schema.evolution none, basic or validate-only;
  - processed at least once;
  - Oracle and Db2 drivers not bundled.
- From page summaries, not verbatim: plugin.name default decoderbufs (the page recommends pgoutput explicitly),
  tombstones.on.delete default true, topic naming prefix.schema.table.

Connectors and registries:
- Confluent S3 sink (https://docs.confluent.io/kafka-connectors/s3-sink/current/overview.html):
  - Confluent Community License;
  - S3SinkConnector; flush.size has no default;
  - format classes for Avro, JSON, Parquet and ByteArray; Parquet needs the Avro, Protobuf or JSON Schema
    converter;
  - partitioners: Default, Field, TimeBased, Daily, Hourly;
  - exactly-once with a deterministic partitioner;
  - rotate.schedule.interval.ms is wall-clock based (it breaks exactly-once, per the summary).
- Confluent JDBC sink: Community License; insert.mode insert, upsert or update; pk.mode none, kafka,
  record_key or record_value; delete.enabled requires pk.mode=record_key; at least once; idempotent through
  upserts.
- MongoDB Kafka connector:
  - Apache 2.0 (LICENSE.txt in mongodb/mongo-kafka); docs v3.1 current;
  - class com.mongodb.kafka.connect.MongoSinkConnector (sample config in the repo);
  - PartialValueStrategy with projection type AllowList or BlockList (from the connector source);
  - ReplaceOneBusinessKeyStrategy;
  - Debezium CDC handlers ...cdc.debezium.rdbms.postgres.PostgresHandler and the MySQL equivalent.
- Confluent Schema Registry:
  - default compatibility BACKWARD;
  - upgrade order: consumers first for BACKWARD, producers first for FORWARD, either for FULL;
  - wire format: byte 0 then a 4-byte big-endian schema ID;
  - TopicNameStrategy subject <topic>-value;
  - basic functionality under the Community License.
- Apicurio Registry: Apache 2.0. AWS Glue Schema Registry: Avro, JSON Schema and Protobuf; 8 compatibility
  modes.

Amazon MSK:
- Ports (https://docs.aws.amazon.com/msk/latest/developerguide/port-info.html):
  - 9092 plaintext;
  - TLS 9094, public 9194;
  - SCRAM 9096, public 9196;
  - IAM 9098, public 9198.
- Multi-VPC private connectivity (aws-access-mult-vpc.html): powered by PrivateLink; a cluster policy names the
  allowed accounts; supports IAM, TLS and SASL/SCRAM.
- MSK Serverless requires IAM access control (serverless.html).
- Monitoring levels: DEFAULT, PER_BROKER, PER_TOPIC_PER_BROKER, PER_TOPIC_PER_PARTITION.
  - DEFAULT includes ActiveControllerCount, OfflinePartitionsCount, UnderReplicatedPartitions,
    UnderMinIsrPartitionCount, KafkaDataLogsDiskUsed, CpuUser and BytesInPerSec (metrics-details.html).
  - Lag metrics: EstimatedMaxTimeLag, EstimatedTimeLag, MaxOffsetLag, OffsetLag, SumOffsetLag
    (consumer-lag.html).
- IAM client settings (github.com/aws/aws-msk-iam-auth): SASL_SSL, AWS_MSK_IAM, IAMLoginModule,
  IAMClientCallbackHandler.
- Python signer: aws_msk_iam_sasl_signer.MSKAuthTokenProvider.generate_auth_token(region); the expiry is in
  milliseconds.
- Not verified: open-monitoring Prometheus port numbers. The page does not state them.

## Phase 3: PySpark Structured Streaming with Kafka (verified 2026-12-11)

Versions:
- Spark (spark.apache.org/downloads.html, /news/):
  - latest 4.3.0, released 30 October 2026;
  - latest 4.1.x is 4.1.4, released 27 October 2026;
  - latest 3.5.x is 3.5.10, released 22 November 2026.
- Spark 4.1.4 docs: "Spark runs on Java 17/21, Scala 2.13, Python 3.10+".
- Spark 4.3.0 docs: Java 17/21/25, Scala 2.13, Python 3.11+.
- Downloads page: Spark 4 dropped Scala 2.12.
- pypi.org/project/pyspark/4.1.4: released 27 October 2026, Python >=3.10.
- Kafka connector: org.apache.spark:spark-sql-kafka-0-10_2.13:4.1.4. The integration page gives
  `spark-submit --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.1.4`, and Maven Central lists 4.1.4.
  Brokers 0.10.0+.
- Delta Lake:
  - releases.html table: 4.3.x for Spark 4.0.x and 4.1.x; 3.x for Spark 3.5.
  - GitHub release 4.3.1 is built on Spark 4.1.0 and 4.0.1.
  - Maven io.delta:delta-spark_2.13:4.3.1 exists.
  - PyPI lists 4.3.1 (8 July 2026), but a later fetch of the PyPI page was blocked by a challenge.
- Iceberg 1.12.0 (29 September 2026): runtime jars for Spark 4.1 and 4.0 (Scala 2.13) and Spark 3.5. Maven has
  iceberg-spark-runtime-4.1_2.13:1.12.0. iceberg-aws-bundle:1.12.0.
- MongoDB Spark connector 11.2.0: Spark 4.0+, Scala 2.13 artifact on Maven. Version 10.7 covers Spark 3.2–3.5.
- opensearch-spark-40_2.13:2.0.0 is the only version on Maven. The README lists it for Spark 4.x.
- PostgreSQL JDBC 42.7.15 is the current driver (jdbc.postgresql.org/download).
- Kafka 4.4.0 is the latest release (quickstart links kafka_2.13-4.4.0.tgz).
  - Image apache/kafka:4.4.0; JVM images since 3.7.0.
  - CLI path /opt/kafka/bin (Docker Hub example; Dockerfile extracts to /opt/kafka).
  - Single-node KRaft environment block copied from the Docker Hub compose example.
  - Java 17+.

Kafka integration (docs/4.1.4/streaming/structured-streaming-kafka-integration.html):
- Source schema: key binary, value binary, topic string, partition int, offset long, timestamp timestamp,
  timestampType int, headers array (optional). includeHeaders defaults to false.
- startingOffsets:
  - defaults: latest for streaming, earliest for batch;
  - "only applies when a new query is started";
  - in its JSON, -2 means earliest and -1 means latest.
- Timestamp precedence: startingTimestamp > startingOffsetsByTimestamp > startingOffsets. The same order
  applies to the ending options.
- Option defaults:
  - maxTriggerDelay 15m (only with minOffsetsPerTrigger);
  - failOnDataLoss true;
  - groupIdPrefix spark-kafka-source;
  - kafka.group.id "use with caution".
- The source "doesn't commit any offset".
- Settings Spark rejects:
  - source: group.id, auto.offset.reset, key.deserializer, value.deserializer, enable.auto.commit,
    interceptor.classes;
  - sink: key.serializer, value.serializer.
- Sink:
  - value is required; key, headers, topic and partition are optional;
  - the topic option overrides the topic column;
  - "Apache Kafka only supports at least once write semantics … some records may be duplicated".
- Source metrics: min/max/avgOffsetsBehindLatest, from KafkaMicroBatchStream.scala on GitHub master. They are
  not shown in the user guide's example progress output.

Structured Streaming guide (docs/latest/streaming/…):
- Sink fault tolerance:
  - file: exactly-once;
  - Kafka: at-least-once;
  - foreach: at-least-once;
  - foreachBatch: depends on the implementation;
  - console: no;
  - memory: no.
- Triggers: once is deprecated in favour of available-now; continuous mode is experimental (real-time mode since
  4.1.0).
- Windows: tumbling, sliding and session; session_window.
- Watermark: "never drop any data that is less than 2 hours delayed"; later data "may or may not get
  aggregated". multipleWatermarkPolicy defaults to min.
- Stream-stream joins:
  - inner, left/right/full outer and left semi;
  - outer and semi joins require a watermark and a time constraint;
  - joins require append mode since 2.4.
- Stream-static joins: inner and left outer.
- dropDuplicatesWithinWatermark requires a watermark.
- State store:
  - RocksDBStateStoreProvider class, since 3.2;
  - changelogCheckpointing disabled by default.
- foreachBatch: at-least-once by default; use batchId to deduplicate; persist and unpersist for multiple
  locations.
- Recovery after changes:
  - source number or type: not allowed;
  - subscribed topics: "generally not allowed";
  - file to Kafka sink: allowed; Kafka to file sink: not allowed;
  - stateful operation changes: not allowed;
  - rate limits: allowed.
- Not modifiable after the first run: shuffle.partitions, stateStore.providerClass and
  multipleWatermarkPolicy (performance-tips).
- Cloud integration: checkpoints need a fast atomic rename. AbortableStreamBasedCheckpointFileManager is for
  S3A on Hadoop 3.3.1+.
- Avro (docs/4.1.4/sql-data-sources-avro.html):
  - spark-avro_2.13:4.1.4;
  - pyspark.sql.avro.functions.from_avro;
  - mode defaults to FAILFAST; PERMISSIVE is also supported.

Sinks:
- Delta (docs.delta.io):
  - txnAppId and txnVersion identify and skip duplicate writes (2.0.0+);
  - a MERGE "can fail" when several source rows match one target row;
  - autoMerge.enabled turns on schema evolution;
  - the SCD2 example uses a NULL mergeKey union;
  - session settings DeltaSparkSessionExtension and DeltaCatalog;
  - streaming writes use append mode by default; complete mode is also supported.
- Iceberg (github docs/spark-structured-streaming.md, main branch):
  - append and complete modes;
  - fanout-enabled;
  - trigger interval of at least 1 minute;
  - maintenance procedures expire_snapshots, rewrite_data_files and rewrite_manifests.
  - The catalog type values and the Glue configuration come from page summaries only. The page shows the
    hadoop type and refers to the Iceberg AWS docs for Glue.
- MongoDB streaming write:
  - format("mongodb");
  - spark.mongodb.connection.uri, database and collection;
  - operationType defaults to replace, idFieldList to _id, upsertDocument to true, maxBatchSize to 512.
- Spark has no streaming JDBC sink: the guide's sink list has none (partly from a page summary), so
  foreachBatch is used.
- Redshift:
  - format io.github.spark_redshift_community.spark.redshift with url, dbtable, tempdir and aws_iam_role;
  - batch read and write only;
  - "tempdir … not cleaned up automatically";
  - supports Spark 3.3–4.1;
  - native integration on EMR 6.9.0+;
  - streaming ingestion from MSK and Kinesis goes into materialized views.
- OpenSearch (USER_GUIDE.md):
  - format("opensearch") streaming sink;
  - options opensearch.nodes, opensearch.port, opensearch.net.ssl, opensearch.nodes.wan.only,
    opensearch.mapping.id, opensearch.write.operation (index, create, update, upsert),
    opensearch.aws.sigv4.enabled and opensearch.aws.sigv4.region;
  - SigV4 needs the AWS SDK v2 jars.
  - OpenSearch Ingestion supports MSK sources.
- DynamoDB:
  - no Spark streaming sink (emr-dynamodb-connector is RDD/Hadoop based);
  - batch_writer resends unprocessed items, with overwrite_by_pkeys;
  - BatchWriteItem: 25 items or 16 MB, no per-item conditions;
  - PutItem: ConditionExpression; a failed condition raises ConditionalCheckFailedException.
- aws-msk-iam-auth: the README Maven snippet shows version 2.4.0.

Local test environment for the "Tested locally" blocks:
- PySpark 3.5.0, Delta Lake 3.2.0 (jars from the local Ivy cache), Java 1.8, Windows.
- A file source with maxFilesPerTrigger=1 replaced Kafka.
- A local Kafka 3.9.1 broker was not started: starting a long-running background process was not permitted in
  this session.

Not verified, and avoided or hedged on the page:
- spark.sql.streaming.noDataMicroBatches.enabled. The page does not name it; the no-data batch is shown in
  recorded output.
- The version that introduced session_window and dropDuplicatesWithinWatermark (the page does not say).
- The "metrics" key in Python progress dictionaries. The page code reads it with .get().

## Page split: boto3 Kinesis client and Firehose Lambda transformation (verified 2026-12-11)

Sources (all returned 200; the old boto3.amazonaws.com URL redirects 301 to docs.aws.amazon.com/boto3):
https://docs.aws.amazon.com/boto3/latest/reference/services/kinesis.html ,
https://docs.aws.amazon.com/boto3/latest/reference/services/kinesis/client/put_records.html ,
https://docs.aws.amazon.com/boto3/latest/reference/services/kinesis/client/get_shard_iterator.html ,
https://docs.aws.amazon.com/firehose/latest/dev/data-transformation.html ,
https://docs.aws.amazon.com/firehose/latest/dev/data-transformation-status-model.html ,
https://docs.aws.amazon.com/firehose/latest/dev/data-transformation-failure-handling.html

| Fact | Value |
|---|---|
| boto3 Kinesis client methods used | put_record, put_records, describe_stream, get_shard_iterator, get_records (list_shards also listed) |
| put_records | up to 500 records per request; response has FailedRecordCount |
| ShardIteratorType | AT_SEQUENCE_NUMBER, AFTER_SEQUENCE_NUMBER, AT_TIMESTAMP, TRIM_HORIZON, LATEST |
| Transformed record fields | recordId (same as the input), result, data (base64-encoded) |
| result values | Ok, Dropped, ProcessingFailed; Ok and Dropped count as successfully processed |
| Failed records | delivered to the `processing-failed` folder in the S3 bucket |
| Lambda payload | 6 MB for request and for response (synchronous invocation) |
| Lambda invocation time | up to 5 minutes; three retries by default |

Correction made: the earlier text said failed records go to "the error output prefix"; the docs name the
`processing-failed` folder, and the page now says that.

Not verified on the pages read: that the input `data` field is base64-encoded (implied only by the failed record's
`rawData`). The example decodes it, as the original page code did; the page makes no separate claim about it.

## Phase 4: Flink and PyFlink with Kafka (verified 2026-12-11)

Sources: Flink 1.20 docs under https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/ (Kafka connector,
JDBC, MongoDB, Kinesis, Firehose, filesystem, checkpointing, state backends, savepoints, configuration, CLI,
restart strategies, Python installation), https://flink.apache.org/downloads/ , Maven Central
(https://repo1.maven.org/maven2/org/apache/flink/ and org/apache/iceberg/), Docker Hub `flink` tags, the Iceberg
Flink docs, the Kafka 4.0 upgrade notes, and Spark 4.1.4 Structured Streaming docs
(https://spark.apache.org/docs/4.1.4/streaming/index.html). The 36 links on the page all returned 200.

| Fact | Value |
|---|---|
| Latest Flink | 2.3.1; the page uses 1.20.6 (LTS) because only 1.20 has every connector needed |
| PyFlink | `apache-flink==1.20.6`, Python 3.8–3.11 |
| Java | 11 recommended; 8 deprecated since 1.15; 17 experimental since 1.18 (Java 8 ran the local tests) |
| Docker image | `flink:1.20.6-scala_2.12-java11` exists |
| Config file | `config.yaml` since 1.19 |
| Checkpoint keys | `execution.checkpointing.interval`, `.mode` (EXACTLY_ONCE default), `.dir`, `.savepoint-dir`, `.unaligned.enabled`, `.incremental` |
| State backend | `state.backend.type`: hashmap (default) or rocksdb |
| Restart default | exponential-delay when checkpointing is on |
| CLI | `flink run --python`, `flink list`, `flink stop --savepointPath`, `--fromSavepoint` |
| Kafka source | default offsets initializer earliest; `committed_offsets()` defaults to reset strategy NONE; does not rely on committed offsets for fault tolerance; PyFlink supports value-only deserializers |
| Kafka connector client | bundles kafka-clients 3.4.0; Kafka 4.0 notes say Java clients 2.1+ work with 4.x brokers |
| JDBC sink | at-least-once; upsert with a primary key (PostgreSQL `ON CONFLICT DO UPDATE`) |
| MongoDB sink | at-least-once |
| Kinesis sink | at-least-once; SQL partition key is the PARTITION BY fields joined with `|` |
| Firehose sink | no guarantee stated on the connector page; at-least-once from the AsyncSinkBase Javadoc (see Phase 6) |
| Iceberg | commits after each checkpoint |
| S3 FileSink | part files finalised on checkpoint; `flink-s3-fs-hadoop` is the plugin that supports FileSink |
| OpenSearch Ingestion | MSK and MSK Serverless supported as sources |
| Spark comparison | continuous processing experimental, about 1 ms, at-least-once; Kafka sink at-least-once; multiple-watermark policy default min; `spark.sql.shuffle.partitions` fixed after start; `transformWithState` since 4.0 |

Connector versions on Maven Central:

| Connector | Flink 1.20 | Flink 2.2 | Flink 2.3 |
|---|---|---|---|
| Kafka | 3.4.0-1.20 | 5.1.0-2.2 | 5.1.0-2.3 |
| JDBC | 3.4.0-1.20 | 4.1.0-2.2 | none |
| MongoDB | 2.0.0-1.20.0 | none | none |
| AWS Kinesis / Firehose | 5.1.0-1.20 | none (6.0.1 is for 2.0 only) | none |
| OpenSearch | none (last release is for 1.19) | none | none |
| Iceberg runtime | 1.12.0 | 1.12.0 | 1.12.0 |

The Flink 1.20 docs pages say "no connector (yet) available" for some of these; they are stale, and Maven Central
was taken as the authority.

Found by running, not stated in the docs (the page labels them as observations):
- The Parquet format plan failed with `org.apache.hadoop.conf.Configuration` not found; Hadoop classes are needed.
- Flink starts Python workers with plain `python` from PATH.
- A typed row `OutputTag` failed to pickle after use; an untyped `OutputTag("late")` works.
- `on_timer` must be a generator.
- Misspelled connector options (for example `aws.regionn`) are rejected when the plan is built, so plan checks do
  validate options.

Not verified, so not claimed on the page: a default Flink Kafka transaction timeout; a "Watermarks" tab in the web
UI; Spark "real-time mode".

## Phase 5: Kinesis Data Streams, PySpark and Flink with Kinesis, Managed Flink (verified 2026-12-11)

Sources: Kinesis Data Streams developer guide and API reference (quotas, keys, PutRecords, GetRecords,
GetShardIterator, SubscribeToShard, resharding, KCL, KPL, VPC endpoints), Lambda Kinesis event source mapping docs,
boto3 Kinesis reference, Amazon EMR release guide (7.1.0 Kinesis connector, 7.14.0 components), the awslabs
`spark-sql-kinesis-connector` README and releases, AWS Glue Kinesis connection, EFO, streaming and version pages,
Databricks Kinesis docs and options, Spark 4.1.4 Kinesis (DStream) docs, Flink 1.20 Kinesis, Firehose, DynamoDB
and OpenSearch connector docs, Maven Central (`org/apache/flink`), and the Managed Service for Apache Flink
developer guide, API reference (CreateApplication, RunConfiguration, ApplicationRestoreConfiguration,
FlinkRunConfiguration, ApplicationCodeConfiguration, MonitoringConfiguration, CloudWatchLoggingOption), CLI
reference (`stop-application`) and pricing page. The 75 links on the page all returned 200.

| Fact | Value |
|---|---|
| Shard | 1 MB/s or 1,000 records/s in; 2 MB/s and 5 GetRecords/s out (shared) |
| Record size | 1 MB default, raisable to 10 MiB per stream (`MaxRecordSizeInKiB`) |
| PutRecords | 500 records, 10 MiB per request; no order guarantee; `ErrorCode` ProvisionedThroughputExceededException or InternalFailure |
| GetRecords | 10,000 records or 10 MB per call; after a 10 MB call, calls in the next 5 s are throttled; `ChildShards` at shard end; `MillisBehindLatest` |
| Iterators | GetShardIterator 5/s per shard; iterators expire after 5 minutes |
| SubscribeToShard | 1 call/s per consumer per shard; EFO 2 MB/s per shard per consumer, about 70 ms |
| Retention | 24 h to 8,760 h |
| On-demand | 50 streams per account by default; new stream 4 MB/s write; up to 10 GB/s write in us-east-1, us-west-2, eu-west-1, 200 MB/s elsewhere; mode switch twice per 24 h |
| Consumers | 20 registered per stream (50 with On-demand Advantage in listed Regions) |
| Partition key | up to 256 characters, MD5 to a 128-bit integer |
| Sequence number | unique per partition key within a shard; up to 129 digits |
| KCL | Java with MultiLangDaemon for Python; KCL 3.x uses DynamoDB lease, worker metrics and coordinator state tables |
| Lambda ESM | BatchSize default 100, max 10,000; ParallelizationFactor 1–10; MaximumRetryAttempts and MaximumRecordAgeInSeconds −1 by default; BisectBatchOnFunctionError; ReportBatchItemFailures with `itemIdentifier` = sequence number; on-failure destinations SQS or SNS; tumbling windows up to 900 s |
| Spark | Apache Spark has only the DStream `spark-streaming-kinesis-asl`; EMR 7.1.0+ ships the awslabs connector (`aws-kinesis`); EMR 7.14.0 = Spark 3.5.8-amzn-0, Delta 3.3.2-amzn-3 |
| awslabs connector | not on Maven Central (build from source); releases v1.0.0 to v2.0.0 (2026-04-10); options as on the page; no speculation, AvailableNow or continuous mode |
| Glue | `create_data_frame.from_options(connection_type="kinesis")` with `streamARN`; options as on the page; `forEachBatch` with `windowSize` and `checkpointLocation`; Glue 6.0 = Spark 4.1.1 |
| Databricks | `format("kinesis")`; `streamARN` needs DBR 16.1+; `consumerMode` efo from 11.3 LTS; AvailableNow from 13.3 LTS; `failOnDataLoss` true by default |
| Flink connectors | `flink-connector-aws-kinesis-streams` 5.1.0-1.20 and 6.0.1-2.0; legacy `flink-connector-kinesis` 5.1.0-1.20; DynamoDB 5.1.0-1.20; OpenSearch last released as 1.2.0-1.19 |
| KinesisStreamsSource | exactly-once; LATEST default; restores from checkpoint ignoring the start position; expired position falls back to TRIM_HORIZON; parents before children; EFO via reader type |
| Kinesis sink | at-least-once; PutRecords; no aggregation |
| PyFlink 1.20 | wraps only `FlinkKinesisConsumer`, `KinesisStreamsSink` and `KinesisFirehoseSink` |
| Managed Flink runtimes | 2.3.0, 2.2.1, 1.20.5, 1.19.1, 1.18.1, 1.15.2; 1.20 = Java 11, Python 3.11; 2.3 = Java 17, Python 3.12 |
| Managed Flink Python | zip in S3; run options group `kinesis.analytics.flink.run.options` (`python`, `jarfile`, `pyFiles`, `pyArchives`); properties in `/etc/flink/application_properties.json` |
| CreateApplication | fields as in the page's JSON; `CodeContentType` PLAINTEXT or ZIPFILE; `MetricsLevel` APPLICATION, TASK, OPERATOR, PARALLELISM; `LogLevel` INFO, WARN, ERROR, DEBUG |
| Restore | `ApplicationRestoreType` SKIP_RESTORE_FROM_SNAPSHOT, RESTORE_FROM_LATEST_SNAPSHOT, RESTORE_FROM_CUSTOM_SNAPSHOT; `AllowNonRestoredState` false by default and reset to false on update |
| stop-application | takes a snapshot unless `--force` |
| IAM | trust principal `kinesisanalytics.amazonaws.com` with `aws:SourceAccount` / `aws:SourceArn` (confused-deputy page); VPC actions: DescribeVpcs, DescribeSubnets, DescribeSecurityGroups, DescribeDhcpOptions, CreateNetworkInterface, CreateNetworkInterfacePermission, DescribeNetworkInterfaces, DeleteNetworkInterface |
| Checkpoints | default on, 60,000 ms, min pause 5,000 ms; DEFAULT configuration overrides code |
| Scaling | Parallelism default 1; ParallelismPerKPU 1–8; KPU = 1 vCPU, 4 GB, 50 GB storage; +1 orchestration KPU; autoscaling up at CPU ≥ 75% for 15 min, down at < 10% for 6 h |
| Pricing | us-east-1 example: $0.11 per KPU-hour, $0.10 per GB-month storage; per-second billing, 10-minute minimum; enhanced snapshots remain after deletion and are billed |
| Known issues | EFO KinesisStreamsSource fails on reshard (FLINK-37648); EFO + sink deadlock under backpressure (FLINK-34071); FlinkKinesisConsumer can be out of order during resharding |

Found by running, not stated in the docs (labelled on the page as observations):
- Flink SQL deduplication ordered by an event-time attribute plans as an updating stream, which the Kinesis,
  filesystem and Kafka sinks reject; ordering by `PROCTIME()` keeps it append-only.
- The OpenSearch 1.2.0-1.19 SQL connector plans cleanly on Flink 1.20.6.
- Spark `dropDuplicatesWithinWatermark` state survives a restart from the checkpoint (the T9 retry was dropped).

Not verified, so not claimed on the page: which Glue versions support streaming beyond the streaming page's
note; the Python version of Managed Flink 2.2; a trust-policy principal other than the documented example; Glue
streaming real-time mode details.

## Phase 6: Amazon Data Firehose (verified 2026-12-12)

Sources: Firehose Developer Guide (create-name, configure-source, buffering, basic-deliver, retry, limits,
create-destination, data-transformation and its status and failure pages, record-format-conversion,
dynamic-partitioning, s3-prefixes, s3-object-name, encryption, controlling-access, CloudWatch metrics and best
practices, vpc, Iceberg destination and considerations, HTTP request and response format), the Firehose API
Reference, the botocore 1.44.23 service model, boto3 put_record and put_record_batch, Flink 1.20 Firehose connector
(DataStream and SQL) and the AsyncSinkBase Javadoc, Spark 3.5.0 Structured Streaming guide, Databricks Auto Loader
schema docs, and the Firehose pricing page. The page links each one next to the section that uses it.

| Fact | Value |
|---|---|
| Source types | DirectPut, KinesisStreamAsSource, MSKAsSource; DatabaseAsSource is marked preview |
| Buffer hints | per-destination table on the page, from the buffering page; hints apply per shard or partition |
| Retry duration defaults | Redshift 3,600 s, OpenSearch 300 s, Iceberg 300 s, Snowflake 60 s; range 0 to 7,200 s |
| S3 unavailable | Direct PUT: 24 h, then data is lost; Kinesis and MSK: until source retention |
| Duplicates from Firehose retries | possible for all destinations except S3, Iceberg tables and Snowflake |
| HTTP endpoint | only 200 is success; 413 is a permanent failure and the batch is not sent to the error bucket |
| Lambda result field | `data`; `kafkaRecordValue` for an MSK source |
| Format conversion | S3 only; buffer at least 64 MB; `CompressionFormat` UNCOMPRESSED |
| Dynamic partitioning | S3 only; set at creation; 500 active partitions, 2,500 on request |
| Flink sink | `KinesisFirehoseSink` extends `AsyncSinkBase`: at-least-once with checkpointing |

Conflicts between official pages:
- Buffer interval: 0 to 900 s (buffering page) or 60 to 900 s (quotas page). The page shows both.
- Direct PUT quotas: the boto3 `put_record` page gives different figures from the quotas page. The quotas page is used.

Not verified, so not claimed on the page: default retry durations for Splunk and HTTP endpoints; ingestion prices
beyond the 5 KB rounding; the rename date; behaviour of any example against a real AWS account.

## Phase 7: comparisons, projects, scenarios and capacity (verified 2026-12-12)

Sources: the AWS service guides already listed, plus SQS, SNS and EventBridge quotas, MSK Express and Serverless limits,
MSK best practices and Replicator, Glue streaming and Schema Registry, EMR Serverless, Managed Flink scaling, and the
pricing pages. The pages link each one next to the section that uses it.

Prices come from the AWS Price List API for ap-south-1 (Mumbai), fetched on 2026-12-12, and are kept in
`tools/streaming_code/capacity/plan.py` (`PRICE`). Publication dates of the price files: Kinesis, Firehose, EMR and S3
2026-12-10; MSK 2026-12-07; Managed Flink 2026-09-11; Glue 2026-12-11. Fetch them again before relying on a cost table.

| Fact | Value |
|---|---|
| Kinesis on-demand ingest | each record rounded up to 1 KB; reads are not rounded |
| Kinesis On-demand Advantage | account minimum of 25 MiB/s in and 25 MiB/s out |
| Firehose billing | 5 KB steps for Direct PUT and Kinesis sources; no rounding for MSK sources |
| MSK Express | charge for data in; the AWS example bills stored data once, not once per replica; replication traffic is free |
| Glue Schema Registry | no additional charge |
| Direct PUT quota in Mumbai | 1 MiB/s, 1,000 requests/s, 100,000 records/s by default |
| Flink Kinesis source 5.1.0 | contains no code to unpack KPL aggregated records (found by reading the jar) |
| PyFlink 1.20 | has no async I/O operator; has `DataStream.set_uid_hash` (found by importing it) |
| Error texts in the scenarios | Delta 3.2.0, Spark 3.5.0 and Flink 1.20.6 jars; Firehose error-code page |

Assumptions, not facts: events per core and per slot, MB/s per partition, compression ratio and state bytes per key. The
page marks them as inputs to replace with measurements.

Not verified, so not claimed: behaviour of any project on AWS, with a Kafka broker or with MongoDB; real throughput.
