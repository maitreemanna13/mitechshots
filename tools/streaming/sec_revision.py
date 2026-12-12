"""Learning map and quick revision notes (brief section 15)."""
from practice import *

# the 16 parts of the brief: name, level, what you can do afterwards, (read label, url), practice section ids with their page
MAP = [
 ('Kafka fundamentals', 'Beginner', 'Explain topics, partitions, offsets and groups', s(KAF, 'kafka-fundamentals'), [(KAF, 'kafka-fundamentals')]),
 ('Advanced Kafka', 'Advanced', 'Configure clients, guarantees, security and monitoring', s(KAF, 'kafka-internals'), [(KAF, 'kafka-advanced-practice'), (KAF, 'kafka-ops-practice')]),
 ('Kafka Connect and CDC', 'Intermediate', 'Move database changes with Debezium and schemas', s(KAF, 'kafka-connect'), [(KAF, 'kafka-connect-practice')]),
 ('Kafka with PySpark', 'Intermediate', 'Build streaming jobs with several targets', s(KAF, 'spark-kafka-setup'), [(KAF, 'spark-kafka-practice')]),
 ('Kafka with Flink', 'Advanced', 'Use state, windows and timers in PyFlink', s(PYF, 'flink-architecture'), [(PYF, 'flink-practice')]),
 ('Kinesis Data Streams', 'Beginner', 'Write and read streams safely with Python', s(KIN, 'kinesis-fundamentals'), [(KIN, 'kinesis-practice')]),
 ('Kinesis with PySpark', 'Intermediate', 'Read Kinesis on EMR, Glue and Databricks', s(KIN, 'spark-kinesis'), [(KIN, 'spark-kinesis-practice')]),
 ('Kinesis with Flink', 'Advanced', 'Run jobs on the managed Flink service', s(KIN, 'flink-kinesis'), [(KIN, 'flink-kinesis-practice')]),
 ('Amazon Data Firehose', 'Intermediate', 'Deliver data to S3, Redshift, OpenSearch and Iceberg', s(KIN, 'firehose-architecture'), [(KIN, 'firehose-practice')]),
 ('Architecture comparisons', 'Intermediate', 'Choose a technology and defend the choice', s(ARC, 'choose'), [('', 'compare-practice')]),
 ('End-to-end projects', 'Advanced', 'Design a complete pipeline with failure handling', s(ARC, 'project-bank'), [('', 'project-practice')]),
 ('Production troubleshooting', 'Advanced', 'Find the cause of an incident from its evidence', s(TRO, 'find-scenario'), [('', 'trouble-practice')]),
 ('Capacity planning', 'Advanced', 'Calculate size and cost from stated assumptions', s(ARC, 'capacity'), [('', 'capacity-practice'), (ARC, 'capacity-exercises')]),
 ('Interview questions', 'Architect', 'Give a short answer and support it', '#interview-kafka', []),
 ('Coding exercises', 'Intermediate', 'Write and test stream logic in Python', '#coding-practice', [('', 'coding-practice')]),
 ('Quick revision', 'Beginner', 'Refresh the main facts in ten minutes', '#quick-revision', []),
]

NOTES = [
 ('Kafka fundamentals', s(KAF, 'kafka-fundamentals'), ['A topic is a set of partitions. Order exists only inside a partition.', 'In one group, each partition has one consumer. More consumers than partitions stay idle.',
   'Reading does not delete. Retention or compaction does.', 'A committed offset is the next record to read.']),
 ('Producer and consumer', s(KAF, 'kafka-producer'), ['<code>acks=all</code> needs <code>min.insync.replicas=2</code> to mean something.', 'Idempotence stops duplicates from client retries, not from the application.',
   'Commit after the work is stored.', 'Poll timeout: work is too slow. Session timeout: the process is dead or frozen.']),
 ('Connect, CDC and schemas', s(KAF, 'kafka-cdc'), ['Debezium reads the database log. A stopped connector makes PostgreSQL keep its WAL.', 'Apply a change only if its LSN is newer.', 'BACKWARD: upgrade consumers first. New fields need a default.',
   'Rename = add, fill both, move readers, remove.']),
 ('Spark Structured Streaming', s(KAF, 'spark-kafka-processing'), ['The checkpoint holds offsets and state. One checkpoint per query.', '<code>foreachBatch</code> can run again with the same batch id, so make each write idempotent.',
   'Without a watermark, state grows for ever.', 'The number of state partitions is fixed at the first start.']),
 ('Apache Flink', s(PYF, 'flink-architecture'), ['The watermark is the minimum over all inputs. Set idleness for silent partitions.', 'Give every stateful operator a uid.', 'A checkpoint is for failures, a savepoint is for your changes.',
   'First operator that is busy but not backpressured = bottleneck.']),
 ('Kinesis Data Streams', s(KIN, 'kinesis-fundamentals'), ['One shard: 1 MB/s or 1,000 records/s in, 2 MB/s out.', '<code>PutRecords</code> can fail partly with HTTP 200. Retry only the failed records.',
   'Retention is 24 hours by default. Alarm on iterator age.', 'One key is limited to one shard, also in on-demand mode.']),
 ('Amazon Data Firehose', s(KIN, 'firehose-architecture'), ['It writes when the buffer size or the interval is reached.', 'No readers, no replay, one destination per stream.', 'Most sources are billed in 5 KB steps per record.',
   'A Lambda transformation must return every record id.']),
 ('Delivery guarantees', s(ARC, 'transactions-vs-idempotency'), ['Kafka transactions cover Kafka to Kafka only.', 'A checkpoint repeats work correctly. The sink must accept the repetition.', 'Best general pattern: at least once, plus a key and a version in the sink.',
   'E-mails and payments need a stored record of what was sent.']),
 ('Architecture choices', s(ARC, 'choose'), ['Task: queue. Notification: topic with push. Business event to route: event bus. Fact to read again: log.', 'Firehose if nothing but delivery is needed.', 'Spark for tables and minutes, Flink for events and milliseconds. Many companies use both.',
   'State the assumptions next to each cost.']),
 ('Troubleshooting', s(TRO, 'find-scenario'), ['Protect the data first: how long does the source keep it?', 'Lag on all partitions: capacity. On one: hot key or bad record.', 'Same offset twice: consumer. Two offsets: producer.', 'Reconcile before you close the incident.']),
 ('Capacity planning', s(ARC, 'capacity-formulas'), ['Design rate = average &times; peak factor &times; headroom.', '1 MB/s is about 86 GB a day.', 'Partitions = design rate &divide; rate of one consumer.', 'Catch-up time = outage &times; average &divide; (capacity &minus; average).']),
]

NUMBERS = [
 ['Kafka <code>max.poll.interval.ms</code>', '5 minutes', 'Longer processing between polls removes the consumer from the group'],
 ['Kafka <code>delivery.timeout.ms</code>', '2 minutes', 'The client retries a record for this long'],
 ['Kafka <code>transaction.max.timeout.ms</code> (broker)', '15 minutes', 'Upper limit for a producer\'s transaction timeout'],
 ['Kafka topic retention', '7 days', 'Broker default <code>log.retention.hours=168</code>'],
 ['Kinesis <code>PutRecords</code>', '500 records', 'Per call; each record can fail alone'],
 ['Kinesis retention', '24 hours to 365 days', 'Default 24 hours'],
 ['Kinesis reads per shard', '5 calls/s and 2 MB/s', 'Shared by all polling consumers'],
 ['Firehose <code>PutRecordBatch</code>', '500 records or 4 MiB', 'Per call'],
 ['Firehose dynamic partitioning', '500 active partitions', 'Default; can be raised'],
 ['Firehose, S3 not reachable', '24 hours', 'Direct PUT data is lost after that'],
 ['Managed Flink', '1 KPU = 1 vCPU, 4 GB', '64 KPUs per application by default'],
 ['Spark <code>minBatchesToRetain</code>', '100 batches', 'How far back the checkpoint can go'],
]


def revision_section():
    cards = ''.join(f'<div style="background: #fffdf9; border: 1px solid {BORDER}; border-radius: 16px; padding: 16px 20px;"><strong style="color: {RUST_DARK}; font-size: 16px;"><a href="{url}">{title}</a></strong>'
                    f'<ul style="font-size: 15px; line-height: 1.65; padding-left: 20px; margin: 8px 0 0;">' + ''.join(f'<li>{x}</li>' for x in facts) + '</ul></div>' for title, url, facts in NOTES)
    return ('quick-revision', 'Quick Revision', [
        p('The facts that questions come back to. If a line surprises you, follow the title of its card.'),
        f'<div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 300px), 1fr)); gap: 14px;">{cards}</div>',
        h3('Numbers worth knowing'), table(['Setting or limit', 'Value', 'Meaning'], NUMBERS),
        note('These are defaults and standard quotas. Quotas differ by Region and can be raised, and defaults change between versions.'),
        refs([('Kafka configuration', 'https://kafka.apache.org/documentation/#configuration'), ('Kinesis quotas', 'https://docs.aws.amazon.com/streams/latest/dev/service-sizes-and-limits.html'),
              ('Firehose quotas', 'https://docs.aws.amazon.com/firehose/latest/dev/limits.html'), ('Managed Flink quotas', 'https://docs.aws.amazon.com/managed-flink/latest/java/limits.html'),
              ('Structured Streaming guide', 'https://spark.apache.org/docs/latest/streaming/index.html')], V)])


def map_section(counts):
    """counts: {section id: number of questions}, read from the built pages and this page's sections."""
    rows = []
    for i, (name, lvl, goal, url, practice) in enumerate(MAP, 1):
        links = '<br>'.join(f'<a href="{page}#{sid}">{counts[sid]} questions</a>' for page, sid in practice)
        if name == 'Interview questions':
            links = f'{KINDS["interview"]} on this page'
        if name == 'Coding exercises':
            links = f'<a href="#coding-practice">{counts["coding-practice"]} exercises</a>'
        rows.append([f'{i}.&nbsp;<a href="{url}">{name}</a>', f'<span style="white-space: nowrap;">{level(lvl)}</span>', goal, links or '&ndash;'])
    total = sum(counts[sid] for *_, pr in MAP for _, sid in pr)
    return ('learning-map', 'Learning Map: 16 Parts', [
        p(f'The streaming reference has six pages. This map shows the order in which they build on each other, with {total} practice questions and exercises, and {KINDS["interview"]} interview questions.'),
        table(['Part', 'Level', 'Afterwards you can', 'Practice'], rows),
        callout('How to use this page', ul([
            '<strong>New to streaming:</strong> read parts 1, 4 and 6 in order, and answer the beginner questions after each.',
            '<strong>Interview next week:</strong> start with the <a href="#quick-revision">quick revision</a>, then the role below that is closest to the job, then <a href="#trouble-practice">troubleshooting</a>.',
            '<strong>Working as an architect:</strong> begin with parts 10 to 13, and use the questions as a check of your own designs.']), 'key'),
        note('The level shows where a part starts. Each question set goes from beginner to architect.')])
