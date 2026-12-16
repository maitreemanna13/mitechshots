"""Chapter: Failure detection and recovery (Module 9).

Original explanations, examples and diagrams. Tested code: tools/course_code/failure. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'failure-detection-recovery',
    'title': 'Failure Detection and Recovery',
    'description': 'How systems decide a node has failed, why every timeout is a trade-off, and how checkpoints, '
                   'replay and idempotent sinks make recovery safe.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library model). Kafka, Flink and Spark behaviour as described in their documentation.',
    'lab_minutes': 40,
    'prerequisites': ['Consensus with Raft and distributed transactions (this module).'],
    'objectives': [
        'Explain why a slow node and a dead node look the same from outside.',
        'Compare fixed and adaptive heartbeat timeouts by false suspicions and detection time.',
        'Explain checkpoints, offsets and replay in stream processing.',
        'Make replays harmless with idempotent or transactional sinks.',
        'Choose a checkpoint interval from recovery needs.',
    ],
    'why': '<p>A Calder Mutual cluster kept evicting healthy nodes during garbage-collection pauses, and each eviction triggered a costly rebalance. Raising the timeout stopped the evictions, but then a real crash took a full second to notice. Meanwhile the claims stream job restarted after a crash and wrote 57 payments twice.</p>'
           '<p>The lab shows both problems with seeded traces. On a node with occasional pauses, a 150 ms timeout raises 105 false suspicions in 10,000 heartbeats; 1,000 ms raises none but waits a second to notice a crash. An adaptive detector learns each node\'s normal rhythm, which matters most for a distant node whose heartbeats arrive every 250 ms. After a crash at event 457 with checkpoints every 100, the job replays 57 events: an append-only sink ends with 57 duplicates, an upsert sink with none.</p>',
    'roles': ['Data Engineer', 'Platform Engineer', 'Data Architect'],
    'outcomes': ['A clear way to choose timeouts.', 'Safe replay design.', 'Checkpoint interval reasoning.'],
    'concepts': {
        'simple': ul(
            '<strong>Heartbeat</strong>: a regular "I am alive" message.',
            '<strong>Timeout</strong>: how long silence lasts before a node is suspected.',
            '<strong>False suspicion</strong>: declaring a slow but live node dead.',
            '<strong>Checkpoint</strong>: saved progress (offsets and state) to restart from.',
            '<strong>Idempotent sink</strong>: writing the same record twice has the same effect as once.'),
        'intermediate': '''
<p><strong>You cannot tell slow from dead.</strong> From outside, a node in a long pause, a node behind a congested network and a crashed node all go silent. A detector can only guess, and every timeout trades two mistakes: too short and live nodes are evicted (in the lab, 105 false suspicions at 150 ms); too long and real failures go unnoticed for longer (1,000 ms with none). Fixed 500 ms sits between, with 51.</p>
<p><strong>Adaptive detectors.</strong> Instead of one number, an adaptive detector learns each node\'s usual gaps and suspects only silences far outside them. Cassandra and Akka use the phi accrual detector, which turns the silence into a suspicion level. The lab\'s simplified version notices a crash after 324 ms on the local node with 66 false suspicions, and on a distant node with 250 ms gaps it raises none, where a fixed 150 ms timeout suspects every heartbeat.</p>
<p><strong>Make suspicion cheap.</strong> Because detectors will be wrong, the action after suspicion should be safe and reversible where possible: stop routing traffic before evicting, use leases and fencing tokens (a stale leader\'s writes are rejected), and avoid rebalancing everything on a single missed heartbeat.</p>''',
        'advanced': '''
<p><strong>Stream recovery.</strong> A stream job stores its source offsets and operator state in a checkpoint. After a crash it restores the last checkpoint and replays from those offsets. Events after the checkpoint were already processed once, so they are processed again. In the lab, a crash after event 457 with checkpoints every 100 restarts from offset 400 and replays 57 events.</p>
<p><strong>Exactly-once is an effect, not a delivery.</strong> Replays happen; what you control is whether they change the result. An <em>idempotent</em> sink (upsert by a unique event id, MERGE, or a primary key that rejects duplicates) makes replay harmless: 1,000 rows, not 1,057. A <em>transactional</em> sink commits output together with the checkpoint (Kafka transactions, two-phase commit sinks in Flink) so partial output is never visible. An append-only sink with no key gives duplicates.</p>
<p><strong>Checkpoint interval.</strong> Shorter intervals mean less replay (7 events at every 10, 207 at every 250 in the lab) but more checkpoint overhead and, with transactional sinks, more frequent commits and lower latency of visible output. Choose by recovery time objective and checkpoint cost, measured on your job.</p>''',
        'architect': '''
<p><strong>Design for restart.</strong> Every component of a pipeline will restart. Give each record a stable id at the source; make every sink idempotent or transactional; keep state in checkpoints, not in local variables; and make batch jobs rerunnable by partition (overwrite a day, do not append to it).</p>
<p><strong>Avoid cascades.</strong> False suspicions cause rebalances, which add load, which causes more pauses and more suspicions. Damp the reaction: delay rebalances, limit how many nodes can be evicted at once, and back off retries with jitter so recovering clients do not stampede.</p>
<p><strong>Know your platform\'s settings.</strong> Kafka consumer groups use session timeouts and heartbeats; Flink and Spark Structured Streaming have checkpoint intervals and storage; etcd and Raft systems have heartbeat and election timeouts. Read the documentation for the defaults of your version rather than assuming them, and record the expected detection and replay time for each pipeline.</p>
<p><strong>Test it.</strong> Kill tasks, pause processes and cut the network in staging. Measure detection time, false suspicions and duplicates, and compare with what you promised.</p>''',
    },
    'diagrams': [
        {'id': 'detect', 'title': 'The timeout trade-off',
         'caption': 'From the lab, 10,000 heartbeats from a live node with rare pauses, plus a crash trace.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="fd-t fd-d" class="dg">
<title id="fd-t">False suspicions against detection time</title>
<desc id="fd-d">Fixed 150 ms: 105 false suspicions, crash noticed after 150 ms. Fixed 500 ms: 51 and 500 ms. Fixed 1,000 ms: 0 and 1,000 ms. Adaptive: 66 and 324 ms locally; on a distant node it raised 0 false suspicions where fixed 150 ms raised 2,000.</desc>
<line class="dg-line" x1="70" y1="20" x2="70" y2="170"/><line class="dg-line" x1="70" y1="170" x2="620" y2="170"/>
<g class="dg-mut"><text x="10" y="30">many</text><text x="10" y="165">none</text><text x="80" y="195">fast detection</text><text x="490" y="195">slow detection</text></g>
<g class="dg-txt"><text x="76" y="14">false suspicions</text></g>
<circle class="dg-warn" cx="110" cy="40" r="8"/><circle class="dg-box" cx="300" cy="105" r="8"/><circle class="dg-box" cx="590" cy="165" r="8"/><circle class="dg-acc" cx="210" cy="85" r="8"/>
<g class="dg-txt"><text x="124" y="44">fixed 150 ms: 105</text><text x="314" y="109">fixed 500 ms: 51</text><text x="452" y="150">fixed 1,000 ms: 0</text><text x="224" y="80">adaptive 324 ms: 66</text></g></svg>'''},
        {'id': 'replay', 'title': 'Checkpoint, crash and replay',
         'caption': 'From the lab. Events 400 to 456 are processed twice; the sink decides whether that matters.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="rp-t rp-d" class="dg">
<title id="rp-t">Replay after a crash</title>
<desc id="rp-d">A stream of 1,000 events with checkpoints every 100. The job crashes after event 457, restarts from the checkpoint at 400 and replays 57 events. An append sink ends with 1,057 rows; an upsert sink keyed by event id ends with 1,000.</desc>
<line class="dg-line" x1="20" y1="60" x2="620" y2="60"/>
<g class="dg-mut"><text x="16" y="84">0</text><text x="252" y="84">400</text><text x="600" y="84">1,000</text></g>
<rect class="dg-acc" x="256" y="48" width="4" height="24"/><rect class="dg-acc" x="196" y="48" width="4" height="24"/><rect class="dg-acc" x="136" y="48" width="4" height="24"/><rect class="dg-acc" x="76" y="48" width="4" height="24"/>
<rect class="dg-warn" x="258" y="40" width="36" height="8"/>
<g class="dg-txt"><text x="20" y="30">checkpoints every 100</text><text x="300" y="30">crash after 457: replay 57</text></g>
<rect class="dg-warn" x="20" y="110" width="290" height="70" rx="6"/><rect class="dg-acc" x="330" y="110" width="290" height="70" rx="6"/>
<g class="dg-txt"><text x="32" y="134">append sink</text><text x="342" y="134">upsert by event id</text></g>
<g class="dg-mut"><text x="32" y="160">1,057 rows: 57 duplicates</text><text x="342" y="160">1,000 rows: replay harmless</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Compare failure detectors on seeded heartbeat traces, then crash a stream job and check its sink.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Heartbeat traces are seeded simulations; the numbers compare detectors with each other and are not measurements of any product.</p>',
        'steps': [
            '<strong>Read</strong> <code>detector.py</code>. Find the line that decides a suspicion in each detector.',
            '<strong>Run</strong> <code>python failure_lab.py</code>. Which detector would you pick if an eviction costs a five-minute rebalance?',
            '<strong>Change</strong> the adaptive detector\'s <code>z</code> to 4 and 12. How do false suspicions and detection time move?',
            '<strong>Make pauses more frequent</strong> (5%). Which detector suffers most?',
            '<strong>Read</strong> <code>stream.py</code>. Add a transactional sink that buffers writes and commits them only at checkpoints. How many duplicates now?',
            '<strong>Pick</strong> a checkpoint interval that keeps replay under 20 events for any crash point.',
        ],
        'code': [
            tested('detector.py: fixed and adaptive detectors', 'failure/detector.py'),
            tested('stream.py: checkpoints, replay and sinks', 'failure/stream.py'),
            tested('failure_lab.py', 'failure/failure_lab.py', 'failure/failure_lab'),
            tested('test_failure.py', 'failure/test_failure.py'),
        ],
        'verify': ul('Live node: 105, 51 and 0 false suspicions at 150, 500 and 1,000 ms; adaptive 66 with 324 ms detection.', 'Distant node: fixed 150 ms suspects all 2,000 heartbeats; adaptive none.', 'Crash at 457: restart from 400, replay 57; append sink 1,057 rows, upsert sink 1,000.'),
        'extend': ul('Implement a phi accrual detector from its paper and compare.', 'Add a lease with a fencing token and show a stale writer being rejected.'),
    },
    'scenarios': [
        {'id': 'sc-evict', 'title': 'Evictions during garbage collection', 'industry': 'Insurance', 'kind': 'False suspicion', 'context': 'A stateful processing cluster evicted members that missed heartbeats.', 'architecture': 'Consumer group with a short session timeout.', 'volume': 'Illustrative.',
         'problem': 'Healthy members were evicted several times a day.', 'symptoms': ul('Rebalances matching long pause logs.'), 'impact': 'Processing stalls during each rebalance.',
         'investigation': ol('Matched pause logs to evictions.'), 'root_cause': 'Timeout shorter than routine pauses.', 'mitigation': 'Longer timeout.',
         'solution': 'Timeout set from observed pause lengths, pauses reduced by tuning memory, and rebalances made incremental.',
         'steps': ol('Measure pauses.', 'Set timeout above routine pauses.', 'Reduce pause length.'), 'code': snippet('Consumer settings to review (Kafka)', '''session.timeout.ms     # silence before the member is considered dead
heartbeat.interval.ms  # how often heartbeats are sent
max.poll.interval.ms   # longest gap between polls before leaving the group''', 'text'),
         'alternatives': ul('Static group membership.'), 'tradeoffs': 'Slower detection of real failures.', 'validation': 'No evictions during pause tests.', 'monitoring': 'Rebalance count.',
         'interview': '"A slow node and a dead node look the same from outside."'},
        {'id': 'sc-dupes', 'title': 'Payments written twice after a restart', 'industry': 'Insurance', 'kind': 'Replay duplicates', 'context': 'A stream job appended payments to a warehouse table.', 'architecture': 'Checkpointed stream job, append-only sink.', 'volume': 'Illustrative.',
         'problem': 'After a crash, some payments appeared twice.', 'symptoms': ul('Duplicate event ids after each restart.'), 'impact': 'Overstated payment totals.',
         'investigation': ol('Matched duplicates to the window after the last checkpoint.'), 'root_cause': 'Replay into a non-idempotent sink.', 'mitigation': 'Deleted duplicates by event id.',
         'solution': 'The sink became a MERGE on event id, and a daily check counts duplicate ids.',
         'steps': ol('Stable event ids.', 'MERGE sink.', 'Duplicate check.'), 'code': snippet('Idempotent sink', '''MERGE INTO payments t
USING staged_payments s
ON t.event_id = s.event_id
WHEN MATCHED THEN UPDATE SET amount = s.amount, paid_at = s.paid_at
WHEN NOT MATCHED THEN INSERT (event_id, claim_id, amount, paid_at)
  VALUES (s.event_id, s.claim_id, s.amount, s.paid_at);'''),
         'alternatives': ul('Transactional sink committed with checkpoints.'), 'tradeoffs': 'MERGE costs more than append.', 'validation': 'Crash test shows no duplicates.', 'monitoring': 'Duplicate id count.',
         'interview': '"Replays will happen; make them harmless."'},
        {'id': 'sc-storm', 'title': 'The retry storm', 'industry': 'Retail', 'kind': 'Cascading failure', 'context': 'Clients retried immediately when an API slowed.', 'architecture': 'Many clients, one service.', 'volume': 'Illustrative.',
         'problem': 'A brief slowdown became an outage.', 'symptoms': ul('Request volume multiplied during the slowdown.'), 'impact': 'Checkout down.',
         'investigation': ol('Traced retries per request.'), 'root_cause': 'Immediate, unlimited retries.', 'mitigation': 'Rate limiting.',
         'solution': 'Exponential back-off with jitter, retry limits and a circuit breaker.',
         'steps': ol('Limit retries.', 'Back off with jitter.', 'Break the circuit.'), 'code': snippet('Back-off with full jitter', '''import random

def backoff_delay(attempt, base=0.1, cap=10.0):
    return random.uniform(0, min(cap, base * 2 ** attempt))''', 'python'),
         'alternatives': ul('Load shedding at the server.'), 'tradeoffs': 'Slower recovery for some clients.', 'validation': 'Load test with a slowed service.', 'monitoring': 'Retries per request.',
         'interview': '"Retries without back-off turn a slowdown into an outage."'},
    ],
    'questions': [
        Q(1, 'E', 'slowdead', 'Conceptual', 'Why can a failure detector never be certain a node is dead?', 'Silence.', 'A paused, slow or cut-off node is silent just like a crashed one; the detector only sees missing heartbeats.', 'Asynchronous networks.', 'Leases with fencing.', 'Treating a timeout as proof.', 'Silence is ambiguous.'),
        Q(2, 'E', 'tradeoff', 'Multiple choice', 'What happens when you shorten a heartbeat timeout?', 'Trade-off.', 'Failures are noticed sooner, but more live nodes are falsely suspected.', 'Two kinds of mistake.', 'Adaptive detectors.', 'Expecting only benefits.', 'Faster, but more false alarms.', '#lab',
          options=['Faster detection, more false suspicions', 'Slower detection, fewer false suspicions', 'No change', 'Fewer of both mistakes'], answer=0),
        Q(3, 'E', 'checkpoint', 'Conceptual', 'What does a stream checkpoint contain?', 'Progress.', 'Source offsets and operator state at a consistent point, so the job can restart from there.', 'Restart point.', 'Reprocess from the start.', 'Thinking it stores output.', 'Offsets plus state.'),
        Q(4, 'E', 'idem', 'Conceptual', 'What makes a sink idempotent?', 'Same effect.', 'Writing the same record again leaves the same result, for example an upsert or MERGE keyed by a unique event id.', 'Makes replay harmless.', 'Transactional sinks.', 'Append-only sinks without keys.', 'Key the writes.'),
        Q(5, 'I', 'sql', 'SQL', 'Table payments(event_id, amount). Find event ids written more than once and how many extra copies each has.', 'Group and count.', 'SELECT event_id, COUNT(*) - 1 AS extra_copies\nFROM payments\nGROUP BY event_id\nHAVING COUNT(*) > 1\nORDER BY event_id;', 'A daily duplicate check.', 'Unique constraint.', 'Counting rows only.', 'Count by id.', '#lab',
          output="With E1 three times, E2 once and E3 twice: E1 2, E3 1."),
        Q(6, 'I', 'coding', 'Coding', 'Write dedupe(events) keeping the first event for each event_id, in the original order.', 'Seen set.', "def dedupe(events):\n    seen, out = set(), []\n    for e in events:\n        if e['event_id'] not in seen:\n            seen.add(e['event_id'])\n            out.append(e)\n    return out", 'Removes replay duplicates in a batch.', 'An upsert sink.', 'Keeping the last when the first is wanted.', 'Keep first by id.', '#lab',
          output="Ids E1, E2, E1, E3 give E1, E2, E3."),
        Q(7, 'I', 'interval', 'Scenario', 'How does the checkpoint interval affect recovery?', 'Replay window.', 'A shorter interval means fewer events replayed after a crash (7 at every 10 against 207 at every 250 in the lab) but more checkpoint overhead and, with transactional sinks, more frequent commits.', 'Trade overhead for replay.', 'Incremental checkpoints.', 'Very long intervals for speed.', 'Interval bounds replay.', '#lab'),
        Q(8, 'I', 'kafka', 'Debugging', 'Consumers in a group keep being removed and rejoining. What do you check?', 'Timeouts and polls.', 'Pause and processing times against session timeout and max poll interval; long batches that delay polling; memory pressure causing pauses.', 'Membership depends on timely heartbeats and polls.', 'Smaller batches.', 'Only raising timeouts.', 'Measure pauses and poll gaps.', '#scenarios'),
        Q(9, 'A', 'adaptive', 'Scenario', 'When is an adaptive detector most useful?', 'Different nodes.', 'When nodes have different normal rhythms (remote regions, busy hosts), so one fixed timeout is wrong for some of them; in the lab a distant node had no false suspicions with adaptive and 2,000 with fixed 150 ms.', 'Learns per node.', 'Per-node fixed timeouts.', 'One timeout for all nodes.', 'Learn normal, flag abnormal.', '#lab'),
        Q(10, 'A', 'fencing', 'Architecture design', 'A leader is suspected dead but is only paused. How do you stop it from writing after a new leader is chosen?', 'Fencing.', 'Use leases with fencing tokens: each new leader gets a higher token, and storage rejects writes carrying an older token.', 'Safe despite wrong suspicion.', 'Consensus-managed leadership.', 'Trusting the old leader to notice.', 'Reject stale tokens.', '#concepts'),
        Q(11, 'A', 'batch', 'Scenario', 'How do you make a daily batch job safe to rerun after a failure?', 'Overwrite.', 'Write each run to its partition with overwrite (or MERGE by key), never append; make inputs fixed for that date; record completion only at the end.', 'Rerun gives the same result.', 'Staging then swap.', 'Appending each run.', 'Overwrite by partition.', '#concepts'),
        Q(12, 'A', 'storm', 'Scenario', 'Why do immediate retries make outages worse, and what helps?', 'Amplification.', 'Every slow request becomes several, adding load just when the service is weakest. Limit retries, back off exponentially with jitter and use circuit breakers.', 'Stop the cascade.', 'Load shedding.', 'Retrying in a tight loop.', 'Back off with jitter.', '#scenarios'),
        Q(13, 'X', 'eos', 'Open-ended', 'Explain end-to-end exactly-once in a Kafka-to-warehouse pipeline.', 'Effect.', 'The source can replay, so exactly-once means the result reflects each event once: stable event ids, checkpointed offsets, and an idempotent MERGE or a transactional commit of output with offsets. Test with crashes.', 'Effect, not delivery.', 'At-least-once plus deduplication downstream.', 'Claiming exactly-once delivery.', 'Replay plus idempotence.', '#concepts'),
        Q(14, 'X', 'cascade', 'Open-ended', 'How can a failure detector cause an outage?', 'Feedback.', 'False suspicions trigger rebalances or failovers that add load, causing more pauses and more suspicions. Damp reactions: delays, limits on simultaneous evictions, and incremental rebalancing.', 'Reactions must be safe.', 'Manual failover for some systems.', 'Aggressive timeouts everywhere.', 'Damp the reaction.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design failure handling for a claims stream from Kafka to a lakehouse table with a 5-minute recovery objective.', 'End to end.', 'Stable event ids; checkpoints every minute or so to durable storage; MERGE or transactional sink; consumer timeouts set from measured pauses; alerts on lag and restarts; monthly kill-and-pause drills measuring recovery time and duplicates.', 'Design for restart.', 'Managed streaming service.', 'Trusting defaults untested.', 'Ids, checkpoints, idempotent sink, drills.', '#concepts'),
    ],
    'mistakes': [
        M('Timeouts shorter than routine pauses', 'Fast detection.', 'Evictions and rebalances.', 'Set from measured pauses.', 'None.'),
        M('Append-only sinks in replaying jobs', 'Simple and fast.', 'Duplicates after restarts.', 'MERGE or transactional sinks.', 'Sinks deduplicated downstream.'),
        M('Immediate unlimited retries', 'Persistence.', 'Retry storms.', 'Back-off with jitter and limits.', 'None.'),
        M('Never testing failure', 'It works today.', 'Unknown recovery time.', 'Regular drills.', 'None.')],
    'decision': {'intro': 'Which technique for which failure concern?', 'rows': [
        ('Nodes with different rhythms', 'Adaptive detector', 'Learns normal.'),
        ('Wrongly suspected leader', 'Leases and fencing tokens', 'Stale writes rejected.'),
        ('Replay after restart', 'Idempotent or transactional sink', 'No duplicates.'),
        ('Recovery time target', 'Checkpoint interval', 'Bounds replay.'),
        ('Slow dependency', 'Back-off, limits, circuit breaker', 'No storms.')]},
    'assessment': {
        'quiz': [
            Z('F150', 'False suspicions at a fixed 150 ms timeout on the live node?', ['105', '51', '0', '66'], 'From the lab.'),
            Z('F1000', 'What did the 1,000 ms timeout cost?', ['A second to notice a crash', 'Many false suspicions', 'Lost heartbeats', 'Nothing'], 'Slow detection.'),
            Z('Remote', 'Fixed 150 ms on the distant node raised how many false suspicions?', ['2,000 (all)', '0', '51', '66'], 'Its normal gap is 250 ms.'),
            Z('Replay', 'Events replayed after a crash at 457 with checkpoints every 100?', ['57', '457', '0', '100'], 'From offset 400.'),
            Z('Sink', 'Rows in the upsert sink after the replay?', ['1,000', '1,057', '943', '457'], 'Replay harmless.'),
            Z('Every10', 'Events replayed with checkpoints every 10?', ['7', '57', '17', '0'], '457 minus 450.')],
        'assignment': '<p>Pick a pipeline you run. Document its failure detection settings, checkpoint interval, sink type and retry policy. Predict detection time, replay size and duplicates for a crash, then test it (or reproduce it in the lab model) and compare.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: documentation 3, prediction 3, test and comparison 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Slow and dead look the same.', 'Every timeout trades false suspicions for detection time.', 'Checkpoints bound replay.', 'Make sinks idempotent or transactional.', 'Back off retries with jitter.'],
        'terms': [('Heartbeat', 'Regular liveness message.'), ('Phi accrual', 'Adaptive suspicion level from heartbeat history.'), ('Fencing token', 'Number that lets storage reject stale leaders.'), ('Checkpoint', 'Saved offsets and state.'), ('Idempotent sink', 'Repeat writes have no extra effect.')],
        'configs': [('session.timeout.ms', 'Kafka consumer', 'Silence before eviction'), ('execution.checkpointing.interval', 'Flink', 'Checkpoint interval'), ('checkpointLocation', 'Spark Structured Streaming', 'Where progress is saved')],
        'practices': ['Set timeouts from measurements.', 'Use stable event ids.', 'Run failure drills.'],
        'talking': ['A slow node and a dead node look the same from outside.', 'Replays will happen; make them harmless.', 'Retries without back-off turn a slowdown into an outage.']},
    'references': [
        {'title': 'Apache Cassandra: Dynamo architecture', 'url': 'https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html', 'version': 'latest', 'note': 'Gossip and failure detection.'},
        {'title': 'Apache Flink: fault tolerance', 'url': 'https://nightlies.apache.org/flink/flink-docs-stable/docs/learn-flink/fault_tolerance/', 'version': 'stable', 'note': 'Checkpoints and exactly-once state.'},
        {'title': 'Apache Spark: Structured Streaming', 'url': 'https://spark.apache.org/docs/latest/streaming/apis-on-dataframes-and-datasets.html', 'version': 'latest', 'note': 'Checkpointing and fault tolerance.'},
        {'title': 'Apache Kafka: message delivery semantics', 'url': 'https://kafka.apache.org/documentation/#semantics', 'version': 'current', 'note': 'At-least-once, idempotence and transactions.'},
        {'title': 'Google SRE book: addressing cascading failures', 'url': 'https://sre.google/sre-book/addressing-cascading-failures/', 'version': 'online edition', 'note': 'Retries, back-off and overload.'}],
}
