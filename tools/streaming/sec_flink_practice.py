"""Group 5g: practice questions on Flink with Kafka."""
from ui import *

PRACTICE = [
 ('Beginner', 'Concept', 'What do the JobManager\'s three parts (Dispatcher, JobMaster, ResourceManager) each do?',
  'The Dispatcher accepts job submissions through REST and starts a JobMaster per job. The JobMaster runs one job: it '
  'deploys tasks, coordinates checkpoints and restarts tasks after failures. The ResourceManager allocates task slots '
  '(and, on Kubernetes or YARN, TaskManagers).'),
 ('Beginner', 'Concept', 'A topic has 6 partitions and the Kafka source runs with parallelism 8. What happens?',
  'Two source subtasks get no partition and stay idle. Their watermark does not advance, so unless the watermark '
  'strategy declares idleness, downstream event-time windows can stall. Match source parallelism to the partition count, '
  'or set <code>with_idleness</code>.'),
 ('Beginner', 'Concept', 'What is the difference between a checkpoint and a savepoint?',
  'Checkpoints are taken, owned and deleted by Flink for automatic recovery and use the state backend\'s native format. '
  'Savepoints are triggered and owned by you, are never deleted by Flink, and (in canonical format) are portable across '
  'state backends: use them for upgrades, rescaling and migrations.'),
 ('Beginner', 'Code', 'A PyFlink job fails at start-up with "no committed offset" for some partitions. The source uses '
  '<code>KafkaOffsetsInitializer.committed_offsets()</code>. Why, and what is the fix?',
  'Without an argument the reset strategy is NONE, so a partition with no committed offset for the group is an error. '
  'Use <code>committed_offsets(KafkaOffsetResetStrategy.EARLIEST)</code> (or LATEST) to say where to start when no '
  'offset exists.'),
 ('Intermediate', 'Concept', 'Why does a late record not appear in the window result, and how can you keep it?',
  'A window fires when the watermark passes its end; a record for that window arriving afterwards is late and is dropped '
  'by default. Keep it by allowing lateness (<code>allowed_lateness</code>, which re-fires the window with an updated '
  'result), by routing it to <code>side_output_late_data</code> for separate handling, or by increasing the '
  'out-of-orderness bound at the cost of latency.'),
 ('Intermediate', 'Code', 'Your keyed deduplication state keeps growing forever. What do you change?',
  'Give the state descriptor a <code>StateTtlConfig</code> (for example 24 hours) so entries expire, or register a timer '
  'that clears the key. TTL is based on processing time, so choose it from how long redeliveries can arrive after the '
  'original.'),
 ('Intermediate', 'Scenario', 'The Flink job writes to Kafka with EXACTLY_ONCE, but a downstream consumer sees duplicates '
  'and records that later vanish. What is wrong?',
  'The consumer reads with the default <code>isolation.level=read_uncommitted</code>, so it sees records from open and '
  'aborted transactions. Set <code>read_committed</code>. Expect results to appear only after each checkpoint commits.'),
 ('Intermediate', 'Scenario', 'Checkpoints that took 2 seconds now take 3 minutes during peak hours. Where do you look?',
  'At backpressure. Aligned checkpoints wait for barriers to pass through full buffers, so the alignment duration in the '
  'checkpoint history grows. Find the busy operator in the Back Pressure tab and fix it (parallelism, skewed keys, a slow '
  'sink). As mitigation enable buffer debloating, or unaligned checkpoints if their limits are acceptable.'),
 ('Advanced', 'Concept', 'Why does the Kafka source not rely on committed consumer-group offsets for recovery?',
  'Offsets are stored in Flink\'s checkpoint together with the operator state that was computed from them, so state and '
  'position are restored consistently. Committed offsets lag the checkpoint and are only for monitoring lag.'),
 ('Advanced', 'Scenario', 'An exactly-once Kafka sink loses data after a long outage of the Flink cluster. What explains it?',
  'The open transactions expired: when recovery takes longer than the producer\'s <code>transaction.timeout.ms</code>, '
  'Kafka aborts the transaction and its records are gone. Size the timeout to cover checkpoint interval plus worst-case '
  'recovery, within the broker\'s <code>transaction.max.timeout.ms</code>.'),
 ('Advanced', 'Code', 'Why does the S3 FileSink write nothing visible when checkpointing is disabled?',
  'Part files are finalised only when a checkpoint succeeds. Without checkpoints they stay in-progress or pending forever, '
  'and readers must ignore those files.'),
 ('Advanced', 'Scenario', 'You need to write the same Kafka stream to MongoDB from a PyFlink job. There is no Python '
  'MongoSink. What do you do?',
  'Use Flink SQL or the Table API from Python: create a table with <code>\'connector\' = \'mongodb\'</code> and a primary key '
  '(upserts by <code>_id</code>), and <code>INSERT INTO</code> it. SQL connectors run in the JVM, so they work from Python. '
  'The guarantee is at-least-once, made safe by the idempotent upsert.'),
 ('Architect', 'Design', 'A team wants Flink 2.3 for a new pipeline reading Kafka and writing to PostgreSQL, MongoDB and '
  'Kinesis. What do you advise?',
  'Check connector releases first: on Maven Central, JDBC has no 2.3 release, MongoDB and the AWS connectors have none for '
  '2.x after 2.0, while Flink 1.20 (the LTS line) has all of them. Start on 1.20, design for an upgrade, and re-check the '
  'connector matrix each quarter.'),
 ('Architect', 'Design', 'When would you choose Flink over Spark Structured Streaming for a bank\'s card platform?',
  'For the authorisation-time path: sub-second fraud rules with per-card state and timers, alerts and enrichment back to '
  'Kafka, and the ability to upgrade jobs from savepoints without losing state. Keep Spark for lakehouse ingestion, '
  'backfills and reporting, with Kafka between the two.'),
 ('Architect', 'Design', 'How do you upgrade a stateful Flink job\'s code without losing its state?',
  'Give every stateful operator a stable uid, stop the job with a savepoint, deploy the new version and start it from '
  'the savepoint. Keep state schemas compatible (or migrate them), and test the restore in staging with a copy of the '
  'production savepoint. Unaligned checkpoints cannot be used for this.'),
]


def practice_section():
    blocks = [
     p('Fifteen questions on Flink with Kafka: four beginner, four intermediate, four advanced and three architect.'),
     *[qa(i, l, k, q, a) for i, (l, k, q, a) in enumerate(PRACTICE, 1)],
    ]
    return ('flink-practice', 'Practice: Flink with Kafka', blocks)
