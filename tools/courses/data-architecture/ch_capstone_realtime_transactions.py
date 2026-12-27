"""Chapter: Capstone 2, real-time financial transaction processing (Module 20).

Original explanations, examples and diagrams. Tested code: tools/course_code/realtime_tx (Python standard library).
Data is fictional; the processor is a teaching model of a stream engine, not a replacement for one.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'capstone-realtime-transactions',
    'title': 'Capstone 2: Real-Time Financial Transaction Processing',
    'description': 'Design a card transaction stream: event time, duplicates, watermarks, late corrections, velocity '
                   'alerts and exactly-once results.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only; design applies to Kafka with Flink or Spark Structured Streaming.',
    'lab_minutes': 45,
    'prerequisites': ['Capstone guide.', 'Streaming modules.'],
    'objectives': [
        'Write the brief, requirements and architecture for real-time card transaction processing.',
        'Show why at-least-once delivery needs deduplication by a business key.',
        'Choose allowed lateness by measuring accuracy against emit delay.',
        'Combine a short watermark with late corrections for fast and correct results.',
        'Prove that an idempotent sink gives exactly-once results after a crash and replay.',
    ],
    'why': '<p>Card payments need answers in seconds: is this card being tested by a fraudster, what is the spend by minute, is the authorisation system healthy? The data arrives the way real networks deliver it: out of order, sometimes minutes late, and sometimes twice. A design that ignores this is fast and wrong.</p>'
           '<p>The lab streams 6,198 deliveries of 6,018 unique transactions over an hour. Without deduplication, every one of the 60 one-minute windows is wrong and four false velocity alerts fire. With deduplication but no lateness, 320 late transactions are dropped. Waiting 150 seconds gets every window right but delays results by 152 seconds. A 10-second watermark with corrections for late arrivals gives all 60 windows correct at a 13-second delay. After a crash and replay, an append sink repeats 42 window results; an upsert sink matches the true total exactly.</p>',
    'roles': ['Streaming Data Engineer', 'Lead Data Engineer', 'Data Architect', 'Payments Platform Engineer'],
    'outcomes': ['A capstone submission with all eleven deliverables.', 'A tested event-time processor.', 'A latency and correctness design you can defend.'],
    'concepts': {
        'simple': ul(
            '<strong>Event time</strong>: when the payment happened, not when the system received it.',
            '<strong>At-least-once delivery</strong>: the network may deliver a message twice rather than lose it.',
            '<strong>Deduplication</strong>: dropping repeated messages using a unique business key such as the transaction id.',
            '<strong>Watermark</strong>: the stream\'s estimate that all events up to a time have arrived; windows close when it passes them.',
            '<strong>Idempotent sink</strong>: writing the same result twice leaves the same data, for example an upsert by window key.'),
        'intermediate': '''
<p><strong>The brief.</strong> A card issuer wants spend by minute and card-testing alerts within 15 seconds, with figures that agree with the end-of-day settlement file. Today the batch report arrives the next morning and the fraud team reacts to yesterday.</p>
<p><strong>Duplicates.</strong> 180 redeliveries inflated windows and created four false alerts, because repeated transactions pushed cards over the velocity limit. Deduplicate on the transaction id, with state kept for longer than the longest redelivery delay.</p>
<p><strong>Two errors can cancel.</strong> Without deduplication the absolute error (9,880) was lower than with it (13,086), because duplicates partly offset dropped late events. Measure both effects separately; a lower total error can hide two bugs.</p>''',
        'advanced': '''
<p><strong>The lateness trade-off.</strong> Allowed lateness of 0, 10, 60 and 150 seconds gave 1, 1, 15 and 60 correct windows, at emit delays of 3.3, 13.1, 64.0 and 152.2 seconds. The tail of slow deliveries (4% delayed 15 to 120 seconds) decides the curve.</p>
<p><strong>Corrections.</strong> Close windows after 10 seconds for a fast first answer, then send late transactions as updates to closed windows: 201 updates made all 60 windows correct at the 13-second delay. Downstream consumers must accept updates; dashboards and an upsert table do, an alert that has already been sent may need a follow-up.</p>
<p><strong>Velocity alerts.</strong> Four or more transactions by one card in a minute caught the three injected card-testing bursts and four natural ones. A real system adds amount patterns, merchant categories and models.</p>''',
        'architect': '''
<p><strong>Architecture.</strong> Payment gateways publish to a partitioned log keyed by card; a stream processor deduplicates, windows by event time, raises alerts and writes results to an upsert table and an alert topic; a nightly job reconciles stream totals with the settlement file.</p>
<p><strong>Exactly-once results.</strong> After a crash, the processor restores its checkpoint and replays from the saved offsets. Results emitted between the checkpoint and the crash are produced again. Append sinks duplicate them (42 rows in the lab); idempotent sinks or transactional writes keep results exact.</p>
<p><strong>Key decisions for the ADRs.</strong> Allowed lateness and corrections; deduplication key and state retention; sink semantics; partitioning key and hot-card handling.</p>''',
    },
    'diagrams': [
        {'id': 'pipeline', 'title': 'Transaction stream architecture',
         'caption': 'Dedupe, window by event time, correct late arrivals, write idempotently.',
         'svg': '''<svg viewBox="0 0 660 150" role="img" aria-labelledby="rt-t rt-d" class="dg">
<title id="rt-t">Real-time transaction architecture</title>
<desc id="rt-d">Gateways publish to a log partitioned by card. The processor deduplicates, windows by event time with a watermark, sends late events as corrections, raises velocity alerts and writes to an upsert table. A nightly job reconciles with the settlement file.</desc>
<rect class="dg-box" x="10" y="20" width="100" height="50"/><text class="dg-txt" x="20" y="50">gateways</text>
<rect class="dg-box" x="130" y="20" width="100" height="50"/><text class="dg-txt" x="140" y="50">log by card</text>
<rect class="dg-acc" x="250" y="20" width="160" height="50"/><text class="dg-txt" x="260" y="42">dedupe, window,</text><text class="dg-txt" x="260" y="60">corrections</text>
<rect class="dg-box" x="430" y="10" width="110" height="40"/><text class="dg-txt" x="440" y="35">upsert table</text>
<rect class="dg-box" x="430" y="60" width="110" height="40"/><text class="dg-txt" x="440" y="85">alerts</text>
<rect class="dg-box" x="560" y="10" width="90" height="40"/><text class="dg-txt" x="566" y="35">reconcile</text>
<rect class="dg-box" x="250" y="100" width="160" height="40"/><text class="dg-mut" x="260" y="125">checkpoint, offsets</text>
<line class="dg-line" x1="110" y1="45" x2="130" y2="45"/><line class="dg-line" x1="230" y1="45" x2="250" y2="45"/><line class="dg-line" x1="410" y1="35" x2="430" y2="30"/><line class="dg-line" x1="410" y1="55" x2="430" y2="80"/><line class="dg-line" x1="540" y1="30" x2="560" y2="30"/><line class="dg-line" x1="330" y1="70" x2="330" y2="100"/></svg>'''},
        {'id': 'tradeoff', 'title': 'Lateness versus delay',
         'caption': 'Correct windows out of 60 and emit delay, from the lab.',
         'svg': '''<svg viewBox="0 0 660 160" role="img" aria-labelledby="rl-t rl-d" class="dg">
<title id="rl-t">Allowed lateness trade-off</title>
<desc id="rl-d">Lateness 0 seconds: 1 of 60 correct, 3.3 seconds delay. 10 seconds: 1 correct, 13.1 seconds. 60 seconds: 15 correct, 64 seconds. 150 seconds: 60 correct, 152 seconds. 10 seconds with corrections: 60 correct, 13.1 seconds.</desc>
<rect class="dg-box" x="10" y="20" width="118" height="120"/><text class="dg-txt" x="18" y="44">0 s</text><text class="dg-mut" x="18" y="74">1/60</text><text class="dg-mut" x="18" y="100">3.3 s</text>
<rect class="dg-box" x="138" y="20" width="118" height="120"/><text class="dg-txt" x="146" y="44">10 s</text><text class="dg-mut" x="146" y="74">1/60</text><text class="dg-mut" x="146" y="100">13.1 s</text>
<rect class="dg-box" x="266" y="20" width="118" height="120"/><text class="dg-txt" x="274" y="44">60 s</text><text class="dg-mut" x="274" y="74">15/60</text><text class="dg-mut" x="274" y="100">64.0 s</text>
<rect class="dg-box" x="394" y="20" width="118" height="120"/><text class="dg-txt" x="402" y="44">150 s</text><text class="dg-mut" x="402" y="74">60/60</text><text class="dg-mut" x="402" y="100">152.2 s</text>
<rect class="dg-acc" x="522" y="20" width="128" height="120"/><text class="dg-txt" x="530" y="44">10 s + fix</text><text class="dg-mut" x="530" y="74">60/60</text><text class="dg-mut" x="530" y="100">13.1 s</text></svg>'''},
    ],
    'lab': {
        'goal': 'Process an out-of-order stream with duplicates, compare lateness settings, add late corrections, raise velocity alerts and test exactly-once results after a crash.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>stream.py</code> generates an hour of fictional card transactions with delays, a slow tail, three card-testing bursts and 3% redeliveries. The processor supports deduplication, allowed lateness, corrections, checkpoints and two sink types.</p>',
        'steps': [
            '<strong>Run</strong> <code>python stream_lab.py</code> and explain each row of the settings table.',
            '<strong>Change</strong> the redelivery rate to 10%. How many false alerts without deduplication?',
            '<strong>Set</strong> the slow tail to 5 minutes. Which setting still works?',
            '<strong>Move</strong> the checkpoint closer to the crash and count repeated rows.',
        ],
        'code': [
            tested('stream.py: event-time processor', 'realtime_tx/stream.py'),
            tested('stream_lab.py', 'realtime_tx/stream_lab.py', 'realtime_tx/stream_lab'),
            tested('test_stream.py', 'realtime_tx/test_stream.py'),
            snippet('Spark Structured Streaming equivalent (untested)', '''from pyspark.sql import functions as F

tx = (spark.readStream.format("kafka").option("subscribe", "card-tx").load()
      .select(F.from_json(F.col("value").cast("string"), schema).alias("t")).select("t.*")
      .withWatermark("event_time", "10 seconds")
      .dropDuplicatesWithinWatermark(["tx_id"]))

per_minute = tx.groupBy(F.window("event_time", "1 minute")).agg(F.sum("amount").alias("total"))

def upsert(batch_df, batch_id):
    batch_df.createOrReplaceTempView("updates")
    batch_df.sparkSession.sql("""
      MERGE INTO spend_by_minute t USING updates u ON t.window = u.window
      WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *""")

(per_minute.writeStream.outputMode("update").foreachBatch(upsert)
   .option("checkpointLocation", "/chk/spend").start())''', 'python', 'untested'),
        ],
        'verify': ul('6,198 deliveries, 6,018 unique, 180 redeliveries; 7 true alerts.', 'No dedupe: 0/60 correct, 11 alerts (4 false).', '10 s + corrections: 60/60 correct, 13.1 s delay, 201 updates.', 'Replay: append sink repeats 42 results; upsert matches 246,824.06.'),
        'extend': ul('Add a nightly reconciliation against a settlement file.', 'Partition by card and add a hot-card skew test.'),
    },
    'scenarios': [
        {'id': 'sc-false', 'title': 'False card-testing alerts', 'industry': 'Payments', 'kind': 'Correctness', 'context': 'Fraud analysts received alerts on ordinary cards.', 'architecture': 'Stream processor.', 'volume': '6,000 transactions an hour in the lab.',
         'problem': 'Redeliveries counted twice pushed cards over the velocity limit.', 'symptoms': ul('Four false alerts.', 'Spend totals too high.'), 'impact': 'Analyst time, blocked customers.',
         'investigation': ol('Count transaction ids per alert.', 'Find repeats.'), 'root_cause': 'No deduplication with at-least-once delivery.', 'mitigation': 'Suppress alerts on repeated ids.',
         'solution': 'Deduplicate on transaction id with state retention longer than redelivery delay.',
         'steps': ol('Dedupe.', 'Set state retention.', 'Replay a day.', 'Compare alerts.'),
         'code': snippet('Flink SQL dedupe (untested)', '''SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY tx_id ORDER BY proc_time ASC) AS rn
  FROM card_tx
) WHERE rn = 1;''', 'sql', 'untested'),
         'alternatives': ul('Producer idempotence only.'), 'tradeoffs': 'State size.', 'validation': '0 false alerts.', 'monitoring': 'Duplicate rate.',
         'interview': '"At-least-once delivery means duplicates are normal; dedupe on a business key."'},
        {'id': 'sc-late', 'title': 'Totals that never match settlement', 'industry': 'Payments', 'kind': 'Latency', 'context': 'Minute totals were lower than the settlement file.', 'architecture': 'Watermark 0 s.', 'volume': '320 dropped events an hour.',
         'problem': 'Late events were dropped after windows closed.', 'symptoms': ul('Totals low.', 'Mobile transactions missing.'), 'impact': 'Finance distrusts the dashboard.',
         'investigation': ol('Measure arrival delay distribution.', 'Compare settings.'), 'root_cause': 'Slow tail longer than lateness.', 'mitigation': 'Raise lateness.',
         'solution': '10-second watermark with corrections: correct and fast.',
         'steps': ol('Measure tail.', 'Add corrections.', 'Upsert sink.', 'Reconcile nightly.'),
         'code': snippet('Late-arrival metric (untested)', '''SELECT approx_percentile(arrival_ts - event_ts, array(0.5, 0.95, 0.99)) AS delay_pcts
FROM card_tx_raw WHERE arrival_ts >= now() - INTERVAL 1 DAY;''', 'sql', 'untested'),
         'alternatives': ul('150 s lateness.'), 'tradeoffs': 'Consumers must accept updates.', 'validation': '60/60 windows.', 'monitoring': 'Corrections per hour.',
         'interview': '"Fast first answer, corrected later, beats slow and right or fast and wrong."'},
        {'id': 'sc-crash', 'title': 'Doubled totals after a restart', 'industry': 'Payments', 'kind': 'Recovery', 'context': 'A node failure restarted the job.', 'architecture': 'Append sink.', 'volume': '42 repeated results.',
         'problem': 'Results between checkpoint and crash were written again.', 'symptoms': ul('Dashboard spikes after restart.'), 'impact': 'Wrong figures.',
         'investigation': ol('Compare rows by window.'), 'root_cause': 'Non-idempotent sink.', 'mitigation': 'Deduplicate in the dashboard query.',
         'solution': 'Upsert by window key (or transactional sink); results exact after replay.',
         'steps': ol('Change sink.', 'Crash test.', 'Verify totals.'),
         'code': snippet('Upsert in SQL (untested)', '''MERGE INTO spend_by_minute t
USING updates u ON t.window_start = u.window_start
WHEN MATCHED THEN UPDATE SET total = u.total
WHEN NOT MATCHED THEN INSERT (window_start, total) VALUES (u.window_start, u.total);''', 'sql', 'untested'),
         'alternatives': ul('Two-phase commit sink.'), 'tradeoffs': 'Merge cost.', 'validation': 'Upsert equals truth.', 'monitoring': 'Restart drills.',
         'interview': '"Exactly-once is a property of the whole path, including the sink."'},
    ],
    'questions': [
        Q(1, 'E', 'eventtime', 'Conceptual', 'Why window by event time, not arrival time?', 'Meaning.', 'Totals describe when payments happened; arrival order is network noise.', 'Foundations.', 'Arrival is simpler.', 'Processing-time windows.', 'Event time.'),
        Q(2, 'E', 'dedupe', 'Conceptual', 'Why deduplicate with at-least-once delivery?', 'Repeats.', 'Messages can arrive twice; repeats inflate totals and alerts.', 'Streaming.', 'Not needed.', 'Trusting delivery.', 'Dedupe.'),
        Q(3, 'E', 'watermark', 'Multiple choice', 'What does a watermark decide?', 'Closing.', 'When a window is considered complete and closes.', 'Streaming.', 'Throughput.', 'Ignoring late data.', 'Watermark.', '#lab',
          options=['When a window closes', 'How many partitions to use', 'Which key to dedupe on', 'Where to checkpoint'], answer=0),
        Q(4, 'E', 'idempotent', 'Conceptual', 'What is an idempotent sink?', 'Same result.', 'Writing the same result twice leaves the same data, for example upsert by key.', 'Sinks.', 'Append.', 'Duplicates on replay.', 'Upsert.'),
        Q(5, 'I', 'tradeoff', 'Scenario', 'Explain the lateness results in the lab.', 'Curve.', '0/10/60/150 s gave 1/1/15/60 correct windows at 3.3/13.1/64/152 s delay; the slow tail decides.', 'Trade-offs.', 'Always 0 s.', 'Guessing lateness.', 'Measure.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Close windows when the watermark passes them.', 'Watermark.', "watermark = self.max_event - self.lateness\nfor win in sorted(self.open):\n    if (win + 1) * WINDOW <= watermark:\n        self.final[win] = self.open.pop(win)\n        out.append((win, self.final[win], e['arrival'], False))\n        self.closed.add(win)", 'Streaming.', 'Close on arrival.', 'Never closing.', 'Code.', '#lab',
          output='   dedupe, 10 s + corrections         60/60           0.00             0          13.1    7 (0 false)'),
        Q(7, 'I', 'cancel', 'Scenario', 'Why was error lower without dedupe than with it at 0 s lateness?', 'Cancelling.', 'Duplicates partly offset dropped late events; measure each defect separately.', 'Testing.', 'Dedupe is wrong.', 'Trusting one metric.', 'Separate.', '#lab'),
        Q(8, 'I', 'alerts', 'Conceptual', 'What rule raised velocity alerts and what did it catch?', 'Rule.', 'Four or more transactions by one card in a minute; three injected bursts and four natural cases.', 'Fraud.', 'Amount only.', 'Counting duplicates.', 'Rule.'),
        Q(9, 'A', 'corrections', 'Scenario', 'Design late corrections. What must consumers handle?', 'Updates.', 'Closed windows receive updates; consumers must upsert; alerts may need follow-ups.', 'Design.', 'Ignore late.', 'Append-only consumers.', 'Upsert.', '#lab'),
        Q(10, 'A', 'crash', 'Scenario', 'After a restart, the dashboard doubles some minutes. Why?', 'Replay.', 'Results between checkpoint and crash were re-emitted to an append sink.', 'Recovery.', 'Kafka bug.', 'Non-idempotent sink.', 'Upsert.', '#lab'),
        Q(11, 'A', 'state', 'Configuration', 'How long must dedupe state be kept?', 'Retention.', 'Longer than the longest redelivery delay, with a TTL to bound state.', 'Operations.', 'Forever.', 'Unbounded state.', 'TTL.', '#concepts'),
        Q(12, 'A', 'partition', 'Architecture design', 'Choose the partition key and handle hot cards.', 'Key.', 'Card id keeps per-card order; detect hot keys and salt or isolate them.', 'Scaling.', 'Random.', 'Lost ordering.', 'Card.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the full platform from brief to dashboard.', 'End to end.', 'Gateways, log by card, dedupe, event-time windows with corrections, alerts, upsert sink, nightly reconciliation, monitoring and drills.', 'Synthesis.', 'Batch only.', 'No reconciliation.', 'Design.', '#concepts'),
        Q(14, 'X', 'slo', 'Architecture design', 'Define SLOs for the platform.', 'SLOs.', 'Alert latency p95 under 15 s; minute totals within 0.01% of settlement; recovery under 5 minutes with no duplicate results.', 'Operations.', 'Uptime only.', 'No correctness SLO.', 'SLOs.', '#scenarios'),
        Q(15, 'X', 'present', 'Open-ended', 'Present the capstone to the head of fraud.', 'Executive.', 'Answer first: alerts in 13 seconds, no false alerts from duplicates, totals agree with settlement; ask for alert follow-up policy.', 'Communication.', 'Technology tour.', 'No ask.', 'Pitch.', '#concepts'),
    ],
    'mistakes': [
        M('Processing-time windows', 'Simpler.', 'Wrong totals.', 'Event time.', 'Operational metrics.'),
        M('No deduplication', 'Trusting delivery.', 'Inflated totals, false alerts.', 'Dedupe on business key.', 'None.'),
        M('Lateness guessed', 'Default value.', 'Dropped events or slow results.', 'Measure the delay tail.', 'None.'),
        M('Append sink with replay', 'Simple.', 'Duplicates after restart.', 'Upsert or transactional sink.', 'Downstream dedupe.'),
        M('Unbounded dedupe state', 'Correctness.', 'Memory growth.', 'TTL beyond redelivery delay.', 'None.'),
        M('No reconciliation with settlement', 'Stream trusted.', 'Undetected drift.', 'Nightly reconcile.', 'None.')],
    'decision': {'intro': 'Key design choices for the capstone.', 'rows': [
        ('Duplicates', 'Dedupe on transaction id with TTL', 'At-least-once delivery.'),
        ('Late data', 'Short watermark plus corrections', 'Fast and correct.'),
        ('Sink', 'Upsert by window key', 'Exact after replay.'),
        ('Partitioning', 'By card, with hot-key handling', 'Per-card order.')]},
    'assessment': {
        'quiz': [
            Z('Redeliveries', 'How many redeliveries in the lab?', ['180', '6,018', '42', '201'], 'Duplicates.'),
            Z('False', 'False alerts without dedupe?', ['4', '0', '7', '11'], 'Inflated counts.'),
            Z('Corrections', 'Correct windows with 10 s + corrections?', ['60/60', '1/60', '15/60', '0/60'], 'Fast and right.'),
            Z('Delay', 'Emit delay at 150 s lateness?', ['152.2 s', '13.1 s', '64.0 s', '3.3 s'], 'Slow.'),
            Z('Replay', 'Results repeated by the append sink?', ['42', '0', '180', '201'], 'Replay.'),
            Z('Sink', 'Which sink matched the truth after replay?', ['Upsert', 'Append', 'Both', 'Neither'], 'Idempotent.')],
        'assignment': '<p>Submit the full capstone with the eleven deliverables. Use the lab as the processing core; add an architecture diagram, ADRs for lateness, deduplication and sink semantics, a security design for card data (tokenisation, access), a cost range, a restart runbook and a presentation for the head of fraud.</p>',
        'scoring': '<p>Use the capstone rubric (weights to 100, five gates). Quiz: 4 of 6 to pass.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Event time, not arrival.', 'Dedupe on business key.', 'Measure the delay tail.', 'Short watermark plus corrections.', 'Idempotent sinks.', 'Reconcile with settlement.'],
        'terms': [('Watermark', 'Completeness estimate.'), ('Allowed lateness', 'Wait before closing.'), ('Correction', 'Update to a closed window.'), ('Idempotent', 'Repeat-safe.'), ('Checkpoint', 'Saved state and offsets.')],
        'configs': [('WINDOW', 'stream.py', '60 s'), ('VELOCITY_LIMIT', 'stream.py', '4 per minute'), ('lateness', 'stream.py', 'Allowed lateness'), ('corrections', 'stream.py', 'Late updates')],
        'practices': ['Run crash drills.', 'Track duplicate and late rates.', 'Reconcile nightly.', 'Bound state with TTLs.'],
        'talking': ['Duplicates are normal; dedupe.', 'Fast first, corrected later.', 'Exactly-once includes the sink.']},
    'references': [
        {'title': 'Apache Flink: Timely stream processing', 'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/', 'version': 'stable', 'note': 'Event time and watermarks.'},
        {'title': 'Spark Structured Streaming programming guide', 'url': 'https://spark.apache.org/docs/latest/structured-streaming-programming-guide.html', 'version': 'latest', 'note': 'Watermarks, dedupe, foreachBatch.'},
        {'title': 'Apache Kafka: message delivery semantics', 'url': 'https://kafka.apache.org/documentation/#semantics', 'version': 'current', 'note': 'At-least-once and exactly-once.'},
        {'title': 'Tyler Akidau: Streaming 102', 'url': 'https://www.oreilly.com/radar/the-world-beyond-batch-streaming-102/', 'version': '2016', 'note': 'Watermarks and triggers.'}],
}
