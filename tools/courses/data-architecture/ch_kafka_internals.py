"""Chapter: Kafka architecture and internals (Module 3, Real-Time Data Engineering and CDC).

Written from the Apache Kafka documentation, Kafka Improvement Proposals and the Kafka client source; explanations,
code, examples and diagrams are original. Lab code: tools/course_code/kafka_internals, run by
tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'kafka-architecture-internals',
    'title': 'Kafka Architecture and Internals',
    'description': 'How Kafka stores and replicates data: partitions, offsets, segments, retention, compaction, ISR, '
                   'high watermark and leader failover, with a tested model.',
    'level': 'I',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Kafka 3.x and 4.x semantics (KRaft metadata; acks=all and idempotence on by default since '
                '3.0). Lab tested with Python 3.10; it models Kafka and does not need a broker.',
    'lab_minutes': 45,
    'prerequisites': [
        'Comfortable with Python.',
        'Basic idea of a message queue or event log.',
    ],
    'objectives': [
        'Explain topics, partitions, offsets and how keys choose partitions.',
        'Describe how a partition is stored as segments, and how retention and compaction remove data.',
        'Explain replication, the in-sync replica set and the high watermark.',
        'Predict which acknowledged records survive a leader failure for acks=1 and acks=all.',
        'Choose replication, min.insync.replicas and unclean election settings for a durability target.',
    ],
    'why': '<p>Most Kafka incidents in data platforms come from a few internal rules: a key always maps to the same '
           'partition (until the partition count changes), consumers only see records below the high watermark, '
           'retention deletes whole segments, and an acknowledgement means different things for different '
           '<code>acks</code> settings.</p>'
           '<p>This chapter builds those rules into a small Python model you can run and break. The partitioner '
           'uses Kafka\'s own key hash, checked against Kafka\'s test values, so the partition numbers match a real '
           'Java producer.</p>',
    'roles': ['Data Engineer', 'Streaming Engineer', 'Data Platform Engineer', 'Data Architect'],
    'outcomes': [
        'A tested model of a replicated, segmented partition.',
        'A failover walkthrough showing exactly which records are lost under acks=1 and kept under acks=all.',
        'Durability settings you can justify in a design review.',
    ],
    'concepts': {
        'simple': '''
<p>Kafka is a distributed, append-only log. Producers write records; consumers read them at their own pace.</p>
<ul>
<li><strong>Topic</strong>: a named stream, split into <strong>partitions</strong>. Each partition is an ordered log.</li>
<li><strong>Offset</strong>: a record's position in its partition, assigned on write and never reused. Order is
guaranteed within a partition, not across partitions.</li>
<li><strong>Key</strong>: records with the same key go to the same partition (while the partition count stays the
same), so events for one customer or account stay in order.</li>
<li><strong>Broker</strong>: a server storing partitions. Each partition has a <strong>leader</strong> replica that
takes writes and <strong>follower</strong> replicas that copy it.</li>
<li><strong>Retention</strong>: records are kept for a time or size limit, not deleted when read. Several consumer
groups can read the same data independently.</li>
</ul>''',
        'intermediate': '''
<p><strong>Partitioning.</strong> For a record with a key, the Java producer's default partitioner computes
<code>murmur2(key bytes)</code>, makes it positive and takes it modulo the partition count. Records without a key are
spread by the sticky partitioner, which fills a batch for one partition before moving on. In the lab, 10,000 keys
spread almost evenly over 6 partitions (1,633 to 1,707 each), and changing to 8 partitions moves 7,515 of them: adding
partitions breaks per-key ordering for keys in flight.</p>
<p><strong>Storage.</strong> A partition is a directory of <strong>segments</strong>. Only the last (active) segment
is written; when it reaches <code>segment.bytes</code> or <code>segment.ms</code> it is closed and a new one opens.
Each segment has an offset index and a time index, so a read at an offset or timestamp seeks directly.</p>
<p><strong>Retention</strong> (<code>cleanup.policy=delete</code>) deletes whole closed segments older than
<code>retention.ms</code> or beyond <code>retention.bytes</code>. The <strong>log start offset</strong> moves
forward. A consumer whose committed offset is now below it gets an out-of-range error and restarts according to
<code>auto.offset.reset</code>: in the lab, a consumer at offset 2 restarts at 4 (earliest) or 10 (latest), skipping
or missing records either way.</p>
<p><strong>Compaction</strong> (<code>cleanup.policy=compact</code>) keeps at least the latest record per key in
closed segments. Offsets are not renumbered, so a compacted log has gaps. A record with a null value is a
<strong>tombstone</strong>; it is kept for <code>delete.retention.ms</code> so consumers can see the delete, then
removed.</p>''',
        'advanced': '''
<p><strong>Replication.</strong> Each partition has <code>replication.factor</code> replicas. Followers fetch from the
leader. The <strong>in-sync replica set (ISR)</strong> holds the leader and the followers that have caught up within
<code>replica.lag.time.max.ms</code>. A follower that stops fetching or falls behind for longer is removed; it rejoins
once it catches up.</p>
<p><strong>Log end offset (LEO)</strong> is the next offset a replica will write. The <strong>high watermark
(HW)</strong> is the lowest LEO in the ISR: every record below it is on every in-sync replica. Consumers read only
below the HW (with <code>read_committed</code>, only below the last stable offset, which also excludes open
transactions).</p>
<p><strong>Acknowledgements.</strong> With <code>acks=0</code> the producer does not wait; with <code>acks=1</code>
the leader acknowledges after writing its own log; with <code>acks=all</code> it acknowledges once the HW passes the
record, which is once all ISR members have it. If the ISR has fewer than <code>min.insync.replicas</code> members, an
<code>acks=all</code> write fails with <code>NotEnoughReplicas</code> instead of being accepted with weaker
durability.</p>
<p><strong>Failover.</strong> When a leader fails, the controller chooses a new leader from the ISR and increments
the <strong>leader epoch</strong>. A returning replica asks the leader where its old epoch ended and truncates
anything after that (the leader epoch mechanism from KIP-101), so divergent, unreplicated records are discarded. In
the lab, two <code>acks=1</code> records acknowledged by the old leader are lost; every <code>acks=all</code> record
survives.</p>
<p><strong>Unclean leader election</strong> (<code>unclean.leader.election.enable=true</code>) lets an out-of-sync
replica become leader when no ISR member is available. The partition comes back online, but acknowledged records the
replica never received are lost: 3 in the lab. With it off (the default), the partition stays offline until an ISR
member returns.</p>''',
        'architect': '''
<p><strong>Durability is a set of settings, not one.</strong> A common baseline for data that must not be lost:
<code>replication.factor=3</code>, <code>min.insync.replicas=2</code>, producer <code>acks=all</code> with idempotence
on, unclean election off, replicas spread across racks or availability zones (<code>broker.rack</code>). This
tolerates one broker failure with writes continuing, and two failures without losing acknowledged data (writes stop
instead).</p>
<p><strong>Availability against durability.</strong> <code>min.insync.replicas=2</code> with RF=3 means two failed
replicas stop <code>acks=all</code> writes for that partition. Choosing <code>min.insync.replicas=1</code> keeps
writes going but allows acknowledged data to exist on one disk only. Unclean election trades data loss for
availability; enable it only for data that can be lost (some metrics or logs).</p>
<p><strong>Partition count.</strong> Partitions cap consumer parallelism within a group and spread load across
brokers, but each adds files, memory, replication traffic and leader elections. Plan the count for expected peak
throughput and consumers; changing it later remaps keys, so for keyed topics choose it up front or migrate to a new
topic.</p>
<p><strong>Metadata.</strong> Kafka 4.0 runs only in KRaft mode: a Raft quorum of controllers stores cluster
metadata (topics, partitions, ISR, leaders) instead of ZooKeeper. The data path described here is the same.</p>
<p><strong>Retention as a design choice.</strong> Retention defines how far back you can replay. Set it from recovery
needs (for example, the longest outage you must recover from by re-reading), and use compacted topics for
"latest state per key" data such as reference tables and CDC snapshots.</p>''',
    },
    'diagrams': [
        {
            'id': 'topic-partitions',
            'title': 'A topic, its partitions and segments',
            'caption': 'Keys map to partitions; each partition is an ordered log stored as segments. Only the active '
                       'segment is written; retention deletes the oldest closed segments.',
            'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="tp-t tp-d" class="dg">
<title id="tp-t">Topic, partitions and segments</title>
<desc id="tp-d">A producer sends keyed records. murmur2 of the key modulo the partition count chooses partition 0, 1 or 2. Partition 1 is shown as three segments: two closed segments with base offsets 0 and 4, and an active segment with base offset 8 receiving new writes. The log start offset is at the first segment and the log end offset after the last record.</desc>
<rect class="dg-box" x="10" y="85" width="100" height="50" rx="4"/>
<text class="dg-txt" x="22" y="107">producer</text><text class="dg-mut" x="22" y="125">key, value</text>
<g class="dg-line"><line x1="110" y1="110" x2="160" y2="110"/></g>
<text class="dg-mut" x="116" y="100">murmur2</text><text class="dg-mut" x="116" y="128">mod N</text>
<g class="dg-box"><rect x="160" y="30" width="460" height="40" rx="4"/><rect x="160" y="150" width="460" height="40" rx="4"/></g>
<text class="dg-txt" x="172" y="55">partition 0</text><text class="dg-txt" x="172" y="175">partition 2</text>
<text class="dg-txt" x="172" y="104">partition 1</text>
<g class="dg-box"><rect x="260" y="85" width="110" height="40" rx="3"/><rect x="375" y="85" width="110" height="40" rx="3"/></g>
<rect class="dg-acc" x="490" y="85" width="130" height="40" rx="3"/>
<g class="dg-mut"><text x="270" y="110">offsets 0-3</text><text x="385" y="110">offsets 4-7</text><text x="500" y="110">8, 9 (active)</text>
<text x="260" y="142">log start offset</text><text x="520" y="142">LEO = 10</text></g>
</svg>''',
        },
        {
            'id': 'isr-hw',
            'title': 'Replicas, ISR and the high watermark',
            'caption': 'From the lab: b3 has fallen out of the ISR, so the HW is the lowest LEO of b1 and b2. The two '
                       'acks=1 records above the HW are on b1 only.',
            'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="ih-t ih-d" class="dg">
<title id="ih-t">ISR and high watermark</title>
<desc id="ih-d">Three replicas of one partition. Leader b1 has offsets 0 to 9. Follower b2 has 0 to 7. Follower b3 has 0 to 4 and is outside the ISR. The high watermark is 8, the lowest log end offset among b1 and b2. Offsets 8 and 9 exist only on b1. Consumers read offsets 0 to 7.</desc>
<g class="dg-txt"><text x="10" y="52">b1 leader</text><text x="10" y="102">b2 follower</text><text x="10" y="152">b3 follower</text></g>
<g class="dg-acc"><rect x="120" y="35" width="320" height="26" rx="3"/><rect x="120" y="85" width="320" height="26" rx="3"/></g>
<rect class="dg-warn" x="440" y="35" width="80" height="26" rx="3"/>
<rect class="dg-box" x="120" y="135" width="200" height="26" rx="3"/>
<g class="dg-mut"><text x="128" y="53">0-7</text><text x="448" y="53">8-9 acks=1</text><text x="128" y="103">0-7</text>
<text x="128" y="153">0-4 (out of ISR)</text><text x="530" y="53">LEO 10</text><text x="450" y="103">LEO 8</text>
<text x="330" y="153">LEO 5</text></g>
<g class="dg-line"><line x1="440" y1="22" x2="440" y2="175"/></g>
<text class="dg-txt" x="400" y="195">HW = 8: consumers read 0-7</text>
</svg>''',
        },
        {
            'id': 'failover',
            'title': 'What survives a leader failure',
            'caption': 'Clean election keeps every acks=all record. acks=1 records the followers had not fetched are '
                       'lost. Unclean election can lose acks=all records too.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="fo-t fo-d" class="dg">
<title id="fo-t">Records kept after failover</title>
<desc id="fo-d">Clean election from the ISR: offsets 0 to 7, written with acks all, are kept; offsets 8 and 9, written with acks 1 to the old leader only, are lost. Unclean election to the out-of-sync b3: only offsets 0 to 4 are kept; acknowledged offsets 5 to 7 are lost.</desc>
<text class="dg-txt" x="10" y="45">clean election (new leader b2)</text>
<rect class="dg-acc" x="10" y="55" width="400" height="28" rx="3"/><rect class="dg-warn" x="410" y="55" width="100" height="28" rx="3"/>
<g class="dg-mut"><text x="20" y="74">0-7 kept (acks=all)</text><text x="418" y="74">8-9 lost</text></g>
<text class="dg-txt" x="10" y="125">unclean election (new leader b3)</text>
<rect class="dg-acc" x="10" y="135" width="250" height="28" rx="3"/><rect class="dg-warn" x="260" y="135" width="150" height="28" rx="3"/>
<g class="dg-mut"><text x="20" y="154">0-4 kept</text><text x="268" y="154">5-7 lost, though acked</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Run a model of a replicated Kafka partition and observe partitioning, retention, compaction, the high '
                'watermark, and what survives a leader failure.',
        'setup': '<p>Python 3.9 or later. No Kafka, Docker or Java needed. Three files: <code>murmur2.py</code> '
                 '(Kafka\'s key hash), <code>kafka_model.py</code> (the partition model) and <code>log_lab.py</code> '
                 '(the walkthrough).</p>',
        'steps': [
            '<strong>Read <code>kafka_model.py</code>.</strong> Find where offsets are assigned, where segments roll, '
            'and how <code>replicate</code> computes the high watermark.',
            '<strong>Run</strong> <code>python log_lab.py</code>.',
            '<strong>Section 1:</strong> note which partition each customer\'s events go to, and how many keys move '
            'when the partition count changes.',
            '<strong>Sections 2 and 3:</strong> explain the new log start offset, and why offsets 6 to 9 survive '
            'compaction.',
            '<strong>Sections 4 to 6:</strong> before reading the output, predict which records survive each failure. '
            'Then run the tests: <code>python -m unittest test_kafka_model.py</code>.',
        ],
        'code': [
            {'title': 'murmur2.py', 'lang': 'python', 'status': 'tested', 'file': 'kafka_internals/murmur2.py'},
            {'title': 'kafka_model.py', 'lang': 'python', 'status': 'tested',
             'file': 'kafka_internals/kafka_model.py'},
            {'title': 'log_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'kafka_internals/log_lab.py',
             'output': 'kafka_internals/log_lab'},
            {'title': 'test_kafka_model.py', 'lang': 'python', 'status': 'tested',
             'file': 'kafka_internals/test_kafka_model.py'},
        ],
        'verify': '''<ul>
<li>All events for <code>customer-17</code> are in one partition, in order.</li>
<li>Changing 6 partitions to 8 moves 7,515 of 10,000 keys.</li>
<li>After retention the log start offset is 4; a consumer at offset 2 is out of range.</li>
<li>Compaction leaves offsets 6 (a tombstone), 7, 8 and 9; removing tombstones leaves 7, 8 and 9.</li>
<li>Before the failure the HW is 8 while the leader's LEO is 10; after clean failover, offsets 0 to 7 remain.</li>
<li>With unclean election, 3 acknowledged records are lost.</li>
</ul>''',
        'extend': '''<ul>
<li>Set <code>min_insync=1</code> and repeat section 5: which writes are now accepted, and what is the risk?</li>
<li>Add <code>acks=0</code>: the producer does not learn the offset at all.</li>
<li>Add a <code>retention_ms</code> policy using record timestamps instead of a segment count.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-acks-one',
            'title': 'Payments lost after a broker restart',
            'industry': 'Payments',
            'kind': 'Incident',
            'context': 'A payment events topic fed a ledger. After a broker was restarted for patching, the ledger was '
                       'missing a handful of payments that the producing service had logged as sent successfully.',
            'architecture': 'Three brokers, replication factor 3, producer configured with acks=1 for latency.',
            'volume': 'Illustrative: a few thousand events per second at peak.',
            'problem': 'Acknowledged records disappeared.',
            'symptoms': '<ul><li>Producer logs show success for records the topic does not contain.</li>'
                        '<li>Broker logs show the old leader truncating its log after it rejoined.</li></ul>',
            'impact': 'Ledger gaps requiring manual reconciliation.',
            'investigation': '<ol><li>Check producer <code>acks</code>.</li><li>Compare the time of leader change '
                             'with the missing records\' send times.</li><li>Check broker truncation messages.</li>'
                             '</ol>',
            'root_cause': 'With acks=1 the leader acknowledged before followers fetched. The leader stopped, a '
                          'follower became leader without those records, and the old leader truncated them when it '
                          'returned.',
            'mitigation': 'Replay the missing payments from the source system\'s outbox.',
            'solution': 'acks=all with idempotence, min.insync.replicas=2, and controlled shutdown so leadership moves '
                        'before a broker stops.',
            'steps': '<ol><li>Change producer settings.</li><li>Set the topic\'s min.insync.replicas.</li><li>Add a '
                     'reconciliation check between source and topic counts.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'Producer and topic settings',
                     'src': '''# producer
acks=all
enable.idempotence=true
# topic
replication.factor=3
min.insync.replicas=2
unclean.leader.election.enable=false'''},
            'alternatives': '<ul><li>Keep acks=1 and reconcile downstream (only if loss is tolerable).</li></ul>',
            'tradeoffs': 'Slightly higher produce latency: the request waits for followers.',
            'validation': 'Repeat the restart in a test cluster under load; counts match.',
            'monitoring': 'Under-replicated partitions, ISR shrink rate, producer error rate.',
            'interview': '"acks=1 is acknowledged by one disk. We moved to acks=all with min.insync.replicas=2, so '
                         'an acknowledged record is on at least two brokers."',
        },
        {
            'id': 'sc-repartition',
            'title': 'Adding partitions broke per-account ordering',
            'industry': 'Banking',
            'kind': 'Design flaw',
            'context': 'A team increased an account-events topic from 12 to 24 partitions to add consumers.',
            'architecture': 'Keyed by account ID; consumers apply balance changes in order.',
            'volume': 'Illustrative: millions of accounts.',
            'problem': 'Some balances were briefly wrong after the change.',
            'symptoms': '<ul><li>Events for one account processed out of order around the change.</li></ul>',
            'impact': 'Incorrect balances shown to customers for a short time.',
            'investigation': '<ol><li>Check partition numbers of one account\'s events before and after.</li></ol>',
            'root_cause': 'The partition is hash modulo count; changing the count moves most keys, so old events '
                          'for a key sat in one partition while new ones went to another, consumed independently.',
            'mitigation': 'Pause consumers until old partitions drain, then resume.',
            'solution': 'Choose partition counts for expected growth up front; when more are needed, create a new '
                        'topic and migrate with a drain-and-switch.',
            'steps': '<ol><li>Create the new topic.</li><li>Stop producers briefly, drain consumers, switch.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Measure key movement before changing',
                     'src': '''from murmur2 import partition_for
keys = load_sample_account_ids()
moved = sum(partition_for(k, 12) != partition_for(k, 24) for k in keys)
print(f"{moved / len(keys):.0%} of keys would move")'''},
            'alternatives': '<ul><li>Consumers that tolerate reordering (version checks per key).</li></ul>',
            'tradeoffs': 'Migration effort versus over-provisioning partitions.',
            'validation': 'Per-key sequence checks in the consumer.',
            'monitoring': 'Out-of-order counts per key.',
            'interview': '"Key-to-partition mapping depends on the count, so we size partitions up front and '
                         'migrate topics rather than resizing keyed ones."',
        },
        {
            'id': 'sc-retention',
            'title': 'A consumer outage longer than retention',
            'industry': 'Retail',
            'kind': 'Incident',
            'context': 'A downstream loader was down over a long weekend.',
            'architecture': 'Order events topic with 3-day retention; loader group with auto.offset.reset=latest.',
            'volume': 'Illustrative.',
            'problem': 'When the loader restarted, three days of orders were never loaded.',
            'symptoms': '<ul><li>Consumer logs show the committed offset was out of range and reset.</li></ul>',
            'impact': 'Missing orders in reports.',
            'investigation': '<ol><li>Compare the committed offset with the log start offset.</li></ol>',
            'root_cause': 'Retention deleted segments past the committed offset; the reset policy jumped to the end.',
            'mitigation': 'Backfill from the source database.',
            'solution': 'Retention sized to the longest outage to recover from, plus alerting on consumer lag in '
                        'time; consider auto.offset.reset=none for critical loaders so they fail instead of skipping.',
            'steps': '<ol><li>Raise retention.</li><li>Alert on lag.</li><li>Fail on reset.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'Settings',
                     'src': '''# topic
retention.ms=604800000      # 7 days
# critical consumer
auto.offset.reset=none      # raise an error instead of silently skipping'''},
            'alternatives': '<ul><li>Tiered storage for long retention at lower cost.</li></ul>',
            'tradeoffs': 'Storage cost.',
            'validation': 'Simulate an outage longer than the old retention.',
            'monitoring': 'Consumer lag in seconds; alerts before retention is reached.',
            'interview': '"Retention is the replay window. We sized it to our recovery objective and made the '
                         'loader fail rather than skip."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['ordering'], 'format': 'Conceptual',
         'q': 'Where does Kafka guarantee ordering?',
         'hint': 'Not across the topic.',
         'solution': 'Within a partition. Records with the same key go to the same partition, so they stay in order '
                     'as long as the partition count does not change.',
         'why': 'Partitions are independent logs.', 'alternatives': 'A single partition for global order.',
         'mistakes': 'Expecting topic-wide order.', 'interview': 'Per partition, so per key.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['offsets'], 'format': 'Multiple choice',
         'q': 'What is an offset?',
         'options': ['A timestamp', 'A record\'s position in its partition', 'A byte position in the topic',
                     'A consumer ID'], 'answer': 1,
         'hint': 'Per partition.', 'solution': 'A record\'s position in its partition, never reused.',
         'why': 'Consumers track progress with it.', 'alternatives': 'Timestamps can be looked up to offsets.',
         'mistakes': 'Thinking offsets are global.', 'interview': 'Position in a partition.',
         'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['retention'], 'format': 'Conceptual',
         'q': 'Are Kafka records deleted when a consumer reads them?',
         'hint': 'Retention.',
         'solution': 'No. They are deleted by retention (time or size) or replaced by compaction, independently of '
                     'consumers.',
         'why': 'Many groups can read the same data.', 'alternatives': 'Queues that delete on acknowledgement.',
         'mistakes': 'Treating Kafka as a queue.', 'interview': 'Retention, not consumption, deletes.',
         'related': ['#concepts']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['replication'], 'format': 'Conceptual',
         'q': 'What does the leader replica do?',
         'hint': 'Writes.',
         'solution': 'It takes all writes for the partition (and by default serves reads); followers fetch from it.',
         'why': 'One writer keeps the order.', 'alternatives': 'Follower fetching for reads (rack-aware).',
         'mistakes': 'Assuming all replicas accept writes.', 'interview': 'Single leader per partition.',
         'related': ['#concepts']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['hw'], 'format': 'Scenario',
         'q': 'The leader\'s LEO is 10 and the HW is 8. What can a consumer read, and why?',
         'hint': 'ISR.',
         'solution': 'Offsets 0 to 7. Offsets 8 and 9 are not yet on every ISR member, so they could be lost on '
                     'failover and are hidden.',
         'why': 'Consumers must not see data that may disappear.', 'alternatives': 'None.',
         'mistakes': 'Assuming consumers read to the LEO.', 'interview': 'Below the high watermark only.',
         'related': ['#diagrams']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['acks'], 'format': 'Conceptual',
         'q': 'Compare acks=0, acks=1 and acks=all.',
         'hint': 'Who has the record when acknowledged?',
         'solution': 'acks=0: no acknowledgement. acks=1: the leader has written it. acks=all: every ISR member has '
                     'it, and the ISR must have at least min.insync.replicas members.',
         'why': 'Durability.', 'alternatives': 'None.', 'mistakes': 'Believing acks=all means all replicas.',
         'interview': 'acks=all means all in-sync replicas.', 'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['compaction'], 'format': 'Debugging',
         'q': 'A compacted topic still has several records for one key. Is compaction broken?',
         'hint': 'Active segment.',
         'solution': 'Not necessarily. The active segment is never compacted, the cleaner runs periodically, and '
                     'min.compaction.lag.ms can delay it. Compaction guarantees at least the latest value, not only '
                     'the latest.',
         'why': 'Compaction is background work.', 'alternatives': 'Smaller segment.ms to close segments sooner.',
         'mistakes': 'Expecting exactly one record per key.', 'interview': 'At least the latest per key.',
         'related': ['#lab']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['retention'], 'format': 'Configuration',
         'q': 'A consumer must be able to recover from a 5-day outage. What do you set?',
         'hint': 'Retention and reset.',
         'solution': 'Topic retention.ms above 5 days with margin (for example 7 days), lag alerts well before that, '
                     'and auto.offset.reset=none or earliest for the consumer so it does not skip.',
         'why': 'Retention is the replay window.', 'alternatives': 'Tiered storage.',
         'mistakes': 'Leaving latest, which skips silently.', 'interview': 'Retention covers the recovery window.',
         'related': ['#scenarios']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['failover'], 'format': 'Scenario',
         'q': 'With RF=3, min.insync.replicas=2 and acks=all, two brokers fail. What happens to writes and data?',
         'hint': 'ISR size.',
         'solution': 'Writes with acks=all fail with NotEnoughReplicas; acknowledged data is kept on the survivor. '
                     'If the survivor was out of sync and unclean election is off, the partition is offline until an '
                     'ISR member returns.',
         'why': 'Durability over availability.', 'alternatives': 'min.insync.replicas=1 for availability.',
         'mistakes': 'Expecting writes to continue.', 'interview': 'Writes stop; acknowledged data stays.',
         'related': ['#lab']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['epoch'], 'format': 'Conceptual',
         'q': 'Why does a returning leader truncate its log?',
         'hint': 'Divergence.',
         'solution': 'It may hold records the new leader never received. Using the leader epoch, it finds where its '
                     'epoch ended on the new leader and drops later records, so all replicas agree.',
         'why': 'Replicas must match.', 'alternatives': 'Older HW-based truncation, which had edge cases (KIP-101).',
         'mistakes': 'Thinking the old leader\'s extra records are merged back.', 'interview': 'Leader epoch truncation.',
         'related': ['#concepts']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['partitions'], 'format': 'Architecture design',
         'q': 'How do you choose a partition count for a keyed topic?',
         'hint': 'Peak throughput and consumers.',
         'solution': 'From peak throughput per partition (measured) and the maximum consumer parallelism needed, '
                     'with room to grow, because changing it later remaps keys. Avoid very large counts: each costs '
                     'files, memory and failover time.',
         'why': 'Partitions are the unit of parallelism.', 'alternatives': 'New topic and migration later.',
         'mistakes': 'Starting tiny and adding partitions to keyed topics.', 'interview': 'Size for peak; avoid '
                                                                                        'resizing keyed topics.',
         'related': ['#scenarios']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using the lab model, show that an acks=1 record can be lost on failover.',
         'hint': 'Stop followers fetching, produce acks=1, fail the leader.',
         'solution': 'p = Partition(["b1","b2","b3"]); p.produce([("k","a")], acks="all"); '
                     'p.replicas["b2"].fetching = p.replicas["b3"].fetching = False; '
                     'p.produce([("k","b")], acks="1"); p.fail("b1"); '
                     'print([r.value for r in p.replicas[p.leader].log.records()])',
         'output': "['a']",
         'why': 'The new leader never received "b".', 'alternatives': 'acks=all keeps it.',
         'mistakes': 'Letting followers fetch before the failure.', 'interview': 'acks=1 is one copy.',
         'related': ['#lab']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['durability'], 'format': 'Architecture design',
         'q': 'Design topic and producer settings for a payments topic that must survive one zone failure without '
                'losing acknowledged data.',
         'hint': 'Racks.',
         'solution': 'RF=3 across three zones (broker.rack), min.insync.replicas=2, acks=all, idempotent producer, '
                     'unclean election off, controlled shutdown, monitoring of under-replicated and under-min-ISR '
                     'partitions.',
         'why': 'One zone loss leaves two in-sync replicas.', 'alternatives': 'Cross-cluster replication for region '
                                                                             'loss.',
         'mistakes': 'Two replicas in the same zone.', 'interview': 'RF 3 over 3 zones, min ISR 2, acks all.',
         'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['unclean'], 'format': 'Technology selection',
         'q': 'When is unclean leader election acceptable?',
         'hint': 'What may be lost.',
         'solution': 'For data where availability matters more than completeness, such as some metrics or debug '
                     'logs. Never for financial, CDC or audit data, where acknowledged records must not vanish.',
         'why': 'It loses acknowledged writes.', 'alternatives': 'Wait for an ISR member.',
         'mistakes': 'Enabling it cluster-wide.', 'interview': 'Only for loss-tolerant topics.',
         'related': ['#lab']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['design'], 'format': 'Open-ended',
         'q': 'A team wants global ordering of all events in a topic. How do you respond?',
         'hint': 'One partition.',
         'solution': 'Global order needs one partition, which caps throughput and consumer parallelism at one. '
                     'Usually ordering is needed per entity, so key by that entity. If global order is truly needed, '
                     'use one partition with a sequence or timestamp, and accept the limits.',
         'why': 'Order and parallelism trade off.', 'alternatives': 'Reorder downstream by sequence.',
         'mistakes': 'Promising both.', 'interview': 'Order per key, parallelism per partition.',
         'related': ['real-time-cdc/consumer-groups-delivery']},
    ],
    'mistakes': [
        {'title': 'acks=1 for data that must not be lost', 'why': 'One copy at acknowledgement.',
         'detect': 'Records missing after leader changes.', 'instead': 'acks=all with min.insync.replicas=2.',
         'caveat': 'Acceptable for loss-tolerant telemetry.'},
        {'title': 'Adding partitions to a keyed topic', 'why': 'Keys move; ordering breaks during the change.',
         'detect': 'Out-of-order events per key.', 'instead': 'Size up front or migrate.',
         'caveat': 'Fine for unkeyed topics.'},
        {'title': 'min.insync.replicas=1 with RF=3', 'why': 'acks=all can still mean one copy.',
         'detect': 'ISR shrinks to one while writes continue.', 'instead': 'min.insync.replicas=2.',
         'caveat': 'Higher availability, lower durability.'},
        {'title': 'Retention shorter than recovery time', 'why': 'Data deleted before it is read.',
         'detect': 'Offset reset messages.', 'instead': 'Size retention to the recovery objective.',
         'caveat': 'Storage cost.'},
    ],
    'decision': {
        'intro': 'Common Kafka storage and durability choices.',
        'rows': [
            ('Data must not be lost', 'RF=3, min.insync.replicas=2, acks=all, unclean off', 'Two copies on ack.'),
            ('Latest state per key', 'cleanup.policy=compact', 'Keeps current values, small log.'),
            ('Event history for replay', 'cleanup.policy=delete with retention set to the recovery window',
             'Replay window.'),
            ('Loss-tolerant telemetry', 'acks=1, possibly unclean election', 'Availability and latency.'),
            ('Per-entity ordering', 'Key by entity ID; fix the partition count', 'Stable mapping.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Records with the same key land in:', 'options': ['Any partition', 'The same partition, while the '
                                                                    'count is unchanged', 'Partition 0',
                                                                    'All partitions'],
             'answer': 1, 'explain': 'Hash modulo count.', 'topic': 'Partitioning'},
            {'q': 'The high watermark is:', 'options': ['The leader\'s LEO', 'The lowest LEO in the ISR',
                                                        'The log start offset', 'The committed consumer offset'],
             'answer': 1, 'explain': 'Records below it are on all ISR members.', 'topic': 'Replication'},
            {'q': 'Retention deletes:', 'options': ['Single records', 'Whole closed segments',
                                                    'The active segment', 'Consumer offsets'],
             'answer': 1, 'explain': 'Segments are the unit.', 'topic': 'Storage'},
            {'q': 'With acks=all and an ISR smaller than min.insync.replicas, a write:',
             'options': ['Succeeds', 'Fails with NotEnoughReplicas', 'Waits forever', 'Goes to another partition'],
             'answer': 1, 'explain': 'Refused rather than weakened.', 'topic': 'Durability'},
            {'q': 'Compaction keeps:', 'options': ['Only the first record per key', 'At least the latest record per '
                                                   'key', 'All records', 'Only tombstones'],
             'answer': 1, 'explain': 'Latest value per key.', 'topic': 'Compaction'},
            {'q': 'Unclean leader election can:', 'options': ['Lose acknowledged records', 'Duplicate records',
                                                              'Reorder partitions', 'Nothing'],
             'answer': 0, 'explain': 'An out-of-sync replica leads.', 'topic': 'Failover'},
        ],
        'assignment': '<p>Extend the lab model with <code>acks=0</code> and a time-based retention policy, add tests, '
                      'and write a one-page durability design for a payments topic, justifying RF, '
                      'min.insync.replicas, acks and unclean election.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: model changes 3, tests 2, design 5. Pass: 4 of 6 and 7 of '
                   '10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Order is per partition.', 'Key -> murmur2 -> mod partitions.', 'Segments: one active, retention '
                  'deletes closed ones.', 'Compaction keeps latest per key; offsets keep gaps.',
                  'HW = lowest LEO in ISR; consumers read below it.', 'acks=all = all ISR members.',
                  'Leader epoch truncation removes divergent records.'],
        'terms': [('LEO', 'Log end offset: the next offset a replica will write.'),
                  ('HW', 'High watermark: lowest LEO in the ISR.'),
                  ('ISR', 'In-sync replicas: leader plus caught-up followers.'),
                  ('Tombstone', 'Null-value record marking a key deleted.'),
                  ('Leader epoch', 'Counter incremented on each leader change.'),
                  ('KRaft', 'Kafka\'s Raft-based metadata quorum, replacing ZooKeeper.')],
        'configs': [('acks', 'all (default since 3.0)', 'Producer durability'),
                    ('min.insync.replicas', '1 (default)', 'Minimum ISR for acks=all writes'),
                    ('replication.factor', 'chosen per topic', 'Copies of each partition'),
                    ('unclean.leader.election.enable', 'false (default)', 'Allow out-of-sync leaders'),
                    ('replica.lag.time.max.ms', '30000 (default)', 'When a follower leaves the ISR'),
                    ('retention.ms', '604800000 (7 days, default)', 'Delete-policy retention'),
                    ('cleanup.policy', 'delete (default)', 'delete or compact')],
        'practices': ['RF 3 and min ISR 2 for important data.', 'Spread replicas across racks or zones.',
                      'Fix partition counts for keyed topics.', 'Size retention to recovery needs.'],
        'talking': ['acks=all means all in-sync replicas.', 'Consumers never read above the HW.',
                    'Availability and durability trade off in min ISR and unclean election.'],
    },
    'references': [
        {'title': 'Apache Kafka documentation: Design (persistence, replication, log compaction)',
         'url': 'https://kafka.apache.org/documentation/#design', 'version': 'Kafka 4.x',
         'note': 'Log storage, ISR, unclean election and compaction guarantees.'},
        {'title': 'Apache Kafka documentation: Producer and topic configuration',
         'url': 'https://kafka.apache.org/documentation/#configuration', 'version': 'Kafka 4.x',
         'note': 'acks, min.insync.replicas, retention and cleanup settings and their defaults.'},
        {'title': 'KIP-101: Alter replication protocol to use leader epoch rather than high watermark for truncation',
         'url': 'https://cwiki.apache.org/confluence/display/KAFKA/KIP-101+-+Alter+Replication+Protocol+to+use+'
                'Leader+Epoch+rather+than+High+Watermark+for+Truncation',
         'version': 'Kafka 0.11 onwards', 'note': 'Why returning replicas truncate by leader epoch.'},
        {'title': 'KIP-500: Replace ZooKeeper with a self-managed metadata quorum',
         'url': 'https://cwiki.apache.org/confluence/display/KAFKA/KIP-500%3A+Replace+ZooKeeper+with+a+Self-'
                'Managed+Metadata+Quorum',
         'version': 'KRaft', 'note': 'The KRaft controller design.'},
        {'title': 'Apache Kafka source: Utils.murmur2',
         'url': 'https://github.com/apache/kafka/blob/trunk/clients/src/main/java/org/apache/kafka/common/utils/'
                'Utils.java',
         'version': 'trunk', 'note': 'The key hash ported in the lab.'},
    ],
}
