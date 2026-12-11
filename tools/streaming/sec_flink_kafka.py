"""Group 5c: PyFlink and Flink SQL with Kafka (brief section 5.3). Code: tools/streaming_code/flink_kafka."""
import os

from ui import *
from ui import CODE_DIR
from sec_flink_arch import FD, FLINK_VERIFIED

KAFKA_DOCS = FD + '/connectors/datastream/kafka/'


def source(name):
    with open(os.path.join(CODE_DIR, 'flink_kafka', name), encoding='utf-8') as f:
        return f.read()


def sql_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location('sql_pipelines', os.path.join(CODE_DIR, 'flink_kafka', 'sql_pipelines.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def sql(text):
    return text.strip('\n')


OFFSETS = [
 ['<code>KafkaOffsetsInitializer.earliest()</code>', 'Oldest retained record', 'Backfills, first deployment of a new job. The default when no initializer is set.'],
 ['<code>KafkaOffsetsInitializer.latest()</code>', 'Only records produced after the job starts', 'Monitoring jobs where history does not matter'],
 ['<code>committed_offsets(KafkaOffsetResetStrategy.EARLIEST)</code>', 'The group\'s committed offsets; earliest where none exist', 'Production jobs started without a savepoint. Without the reset strategy, a partition with no committed offset fails the job.'],
 ['<code>KafkaOffsetsInitializer.timestamp(ms)</code>', 'First record at or after a timestamp', 'Reprocessing from a known point in time'],
]

WATERMARK_CHOICES = [
 ['<code>for_bounded_out_of_orderness(d)</code>', 'Watermark trails the highest timestamp seen by <em>d</em>.', 'The usual choice: choose <em>d</em> from measured producer and network delay.'],
 ['<code>for_monotonous_timestamps()</code>', 'Watermark equals the highest timestamp seen.', 'Only when each partition is strictly ordered by event time.'],
 ['<code>no_watermarks()</code>', 'No event time.', 'Processing-time jobs, or when watermarks are assigned later (as here, after parsing).'],
 ['<code>.with_idleness(d)</code>', 'Marks a split idle after <em>d</em> without records, so it stops holding back the watermark.', 'Topics where some partitions go quiet.'],
]

FEATURES = [
 ['Bootstrap servers, topic, group', '<code>set_bootstrap_servers</code>, <code>set_topics</code>, <code>set_group_id</code>', '<code>txn_job.py</code>'],
 ['Starting offsets', '<code>set_starting_offsets</code>', '<code>txn_job.py</code>'],
 ['Deserialisation', '<code>set_value_only_deserializer(SimpleStringSchema())</code>: PyFlink supports value-only deserialisers', '<code>txn_job.py</code>'],
 ['JSON parsing, filtering, mapping, dead-letter output', '<code>Parse</code> (a <code>ProcessFunction</code> with a side output)', '<code>pipeline.py</code>'],
 ['Event time and watermarks', '<code>assign_timestamps_and_watermarks</code> with a <code>TimestampAssigner</code>', '<code>pipeline.py</code>'],
 ['Key-based stateful deduplication with TTL', '<code>Dedup</code> (a <code>KeyedProcessFunction</code> with <code>ValueState</code>)', '<code>pipeline.py</code>'],
 ['Window aggregation', '<code>TumblingEventTimeWindows</code> + <code>ProcessWindowFunction</code>', '<code>pipeline.py</code>'],
 ['Late events', '<code>side_output_late_data</code> to a separate topic', '<code>pipeline.py</code>'],
 ['Checkpointing and restarts', '<code>enable_checkpointing</code>, <code>set_restart_strategy</code>', '<code>txn_job.py</code>'],
 ['Kafka sink with exactly-once', '<code>DeliveryGuarantee.EXACTLY_ONCE</code> + <code>set_transactional_id_prefix</code>', '<code>txn_job.py</code>'],
]


def kafka_section():
    pipeline_src = source('pipeline.py')
    job_src = source('txn_job.py')
    local_src, local_out = recorded('flink_kafka', 'processing_local.py')
    _, plan_out = recorded('flink_kafka', 'check_job_plan.py')
    q = sql_module()
    _, sql_out = recorded('flink_kafka', 'sql_local.py')
    blocks = [
     p('A complete PyFlink DataStream job on the <code>bank.txn.v1</code> topic: parse and validate JSON, send bad '
       'records to a dead-letter topic, deduplicate redelivered transactions, total each customer\'s transactions per '
       'minute of event time, route late records to their own topic, and write results back to Kafka exactly once. '
       'The processing lives in one module that runs both against Kafka and locally, so the logic below was actually '
       'executed.'),
     table(['Requirement', 'How', 'Where'], FEATURES),
     h3('The processing: pipeline.py'),
     code(pipeline_src, 'local-flink', 'python', 'pipeline.py (run by processing_local.py below)'),
     h3('Running it locally'),
     p('The local run feeds <code>pipeline.build()</code> the same ten sample events the PySpark examples use, released '
       'one per second by Flink\'s <code>datagen</code> connector so that the watermark advances between them, as it '
       'would with a live topic.'),
     code(local_src, 'local-flink', 'python', 'processing_local.py'),
     out(local_out),
     ul(['<strong>T3</strong> (cut off mid-record) and <strong>T4</strong> (no amount) go to the dead-letter output with a reason.',
         'The redelivered <strong>T1</strong> is dropped by the keyed deduplication state, so C-101\'s first minute is 250, not 500.',
         '<strong>T8</strong> (event time 10:00:20) arrives after T7 (10:02:30) has moved the watermark to 10:02:00, past the '
         'end of its window, so it goes to the late output instead of changing a result that was already emitted.']),
     note('Two PyFlink details found while testing: <code>on_timer</code> must be a generator even when it emits nothing, '
          'and a side-output tag declared with a row type could not be serialised after the type had been used, so the '
          'late-data tag here is untyped (records travel pickled).'),
     h3('The Kafka job: txn_job.py'),
     code(job_src, 'plan', 'python', 'txn_job.py'),
     out(plan_out, 'Execution plan built with flink-sql-connector-kafka-3.4.0-1.20.jar'),
     p('Each Kafka sink appears as a writer and a committer: with <code>EXACTLY_ONCE</code> the writer writes inside a '
       'Kafka transaction and the committer commits it when the checkpoint completes.'),
     h3('Starting offsets'),
     table(['Initializer', 'Starts at', 'Use for'], OFFSETS),
     note('On restore from a checkpoint or savepoint the source ignores these settings and resumes from the offsets in the '
          'snapshot: the Kafka source does not rely on committed offsets for fault tolerance. Committing offsets on '
          'checkpoint only makes consumer-group lag visible to Kafka tools.'),
     h3('Watermark strategies'),
     table(['Strategy', 'Behaviour', 'When'], WATERMARK_CHOICES),
     h3('Exactly-once into Kafka: what it requires'),
     ul(['Checkpointing must be enabled; transactions commit only when a checkpoint completes, so output appears with a '
         'delay of up to one checkpoint interval.',
         'A <code>transactional_id_prefix</code> unique to the job on that Kafka cluster.',
         'The producer\'s <code>transaction.timeout.ms</code> must not exceed the broker\'s '
         '<code>transaction.max.timeout.ms</code> (15 minutes by default) and must be longer than the longest expected '
         'gap between checkpoints plus restart time.',
         'Downstream consumers must read with <code>isolation.level=read_committed</code>, or they also see aborted records.']),
     h3('Restart strategies'),
     table(['Strategy', 'Python', 'Behaviour'],
           [['Fixed delay', '<code>RestartStrategies.fixed_delay_restart(3, 10_000)</code>', 'Up to 3 restarts, 10 seconds apart, then fail.'],
            ['Failure rate', '<code>RestartStrategies.failure_rate_restart(...)</code>', 'Fail when too many failures happen within a time window.'],
            ['Exponential delay', '<code>restart-strategy.type: exponential-delay</code>', 'The default when checkpointing is on; backs off between attempts.'],
            ['None', '<code>RestartStrategies.no_restart()</code>', 'Fail at once; useful in tests.']]),
     h3('The same pipeline in Flink SQL'),
     p('Flink SQL covers the source table, schema, event time, watermark, window and continuous <code>INSERT INTO</code> '
       'in a few statements. The source table, with its computed event-time column and watermark:'),
     code(sql(q.KAFKA_SOURCE), 'plan', 'sql', 'Kafka source table'),
     code(sql(q.MINUTE_TOTALS), 'plan', 'sql', '1-minute TUMBLE window (window table-valued function)'),
     code(sql(q.KAFKA_SINK), 'plan', 'sql', 'Kafka sink table, exactly-once'),
     code(sql(q.INSERTS['minute_totals_kafka']), 'plan', 'sql', 'continuous streaming INSERT'),
     p('Run against the same sample events (the source table read from a local JSON file; schema, event-time column and '
       'watermark unchanged):'),
     out(sql_out, 'Recorded output of sql_local.py'),
     ul(['<code>json.ignore-parse-errors</code> skips the cut-off T3 silently, and <code>WHERE transaction_amount &gt; 0</code> '
         'drops T4: unlike the DataStream job there is no dead-letter output, so count what you drop.',
         'The redelivered T1 is counted twice (C-101 shows 2 transactions and 500): SQL windows do not deduplicate. Flink '
         'SQL has a deduplication query pattern; the DataStream job above keeps it explicit.',
         'The late T8 is dropped: SQL window aggregations have no late-data side output.']),
     refs([('Kafka connector (DataStream, with Python)', KAFKA_DOCS),
           ('Kafka SQL connector', FD + '/connectors/table/kafka/'),
           ('Generating watermarks', FD + '/dev/datastream/event-time/generating_watermarks/'),
           ('Side outputs', FD + '/dev/datastream/side_output/'),
           ('Working with state (TTL)', FD + '/dev/datastream/fault-tolerance/state/'),
           ('Window table-valued functions', FD + '/dev/table/sql/queries/window-tvf/'),
           ('Deduplication in SQL', FD + '/dev/table/sql/queries/deduplication/'),
           ('Task failure recovery (restart strategies)', FD + '/ops/state/task_failure_recovery/')], FLINK_VERIFIED),
    ]
    return ('flink-kafka', 'PyFlink and Flink SQL with Kafka', blocks)
