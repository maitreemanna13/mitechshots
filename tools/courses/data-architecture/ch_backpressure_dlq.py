"""Chapter: Backpressure, dead letter queues and replay (Module 3, Real-Time Data Engineering and CDC).

Written from the Apache Flink, Apache Kafka, Kafka Connect and Spring for Apache Kafka documentation; explanations,
code, examples and diagrams are original. Lab code: tools/course_code/backpressure_dlq, run by
tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'backpressure-dlq-replay',
    'title': 'Backpressure, Dead Letter Queues and Replay',
    'description': 'Keep pipelines healthy under load and bad data: where backlogs should live, retry topics versus '
                   'blocking retries, per-key ordering, DLQs and safe replay.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Concepts apply to Kafka 3.x and 4.x consumers, Flink 1.20 and 2.x, and Spark 3.5. The lab is a '
                'deterministic simulation tested with Python 3.10.',
    'lab_minutes': 45,
    'prerequisites': [
        'Consumer groups and delivery semantics, and exactly-once processing and idempotency.',
    ],
    'objectives': [
        'Explain backpressure and why a backlog belongs in Kafka, not in consumer memory.',
        'Calculate catch-up time after a traffic peak.',
        'Compare blocking retries, retry topics and dead letter queues, including their effect on ordering.',
        'Keep per-key order with retries by parking keys.',
        'Replay from a DLQ or a topic range safely.',
    ],
    'why': '<p>Two things eventually happen to every streaming pipeline: traffic arrives faster than it can be '
           'processed, and a message arrives that cannot be processed at all. Handled badly, the first runs consumers '
           'out of memory and the second blocks a partition for hours or silently reorders a customer\'s events.</p>'
           '<p>The lab simulates both minute by minute, so you can see where the backlog sits, how long catch-up '
           'takes, and what each retry strategy does to latency and ordering.</p>',
    'roles': ['Streaming Engineer', 'Data Engineer', 'Site Reliability Engineer', 'Data Architect'],
    'outcomes': [
        'A tested simulation of backlogs and retry strategies.',
        'A catch-up time formula for capacity planning.',
        'A DLQ and replay runbook.',
    ],
    'concepts': {
        'simple': '''
<p><strong>Backpressure</strong> is a slow step telling the steps before it to slow down. Without it, a fast
producer overwhelms a slow consumer, which buffers data until it runs out of memory.</p>
<p>With Kafka in the middle, the right place for a backlog is the topic: it is durable, replicated and sized for it.
Consumers should take only what they can process; the rest waits as <strong>lag</strong>.</p>
<p>A message that fails processing can be retried. If it keeps failing (a <strong>poison message</strong>), it goes
to a <strong>dead letter queue (DLQ)</strong>: a separate topic where it waits for a fix, so it does not block the
messages behind it.</p>
<p><strong>Replay</strong> means processing messages again: from the DLQ after a fix, or from a range of the original
topic to repair a sink.</p>''',
        'intermediate': '''
<p><strong>Where the backlog goes.</strong> In the lab, traffic peaks at 1,500 per minute for 10 minutes against a
capacity of 1,000. A consumer that fetches everything holds 5,000 records in memory at the peak and Kafka lag stays
at 0. A consumer that keeps at most 2,000 in flight holds at most 1,000 in memory and leaves 4,000 as Kafka lag.
Both clear the backlog at the same minute (44): backpressure does not slow recovery, it only moves the backlog
somewhere safe.</p>
<p><strong>Catch-up time</strong> = backlog / (capacity - arrival rate). After the peak the backlog is 5,000 and
spare capacity is 200 per minute, so catch-up takes 25 minutes. With little spare capacity, catch-up after an outage
can take far longer than the outage; plan headroom accordingly.</p>
<p><strong>How engines apply backpressure.</strong> Flink uses credit-based flow control between tasks: a slow
operator stops granting credits, upstream buffers fill, and sources read more slowly, so lag grows in Kafka. Spark
Structured Streaming bounds each micro-batch with <code>maxOffsetsPerTrigger</code>. Plain Kafka consumers bound work
with <code>max.poll.records</code> and can <code>pause()</code> partitions while downstream is busy.</p>''',
        'advanced': '''
<p><strong>Retry strategies</strong> (lab: 20 messages over 4 keys; message 5 fails once, 13 twice, 9 always):</p>
<ul>
<li><strong>Blocking retries</strong> wait out each back-off in place: all 20 done at minute 54, order kept, but
everything behind a failing message waits. A poison message blocks its partition for the sum of all back-offs.</li>
<li><strong>Retry topics</strong> (for example <code>payments.retry-1</code> after 3 minutes,
<code>payments.retry-2</code> after 10, then <code>payments.dlq</code>): the main consumer moves on, finishing at
minute 29. But message 17 for key k1 is applied before message 13 for the same key: per-key order is broken.</li>
<li><strong>Retry topics with parking</strong>: while a key has a message in retry, later messages for that key are
parked behind it, and processed in order once it succeeds or reaches the DLQ. Finished at minute 39, with no order
violations. Only the affected key waits.</li>
</ul>
<p>Whether order matters depends on the processing: state updates for an account need it; independent enrichment of
each event does not. Decide per pipeline.</p>
<p><strong>Classify errors.</strong> Retry transient errors (timeouts, throttling, temporarily unavailable
dependencies). Send permanent errors (invalid data, schema mismatch, a bug) to the DLQ immediately: retrying them
only adds delay. Record the error class, the original topic, partition and offset, and the attempt count in headers
with each DLQ message.</p>''',
        'architect': '''
<p><strong>DLQ as a product.</strong> A DLQ without an owner is a slow data loss. Give each DLQ an owner, alerting on
arrivals, a dashboard of error classes, a retention long enough to fix and replay, and a documented replay
procedure.</p>
<p><strong>Safe replay needs idempotency.</strong> In the lab, the sink holds 19 of 20 messages after the run; the
fix plus DLQ replay adds the missing 1; a repair job replaying messages 0 to 11 adds nothing, because the sink is
keyed by message ID. Without an idempotent sink, every replay is a duplication risk. Replay to the original topic
only if consumers tolerate it; otherwise replay directly into the processing step.</p>
<p><strong>Capacity planning.</strong> Size consumers for the peak arrival rate plus catch-up capacity after an
outage of the length you must recover from. Express the requirement as "recover from a one-hour outage within two
hours", then compute the capacity it needs.</p>
<p><strong>Signals.</strong> Lag in time per partition, consumer busy time, backpressure metrics (Flink
<code>backPressuredTimeMsPerSecond</code>), DLQ arrival rate by error class, retry topic depth, and age of the oldest
parked message.</p>''',
    },
    'diagrams': [
        {
            'id': 'backlog',
            'title': 'Where the backlog lives',
            'caption': 'From the lab: the same 5,000-record backlog, held in memory or in Kafka. Both clear at minute '
                       '44.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="bl-t bl-d" class="dg">
<title id="bl-t">Backlog location</title>
<desc id="bl-d">Without backpressure: Kafka lag 0, 5,000 records in consumer memory at peak. With backpressure limited to 2,000 in flight: 4,000 records of Kafka lag and at most 1,000 in memory.</desc>
<g class="dg-txt"><text x="10" y="40">no backpressure</text><text x="10" y="110">backpressure</text></g>
<rect class="dg-warn" x="170" y="22" width="400" height="28" rx="3"/><text class="dg-txt" x="180" y="41">5,000 in consumer memory (risk of running out)</text>
<rect class="dg-acc" x="170" y="92" width="320" height="28" rx="3"/><rect class="dg-box" x="490" y="92" width="80" height="28" rx="3"/>
<text class="dg-txt" x="180" y="111">4,000 as Kafka lag (durable)</text><text class="dg-mut" x="495" y="111">1,000 mem</text>
<text class="dg-mut" x="10" y="155">catch-up = backlog / (capacity - arrivals) = 5,000 / 200 = 25 minutes</text>
</svg>''',
        },
        {
            'id': 'retry-topics',
            'title': 'Retry topics and a DLQ',
            'caption': 'Failures leave the main path; each retry topic waits longer; the DLQ holds what never '
                       'succeeds.',
            'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="rt-t rt-d" class="dg">
<title id="rt-t">Retry topic flow</title>
<desc id="rt-d">Main topic to processor. Failure goes to retry-1 with a 3-minute delay, then retry-2 with a 10-minute delay, then the dead letter queue. Successful processing writes to the sink.</desc>
<g class="dg-box"><rect x="10" y="30" width="110" height="44" rx="4"/><rect x="160" y="30" width="120" height="44" rx="4"/><rect x="160" y="110" width="120" height="44" rx="4"/><rect x="320" y="110" width="120" height="44" rx="4"/></g>
<rect class="dg-acc" x="320" y="30" width="120" height="44" rx="4"/><rect class="dg-warn" x="480" y="110" width="140" height="44" rx="4"/>
<g class="dg-txt"><text x="22" y="57">main topic</text><text x="172" y="57">processor</text><text x="332" y="57">sink</text><text x="172" y="130">retry-1</text><text x="332" y="130">retry-2</text><text x="492" y="137">DLQ</text></g>
<g class="dg-mut"><text x="172" y="146">after 3 min</text><text x="332" y="146">after 10 min</text></g>
<g class="dg-line"><line x1="120" y1="52" x2="160" y2="52"/><line x1="280" y1="52" x2="320" y2="52"/><line x1="220" y1="74" x2="220" y2="110"/><line x1="280" y1="132" x2="320" y2="132"/><line x1="440" y1="132" x2="480" y2="132"/></g>
</svg>''',
        },
        {
            'id': 'retry-results',
            'title': 'Three retry strategies',
            'caption': 'From the lab: time to finish all 20 messages and per-key order.',
            'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="rr-t rr-d" class="dg">
<title id="rr-t">Retry strategy results</title>
<desc id="rr-d">Blocking retries: finished at minute 54, order kept. Retry topics: minute 29, one order violation. Retry topics with parked keys: minute 39, order kept.</desc>
<g class="dg-mut"><text x="10" y="42">blocking</text><text x="10" y="87">retry topics</text><text x="10" y="132">retry + park key</text></g>
<rect class="dg-box" x="150" y="26" width="378" height="24" rx="3"/>
<rect class="dg-warn" x="150" y="71" width="203" height="24" rx="3"/>
<rect class="dg-acc" x="150" y="116" width="273" height="24" rx="3"/>
<g class="dg-txt"><text x="400" y="43">54 min, ordered</text><text x="363" y="88">29 min, 1 out of order</text><text x="433" y="133">39 min, ordered</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Simulate a traffic peak with and without backpressure, compare three retry strategies, and replay '
                'into an idempotent sink.',
        'setup': '<p>Python 3.9 or later. Deterministic: no clocks or randomness.</p>',
        'steps': [
            '<strong>Read <code>flow</code></strong> in <code>sim.py</code>: the only difference between the two runs '
            'is how much the consumer fetches.',
            '<strong>Read <code>retry_topics</code></strong>: find where a message is parked and where parked '
            'messages are released.',
            '<strong>Run</strong> <code>python bp_lab.py</code>.',
            '<strong>Explain</strong> why message 13 is overtaken without parking, and what parking costs.',
            '<strong>Run the tests</strong>: <code>python -m unittest test_sim.py</code>.',
        ],
        'code': [
            {'title': 'sim.py', 'lang': 'python', 'status': 'tested', 'file': 'backpressure_dlq/sim.py'},
            {'title': 'bp_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'backpressure_dlq/bp_lab.py',
             'output': 'backpressure_dlq/bp_lab'},
            {'title': 'test_sim.py', 'lang': 'python', 'status': 'tested', 'file': 'backpressure_dlq/test_sim.py'},
        ],
        'verify': '''<ul>
<li>No backpressure: 5,000 in memory, 0 lag. Backpressure: 4,000 lag, at most 1,000 in memory. Both clear at minute
44.</li>
<li>Catch-up after the peak: 25 minutes.</li>
<li>Blocking 54 minutes; retry topics 29 minutes with message 13 overtaken; parking 39 minutes in order.</li>
<li>Replay: DLQ adds 1 message; repair replay of 0 to 11 adds 0.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a second consumer to double capacity after minute 20 and find the new clearing minute.</li>
<li>Add a maximum parking time after which a parked key\'s messages go to the DLQ.</li>
<li>Route permanent errors straight to the DLQ and compare total delay.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-oom',
            'title': 'Consumers crashing during a sale',
            'industry': 'Retail',
            'kind': 'Incident',
            'context': 'An order enrichment service fetched records into an unbounded in-memory queue for worker '
                       'threads.',
            'architecture': 'Kafka consumer with async workers.',
            'volume': 'Illustrative: three times normal traffic during a sale.',
            'problem': 'Consumers ran out of memory and restarted repeatedly, making lag worse.',
            'symptoms': '<ul><li>Out-of-memory errors.</li><li>Rebalances on every restart.</li></ul>',
            'impact': 'Order confirmations delayed by hours.',
            'investigation': '<ol><li>Heap usage against queue length.</li></ol>',
            'root_cause': 'No backpressure between fetching and processing.',
            'mitigation': 'Reduce max.poll.records.',
            'solution': 'A bounded queue; pause partitions when it is full and resume when it drains, so the backlog '
                        'stays in Kafka.',
            'steps': '<ol><li>Bound the queue.</li><li>Pause and resume.</li><li>Load test.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Pause and resume (kafka client pattern)',
                     'src': '''while True:
    records = consumer.poll(timeout_ms=500)
    for tp, batch in records.items():
        for r in batch:
            work_queue.put(r)                 # bounded queue
    if work_queue.qsize() > HIGH_WATER:
        consumer.pause(*consumer.assignment())
    elif work_queue.qsize() < LOW_WATER:
        consumer.resume(*consumer.paused())'''},
            'alternatives': '<ul><li>Synchronous processing in the poll loop.</li></ul>',
            'tradeoffs': 'Lag visible instead of hidden.',
            'validation': 'Load test at peak rates.',
            'monitoring': 'Queue depth, lag in time.',
            'interview': '"The backlog belongs in Kafka; we bounded memory and paused fetching."',
        },
        {
            'id': 'sc-poison',
            'title': 'One bad message stops a partition',
            'industry': 'Telecoms',
            'kind': 'Incident',
            'context': 'A malformed usage record made the consumer throw on every attempt.',
            'architecture': 'Blocking retries with no limit.',
            'volume': 'Illustrative.',
            'problem': 'The partition stopped; lag grew for that partition only.',
            'symptoms': '<ul><li>Same offset in logs for hours.</li></ul>',
            'impact': 'Billing delay for one region.',
            'investigation': '<ol><li>Find the stuck offset.</li><li>Inspect the record.</li></ol>',
            'root_cause': 'No retry limit or DLQ.',
            'mitigation': 'Skip the offset manually.',
            'solution': 'Classify errors; permanent errors to the DLQ immediately; transient errors to retry topics '
                        'with a limit; alert on DLQ arrivals.',
            'steps': '<ol><li>Error classes.</li><li>Retry topics.</li><li>DLQ ownership.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'DLQ record headers',
                     'src': '''dlq.original.topic     = usage
dlq.original.partition = 7
dlq.original.offset    = 1834221
dlq.error.class        = SchemaMismatch
dlq.attempts           = 1'''},
            'alternatives': '<ul><li>Kafka Connect errors.tolerance with a DLQ for connector pipelines.</li></ul>',
            'tradeoffs': 'DLQ needs operations.',
            'validation': 'Inject a poison record in tests.',
            'monitoring': 'DLQ rate, oldest message age.',
            'interview': '"Poison messages go to a DLQ; the partition keeps moving."',
        },
        {
            'id': 'sc-replay',
            'title': 'Replaying a day after a bug fix',
            'industry': 'Banking',
            'kind': 'Operations',
            'context': 'A bug mis-categorised merchant transactions for a day.',
            'architecture': 'Kafka retained 7 days; sink keyed by transaction ID.',
            'volume': 'Illustrative: one day of transactions.',
            'problem': 'Recompute a day without double counting.',
            'symptoms': '<ul><li>Wrong categories.</li></ul>',
            'impact': 'Customer spending insights wrong.',
            'investigation': '<ol><li>Find first and last affected offsets per partition.</li></ol>',
            'root_cause': 'Code bug.',
            'mitigation': 'Hide affected insights.',
            'solution': 'Run a separate replay consumer group from the start offsets (by timestamp) to the end '
                        'offsets, writing through the same idempotent upsert.',
            'steps': '<ol><li>Find offsets by timestamp.</li><li>Run replay group.</li><li>Verify counts.</li></ol>',
            'code': {'lang': 'bash', 'status': 'illustrative', 'title': 'Set a replay group to a timestamp',
                     'src': '''kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group txn-replay \\
  --topic transactions --reset-offsets --to-datetime 2026-12-01T00:00:00.000 --execute'''},
            'alternatives': '<ul><li>Recompute from the lakehouse bronze table.</li></ul>',
            'tradeoffs': 'Extra load during replay.',
            'validation': 'Category counts match a batch recomputation.',
            'monitoring': 'Replay progress.',
            'interview': '"Replays are routine because the sink is idempotent."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['backpressure'], 'format': 'Conceptual',
         'q': 'What is backpressure?',
         'hint': 'Slow down upstream.', 'solution': 'A slower stage signalling faster stages to send less, so buffers '
                                                    'stay bounded.',
         'why': 'Prevents memory exhaustion.', 'alternatives': 'Dropping data (load shedding).',
         'mistakes': 'Unbounded queues.', 'interview': 'Flow control.', 'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['dlq'], 'format': 'Conceptual',
         'q': 'What belongs in a dead letter queue?',
         'hint': 'Cannot process.', 'solution': 'Messages that cannot be processed after allowed retries, or that fail '
                                                'with permanent errors, with context about the failure.',
         'why': 'Unblocks the main flow.', 'alternatives': 'Blocking.', 'mistakes': 'No context headers.',
         'interview': 'Failed messages with context.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['capacity'], 'format': 'Multiple choice',
         'q': 'Backlog 12,000; capacity 1,000/min; arrivals 800/min. Catch-up time?',
         'options': ['12 minutes', '15 minutes', '60 minutes', 'Never'], 'answer': 2,
         'hint': 'Spare capacity.', 'solution': '12,000 / 200 = 60 minutes.', 'why': 'Only spare capacity drains.',
         'alternatives': 'Add consumers.', 'mistakes': 'Dividing by capacity.', 'interview': 'Backlog / spare.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['lag'], 'format': 'Conceptual',
         'q': 'Why is Kafka lag a better place for a backlog than consumer memory?',
         'hint': 'Durability.', 'solution': 'The topic is durable and sized for retention; memory is limited and lost '
                                            'on crash.',
         'why': 'Safe buffering.', 'alternatives': 'None.', 'mistakes': 'Pulling everything.',
         'interview': 'Backlog in the log.', 'related': ['#diagrams']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['retries'], 'format': 'Scenario',
         'q': 'Why can retry topics break per-key ordering?',
         'hint': 'Later messages move on.', 'solution': 'A failed message waits in a retry topic while later messages '
                                                        'for the same key are processed from the main topic.',
         'why': 'Lab: 17 applied before 13.', 'alternatives': 'Park the key.', 'mistakes': 'Ignoring order needs.',
         'interview': 'Non-blocking retries reorder.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['errors'], 'format': 'Conceptual',
         'q': 'Which errors should be retried, and which sent straight to the DLQ?',
         'hint': 'Transient or permanent.', 'solution': 'Retry transient errors (timeouts, throttling); send permanent '
                                                        'ones (invalid data, schema mismatch, bugs) to the DLQ.',
         'why': 'Retries cannot fix permanent errors.', 'alternatives': 'One retry for unknown errors.',
         'mistakes': 'Retrying everything.', 'interview': 'Classify errors.', 'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['spark'], 'format': 'Configuration',
         'q': 'How do you bound how much a Spark Structured Streaming Kafka query takes per batch?',
         'hint': 'Source option.', 'solution': 'maxOffsetsPerTrigger on the Kafka source.',
         'why': 'Bounded batches after backlogs.', 'alternatives': 'Larger clusters.',
         'mistakes': 'Using spark.streaming.backpressure.enabled, which is for the legacy DStream API.',
         'interview': 'maxOffsetsPerTrigger.', 'related': ['real-time-cdc/structured-streaming']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using sim.py, when is the backlog cleared if capacity rises to 1,100?',
         'hint': 'flow().', 'solution': 'from sim import flow; print(flow([800]*10 + [1500]*10 + [800]*40, 1100)[1])',
         'output': '33', 'why': 'The backlog peaks at 4,000 and drains at 300 a minute: 14 more minutes after '
                                'minute 19.',
         'alternatives': 'Compute by formula.', 'mistakes': 'Ignoring the smaller backlog.',
         'interview': 'More headroom, faster recovery.', 'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['flink'], 'format': 'Conceptual',
         'q': 'How does backpressure reach the source in Flink?',
         'hint': 'Credits.', 'solution': 'Credit-based flow control: a slow task grants fewer credits, upstream output '
                                         'buffers fill, upstream tasks block, and sources read more slowly, so lag '
                                         'grows in Kafka.',
         'why': 'Bounded buffers end to end.', 'alternatives': 'Buffer debloating tunes buffer sizes.',
         'mistakes': 'Looking for backpressure only at the source.', 'interview': 'Credits propagate.',
         'related': ['real-time-cdc/flink-pyflink']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['parking'], 'format': 'Architecture design',
         'q': 'Design retries for account balance updates that must stay in order per account.',
         'hint': 'Park keys.', 'solution': 'Retry topics with key parking: while an account has a message in retry, '
                                           'later messages for it are parked and processed in order after it succeeds '
                                           'or reaches the DLQ; alert on parked age.',
         'why': 'Order per key, progress for other keys.', 'alternatives': 'Blocking retries (stalls partition).',
         'mistakes': 'Plain retry topics.', 'interview': 'Park the key, not the partition.', 'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['replay'], 'format': 'Debugging',
         'q': 'A replay of yesterday doubled some totals. What was missing?',
         'hint': 'Sink.', 'solution': 'An idempotent sink: writes were appends or increments rather than upserts by a '
                                      'deterministic ID.',
         'why': 'Replays repeat writes.', 'alternatives': 'Rebuild the affected period.',
         'mistakes': 'Replaying into additive sinks.', 'interview': 'Replay needs idempotency.',
         'related': ['real-time-cdc/exactly-once-idempotency']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['headers'], 'format': 'Configuration',
         'q': 'What context should each DLQ message carry?',
         'hint': 'Where from, why.', 'solution': 'Original topic, partition and offset, error class and message, '
                                                 'attempt count, timestamps, and the application version.',
         'why': 'Diagnosis and replay.', 'alternatives': 'Kafka Connect context headers.',
         'mistakes': 'Payload only.', 'interview': 'Enough to replay and debug.', 'related': ['#scenarios']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['capacity'], 'format': 'Architecture design',
         'q': 'Size consumers to recover from a one-hour outage within two hours at a steady 5,000 records per minute.',
         'hint': 'Backlog and spare.', 'solution': 'Backlog 300,000; draining in 120 minutes needs 2,500 spare per '
                                                  'minute, so capacity of at least 7,500 per minute (plus margin), '
                                                  'with partitions to allow that parallelism.',
         'why': 'Recovery time is a requirement.', 'alternatives': 'Autoscaling with partition headroom.',
         'mistakes': 'Sizing for steady state only.', 'interview': 'Capacity = arrivals + backlog / target.',
         'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['shedding'], 'format': 'Technology selection',
         'q': 'When is load shedding (dropping data) better than backpressure?',
         'hint': 'Freshness.', 'solution': 'When only the latest data matters (live telemetry dashboards) and stale '
                                           'data has no value; never for financial or audit data.',
         'why': 'Some data loses value quickly.', 'alternatives': 'Sampling.', 'mistakes': 'Shedding silently.',
         'interview': 'Shed only value-less stale data.', 'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['ops'], 'format': 'Open-ended',
         'q': 'Write the key points of a DLQ runbook.',
         'hint': 'Owner to replay.', 'solution': 'Owner and alerting; triage by error class; fix and deploy; replay '
                                                 'procedure into the idempotent path; verification by counts; '
                                                 'retention and deletion rules; post-incident review.',
         'why': 'DLQs rot without process.', 'alternatives': 'Automated replay for known transient classes.',
         'mistakes': 'No owner.', 'interview': 'A DLQ is a product.', 'related': ['#concepts']},
    ],
    'mistakes': [
        {'title': 'Unbounded in-memory queues', 'why': 'Out of memory under peaks.', 'detect': 'Heap growth with lag 0.',
         'instead': 'Bounded queues and pause.', 'caveat': 'None.'},
        {'title': 'Blocking retries without limits', 'why': 'Poison messages stall partitions.',
         'detect': 'Stuck offsets.', 'instead': 'Retry topics and a DLQ.', 'caveat': 'Short blocking retries are '
                                                                                     'fine for brief blips.'},
        {'title': 'Retry topics where order matters', 'why': 'Reordering.', 'detect': 'Out-of-order applies.',
         'instead': 'Park keys.', 'caveat': 'Not needed for independent events.'},
        {'title': 'Ownerless DLQs', 'why': 'Silent data loss.', 'detect': 'Growing DLQ.',
         'instead': 'Owner, alerts, runbook.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Handling load and failures.',
        'rows': [
            ('Traffic peaks', 'Bounded in-flight, backlog in Kafka', 'Safe buffering.'),
            ('Transient errors', 'Retry topics with back-off', 'Main flow continues.'),
            ('Permanent errors', 'DLQ immediately', 'No wasted retries.'),
            ('Per-key order needed', 'Park keys behind retries', 'Order kept.'),
            ('Repair after a bug', 'Replay into idempotent sink', 'No duplicates.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Backpressure moves the backlog to:', 'options': ['Kafka (lag)', 'Consumer memory', 'The sink',
                                                                    'Nowhere'],
             'answer': 0, 'explain': 'Durable buffer.', 'topic': 'Backpressure'},
            {'q': 'Catch-up time is backlog divided by:', 'options': ['Capacity minus arrivals', 'Capacity',
                                                                      'Arrivals', 'Partitions'],
             'answer': 0, 'explain': 'Spare capacity.', 'topic': 'Capacity'},
            {'q': 'Blocking retries:', 'options': ['Stall everything behind the failure', 'Reorder keys',
                                                   'Lose data', 'Speed up processing'],
             'answer': 0, 'explain': 'Head-of-line blocking.', 'topic': 'Retries'},
            {'q': 'Parking a key:', 'options': ['Keeps per-key order during retries', 'Drops messages',
                                                'Stops the partition', 'Speeds up retries'],
             'answer': 0, 'explain': 'Later messages wait.', 'topic': 'Ordering'},
            {'q': 'Safe replay requires:', 'options': ['An idempotent sink', 'A larger cluster', 'New topics',
                                                       'Stopping producers'],
             'answer': 0, 'explain': 'Repeats have no effect.', 'topic': 'Replay'},
            {'q': 'Permanent errors should:', 'options': ['Go to the DLQ immediately', 'Be retried forever',
                                                          'Be ignored', 'Stop the job'],
             'answer': 0, 'explain': 'Retries cannot fix them.', 'topic': 'Errors'},
        ],
        'assignment': '<p>Add a maximum parking time and immediate DLQ routing for permanent errors to the simulation, '
                      'with tests. Then write a DLQ runbook for one pipeline.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: code 3, tests 2, runbook 5. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Backlog belongs in Kafka.', 'Catch-up = backlog / spare capacity.',
                  'Blocking retries stall partitions.', 'Retry topics reorder keys.', 'Park keys to keep order.',
                  'Classify errors.', 'Replays need idempotent sinks.'],
        'terms': [('Backpressure', 'Flow control from slow to fast stages.'),
                  ('Poison message', 'A message that always fails.'), ('DLQ', 'Topic for failed messages.'),
                  ('Retry topic', 'Topic that delays reprocessing.'), ('Parking', 'Holding a key\'s later messages.')],
        'configs': [('max.poll.records', '500 (default)', 'Records per poll'),
                    ('maxOffsetsPerTrigger', 'unlimited', 'Spark records per batch'),
                    ('errors.deadletterqueue.topic.name', 'unset', 'Kafka Connect sink DLQ'),
                    ('taskmanager.network.memory.buffer-debloat.enabled', 'false (default)', 'Flink buffer '
                                                                                           'debloating'),
                    ('retention.ms (DLQ topic)', 'set per DLQ', 'Time to fix and replay')],
        'practices': ['Bound in-flight work.', 'Plan catch-up capacity.', 'Retry topics with limits.',
                      'Own every DLQ.'],
        'talking': ['Backpressure moves the backlog, it does not slow recovery.', 'Park the key, not the partition.',
                    'Replay is safe only with idempotent sinks.'],
    },
    'references': [
        {'title': 'Apache Flink documentation: Monitoring back pressure',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/ops/monitoring/back_pressure/',
         'version': 'stable', 'note': 'Backpressure and busy time metrics.'},
        {'title': 'Apache Kafka: KafkaConsumer pause and resume (Java API)',
         'url': 'https://kafka.apache.org/40/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html',
         'version': 'Kafka 4.0', 'note': 'Flow control in consumers.'},
        {'title': 'KIP-298: Error handling in Connect',
         'url': 'https://cwiki.apache.org/confluence/display/KAFKA/KIP-298%3A+Error+Handling+in+Connect',
         'version': 'Kafka 2.0 onwards', 'note': 'Dead letter queues in Kafka Connect.'},
        {'title': 'Spring for Apache Kafka: Non-blocking retries',
         'url': 'https://docs.spring.io/spring-kafka/reference/retrytopic.html', 'version': 'current',
         'note': 'A maintained implementation of retry topics and DLTs.'},
    ],
}
