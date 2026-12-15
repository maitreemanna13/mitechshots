"""Chapter: distributed system fundamentals, CAP and PACELC (Module 9).

Original explanations, examples and diagrams. Tested code: tools/course_code/cap_sim. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'distributed-fundamentals-cap-pacelc',
    'title': 'Distributed System Fundamentals, CAP and PACELC',
    'description': 'What changes when data lives on several machines: partial failure, partitions, and the choice between '
                   'answering and staying consistent.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). Settings named for Kafka, Cassandra, MongoDB and PostgreSQL as documented today.',
    'lab_minutes': 35,
    'prerequisites': ['Basic SQL and Python. No distributed systems background needed.'],
    'objectives': [
        'Explain partial failure and network partitions in plain terms.',
        'State what CAP says, and what it does not say.',
        'Show with a simulation what a CP and an AP system do during a partition.',
        'Use PACELC to reason about latency and consistency when there is no partition.',
        'Map these choices to settings in Kafka, Cassandra, MongoDB and PostgreSQL.',
    ],
    'why': '<p>Every data platform you build is a distributed system: Kafka brokers, Spark executors, database replicas, object storage. On one machine, a failure is total and obvious. Across machines, some parts fail while others carry on. A message may arrive late, twice or never, and you cannot tell a slow machine from a dead one.</p>'
           '<p>In the lab, three replicas of Calder Mutual\'s policy store are cut into two groups. The consistent (CP) version refuses 4 of 7 requests on the isolated side but never disagrees with itself. The available (AP) version answers all 7, but the two sides diverge, and when they reconnect one side\'s acknowledged write is silently discarded. Without any partition, waiting for one, two or three replicas costs 2, 30 or 90 model milliseconds. That is the trade-off PACELC adds.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Platform Engineer'],
    'outcomes': ['A clear model of partial failure.', 'CAP and PACELC used correctly.', 'Settings chosen with reasons.'],
    'concepts': {
        'simple': ul(
            '<strong>Distributed system</strong>: several machines working together that communicate only by messages.',
            '<strong>Partial failure</strong>: some parts fail while others keep working.',
            '<strong>Network partition</strong>: machines that are running but cannot reach each other.',
            '<strong>Replica</strong>: a copy of the same data on another machine.',
            '<strong>Quorum</strong>: the number of replicas that must agree, often a majority.'),
        'intermediate': '''
<p><strong>CAP, stated carefully.</strong> When a network partition happens, a replicated system must choose for each request: refuse or wait (keeping <em>consistency</em>, every read sees the latest write), or answer from what it has (keeping <em>availability</em>, every request to a running node gets a response). It cannot fully have both <em>during the partition</em>. CAP says nothing about normal operation, and "consistency" here means linearizability, a strong, specific guarantee covered in the next chapter.</p>
<p><strong>What CP looks like.</strong> In the lab, node A is cut off from B and C. A alone is not a majority, so it refuses reads and writes; B and C form a majority and continue. Clients near A see errors, but no two answers ever conflict, and nothing is lost when the network heals.</p>
<p><strong>What AP looks like.</strong> Every node answers. A records the policy as lapsed and then cancelled, while B and C record it as renewed. Readers on each side see different truths. On healing, last-writer-wins keeps "cancelled" and discards "renewed", which a client had been told was saved.</p>''',
        'advanced': '''
<p><strong>PACELC: the trade-off you pay every day.</strong> Partitions are rare; latency is constant. PACELC says: if Partition, choose Availability or Consistency; Else, choose Latency or Consistency. In the lab, with replicas 2, 30 and 90 model ms away, a read from one replica answers in 2 ms but may be stale; waiting for a majority costs 30 ms; waiting for all costs 90 ms and makes one slow replica everyone\'s problem.</p>
<p><strong>Quorum overlap.</strong> With N replicas, writes acknowledged by W and reads that consult R, a read is guaranteed to include the latest acknowledged write when R + W &gt; N. With 3 replicas, majority reads and writes (2 + 2 &gt; 3) overlap in at least one replica. Read one and write one (1 + 1) do not.</p>
<p><strong>Choices are per operation, not per product.</strong> Many systems let you choose per request or per table. Cassandra has consistency levels such as ONE and QUORUM. MongoDB has write and read concerns such as "majority". Kafka producers choose <code>acks</code>, and topics set <code>min.insync.replicas</code>. PostgreSQL can wait for standbys with synchronous replication settings. Calling a whole product "CP" or "AP" hides the settings that actually decide.</p>''',
        'architect': '''
<p><strong>Choose per data, by the cost of being wrong.</strong> Payments, policy status and inventory counts usually need consistency: refusing or retrying is cheaper than two truths. Clickstream, metrics and recommendations usually prefer availability: a slightly stale or briefly divergent value costs little. Record the choice and its settings per dataset.</p>
<p><strong>AP needs a merge plan.</strong> If both sides accept writes, something must reconcile them: last-writer-wins (simple, loses data), keeping both versions for an application to resolve, or data types designed to merge (counters, sets). Last-writer-wins also depends on clocks, which drift between machines.</p>
<p><strong>Design for partial failure everywhere.</strong> Timeouts on every call; retries only for idempotent operations; idempotency keys and upserts (Module 8) so duplicates do no harm; and monitoring that distinguishes "slow" from "down" as far as possible. The rest of this module builds on these habits.</p>
<p><strong>Data pipelines inherit their sources\' choices.</strong> A CDC feed from an AP store can contain conflicting versions; a dashboard reading a lagging replica can contradict the primary. Know where your data was read from and with which settings.</p>''',
    },
    'diagrams': [
        {'id': 'partition', 'title': 'One partition, two behaviours',
         'caption': 'From the lab: seven requests while A is cut off from B and C.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="cp-t cp-d" class="dg">
<title id="cp-t">CP and AP during a partition</title>
<desc id="cp-d">Node A is separated from nodes B and C. In CP mode A refuses 4 requests and B and C serve 3; nothing is lost. In AP mode all 7 are served; A says cancelled while B and C say renewed, and after healing renewed is lost.</desc>
<rect class="dg-box" x="10" y="30" width="80" height="40" rx="6"/><rect class="dg-box" x="160" y="30" width="80" height="40" rx="6"/><rect class="dg-box" x="160" y="90" width="80" height="40" rx="6"/>
<line class="dg-line" x1="125" y1="15" x2="125" y2="145" stroke-dasharray="5 4"/>
<g class="dg-txt"><text x="42" y="55">A</text><text x="192" y="55">B</text><text x="192" y="115">C</text><text x="98" y="165">partition</text></g>
<rect class="dg-acc" x="280" y="20" width="350" height="80" rx="6"/><rect class="dg-warn" x="280" y="115" width="350" height="85" rx="6"/>
<g class="dg-txt"><text x="292" y="42">CP: majority or refuse</text><text x="292" y="137">AP: always answer</text></g>
<g class="dg-mut"><text x="292" y="64">A refuses 4 requests; B and C serve 3</text><text x="292" y="84">after healing: nothing lost</text>
<text x="292" y="159">all 7 served; A says cancelled, B and C renewed</text><text x="292" y="181">after healing: renewed silently lost</text></g></svg>'''},
        {'id': 'pacelc', 'title': 'Else: latency against consistency',
         'caption': 'Model latencies from the lab, for a client next to replica A.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="pl-t pl-d" class="dg">
<title id="pl-t">Waiting for more replicas costs latency</title>
<desc id="pl-d">Waiting for one replica takes 2 model milliseconds but may be stale. Waiting for a majority takes 30 and overlaps with majority writes. Waiting for all takes 90 and is slowed by the slowest replica.</desc>
<g class="dg-mut"><text x="10" y="45">one replica</text><text x="10" y="90">majority (2 of 3)</text><text x="10" y="135">all replicas</text></g>
<rect class="dg-warn" x="160" y="30" width="8" height="22" rx="2"/><rect class="dg-acc" x="160" y="75" width="120" height="22" rx="2"/><rect class="dg-box" x="160" y="120" width="360" height="22" rx="2"/>
<g class="dg-txt"><text x="176" y="46">2 ms: may be stale</text><text x="290" y="91">30 ms: overlaps majority writes</text><text x="530" y="136">90 ms</text></g>
<g class="dg-mut"><text x="170" y="162">the slowest replica sets the pace</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Watch a CP and an AP store handle the same partition, then compare latency for one, majority and all replicas.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Latencies are model numbers, not measurements.</p>',
        'steps': [
            '<strong>Read</strong> <code>store.py</code>. Find the single line that makes the store CP.',
            '<strong>Run</strong> <code>python cap_lab.py</code>. Which client sees errors in CP mode, and why that one?',
            '<strong>Move the partition</strong> to {A, B} | {C}. Predict the CP results first.',
            '<strong>Split into three</strong>: {A} | {B} | {C}. What does CP serve now?',
            '<strong>In AP mode</strong>, make the B-side write happen last. Which value survives? What does that tell you about last-writer-wins?',
            '<strong>Change the latencies</strong> so C is the closest replica. How does the majority latency change?',
        ],
        'code': [
            tested('store.py: three replicas, CP or AP', 'cap_sim/store.py'),
            tested('cap_lab.py', 'cap_sim/cap_lab.py', 'cap_sim/cap_lab'),
            tested('test_cap.py', 'cap_sim/test_cap.py'),
        ],
        'verify': ul('CP: 3 served, 4 refused, nothing lost.', 'AP: 7 served; "renewed" lost after healing.', 'Latency: 2, 30 and 90 model ms for one, majority and all.'),
        'extend': ul('Keep both conflicting versions on healing and print them for a person to resolve.', 'Add replication lag: a read-one right after a write returns the old value.'),
    },
    'scenarios': [
        {'id': 'sc-two-truths', 'title': 'Two truths about one policy', 'industry': 'Insurance', 'kind': 'AP conflict', 'context': 'A policy store replicated across two data centres accepted writes on both sides.', 'architecture': 'Multi-primary replication with last-writer-wins.', 'volume': 'Illustrative.',
         'problem': 'After a network incident, some renewals vanished.', 'symptoms': ul('Customers had confirmations for renewals the system no longer showed.'), 'impact': 'Complaints and manual repair.',
         'investigation': ol('Found writes on both sides during the incident.', 'Merge kept the later timestamp.'), 'root_cause': 'AP behaviour with last-writer-wins on data that needed consistency.', 'mitigation': 'Rebuilt from audit logs.',
         'solution': 'Policy status writes require a majority across three sites; the minority side refuses and clients retry. Read-heavy, low-risk data stays AP.',
         'steps': ol('Classify data by cost of conflict.', 'Majority writes for critical data.', 'Retry on refusal.'), 'code': tested('CP versus AP', 'cap_sim/store.py'),
         'alternatives': ul('Single primary with failover.'), 'tradeoffs': 'Errors on the minority side.', 'validation': 'Partition test: no lost writes.', 'monitoring': 'Refused writes, conflicts merged.',
         'interview': '"Last-writer-wins means someone else\'s write loses."'},
        {'id': 'sc-acks', 'title': 'Messages acknowledged, then gone', 'industry': 'Retail', 'kind': 'Kafka settings', 'context': 'Producers used acks=1 for speed.', 'architecture': 'Kafka topic with replication factor 3.', 'volume': 'Illustrative.',
         'problem': 'After a broker failure, some orders were missing downstream.', 'symptoms': ul('Producer logs showed success.'), 'impact': 'Missing orders in the warehouse.',
         'investigation': ol('The leader acknowledged before followers copied the messages, then failed.'), 'root_cause': 'Acknowledgement from one replica only.', 'mitigation': 'Replayed from the source.',
         'solution': 'Producers use acks=all and the topic sets min.insync.replicas=2, so a write is acknowledged only when at least two replicas have it.',
         'steps': ol('Set acks=all.', 'Set min.insync.replicas=2.', 'Enable idempotent producers.'), 'code': snippet('Producer and topic settings', '''# producer
acks=all
enable.idempotence=true
# topic
replication.factor=3
min.insync.replicas=2''', 'text'),
         'alternatives': ul('Accept loss for low-value telemetry.'), 'tradeoffs': 'Higher write latency; writes refused if too few replicas are in sync.', 'validation': 'Kill the leader in a test.', 'monitoring': 'Under-replicated partitions.',
         'interview': '"Acknowledged by one is not the same as saved."'},
        {'id': 'sc-replica-dash', 'title': 'The dashboard that disagreed with itself', 'industry': 'Banking', 'kind': 'PACELC', 'context': 'A dashboard read from the nearest replica for speed.', 'architecture': 'Primary with asynchronous replicas.', 'volume': 'Illustrative.',
         'problem': 'Totals differed between refreshes.', 'symptoms': ul('Refreshes hit different replicas with different lag.'), 'impact': 'Loss of trust.',
         'investigation': ol('Measured replica lag.'), 'root_cause': 'Read-one from lagging replicas.', 'mitigation': 'Pinned to one replica.',
         'solution': 'Finance figures read from the primary or a replica confirmed caught up to a known position; exploratory views keep nearest-replica reads.',
         'steps': ol('Classify views.', 'Route critical reads.', 'Show data freshness on screen.'), 'code': tested('Latency by replicas waited for', 'cap_sim/store.py'),
         'alternatives': ul('Session-sticky replicas.'), 'tradeoffs': 'Higher latency for critical views.', 'validation': 'No contradictions across refreshes.', 'monitoring': 'Replica lag.',
         'interview': '"Fast and fresh are different promises."'},
    ],
    'questions': [
        Q(1, 'E', 'partial', 'Conceptual', 'What is partial failure and why does it make distributed systems hard?', 'Some parts.', 'Some machines or links fail while others continue. A caller often cannot tell a slow machine from a dead one, so it must decide without knowing.', 'Uncertainty is the core difficulty.', 'Timeouts and retries.', 'Assuming failures are total.', 'Slow or dead looks the same.'),
        Q(2, 'E', 'cap', 'Multiple choice', 'What does CAP say?', 'During a partition.', 'During a network partition, a replicated system cannot be both fully consistent and fully available.', 'Only during partitions.', 'None.', '"Pick any two of three at all times."', 'Partition forces a choice.', '#concepts',
          options=['During a partition, it cannot be both fully consistent and available', 'You can choose any two of three at all times', 'Distributed systems cannot be consistent', 'Partitions never happen in practice'], answer=0),
        Q(3, 'E', 'quorum', 'Conceptual', 'What is a majority quorum with three replicas, and why use it?', 'Two of three.', 'Two replicas. Any two majorities overlap, so majority writes and majority reads always share a replica with the latest acknowledged write.', 'Overlap guarantees freshness.', 'Read and write all.', 'Reading one after writing one.', 'Majorities overlap.'),
        Q(4, 'E', 'pacelc', 'Conceptual', 'What does PACELC add to CAP?', 'Else.', 'That without a partition there is still a trade-off between latency and consistency: waiting for more replicas is slower but more consistent.', 'The everyday trade-off.', 'None.', 'Thinking trade-offs only exist during failures.', 'Else: latency or consistency.'),
        Q(5, 'I', 'sql', 'SQL', 'Given replica_lag(replica, lag_seconds), write a query listing replicas safe for a dashboard that tolerates at most 5 seconds of staleness, fastest-catching-up first.', 'Filter.', 'SELECT replica, lag_seconds\nFROM replica_lag\nWHERE lag_seconds <= 5\nORDER BY lag_seconds;', 'Route reads by freshness.', 'Read from the primary.', 'Ignoring lag entirely.', 'Freshness is a filter.', '#concepts',
          output="With ('r1', 0.4), ('r2', 12.0), ('r3', 3.1): r1 then r3."),
        Q(6, 'I', 'coding', 'Coding', 'Write a function overlaps(n, r, w) that returns True when every read quorum of size r must overlap every write quorum of size w among n replicas.', 'r + w > n.', 'def overlaps(n, r, w):\n    return r + w > n', 'Pigeonhole: the sets cannot be disjoint.', 'Weighted quorums.', 'Using >= instead of >.', 'R + W > N.', '#concepts',
          output='overlaps(3, 2, 2) is True; overlaps(3, 1, 1) is False; overlaps(5, 3, 3) is True.'),
        Q(7, 'I', 'minority', 'Debugging', 'In the CP lab, why does node A refuse even reads during the partition?', 'Stale risk.', 'A cannot reach a majority, so it cannot know whether B and C accepted newer writes. Answering could return a stale value, breaking consistency.', 'Refusing is the consistent choice.', 'Allow stale reads explicitly marked.', 'Assuming reads are always safe.', 'Minority cannot know the latest.', '#lab'),
        Q(8, 'I', 'lww', 'Scenario', 'Why is last-writer-wins risky for policy status?', 'Lost writes.', 'It silently discards one side\'s acknowledged write and depends on clocks agreeing. A renewal confirmed to a customer can disappear.', 'Conflicts must be visible.', 'Keep both versions; CP for critical data.', 'Using LWW for money or status.', 'LWW loses someone\'s write.', '#lab'),
        Q(9, 'A', 'kafka', 'Technology selection', 'Which Kafka settings make an acknowledged message survive a broker failure?', 'acks and ISR.', 'Producer acks=all with idempotence enabled, topic replication factor 3 and min.insync.replicas=2. Writes are refused when fewer than two replicas are in sync, which is the CP choice.', 'Durability over availability.', 'acks=1 for low-value data.', 'acks=1 for business events.', 'All in-sync replicas, at least two.', '#concepts'),
        Q(10, 'A', 'per-op', 'Scenario', 'Why is calling a product "CP" or "AP" misleading?', 'Settings.', 'Most products let you choose per request or per table: consistency levels, write and read concerns, acks, synchronous replication. Behaviour depends on those settings.', 'Choices are per operation.', 'Document settings per dataset.', 'Choosing a product by a label.', 'Settings decide, not names.', '#concepts'),
        Q(11, 'A', 'merge', 'Architecture design', 'You must accept writes on both sides of a partition. How do you avoid losing data?', 'Merge design.', 'Use data that merges by design (counters, sets, append-only events), or keep conflicting versions for resolution, and avoid last-writer-wins for important fields. Record conflicts and review them.', 'AP needs a merge plan.', 'Route writes for one key to one home region.', 'Relying on clocks to pick winners.', 'Merge, do not overwrite.', '#concepts'),
        Q(12, 'A', 'pipeline', 'Scenario', 'Your CDC pipeline reads from an AP database. What should you expect and handle?', 'Conflicts in the feed.', 'Changes may arrive from different replicas, out of order, or as conflicting versions later resolved. Use keys and versions, upserts by key and version, and reconciliation against the resolved state.', 'Inherit and handle source choices.', 'Read from a single primary if available.', 'Assuming a single ordered history.', 'Version-aware upserts.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design replication settings for a three-site claims platform: claim status, claim documents and web analytics.', 'Per data.', 'Claim status: majority writes and reads across three sites (CP). Documents: write to two sites before acknowledging, read from nearest with a version check. Analytics: write locally, replicate asynchronously (AP). Document the cost of errors for each.', 'Settings follow the cost of being wrong.', 'One setting for all.', 'Same strong settings for analytics.', 'Per dataset, by cost of error.', '#concepts'),
        Q(14, 'X', 'timeouts', 'Open-ended', 'How do timeouts interact with consistency in distributed calls?', 'Unknown outcome.', 'A timeout does not mean failure: the write may have succeeded. Retrying without idempotency can duplicate it; not retrying can lose it. Use idempotency keys and check status before deciding.', 'Unknown is a third outcome.', 'Exactly-once mechanisms where available.', 'Treating timeouts as failures.', 'Timeout means unknown.', '#concepts'),
        Q(15, 'X', 'measure', 'Scenario', 'How would you test that a store behaves as configured during partitions?', 'Inject faults.', 'In a test environment, cut network links between replicas while running scripted writes and reads, then check for refused requests, divergent reads and lost acknowledged writes after healing, as the lab does in miniature. Tools such as Jepsen do this rigorously.', 'Prove behaviour, do not assume it.', 'Vendor documentation alone.', 'Testing only the happy path.', 'Partition, operate, verify.', '#lab'),
    ],
    'mistakes': [
        M('"Pick two of three"', 'A catchy slogan.', 'Misleading design debates.', 'CAP is about behaviour during partitions.', 'None.'),
        M('Ignoring the else', 'Partitions are rare.', 'Stale reads every day.', 'Choose latency or consistency per operation.', 'None.'),
        M('Last-writer-wins on important data', 'Simple merging.', 'Silently lost writes.', 'Majority writes or explicit merges.', 'Low-value data.'),
        M('Labelling products CP or AP', 'Convenient.', 'Settings ignored.', 'Document settings per dataset.', 'None.')],
    'decision': {'intro': 'Which side of the trade-off?', 'rows': [
        ('Payments, policy status', 'Consistency: majority quorums', 'Two truths cost more than errors.'),
        ('Clickstream, metrics', 'Availability: local writes', 'Small staleness is cheap.'),
        ('Low-latency reads, tolerant users', 'Read one', 'Fast; may be stale.'),
        ('Fresh reads needed', 'Read majority or primary', 'Overlaps acknowledged writes.'),
        ('Business events in Kafka', 'acks=all, min.insync.replicas=2', 'Acknowledged means replicated.')]},
    'assessment': {
        'quiz': [
            Z('CP', 'How many of seven requests did CP refuse in the lab?', ['4', '0', '3', '7'], 'All requests at A.'),
            Z('AP', 'Which value was lost after AP healed?', ['renewed', 'cancelled', 'lapsed', 'new'], 'Last-writer-wins kept cancelled.'),
            Z('Major', 'Model latency for a majority read?', ['30 ms', '2 ms', '90 ms', '60 ms'], 'Second closest replica.'),
            Z('Overlap', 'Which combination guarantees overlap with 3 replicas?', ['R=2, W=2', 'R=1, W=1', 'R=1, W=2', 'R=2, W=1'], 'R + W > N.'),
            Z('Else', 'What does the "else" in PACELC choose between?', ['Latency and consistency', 'Availability and partitions', 'Cost and speed', 'Reads and writes'], 'No partition.'),
            Z('Timeout', 'What does a timeout tell you about a write?', ['Its outcome is unknown', 'It failed', 'It succeeded', 'It was duplicated'], 'Maybe it happened.')],
        'assignment': '<p>For three datasets in a system you know, state the cost of a stale read and of a lost write, choose CP or AP behaviour during partitions and a read/write quorum in normal operation, and name the product settings that implement it. Extend the lab to show one of your choices.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: cost analysis 3, choices with reasons 3, settings 2, lab extension 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Partial failure: slow and dead look alike.', 'CAP: during a partition, refuse or diverge.', 'PACELC: else, latency or consistency.', 'R + W > N for overlapping quorums.', 'Choose per dataset by the cost of being wrong.'],
        'terms': [('Partition', 'Running machines that cannot communicate.'), ('Replica', 'A copy on another machine.'), ('Quorum', 'Replicas that must respond.'), ('Linearizability', 'Every read sees the latest write.'), ('Last-writer-wins', 'Keep the later timestamp, discard the other.')],
        'configs': [('acks', 'all', 'Kafka producer'), ('min.insync.replicas', '2', 'Kafka topic'), ('consistency level', 'QUORUM or ONE', 'Cassandra per request')],
        'practices': ['Timeouts on every call.', 'Idempotent retries.', 'Test with injected partitions.'],
        'talking': ['Last-writer-wins means someone else\'s write loses.', 'Acknowledged by one is not the same as saved.', 'Fast and fresh are different promises.']},
    'references': [
        {'title': 'Gilbert and Lynch: Brewer\'s conjecture and the feasibility of consistent, available, partition-tolerant web services', 'url': 'https://www.cs.princeton.edu/courses/archive/spr22/cos418/papers/cap.pdf', 'version': '2002', 'note': 'The formal CAP result.'},
        {'title': 'Abadi: Consistency tradeoffs in modern distributed database system design', 'url': 'https://www.cs.umd.edu/~abadi/papers/abadi-pacelc.pdf', 'version': '2012', 'note': 'PACELC.'},
        {'title': 'Apache Cassandra: Dynamo architecture', 'url': 'https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html', 'version': 'latest', 'note': 'Tunable consistency and quorums.'},
        {'title': 'Jepsen: consistency models', 'url': 'https://jepsen.io/consistency', 'version': 'current', 'note': 'A map of consistency models, used in the next chapter.'}],
}
