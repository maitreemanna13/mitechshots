"""Chapter: MVCC and isolation levels (Module 9).

Original explanations, examples and diagrams. Tested code: tools/course_code/mvcc. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'mvcc-isolation',
    'title': 'MVCC and Isolation Levels',
    'description': 'How databases let many transactions run at once with multiple versions, and which anomalies each '
                   'isolation level allows, replayed in a small engine.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). Behaviour of named databases as described in their documentation.',
    'lab_minutes': 40,
    'prerequisites': ['Consistency models (this module). SQL transactions.'],
    'objectives': [
        'Explain multi-version concurrency control: versions, snapshots and visibility.',
        'Recognise dirty reads, non-repeatable reads, lost updates and write skew.',
        'Know which isolation levels prevent which anomalies, and how.',
        'Explain why snapshot isolation allows write skew and how serializable isolation stops it.',
        'Choose an isolation level and handle the aborts it causes.',
    ],
    'why': '<p>Two Calder Mutual adjusters each checked that someone else was still on call, and each signed off for the night. Nobody was left on call. Two reserve updates ran at once and one of them vanished. The database was working as configured: each isolation level promises some things and quietly allows others.</p>'
           '<p>The lab is a small multi-version store with four isolation levels. It replays four classic anomalies as fixed interleavings of two transactions. Read uncommitted allows dirty reads. Read committed still loses an update (the reserve ends at 120 instead of 130). Snapshot isolation stops the lost update by aborting the second writer, but both adjusters still sign off. Only serializable isolation aborts the second transaction because something it read had changed.</p>',
    'roles': ['Data Engineer', 'Backend Engineer', 'Data Architect'],
    'outcomes': ['An anomaly-by-level table you can defend.', 'A rule for choosing levels.', 'Retry handling for aborts.'],
    'concepts': {
        'simple': ul(
            '<strong>Transaction</strong>: a group of reads and writes that succeed or fail together.',
            '<strong>Isolation level</strong>: how much concurrent transactions may see of each other.',
            '<strong>MVCC</strong>: multi-version concurrency control; writers create new versions instead of overwriting, so readers can keep reading old ones.',
            '<strong>Snapshot</strong>: the set of committed versions a transaction sees.',
            '<strong>Anomaly</strong>: a result that could not happen if transactions ran one after another.'),
        'intermediate': '''
<p><strong>Versions instead of locks for reading.</strong> In MVCC, an update adds a new version stamped with the writing transaction; old versions stay until no one needs them. A reader picks the version its rules allow, so readers do not block writers and writers do not block readers. Cleaning up old versions (vacuum or garbage collection) is the price.</p>
<p><strong>What each level sees in the lab.</strong> <em>Read uncommitted</em> may see another transaction\'s uncommitted version. In the lab T2 sees a claim as "paid" that is then rolled back. <em>Read committed</em> sees the latest committed version at each statement, so the same query can return 100 and then 150 within one transaction. <em>Snapshot</em> sees what was committed when the transaction began, so repeated reads agree. <em>Serializable</em> adds checks so that the result equals some one-at-a-time order.</p>
<p><strong>Lost update.</strong> Two transactions read a reserve of 100 and add 10 and 20. Under read committed both commit and the result is 120: one change is lost. Under snapshot isolation the second writer finds the row changed since its snapshot and is aborted ("first committer wins"), leaving 110 and a retry to do.</p>''',
        'advanced': '''
<p><strong>Write skew slips through snapshots.</strong> Rule: at least one senior adjuster stays on call. Both transactions read Alice and Bob as on call (2), and each removes a different person. They write different rows, so snapshot isolation sees no conflict, and both commit. Zero people are on call. Each transaction was correct on its own snapshot; together they broke the rule.</p>
<p><strong>Serializable isolation catches it.</strong> The lab\'s serializable level also checks the <em>read</em> set: T2 read Alice, who changed after T2 began, so T2 aborts. Real databases are more precise. PostgreSQL\'s serializable level tracks read-write dependencies between concurrent transactions (serializable snapshot isolation) and aborts only when a dangerous pattern appears. Some databases use locking instead. Either way, the application must retry aborted transactions.</p>
<p><strong>Names differ between products.</strong> The SQL standard defines levels by the anomalies they forbid, and products map them differently. In PostgreSQL, read uncommitted behaves like read committed, repeatable read is snapshot isolation, and serializable uses serializable snapshot isolation. SQLite gives serializable isolation between connections. Check the documentation of the system you use, not the name of the level.</p>''',
        'architect': '''
<p><strong>Choosing a level.</strong> Default read committed is fine for single-row changes and reads that tolerate change between statements. Use explicit row locks (<code>SELECT ... FOR UPDATE</code>) or atomic updates (<code>SET reserve = reserve + 10</code>) for read-modify-write on one row. Use serializable for rules that span rows (on-call rotas, limits across accounts, uniqueness across a set) and accept retries. Snapshot isolation suits long read-only reports that need a consistent view.</p>
<p><strong>Aborts are normal.</strong> Under snapshot and serializable isolation, transactions fail with serialization errors under contention. Wrap them in a retry loop with a limit and back-off; keep transactions short; do not hold them open across user think time or network calls.</p>
<p><strong>Data engineering links.</strong> CDC reads committed changes in commit order, never dirty data. Long analytical queries on an operational database hold old snapshots and delay version clean-up, which bloats tables; run them on replicas or the lakehouse. Lakehouse table formats use the same idea at file level: each commit makes a new table version, readers see a snapshot, and concurrent writers conflict-check at commit (optimistic concurrency).</p>
<p><strong>Constraints beat isolation when possible.</strong> A unique index or check constraint enforces a rule regardless of isolation level. Express rules as constraints where you can, and use serializable transactions for the rest.</p>''',
    },
    'diagrams': [
        {'id': 'matrix', 'title': 'Anomalies by isolation level',
         'caption': 'From the lab. * Write skew did not occur only because T2 read uncommitted data, itself an anomaly.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="mv-t mv-d" class="dg">
<title id="mv-t">Isolation level matrix</title>
<desc id="mv-d">Dirty read: allowed only under read uncommitted. Non-repeatable read and lost update: allowed under read uncommitted and read committed; snapshot and serializable prevent them, aborting the second writer for lost update. Write skew: allowed under read committed and snapshot, prevented by serializable with an abort.</desc>
<g class="dg-txt"><text x="10" y="26">anomaly</text><text x="190" y="26">read uncommitted</text><text x="330" y="26">read committed</text><text x="460" y="26">snapshot</text><text x="548" y="26">serializable</text></g>
<g class="dg-mut"><text x="10" y="62">dirty read</text><text x="10" y="102">non-repeatable read</text><text x="10" y="142">lost update</text><text x="10" y="182">write skew</text></g>
<rect class="dg-warn" x="200" y="46" width="95" height="24" rx="3"/><rect class="dg-acc" x="335" y="46" width="95" height="24" rx="3"/><rect class="dg-acc" x="450" y="46" width="85" height="24" rx="3"/><rect class="dg-acc" x="550" y="46" width="85" height="24" rx="3"/>
<rect class="dg-warn" x="200" y="86" width="95" height="24" rx="3"/><rect class="dg-warn" x="335" y="86" width="95" height="24" rx="3"/><rect class="dg-acc" x="450" y="86" width="85" height="24" rx="3"/><rect class="dg-acc" x="550" y="86" width="85" height="24" rx="3"/>
<rect class="dg-warn" x="200" y="126" width="95" height="24" rx="3"/><rect class="dg-warn" x="335" y="126" width="95" height="24" rx="3"/><rect class="dg-acc" x="450" y="126" width="85" height="24" rx="3"/><rect class="dg-acc" x="550" y="126" width="85" height="24" rx="3"/>
<rect class="dg-box" x="200" y="166" width="95" height="24" rx="3"/><rect class="dg-warn" x="335" y="166" width="95" height="24" rx="3"/><rect class="dg-warn" x="450" y="166" width="85" height="24" rx="3"/><rect class="dg-acc" x="550" y="166" width="85" height="24" rx="3"/>
<g class="dg-txt"><text x="222" y="63">allowed</text><text x="353" y="63">prevented</text><text x="463" y="63">prevented</text><text x="563" y="63">prevented</text>
<text x="222" y="103">allowed</text><text x="357" y="103">allowed</text><text x="463" y="103">prevented</text><text x="563" y="103">prevented</text>
<text x="222" y="143">allowed</text><text x="357" y="143">allowed</text><text x="470" y="143">abort</text><text x="575" y="143">abort</text>
<text x="210" y="183">dirty read*</text><text x="357" y="183">allowed</text><text x="467" y="183">allowed</text><text x="575" y="183">abort</text></g></svg>'''},
        {'id': 'skew', 'title': 'Write skew on a snapshot',
         'caption': 'From the lab. Each transaction is correct on its own snapshot; together they break the rule.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="ws-t ws-d" class="dg">
<title id="ws-t">Write skew</title>
<desc id="ws-d">Both T1 and T2 read Alice and Bob on call, 2 people. T1 sets Alice off; T2 sets Bob off. Different rows, so snapshot isolation commits both, leaving 0 on call. Serializable isolation aborts T2 because Alice, which it read, changed after it started.</desc>
<rect class="dg-box" x="10" y="20" width="290" height="70" rx="6"/><rect class="dg-box" x="10" y="105" width="290" height="70" rx="6"/>
<rect class="dg-warn" x="340" y="20" width="290" height="70" rx="6"/><rect class="dg-acc" x="340" y="105" width="290" height="70" rx="6"/>
<g class="dg-txt"><text x="22" y="42">T1</text><text x="22" y="127">T2</text><text x="352" y="42">snapshot isolation</text><text x="352" y="127">serializable</text></g>
<g class="dg-mut"><text x="22" y="62">reads Alice, Bob: 2 on call</text><text x="22" y="80">sets Alice off</text><text x="22" y="147">reads Alice, Bob: 2 on call</text><text x="22" y="165">sets Bob off</text>
<text x="352" y="62">different rows: both commit</text><text x="352" y="80">0 on call</text><text x="352" y="147">T2 read Alice, who changed</text><text x="352" y="165">T2 aborted; retry sees 1</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Replay four anomalies at four isolation levels in a small MVCC engine.',
        'setup': '<p>Python 3.10 or later. Nothing to install. The engine is a teaching model; its serializable check is simpler and more conservative than real databases\'.</p>',
        'steps': [
            '<strong>Read</strong> <code>engine.py</code>. Find the one line that decides which version each level reads.',
            '<strong>Run</strong> <code>python mvcc_lab.py</code> and explain each cell of the table.',
            '<strong>Rewrite lost update</strong> as an atomic increment (read and write in one step inside commit). Does read committed still lose it?',
            '<strong>Retry</strong>: after T2 aborts in write skew, rerun it from the start. How many are on call?',
            '<strong>Add phantom reads</strong>: T1 counts open claims twice while T2 inserts one. Which levels allow it here?',
            '<strong>If you have PostgreSQL</strong>, reproduce write skew with two sessions at REPEATABLE READ, then at SERIALIZABLE. Treat it as your own test.',
        ],
        'code': [
            tested('engine.py: versions and isolation levels', 'mvcc/engine.py'),
            tested('anomalies.py: four interleavings', 'mvcc/anomalies.py'),
            tested('mvcc_lab.py', 'mvcc/mvcc_lab.py', 'mvcc/mvcc_lab'),
            tested('test_mvcc.py', 'mvcc/test_mvcc.py'),
        ],
        'verify': ul('Dirty read only under read uncommitted.', 'Lost update: 120 under read committed; T2 aborted under snapshot and serializable.', 'Write skew: 0 on call under read committed and snapshot; T2 aborted under serializable.'),
        'extend': ul('Add SELECT ... FOR UPDATE style row locks to the engine.', 'Count how many retries write skew needs under heavy contention with ten transactions.'),
    },
    'scenarios': [
        {'id': 'sc-reserve', 'title': 'The reserve that ignored an adjustment', 'industry': 'Insurance', 'kind': 'Lost update', 'context': 'Two services adjusted claim reserves by reading, adding and writing back.', 'architecture': 'PostgreSQL at read committed.', 'volume': 'Illustrative.',
         'problem': 'Some reserve adjustments disappeared.', 'symptoms': ul('Reserve totals lower than the sum of adjustments.'), 'impact': 'Understated liabilities.',
         'investigation': ol('Found overlapping read-modify-write transactions.'), 'root_cause': 'Lost updates at read committed.', 'mitigation': 'Recomputed from the adjustment log.',
         'solution': 'Adjustments became atomic updates, and the adjustment log is the source of truth.',
         'steps': ol('Atomic update.', 'Append-only adjustments.', 'Reconcile reserve to log.'), 'code': snippet('Atomic adjustment', '''UPDATE claim_reserve
SET reserve = reserve + :delta, version = version + 1
WHERE claim_id = :claim_id;'''),
         'alternatives': ul('SELECT ... FOR UPDATE then update.', 'Repeatable read with retries.'), 'tradeoffs': 'None worth mentioning.', 'validation': 'Concurrent test sums correctly.', 'monitoring': 'Reserve versus log differences.',
         'interview': '"Read, add, write back is three steps someone else can interleave."'},
        {'id': 'sc-oncall', 'title': 'Nobody on call', 'industry': 'Insurance', 'kind': 'Write skew', 'context': 'A rota app checked "someone else is on call" before letting an adjuster sign off.', 'architecture': 'Repeatable read (snapshot isolation).', 'volume': 'Illustrative.',
         'problem': 'Two adjusters signed off at the same moment.', 'symptoms': ul('Zero on call despite the check.'), 'impact': 'Unanswered urgent claims overnight.',
         'investigation': ol('Replayed the two transactions.'), 'root_cause': 'Write skew under snapshot isolation.', 'mitigation': 'Manual call-out.',
         'solution': 'Sign-off runs at SERIALIZABLE with a retry loop; the rule is also checked by a nightly control.',
         'steps': ol('Serializable for multi-row rules.', 'Retry on serialization failure.', 'Control check.'), 'code': snippet('Serializable sign-off', '''BEGIN ISOLATION LEVEL SERIALIZABLE;
SELECT count(*) FROM on_call WHERE rota_date = :d AND on_duty;
-- if the count is at least 2:
UPDATE on_call SET on_duty = false WHERE rota_date = :d AND adjuster = :me;
COMMIT;  -- retry the whole transaction on a serialization failure'''),
         'alternatives': ul('Lock the rota row for the date.'), 'tradeoffs': 'Retries under contention.', 'validation': 'Concurrent sign-off test.', 'monitoring': 'Serialization failures.',
         'interview': '"Each was right on its own snapshot."'},
        {'id': 'sc-bloat', 'title': 'The report that bloated the database', 'industry': 'Retail', 'kind': 'MVCC clean-up', 'context': 'A long analytical query ran on the operational primary.', 'architecture': 'PostgreSQL with heavy updates.', 'volume': 'Illustrative.',
         'problem': 'Tables grew and queries slowed during the report.', 'symptoms': ul('Old row versions could not be cleaned up.'), 'impact': 'Slower checkout.',
         'investigation': ol('Found a transaction open for hours.'), 'root_cause': 'An old snapshot kept dead versions alive.', 'mitigation': 'Cancelled the report.',
         'solution': 'Reports run on a replica or the lakehouse; idle-in-transaction timeouts end forgotten sessions.',
         'steps': ol('Move analytics off the primary.', 'Set timeouts.', 'Monitor oldest transaction age.'), 'code': snippet('Oldest open transactions (PostgreSQL)', '''SELECT pid, state, now() - xact_start AS age, left(query, 60) AS query
FROM pg_stat_activity
WHERE xact_start IS NOT NULL
ORDER BY xact_start
LIMIT 5;'''),
         'alternatives': ul('Snapshot exports.'), 'tradeoffs': 'Replica lag for reports.', 'validation': 'Table size stable.', 'monitoring': 'Oldest transaction age.',
         'interview': '"An open snapshot keeps every old version alive."'},
    ],
    'questions': [
        Q(1, 'E', 'mvcc', 'Conceptual', 'What is MVCC?', 'Versions.', 'Multi-version concurrency control: writes create new row versions and readers see a version chosen by their snapshot, so readers and writers do not block each other.', 'Concurrency without read locks.', 'Lock-based concurrency.', 'Thinking updates overwrite in place.', 'New versions, chosen by snapshot.'),
        Q(2, 'E', 'dirty', 'Multiple choice', 'What is a dirty read?', 'Uncommitted.', 'Reading another transaction\'s uncommitted change, which may later be rolled back.', 'Only read uncommitted allows it.', 'None.', 'Confusing it with stale reads.', 'Seeing what may never happen.', '#concepts',
          options=['Reading another transaction\'s uncommitted change', 'Reading a value twice', 'Reading a deleted row', 'Reading from a replica'], answer=0),
        Q(3, 'E', 'nonrep', 'Conceptual', 'What is a non-repeatable read?', 'Changed between reads.', 'Reading the same row twice in one transaction and getting different values because another transaction committed in between.', 'Allowed at read committed.', 'Snapshot isolation.', 'Assuming one transaction sees one state.', 'Same query, different answer.'),
        Q(4, 'E', 'skew', 'Conceptual', 'What is write skew?', 'Rule across rows.', 'Two transactions read overlapping data, each writes a different row based on what it read, and together they break a rule neither broke alone.', 'Snapshot isolation allows it.', 'Serializable isolation.', 'Thinking no conflict means no problem.', 'Different rows, broken rule.'),
        Q(5, 'I', 'sql', 'SQL', 'Rewrite this read-modify-write as one statement that cannot lose updates: read reserve, add :delta in the application, write it back.', 'Atomic update.', 'UPDATE claim_reserve\nSET reserve = reserve + :delta\nWHERE claim_id = :claim_id;', 'The database applies each change to the latest committed value.', 'SELECT ... FOR UPDATE then UPDATE.', 'Reading into the application and writing back.', 'Let the database add.', '#lab',
          output='Two concurrent adjustments of +10 and +20 to 100 leave 130.'),
        Q(6, 'I', 'coding', 'Coding', 'Write a retry wrapper that runs fn(), retries up to 3 times when it raises SerializationError, and re-raises after that.', 'Loop.', 'class SerializationError(Exception):\n    pass\n\ndef with_retry(fn, tries=3):\n    for attempt in range(tries + 1):\n        try:\n            return fn()\n        except SerializationError:\n            if attempt == tries:\n                raise', 'Aborts are expected under strict levels.', 'Back-off between attempts.', 'Retrying only part of the transaction.', 'Retry the whole transaction.', '#lab',
          output='A function failing twice then returning 7 gives 7; one that always fails raises after 4 attempts.'),
        Q(7, 'I', 'pg-levels', 'Technology selection', 'How do PostgreSQL\'s isolation levels map to the lab\'s levels?', 'Read the docs.', 'Read uncommitted behaves as read committed; read committed is read committed; repeatable read is snapshot isolation; serializable is serializable snapshot isolation.', 'Names differ from behaviour.', 'Other products differ again.', 'Assuming standard names mean the same everywhere.', 'Check the product\'s mapping.', '#concepts'),
        Q(8, 'I', 'abort', 'Debugging', 'After moving to SERIALIZABLE, some transactions fail with serialization errors. Is that a bug?', 'Expected.', 'No. Serializable isolation aborts transactions that could produce a non-serializable result; the application must retry them. Reduce contention and keep transactions short.', 'Correctness by aborting.', 'Explicit locks to serialise hot rows.', 'Turning isolation down to stop errors.', 'Retry, do not downgrade.', '#lab'),
        Q(9, 'A', 'choose', 'Architecture design', 'Choose isolation approaches for: a reserve adjustment, an on-call rota, a long month-end report.', 'By pattern.', 'Reserve: atomic update or row lock at read committed. Rota: serializable with retries (or lock the date row). Report: snapshot (repeatable read) on a replica or warehouse.', 'Match the anomaly risk.', 'Serializable everywhere with retries.', 'One level for all.', 'Pattern decides the level.', '#concepts'),
        Q(10, 'A', 'constraint', 'Scenario', 'When is a constraint better than a stricter isolation level?', 'Declarative.', 'When the rule fits a unique, check or foreign key constraint: the database enforces it at any isolation level, cheaply and permanently.', 'Constraints cannot be skipped.', 'Exclusion constraints for ranges.', 'Enforcing uniqueness in application code.', 'Constrain where you can.', '#concepts'),
        Q(11, 'A', 'lakehouse', 'Scenario', 'How does a lakehouse table format apply MVCC ideas?', 'Table versions.', 'Each commit creates a new table version listing its files; readers use a snapshot version; concurrent writers check for conflicts at commit and retry (optimistic concurrency). Old files are removed later, like vacuum.', 'Same ideas at file level.', 'Locks on table metadata.', 'Assuming concurrent writers never conflict.', 'Snapshots and optimistic commits.', '#concepts'),
        Q(12, 'A', 'cdc', 'Scenario', 'Can a CDC feed ever contain dirty reads?', 'Committed only.', 'No: log-based CDC emits changes once committed, in commit order. Rolled-back changes never appear.', 'CDC reads the log of commits.', 'Query-based extraction at read uncommitted could.', 'Worrying about the wrong thing.', 'CDC sees commits.', '#concepts'),
        Q(13, 'X', 'ssi', 'Open-ended', 'How does serializable snapshot isolation decide what to abort, in outline?', 'Dependencies.', 'It runs transactions on snapshots and tracks read-write dependencies between concurrent transactions; when a pattern that could create a cycle (two consecutive such dependencies) appears, it aborts one transaction. False positives are possible, so retries are required.', 'Optimistic, dependency-based.', 'Strict two-phase locking.', 'Expecting zero aborts.', 'Track dependencies, break cycles.', '#concepts'),
        Q(14, 'X', 'long-txn', 'Scenario', 'Why are long transactions harmful in MVCC databases?', 'Old snapshots.', 'They keep old snapshots alive, so old versions cannot be cleaned up (bloat), they hold locks longer, and under strict levels they are more likely to abort and redo much work.', 'Short is healthy.', 'Move analytics elsewhere.', 'Opening a transaction for user think time.', 'Keep transactions short.', '#lab'),
        Q(15, 'X', 'test', 'Architecture design', 'How would you prove a multi-row business rule holds under concurrency?', 'Concurrent tests.', 'Run many concurrent transactions that each try to break the rule, at the chosen level with retries, then check the rule; add a database constraint or nightly control check as a second line.', 'Test the interleavings.', 'Formal reasoning on the transaction design.', 'Single-threaded tests only.', 'Stress, then check.', '#lab'),
    ],
    'mistakes': [
        M('Read-modify-write in the application', 'Natural to code.', 'Lost updates.', 'Atomic updates or row locks.', 'Single-writer systems.'),
        M('Trusting level names', 'Standard names.', 'Unexpected anomalies.', 'Read the product\'s documentation.', 'None.'),
        M('No retry for aborts', 'Errors look rare.', 'Failed requests under load.', 'Retry the whole transaction.', 'None.'),
        M('Analytics on the primary', 'Data is fresh.', 'Bloat and contention.', 'Replica or lakehouse.', 'Small, short queries.')],
    'decision': {'intro': 'Which protection for which risk?', 'rows': [
        ('Single-row counter or balance', 'Atomic update', 'No lost update.'),
        ('Rule across rows', 'Serializable with retries', 'Prevents write skew.'),
        ('Consistent long read', 'Snapshot on a replica', 'Stable view, no bloat on primary.'),
        ('Uniqueness', 'Unique constraint', 'Enforced always.'),
        ('Event feeds', 'Log-based CDC', 'Committed changes only.')]},
    'assessment': {
        'quiz': [
            Z('Dirty', 'Which level allowed the dirty read?', ['Read uncommitted', 'Read committed', 'Snapshot', 'Serializable'], 'Only that one.'),
            Z('Lost', 'Final reserve under read committed?', ['120', '130', '110', '100'], 'One update lost.'),
            Z('SI', 'What did snapshot isolation do with the second writer?', ['Aborted it', 'Merged it', 'Ignored it', 'Committed it'], 'First committer wins.'),
            Z('Skew', 'On-call count after write skew under snapshot?', ['0', '1', '2', '3'], 'Both signed off.'),
            Z('Ser', 'Why did serializable abort T2 in write skew?', ['Something it read had changed', 'A write conflict', 'A timeout', 'A constraint'], 'Read set check.'),
            Z('PG', 'What is PostgreSQL\'s repeatable read?', ['Snapshot isolation', 'Read committed', 'Serializable', 'Read uncommitted'], 'Per its docs.')],
        'assignment': '<p>Find a rule in a system you know that spans several rows. Show an interleaving that breaks it at the system\'s current isolation level, propose a fix (constraint, lock, atomic update or serializable with retry), and demonstrate both with the lab engine or a real database.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: rule and interleaving 3, fix 3, demonstration 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['MVCC: writes add versions, reads choose by snapshot.', 'Read committed: lost updates and non-repeatable reads.', 'Snapshot: stops lost updates by aborting, allows write skew.', 'Serializable: aborts dangerous patterns; retry.', 'Constraints and atomic updates first.'],
        'terms': [('MVCC', 'Multi-version concurrency control.'), ('Snapshot', 'Committed versions visible to a transaction.'), ('Lost update', 'A write overwritten by a concurrent write.'), ('Write skew', 'Concurrent writes to different rows break a rule.'), ('Serialization failure', 'An abort to keep results serializable.')],
        'configs': [('ISOLATION LEVEL SERIALIZABLE', 'per transaction', 'For multi-row rules'), ('SELECT ... FOR UPDATE', 'row lock', 'Read-modify-write'), ('idle_in_transaction_session_timeout', 'PostgreSQL', 'End forgotten sessions')],
        'practices': ['Retry whole transactions.', 'Keep transactions short.', 'Run analytics off the primary.'],
        'talking': ['Read, add, write back is three steps someone else can interleave.', 'Each was right on its own snapshot.', 'An open snapshot keeps every old version alive.']},
    'references': [
        {'title': 'PostgreSQL: transaction isolation', 'url': 'https://www.postgresql.org/docs/current/transaction-iso.html', 'version': 'current', 'note': 'Levels, anomalies and serializable snapshot isolation.'},
        {'title': 'PostgreSQL: MVCC introduction', 'url': 'https://www.postgresql.org/docs/current/mvcc-intro.html', 'version': 'current', 'note': 'How versions are used.'},
        {'title': 'Berenson et al.: A critique of ANSI SQL isolation levels', 'url': 'https://arxiv.org/abs/cs/0701157', 'version': '1995 paper', 'note': 'Defines snapshot isolation and write skew.'},
        {'title': 'Jepsen: snapshot isolation', 'url': 'https://jepsen.io/consistency/models/snapshot-isolation', 'version': 'current', 'note': 'What it allows and forbids.'},
        {'title': 'SQLite: isolation', 'url': 'https://www.sqlite.org/isolation.html', 'version': 'current', 'note': 'Serializable isolation between connections.'}],
}
