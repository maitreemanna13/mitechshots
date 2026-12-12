"""Brief section 10, comparisons 6, 7, 8, 11, 13 and 14: processors, schema registries, state and exactly-once."""
from ui import *
from sec_compare_a import KAF, KIN, PYF, V, cmp, link


def engines_section():
    b = [cmp('spark-vs-flink', '6. Spark Structured Streaming versus Apache Flink', ['Spark Structured Streaming', 'Apache Flink'], [
        ['A driver plans a small batch job for each trigger; executors run it.', 'Long-running tasks pass records to each other through network buffers.'],
        ['Add executors; they help from the next batch. State partitions are fixed at the first run.', 'Rescale from a savepoint or checkpoint, up to the maximum parallelism.'],
        ['Per partition inside a batch; shuffles regroup by key.', 'Per key between two operators that are keyed the same way.'],
        ['None of its own; the source keeps the data.', 'None of its own; the source keeps the data.'],
        ['New checkpoint with starting offsets or timestamps.', 'Start from an offset, a timestamp or an older savepoint.'],
        ['Exactly-once state. End to end it needs an idempotent or transactional sink.', 'Exactly-once state. End to end it needs two-phase commit or idempotent writes.'],
        ['About a second and up, because each batch has planning and commit work.', 'Milliseconds before the sink. Transactional sinks show results at each checkpoint.'],
        ['Very high.', 'Very high.'],
        ['State store per operator, in memory or RocksDB; custom state through pandas functions and, in Spark 4, <code>transformWithState</code>.', 'Keyed state, timers, TTL and broadcast state in memory or RocksDB; terabytes are practical.'],
        ['Cluster and storage permissions; table governance on platforms such as Databricks.', 'Cluster and storage permissions; IAM roles on the managed service.'],
        ['One engine for batch and streaming; many teams already run it.', 'A separate system with its own tuning: slots, memory, checkpoints.'],
        ['Cluster or serverless compute time.', 'Cluster compute time, or KPU-hours on AWS.'],
        ['Lakehouse ingestion, joins with large tables, teams that write Spark batch.', 'Alerts, sessions, pattern detection, long-lived state, per-event timers.'],
        ['Latency floor; many query changes need a new checkpoint.', 'Smaller Python ecosystem; fewer engineers know it.']],
        ['Write down the latency the business will notice. If it is ten seconds or more, both engines qualify and team skills should decide.',
         'If the logic needs timers or state that outlives a window, Flink usually needs less code.',
         'If most of the work is loading Delta or Iceberg tables and joining them, Spark usually needs fewer systems.'],
        f'A line-by-line version with the official sources is {link(PYF + "#flink-vs-spark", "on the PyFlink page")}.')]
    b.append(cmp('glue-vs-managed-flink', '7. AWS Glue Streaming versus Amazon Managed Service for Apache Flink',
                 ['AWS Glue Streaming', 'Managed Service for Apache Flink'], [
        ['Serverless Spark Structured Streaming jobs.', 'Managed Flink applications in Java, Python or SQL.'],
        ['Auto Scaling adds and removes workers between batches.', 'KPUs: 1 vCPU, 4 GB memory and 50 GB storage each. Optional autoscaling restarts the job. The default quota is 64 KPUs.'],
        ['As Spark.', 'As Flink.'],
        ['Source-side.', 'Source-side.'],
        ['New checkpoint path, or the source\'s start position.', 'Start position, or a snapshot.'],
        ['At-least-once or better, depending on the sink.', 'Exactly-once state; the sink decides the rest.'],
        ['AWS suggests it when the target is above 10 seconds.', 'Sub-second processing is practical.'],
        ['Scales with DPUs.', 'Scales with KPUs and parallelism per KPU (1 to 8).'],
        ['Spark state store with S3 checkpoints.', 'RocksDB on running storage, checkpoints and snapshots managed for you.'],
        ['IAM role, Glue connections, KMS.', 'IAM role, VPC, encrypted storage.'],
        ['Very low; shares the Glue catalog, bookmarks for batch and Data Quality.', 'Low; you manage parallelism, upgrades and application snapshots.'],
        ['DPU-hour. In Mumbai: 0.44 USD, or 0.308 for Glue 6.0 and later.', 'KPU-hour plus one orchestration KPU, storage and snapshots. In Mumbai: 0.128 USD per KPU-hour.'],
        ['Micro-batch ETL from Kinesis or Kafka into the lake.', 'Continuous alerts, sessions and stateful enrichment.'],
        ['Micro-batch latency; less control over the cluster.', 'Runs in one Region; Flink versions follow AWS releases.']],
        ['Compare the same unit: a DPU has 4 vCPU and 16 GB, a KPU has 1 vCPU and 4 GB. Four KPUs in Mumbai cost 0.512 USD an hour against 0.308 to 0.44 for one DPU, before storage.',
         'Neither price includes a difference in efficiency. Load-test your own job on both before you decide on cost.',
         'If the team already has Glue batch jobs, a streaming job reuses its roles, catalog and deployment.'],
        f'Details are in {link(KIN + "#managed-flink", "Managed Service for Apache Flink")}. Prices were read on {V}.'))
    b.append(cmp('streams-spark-flink', '8. Kafka Streams versus Spark Structured Streaming versus Flink', ['Kafka Streams', 'Spark', 'Flink'], [
        ['A Java library inside your service. No cluster.', 'Driver and executors.', 'JobManager and TaskManagers.'],
        ['Start more instances, up to the partition count.', 'Add executors.', 'Rescale the job.'],
        ['Per partition.', 'Per batch and key.', 'Per key between operators.'],
        ['Kafka topics, including internal ones.', 'Source-side.', 'Source-side.'],
        ['Reset tool plus offsets.', 'Offsets or timestamps.', 'Offsets or savepoints.'],
        ['Exactly-once within Kafka with one setting.', 'Depends on the sink; the Kafka sink is at-least-once.', 'Exactly-once to Kafka with transactions.'],
        ['Milliseconds.', 'Seconds.', 'Milliseconds.'],
        ['High; bound by partitions.', 'Very high.', 'Very high.'],
        ['RocksDB locally, backed up in changelog topics.', 'State store in the checkpoint.', 'RocksDB plus checkpoints.'],
        ['Kafka client security.', 'Platform security.', 'Platform security.'],
        ['Deploy like any service. State restore after a move can take time.', 'Cluster or serverless jobs.', 'Cluster or managed service.'],
        ['Your service\'s machines and extra Kafka traffic.', 'Cluster time.', 'Cluster time.'],
        ['Microservices that read and write Kafka.', 'Lakehouse and mixed batch work.', 'Complex event processing at scale.'],
        ['JVM only; Kafka in and out only.', 'Latency.', 'A system to operate.']],
        ['If input and output are both Kafka topics and the team writes Java or Scala services, Kafka Streams avoids a whole platform.',
         'If there are other sources or sinks, or Python is a requirement, the choice is between Spark and Flink.',
         'Large state in Kafka Streams means large changelog topics and slow restores. Standby replicas help; test a restart with production-size state.']))
    b.append(refs([('Structured Streaming guide', 'https://spark.apache.org/docs/latest/streaming/index.html'),
                   ('Flink stateful stream processing', 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/concepts/stateful-stream-processing/'),
                   ('AWS Glue streaming', 'https://docs.aws.amazon.com/glue/latest/dg/streaming-chapter.html'),
                   ('Managed Service for Apache Flink: scaling', 'https://docs.aws.amazon.com/managed-flink/latest/java/how-scaling.html'),
                   ('Kafka Streams core concepts', 'https://kafka.apache.org/documentation/streams/')], V))
    return ('compare-engines', 'Spark, Flink, Glue and Kafka Streams Compared', b)


def guarantees_section():
    b = [cmp('checkpoints-compared', '13. Spark checkpointing versus Flink checkpoints and savepoints',
             ['Spark checkpoint', 'Flink checkpoint', 'Flink savepoint'], [
        ['A folder with the query\'s offsets, commits, metadata and state.', 'A distributed snapshot taken with barriers.', 'A complete snapshot that you request and own.'],
        ['State partitions are fixed by <code>spark.sql.<wbr>shuffle.<wbr>partitions</code> at the first run.', 'Can be restored with different parallelism, up to the maximum.', 'The main way to rescale and upgrade.'],
        ['Batches run in order.', 'Barriers keep records before and after the snapshot apart.', 'The same.'],
        ['<code>spark.sql.streaming.<wbr>minBatches<wbr>ToRetain</code>, 100 by default.', 'The latest 1 by default; deleted when the job is cancelled, unless retained.', 'Until you delete it.'],
        ['The failed batch runs again with the same offsets.', 'Sources go back to the offsets in the snapshot.', 'The same, from a chosen moment.'],
        ['Exactly-once state; a batch may be written again.', 'Exactly-once or at-least-once mode.', 'Exactly-once state.'],
        ['Adds commit time to every batch.', 'Asynchronous; transactional output waits for it.', 'Slower: usually the full state.'],
        ['Changelog checkpointing for RocksDB reduces the upload.', 'Incremental with RocksDB.', 'Full, unless you use the native format.'],
        ['Belongs to one query and its shape.', 'Belongs to one job.', 'Portable between job versions when operators have a <code>uid</code>.'],
        ['Protect the folder: it decides what is read next.', 'Encrypt and restrict the bucket.', 'The same; it contains business data.'],
        ['One checkpoint location per query. Never share or copy it carelessly.', 'Configure interval, timeout, minimum pause and retention.', 'Take one before every deployment.'],
        ['Storage and requests.', 'Storage and requests.', 'Storage. Snapshots are billed per GB-month on the managed service.'],
        ['Automatic recovery of a query.', 'Automatic recovery after a failure.', 'Planned upgrades, rescaling, migration, rollback.'],
        ['Many logic changes are not compatible.', 'Lost if not retained and the job is cancelled.', 'An operator without a <code>uid</code> may not be found again.']],
        ['Ask how the job will be changed, not only how it will recover. Frequent changes to a stateful job favour savepoints.',
         'In Spark, design for rebuilding: keep raw events in Bronze, so a new checkpoint can be filled from storage.',
         'Neither protects the sink by itself. A checkpoint repeats work correctly; the sink must accept the repetition.'],
        f'The mechanics are in {link(PYF + "#state", "state, checkpoints and savepoints")} and {link(KAF + "#spark-kafka-tuning", "Spark Streaming tuning")}.')]
    b.append(cmp('transactions-vs-idempotency', '14. Kafka transactions versus external sink idempotency',
                 ['Kafka transactions', 'Idempotent external sink'], [
        ['A coordinator marks output records and input offsets as committed together.', 'The sink recognises a repeated write by key, version or batch id and ignores it.'],
        ['One transactional id per producer instance; coordinator partitions share the load.', 'Scales with the sink\'s keyed writes.'],
        ['Kept per partition.', 'Needs a version, such as an LSN, so an old write cannot replace a newer one.'],
        ['Transactional ids expire after 7 days without use by default.', 'Keys or batch ids must be remembered for as long as a replay is possible.'],
        ['A replay from an older offset produces the output again.', 'A replay of any length is harmless while the keys are remembered.'],
        ['Exactly-once from Kafka to Kafka, for readers with <code>read_committed</code>.', 'At-least-once delivery with an exactly-once effect.'],
        ['Output becomes visible at commit, so the commit interval adds delay.', 'Visible at once.'],
        ['Small cost per transaction; batching keeps it low.', 'Upserts cost more than appends in most stores.'],
        ['Transaction state in an internal topic.', 'The sink itself, or a small table of processed ids.'],
        ['ACLs on the transactional id.', 'Write permission only.'],
        ['Watch for hanging transactions: they stop the last stable offset.', 'Simple to operate and easy to test: send the same batch twice.'],
        ['Included in Kafka.', 'Extra writes and index storage.'],
        ['Kafka Streams, Flink to Kafka, consume-transform-produce.', 'Databases, search indexes, object-store tables, APIs.'],
        ['Does not cover MongoDB, S3 or an HTTP call.', 'Counters and "add 10" updates are not idempotent; store totals or event ids instead.']],
        ['Draw the boundary. Inside Kafka use transactions; at every point where data leaves Kafka use idempotent writes.',
         'Checkpoints alone do not give end-to-end exactly-once. They make a correct retry possible, and the sink must make it harmless.',
         'For payments and messages to people, keep a record of processed ids even when the pipeline claims exactly-once. A restored backup or a manual replay is outside any transaction.'],
        f'See {link(KAF + "#kafka-semantics", "delivery semantics and failure timelines")} for tested examples.'))
    b.append(cmp('schema-registries', '11. Kafka Schema Registry versus AWS Glue Schema Registry',
                 ['Confluent Schema Registry', 'AWS Glue Schema Registry'], [
        ['A REST service that stores schemas in a Kafka topic. Run it yourself or use a hosted one.', 'A serverless AWS feature of the Glue Data Catalog.'],
        ['Several instances; one writes.', 'Managed; 100 registries and 10,000 schema versions per Region by default.'],
        ['Versions are ordered per subject.', 'Versions are ordered per schema.'],
        ['Until deleted.', 'Until deleted.'],
        ['Old records stay readable while their schema id exists.', 'The same, with a schema version id.'],
        ['The serializer rejects an incompatible record before it is sent.', 'The same.'],
        ['Cached in the client after the first call.', 'Cached in the client after the first call.'],
        ['Not in the data path after caching.', 'Not in the data path after caching.'],
        ['7 compatibility modes, per subject or global.', '8 modes, including DISABLED, per schema.'],
        ['TLS and authentication; finer roles in commercial editions.', 'IAM, per registry or schema.'],
        ['A service to run, unless hosted.', 'Nothing to run.'],
        ['Open distribution under a community licence, or a subscription.', 'No additional charge, according to the AWS Glue pricing page.'],
        ['Multi-language clients, Connect, ksqlDB, multi-cloud.', 'MSK, Kinesis Data Streams, Managed Flink and Lambda on AWS.'],
        ['One more critical service.', 'The official serializers are Java; Python support comes from third-party libraries. Ids are not compatible with the Confluent wire format.']],
        ['Decide by the clients. Many languages and Kafka Connect favour the Confluent API, which other vendors also implement.',
         'An AWS-only platform in Java with Kinesis and MSK gets a registry with no servers from Glue.',
         'The compatibility <em>rule</em> matters more than the product. Start with BACKWARD for consumers that upgrade first, and test changes in CI.'],
        f'Tested compatibility examples are in {link(KAF + "#kafka-schemas", "Schema Registry and data contracts")}.'))
    b.append(refs([('Spark: recovering from failures with checkpointing', 'https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html'),
                   ('Flink: checkpoints versus savepoints', 'https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/ops/state/checkpoints_vs_savepoints/'),
                   ('Kafka: transactions and exactly-once', 'https://kafka.apache.org/documentation/#semantics'),
                   ('AWS Glue pricing', 'https://aws.amazon.com/glue/pricing/'),
                   ('AWS Glue Schema Registry', 'https://docs.aws.amazon.com/glue/latest/dg/schema-registry.html'),
                   ('Confluent: schema evolution and compatibility', 'https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html')], V))
    return ('compare-guarantees', 'Checkpoints, Exactly-Once and Schemas Compared', b)


SECTIONS = [engines_section, guarantees_section]
