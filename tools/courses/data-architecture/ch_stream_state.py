"""Chapter: State, checkpoints and savepoints (Module 3, Real-Time Data Engineering and CDC).

Written from the Apache Flink documentation on checkpointing, savepoints and state, the Spark 3.5 Structured
Streaming guide on state stores, and the Chandy-Lamport and asynchronous barrier snapshotting papers; explanations,
code, examples and diagrams are original. Lab code: tools/course_code/stream_state, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'state-checkpoints-savepoints',
    'title': 'State, Checkpoints and Savepoints',
    'description': 'How stream processors snapshot state with barriers, why alignment gives exactly-once state, and '
                   'how savepoints, rescaling and state TTL work in production.',
    'level': 'E',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Flink 1.20 and 2.x checkpointing and savepoints; Spark 3.5 state stores. The lab is a '
                'pure-Python model (Python 3.10) of barrier checkpoints, rescaling and TTL.',
    'lab_minutes': 50,
    'prerequisites': [
        'Apache Flink and PyFlink, and event time, windows and watermarks (earlier in this module).',
    ],
    'objectives': [
        'Explain how barrier-based checkpoints produce a consistent snapshot of sources and state.',
        'Show why aligned barriers give exactly-once state and unaligned barriers without in-flight capture do not.',
        'Distinguish checkpoints from savepoints and use savepoints for upgrades and rescaling.',
        'Size state with TTL without losing state that is still needed.',
        'Compare Flink and Spark state handling and their limits.',
    ],
    'why': '<p>A stateful stream job is a database that never stops: balances, counters, sessions, deduplication '
           'sets. Its correctness after a failure rests entirely on how that state is snapshotted with the source '
           'positions. Its operability rests on savepoints (can you upgrade and rescale it?) and on TTL (does state '
           'grow forever?).</p>'
           '<p>The lab models the snapshot algorithm precisely enough to crash it at every possible point and check '
           'the result, and shows the two settings that most often go wrong: checkpoint alignment and TTL length.</p>',
    'roles': ['Streaming Engineer', 'Data Platform Engineer', 'Data Architect'],
    'outcomes': [
        'A tested checkpoint model with an exhaustive crash test.',
        'A savepoint-based upgrade and rescaling procedure.',
        'A TTL sizing rule based on key revisit intervals.',
    ],
    'concepts': {
        'simple': '''
<p><strong>State</strong> is what a streaming operator remembers between events: a running total per account, the
last location per card, the set of event IDs already seen.</p>
<p>A <strong>checkpoint</strong> is a consistent snapshot of all operators' state <em>together with</em> the source
positions (for example Kafka offsets) that state corresponds to. After a failure, the job reloads the latest
checkpoint and rewinds the sources to its positions, so every record is reflected in the state exactly once.</p>
<p>A <strong>savepoint</strong> is a snapshot you trigger yourself, kept until you delete it, and used to stop a job
and start a new version of it, perhaps with different code or parallelism, without losing state.</p>
<p><strong>State TTL</strong> (time to live) removes state for keys that have not been updated for a while, so state
does not grow forever.</p>''',
        'intermediate': '''
<p><strong>Barriers.</strong> To snapshot a running job without stopping it, Flink injects <strong>barriers</strong>
into the streams at the sources, each recording the source position at that point. A barrier flows with the records.
When an operator has received the barrier from all its inputs, it snapshots its state and forwards the barrier. The
snapshot then reflects every record before the barriers and none after (the idea of Chandy and Lamport's distributed
snapshots, adapted as asynchronous barrier snapshotting).</p>
<p><strong>Alignment.</strong> With several inputs, barriers arrive at different times. In exactly-once mode the
operator stops reading an input once its barrier has arrived, until the other barriers arrive. In the lab, channel A
is faster: its barrier comes first, and the operator holds A's next records back. The snapshot holds offsets A=3,
B=2 and exactly the state of those five records, and no record from after a barrier leaks in.</p>
<p><strong>Recovery.</strong> Crash after 11 records, restore state from the checkpoint, rewind A to 3 and B to 2,
replay: the final state equals the no-failure result (acct-1 25, acct-2 19, acct-3 23). The tests crash at every
point and get the same answer each time.</p>''',
        'advanced': '''
<p><strong>Without alignment.</strong> In at-least-once mode the operator keeps reading the fast input after its
barrier. In the lab two of A's later records enter the state before the snapshot, but the checkpoint's offset for A
is still 3, so after a restore they are replayed and counted twice: acct-2 over by 4 and acct-3 by 2. Fine for
idempotent state (a "last seen" timestamp), wrong for counters and sums.</p>
<p><strong>Unaligned checkpoints.</strong> Alignment stalls under backpressure: barriers queue behind buffered data and
checkpoints time out. Flink's unaligned checkpoints let barriers overtake buffered records and store those in-flight
records as part of the checkpoint, so state stays exactly-once without waiting. The cost is larger checkpoints. An
aligned-checkpoint timeout can switch to unaligned only when needed.</p>
<p><strong>Rescaling from a savepoint.</strong> Keyed state is saved by key group. In the lab, 12 accounts saved at
parallelism 2 (3 and 9 keys per subtask) restore at parallelism 3 as 2, 5 and 5 keys, unchanged; the middle subtask
reads key groups from both old subtasks, the others from one each. Operator state that is not keyed (such as source
offsets) is redistributed by its own rules.</p>
<p><strong>TTL.</strong> With 20 cards active all the time and one new card every minute for 6 hours, state without
TTL ends at 380 entries and keeps growing. A 60-minute TTL holds it at 80 with no active card losing state. A
10-minute TTL holds it at 20, but every active card returns every 20 minutes, so its state is gone 340 times: TTL must
be longer than the longest normal gap between a key's events.</p>''',
        'architect': '''
<p><strong>Checkpoints versus savepoints.</strong> Checkpoints are for recovery: frequent, owned by the engine, may be
incremental and in an internal format, deleted as newer ones complete (unless retained on cancellation).
Savepoints are for change: triggered by you before upgrades, rescaling, Flink version upgrades or migrations; kept
until you delete them; available in a portable canonical format.</p>
<p><strong>Upgrade procedure.</strong> Stop with a savepoint (<code>flink stop --savepointPath ...</code>), deploy the
new version, start from the savepoint (<code>flink run -s ...</code>). Stable operator UIDs map state to operators;
<code>--allowNonRestoredState</code> lets you drop state of removed operators deliberately. Test restores from
production savepoints in staging before each upgrade.</p>
<p><strong>Checkpoint interval and storage.</strong> The interval bounds replay after failure and the latency of
transactional sinks (next chapter). Large state needs RocksDB with incremental checkpoints and durable remote storage.
Watch checkpoint duration, size and alignment time; a checkpoint that takes longer than its interval is a warning.</p>
<p><strong>Spark.</strong> Structured Streaming keeps state in a state store per shuffle partition and checkpoints it
with each batch (RocksDB state store for large state; changelog checkpointing reduces write cost). Spark's batch
boundary acts as the barrier: there is no alignment question, but the number of state partitions is fixed by the
checkpoint (<code>spark.sql.shuffle.partitions</code> at first start), so rescaling state is not supported in place.
Set state retention through watermarks; <code>flatMapGroupsWithState</code> and <code>transformWithState</code> give
explicit timeouts.</p>''',
    },
    'diagrams': [
        {
            'id': 'barriers',
            'title': 'Barrier alignment',
            'caption': 'From the lab: A\'s barrier arrives first; in exactly-once mode A is held back until B\'s '
                       'barrier arrives, then the state is snapshotted.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="ba-t ba-d" class="dg">
<title id="ba-t">Aligned checkpoint barriers</title>
<desc id="ba-d">Channel A carries records a1 to a3, then barrier, then a4 and a5. Channel B carries b1 and b2, then barrier, then b3. The operator has received A's barrier and holds a4 and a5 back while it reads b1 and b2. When B's barrier arrives it snapshots state with offsets A 3 and B 2, then continues.</desc>
<g class="dg-txt"><text x="10" y="55">channel A</text><text x="10" y="135">channel B</text></g>
<g class="dg-box"><rect x="100" y="38" width="40" height="26" rx="2"/><rect x="145" y="38" width="40" height="26" rx="2"/><rect x="100" y="118" width="40" height="26" rx="2"/></g>
<g class="dg-mut"><text x="108" y="56">a5</text><text x="153" y="56">a4</text><text x="108" y="136">b3</text></g>
<rect class="dg-warn" x="190" y="34" width="10" height="34"/><rect class="dg-warn" x="290" y="114" width="10" height="34"/>
<g class="dg-box"><rect x="205" y="118" width="40" height="26" rx="2"/><rect x="250" y="118" width="40" height="26" rx="2"/></g>
<g class="dg-mut"><text x="213" y="136">b2</text><text x="258" y="136">b1</text><text x="150" y="30">held back</text></g>
<g class="dg-line"><line x1="300" y1="131" x2="400" y2="100"/><line x1="200" y1="51" x2="400" y2="90"/></g>
<rect class="dg-acc" x="400" y="62" width="230" height="64" rx="4"/>
<text class="dg-txt" x="412" y="86">operator snapshot</text><text class="dg-mut" x="412" y="108">offsets A=3, B=2; 5 in state</text>
<text class="dg-mut" x="10" y="185">The orange bars are barriers. Records to their left belong to the next checkpoint.</text>
</svg>''',
        },
        {
            'id': 'restore-results',
            'title': 'Restore after a crash',
            'caption': 'From the lab: same crash, same restore; only alignment differs.',
            'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="rr-t rr-d" class="dg">
<title id="rr-t">Restore results</title>
<desc id="rr-d">Aligned: 0 post-barrier records in the snapshot; restored state acct-1 25, acct-2 19, acct-3 23, correct. Not aligned: 2 post-barrier records in the snapshot; restored state acct-2 23 and acct-3 25, over-counted by 4 and 2.</desc>
<rect class="dg-acc" x="10" y="20" width="620" height="50" rx="4"/>
<rect class="dg-warn" x="10" y="86" width="620" height="50" rx="4"/>
<g class="dg-txt"><text x="22" y="42">aligned (exactly-once): 0 post-barrier records in snapshot</text>
<text x="22" y="108">not aligned (at-least-once): 2 post-barrier records in snapshot</text></g>
<g class="dg-mut"><text x="22" y="60">restored: acct-1 25, acct-2 19, acct-3 23 - correct</text>
<text x="22" y="126">restored: acct-2 23 (+4), acct-3 25 (+2) - replayed records counted twice</text></g>
</svg>''',
        },
        {
            'id': 'ttl',
            'title': 'State size with TTL',
            'caption': 'From the lab, after 6 hours. TTL shorter than a key\'s revisit interval loses live state.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="tt-t tt-d" class="dg">
<title id="tt-t">TTL and state size</title>
<desc id="tt-d">No TTL: 380 entries and growing. TTL 60 minutes: 80 entries, no active card loses state. TTL 10 minutes: 20 entries, but active cards lose state 340 times.</desc>
<g class="dg-mut"><text x="10" y="42">no TTL</text><text x="10" y="92">TTL 60 min</text><text x="10" y="142">TTL 10 min</text></g>
<rect class="dg-warn" x="110" y="26" width="380" height="24" rx="3"/>
<rect class="dg-acc" x="110" y="76" width="80" height="24" rx="3"/>
<rect class="dg-warn" x="110" y="126" width="20" height="24" rx="3"/>
<g class="dg-txt"><text x="500" y="43">380, growing</text><text x="200" y="93">80, nothing lost</text><text x="140" y="143">20, live state lost 340 times</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Take a barrier checkpoint, crash and restore with and without alignment, rescale a savepoint, and '
                'size state TTL.',
        'setup': '<p>Python 3.9 or later. No Flink or Spark needed.</p>',
        'steps': [
            '<strong>Read <code>run</code></strong> in <code>checkpoint_model.py</code>: find where a channel is '
            'blocked during alignment and where the snapshot is taken.',
            '<strong>Run</strong> <code>python state_lab.py</code>.',
            '<strong>Section 2:</strong> identify the two records that cause the over-count.',
            '<strong>Section 4:</strong> work out the smallest TTL that loses no state.',
            '<strong>Run the tests</strong>, including the crash-at-every-point test: '
            '<code>python -m unittest test_checkpoint_model.py</code>.',
        ],
        'code': [
            {'title': 'checkpoint_model.py', 'lang': 'python', 'status': 'tested',
             'file': 'stream_state/checkpoint_model.py'},
            {'title': 'state_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'stream_state/state_lab.py',
             'output': 'stream_state/state_lab'},
            {'title': 'test_checkpoint_model.py', 'lang': 'python', 'status': 'tested',
             'file': 'stream_state/test_checkpoint_model.py'},
        ],
        'verify': '''<ul>
<li>Checkpoint offsets A=3, B=2; state acct-1 17, acct-2 8, acct-3 9.</li>
<li>Aligned restore matches the no-failure result; unaligned over-counts acct-2 by 4 and acct-3 by 2.</li>
<li>Rescaling 2 to 3: keys 3 and 9 become 2, 5 and 5; all state unchanged.</li>
<li>TTL: 380 entries without, 80 with 60 minutes, 20 with 10 minutes (340 losses).</li>
</ul>''',
        'extend': '''<ul>
<li>Model unaligned checkpoints properly: store the in-flight records with the snapshot and replay them on
restore.</li>
<li>Add a second checkpoint and keep only the latest two.</li>
<li>Make TTL "update on read and write" and compare.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-checkpoint-timeouts',
            'title': 'Checkpoints timing out under load',
            'industry': 'Payments',
            'kind': 'Incident',
            'context': 'During a peak, a Flink job\'s checkpoints started failing with timeouts.',
            'architecture': 'Aligned checkpoints every minute; a slow sink causing backpressure.',
            'volume': 'Illustrative: peak traffic.',
            'problem': 'No successful checkpoint for an hour; recovery would replay an hour of data.',
            'symptoms': '<ul><li>Long alignment times in the checkpoint statistics.</li><li>Backpressure high.</li>'
                        '</ul>',
            'impact': 'Long recovery time if the job failed.',
            'investigation': '<ol><li>Checkpoint UI: alignment duration per operator.</li><li>Find the backpressured '
                             'operator.</li></ol>',
            'root_cause': 'Barriers waited behind buffered data during backpressure.',
            'mitigation': 'Scale the sink.',
            'solution': 'Enable unaligned checkpoints with an aligned-checkpoint timeout; fix the sink bottleneck.',
            'steps': '<ol><li>Configure.</li><li>Load test.</li></ol>',
            'code': {'lang': 'yaml', 'status': 'untested', 'title': 'Flink configuration',
                     'src': '''execution.checkpointing.interval: 60s
execution.checkpointing.mode: EXACTLY_ONCE
execution.checkpointing.unaligned.enabled: true
execution.checkpointing.aligned-checkpoint-timeout: 30s'''},
            'alternatives': '<ul><li>Buffer debloating to reduce in-flight data.</li></ul>',
            'tradeoffs': 'Larger checkpoints.',
            'validation': 'Checkpoints succeed under peak load.',
            'monitoring': 'Checkpoint duration, alignment time, failures.',
            'interview': '"Under backpressure, aligned barriers wait; unaligned checkpoints store in-flight data."',
        },
        {
            'id': 'sc-upgrade',
            'title': 'Upgrading a fraud job without losing state',
            'industry': 'Banking',
            'kind': 'Operations',
            'context': 'A new rule version needed deploying to a job with weeks of per-card state.',
            'architecture': 'Flink on Kubernetes, RocksDB state.',
            'volume': 'Illustrative: large keyed state.',
            'problem': 'Deploy new code and higher parallelism, keeping state.',
            'symptoms': '<ul><li>Not applicable.</li></ul>',
            'impact': 'State loss would blind fraud rules for weeks.',
            'investigation': '<ol><li>Check operator UIDs unchanged.</li><li>Test restore in staging from a '
                             'production savepoint copy.</li></ol>',
            'root_cause': 'Not applicable.',
            'mitigation': 'Not applicable.',
            'solution': 'Stop with savepoint, deploy, start from savepoint with new parallelism (within max '
                        'parallelism).',
            'steps': '<ol><li>Stop with savepoint.</li><li>Deploy.</li><li>Start from savepoint.</li><li>Verify '
                     'state metrics.</li></ol>',
            'code': {'lang': 'bash', 'status': 'untested', 'title': 'Savepoint-based upgrade',
                     'src': '''flink stop --savepointPath s3://bucket/savepoints/fraud <job-id>
flink run -s s3://bucket/savepoints/fraud/savepoint-xxxx -p 24 fraud-job-v2.jar'''},
            'alternatives': '<ul><li>Blue/green with state rebuilt from Kafka history.</li></ul>',
            'tradeoffs': 'Brief downtime.',
            'validation': 'State size and alert rates match before and after.',
            'monitoring': 'Restore time, state size.',
            'interview': '"Savepoints and stable UIDs make stateful upgrades routine."',
        },
        {
            'id': 'sc-ttl-loss',
            'title': 'A TTL that erased active customers',
            'industry': 'E-commerce',
            'kind': 'Data quality',
            'context': 'State TTL of 24 hours was added to a "days since last order" feature to control state size.',
            'architecture': 'Keyed state per customer.',
            'volume': 'Illustrative.',
            'problem': 'Weekly shoppers appeared as new customers.',
            'symptoms': '<ul><li>Feature reset to zero for regular customers.</li></ul>',
            'impact': 'Wrong personalisation.',
            'investigation': '<ol><li>Distribution of gaps between orders per customer.</li></ol>',
            'root_cause': 'TTL shorter than normal revisit intervals.',
            'mitigation': 'Rebuild state from order history.',
            'solution': 'TTL from the revisit distribution (for example 120 days), RocksDB for the larger state.',
            'steps': '<ol><li>Measure gaps.</li><li>Set TTL.</li><li>Rebuild.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Choose TTL from gaps',
                     'src': '''gaps = orders.groupBy("customer").agg(F.max("gap_days").alias("g"))
ttl_days = gaps.approxQuantile("g", [0.999], 0.001)[0] * 1.2'''},
            'alternatives': '<ul><li>Store long-lived features in a feature store instead.</li></ul>',
            'tradeoffs': 'More state.',
            'validation': 'Replay a quarter; no resets for active customers.',
            'monitoring': 'Expired-state counts.',
            'interview': '"TTL must exceed the longest normal gap between a key\'s events."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['checkpoint'], 'format': 'Conceptual',
         'q': 'What does a checkpoint contain?',
         'hint': 'Two things.', 'solution': 'Operator state and the source positions that state corresponds to.',
         'why': 'Both are needed to resume consistently.', 'alternatives': 'None.',
         'mistakes': 'Saving state without offsets.', 'interview': 'State plus positions.', 'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['savepoint'], 'format': 'Multiple choice',
         'q': 'What is a savepoint mainly used for?',
         'options': ['Automatic recovery', 'Planned upgrades and rescaling', 'Logging', 'Monitoring'], 'answer': 1,
         'hint': 'You trigger it.', 'solution': 'Planned changes: upgrades, rescaling, migration.',
         'why': 'Portable and kept until deleted.', 'alternatives': 'Retained checkpoints.',
         'mistakes': 'Relying on checkpoints for upgrades.', 'interview': 'Savepoints for change.',
         'related': ['#concepts']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['ttl'], 'format': 'Conceptual',
         'q': 'Why use state TTL?',
         'hint': 'Growth.', 'solution': 'To remove state for keys that are no longer active, so state does not grow '
                                        'without bound.',
         'why': 'Keys come and go.', 'alternatives': 'Explicit cleanup timers.', 'mistakes': 'TTL too short.',
         'interview': 'Bound state size.', 'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['barrier'], 'format': 'Conceptual',
         'q': 'What is a checkpoint barrier?',
         'hint': 'In the stream.', 'solution': 'A marker injected by sources into the stream that separates records '
                                               'belonging to one checkpoint from the next.',
         'why': 'Lets snapshots happen without stopping.', 'alternatives': 'Stop-the-world snapshots.',
         'mistakes': 'Thinking it carries data.', 'interview': 'A marker that splits the stream.',
         'related': ['#diagrams']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['alignment'], 'format': 'Scenario',
         'q': 'An operator has received the barrier on input 1 but not input 2. What does it do in exactly-once mode?',
         'hint': 'Hold back.', 'solution': 'It stops processing input 1 (buffering it) and continues input 2 until '
                                           'its barrier arrives, then snapshots and resumes both.',
         'why': 'Keeps post-barrier records out of the snapshot.', 'alternatives': 'Unaligned checkpoints.',
         'mistakes': 'Processing both.', 'interview': 'Align, snapshot, continue.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['modes'], 'format': 'Conceptual',
         'q': 'When is at-least-once checkpointing acceptable?',
         'hint': 'State type.', 'solution': 'When state updates are idempotent (latest value, max, set membership) '
                                           'or small duplicates are acceptable, in exchange for lower latency.',
         'why': 'Replayed records change counters.', 'alternatives': 'Exactly-once.',
         'mistakes': 'Using it for sums and counts.', 'interview': 'Only for idempotent state.',
         'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['uid'], 'format': 'Debugging',
         'q': 'A job fails to restore from a savepoint after a refactor. What is the likely cause?',
         'hint': 'Mapping.', 'solution': 'Operator IDs changed because UIDs were not set, so state cannot be matched '
                                         'to operators.',
         'why': 'Generated IDs depend on the graph.', 'alternatives': 'allowNonRestoredState (drops state).',
         'mistakes': 'Ignoring the error with allowNonRestoredState.', 'interview': 'Set UIDs.',
         'related': ['real-time-cdc/flink-pyflink']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using the lab, how many active cards lose state with a 30-minute TTL over the same events?',
         'hint': 'ttl_run.', 'solution': 'Build events as in state_lab.ttl and call ttl_run(events, 30); print the '
                                         'third value.',
         'output': '0', 'why': 'Active cards return every 20 minutes, within 30.',
         'alternatives': 'Any TTL above 20 minutes.', 'mistakes': 'Choosing by state size alone.',
         'interview': 'TTL above the revisit gap.', 'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['unaligned'], 'format': 'Technology selection',
         'q': 'Aligned or unaligned checkpoints for a job with frequent backpressure?',
         'hint': 'Barrier waits.', 'solution': 'Unaligned (or aligned with a timeout that switches): barriers overtake '
                                               'buffered data and the in-flight records are stored, so checkpoints '
                                               'complete under backpressure.',
         'why': 'Aligned barriers queue behind data.', 'alternatives': 'Fix the bottleneck.',
         'mistakes': 'Raising the timeout indefinitely.', 'interview': 'Unaligned under backpressure.',
         'related': ['#scenarios']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['rescale'], 'format': 'Conceptual',
         'q': 'How does keyed state move when a job is restored at a different parallelism?',
         'hint': 'Key groups.', 'solution': 'Each new subtask reads the key groups in its range from the savepoint; '
                                            'groups move whole, and the number of key groups (max parallelism) must '
                                            'not change.',
         'why': 'State is organised by key group.', 'alternatives': 'Rebuild from source.',
         'mistakes': 'Exceeding max parallelism.', 'interview': 'Key-group ranges.', 'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['spark'], 'format': 'Conceptual',
         'q': 'Can you change spark.sql.shuffle.partitions for a running stateful Spark query?',
         'hint': 'Checkpoint.', 'solution': 'No: the number of state partitions is fixed in the checkpoint at first '
                                            'start; changing it needs a new checkpoint.',
         'why': 'State store per partition.', 'alternatives': 'Start a new query and backfill.',
         'mistakes': 'Expecting Flink-style rescaling.', 'interview': 'Fixed by the checkpoint.',
         'related': ['real-time-cdc/structured-streaming']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['interval'], 'format': 'Configuration',
         'q': 'How do you choose a checkpoint interval?',
         'hint': 'Replay and sinks.', 'solution': 'Balance replay time after failure and transactional sink latency '
                                                  '(shorter) against checkpoint overhead (longer); keep duration well '
                                                  'below the interval.',
         'why': 'Several effects.', 'alternatives': 'Incremental checkpoints to cut cost.',
         'mistakes': 'Intervals shorter than checkpoint duration.', 'interview': 'Recovery time versus overhead.',
         'related': ['real-time-cdc/exactly-once-idempotency']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Design state management for a job holding 2 TB of per-customer state.',
         'hint': 'Backend, checkpoints, TTL, scale.', 'solution': 'RocksDB backend with incremental checkpoints to '
                                                                 'durable storage, explicit max parallelism for growth, '
                                                                 'TTL from revisit gaps, stable UIDs, savepoint-based '
                                                                 'upgrades tested in staging, and metrics on '
                                                                 'checkpoint size and duration.',
         'why': 'Large state needs every piece.', 'alternatives': 'External store with caching.',
         'mistakes': 'Heap backend.', 'interview': 'RocksDB, incremental, TTL, UIDs.', 'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['proof'], 'format': 'Open-ended',
         'q': 'How would you test that a stateful job recovers correctly?',
         'hint': 'Crash points.', 'solution': 'Inject failures at many points (as the lab does at every record), '
                                             'restore, and compare output and state with a failure-free run; in '
                                             'staging, kill task managers during load and compare results with a '
                                             'batch recomputation.',
         'why': 'Recovery is rarely exercised.', 'alternatives': 'Chaos testing in production with care.',
         'mistakes': 'Testing only the happy path.', 'interview': 'Crash everywhere, compare with ground truth.',
         'related': ['#lab']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['migration'], 'format': 'Scenario',
         'q': 'You must change a stateful operator\'s state schema. What are the options?',
         'hint': 'Evolution or rewrite.', 'solution': 'Use supported state schema evolution (for example Avro or POJO '
                                                      'types in Flink), or the State Processor API to transform a '
                                                      'savepoint, or start a new job and rebuild state from history.',
         'why': 'State is data with a schema.', 'alternatives': 'Dual-run and switch.',
         'mistakes': 'Changing types and hoping.', 'interview': 'Plan state evolution like DDL.',
         'related': ['#concepts']},
    ],
    'mistakes': [
        {'title': 'At-least-once checkpoints for counters', 'why': 'Replays double count.',
         'detect': 'Totals above source after recovery.', 'instead': 'Exactly-once mode.',
         'caveat': 'Fine for idempotent state.'},
        {'title': 'TTL shorter than revisit gaps', 'why': 'Live state removed.', 'detect': 'Resets for active keys.',
         'instead': 'Measure gaps.', 'caveat': 'None.'},
        {'title': 'No operator UIDs', 'why': 'Savepoints cannot be mapped.', 'detect': 'Restore failures.',
         'instead': 'uid() everywhere stateful.', 'caveat': 'None.'},
        {'title': 'Treating checkpoints as backups', 'why': 'They expire and may not be portable.',
         'detect': 'No savepoint before upgrades.', 'instead': 'Savepoints for change.',
         'caveat': 'Retained checkpoints help in emergencies.'},
    ],
    'decision': {
        'intro': 'State and snapshot choices.',
        'rows': [
            ('Counters, sums, balances', 'Exactly-once checkpoints', 'No double counting.'),
            ('Backpressure common', 'Unaligned checkpoints', 'Barriers do not wait.'),
            ('Upgrade or rescale', 'Stop with savepoint, restore', 'State kept.'),
            ('Keys go quiet', 'TTL above revisit gap', 'Bounded state.'),
            ('Large state', 'RocksDB, incremental checkpoints', 'Capacity.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Aligned checkpoints ensure:', 'options': ['No post-barrier records in the snapshot',
                                                             'Faster checkpoints', 'Smaller state', 'No barriers'],
             'answer': 0, 'explain': 'Exactly-once state.', 'topic': 'Alignment'},
            {'q': 'After restore, sources rewind to:', 'options': ['The checkpoint\'s offsets', 'The start',
                                                                   'The latest offset', 'A random offset'],
             'answer': 0, 'explain': 'Positions stored with state.', 'topic': 'Recovery'},
            {'q': 'Unaligned checkpoints store:', 'options': ['In-flight records', 'Nothing', 'Only offsets',
                                                              'Logs'],
             'answer': 0, 'explain': 'So barriers can overtake.', 'topic': 'Unaligned'},
            {'q': 'Savepoints are:', 'options': ['User-triggered and kept', 'Automatic and deleted', 'Logs',
                                                 'Metrics'],
             'answer': 0, 'explain': 'For planned change.', 'topic': 'Savepoints'},
            {'q': 'Rescaling keyed state moves:', 'options': ['Key groups', 'Single records', 'Files', 'Nothing'],
             'answer': 0, 'explain': 'Ranges of key groups.', 'topic': 'Rescaling'},
            {'q': 'TTL must be:', 'options': ['Longer than normal gaps between a key\'s events', 'As short as possible',
                                              'Zero', 'Equal to the checkpoint interval'],
             'answer': 0, 'explain': 'Otherwise live state is lost.', 'topic': 'TTL'},
        ],
        'assignment': '<p>Extend the model with real unaligned checkpoints (store in-flight records) and show they are '
                      'exactly-once under the crash-everywhere test. Write an upgrade runbook for one stateful job.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: model 4, tests 2, runbook 4. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Checkpoint = state + source positions.', 'Barriers split the stream.',
                  'Alignment keeps post-barrier records out.', 'At-least-once double counts on replay.',
                  'Unaligned stores in-flight data.', 'Savepoints for upgrades and rescaling.',
                  'TTL > revisit gap.'],
        'terms': [('Barrier', 'Checkpoint marker in the stream.'), ('Alignment', 'Holding inputs until all barriers '
                                                                                 'arrive.'),
                  ('Savepoint', 'User-triggered, portable snapshot.'), ('Incremental checkpoint', 'Only changes since '
                                                                                                  'the last one.'),
                  ('State TTL', 'Expiry of idle keys\' state.')],
        'configs': [('execution.checkpointing.interval', 'off', 'Checkpoint frequency'),
                    ('execution.checkpointing.mode', 'EXACTLY_ONCE (default)', 'or AT_LEAST_ONCE'),
                    ('execution.checkpointing.unaligned.enabled', 'false (default)', 'Unaligned checkpoints'),
                    ('state.backend.type', 'hashmap (default)', 'rocksdb for large state'),
                    ('spark.sql.streaming.stateStore.providerClass', 'HDFS-backed (default)', 'RocksDB provider for '
                                                                                             'large state')],
        'practices': ['Exactly-once for aggregates.', 'Savepoint before every upgrade.', 'TTL from data.',
                      'Test restores.'],
        'talking': ['A checkpoint is a consistent cut.', 'Alignment is what makes it exact.',
                    'Savepoints make state upgradeable.'],
    },
    'references': [
        {'title': 'Apache Flink documentation: Checkpointing',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/fault-tolerance/'
                'checkpointing/', 'version': 'stable', 'note': 'Modes, intervals, unaligned checkpoints.'},
        {'title': 'Apache Flink documentation: Savepoints',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/ops/state/savepoints/', 'version': 'stable',
         'note': 'Triggering, restoring, UIDs, formats.'},
        {'title': 'Apache Flink documentation: Working with state (TTL)',
         'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/fault-tolerance/state/',
         'version': 'stable', 'note': 'Keyed state and StateTtlConfig.'},
        {'title': 'Lightweight Asynchronous Snapshots for Distributed Dataflows (Carbone et al., 2015)',
         'url': 'https://arxiv.org/abs/1506.08603', 'version': '2015', 'note': 'Barrier snapshotting in Flink.'},
        {'title': 'Apache Spark 3.5: Structured Streaming guide - state store',
         'url': 'https://spark.apache.org/docs/3.5.0/structured-streaming-programming-guide.html#state-store',
         'version': 'Spark 3.5.0', 'note': 'State store providers and RocksDB.'},
    ],
}
