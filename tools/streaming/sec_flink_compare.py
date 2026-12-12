"""Group 5f: Spark Structured Streaming versus Flink (brief section 5.6)."""
from ui import *
from sec_flink_arch import FD, FLINK_VERIFIED

SPARK_DOCS = 'https://spark.apache.org/docs/4.1.4/streaming/'

ROWS = [
 ['Execution model', 'Micro-batches: each trigger plans and runs a small batch job over the new offsets.',
  'Long-running operators process each record as it arrives; records move between tasks through network buffers.'],
 ['Latency', 'Typically from about a second up to the trigger interval, because each batch has planning and commit overhead. '
  'The experimental continuous processing mode reaches about 1 ms, but only at-least-once and for a few operations.',
  'Milliseconds to sub-second per record, bounded mainly by buffer timeouts and sink behaviour.'],
 ['Throughput', 'Very high; batching amortises overhead, and it shares the optimiser with Spark SQL batch jobs.',
  'Very high; pipelined execution with no per-batch scheduling. Tuned through parallelism and network buffers.'],
 ['State', 'State store per stateful operator (HDFS-backed or RocksDB). Rich built-in operators; arbitrary state through '
  '<code>applyInPandasWithState</code> and, in Spark 4, <code>transformWithState</code>.',
  'First-class keyed and operator state (value, list, map), timers, TTL, broadcast state; heap or RocksDB backends.'],
 ['Checkpointing', 'Offsets and state written per micro-batch to the checkpoint location; a query restarts from it.',
  'Asynchronous distributed snapshots with barriers; aligned or unaligned; incremental with RocksDB.'],
 ['Savepoints and upgrades', 'No savepoints. A checkpoint belongs to one query; many code changes need a new checkpoint '
  'and a replay.', 'Savepoints are portable, user-owned snapshots used to upgrade code, rescale or move clusters without losing state.'],
 ['Windowing', 'Tumbling, sliding and session windows on event time.', 'Tumbling, sliding, session and cumulative windows, '
  'custom windows and triggers in the DataStream API, window TVFs in SQL.'],
 ['Event time and lateness', 'One global watermark per query (minimum by default); late rows are dropped from stateful operators.',
  'Watermarks per source split or partition, idleness handling, allowed lateness and side outputs for late records.'],
 ['Backpressure', 'Controlled by batch size: <code>maxOffsetsPerTrigger</code> and trigger interval.',
  'Built in: slow operators slow their inputs through credit-based flow control, down to the Kafka source.'],
 ['Exactly-once', 'End-to-end with replayable sources and idempotent or transactional sinks (Delta, files, '
  '<code>foreachBatch</code> with a batch id). The Kafka sink is at-least-once.',
  'Exactly-once state; end-to-end with two-phase-commit sinks (Kafka transactions, FileSink, Iceberg) or idempotent upserts.'],
 ['SQL', 'Spark SQL and DataFrames over streams; the same code shape as batch.', 'Flink SQL with dynamic tables, CDC '
  'changelogs, temporal and lookup joins, MATCH_RECOGNIZE.'],
 ['Python', 'PySpark DataFrame API is first class; Python UDFs and pandas UDFs.', 'PyFlink Table API and SQL are close to '
  'Java; the Python DataStream API covers most features, but some connectors and options are Java-only.'],
 ['Operations', 'One engine for batch, streaming and ML; runs on any Spark platform (Databricks, EMR, Kubernetes).',
  'A separate cluster type to run and tune (memory, slots, checkpoints); managed options exist '
  '(Amazon Managed Service for Apache Flink, Confluent Cloud).'],
 ['Scaling', 'Add executors; the next micro-batch uses them. State partitions are fixed by '
  '<code>spark.sql.shuffle.partitions</code> at the first run.', 'Rescale by restarting from a savepoint or checkpoint with '
  'new parallelism, up to the max parallelism. Reactive Mode rescales automatically when TaskManagers are added or removed.'],
 ['Cost', 'Often lower when a Spark platform already exists: same team, same cluster tooling.',
  'Efficient for always-on low-latency work; extra cost is the separate platform and the skills to run it.'],
]

CHOOSE_SPARK = [
 'The team and platform are already Spark or Databricks, and the same logic also runs in batch.',
 'Seconds of latency are acceptable: lakehouse ingestion, CDC into Delta or Iceberg, streaming ETL, feature pipelines.',
 'Most of the work is SQL or DataFrame transformations with built-in aggregations and joins.',
 'You want one engine, one set of skills and one bill for batch and streaming.',
]

CHOOSE_FLINK = [
 'Sub-second reactions matter: fraud scoring, alerting, real-time personalisation, operational monitoring.',
 'The logic is event-driven: per-key state machines, timers, complex event patterns, long sessions.',
 'State is large and long-lived, and the job must be upgraded or rescaled without losing it (savepoints).',
 'Many independent streaming applications run continuously, often as event-driven microservices around Kafka.',
]


def compare_section():
    blocks = [
     p('Both engines read Kafka, keep state, handle event time and can give exactly-once results. They differ in how '
       'they execute, and that difference shows up in latency, state handling and operations.'),
     table(['', 'Spark Structured Streaming', 'Apache Flink'], [[f'<strong>{a}</strong>', b, c] for a, b, c in ROWS]),
     h3('When a data architect chooses which'),
     table(['Choose Spark Structured Streaming when', 'Choose Flink when'],
           [[a, b] for a, b in zip(CHOOSE_SPARK, CHOOSE_FLINK)]),
     callout('A common split', 'Many platforms use both: Flink for the low-latency, event-driven path (alerts, fraud '
             'decisions, enrichment back to Kafka) and Spark for the lakehouse path (bronze, silver and gold tables, '
             'backfills, ML features). Kafka sits between them, so each engine reads the same topics at its own pace.',
             'key'),
     go_further('compare-engines', 'Spark, Flink, Kafka Streams and the managed services', 'flink-scenarios', 'Flink production scenarios'),
     note('Latency numbers depend on configuration and sink; treat the ranges above as typical, not guaranteed. '
          'Measure with your own data before choosing on latency alone.'),
     refs([('Spark Structured Streaming programming guide', SPARK_DOCS + 'index.html'),
           ('Flink: stateful stream processing', FD + '/concepts/stateful-stream-processing/'),
           ('Flink: checkpoints vs savepoints', FD + '/ops/state/checkpoints_vs_savepoints/'),
           ('Flink: network buffers and backpressure', FD + '/ops/monitoring/back_pressure/')], FLINK_VERIFIED),
    ]
    return ('flink-vs-spark', 'Spark Structured Streaming versus Flink', blocks)
