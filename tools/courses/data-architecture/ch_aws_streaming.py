"""Chapter: AWS streaming and orchestration: Kinesis, Firehose, MSK, Step Functions and MWAA (Module 11).

Original explanations, examples and diagrams. Tested code: tools/course_code/aws_streaming (boto3 against moto for
Kinesis and DynamoDB; Step Functions semantics modelled in Python). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'aws-streaming-orchestration',
    'title': 'AWS Streaming and Orchestration: Kinesis, Firehose, MSK, DMS, Step Functions and MWAA',
    'description': 'Sizing Kinesis shards, avoiding hot keys, checkpointing consumers safely, and choosing '
                   'Step Functions, MWAA or EventBridge for pipelines.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10, boto3 1.34, moto 5.2.7. Service limits checked against AWS documentation on 2026-12-16.',
    'lab_minutes': 50,
    'prerequisites': ['AWS storage and processing (this module).', 'Streaming delivery guarantees (Module 6).'],
    'objectives': [
        'Size a Kinesis data stream from write rate, record size and consumers.',
        'Show how one hot partition key overloads a shard even when the total fits.',
        'Build a consumer that checkpoints, survives a crash, and writes idempotently.',
        'Explain Retry, Catch and Choice in Step Functions and pick backoff values.',
        'Choose between Kinesis, Firehose, MSK, SQS and EventBridge, and between Step Functions, MWAA and schedules.',
    ],
    'why': '<p>Calder Mutual streams claim status events to update a live claims dashboard. After a deployment, a consumer crashed between processing records and saving its checkpoint. On restart it re-read the last batch, and the dashboard counted some claims twice. Separately, a bulk import put all its events on one partition key, and one shard throttled while the other three sat half idle.</p>'
           '<p>The lab reproduces both with boto3 against moto. A crash after 250 records replays 50 events: an append sink ends with 1,650 rows for 1,600 events, while a sink that applies only newer versions per claim stays exact. A bulk key carrying 30% of events pushes one shard of four to 46% of the traffic, 1,395 records a second when the stream runs at 3,000 (the limit is 1,000).</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Platform Engineer'],
    'outcomes': ['A shard sizing method.', 'A safe consumer pattern.', 'An orchestrator choice.'],
    'concepts': {
        'simple': ul(
            '<strong>Kinesis Data Streams</strong>: an ordered, replayable log split into shards; you read it with your own consumers.',
            '<strong>Amazon Data Firehose</strong>: delivers a stream to S3, Redshift, OpenSearch and others, buffering and converting on the way; no consumer code.',
            '<strong>Amazon MSK</strong>: managed Apache Kafka, for teams that need Kafka\'s APIs and ecosystem.',
            '<strong>Step Functions</strong>: runs workflows as state machines with retries, branches and error handling.',
            '<strong>MWAA</strong>: managed Apache Airflow for scheduled pipelines written as Python DAGs.'),
        'intermediate': '''
<p><strong>Shards set throughput.</strong> Each shard accepts up to 1 MB/s or 1,000 records/s of writes, and serves 2 MB/s of reads shared by all classic consumers. Enhanced fan-out gives each registered consumer its own 2 MB/s per shard. The lab sizes 3,000 one-KB events a second: 5 shards for one consumer at 70% headroom, 7 for three shared consumers, back to 5 with fan-out. On-demand mode scales shards for you at a higher unit price; it suits unknown or spiky traffic.</p>
<p><strong>Partition keys place records.</strong> Kinesis hashes the key (MD5) into a shard\'s range. Order is kept per shard, so events for one claim stay in order if they share a key. A key that carries much of the traffic creates a hot shard; resharding does not split a single key.</p>
<p><strong>Retention.</strong> Records are kept 24 hours by default, extendable up to 365 days at extra cost; consumers can replay within that window.</p>''',
        'advanced': '''
<p><strong>Checkpoints give at-least-once delivery.</strong> A consumer records the last processed sequence number per shard (the Kinesis Client Library keeps these leases in DynamoDB; the lab does the same with a small table). If it crashes after processing but before checkpointing, it re-reads from the last checkpoint: 50 records in the lab. Make the sink idempotent: upsert by key with a version, or deduplicate by event id. The lab\'s state sink ignored the 50 replayed events and ended with all 400 claims correct.</p>
<p><strong>Ordering caveat.</strong> AWS documents that PutRecords does not guarantee order within one request. Where order matters, carry a version or event time and let the sink keep the newest, as the lab does, rather than trusting arrival order.</p>
<p><strong>Step Functions.</strong> Workflows are written in Amazon States Language. A Retry lists errors, an interval, a backoff rate and a maximum count; the lab\'s ingest waits 10 s then 20 s and succeeds on its third call, and with four throttles it exhausts three retries and a Catch routes to a Notify task. Standard workflows run up to a year with exactly-once workflow steps; Express workflows run up to five minutes at high rates with at-least-once semantics.</p>''',
        'architect': '''
<p><strong>Choose the transport by consumer needs.</strong> Firehose when the goal is files in S3 or loads into a warehouse; Kinesis Data Streams for several custom consumers with replay; MSK when Kafka compatibility, Connect or Streams matter; SQS for work queues where each message is handled once and deleted; EventBridge for routing business events between services by rules.</p>
<p><strong>Database changes with DMS.</strong> AWS Database Migration Service runs a full load and then ongoing change data capture from sources such as Aurora, RDS, Oracle and SQL Server, reading the database logs, into targets including S3, Kinesis and Redshift. It suits getting operational tables into the lake without loading the primary. Plan for its limits: large objects and some data types need settings, schema changes need care, and a task restart can replay changes, so downstream merges must be idempotent, as in this chapter\'s lab.</p>
<p><strong>Choose the orchestrator by workflow shape.</strong> Step Functions for event-driven workflows across AWS services with explicit error paths and pay per transition; MWAA for many scheduled, dependency-heavy batch DAGs that teams write in Python (an always-on environment cost); EventBridge Scheduler for a simple timed trigger. Many platforms use both: Airflow for the data DAGs, Step Functions inside services.</p>
<p><strong>Design for replays.</strong> Every stream consumer and every retried task should be safe to run twice. Put idempotency in the sink, not in hope.</p>
<p><strong>Watch the lag.</strong> Alarm on iterator age (how far consumers are behind), throttled writes, and failed workflow executions.</p>''',
    },
    'diagrams': [
        {'id': 'hot', 'title': 'A bulk key makes one shard hot',
         'caption': 'From the lab: 1,600 events on a 4-shard stream; rates scaled to 3,000 events a second.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="hk-t hk-d" class="dg">
<title id="hk-t">Records per shard</title>
<desc id="hk-d">With claim id keys the four shards receive 404, 392, 396 and 408 records. With 30 percent of events on one bulk key they receive 272, 284, 744 and 300; the hot shard would take 1,395 records per second at 3,000 events per second, over the 1,000 limit.</desc>
<g class="dg-mut"><text x="10" y="20">claim_id keys</text><text x="330" y="20">30% on one bulk key</text></g>
<line class="dg-line" x1="10" y1="97" x2="630" y2="97" stroke-dasharray="4 3"/><text class="dg-mut" x="590" y="91">limit</text>
<rect class="dg-box" x="20" y="117" width="50" height="63"/><rect class="dg-box" x="85" y="119" width="50" height="61"/><rect class="dg-box" x="150" y="118" width="50" height="62"/><rect class="dg-box" x="215" y="116" width="50" height="64"/>
<rect class="dg-box" x="340" y="137" width="50" height="43"/><rect class="dg-box" x="405" y="135" width="50" height="45"/><rect class="dg-warn" x="470" y="64" width="50" height="116"/><rect class="dg-box" x="535" y="133" width="50" height="47"/>
<g class="dg-txt"><text x="28" y="110">404</text><text x="93" y="112">392</text><text x="158" y="111">396</text><text x="223" y="109">408</text>
<text x="348" y="130">272</text><text x="413" y="128">284</text><text x="478" y="58">744</text><text x="543" y="126">300</text></g>
<text class="dg-mut" x="470" y="196">1,395 records/s</text></svg>'''},
        {'id': 'replay', 'title': 'Crash between processing and checkpoint',
         'caption': 'From the lab: checkpoint after each batch of 100; crash at record 250.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="rp-t rp-d" class="dg">
<title id="rp-t">Replay after a crash</title>
<desc id="rp-d">Records 1 to 200 are processed and checkpointed. Records 201 to 250 are processed but not checkpointed when the consumer crashes. On restart it reads from 201 again, so 50 records are processed twice. An append sink holds 1,650 rows; a versioned state sink ignores the 50 repeats.</desc>
<rect class="dg-acc" x="20" y="30" width="320" height="34" rx="4"/><rect class="dg-warn" x="340" y="30" width="80" height="34" rx="4"/><rect class="dg-box" x="420" y="30" width="200" height="34" rx="4"/>
<g class="dg-txt"><text x="30" y="52">1–200 processed, checkpointed</text><text x="346" y="52">201–250</text><text x="430" y="52">not yet read</text></g>
<line class="dg-line" x1="340" y1="72" x2="340" y2="100"/><text class="dg-mut" x="20" y="92">crash after 250, checkpoint still at 200</text>
<rect class="dg-warn" x="340" y="104" width="80" height="30" rx="4"/><rect class="dg-box" x="420" y="104" width="200" height="30" rx="4"/>
<g class="dg-txt"><text x="346" y="124">201–250 again</text><text x="430" y="124">restart continues</text></g>
<text class="dg-mut" x="20" y="160">append sink 1,650 rows for 1,600 events · versioned sink exact, 50 ignored</text></svg>'''},
    ],
    'lab': {
        'goal': 'Size a stream, see a hot key, crash and restart a checkpointed consumer, and trace Step Functions retries.',
        'setup': '<p>Python 3.10 or later and <code>pip install "moto[kinesis,dynamodb]==5.2.7" boto3</code>. No AWS account is used. Step Functions semantics are modelled in <code>orchestrate.py</code> because moto stores state machines without running them faithfully.</p>',
        'steps': [
            '<strong>Run</strong> <code>python streaming_lab.py</code>. Which part of the sizing (writes or reads) set the shard count in each case?',
            '<strong>Change</strong> the bulk key to <code>BULK-IMPORT-&lt;n % 8&gt;</code>. What happens to the hottest shard?',
            '<strong>Move</strong> the checkpoint to every 500 records. How many duplicates does the crash produce now?',
            '<strong>Explain</strong> why the state sink stays correct even if two events for one claim arrive out of order.',
            '<strong>Add</strong> a second Retry rule for <code>States.Timeout</code> with one attempt, and trace a run.',
            '<strong>Write</strong> a one-page choice for your team: transport and orchestrator, with reasons.',
        ],
        'code': [
            tested('stream.py: sizing, producer, consumer and sinks', 'aws_streaming/stream.py'),
            tested('orchestrate.py: States Language subset', 'aws_streaming/orchestrate.py'),
            tested('aws_local.py: boto3 against moto', 'aws_streaming/aws_local.py'),
            tested('streaming_lab.py', 'aws_streaming/streaming_lab.py', 'aws_streaming/streaming_lab'),
            tested('test_streaming.py', 'aws_streaming/test_streaming.py'),
        ],
        'verify': ul('5, 7, 5 and 5 shards in part 1.', 'Hottest shard 46% with the bulk key.', '1,650 appended rows; 400 claims exact in the state sink.', 'Retries after 10 s and 20 s; four throttles end in Notify.'),
        'extend': ul('Add enhanced fan-out consumers to the sizing for five consumers.', 'Write the same pipeline as an Airflow DAG and compare the error handling.'),
    },
    'scenarios': [
        {'id': 'sc-dup', 'title': 'Claims counted twice after a restart', 'industry': 'Insurance', 'kind': 'Delivery', 'context': 'A Kinesis consumer updated a dashboard counter per event.', 'architecture': 'Kinesis, Lambda-style consumer, counter table.', 'volume': '3,000 events a second.',
         'problem': 'Counts rose after each deployment.', 'symptoms': ul('Counters above source totals.'), 'impact': 'Wrong dashboard.',
         'investigation': ol('Matched excess to replayed batches.'), 'root_cause': 'Non-idempotent sink with at-least-once delivery.', 'mitigation': 'Recomputed counts from the lake.',
         'solution': 'Per-claim state upserted with a version; counts derived from state, not incremented per event.',
         'steps': ol('Find the replay window.', 'Make the sink idempotent.', 'Reconcile with the lake.'), 'code': snippet('Conditional upsert by version (illustrative)', '''table.put_item(Item=item,
    ConditionExpression="attribute_not_exists(claim_id) OR version < :v",
    ExpressionAttributeValues={":v": item["version"]})''', 'python'),
         'alternatives': ul('Deduplicate by event id with a TTL table.'), 'tradeoffs': 'An extra condition per write.', 'validation': 'Replay tests.', 'monitoring': 'Reconciliation against the lake.',
         'interview': '"At-least-once is the default; idempotent sinks make it exact."'},
        {'id': 'sc-hot', 'title': 'The bulk import that throttled one shard', 'industry': 'Insurance', 'kind': 'Partitioning', 'context': 'A migration wrote with a constant partition key.', 'architecture': 'Kinesis with 4 shards.', 'volume': '30% of traffic for hours.',
         'problem': 'Throttling while total capacity was free.', 'symptoms': ul('WriteProvisionedThroughputExceeded on one shard.'), 'impact': 'Delayed events for unrelated claims on that shard.',
         'investigation': ol('Per-shard incoming records metrics.'), 'root_cause': 'A single hot key.', 'mitigation': 'Paused the import.',
         'solution': 'Import keyed by claim id (or a key plus a suffix) and rate-limited.',
         'steps': ol('Enable shard-level metrics.', 'Fix the key.', 'Load-test.'), 'code': snippet('Key choice', '''good:  PartitionKey = claim_id           (order per claim kept)
bad:   PartitionKey = "BULK-IMPORT"      (one shard)''', 'text'),
         'alternatives': ul('A separate stream for bulk loads.'), 'tradeoffs': 'Order only per key.', 'validation': 'Per-shard balance.', 'monitoring': 'Shard-level metrics.',
         'interview': '"Resharding cannot split one key."'},
        {'id': 'sc-orch', 'title': 'Retries that hammered a throttled service', 'industry': 'Retail', 'kind': 'Orchestration', 'context': 'A workflow retried a throttled job immediately and indefinitely.', 'architecture': 'Custom scheduler scripts.', 'volume': 'Illustrative.',
         'problem': 'Throttling got worse; failures went unnoticed.', 'symptoms': ul('Bursts of identical calls.'), 'impact': 'Late data and noisy alerts.',
         'investigation': ol('Read the retry code.'), 'root_cause': 'No backoff, no limit, no error path.', 'mitigation': 'Manual pause.',
         'solution': 'Step Functions with Retry (interval, backoff rate, max attempts) and Catch to a notify step.',
         'steps': ol('Classify errors.', 'Set backoff.', 'Add error paths.'), 'code': snippet('Retry and Catch', '''"Retry": [{"ErrorEquals": ["Throttled"], "IntervalSeconds": 10,
           "BackoffRate": 2.0, "MaxAttempts": 3}],
"Catch": [{"ErrorEquals": ["States.ALL"], "Next": "Notify"}]''', 'json', 'untested'),
         'alternatives': ul('Airflow retries with exponential backoff.'), 'tradeoffs': 'Longer worst-case runs.', 'validation': 'Fault-injection runs.', 'monitoring': 'Failed executions.',
         'interview': '"Retries need backoff, a limit and somewhere to go."'},
    ],
    'questions': [
        Q(1, 'E', 'shard', 'Conceptual', 'What are the write limits of one Kinesis shard?', 'Two limits.', '1 MB/s or 1,000 records/s, whichever is reached first.', 'Size by both.', 'On-demand mode.', 'Sizing by bytes only.', '1 MB/s or 1,000 rec/s.'),
        Q(2, 'E', 'firehose', 'Multiple choice', 'Which service delivers a stream to S3 without consumer code?', 'Delivery.', 'Amazon Data Firehose.', 'Managed delivery.', 'A Lambda consumer.', 'Writing your own.', 'Firehose.', '#concepts',
          options=['Amazon Data Firehose', 'Amazon SQS', 'AWS Step Functions', 'Amazon MSK'], answer=0),
        Q(3, 'E', 'order', 'Conceptual', 'Where does Kinesis keep order?', 'Per shard.', 'Within a shard, so events with the same partition key stay in order.', 'Key choice.', 'Versions in events.', 'Expecting global order.', 'Per key, per shard.'),
        Q(4, 'E', 'sfn', 'Conceptual', 'What does a Catch do in Step Functions?', 'Error path.', 'Routes matching errors (after retries) to another state, such as a notify step.', 'Explicit failure handling.', 'Retry only.', 'Silent failures.', 'Error routing.'),
        Q(5, 'I', 'size', 'Scenario', 'Size a stream for 2,000 events/s of 2 KB with two shared consumers at 70% headroom.', 'Writes and reads.', 'Writes: 3.9 MB/s needs 3.9 shards (records need 2). Reads: 7.8 MB/s / 2 = 3.9. Max 3.9 / 0.7 = 5.6, so 6 shards.', 'Both limits.', 'Fan-out.', 'Forgetting consumers.', '6 shards.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a sink method that applies an event only if its version is newer.', 'Version check.', "def write(self, e):\n    cur = self.state.get(e['claim_id'])\n    if cur and cur['version'] >= e['version']:\n        self.ignored += 1\n        return\n    self.state[e['claim_id']] = {'version': e['version'], 'stage': e['stage']}", 'Replay-safe.', 'Event id dedup.', 'Appending blindly.', 'Keep the newest.', '#lab',
          output='Replays are ignored; final state matches the source.'),
        Q(7, 'I', 'crash', 'Scenario', 'A consumer checkpoints every 100 records and crashes after record 250. What happens on restart?', 'From checkpoint.', 'It resumes after record 200 and re-processes 201–250: 50 duplicates unless the sink is idempotent.', 'At-least-once.', 'Checkpoint per record (slower).', 'Assuming exactly once.', '50 replayed.', '#lab'),
        Q(8, 'I', 'hot', 'Scenario', 'Total traffic is half the stream\'s capacity, but writes throttle. Why?', 'Key skew.', 'A hot partition key overloads one shard; check per-shard metrics and fix the key.', 'Even keys.', 'Separate stream.', 'Adding shards blindly.', 'Hot shard.', '#lab'),
        Q(9, 'A', 'msk', 'Technology selection', 'When choose MSK over Kinesis?', 'Kafka needs.', 'When you need Kafka APIs, Connect, Streams or tooling, or are migrating Kafka workloads; accept more operational choices.', 'Ecosystem fit.', 'MSK Serverless.', 'Choosing by habit.', 'Kafka compatibility.', '#concepts'),
        Q(10, 'A', 'express', 'Scenario', 'Standard or Express workflow for 5,000 short validations a second?', 'Rate and duration.', 'Express: short, high-rate, at-least-once; make steps idempotent. Standard for long-running, exactly-once workflow steps.', 'Workflow type fit.', 'Lambda alone.', 'Standard at high rates.', 'Express.', '#concepts'),
        Q(11, 'A', 'mwaa', 'Scenario', 'Step Functions or MWAA for 300 nightly batch DAGs owned by many teams?', 'Workflow shape.', 'MWAA (Airflow): Python DAGs, scheduling, backfills and a shared UI suit many batch pipelines; Step Functions suits event-driven service workflows.', 'Team fit.', 'Both together.', 'One tool for every case.', 'MWAA.', '#concepts'),
        Q(12, 'A', 'lag', 'Scenario', 'What do you alarm on for a stream consumer?', 'Behind.', 'Iterator age (lag), throttled reads and writes, consumer errors, and checkpoint progress.', 'Freshness.', 'End-to-end latency probes.', 'Only errors.', 'Iterator age.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design claims event streaming for a live dashboard and the lake.', 'Two consumers.', 'Kinesis keyed by claim id; a consumer upserting versioned claim state; Firehose to S3 bronze; alarms on iterator age; replay from retention or the lake.', 'Exact and replayable.', 'MSK.', 'Counters per event.', 'Stream, state, Firehose.', '#lab'),
        Q(14, 'X', 'backoff', 'Open-ended', 'How do you choose retry intervals and limits?', 'Error types.', 'Retry only transient errors; exponential backoff from the service\'s recovery time; cap attempts so total wait fits the SLA; route the rest to a Catch.', 'SLA-bounded retries.', 'Jitter.', 'Infinite immediate retries.', 'Transient, bounded, backed off.', '#scenarios'),
        Q(15, 'X', 'choice', 'Open-ended', 'Compare Kinesis, SQS and EventBridge for passing events.', 'Consumer model.', 'Kinesis: ordered, replayable log with many readers; SQS: a queue where each message is processed and deleted; EventBridge: rule-based routing between services.', 'Fit by consumers.', 'SNS fan-out.', 'Using a queue for replay.', 'Log, queue, router.', '#concepts'),
    ],
    'mistakes': [
        M('Sizing by bytes only', 'Easy maths.', 'Record-count throttling.', 'Check both limits and consumers.', 'None.'),
        M('Constant partition keys', 'Simple.', 'Hot shard.', 'Key by entity.', 'Tiny streams.'),
        M('Counting per event', 'Quick dashboard.', 'Double counts on replay.', 'Versioned state.', 'Approximate metrics.'),
        M('Retries without backoff or limit', 'Default code.', 'Throttling storms.', 'Retry with backoff and Catch.', 'None.')],
    'decision': {'intro': 'Which AWS service for streaming or orchestration?', 'rows': [
        ('Stream to files or a warehouse', 'Firehose', 'No consumer code.'),
        ('Replayable stream with custom consumers', 'Kinesis Data Streams', 'Shards and retention.'),
        ('Kafka ecosystem', 'Amazon MSK', 'Kafka APIs.'),
        ('Database changes into the lake', 'AWS DMS (CDC)', 'Log-based, low source load.'),
        ('Service workflows with error paths', 'Step Functions', 'Retry and Catch.'),
        ('Many scheduled batch DAGs', 'MWAA', 'Airflow.')]},
    'assessment': {
        'quiz': [
            Z('Rec', 'Write record limit per shard?', ['1,000 records/s', '500 records/s', '5,000 records/s', 'None'], 'AWS limit.'),
            Z('Shards', 'Shards for 3,000 x 1 KB events/s, one consumer, 70% headroom?', ['5', '3', '7', '2'], 'From the lab.'),
            Z('Hot', 'Hottest shard share with the bulk key?', ['46%', '26%', '25%', '74%'], 'From the lab.'),
            Z('Dup', 'Duplicates in the append sink after the crash?', ['50', '0', '250', '100'], 'Records 201–250.'),
            Z('Wait', 'Retry waits with interval 10 and backoff 2?', ['10 s, 20 s, 40 s', '10 s each', '2 s, 4 s, 8 s', '20 s, 40 s, 80 s'], 'Interval times rate to the power n.'),
            Z('Express', 'Delivery semantics of Express workflows?', ['At-least-once', 'Exactly-once', 'At-most-once', 'None'], 'AWS documentation.')],
        'assignment': '<p>For one streaming source you know, size the stream (show writes and reads), choose partition keys and check skew with the lab, design an idempotent sink and prove it with a crash test in moto, and write the retry and error policy for its batch pipeline in States Language or Airflow.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: sizing 2, keys 2, sink and crash test 4, retry policy 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Shard: 1 MB/s or 1,000 records/s in; 2 MB/s out shared.', 'Fan-out gives each consumer its own 2 MB/s.', 'Order per shard; hot keys cannot be split.', 'Checkpoints give at-least-once; make sinks idempotent.', 'Retry with backoff and a limit; Catch the rest.', 'Step Functions for service workflows, MWAA for batch DAGs.'],
        'terms': [('Shard', 'A unit of stream throughput and order.'), ('Iterator age', 'How far a consumer lags.'), ('Enhanced fan-out', 'Dedicated read throughput per consumer.'), ('Checkpoint', 'The last processed position saved per shard.'), ('States Language', 'The JSON language for Step Functions.')],
        'configs': [('StreamModeDetails', 'Kinesis', 'Provisioned or on-demand'), ('RetentionPeriodHours', 'Kinesis', '24 to 8,760'), ('Retry / Catch', 'Step Functions', 'Error handling')],
        'practices': ['Key by entity.', 'Version events.', 'Alarm on iterator age.', 'Fault-inject retries.'],
        'talking': ['Resharding cannot split one key.', 'At-least-once plus idempotent sinks.', 'Retries need backoff, a limit and somewhere to go.']},
    'references': [
        {'title': 'Amazon Kinesis Data Streams: quotas and limits', 'url': 'https://docs.aws.amazon.com/streams/latest/dev/service-sizes-and-limits.html', 'version': 'current', 'note': 'Shard limits.'},
        {'title': 'Amazon Kinesis Data Streams: PutRecords', 'url': 'https://docs.aws.amazon.com/kinesis/latest/APIReference/API_PutRecords.html', 'version': 'current', 'note': 'Batch limits and ordering.'},
        {'title': 'Amazon Data Firehose developer guide', 'url': 'https://docs.aws.amazon.com/firehose/latest/dev/what-is-this-service.html', 'version': 'current', 'note': 'Delivery and buffering.'},
        {'title': 'Amazon MSK developer guide', 'url': 'https://docs.aws.amazon.com/msk/latest/developerguide/what-is-msk.html', 'version': 'current', 'note': 'Managed Kafka.'},
        {'title': 'AWS DMS: change data capture', 'url': 'https://docs.aws.amazon.com/dms/latest/userguide/CHAP_Task.CDC.html', 'version': 'current', 'note': 'Ongoing replication.'},
        {'title': 'AWS Step Functions: error handling', 'url': 'https://docs.aws.amazon.com/step-functions/latest/dg/concepts-error-handling.html', 'version': 'current', 'note': 'Retry and Catch.'},
        {'title': 'AWS Step Functions: Standard and Express workflows', 'url': 'https://docs.aws.amazon.com/step-functions/latest/dg/concepts-standard-vs-express.html', 'version': 'current', 'note': 'Semantics and durations.'},
        {'title': 'Amazon MWAA user guide', 'url': 'https://docs.aws.amazon.com/mwaa/latest/userguide/what-is-mwaa.html', 'version': 'current', 'note': 'Managed Airflow.'}],
}
