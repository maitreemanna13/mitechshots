"""Chapter: consistency models in practice (Module 9).

Original explanations, examples and diagrams. Tested code: tools/course_code/consistency. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'consistency-models',
    'title': 'Consistency Models in Practice',
    'description': 'Linearizable, sequential, session and eventual consistency explained with checked histories and '
                   'lagging replicas, and how version tokens fix stale reads.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). Database features named as documented for PostgreSQL and MongoDB.',
    'lab_minutes': 40,
    'prerequisites': ['Distributed system fundamentals, CAP and PACELC (this module).'],
    'objectives': [
        'Define linearizable, sequential, session and eventual consistency precisely.',
        'Decide which models a small history satisfies.',
        'Recognise read-your-writes and monotonic-read violations in pipelines and dashboards.',
        'Fix session anomalies with version tokens instead of reading everything from the primary.',
        'Choose the weakest model that is still correct for each use.',
    ],
    'why': '<p>Calder Mutual\'s claims loader wrote a row and immediately read it back to check it, and the check sometimes failed. A dashboard sometimes showed a claim as settled and then, on the next refresh, as open again. Nothing was broken. Both read from replicas that lagged behind the primary, and the system only promised to be consistent <em>eventually</em>.</p>'
           '<p>"Consistent" means different things in different systems. The lab checks three short histories against two formal models by trying every possible order. It then runs a loader and a dashboard against two lagging replicas. Plain round-robin reads give 5 failed read-backs and 10 backward steps. Passing a version token with each read removes all 15. Only the loader\'s reads need the primary, because no replica catches up within one tick.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Backend Engineer'],
    'outcomes': ['Precise vocabulary for guarantees.', 'A way to check small histories.', 'A routing pattern for session guarantees.'],
    'concepts': {
        'simple': ul(
            '<strong>Consistency model</strong>: the rules about which values a read may return.',
            '<strong>Linearizable</strong>: the system behaves like one copy; once a write finishes, every later read sees it.',
            '<strong>Sequential</strong>: all clients see operations in one order that respects each client\'s own order, though it may lag behind real time.',
            '<strong>Session guarantees</strong>: promises to one client, such as reading your own writes and never going backwards.',
            '<strong>Eventual consistency</strong>: if writes stop, all copies eventually agree.'),
        'intermediate': '''
<p><strong>Histories make models concrete.</strong> A history lists operations with start and end times. A model allows a history if the operations can be put in one order where every read returns the latest write before it, and the order respects certain constraints. For linearizability the constraint is real time: if one operation ends before another starts, it comes first. For sequential consistency it is only each client\'s own order.</p>
<p><strong>The lab\'s three histories.</strong> H1: a read that overlaps a write may see the new value; it is linearizable. H2: client 2 reads 1 after client 1\'s write of 2 has finished. That is not linearizable, but it is sequential, since client 2\'s read can be placed before the second write. H3: client 2 reads 2 and then 1. No order makes that legal for a single register written 1 then 2, so it fails both.</p>
<p><strong>Why it matters for data work.</strong> H2 is what a lagging replica produces. H3 is what a load balancer produces when it sends consecutive reads to replicas with different lag.</p>''',
        'advanced': '''
<p><strong>Session guarantees are what users notice.</strong> <em>Read your writes</em>: after I write, my reads see it. <em>Monotonic reads</em>: once I have seen a version, I never see an older one. <em>Monotonic writes</em> and <em>writes follow reads</em> complete the set. Together they give each client a sensible view without forcing all clients onto the primary.</p>
<p><strong>Version tokens.</strong> The client keeps the newest version it has written or seen: a log position, a commit timestamp or a row version. A read goes to any replica at or beyond that version, and to the primary if none is. In the lab, the loader\'s read-backs all go to the primary, because both replicas lag by more than one tick. The dashboard never needs the primary: it simply avoids the replica that is behind what it already showed. Violations drop from 5 and 10 to zero.</p>
<p><strong>Eventual is a liveness promise only.</strong> It says copies agree <em>after</em> writes stop. In the lab, they agree 8 ticks after the last write, the slowest lag. It promises nothing about what you read meanwhile; session guarantees and tokens fill that gap.</p>''',
        'architect': '''
<p><strong>Choose the weakest correct model.</strong> Stronger models cost latency and availability (the previous chapter). Linearizable for uniqueness and money movements, such as allocating a policy number or debiting an account. Session guarantees for user-facing views and pipeline read-backs. Eventual for analytics copies, caches and search indexes, with freshness shown to users.</p>
<p><strong>Databases give you tokens.</strong> PostgreSQL exposes write-ahead-log positions: the primary reports its current position, and a standby reports how far it has replayed, so an application can route reads accordingly. MongoDB offers causally consistent sessions that carry cluster times between operations. Use these rather than inventing your own clocks.</p>
<p><strong>Pipelines are clients too.</strong> A job that writes a staging table on one connection and reads it on another may hit a replica. A downstream job triggered by "upstream finished" may read a copy that has not caught up. Pass positions or versions along with completion signals, or read from the primary for checks.</p>
<p><strong>Analytics and transactions differ.</strong> Warehouses and lakehouses usually offer snapshot reads of committed table versions. Reading a specific table version gives a repeatable view for a whole job, a form of consistency that suits batch work well.</p>''',
    },
    'diagrams': [
        {'id': 'histories', 'title': 'Three histories, two models',
         'caption': 'From the lab, checked by trying every order of the operations.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="ch-t ch-d" class="dg">
<title id="ch-t">Histories against consistency models</title>
<desc id="ch-d">H1, a read overlapping a write: linearizable and sequential. H2, a stale read after a finished write: not linearizable but sequential. H3, reads going backwards from 2 to 1: neither.</desc>
<g class="dg-txt"><text x="10" y="26">history</text><text x="380" y="26">linearizable</text><text x="510" y="26">sequential</text></g>
<g class="dg-mut"><text x="10" y="66">H1: read overlaps the write</text><text x="10" y="116">H2: stale read after a finished write</text><text x="10" y="166">H3: reads go backwards, 2 then 1</text></g>
<rect class="dg-acc" x="385" y="48" width="80" height="26" rx="3"/><rect class="dg-acc" x="510" y="48" width="80" height="26" rx="3"/>
<rect class="dg-warn" x="385" y="98" width="80" height="26" rx="3"/><rect class="dg-acc" x="510" y="98" width="80" height="26" rx="3"/>
<rect class="dg-warn" x="385" y="148" width="80" height="26" rx="3"/><rect class="dg-warn" x="510" y="148" width="80" height="26" rx="3"/>
<g class="dg-txt"><text x="410" y="66">yes</text><text x="537" y="66">yes</text><text x="414" y="116">no</text><text x="537" y="116">yes</text><text x="414" y="166">no</text><text x="541" y="166">no</text></g></svg>'''},
        {'id': 'tokens', 'title': 'Version tokens route reads',
         'caption': 'From the lab. Replicas lag 3 and 8 ticks behind the primary.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="vt-t vt-d" class="dg">
<title id="vt-t">Routing reads with version tokens</title>
<desc id="vt-d">A client keeps the newest version it wrote or saw. The router sends a read to a replica at or beyond that version, else to the primary. Round-robin: 5 failed read-backs and 10 backward steps. With tokens: none; the loader reads 5 times from the primary, the dashboard never.</desc>
<rect class="dg-box" x="10" y="70" width="130" height="60" rx="6"/><rect class="dg-acc" x="180" y="70" width="140" height="60" rx="6"/>
<rect class="dg-box" x="360" y="20" width="120" height="40" rx="6"/><rect class="dg-box" x="360" y="80" width="120" height="40" rx="6"/><rect class="dg-box" x="360" y="140" width="120" height="40" rx="6"/>
<g class="dg-line"><line x1="140" y1="100" x2="180" y2="100"/><line x1="320" y1="90" x2="360" y2="40"/><line x1="320" y1="100" x2="360" y2="100"/><line x1="320" y1="110" x2="360" y2="160"/></g>
<g class="dg-txt"><text x="22" y="95">client</text><text x="192" y="95">router</text><text x="372" y="45">R1: lag 3</text><text x="372" y="105">R2: lag 8</text><text x="372" y="165">primary</text></g>
<g class="dg-mut"><text x="22" y="115">keeps a token</text><text x="192" y="115">replica &gt;= token?</text>
<text x="500" y="70">round-robin:</text><text x="500" y="90">15 violations</text><text x="500" y="125">tokens:</text><text x="500" y="145">0 violations</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Check histories against consistency models and remove session anomalies with version tokens.',
        'setup': '<p>Python 3.10 or later. Nothing to install. The checker tries every order, so keep histories to about eight operations.</p>',
        'steps': [
            '<strong>Read</strong> <code>checker.py</code>. What is the only difference between the two model functions?',
            '<strong>Run</strong> <code>python consistency_lab.py</code> and explain each row of part 1 in a sentence.',
            '<strong>Write H4</strong>: two clients each write and then read the other\'s value. Is it sequential? Linearizable?',
            '<strong>Change the lags</strong> to 1 and 2. How many loader reads still need the primary?',
            '<strong>Remove the token</strong> from the dashboard but keep sticky routing to R1. Do backward steps disappear?',
            '<strong>Add a third replica</strong> with lag 20 and find when all copies agree.',
        ],
        'code': [
            tested('checker.py: brute-force model checks', 'consistency/checker.py'),
            tested('replicas.py: lagging replicas and routing', 'consistency/replicas.py'),
            tested('consistency_lab.py', 'consistency/consistency_lab.py', 'consistency/consistency_lab'),
            tested('test_consistency.py', 'consistency/test_consistency.py'),
        ],
        'verify': ul('H1 both, H2 sequential only, H3 neither.', 'Round-robin: 5 loader misses and 10 dashboard backward steps; tokens: 0 and 0.', 'All copies agree from tick 48.'),
        'extend': ul('Add a causal consistency check for two clients.', 'Replace ticks with PostgreSQL WAL positions in a local test, if you have PostgreSQL with a standby.'),
    },
    'scenarios': [
        {'id': 'sc-readback', 'title': 'The load check that failed at random', 'industry': 'Insurance', 'kind': 'Read your writes', 'context': 'A loader verified rows by reading them back.', 'architecture': 'Connection pool with reads balanced to replicas.', 'volume': 'Illustrative.',
         'problem': 'Checks failed intermittently although the data was correct.', 'symptoms': ul('Failures more frequent under load.'), 'impact': 'False alarms and reruns.',
         'investigation': ol('Logged which node served each read.'), 'root_cause': 'Read-backs went to lagging replicas.', 'mitigation': 'Disabled the check.',
         'solution': 'The loader records the primary\'s log position after writing and reads back only from a node that has replayed past it, otherwise from the primary.',
         'steps': ol('Capture position after commit.', 'Route by position.', 'Re-enable checks.'), 'code': snippet('Positions in PostgreSQL', '''-- on the primary, after the write commits
SELECT pg_current_wal_lsn();
-- on a standby: use it only if it has replayed past that position
SELECT pg_last_wal_replay_lsn() >= :position_from_primary AS caught_up;'''),
         'alternatives': ul('Read back on the same primary connection.'), 'tradeoffs': 'Some reads on the primary.', 'validation': 'No false failures under load.', 'monitoring': 'Reads routed to the primary.',
         'interview': '"The row was there; my read just went somewhere older."'},
        {'id': 'sc-backwards', 'title': 'The claim that reopened itself', 'industry': 'Insurance', 'kind': 'Monotonic reads', 'context': 'A claims dashboard refreshed through a load balancer.', 'architecture': 'Two replicas with different lag.', 'volume': 'Illustrative.',
         'problem': 'Handlers saw claims flip between settled and open.', 'symptoms': ul('Flips matched replica switches.'), 'impact': 'Duplicate handling work.',
         'investigation': ol('Compared replica lag at each refresh.'), 'root_cause': 'Consecutive reads from replicas at different positions.', 'mitigation': 'Sticky sessions.',
         'solution': 'Each session carries the newest version shown; reads skip replicas behind it.',
         'steps': ol('Token per session.', 'Router check.', 'Show data time on screen.'), 'code': tested('Token routing', 'consistency/replicas.py'),
         'alternatives': ul('Sticky sessions (break on failover).'), 'tradeoffs': 'Router logic.', 'validation': 'No backward steps in replay.', 'monitoring': 'Token misses.',
         'interview': '"Never show a user something older than what they already saw."'},
        {'id': 'sc-allocate', 'title': 'Two policies with one number', 'industry': 'Insurance', 'kind': 'Linearizability', 'context': 'Policy numbers were allocated by reading the last number from a replica and adding one.', 'architecture': 'Replicated database.', 'volume': 'Illustrative.',
         'problem': 'Duplicate policy numbers.', 'symptoms': ul('Two policies with the same number on busy days.'), 'impact': 'Customer confusion and repair work.',
         'investigation': ol('Found reads from a lagging replica.'), 'root_cause': 'A uniqueness decision made on a non-linearizable read.', 'mitigation': 'Renumbered.',
         'solution': 'Numbers come from a sequence on the primary, and a unique constraint backs it up.',
         'steps': ol('Use a database sequence.', 'Add a unique constraint.', 'Never allocate from replicas.'), 'code': snippet('Allocation on the primary', '''CREATE SEQUENCE policy_no_seq;
ALTER TABLE policy ADD CONSTRAINT policy_no_unique UNIQUE (policy_no);
INSERT INTO policy (policy_no, holder) VALUES (nextval('policy_no_seq'), :holder);'''),
         'alternatives': ul('UUIDs where numbers need not be sequential.'), 'tradeoffs': 'Primary dependency.', 'validation': 'Concurrent allocation test.', 'monitoring': 'Constraint violations.',
         'interview': '"Uniqueness needs the one true copy."'},
    ],
    'questions': [
        Q(1, 'E', 'linear', 'Conceptual', 'What does linearizable mean?', 'One copy.', 'The system behaves as if there were one copy and each operation took effect at one instant between its start and end; after a write finishes, every later read sees it or something newer.', 'The strongest single-object model.', 'Serializability for transactions.', 'Confusing it with eventual.', 'Like one copy, in real time.'),
        Q(2, 'E', 'eventual', 'Multiple choice', 'What does eventual consistency promise?', 'After writes stop.', 'If writes stop, all copies eventually agree.', 'Nothing about reads meanwhile.', 'None.', 'Assuming reads are fresh.', 'Agreement later, not now.', '#concepts',
          options=['If writes stop, all copies eventually agree', 'Every read sees the latest write', 'Reads never go backwards', 'Writes are never lost'], answer=0),
        Q(3, 'E', 'ryw', 'Conceptual', 'What is read-your-writes?', 'My writes.', 'A session guarantee: after a client writes, its own later reads see that write or something newer.', 'Per client, not global.', 'Read from primary after writes.', 'Assuming it holds with replicas.', 'I see what I wrote.'),
        Q(4, 'E', 'monotonic', 'Conceptual', 'What is monotonic reads?', 'Never backwards.', 'Once a client has seen a version, it never later sees an older one.', 'Stops flip-flopping views.', 'Sticky replicas.', 'Round-robin across lagging replicas.', 'Forward only.'),
        Q(5, 'I', 'sql', 'SQL', 'Given read_log(session_id, read_no, version_seen), find sessions where a read saw an older version than the previous read.', 'LAG.', 'SELECT DISTINCT session_id\nFROM (\n  SELECT session_id, version_seen,\n         lag(version_seen) OVER (PARTITION BY session_id ORDER BY read_no) AS prev\n  FROM read_log) t\nWHERE version_seen < prev;', 'Detect monotonic-read violations from logs.', 'max over previous rows for any earlier read.', 'Comparing with the global latest version.', 'Compare with the previous read.', '#lab',
          output="With session s1 reading versions 3, 4, 2 and s2 reading 1, 1, 2: s1."),
        Q(6, 'I', 'coding', 'Coding', 'Write route(replica_versions, token) returning the first replica name whose version is at least token, or "primary" if none is.', 'Loop.', "def route(replica_versions, token):\n    for name, version in replica_versions:\n        if version >= token:\n            return name\n    return 'primary'", 'Tokens keep sessions consistent.', 'Choose the least loaded qualifying replica.', 'Routing without a fallback.', 'Fresh enough, else primary.', '#lab',
          output="route([('R1', 4), ('R2', 2)], 3) returns 'R1'; route([('R1', 2), ('R2', 2)], 3) returns 'primary'."),
        Q(7, 'I', 'h2', 'Debugging', 'A history has a stale read by client 2 after client 1\'s write finished. Which models does it satisfy?', 'Real time.', 'It is not linearizable, since real time requires the read to see the finished write. It can be sequential, because client 2\'s read can be ordered before the write.', 'Real-time order is the difference.', 'Use the lab checker.', 'Calling every stale read inconsistent under all models.', 'Sequential ignores real time between clients.', '#lab'),
        Q(8, 'I', 'pipeline', 'Scenario', 'A downstream job starts when an upstream job reports success but sometimes reads old data. Why, and what is the fix?', 'Different copies.', 'It reads from a replica or cache that has not caught up. Pass a version or position with the completion signal and read only from copies at or beyond it, or read from the primary or a pinned table version.', 'Completion is not visibility.', 'Snapshot reads of a committed table version.', 'Adding sleeps.', 'Signal with a version.', '#concepts'),
        Q(9, 'A', 'weakest', 'Architecture design', 'Assign consistency models to: policy number allocation, a handler\'s claim screen, a monthly analytics copy.', 'By need.', 'Allocation: linearizable (sequence on the primary with a unique constraint). Claim screen: session guarantees (read your writes, monotonic reads). Analytics: eventual or snapshot reads of a committed version, with freshness shown.', 'Weakest correct model.', 'Everything linearizable at higher cost.', 'One model for all.', 'Match model to need.', '#concepts'),
        Q(10, 'A', 'pg', 'Technology selection', 'How can an application use PostgreSQL replicas without breaking read-your-writes?', 'WAL positions.', 'After committing, read pg_current_wal_lsn() on the primary and keep it as the token; route reads to a standby whose pg_last_wal_replay_lsn() is at or beyond it, otherwise to the primary.', 'Database-provided tokens.', 'Synchronous replication with remote apply.', 'Assuming replicas are current.', 'Position as token.', '#concepts'),
        Q(11, 'A', 'sticky', 'Scenario', 'Why are sticky sessions a weaker fix than tokens?', 'Failover.', 'Stickiness keeps monotonic reads only while the same replica serves; on failover or rebalancing the session may move to a replica that is further behind. A token detects that and routes elsewhere.', 'Tokens survive topology changes.', 'Sticky plus token.', 'Relying on stickiness alone.', 'Check, do not assume.', '#lab'),
        Q(12, 'A', 'snapshot', 'Scenario', 'How do table versions in a lakehouse help batch consistency?', 'Pinned snapshot.', 'A job can read one committed version of each table for its whole run, so all its reads are consistent with each other and repeatable, even while new data is committed.', 'Repeatable reads for jobs.', 'Copying data to a staging area.', 'Reading the latest files mid-commit.', 'Pin a version per run.', '#concepts'),
        Q(13, 'X', 'causal', 'Open-ended', 'What is causal consistency and when is it enough?', 'Cause before effect.', 'Operations that are causally related (a reply after the message it answers) are seen in that order by everyone; unrelated operations may be seen in different orders. It suits collaboration and messaging and can stay available during partitions.', 'Stronger than eventual, weaker than linearizable.', 'Session guarantees only.', 'Requiring linearizability for comments.', 'Causes before effects.', '#concepts'),
        Q(14, 'X', 'testing', 'Architecture design', 'How would you test the consistency your platform really provides?', 'Record and check.', 'Record histories from concurrent clients under faults and lag, check them against the promised model (as the lab does for tiny histories; tools such as Jepsen do it at scale), and alert on session violations in production logs.', 'Measure, not assume.', 'Vendor claims.', 'Testing single-client only.', 'Histories tell the truth.', '#lab'),
        Q(15, 'X', 'ui', 'Scenario', 'Users must accept eventual consistency in a reporting view. How do you make that honest?', 'Show freshness.', 'Display the data time or lag, keep session guarantees so views never go backwards, and offer a refresh that reads at or beyond the user\'s last write.', 'Transparency builds trust.', 'Faster replication.', 'Hiding staleness.', 'Say how old it is.', '#concepts'),
    ],
    'mistakes': [
        M('"Consistent" without saying which model', 'Everyone means something.', 'Wrong assumptions between teams.', 'Name the model.', 'None.'),
        M('Round-robin reads for sessions', 'Spreads load.', 'Stale read-backs and flip-flops.', 'Version tokens.', 'Anonymous analytics.'),
        M('Uniqueness from replicas', 'Reads are cheaper there.', 'Duplicates.', 'Primary with constraints.', 'None.'),
        M('Sleeping until replicas catch up', 'Simple.', 'Still fails under load.', 'Check positions.', 'None.')],
    'decision': {'intro': 'Which model does this need?', 'rows': [
        ('Unique numbers, balances', 'Linearizable', 'One true copy.'),
        ('User screens, read-backs', 'Session guarantees', 'Sensible per-user view.'),
        ('Collaboration, messages', 'Causal', 'Order where it matters.'),
        ('Analytics copies, search', 'Eventual with freshness shown', 'Cheap and available.'),
        ('Batch jobs', 'Pinned table snapshot', 'Repeatable reads.')]},
    'assessment': {
        'quiz': [
            Z('H2', 'Which model allowed H2 in the lab?', ['Sequential only', 'Both', 'Neither', 'Linearizable only'], 'Stale after a finished write.'),
            Z('H3', 'Why does H3 fail both models?', ['Reads went from 2 back to 1', 'A write overlapped', 'Too many clients', 'No writes'], 'No legal order exists.'),
            Z('Loader', 'How many loader read-backs failed with round-robin?', ['5', '0', '10', '2'], 'Replicas lag more than one tick.'),
            Z('Dash', 'How many dashboard reads used the primary with tokens?', ['0', '5', '10', '50'], 'It skipped the lagging replica.'),
            Z('Agree', 'From which tick did all copies agree?', ['48', '40', '43', '50'], 'Last write plus slowest lag.'),
            Z('Token', 'What does a version token hold?', ['The newest version the client wrote or saw', 'A password', 'The replica name', 'The row count'], 'Lower bound for reads.')],
        'assignment': '<p>Write four short histories from a system you know, check them with the lab\'s checker, and explain each result. Then design token-based routing for one user-facing view and one pipeline step, naming the database features you would use.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: histories checked 4, routing design 4, feature choice 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Linearizable: one copy, real time.', 'Sequential: one order, per-client order only.', 'Session: read your writes, monotonic reads.', 'Eventual: agreement after writes stop.', 'Tokens route reads to fresh-enough copies.'],
        'terms': [('Linearizable', 'Behaves like one copy in real time.'), ('Sequential', 'One order respecting each client.'), ('Read your writes', 'See your own writes.'), ('Monotonic reads', 'Never go backwards.'), ('Version token', 'Lower bound for a read.')],
        'configs': [('pg_current_wal_lsn()', 'primary position', 'Token source'), ('pg_last_wal_replay_lsn()', 'standby position', 'Routing check'), ('causal sessions', 'MongoDB', 'Carry cluster time')],
        'practices': ['Name the model in designs.', 'Show data freshness.', 'Allocate unique values on the primary.'],
        'talking': ['The row was there; my read just went somewhere older.', 'Never show a user something older than what they already saw.', 'Uniqueness needs the one true copy.']},
    'references': [
        {'title': 'Jepsen: linearizability', 'url': 'https://jepsen.io/consistency/models/linearizable', 'version': 'current', 'note': 'Definition and examples.'},
        {'title': 'Jepsen: sequential consistency', 'url': 'https://jepsen.io/consistency/models/sequential', 'version': 'current', 'note': 'Definition and comparison.'},
        {'title': 'Jepsen: read your writes', 'url': 'https://jepsen.io/consistency/models/read-your-writes', 'version': 'current', 'note': 'Session guarantees.'},
        {'title': 'PostgreSQL: hot standby', 'url': 'https://www.postgresql.org/docs/current/hot-standby.html', 'version': 'current', 'note': 'Read queries on standbys and their limits.'},
        {'title': 'MongoDB: causal consistency and read and write concerns', 'url': 'https://www.mongodb.com/docs/manual/core/causal-consistency-read-write-concerns/', 'version': 'current', 'note': 'Causally consistent sessions.'}],
}
