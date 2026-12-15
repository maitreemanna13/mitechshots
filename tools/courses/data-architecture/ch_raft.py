"""Chapter: leader election and consensus, Raft and Paxos concepts (Module 9).

Original explanations, examples and diagrams. Tested code: tools/course_code/raft. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'consensus-raft-paxos',
    'title': 'Leader Election and Consensus: Raft and Paxos Concepts',
    'description': 'How a group of machines agrees on one leader and one ordered log despite failures, traced step by step '
                   'in a small Raft model.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). A teaching model of Raft; real systems add timers, persistence and more.',
    'lab_minutes': 50,
    'prerequisites': ['Distributed system fundamentals, Consistency models, Replication (this module).'],
    'objectives': [
        'Explain why distributed systems need consensus and where data platforms use it.',
        'Describe Raft\'s terms, elections and the up-to-date log rule.',
        'Trace log replication and the majority commit rule.',
        'Explain what happens to an old leader and its uncommitted entries after a partition.',
        'Relate Paxos to Raft at the level of ideas.',
    ],
    'why': '<p>Every Kafka cluster needs one controller, and every Kubernetes cluster needs one agreed view of its state. A replicated database needs one primary and one order of writes. If two machines both believe they are the leader, two histories appear and data is lost, which is the "two truths" problem from the first chapter. Consensus protocols such as Raft and Paxos solve this with majorities and a few strict rules.</p>'
           '<p>The lab runs a five-node Raft model through a partition. The old leader on the minority side keeps accepting a claim update that can never commit. The majority elects a new leader and commits "claim 7 paid". After healing, a node with an out-of-date log is refused votes for exactly that reason. A new leader commits a no-op entry from its own term. Every node ends with the same log, every committed entry survives, and the old leader\'s two uncommitted entries are discarded.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'Senior Data Engineer'],
    'outcomes': ['A working mental model of Raft.', 'The ability to reason about leader failover.', 'Informed use of systems built on consensus.'],
    'concepts': {
        'simple': ul(
            '<strong>Consensus</strong>: several machines agreeing on one value or one ordered list, even if some fail.',
            '<strong>Leader</strong>: the machine that decides the order of writes for a while.',
            '<strong>Term</strong>: a numbered period with at most one leader; a new election starts a new term.',
            '<strong>Replicated log</strong>: the ordered list of commands every machine applies in the same order.',
            '<strong>Committed</strong>: an entry stored on a majority, which will never be lost or changed.'),
        'intermediate': '''
<p><strong>Elections.</strong> A follower that hears nothing from a leader becomes a candidate, increases the term and asks for votes. Each node votes at most once per term. A candidate with a majority becomes leader. In the lab, n3 wins term 2 with three of five votes while n1 and n2 are unreachable. A minority can never elect anyone, because two majorities always overlap.</p>
<p><strong>The up-to-date rule.</strong> A node refuses its vote to a candidate whose log is less up to date than its own: older last term, or same last term but shorter. After healing, n2 (last entry from term 1) asks for votes in term 3 and n3, n4 and n5 (last entry from term 2) refuse with "my log is newer". This rule guarantees that any new leader already holds every committed entry.</p>
<p><strong>Replication and commit.</strong> The leader appends a command and sends it to followers; once a majority store it, it is committed and can be applied. n1\'s "claim 7 closed" reached only n1 and n2, so it was never committed and no client should have been told it was saved.</p>''',
        'advanced': '''
<p><strong>Old leaders step down.</strong> After the partition heals, n1 still believes it leads term 1 and tries to append "claim 7 reopened". The first node it meets with a higher term tells it so, and it steps down. Terms act as a logical clock that fences out stale leaders.</p>
<p><strong>Followers copy the leader\'s log.</strong> When the term 4 leader replicates, n1 and n2 find where their logs diverge from the leader\'s and discard everything after that point: the two uncommitted entries from term 1. Real Raft finds the divergence point by stepping back one entry at a time; the model compares directly. Discarding is safe only because those entries were never committed.</p>
<p><strong>Commit only your own term\'s entries by counting.</strong> A new leader cannot declare an older-term entry committed just because a majority now has it; a subtle failure sequence could still overwrite it. It commits an entry from its own term, which commits everything before it. That is why leaders write a no-op entry when elected, as the lab\'s term 4 leader does.</p>''',
        'architect': '''
<p><strong>Where you meet consensus.</strong> Recent Kafka versions run a Raft-based controller quorum (KRaft) for cluster metadata instead of ZooKeeper. Kubernetes stores its state in etcd, which uses Raft. Many databases use consensus for leader election or for every write. You rarely implement it, but you size, place and operate it.</p>
<p><strong>Operating a quorum.</strong> Use an odd number of voters (3 or 5): 5 tolerates two failures, 4 tolerates only one, the same as 3. Spread voters across failure domains. Every write waits for a majority, so voters far apart add latency to every write. Losing a majority stops writes: the system is CP by design.</p>
<p><strong>Paxos in one paragraph.</strong> Paxos, older than Raft, reaches agreement on a single value through two phases. Proposers obtain promises from a majority of acceptors using numbered proposals, then ask them to accept a value, which must be the highest-numbered value already accepted, if any. Multi-Paxos repeats this for a log with a stable leader. Raft was designed to be easier to understand and implement while giving equivalent guarantees: majorities, numbered epochs (terms) and the rule that new leaders must respect what may already be chosen.</p>
<p><strong>Consensus is not free.</strong> Use it for small, critical state (metadata, leadership, configuration, locks), not for bulk data paths where replication with weaker guarantees and reconciliation is cheaper.</p>''',
    },
    'diagrams': [
        {'id': 'timeline', 'title': 'Partition, new leader, healing',
         'caption': 'From the lab: five nodes, terms 1 to 4.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="rf-t rf-d" class="dg">
<title id="rf-t">Raft through a partition</title>
<desc id="rf-d">Term 1: n1 leads and commits two entries on all five nodes. Partition: n1 appends claim 7 closed on n1 and n2, not committed. n3 wins term 2 with three votes and commits claim 7 paid. After healing n1 steps down, n2 is refused votes because its log is older, n4 wins term 4, n1 and n2 discard their uncommitted entries and a no-op commits on all five.</desc>
<rect class="dg-box" x="10" y="20" width="190" height="80" rx="6"/><rect class="dg-warn" x="220" y="20" width="190" height="60" rx="6"/><rect class="dg-acc" x="220" y="90" width="190" height="60" rx="6"/><rect class="dg-box" x="430" y="20" width="200" height="140" rx="6"/>
<g class="dg-txt"><text x="22" y="42">term 1: n1 leads</text><text x="232" y="44">n1 + n2 (minority)</text><text x="232" y="114">term 2: n3, n4, n5</text><text x="442" y="42">healed</text></g>
<g class="dg-mut"><text x="22" y="64">2 entries on 5 of 5</text><text x="22" y="84">committed</text><text x="232" y="136">claim 7 paid: committed</text><text x="232" y="66">claim 7 closed: uncommitted</text>
<text x="442" y="64">n1 meets term 2, steps down</text><text x="442" y="84">n2 refused: log older</text><text x="442" y="104">n4 wins term 4, 5 of 5</text><text x="442" y="124">n1, n2 discard 2 entries</text><text x="442" y="144">no-op commits all</text></g>
<g class="dg-txt"><text x="10" y="200">result: identical logs; committed entries kept; uncommitted ones dropped</text></g></svg>'''},
        {'id': 'rules', 'title': 'The rules that make it safe',
         'caption': 'Each rule closes one way of getting two histories.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="rr-t rr-d" class="dg">
<title id="rr-t">Raft safety rules</title>
<desc id="rr-d">One vote per node per term gives at most one leader per term. Majorities overlap, so a minority cannot elect or commit. The up-to-date rule means a new leader holds all committed entries. Higher terms make old leaders step down. Commit by counting only entries of the current term, hence the no-op.</desc>
<rect class="dg-box" x="10" y="15" width="300" height="46" rx="5"/><rect class="dg-box" x="330" y="15" width="300" height="46" rx="5"/><rect class="dg-acc" x="10" y="72" width="300" height="46" rx="5"/><rect class="dg-box" x="330" y="72" width="300" height="46" rx="5"/><rect class="dg-box" x="10" y="129" width="620" height="46" rx="5"/>
<g class="dg-txt"><text x="22" y="35">one vote per node per term</text><text x="342" y="35">majorities overlap</text><text x="22" y="92">voters refuse older logs</text><text x="342" y="92">higher term: step down</text><text x="22" y="149">count only your own term\'s entries; write a no-op when elected</text></g>
<g class="dg-mut"><text x="22" y="53">one leader per term</text><text x="342" y="53">minority cannot elect or commit</text><text x="22" y="110">new leader has all committed entries</text><text x="342" y="110">stale leaders are fenced out</text><text x="22" y="167">older entries commit with it</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Trace elections, replication and recovery in a five-node Raft model through a partition.',
        'setup': '<p>Python 3.10 or later. Nothing to install. The model is a teaching simplification: no timers, heartbeats, persistence or membership changes.</p>',
        'steps': [
            '<strong>Read</strong> <code>raft.py</code>. Find the up-to-date check and the own-term commit check.',
            '<strong>Run</strong> <code>python raft_lab.py</code> and match each event line to a rule in the diagram.',
            '<strong>Delete the up-to-date check</strong> and rerun. Can n2 win? What happens to "claim 7 paid"?',
            '<strong>Partition 3 | 2 differently</strong>: put n1 with n3 and n4. Predict who can lead.',
            '<strong>Use four nodes</strong>. Partition 2 | 2. Can either side elect a leader?',
            '<strong>Remove the no-op</strong> after the term 4 election. What is n1\'s commit index, and why?',
        ],
        'code': [
            tested('raft.py: elections and replication', 'raft/raft.py'),
            tested('raft_lab.py', 'raft/raft_lab.py', 'raft/raft_lab'),
            tested('test_raft.py', 'raft/test_raft.py'),
        ],
        'verify': ul('Minority append: 2 of 5, not committed.', 'n2 refused twice: first already-voted, then older log.', 'n4 wins term 4; n1 and n2 discard two entries.', 'All logs identical and every committed entry kept.'),
        'extend': ul('Add a heartbeat step that lets followers detect leader loss by a counter.', 'Implement single-decree Paxos for one value with three acceptors and compare the messages.'),
    },
    'scenarios': [
        {'id': 'sc-split-brain', 'title': 'Two primaries after a network blip', 'industry': 'Insurance', 'kind': 'Split brain', 'context': 'A home-grown failover script promoted a standby when it lost contact with the primary.', 'architecture': 'Primary and standby, no quorum.', 'volume': 'Illustrative.',
         'problem': 'Both machines accepted writes for several minutes.', 'symptoms': ul('Conflicting policy updates.'), 'impact': 'Manual reconciliation.',
         'investigation': ol('The old primary had never stopped.'), 'root_cause': 'Failover without consensus or fencing.', 'mitigation': 'Stopped one node, merged by hand.',
         'solution': 'Failover decided by a three-member consensus group (for example etcd-based tooling) with fencing: the old primary loses its lease and refuses writes.',
         'steps': ol('Use a quorum for leader decisions.', 'Fence old leaders with terms or leases.', 'Test with partitions.'), 'code': tested('Terms fence old leaders', 'raft/raft.py'),
         'alternatives': ul('Managed database failover.'), 'tradeoffs': 'An extra component to run.', 'validation': 'Partition test: one writer.', 'monitoring': 'Leader changes and term numbers.',
         'interview': '"Losing contact is not proof the other side is dead."'},
        {'id': 'sc-even', 'title': 'Four voters, no progress', 'industry': 'Retail', 'kind': 'Quorum sizing', 'context': 'A metadata quorum had four voters split across two sites.', 'architecture': 'Two voters per site.', 'volume': 'Illustrative.',
         'problem': 'A link failure between sites stopped all metadata writes.', 'symptoms': ul('Neither side had a majority.'), 'impact': 'Cluster changes blocked.',
         'investigation': ol('Counted voters per side.'), 'root_cause': 'Even voter count across two sites.', 'mitigation': 'Restored the link.',
         'solution': 'Five voters across three sites (2, 2, 1), so any one site can fail and the other two still form a majority.',
         'steps': ol('Odd voter count.', 'Three failure domains.', 'Test site loss.'), 'code': snippet('Majorities by voter count', '''voters  majority  failures tolerated
3       2         1
4       3         1
5       3         2''', 'text'),
         'alternatives': ul('A lightweight tie-breaker voter in a third site.'), 'tradeoffs': 'A third site.', 'validation': 'Site failure drill.', 'monitoring': 'Quorum health.',
         'interview': '"Four voters buy you nothing over three."'},
        {'id': 'sc-acked', 'title': 'Acknowledged before committed', 'industry': 'Banking', 'kind': 'Commit semantics', 'context': 'A service told clients "saved" when the leader stored a write locally.', 'architecture': 'Consensus-replicated store.', 'volume': 'Illustrative.',
         'problem': 'After a leader failure some confirmed writes were missing.', 'symptoms': ul('Writes acknowledged during a partition.'), 'impact': 'Customer complaints.',
         'investigation': ol('Compared acknowledgements with committed log entries.'), 'root_cause': 'Acknowledging before majority commit.', 'mitigation': 'Replayed from client logs.',
         'solution': 'Acknowledge only after commit; clients retry with idempotency keys on timeout.',
         'steps': ol('Ack after commit.', 'Idempotent retries.', 'Test leader failure.'), 'code': tested('Commit rule', 'raft/raft.py'),
         'alternatives': ul('Synchronous replication with explicit quorum.'), 'tradeoffs': 'Higher write latency.', 'validation': 'No acked write lost in tests.', 'monitoring': 'Uncommitted entries discarded.',
         'interview': '"Stored on one machine is not committed."'},
    ],
    'questions': [
        Q(1, 'E', 'why', 'Conceptual', 'Why do distributed systems need consensus?', 'One truth.', 'To agree on one leader and one order of operations despite failures, so there are never two conflicting histories.', 'Prevents split brain.', 'A single machine (no fault tolerance).', 'Failover scripts without quorum.', 'Agree on one history.'),
        Q(2, 'E', 'term', 'Multiple choice', 'What is a term in Raft?', 'Epoch.', 'A numbered period that starts with an election and has at most one leader.', 'Terms fence stale leaders.', 'None.', 'Thinking terms are wall-clock time.', 'Numbered leadership periods.', '#concepts',
          options=['A numbered period with at most one leader', 'A timeout in seconds', 'A log entry', 'A node identifier'], answer=0),
        Q(3, 'E', 'commit', 'Conceptual', 'When is a log entry committed in Raft?', 'Majority.', 'When the leader of its term has stored it on a majority of nodes; it will then never be lost or changed.', 'Majority survives failures.', 'All nodes (slower, less available).', 'Treating the leader\'s local write as committed.', 'Stored on a majority.'),
        Q(4, 'E', 'odd', 'Conceptual', 'Why use an odd number of voters?', 'Tolerance.', 'Adding a fourth voter to three raises the majority to three without tolerating more failures; five tolerates two.', 'Odd counts are efficient.', 'Tie-breaker voters.', 'Even voter counts across two sites.', 'Odd voters, separate domains.'),
        Q(5, 'I', 'sql', 'SQL', 'Given leader_events(cluster, term, leader, at), list clusters with more than 3 leader changes in a day, as a stability check.', 'Count terms.', 'SELECT cluster, date(at) AS day, count(DISTINCT term) AS elections\nFROM leader_events\nGROUP BY cluster, date(at)\nHAVING count(DISTINCT term) > 3;', 'Frequent elections signal trouble.', 'Alert on term increases per hour.', 'Ignoring leader churn.', 'Watch the term counter.', '#concepts',
          output="With 5 terms on 2026-12-14 for kraft-a and 1 for kraft-b: ('kraft-a', '2026-12-14', 5)."),
        Q(6, 'I', 'coding', 'Coding', 'Write up_to_date(candidate_last, voter_last) where each is (last_term, length), returning True if the candidate\'s log is at least as up to date as the voter\'s.', 'Compare term, then length.', 'def up_to_date(candidate_last, voter_last):\n    return candidate_last >= voter_last   # tuples compare term first, then length', 'Higher last term wins; equal term, longer wins.', 'Spell out the comparison for clarity.', 'Comparing length only.', 'Term first, then length.', '#lab',
          output='up_to_date((1, 4), (2, 3)) is False; up_to_date((2, 3), (1, 4)) is True; up_to_date((2, 3), (2, 3)) is True.'),
        Q(7, 'I', 'minority', 'Debugging', 'During a partition the old leader on the minority side keeps accepting writes. What happens to them?', 'Never committed.', 'They cannot reach a majority, so they are never committed; after healing the old leader steps down and the entries are discarded when it copies the new leader\'s log. Clients must not have been told they were saved.', 'Uncommitted means unsafe.', 'Leader leases to stop accepting earlier.', 'Acknowledging before commit.', 'Minority writes vanish.', '#lab'),
        Q(8, 'I', 'noop', 'Scenario', 'Why does a new Raft leader write a no-op entry?', 'Own-term commit.', 'A leader may only commit by counting entries from its own term. Committing a no-op from its term also commits all earlier entries, so it can safely serve reads and report the commit point.', 'A subtle safety rule.', 'Wait for a real client write.', 'Counting old-term entries as committed.', 'Commit something of your own.', '#lab'),
        Q(9, 'A', 'kraft', 'Technology selection', 'How does consensus show up when you run Kafka today?', 'KRaft.', 'Recent Kafka versions run a Raft-based controller quorum (KRaft) that stores cluster metadata. You choose the number and placement of controllers (typically 3 or 5 across failure domains); losing a majority stops metadata changes such as leader elections for partitions.', 'Operate the quorum carefully.', 'Older ZooKeeper-based deployments.', 'Running a single controller in production.', 'Odd controllers across domains.', '#concepts'),
        Q(10, 'A', 'latency', 'Scenario', 'Voters are placed in three regions far apart. What is the cost?', 'Every write waits.', 'Every commit waits for a majority, so each write waits for at least one remote region. That gives regional fault tolerance at the cost of write latency. Place voters to balance the two.', 'Geography is latency.', 'Two voters close, one far.', 'Expecting local latency with global quorums.', 'Quorum distance is write latency.', '#concepts'),
        Q(11, 'A', 'paxos', 'Conceptual', 'Summarise Paxos and how Raft relates to it.', 'Promises and accepts.', 'Paxos agrees on a value in two phases: obtain promises from a majority for a numbered proposal, then ask them to accept a value, which must be the highest-numbered one already accepted, if any. Multi-Paxos extends this to a log with a stable leader. Raft gives equivalent safety with terms, elections and log rules designed to be easier to understand.', 'Same foundations: majorities and numbering.', 'Zab in ZooKeeper.', 'Thinking they solve different problems.', 'Majorities plus numbering.', '#concepts'),
        Q(12, 'A', 'fencing', 'Scenario', 'An external lock service grants leadership to a job, but the old holder pauses for a long time and then writes. How do you stop it?', 'Fencing tokens.', 'Issue an increasing token (like a term) with each lock grant and make the storage reject writes with a token lower than the highest seen. A paused old holder then cannot write.', 'Terms as fences.', 'Short leases with checks before writes.', 'Trusting lock expiry alone.', 'Reject stale tokens.', '#concepts'),
        Q(13, 'X', 'when', 'Architecture design', 'Which parts of a data platform should use consensus-backed storage, and which should not?', 'Small critical state.', 'Use it for cluster metadata, leadership, configuration, schema registries and coordination. Do not route bulk data through it; use replication with appropriate acknowledgement and reconciliation instead.', 'Consensus is expensive per write.', 'A database with consensus per row for small tables.', 'Putting bulk events through etcd.', 'Consensus for control, not for volume.', '#concepts'),
        Q(14, 'X', 'testing', 'Open-ended', 'How would you convince yourself a consensus-based system behaves correctly under failure?', 'Fault injection.', 'Run controlled partitions, crashes and clock pauses while recording operations, then check the history for lost acknowledged writes and two leaders in one term. Use published analyses (such as Jepsen reports) and the system\'s own tests.', 'Prove with histories.', 'Formal specifications such as TLA+.', 'Testing only clean shutdowns.', 'Break it on purpose.', '#lab'),
        Q(15, 'X', 'sizing', 'Scenario', 'Design the voter layout for a controller quorum that must survive the loss of any one of three zones.', 'Spread.', 'Five voters spread 2, 2, 1 (or three voters 1, 1, 1) across the zones, so any single zone loss leaves a majority. Consider latency between zones and maintenance: with three voters, one in maintenance plus one failure stops progress.', 'Failures plus maintenance.', 'Seven voters for more slack.', 'All voters in one zone.', 'Odd, spread, with slack for maintenance.', '#concepts'),
    ],
    'mistakes': [
        M('Failover without quorum', 'A script is simple.', 'Two primaries.', 'Consensus plus fencing.', 'Managed services that do this.'),
        M('Even voter counts', 'Symmetry looks tidy.', 'No extra tolerance; splits stall.', 'Odd counts across domains.', 'With a tie-breaker.'),
        M('Acknowledging before commit', 'Lower latency.', 'Lost confirmed writes.', 'Ack after majority.', 'Explicitly lossy telemetry.'),
        M('Bulk data through consensus', 'Strong guarantees everywhere.', 'Slow writes.', 'Consensus for control state only.', 'Small critical tables.')],
    'decision': {'intro': 'What does this need?', 'rows': [
        ('Cluster metadata and leadership', 'Consensus quorum (3 or 5)', 'One truth.'),
        ('Failover of a database', 'Quorum-based tooling with fencing', 'No split brain.'),
        ('Bulk event data', 'Replication with acks', 'Cheaper per write.'),
        ('Distributed locks', 'Consensus store plus fencing tokens', 'Stale holders cannot write.'),
        ('Multi-zone survival', 'Voters spread across zones', 'Any one zone can fail.')]},
    'assessment': {
        'quiz': [
            Z('Minority', 'Was "claim 7 closed" committed?', ['No: it reached 2 of 5', 'Yes', 'Only on n1', 'Later'], 'Minority side.'),
            Z('Refuse', 'Why did n3, n4 and n5 refuse n2 in term 3?', ['Their logs were newer', 'They had already voted', 'They were unreachable', 'n2 had a higher term'], 'Up-to-date rule.'),
            Z('Step', 'What did n1 do when it met term 2?', ['Stepped down', 'Kept leading', 'Started term 5', 'Deleted its log'], 'Higher term wins.'),
            Z('Discard', 'How many entries did n1 discard?', ['2', '0', '1', '4'], 'Closed and reopened.'),
            Z('Noop', 'Why did n4 append a no-op?', ['To commit an entry of its own term', 'To test the network', 'To delete old entries', 'For logging'], 'Own-term commit rule.'),
            Z('Voters', 'How many failures do five voters tolerate?', ['2', '1', '3', '0'], 'Majority is three.')],
        'assignment': '<p>Extend the Raft model with one failure scenario of your own (for example a leader crash right after replicating to a minority). Predict the outcome, run it, and explain each event with the rule that caused it. Then design a controller quorum layout for a platform you know.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: scenario and prediction 3, explanation 4, layout 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['One vote per term; majorities overlap.', 'Voters refuse candidates with older logs.', 'Committed means on a majority.', 'Higher terms make old leaders step down.', 'New leaders commit a no-op of their own term.'],
        'terms': [('Consensus', 'Agreement despite failures.'), ('Term', 'Numbered leadership period.'), ('Replicated log', 'Same commands in the same order.'), ('Commit', 'Stored on a majority.'), ('Fencing', 'Rejecting stale leaders.')],
        'configs': [('voters', '3 or 5', 'Odd, across domains'), ('KRaft controllers', 'Kafka', 'Metadata quorum'), ('etcd members', 'Kubernetes', 'Cluster state')],
        'practices': ['Acknowledge after commit.', 'Monitor elections and terms.', 'Test partitions.'],
        'talking': ['Losing contact is not proof the other side is dead.', 'Four voters buy you nothing over three.', 'Stored on one machine is not committed.']},
    'references': [
        {'title': 'The Raft consensus algorithm', 'url': 'https://raft.github.io/', 'version': 'site', 'note': 'Overview, visualisation and implementations.'},
        {'title': 'Ongaro and Ousterhout: In search of an understandable consensus algorithm', 'url': 'https://raft.github.io/raft.pdf', 'version': 'extended paper', 'note': 'The Raft paper, including the commit rule for earlier terms.'},
        {'title': 'Lamport: Paxos made simple', 'url': 'https://lamport.azurewebsites.net/pubs/paxos-simple.pdf', 'version': '2001', 'note': 'Paxos in plain language.'},
        {'title': 'Confluent: KRaft', 'url': 'https://developer.confluent.io/learn/kraft/', 'version': 'current', 'note': 'Kafka\'s Raft-based metadata quorum.'},
        {'title': 'etcd documentation', 'url': 'https://etcd.io/docs/', 'version': 'current', 'note': 'A Raft-based store used by Kubernetes.'}],
}
