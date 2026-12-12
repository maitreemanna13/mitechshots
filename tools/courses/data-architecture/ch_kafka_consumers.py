"""Chapter: Consumer groups and delivery semantics (Module 3, Real-Time Data Engineering and CDC).

Written from the Apache Kafka documentation and Kafka Improvement Proposals; explanations, code, examples and
diagrams are original. Lab code: tools/course_code/kafka_consumers, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'consumer-groups-delivery',
    'title': 'Consumer Groups and Delivery Semantics',
    'description': 'How consumer groups share partitions, rebalance, commit offsets and measure lag, and how commit '
                   'order decides at-most-once or at-least-once delivery.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Kafka 3.x and 4.x client semantics (cooperative rebalancing; the KIP-848 group protocol in '
                '4.0). Lab tested with Python 3.10; it models Kafka and does not need a broker.',
    'lab_minutes': 45,
    'prerequisites': [
        'Kafka architecture and internals (previous chapter): partitions, offsets, acks.',
    ],
    'objectives': [
        'Explain how a consumer group divides partitions and why consumers beyond the partition count are idle.',
        'Compare range, round-robin and sticky assignment, and eager and cooperative rebalancing.',
        'Measure lag per partition and find where it concentrates.',
        'Show how commit order produces at-most-once or at-least-once delivery, and how an idempotent sink gives an '
        'exactly-once effect.',
        'Explain idempotent producers and where Kafka transactions fit.',
    ],
    'why': '<p>"Exactly once" is the most misunderstood phrase in streaming. Whether a pipeline loses or duplicates '
           'records after a crash depends on one ordering decision: does the consumer commit its offset before or '
           'after it writes the result? And rebalances, which happen on every deployment, decide how long a group '
           'pauses.</p>'
           '<p>This chapter makes both concrete with a model you can crash at a chosen record, and assignors you can '
           'compare by how many partitions move.</p>',
    'roles': ['Data Engineer', 'Streaming Engineer', 'Backend Engineer', 'Data Architect'],
    'outcomes': [
        'Tested models of three assignors and three delivery modes.',
        'A lag calculation you can apply to kafka-consumer-groups output.',
        'A delivery-guarantee choice you can defend for each sink type.',
    ],
    'concepts': {
        'simple': '''
<p>A <strong>consumer group</strong> is a set of consumers sharing the work of reading topics. Each partition is read
by exactly one member of the group at a time, so a group of four can read a 12-partition topic in parallel, three
partitions each. Different groups read independently: an analytics group and a fraud group each see every record.</p>
<p>Each group stores a <strong>committed offset</strong> per partition: the next record to read after a restart.
Committed offsets live in the internal <code>__consumer_offsets</code> topic.</p>
<p><strong>Lag</strong> is how far a group is behind: the partition's log end offset minus the committed offset.</p>
<p>When members join or leave, the group <strong>rebalances</strong>: partitions are reassigned.</p>''',
        'intermediate': '''
<p><strong>Assignors.</strong> Range assigns each topic separately in contiguous blocks; with several topics the
first members get more (4, 4, 2, 2 partitions in the lab). Round robin spreads all partitions evenly (3 each) but
moves 9 of 12 partitions when a fourth consumer joins. Sticky assignment balances like round robin and keeps what each
member already owns: only 3 partitions move, the minimum needed to give the new member its share.</p>
<p><strong>Eager versus cooperative.</strong> In the eager protocol every member gives up all partitions at the start
of a rebalance, so the whole group pauses. In the cooperative protocol (<code>CooperativeStickyAssignor</code>) only
partitions that change owner are revoked; others keep being processed. Kafka 4.0 adds a new group protocol
(<code>group.protocol=consumer</code>, KIP-848) where the broker computes assignments incrementally.</p>
<p><strong>Idle members.</strong> A group cannot use more consumers than partitions: with 6 partitions, a seventh
consumer gets nothing. Partition count is the ceiling on parallelism.</p>
<p><strong>Lag</strong> concentrates: in the lab, one partition holds 280 of 285 records of lag (98%). A group total
hides this; monitor per partition, and in time as well as records.</p>''',
        'advanced': '''
<p><strong>Delivery semantics come from commit order.</strong></p>
<ul>
<li><strong>At most once</strong>: commit, then process. A crash after the commit skips the record (the lab loses
<code>pay-6</code>).</li>
<li><strong>At least once</strong>: process, then commit. A crash before the commit reprocesses the record (the lab
writes <code>pay-6</code> twice). With batched commits, every record since the last commit is repeated.</li>
<li><strong>Exactly-once effect</strong>: at least once, with a sink that ignores a record it already applied (an
upsert by key or a check on a unique event ID). The lab writes 10 rows, no gaps, no duplicates.</li>
</ul>
<p><strong>Auto-commit</strong> (<code>enable.auto.commit=true</code>, every 5 seconds by default) commits offsets
returned by earlier polls during the next poll. If processing is synchronous inside the poll loop, this is at least
once; if records are handed to another thread, a commit can run ahead of processing and become at most once.</p>
<p><strong>Idempotent producer.</strong> A producer retry after a lost acknowledgement writes the record again. With
<code>enable.idempotence=true</code> (the default since Kafka 3.0) the broker tracks a producer ID and sequence number
per partition and drops the duplicate batch, as the lab shows.</p>
<p><strong>Transactions.</strong> For Kafka-to-Kafka pipelines, a transactional producer can write output records and
the consumer's offsets in one atomic transaction (<code>sendOffsetsToTransaction</code>); downstream consumers with
<code>isolation.level=read_committed</code> see only committed transactions. That is Kafka's exactly-once processing;
it covers writes to Kafka, not to external databases.</p>''',
        'architect': '''
<p><strong>Choose by sink.</strong> Kafka to Kafka: transactions. Kafka to a database or lakehouse table: at least
once plus an idempotent write (merge on a key, or a unique constraint on an event ID), or store the offsets in the
same database transaction as the data. Kafka to an external API that cannot deduplicate: at least once, with a
deduplication store, and accept the residual risk explicitly.</p>
<p><strong>Rebalance cost.</strong> Deployments, autoscaling and slow processing all trigger rebalances. Reduce them
with cooperative assignment, static membership (<code>group.instance.id</code>) so a restarting pod keeps its
partitions within <code>session.timeout.ms</code>, and a <code>max.poll.interval.ms</code> that fits the slowest
batch. A consumer that takes longer than <code>max.poll.interval.ms</code> between polls is removed from the group,
and its partitions move, which then repeats if processing stays slow.</p>
<p><strong>Parallelism plan.</strong> Partitions set the maximum consumers per group. If processing per record is
slow, either add partitions (with the key-remapping caveats of the previous chapter) or process in parallel within a
consumer while keeping per-key order, for example by hashing keys to worker threads and committing only offsets below
the lowest unfinished record.</p>
<p><strong>Lag as an SLO.</strong> Express lag in time (age of the oldest unprocessed record) for alerting; records of
lag mean different things on different topics.</p>''',
    },
    'diagrams': [
        {
            'id': 'group-assign',
            'title': 'One group, one owner per partition',
            'caption': 'Sticky assignment in the lab after a fourth consumer joins: three partitions moved, to c4.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="ga-t ga-d" class="dg">
<title id="ga-t">Consumer group assignment</title>
<desc id="ga-d">Four consumers each own three of twelve partitions. c1 owns orders 0 and 3 and payments 0. c2 owns orders 1 and 4 and payments 1. c3 owns orders 2 and 5 and payments 2. c4, the new member, owns payments 3, 4 and 5, which moved from the others.</desc>
<g class="dg-box"><rect x="10" y="20" width="145" height="110" rx="4"/><rect x="167" y="20" width="145" height="110" rx="4"/><rect x="324" y="20" width="145" height="110" rx="4"/></g>
<rect class="dg-acc" x="481" y="20" width="149" height="110" rx="4"/>
<g class="dg-txt"><text x="22" y="44">c1</text><text x="179" y="44">c2</text><text x="336" y="44">c3</text><text x="493" y="44">c4 (joined)</text></g>
<g class="dg-mut"><text x="22" y="68">orders-0</text><text x="22" y="88">orders-3</text><text x="22" y="108">payments-0</text>
<text x="179" y="68">orders-1</text><text x="179" y="88">orders-4</text><text x="179" y="108">payments-1</text>
<text x="336" y="68">orders-2</text><text x="336" y="88">orders-5</text><text x="336" y="108">payments-2</text>
<text x="493" y="68">payments-3</text><text x="493" y="88">payments-4</text><text x="493" y="108">payments-5</text></g>
<text class="dg-mut" x="10" y="165">Partitions that moved when c4 joined: range 2 (but unbalanced 4/4/2/2), round robin 9, sticky 3.</text>
</svg>''',
        },
        {
            'id': 'commit-order',
            'title': 'Commit order decides loss or duplication',
            'caption': 'A crash between the two steps. Committing first loses the record; processing first repeats '
                       'it; an idempotent sink absorbs the repeat.',
            'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="co-t co-d" class="dg">
<title id="co-t">Delivery modes and a crash</title>
<desc id="co-d">At most once: commit offset 7, then crash before writing record 6; record 6 is lost. At least once: write record 6, then crash before committing; after restart record 6 is written again. Idempotent sink: write record 6, crash, restart rewrites record 6 but the sink already has it, so the output has no duplicate.</desc>
<g class="dg-txt"><text x="10" y="44">at most once</text><text x="10" y="104">at least once</text><text x="10" y="164">idempotent sink</text></g>
<g class="dg-box"><rect x="140" y="25" width="130" height="30" rx="3"/><rect x="140" y="85" width="130" height="30" rx="3"/><rect x="140" y="145" width="130" height="30" rx="3"/></g>
<g class="dg-mut"><text x="150" y="45">commit 7</text><text x="150" y="105">write pay-6</text><text x="150" y="165">write pay-6</text></g>
<g class="dg-warn"><rect x="285" y="25" width="70" height="30" rx="3"/><rect x="285" y="85" width="70" height="30" rx="3"/><rect x="285" y="145" width="70" height="30" rx="3"/></g>
<g class="dg-txt"><text x="295" y="45">crash</text><text x="295" y="105">crash</text><text x="295" y="165">crash</text></g>
<g class="dg-mut"><text x="370" y="45">resume at 7: pay-6 lost</text><text x="370" y="105">resume at 6: pay-6 written twice</text>
<text x="370" y="165">resume at 6: pay-6 already there</text></g>
</svg>''',
        },
        {
            'id': 'lag',
            'title': 'Lag per partition',
            'caption': 'From the lab: the group lag of 285 is almost all on partition 1.',
            'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="lg-t lg-d" class="dg">
<title id="lg-t">Consumer lag by partition</title>
<desc id="lg-d">Partition 0 has lag 0, partition 1 has lag 280, partition 2 has lag 5.</desc>
<g class="dg-mut"><text x="10" y="42">partition 0</text><text x="10" y="82">partition 1</text><text x="10" y="122">partition 2</text></g>
<rect class="dg-acc" x="110" y="28" width="2" height="20"/>
<rect class="dg-warn" x="110" y="68" width="420" height="20" rx="3"/>
<rect class="dg-acc" x="110" y="108" width="8" height="20" rx="2"/>
<g class="dg-txt"><text x="120" y="43">0</text><text x="540" y="83">280</text><text x="126" y="123">5</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Compare assignors by balance and partitions moved, calculate lag, and crash a consumer to see '
                'at-most-once, at-least-once and idempotent behaviour.',
        'setup': '<p>Python 3.9 or later. No Kafka, Docker or Java needed.</p>',
        'steps': [
            '<strong>Read <code>group_model.py</code>.</strong> Note the two lines in <code>consume</code> that '
            'decide the delivery mode: where the commit sits relative to the sink write.',
            '<strong>Run</strong> <code>python group_lab.py</code>.',
            '<strong>Section 2:</strong> explain why range moves only 2 partitions yet is still a poor choice here.',
            '<strong>Section 4:</strong> predict each line before reading it.',
            '<strong>Run the tests:</strong> <code>python -m unittest test_group_model.py</code>.',
        ],
        'code': [
            {'title': 'group_model.py', 'lang': 'python', 'status': 'tested',
             'file': 'kafka_consumers/group_model.py'},
            {'title': 'group_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'kafka_consumers/group_lab.py',
             'output': 'kafka_consumers/group_lab'},
            {'title': 'test_group_model.py', 'lang': 'python', 'status': 'tested',
             'file': 'kafka_consumers/test_group_model.py'},
        ],
        'verify': '''<ul>
<li>Range with 4 consumers: 4, 4, 2, 2 partitions; round robin and sticky: 3 each.</li>
<li>When a fourth consumer joins: range moves 2, round robin 9, sticky 3.</li>
<li>Group lag 285, 98% on partition 1.</li>
<li>Crash at offset 6: at-most-once 9 rows (pay-6 missing), at-least-once 11 rows (1 duplicate), idempotent 10.</li>
<li>The idempotent producer ignores the retried batch.</li>
</ul>''',
        'extend': '''<ul>
<li>Commit every 3 records instead of every record in at-least-once mode: how many duplicates after the crash?</li>
<li>Add a member leaving to the rebalance comparison.</li>
<li>Model a transactional producer that writes output and offsets together.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-double-charge',
            'title': 'Duplicate notifications after a deployment',
            'industry': 'Telecoms',
            'kind': 'Incident',
            'context': 'A consumer sent an SMS per billing event. After each deployment some customers received '
                       'two messages.',
            'architecture': 'Consumer with auto-commit every 5 seconds; SMS gateway without deduplication.',
            'volume': 'Illustrative: hundreds of events per second.',
            'problem': 'Records processed since the last commit were processed again by the new instance.',
            'symptoms': '<ul><li>Duplicates cluster around deployment times.</li></ul>',
            'impact': 'Customer complaints.',
            'investigation': '<ol><li>Correlate duplicates with rebalances.</li><li>Check the commit interval.</li>'
                             '</ol>',
            'root_cause': 'At-least-once delivery with a non-idempotent side effect.',
            'mitigation': 'Commit synchronously on partition revocation in the rebalance listener.',
            'solution': 'Deduplicate by event ID in a store checked before sending; graceful shutdown commits; static '
                        'membership to avoid rebalances on rolling restarts.',
            'steps': '<ol><li>Add a dedup table keyed by event ID.</li><li>Commit on revoke.</li><li>Set '
                     'group.instance.id.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Idempotent side effect',
                     'src': '''def handle(event):
    # insert succeeds only the first time this event_id is seen (unique constraint)
    if dedup_store.insert_if_absent(event["event_id"]):
        sms.send(event["msisdn"], render(event))'''},
            'alternatives': '<ul><li>Outbox in the gateway with its own deduplication.</li></ul>',
            'tradeoffs': 'An extra store lookup per event.',
            'validation': 'Kill consumers during load tests; count messages per event ID.',
            'monitoring': 'Rebalance rate, duplicate-suppressed count.',
            'interview': '"Kafka gave us at least once; we made the side effect idempotent with an event-ID check."',
        },
        {
            'id': 'sc-rebalance-storm',
            'title': 'A group that never stops rebalancing',
            'industry': 'E-commerce',
            'kind': 'Performance',
            'context': 'An enrichment consumer called a slow external API per record.',
            'architecture': 'max.poll.records=500, default max.poll.interval.ms (5 minutes).',
            'volume': 'Illustrative.',
            'problem': 'Batches took longer than 5 minutes; members were removed, partitions moved, and the next '
                       'owner hit the same problem.',
            'symptoms': '<ul><li>Logs: member left the group because poll interval exceeded.</li><li>Lag growing.</li>'
                        '</ul>',
            'impact': 'Processing nearly stopped.',
            'investigation': '<ol><li>Time per batch versus max.poll.interval.ms.</li></ol>',
            'root_cause': 'Slow processing per poll exceeded the poll interval.',
            'mitigation': 'Reduce max.poll.records.',
            'solution': 'Smaller batches, asynchronous calls with bounded concurrency, timeouts on the API, and a '
                        'poll interval fitted to the slowest expected batch.',
            'steps': '<ol><li>Measure batch time.</li><li>Tune records per poll.</li><li>Add timeouts.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'Consumer settings',
                     'src': '''max.poll.records=50
max.poll.interval.ms=600000
partition.assignment.strategy=org.apache.kafka.clients.consumer.CooperativeStickyAssignor'''},
            'alternatives': '<ul><li>Move slow enrichment to a separate stage.</li></ul>',
            'tradeoffs': 'Smaller batches, more polls.',
            'validation': 'No poll-interval removals under load.',
            'monitoring': 'Rebalances per hour, batch processing time.',
            'interview': '"The poll interval is a liveness contract; we fitted batch size to it."',
        },
        {
            'id': 'sc-idle-consumers',
            'title': 'Scaling consumers did not reduce lag',
            'industry': 'Logistics',
            'kind': 'Capacity',
            'context': 'A team scaled a consumer deployment from 6 to 12 pods during a backlog.',
            'architecture': 'Topic with 6 partitions.',
            'volume': 'Illustrative.',
            'problem': 'Lag did not improve.',
            'symptoms': '<ul><li>Six pods had no partitions.</li></ul>',
            'impact': 'Backlog persisted.',
            'investigation': '<ol><li>Describe the group: assignments per member.</li></ol>',
            'root_cause': 'A group cannot use more consumers than partitions.',
            'mitigation': 'Process in parallel within each consumer, preserving per-key order.',
            'solution': 'Plan partition counts for peak parallelism; for keyed topics, migrate to a topic with more '
                        'partitions.',
            'steps': '<ol><li>Measure per-record processing time.</li><li>Choose partitions.</li></ol>',
            'code': {'lang': 'bash', 'status': 'illustrative', 'title': 'Inspect assignments and lag',
                     'src': 'kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group shipments'},
            'alternatives': '<ul><li>Key-ordered parallel processing libraries.</li></ul>',
            'tradeoffs': 'More partitions cost broker resources.',
            'validation': 'Lag falls under peak load.',
            'monitoring': 'Members without assignments.',
            'interview': '"Partitions cap consumer parallelism; extra pods sat idle."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['groups'], 'format': 'Conceptual',
         'q': 'How many consumers in one group read a given partition at a time?',
         'hint': 'Ownership.', 'solution': 'One.', 'why': 'Keeps per-partition order and avoids double work.',
         'alternatives': 'Another group for another use.', 'mistakes': 'Expecting load sharing within a partition.',
         'interview': 'One owner per partition per group.', 'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['lag'], 'format': 'Conceptual',
         'q': 'How is lag calculated?',
         'hint': 'Two offsets.', 'solution': 'Log end offset minus committed offset, per partition.',
         'why': 'It shows how far behind the group is.', 'alternatives': 'Lag in time.',
         'mistakes': 'Only watching the group total.', 'interview': 'End minus committed.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['parallelism'], 'format': 'Multiple choice',
         'q': 'A topic has 6 partitions. A group has 8 consumers. How many are idle?',
         'options': ['0', '2', '6', '8'], 'answer': 1, 'hint': 'One owner per partition.',
         'solution': '2.', 'why': 'Only 6 partitions to own.', 'alternatives': 'More partitions.',
         'mistakes': 'Assuming work is split further.', 'interview': 'Partitions cap parallelism.',
         'related': ['#scenarios']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['offsets'], 'format': 'Conceptual',
         'q': 'Where are committed offsets stored?',
         'hint': 'An internal topic.', 'solution': 'In the __consumer_offsets topic, keyed by group, topic and '
                                                   'partition.',
         'why': 'Durable and compacted.', 'alternatives': 'External stores (with the data).',
         'mistakes': 'Thinking the consumer stores them locally.', 'interview': '__consumer_offsets.',
         'related': ['#concepts']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['delivery'], 'format': 'Scenario',
         'q': 'A consumer commits before writing to the database and crashes between the two. What happens?',
         'hint': 'Commit first.', 'solution': 'The record is skipped after restart: at-most-once delivery.',
         'why': 'The committed offset is past the unwritten record.', 'alternatives': 'Write first.',
         'mistakes': 'Assuming Kafka will redeliver.', 'interview': 'Commit-first loses.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['rebalance'], 'format': 'Conceptual',
         'q': 'What is the difference between eager and cooperative rebalancing?',
         'hint': 'What is revoked.',
         'solution': 'Eager revokes all partitions from all members, pausing the group; cooperative revokes only '
                     'partitions that change owner.',
         'why': 'Shorter pauses.', 'alternatives': 'The KIP-848 broker-side protocol.',
         'mistakes': 'Mixing assignors during migration without the documented steps.',
         'interview': 'Cooperative moves only what must move.', 'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['assignors'], 'format': 'Debugging',
         'q': 'With range assignment over two topics, two consumers have twice the load of the others. Why?',
         'hint': 'Per topic.',
         'solution': 'Range assigns each topic separately and gives extra partitions to the first members, so the '
                     'remainders stack on the same members across topics.',
         'why': 'Remainders accumulate.', 'alternatives': 'Round robin or sticky.',
         'mistakes': 'Assuming balance across topics.', 'interview': 'Range is per topic.', 'related': ['#lab']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using the lab, count duplicates in at-least-once mode when the crash happens at offset 2.',
         'hint': 'run_with_crash.',
         'solution': 'sink = run_with_crash([f"r{i}" for i in range(10)], "at-least-once", 2); '
                     'print(len(sink) - len(set(sink)))',
         'output': '1',
         'why': 'Only the record in flight is repeated when committing per record.',
         'alternatives': 'Batch commits repeat more.', 'mistakes': 'Expecting zero.',
         'interview': 'Records since the last commit are repeated.', 'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['exactly-once'], 'format': 'Architecture design',
         'q': 'How do you get an exactly-once effect from Kafka into a relational database?',
         'hint': 'Idempotent writes or offsets with data.',
         'solution': 'At-least-once consumption with idempotent writes (upsert on a key, or a unique event ID), or '
                     'store the offsets in the same database transaction as the data and seek to them on start.',
         'why': 'Kafka transactions do not cover external systems.', 'alternatives': 'Kafka Connect sinks with '
                                                                                  'upsert mode.',
         'mistakes': 'Assuming enable.idempotence covers the sink.', 'interview': 'Idempotent sink or offsets '
                                                                                  'with data.',
         'related': ['real-time-cdc/exactly-once-idempotency']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['producer'], 'format': 'Conceptual',
         'q': 'What does enable.idempotence protect against, and what not?',
         'hint': 'Retries.',
         'solution': 'It prevents duplicates from producer retries within one producer session (producer ID and '
                     'sequence numbers per partition). It does not deduplicate an application that sends the same '
                     'event twice, or a new producer instance resending.',
         'why': 'Scope is the producer session.', 'alternatives': 'Transactions with a transactional.id.',
         'mistakes': 'Treating it as end-to-end exactly once.', 'interview': 'Retries, not application '
                                                                            'duplicates.',
         'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['auto-commit'], 'format': 'Debugging',
         'q': 'Records are handed from poll() to a worker pool, with auto-commit on. A crash loses records. Why?',
         'hint': 'Commit runs ahead.',
         'solution': 'Auto-commit commits offsets returned by poll, regardless of whether workers finished them, so '
                     'unfinished records are skipped after a crash.',
         'why': 'Commit tracks polling, not processing.', 'alternatives': 'Manual commit of completed offsets.',
         'mistakes': 'Assuming auto-commit means at least once in all designs.',
         'interview': 'Commit only what is processed.', 'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['static'], 'format': 'Configuration',
         'q': 'How do you avoid a rebalance every time a pod restarts during a rolling deployment?',
         'hint': 'Static membership.',
         'solution': 'Set group.instance.id per pod so the member keeps its assignment if it returns within '
                     'session.timeout.ms, and use a cooperative assignor.',
         'why': 'Restarts become invisible to the group.', 'alternatives': 'Longer session timeouts.',
         'mistakes': 'Random instance IDs.', 'interview': 'Static membership.', 'related': ['#scenarios']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['parallel'], 'format': 'Architecture design',
         'q': 'Processing is slow and you cannot add partitions. How do you raise throughput while keeping per-key '
              'order?',
         'hint': 'Parallel inside a consumer.',
         'solution': 'Hash keys to worker queues inside each consumer so one key is always handled by one worker; '
                     'commit only offsets below the lowest unfinished record per partition; bound in-flight records '
                     'to respect the poll interval.',
         'why': 'Order needs per-key serialisation, not per-partition.', 'alternatives': 'New topic with more '
                                                                                         'partitions.',
         'mistakes': 'Committing the highest finished offset.', 'interview': 'Key-ordered workers, safe commits.',
         'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['transactions'], 'format': 'Technology selection',
         'q': 'When are Kafka transactions the right tool?',
         'hint': 'Where outputs go.',
         'solution': 'For read-process-write pipelines whose outputs are Kafka topics (including Kafka Streams with '
                     'exactly_once_v2), where offsets and outputs must commit atomically and downstream consumers use '
                     'read_committed.',
         'why': 'Atomic offsets and outputs.', 'alternatives': 'Idempotent sinks for external systems.',
         'mistakes': 'Expecting transactions to include a database write.',
         'interview': 'Kafka-to-Kafka exactly once.', 'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['design'], 'format': 'Open-ended',
         'q': 'Define delivery guarantees for a fraud-alert pipeline that reads payments and writes alerts to a '
              'case system.',
         'hint': 'Per hop.',
         'solution': 'Per hop: producers idempotent with acks=all; processing at least once; alert IDs derived '
                     'deterministically from the payment ID so the case system can upsert or reject duplicates; '
                     'monitoring of lag in time; replay tested.',
         'why': 'Guarantees are end to end only if every hop holds them.', 'alternatives': 'Transactions inside '
                                                                                          'Kafka.',
         'mistakes': 'Claiming exactly once without an idempotent sink.', 'interview': 'Per-hop guarantees with '
                                                                                       'deterministic IDs.',
         'related': ['real-time-cdc/transaction-monitoring-case-study']},
    ],
    'mistakes': [
        {'title': 'Committing before processing', 'why': 'Crashes skip records.',
         'detect': 'Gaps after restarts.', 'instead': 'Process, then commit.', 'caveat': 'Fine for loss-tolerant '
                                                                                         'data.'},
        {'title': 'Non-idempotent side effects', 'why': 'At least once repeats them.',
         'detect': 'Duplicates around rebalances.', 'instead': 'Event-ID deduplication or upserts.',
         'caveat': 'Some sinks cannot deduplicate; document the risk.'},
        {'title': 'More consumers than partitions', 'why': 'Extra members idle.', 'detect': 'Members without '
                                                                                            'assignments.',
         'instead': 'Plan partitions for parallelism.', 'caveat': 'Spares help failover.'},
        {'title': 'Ignoring max.poll.interval.ms', 'why': 'Slow batches trigger rebalances.',
         'detect': 'Poll-interval removal messages.', 'instead': 'Fit batch size and timeouts.',
         'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Delivery and group choices by situation.',
        'rows': [
            ('Kafka to Kafka', 'Transactions, read_committed', 'Atomic outputs and offsets.'),
            ('Kafka to database', 'At least once + upsert or offsets with data', 'Idempotent effect.'),
            ('Kafka to non-idempotent API', 'At least once + dedup store', 'Bounded duplicates.'),
            ('Frequent deployments', 'Cooperative sticky + static membership', 'Fewer pauses.'),
            ('Loss-tolerant metrics', 'At most once is acceptable', 'Simplicity.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Process then commit gives:', 'options': ['At most once', 'At least once', 'Exactly once',
                                                            'No guarantee'],
             'answer': 1, 'explain': 'Crash before commit repeats.', 'topic': 'Delivery'},
            {'q': 'Sticky assignment aims to:', 'options': ['Move as few partitions as possible while balancing',
                                                            'Assign by topic', 'Use one consumer', 'Ignore balance'],
             'answer': 0, 'explain': 'Minimal movement.', 'topic': 'Assignors'},
            {'q': 'Lag should be monitored:', 'options': ['Per partition and in time', 'Only in total',
                                                          'Only weekly', 'Not at all'],
             'answer': 0, 'explain': 'Totals hide hot partitions.', 'topic': 'Lag'},
            {'q': 'enable.idempotence prevents:', 'options': ['Producer retry duplicates', 'Consumer duplicates',
                                                              'Data loss on unclean election', 'Rebalances'],
             'answer': 0, 'explain': 'Producer ID and sequence.', 'topic': 'Producer'},
            {'q': 'read_committed consumers see:', 'options': ['Only committed transactional records',
                                                               'All records', 'Only compacted records',
                                                               'Nothing'],
             'answer': 0, 'explain': 'Aborted and open transactions are hidden.', 'topic': 'Transactions'},
            {'q': 'A consumer exceeding max.poll.interval.ms:', 'options': ['Is removed and triggers a rebalance',
                                                                            'Gets more partitions', 'Commits',
                                                                            'Nothing happens'],
             'answer': 0, 'explain': 'Liveness check.', 'topic': 'Rebalance'},
        ],
        'assignment': '<p>Extend the lab with batched commits (every N records) and a transactional mode that writes '
                      'output and offsets atomically. Show duplicates for N = 1, 3 and 5, and write a short note on '
                      'which mode each of three sinks in your organisation needs.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: code 4, tests 2, sink analysis 4. Pass: 4 of 6 and 7 of '
                   '10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['One owner per partition per group.', 'Partitions cap parallelism.', 'Range: per topic; '
                  'round robin: even; sticky: even and minimal moves.', 'Cooperative revokes only moving '
                  'partitions.', 'Commit first = at most once; process first = at least once.',
                  'Exactly-once effect needs an idempotent sink or transactions.'],
        'terms': [('Consumer group', 'Consumers sharing partitions of subscribed topics.'),
                  ('Committed offset', 'Next record to read after restart.'),
                  ('Rebalance', 'Reassignment of partitions in a group.'),
                  ('Static membership', 'A stable member ID that survives restarts.'),
                  ('Idempotent producer', 'Broker drops retried duplicates using sequence numbers.')],
        'configs': [('enable.auto.commit', 'true (default)', 'Periodic commits during poll'),
                    ('auto.commit.interval.ms', '5000 (default)', 'Auto-commit frequency'),
                    ('max.poll.interval.ms', '300000 (default)', 'Maximum time between polls'),
                    ('session.timeout.ms', '45000 (default)', 'Failure detection'),
                    ('group.instance.id', 'unset', 'Static membership'),
                    ('isolation.level', 'read_uncommitted (default)', 'read_committed for transactions')],
        'practices': ['Process then commit.', 'Make sinks idempotent.', 'Cooperative assignment.',
                      'Lag in time, per partition.'],
        'talking': ['Commit order decides loss or duplication.', 'Exactly once needs the sink\'s help.',
                    'Partitions are the parallelism ceiling.'],
    },
    'references': [
        {'title': 'Apache Kafka documentation: Consumer configs',
         'url': 'https://kafka.apache.org/documentation/#consumerconfigs', 'version': 'Kafka 4.x',
         'note': 'Commit, poll, session and assignment settings.'},
        {'title': 'KIP-429: Kafka consumer incremental rebalance protocol',
         'url': 'https://cwiki.apache.org/confluence/display/KAFKA/KIP-429%3A+Kafka+Consumer+Incremental+Rebalance+'
                'Protocol', 'version': 'Kafka 2.4 onwards', 'note': 'Cooperative rebalancing.'},
        {'title': 'KIP-848: The next generation of the consumer rebalance protocol',
         'url': 'https://cwiki.apache.org/confluence/display/KAFKA/KIP-848%3A+The+Next+Generation+of+the+Consumer+'
                'Rebalance+Protocol', 'version': 'Kafka 4.0', 'note': 'Broker-side incremental assignment.'},
        {'title': 'KIP-98: Exactly once delivery and transactional messaging',
         'url': 'https://cwiki.apache.org/confluence/display/KAFKA/KIP-98+-+Exactly+Once+Delivery+and+'
                'Transactional+Messaging', 'version': 'Kafka 0.11 onwards',
         'note': 'Idempotent producer and transactions.'},
        {'title': 'KIP-345: Static membership',
         'url': 'https://cwiki.apache.org/confluence/display/KAFKA/KIP-345%3A+Introduce+static+membership+protocol+'
                'to+reduce+consumer+rebalances', 'version': 'Kafka 2.3 onwards',
         'note': 'group.instance.id.'},
    ],
}
