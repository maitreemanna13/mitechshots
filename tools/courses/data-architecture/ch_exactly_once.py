"""Chapter: Exactly-once processing and idempotency (Module 3, Real-Time Data Engineering and CDC).

Written from the Apache Kafka, Apache Flink, Apache Spark and Delta Lake documentation and Kafka Improvement
Proposals; explanations, code, examples and diagrams are original. Lab code: tools/course_code/exactly_once, run by
tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'exactly-once-idempotency',
    'title': 'Exactly-Once Processing and Idempotency',
    'description': 'What exactly-once really guarantees, proved by crashing a pipeline at every point: idempotent '
                   'sinks, offsets in the same transaction, and two-phase commit.',
    'level': 'E',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Kafka 3.x and 4.x transactions; Flink 1.20 and 2.x two-phase commit sinks; Spark 3.5 and Delta Lake '
                'idempotent writes. The lab is a pure-Python model tested with Python 3.10.',
    'lab_minutes': 45,
    'prerequisites': [
        'Consumer groups and delivery semantics, Spark Structured Streaming, and state, checkpoints and savepoints.',
    ],
    'objectives': [
        'State precisely what "exactly once" means end to end, and what it does not.',
        'Prove a pipeline\'s guarantee by crashing it after every durable action.',
        'Build idempotent sinks with deterministic IDs, and explain why generated IDs break them.',
        'Explain two-phase commit sinks and the role of the recovery commit.',
        'Choose a strategy for each kind of sink.',
    ],
    'why': '<p>Vendors say "exactly once"; engineers inherit duplicates. The phrase is only true for a whole pipeline '
           'when three things hold together: the source can be replayed from a recorded position, processing gives '
           'the same output for the same input, and the sink either ignores repeats or commits output and position '
           'atomically.</p>'
           '<p>Instead of arguing, the lab tests it: for each strategy it crashes the pipeline after every single '
           'durable action, restarts, and checks the output. Seven strategies, every crash point, one table.</p>',
    'roles': ['Streaming Engineer', 'Data Engineer', 'Data Architect', 'Lead Data Engineer'],
    'outcomes': [
        'A crash-everywhere test harness you can adapt to real pipelines.',
        'Idempotent and transactional sink patterns.',
        'A delivery-guarantee statement per pipeline hop.',
    ],
    'concepts': {
        'simple': '''
<p>After a failure, a pipeline restarts from its last recorded position and processes some records again. There is
no way to avoid processing twice; what you can control is whether the second processing has a visible effect.</p>
<ul>
<li><strong>At most once</strong>: may lose records, never duplicates.</li>
<li><strong>At least once</strong>: never loses, may duplicate.</li>
<li><strong>Exactly once</strong> (better: <strong>effectively once</strong>): every record's effect appears once in
the output, although it may have been processed more than once.</li>
</ul>
<p>Two ways to get there: make the write <strong>idempotent</strong> (writing the same thing twice leaves one
result), or make the output and the position commit <strong>atomically</strong> (both or neither).</p>''',
        'intermediate': '''
<p><strong>The lab's results</strong> (7 records, crash after every durable action, then restart):</p>
<ul>
<li><strong>commit-first</strong>: 14 crash points, 7 lose a record. A crash between commit and write skips it.</li>
<li><strong>write-first</strong>: 7 duplicate a record. A crash between write and commit writes it again.</li>
<li><strong>idempotent</strong> (upsert by an ID derived from the input): correct at all 14 points.</li>
<li><strong>random-id</strong> (upsert by an ID generated while processing): 7 duplicate. The replay generates a new
ID, so the sink sees a new row. Idempotency needs deterministic IDs.</li>
<li><strong>same-txn</strong> (row and offset in one database transaction): correct at all 7 points.</li>
<li><strong>two-phase</strong>: correct at all 19 points.</li>
<li><strong>two-phase without the recovery commit</strong>: 3 losses, one per batch.</li>
</ul>
<p><strong>Deterministic IDs</strong> come from the input: the source event ID, or a hash of the business key and
event time, or (topic, partition, offset) for Kafka sources. Never a UUID generated during processing, a wall-clock
timestamp, or a sequence from the sink.</p>''',
        'advanced': '''
<p><strong>Two-phase commit sinks.</strong> Flink's transactional sinks (for example the Kafka sink with
<code>DeliveryGuarantee.EXACTLY_ONCE</code>) work like the lab's two-phase strategy:</p>
<ol>
<li>Records are written into an open sink transaction: present, but invisible to <code>read_committed</code>
readers.</li>
<li>When a checkpoint starts, the sink <em>pre-commits</em>: flushes and prepares the transaction.</li>
<li>The checkpoint completes, recording the source offsets <em>and</em> the prepared transaction's ID.</li>
<li>When notified that the checkpoint completed, the sink commits the transaction; output becomes visible.</li>
<li>On recovery, the job restores the checkpoint, <em>commits the transaction it names</em> (it may already be
committed: commit must be idempotent), aborts any other open transactions, and resumes from the offsets.</li>
</ol>
<p>Step 5 is the subtle one. A crash after step 3 and before step 4 leaves a prepared transaction whose records the
checkpoint says are done. The lab's variant that aborts it instead loses three batches of output.</p>
<p><strong>Consequences.</strong> Output becomes visible only at checkpoint completion, so latency is at least the
checkpoint interval. A transaction that stays open longer than the broker's transaction timeout is aborted by Kafka;
if that happens before recovery commits it, data is lost. Set the producer's <code>transaction.timeout.ms</code>
above the longest expected checkpoint interval plus restart time, and no higher than the broker's
<code>transaction.max.timeout.ms</code> (15 minutes by default).</p>
<p><strong>Kafka Streams</strong> uses Kafka transactions internally
(<code>processing.guarantee=exactly_once_v2</code>), committing outputs, state changelogs and input offsets
together.</p>''',
        'architect': '''
<p><strong>A guarantee per hop.</strong> State the guarantee for each hop: producer to Kafka (idempotent producer),
Kafka to processor (replayable, checkpointed offsets), processor to sink (idempotent or transactional), sink to its
readers (read_committed, or readers that tolerate provisional data). The weakest hop sets the end-to-end
guarantee.</p>
<p><strong>Choose by sink.</strong></p>
<ul>
<li>Kafka: transactions (Flink Kafka sink exactly-once, Kafka Streams EOS), readers with read_committed.</li>
<li>Relational databases: offsets in the same transaction, or upserts by deterministic key.</li>
<li>Lakehouse tables: Delta and Iceberg streaming sinks record batch or checkpoint IDs; in Spark
<code>foreachBatch</code> use Delta's <code>txnAppId</code> and <code>txnVersion</code> options or a MERGE by key.</li>
<li>External APIs: idempotency keys if the API supports them; otherwise a deduplication store before the call, and an
explicit, accepted residual risk.</li>
</ul>
<p><strong>Side effects inside processing</strong> (calling an API, sending an email) are not covered by any engine's
exactly-once guarantee: they run again on replay. Move them to a sink with its own idempotency, or record them in
state before doing them.</p>
<p><strong>Test it.</strong> The crash-everywhere approach scales: wrap each durable action of a real pipeline (a
database commit, a produce, an offset commit) with a fault-injection hook in tests, and run the matrix in CI.</p>''',
    },
    'diagrams': [
        {
            'id': 'eo-table',
            'title': 'Crash after every action: results',
            'caption': 'From the lab. Only idempotent, same-transaction and two-phase strategies are correct at every '
                       'crash point.',
            'svg': '''<svg viewBox="0 0 640 260" role="img" aria-labelledby="eo-t eo-d" class="dg">
<title id="eo-t">Strategy results</title>
<desc id="eo-d">commit-first: 7 of 14 crash points lose a record. write-first: 7 of 14 duplicate. idempotent: 14 of 14 correct. random-id: 7 of 14 duplicate. same-txn: 7 of 7 correct. two-phase: 19 of 19 correct. two-phase without recovery commit: 3 of 19 lose records.</desc>
<g class="dg-mut"><text x="10" y="35">commit-first</text><text x="10" y="68">write-first</text><text x="10" y="101">idempotent</text><text x="10" y="134">random-id</text><text x="10" y="167">same-txn</text><text x="10" y="200">two-phase</text><text x="10" y="233">2PC, no recovery commit</text></g>
<g class="dg-acc"><rect x="180" y="20" width="175" height="22" rx="2"/><rect x="180" y="53" width="175" height="22" rx="2"/><rect x="180" y="86" width="350" height="22" rx="2"/>
<rect x="180" y="119" width="175" height="22" rx="2"/><rect x="180" y="152" width="350" height="22" rx="2"/><rect x="180" y="185" width="350" height="22" rx="2"/><rect x="180" y="218" width="295" height="22" rx="2"/></g>
<g class="dg-warn"><rect x="355" y="20" width="175" height="22" rx="2"/><rect x="355" y="53" width="175" height="22" rx="2"/><rect x="355" y="119" width="175" height="22" rx="2"/><rect x="475" y="218" width="55" height="22" rx="2"/></g>
<g class="dg-txt"><text x="540" y="36">7 lost</text><text x="540" y="69">7 dup</text><text x="540" y="102">all ok</text><text x="540" y="135">7 dup</text><text x="540" y="168">all ok</text><text x="540" y="201">all ok</text><text x="540" y="234">3 lost</text></g>
</svg>''',
        },
        {
            'id': 'two-phase',
            'title': 'Two-phase commit with checkpoints',
            'caption': 'The checkpoint records the prepared transaction; recovery must commit it.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="tp-t tp-d" class="dg">
<title id="tp-t">Two-phase commit sink</title>
<desc id="tp-d">Write records into an open transaction, invisible. Pre-commit when the checkpoint starts. Checkpoint completes with offsets and transaction ID. Commit makes records visible. A crash between checkpoint and commit is resolved on recovery by committing the transaction named in the checkpoint.</desc>
<g class="dg-box"><rect x="10" y="40" width="130" height="56" rx="4"/><rect x="160" y="40" width="130" height="56" rx="4"/></g>
<rect class="dg-warn" x="310" y="40" width="150" height="56" rx="4"/>
<rect class="dg-acc" x="480" y="40" width="150" height="56" rx="4"/>
<g class="dg-txt"><text x="20" y="64">1. write</text><text x="170" y="64">2. pre-commit</text><text x="320" y="64">3. checkpoint</text><text x="490" y="64">4. commit</text></g>
<g class="dg-mut"><text x="20" y="84">invisible</text><text x="170" y="84">flush, prepare</text><text x="320" y="84">offsets + txn ID</text><text x="490" y="84">now visible</text></g>
<g class="dg-line"><line x1="140" y1="68" x2="160" y2="68"/><line x1="290" y1="68" x2="310" y2="68"/><line x1="460" y1="68" x2="480" y2="68"/></g>
<text class="dg-txt" x="10" y="140">crash between 3 and 4: recovery commits the transaction named in the checkpoint</text>
<text class="dg-mut" x="10" y="165">skip that step and the batch is lost; leave it open too long and Kafka aborts it</text>
</svg>''',
        },
        {
            'id': 'three-legs',
            'title': 'The three legs of exactly-once',
            'caption': 'Remove any one and the guarantee is gone.',
            'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="tl-t tl-d" class="dg">
<title id="tl-t">Requirements for exactly-once</title>
<desc id="tl-d">A replayable source with recorded positions, deterministic processing or deterministic IDs, and an idempotent or transactional sink.</desc>
<g class="dg-acc"><rect x="10" y="30" width="200" height="80" rx="4"/><rect x="220" y="30" width="200" height="80" rx="4"/><rect x="430" y="30" width="200" height="80" rx="4"/></g>
<g class="dg-txt"><text x="22" y="58">replayable source</text><text x="232" y="58">deterministic</text><text x="442" y="58">idempotent or</text></g>
<g class="dg-mut"><text x="22" y="80">positions recorded</text><text x="232" y="80">same input, same output</text><text x="442" y="80">transactional sink</text>
<text x="22" y="98">with the state</text><text x="232" y="98">and same IDs</text><text x="442" y="98">repeats have no effect</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Crash a pipeline after every durable action under seven strategies, restart it, and classify each '
                'outcome as correct, duplicated or lost.',
        'setup': '<p>Python 3.9 or later. No Kafka, Flink or Spark needed.</p>',
        'steps': [
            '<strong>Read <code>pipeline.py</code>:</strong> each <code>act(...)</code> is one durable action; a crash '
            'can happen after any of them.',
            '<strong>Predict</strong> the results table before running.',
            '<strong>Run</strong> <code>python eo_lab.py</code>.',
            '<strong>Find</strong> the three crash points that break the no-recovery-commit variant.',
            '<strong>Run the tests</strong>: <code>python -m unittest test_pipeline.py</code>.',
        ],
        'code': [
            {'title': 'pipeline.py', 'lang': 'python', 'status': 'tested', 'file': 'exactly_once/pipeline.py'},
            {'title': 'eo_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'exactly_once/eo_lab.py',
             'output': 'exactly_once/eo_lab'},
            {'title': 'test_pipeline.py', 'lang': 'python', 'status': 'tested', 'file': 'exactly_once/test_pipeline.py'},
        ],
        'verify': '''<ul>
<li>commit-first: 7 of 14 crash points lose a record; write-first: 7 of 14 duplicate.</li>
<li>idempotent 14 of 14, same-txn 7 of 7 and two-phase 19 of 19 correct.</li>
<li>random-id: 7 duplicates despite upserts.</li>
<li>Two-phase without the recovery commit: 3 losses.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a broker transaction timeout: transactions older than N actions are aborted. Find when two-phase loses
data.</li>
<li>Add a side effect (an "email sent" list) inside processing and show it repeats in every strategy.</li>
<li>Apply the harness to the CDC apply code from the CDC chapter.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-uuid',
            'title': 'Upserts that still duplicated',
            'industry': 'Insurance',
            'kind': 'Incident',
            'context': 'A stream job assigned each claim event a UUID and upserted by it into the warehouse.',
            'architecture': 'Spark foreachBatch MERGE by generated ID.',
            'volume': 'Illustrative.',
            'problem': 'Duplicates appeared after restarts despite MERGE.',
            'symptoms': '<ul><li>Same claim event with two IDs.</li></ul>',
            'impact': 'Double-counted claims.',
            'investigation': '<ol><li>Compare duplicated rows: same content, different IDs.</li></ol>',
            'root_cause': 'IDs generated during processing differ on replay.',
            'mitigation': 'Deduplicate by business columns.',
            'solution': 'Derive IDs from input: source event ID, or a hash of claim ID and event time.',
            'steps': '<ol><li>Change ID derivation.</li><li>Backfill.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Deterministic ID',
                     'src': '''events = events.withColumn(
    "event_key", F.sha2(F.concat_ws("|", "claim_id", "event_type", "event_ts"), 256))'''},
            'alternatives': '<ul><li>Kafka coordinates (topic, partition, offset) as the ID.</li></ul>',
            'tradeoffs': 'Hash inputs must be stable and complete.',
            'validation': 'Crash tests.',
            'monitoring': 'Duplicate-key checks.',
            'interview': '"Idempotency needs the same ID on replay; we derive it from the input."',
        },
        {
            'id': 'sc-txn-timeout',
            'title': 'Exactly-once Kafka sink that lost data',
            'industry': 'Logistics',
            'kind': 'Incident',
            'context': 'A Flink job with an exactly-once Kafka sink was down for 20 minutes after a node failure.',
            'architecture': 'Checkpoints every 5 minutes; producer transaction timeout 15 minutes.',
            'volume': 'Illustrative.',
            'problem': 'After recovery, one batch of output was missing.',
            'symptoms': '<ul><li>Logs: committing a transaction that the broker had already aborted.</li></ul>',
            'impact': 'Missing shipment events downstream.',
            'investigation': '<ol><li>Compare outage length with transaction timeout.</li></ol>',
            'root_cause': 'The prepared transaction timed out and was aborted before recovery could commit it.',
            'mitigation': 'Replay the range from source.',
            'solution': 'Raise transaction timeouts within the broker maximum, alert on long outages, keep recovery '
                        'times short.',
            'steps': '<ol><li>Tune timeouts.</li><li>Alert.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'Settings',
                     'src': '''# Flink Kafka sink producer property
transaction.timeout.ms=900000
# Kafka broker
transaction.max.timeout.ms=3600000'''},
            'alternatives': '<ul><li>At-least-once sink with idempotent consumers.</li></ul>',
            'tradeoffs': 'Long-open transactions hold back read_committed readers.',
            'validation': 'Outage drills.',
            'monitoring': 'Transaction aborts, restart duration.',
            'interview': '"Two-phase commit is only safe if recovery happens before the transaction times out."',
        },
        {
            'id': 'sc-offsets-in-db',
            'title': 'Loading a ledger with offsets in the same transaction',
            'industry': 'Banking',
            'kind': 'Design',
            'context': 'A consumer loads payment events into a PostgreSQL ledger.',
            'architecture': 'Plain Kafka consumer.',
            'volume': 'Illustrative.',
            'problem': 'Exactly-once into a database without Kafka transactions.',
            'symptoms': '<ul><li>Not applicable.</li></ul>',
            'impact': 'Not applicable.',
            'investigation': '<ol><li>Not applicable.</li></ol>',
            'root_cause': 'Not applicable.',
            'mitigation': 'Not applicable.',
            'solution': 'Store each partition\'s next offset in a table updated in the same transaction as the ledger '
                        'rows; on start, seek to the stored offsets.',
            'steps': '<ol><li>Offsets table.</li><li>One transaction per batch.</li><li>Seek on assignment.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'One transaction',
                     'src': '''BEGIN;
INSERT INTO ledger (payment_id, amount) VALUES ($1, $2);
UPDATE consumer_offsets SET next_offset = $3 WHERE topic = 'payments' AND partition = $4;
COMMIT;'''},
            'alternatives': '<ul><li>Upsert by payment ID with Kafka-committed offsets.</li></ul>',
            'tradeoffs': 'Consumer manages its own offsets.',
            'validation': 'Crash tests.',
            'monitoring': 'Offset table versus Kafka end offsets.',
            'interview': '"Data and position commit together, so there is nothing to reconcile."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['semantics'], 'format': 'Conceptual',
         'q': 'Does exactly-once mean each record is processed once?',
         'hint': 'Effect.', 'solution': 'No. Records may be processed more than once; exactly-once means their effect '
                                        'on the output appears once.',
         'why': 'Replays are unavoidable.', 'alternatives': 'The term effectively once.',
         'mistakes': 'Promising single processing.', 'interview': 'Effect once, not processing once.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['idempotent'], 'format': 'Conceptual',
         'q': 'What is an idempotent write?',
         'hint': 'Twice.', 'solution': 'A write that leaves the same result whether it happens once or many times, '
                                       'such as an upsert by a fixed key.',
         'why': 'Replays become harmless.', 'alternatives': 'Transactions.', 'mistakes': 'Appends.',
         'interview': 'Same result on repeat.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['order'], 'format': 'Multiple choice',
         'q': 'Write, then commit the offset gives:',
         'options': ['At most once', 'At least once', 'Exactly once', 'No guarantee'], 'answer': 1,
         'hint': 'Crash between.', 'solution': 'At least once.', 'why': 'The write repeats after restart.',
         'alternatives': 'Idempotent write.', 'mistakes': 'Calling it exactly once.', 'interview': 'Duplicates '
                                                                                                    'possible.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['legs'], 'format': 'Conceptual',
         'q': 'Name the three requirements for end-to-end exactly-once.',
         'hint': 'Source, processing, sink.', 'solution': 'Replayable source with recorded positions, deterministic '
                                                          'processing, idempotent or transactional sink.',
         'why': 'Each covers one failure.', 'alternatives': 'None.', 'mistakes': 'Ignoring processing determinism.',
         'interview': 'Replay, determinism, sink.', 'related': ['#diagrams']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['ids'], 'format': 'Debugging',
         'q': 'A MERGE-based sink still has duplicates after restarts. What do you check first?',
         'hint': 'Key.', 'solution': 'Whether the merge key is derived from the input or generated during processing '
                                     '(UUID, timestamp); generated keys change on replay.',
         'why': 'Lab: random-id duplicates 7 times.', 'alternatives': 'Kafka coordinates as key.',
         'mistakes': 'Blaming the engine.', 'interview': 'Deterministic keys.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['2pc'], 'format': 'Conceptual',
         'q': 'When do records written by an exactly-once Flink Kafka sink become visible to read_committed consumers?',
         'hint': 'Checkpoint.', 'solution': 'When the checkpoint that includes them completes and the transaction is '
                                            'committed.',
         'why': 'Commit follows checkpoint.', 'alternatives': 'at-least-once sink for lower latency.',
         'mistakes': 'Expecting immediate visibility.', 'interview': 'Visibility at checkpoint completion.',
         'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['db'], 'format': 'SQL',
         'q': 'Write the statements that load a row and advance the stored offset atomically.',
         'hint': 'One transaction.', 'solution': 'BEGIN; INSERT INTO ledger ...; UPDATE consumer_offsets SET '
                                                 'next_offset = ... WHERE topic = ... AND partition = ...; COMMIT;',
         'output': 'After any crash, the ledger and the stored offset agree; restart resumes at next_offset.',
         'why': 'Atomic data and position.', 'alternatives': 'Upsert by key.', 'mistakes': 'Committing Kafka '
                                                                                          'offsets separately.',
         'interview': 'Same transaction.', 'related': ['#scenarios']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['side-effects'], 'format': 'Scenario',
         'q': 'A Flink job with exactly-once checkpoints calls an SMS API in a map function. Are messages sent once?',
         'hint': 'Replay.', 'solution': 'No. The map runs again on replay after a failure; the call is outside any '
                                        'transaction. Use an idempotency key with the API or a sink with deduplication.',
         'why': 'Engines guarantee state and sinks, not side effects.', 'alternatives': 'Async sink with dedup '
                                                                                         'store.',
         'mistakes': 'Assuming the guarantee covers everything.', 'interview': 'Side effects repeat.',
         'related': ['#concepts']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['recovery'], 'format': 'Debugging',
         'q': 'A custom two-phase sink loses a batch after some crashes. Where is the bug likely?',
         'hint': 'Recovery.', 'solution': 'In recovery: it must commit the transaction recorded in the restored '
                                          'checkpoint (idempotently) rather than abort it.',
         'why': 'Crash between checkpoint and commit.', 'alternatives': 'None.',
         'mistakes': 'Aborting all pending transactions on start.', 'interview': 'Recovery commits.',
         'related': ['#lab']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['timeouts'], 'format': 'Configuration',
         'q': 'How do you set transaction timeouts for an exactly-once Flink Kafka sink?',
         'hint': 'Outage length.', 'solution': 'Producer transaction.timeout.ms above the checkpoint interval plus the '
                                               'longest expected recovery time, and within the broker\'s '
                                               'transaction.max.timeout.ms (raise that if needed).',
         'why': 'Aborted transactions lose data.', 'alternatives': 'At-least-once with idempotent readers.',
         'mistakes': 'Defaults with long checkpoints.', 'interview': 'Timeout outlives recovery.',
         'related': ['#scenarios']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['delta'], 'format': 'PySpark',
         'q': 'How do you make a Delta write inside foreachBatch idempotent without MERGE?',
         'hint': 'Writer options.', 'solution': 'df.write.format("delta").option("txnAppId", query_name)'
                                                '.option("txnVersion", batch_id).mode("append").save(path)',
         'output': 'A repeated batch_id for the same txnAppId is skipped by Delta.',
         'why': 'Delta records the application ID and version.', 'alternatives': 'MERGE by key.',
         'mistakes': 'Changing txnAppId between runs.', 'interview': 'txnAppId and txnVersion.',
         'related': ['real-time-cdc/structured-streaming']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using pipeline.py, how many crash points of write-first with 3 records produce duplicates?',
         'hint': 'crash_everywhere.', 'solution': 'from pipeline import crash_everywhere; '
                                                  'print(crash_everywhere("write-first", ["a", "b", "c"])'
                                                  '["duplicates"])',
         'output': '3', 'why': 'One per record: after its write, before its commit.',
         'alternatives': 'None.', 'mistakes': 'Counting 6.', 'interview': 'One window per record.',
         'related': ['#lab']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Design exactly-once from Kafka through Flink into both Kafka and a PostgreSQL table.',
         'hint': 'Two sinks.', 'solution': 'Flink with exactly-once checkpoints; Kafka sink with transactions and '
                                           'read_committed readers; PostgreSQL sink with upserts by deterministic key '
                                           '(or an XA-capable exactly-once JDBC sink); timeouts sized to recovery; '
                                           'crash tests in CI.',
         'why': 'Each sink needs its own mechanism.', 'alternatives': 'Write to Kafka only and load the database '
                                                                      'from it.',
         'mistakes': 'One mechanism assumed to cover both.', 'interview': 'Per-sink guarantees.',
         'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['choice'], 'format': 'Technology selection',
         'q': 'Transactions or idempotent upserts for a lakehouse sink?',
         'hint': 'Latency and simplicity.', 'solution': 'Idempotent upserts or the table format\'s streaming sink '
                                                      'usually: simpler, no long-open transactions; transactions '
                                                      'where many outputs must commit together atomically.',
         'why': 'Operational cost.', 'alternatives': 'Both.', 'mistakes': 'Transactions everywhere.',
         'interview': 'Prefer idempotency when it suffices.', 'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['testing'], 'format': 'Open-ended',
         'q': 'How would you prove a production pipeline\'s delivery guarantee?',
         'hint': 'Fault injection.', 'solution': 'Identify every durable action, inject a crash after each in tests '
                                                 '(as the lab does), compare outputs with a failure-free run; in '
                                                 'staging, kill processes during load and reconcile with source '
                                                 'counts; monitor duplicates and gaps in production.',
         'why': 'Claims need evidence.', 'alternatives': 'Formal models for critical systems.',
         'mistakes': 'Trusting configuration names.', 'interview': 'Crash everywhere, compare.',
         'related': ['#lab']},
    ],
    'mistakes': [
        {'title': 'Generated IDs for idempotency', 'why': 'Change on replay.', 'detect': 'Duplicates with different '
                                                                                         'IDs.',
         'instead': 'IDs from input.', 'caveat': 'None.'},
        {'title': 'Side effects in processing', 'why': 'Repeat on replay.', 'detect': 'Duplicate messages or calls.',
         'instead': 'Idempotency keys or dedup stores.', 'caveat': 'Accept and document residual risk.'},
        {'title': 'Aborting the checkpointed transaction on recovery', 'why': 'Loses a batch.',
         'detect': 'Gaps after crashes.', 'instead': 'Commit it idempotently.', 'caveat': 'None.'},
        {'title': 'Transaction timeouts shorter than recovery', 'why': 'Broker aborts.', 'detect': 'Abort errors on '
                                                                                                   'recovery.',
         'instead': 'Size timeouts to outages.', 'caveat': 'Long transactions delay readers.'},
    ],
    'decision': {
        'intro': 'Strategy by sink.',
        'rows': [
            ('Kafka', 'Transactions + read_committed', 'Atomic outputs.'),
            ('Relational database', 'Offsets in same transaction, or upsert by key', 'Atomic or idempotent.'),
            ('Lakehouse', 'Table-format sink or MERGE / txnVersion', 'Idempotent.'),
            ('External API', 'Idempotency keys or dedup store', 'Bounded risk.'),
            ('Loss-tolerant metrics', 'At least once', 'Simplicity.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Commit, then write gives:', 'options': ['At most once', 'At least once', 'Exactly once', 'None'],
             'answer': 0, 'explain': 'Crash between skips.', 'topic': 'Ordering'},
            {'q': 'Idempotent sinks need IDs that are:', 'options': ['Derived from input', 'Random', 'Time-based',
                                                                     'Sequential in the sink'],
             'answer': 0, 'explain': 'Same on replay.', 'topic': 'Idempotency'},
            {'q': 'A two-phase sink commits when:', 'options': ['The checkpoint completes', 'Each record arrives',
                                                                'The job stops', 'Never'],
             'answer': 0, 'explain': 'Commit follows checkpoint.', 'topic': '2PC'},
            {'q': 'On recovery a two-phase sink must:', 'options': ['Commit the checkpointed transaction',
                                                                    'Abort everything', 'Restart from zero',
                                                                    'Skip a batch'],
             'answer': 0, 'explain': 'Otherwise losses.', 'topic': 'Recovery'},
            {'q': 'Side effects in a map function are:', 'options': ['Repeated on replay', 'Exactly once',
                                                                     'Never run', 'Transactional'],
             'answer': 0, 'explain': 'Not covered.', 'topic': 'Side effects'},
            {'q': 'The weakest hop:', 'options': ['Sets the end-to-end guarantee', 'Does not matter',
                                                  'Is always Kafka', 'Is the source'],
             'answer': 0, 'explain': 'Guarantees compose.', 'topic': 'Design'},
        ],
        'assignment': '<p>Add a broker transaction timeout and a processing side effect to the model, show their '
                      'effects in the crash-everywhere table, and write the per-hop guarantee statement for one of '
                      'your pipelines.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: model 4, analysis 2, statement 4. Pass: 4 of 6 and 7 of '
                   '10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Exactly once = effect once.', 'Replayable source + deterministic processing + idempotent or '
                  'transactional sink.', 'Commit-first loses; write-first duplicates.',
                  'Deterministic IDs, never generated ones.', '2PC: write, pre-commit, checkpoint, commit.',
                  'Recovery commits the checkpointed transaction.', 'Side effects are not covered.'],
        'terms': [('Idempotent', 'Same result when repeated.'), ('Two-phase commit', 'Prepare, then commit.'),
                  ('read_committed', 'Reader sees committed transactions only.'),
                  ('Effectively once', 'Effect appears once despite reprocessing.'),
                  ('Deterministic ID', 'ID computed from the input.')],
        'configs': [('enable.idempotence', 'true (default since 3.0)', 'Producer retry deduplication'),
                    ('transactional.id', 'unset', 'Enables Kafka transactions'),
                    ('isolation.level', 'read_uncommitted (default)', 'read_committed for EOS readers'),
                    ('transaction.timeout.ms', '60000 (producer default)', 'Transaction lifetime'),
                    ('processing.guarantee', 'at_least_once (Kafka Streams default)', 'exactly_once_v2')],
        'practices': ['Crash-everywhere tests.', 'Deterministic IDs.', 'Per-hop guarantees.', 'Size timeouts.'],
        'talking': ['Replays are certain; effects are what we control.', 'Deterministic IDs make upserts '
                    'idempotent.', 'Recovery commit is the subtle step of 2PC.'],
    },
    'references': [
        {'title': 'KIP-98: Exactly once delivery and transactional messaging',
         'url': 'https://cwiki.apache.org/confluence/display/KAFKA/KIP-98+-+Exactly+Once+Delivery+and+'
                'Transactional+Messaging', 'version': 'Kafka 0.11 onwards', 'note': 'Transactions and idempotence.'},
        {'title': 'Apache Flink documentation: Kafka connector (fault tolerance and delivery guarantees)',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/connectors/datastream/kafka/',
         'version': 'stable', 'note': 'Exactly-once Kafka sink, transaction timeouts.'},
        {'title': 'Apache Spark 3.5: Structured Streaming guide - fault tolerance semantics',
         'url': 'https://spark.apache.org/docs/3.5.0/structured-streaming-programming-guide.html'
                '#fault-tolerance-semantics', 'version': 'Spark 3.5.0',
         'note': 'Replayable sources and idempotent sinks.'},
        {'title': 'Delta Lake documentation: Idempotent table writes in foreachBatch',
         'url': 'https://docs.delta.io/latest/delta-streaming.html#idempotent-table-writes-in-foreachbatch',
         'version': 'current', 'note': 'txnAppId and txnVersion.'},
        {'title': 'Apache Kafka documentation: Kafka Streams processing guarantees',
         'url': 'https://kafka.apache.org/documentation/streams/developer-guide/config-streams.html'
                '#processing-guarantee', 'version': 'Kafka 4.x', 'note': 'exactly_once_v2.'},
    ],
}
