"""Chapter: full and incremental loads and watermark management (Module 8).

Original explanations, examples and diagrams. Tested code: tools/course_code/watermarks. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'full-incremental-watermarks',
    'title': 'Full and Incremental Loads and Watermark Management',
    'description': 'Replay one day of changes against seven load strategies, see which rows each misses and why, and design watermarks '
                   'that lose nothing.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library only). Transaction behaviour as in common relational databases.',
    'lab_minutes': 45,
    'prerequisites': ['Designing the metadata repository (this module). CDC with Debezium (Module 3) helps for comparison.'],
    'objectives': [
        'Compare full and incremental loads by rows read and correctness.',
        'Explain why "updated_at > last value" misses rows, with two different causes.',
        'Use a look-back window and upserts by key to make incremental loads safe.',
        'Save the watermark only after the load succeeds.',
        'Detect hard deletes, which no watermark can see.',
    ],
    'why': '<p>Calder Mutual\'s policy extract switched from a nightly full load to an incremental one to save time. Months later, a reconciliation found policies whose lapse never reached the warehouse, new policies that never arrived, and policies that were deleted at source but still counted. Each run had succeeded.</p>'
           '<p>Incremental loading looks simple: remember the largest updated_at, and next time read rows above it. In the lab one day of thirteen changes is replayed against seven strategies. A full reload is right but reads 24 rows. The simple incremental reads 10 and gets 3 wrong, each for a different reason. With a look-back, upserts and a key comparison, 15 rows are read and none is wrong. A watermark saved too early turns one failed run into permanent loss.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Analytics Engineer'],
    'outcomes': ['An incremental pattern that tolerates late commits and repeats.', 'A rule for when to save state.', 'A plan for deletes.'],
    'concepts': {
        'simple': ul(
            '<strong>Full load</strong>: read the whole source each time and replace the copy.',
            '<strong>Incremental load</strong>: read only what changed since the last run.',
            '<strong>Watermark</strong>: the saved value that marks how far the last run got, such as the largest updated_at.',
            '<strong>Look-back window</strong>: reading a little before the watermark, to catch changes that arrived late.',
            '<strong>Upsert</strong>: insert a row, or update it if the key exists, so that reading a row twice does no harm.'),
        'intermediate': '''
<p><strong>Three ways to miss a row.</strong> The lab\'s source has an id, a status and updated_at, and changes are committed at various times. Strategy "id greater than last id" sees new rows only: updates to policies 2 and 3 and the delete of 5 never qualify. Strategy "updated_at greater than watermark" misses policy 8, which has the same updated_at (100) as the watermark but was committed a moment after the extraction. It also misses policy 3, whose transaction wrote updated_at 95 and committed at 105.</p>
<p><strong>"Greater or equal" fixes one.</strong> Reading rows with updated_at at or above the watermark catches policy 8, and reads policy 7 a second time. That is harmless if the load upserts by key. Policy 3 is still missed: 95 is below the watermark.</p>
<p><strong>A look-back fixes the other.</strong> Reading from the watermark minus 10 catches the late commit of policy 3. It reads a few rows again each time (15 rows in total instead of 13), and upserts absorb them. The window must be longer than your longest transaction, or the time between updated_at being set and the commit.</p>''',
        'advanced': '''
<p><strong>Save state after the data.</strong> In one variant, the watermark is saved before loading, and run 2 fails. Run 3 starts from the new watermark, so policies 3 and 8, read in the failed run, are never read again. Policy 2 survives only because its update falls inside the look-back. Saving the watermark after a successful load turns the same failure into a harmless rerun; the unit test shows no wrong rows.</p>
<p><strong>Deletes are invisible to watermarks.</strong> A deleted row has no updated_at to read. Even the best incremental strategy still shows policy 5 at the end. Three remedies: ask the source for soft deletes (a deleted flag with updated_at), use change data capture, which reads the database log and sees deletes, or compare keys periodically: read only the key column of the source, which is cheap, and remove keys that disappeared. With a key comparison, the lab has no wrong rows.</p>
<p><strong>Choose the watermark column carefully.</strong> It must be set on every insert and update, by the database or a trusted application path, and it must only increase for a given row. Check this with the source owner: bulk fixes run by administrators often bypass the application and leave updated_at unchanged. Clock differences between servers also matter if several write the column.</p>''',
        'architect': '''
<p><strong>Full loads are not old-fashioned.</strong> For small and medium tables, a full load is simple, always right and handles deletes. Read cost decides: 24 rows against 15 here, but millions against thousands in real systems. Many frameworks use full loads by default and incremental loads only above a size threshold, recorded in metadata.</p>
<p><strong>CDC when the source allows it.</strong> Change data capture reads the transaction log in commit order, so late commits, same-timestamp rows and deletes are all handled. It needs access to the log and more infrastructure. Where it is available for important tables, it is usually the better choice; watermarks remain the fallback for sources that offer only queries.</p>
<p><strong>Put the rules in metadata.</strong> Load type, watermark column, look-back length, key columns, and how often to run a key comparison are all per-dataset settings. The repository chapter showed checks that refuse an incremental load without a suitable watermark column; add one that refuses a look-back shorter than the agreed minimum.</p>
<p><strong>Reconcile.</strong> Whatever the strategy, compare counts and sums of key columns between source and copy regularly. That is how Calder found its problems, and how you will find yours before someone else does. A later chapter of this module builds that reconciliation.</p>''',
    },
    'diagrams': [
        {'id': 'timeline', 'title': 'Two rows that "updated_at > watermark" misses',
         'caption': 'From the lab. The extraction at 100 sets the watermark to 100. Policy 8 and policy 3 commit after it.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="wm-t wm-d" class="dg">
<title id="wm-t">Late and same-timestamp commits</title>
<desc id="wm-d">A time line from 90 to 110. The extraction happens at 100 and the watermark becomes 100. Policy 8 has updated_at 100 and commits at 101: greater than 100 is false, so it is missed. Policy 3 has updated_at 95 and commits at 105: it is below the watermark and missed even with greater or equal. A look-back of 10 reads from 90 and catches both.</desc>
<g class="dg-line"><line x1="40" y1="100" x2="610" y2="100"/><line x1="325" y1="40" x2="325" y2="160" stroke-dasharray="4 4"/></g>
<rect class="dg-acc" x="40" y="88" width="285" height="24" rx="3"/>
<g class="dg-txt"><text x="250" y="34">extraction at 100</text><text x="40" y="186">look-back from 90 catches both</text></g>
<rect class="dg-warn" x="340" y="50" width="250" height="36" rx="4"/><rect class="dg-warn" x="340" y="120" width="250" height="36" rx="4"/>
<g class="dg-mut"><text x="352" y="73">policy 8: updated_at 100, commit 101</text><text x="352" y="143">policy 3: updated_at 95, commit 105</text><text x="40" y="128">90</text><text x="298" y="128">100</text><text x="596" y="128">110</text></g></svg>'''},
        {'id': 'results', 'title': 'Seven strategies, one day',
         'caption': 'From the lab: rows read and rows wrong at the end. Upserts make repeated reads harmless.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="rs-t rs-d" class="dg">
<title id="rs-t">Results of seven load strategies</title>
<desc id="rs-d">Full reload: 24 read, 0 wrong. Id greater than last id: 10 read, 3 wrong. updated_at greater than watermark: 10 read, 3 wrong. Greater or equal: 13 read, 2 wrong. Greater or equal minus 10: 15 read, 1 wrong. Same with the watermark saved first and a failed run: 15 read, 3 wrong. Greater or equal minus 10 plus key compare: 15 read, 0 wrong.</desc>
<g class="dg-txt"><text x="10" y="26">strategy</text><text x="420" y="26">read</text><text x="520" y="26">wrong</text></g>
<g class="dg-mut"><text x="10" y="54">full reload every run</text><text x="10" y="80">id greater than last id</text><text x="10" y="106">updated_at greater than watermark</text><text x="10" y="132">updated_at greater or equal</text><text x="10" y="158">greater or equal, look-back 10</text><text x="10" y="184">same, watermark saved first, failure</text><text x="10" y="210">look-back 10 plus key compare</text>
<text x="430" y="54">24</text><text x="430" y="80">10</text><text x="430" y="106">10</text><text x="430" y="132">13</text><text x="430" y="158">15</text><text x="430" y="184">15</text><text x="430" y="210">15</text></g>
<rect class="dg-acc" x="510" y="40" width="60" height="20" rx="3"/><rect class="dg-warn" x="510" y="66" width="60" height="20" rx="3"/><rect class="dg-warn" x="510" y="92" width="60" height="20" rx="3"/><rect class="dg-warn" x="510" y="118" width="60" height="20" rx="3"/><rect class="dg-warn" x="510" y="144" width="60" height="20" rx="3"/><rect class="dg-warn" x="510" y="170" width="60" height="20" rx="3"/><rect class="dg-acc" x="510" y="196" width="60" height="20" rx="3"/>
<g class="dg-txt"><text x="535" y="55">0</text><text x="535" y="81">3</text><text x="535" y="107">3</text><text x="535" y="133">2</text><text x="535" y="159">1</text><text x="535" y="185">3</text><text x="535" y="211">0</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Replay one day of source changes against seven load strategies and explain each wrong row.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>source.py</code>. Which two changes have an updated_at that differs from their commit time, and why might that happen?',
            '<strong>Run</strong> <code>python watermark_lab.py</code>. Match each wrong row to its cause.',
            '<strong>Set the look-back to 4.</strong> Which row is missed again? What does that tell you about choosing the window?',
            '<strong>Explain</strong> why reading policy 7 twice did no harm. What would happen with plain inserts?',
            '<strong>Move the failure</strong> to run 3 in the "saved first" variant. Which rows are lost now?',
            '<strong>Add a soft delete</strong> (status "deleted" with a new updated_at) instead of the hard delete. Which strategies now see it?',
        ],
        'code': [
            tested('source.py: thirteen changes and three extraction times', 'watermarks/source.py'),
            tested('loads.py: seven strategies', 'watermarks/loads.py'),
            tested('watermark_lab.py', 'watermarks/watermark_lab.py', 'watermarks/watermark_lab'),
            tested('test_watermarks.py', 'watermarks/test_watermarks.py'),
        ],
        'verify': ul('Full reload: 24 rows read, none wrong.', 'Greater than watermark: policies 3, 5 and 8 wrong.', 'Look-back 10: only the deleted policy 5 wrong; with a key compare, none.', 'Watermark saved before a failed load: 3, 5 and 8 wrong.'),
        'extend': ul('Store the watermark in a table and update it in the same transaction as the load.', 'Run the key comparison only once a week and measure how long deleted rows survive.'),
    },
    'scenarios': [
        {'id': 'sc-lapses', 'title': 'Lapses that never arrived', 'industry': 'Insurance', 'kind': 'Late commits', 'context': 'A policy extract used updated_at greater than the last value.', 'architecture': 'Hourly incremental load from the policy database.', 'volume': 'Illustrative.',
         'problem': 'Some lapsed policies still showed as active.', 'symptoms': ul('Affected rows had an updated_at just before an extraction.', 'They were written by a long batch job in the source.'), 'impact': 'Premium income was overstated.',
         'investigation': ol('Compared affected rows\' updated_at with the extraction times.', 'Found the batch job set updated_at at its start and committed an hour later.'), 'root_cause': 'Rows committed after an extraction with an older updated_at fell below the watermark.', 'mitigation': 'A full reload.',
         'solution': 'Read from the watermark minus two hours, upsert by key, and agree with the source owner the maximum transaction length. A check refuses look-backs shorter than that.',
         'steps': ol('Find the longest transaction.', 'Set the look-back above it.', 'Upsert by key.', 'Reconcile daily.'), 'code': tested('Greater or equal with look-back', 'watermarks/loads.py'),
         'alternatives': ul('Change data capture from the log.'), 'tradeoffs': 'Rows read twice.', 'validation': 'Replay a day with the batch job.', 'monitoring': 'Rows changed inside the look-back on each run.',
         'interview': '"The row was older than the watermark when it finally arrived."'},
        {'id': 'sc-save-first', 'title': 'The watermark that moved without the data', 'industry': 'Banking', 'kind': 'State', 'context': 'A framework saved the watermark at the start of each load to "mark the run".', 'architecture': 'Watermark table updated before writing.', 'volume': 'Illustrative.',
         'problem': 'After a storage outage, a day of transactions was missing.', 'symptoms': ul('The failed run had moved the watermark.', 'Reruns read nothing new.'), 'impact': 'Reconciliation breaks and a manual reload.',
         'investigation': ol('Compared the watermark with the latest loaded row.'), 'root_cause': 'State was saved before the data was safe.', 'mitigation': 'Reset the watermark to the last loaded value.',
         'solution': 'The watermark is computed from the loaded data and saved in the same transaction as the write, or immediately after it succeeds.',
         'steps': ol('Load first.', 'Compute the watermark from what was loaded.', 'Save it in the same transaction.', 'Alert when watermark and data disagree.'), 'code': snippet('Load and watermark in one transaction', '''BEGIN;
INSERT INTO policy_copy (policy_id, status, updated_at)
SELECT policy_id, status, updated_at FROM policy_staging
ON CONFLICT (policy_id) DO UPDATE SET status = excluded.status, updated_at = excluded.updated_at;
UPDATE watermark SET value = (SELECT max(updated_at) FROM policy_staging) WHERE dataset = 'policy';
COMMIT;'''),
         'alternatives': ul('Store the watermark in the target table\'s own metadata.'), 'tradeoffs': 'None worth mentioning.', 'validation': 'Fail a load and rerun: no gap.', 'monitoring': 'Watermark versus maximum loaded value.',
         'interview': '"We marked the work done before doing it."'},
        {'id': 'sc-deleted', 'title': 'Deleted policies still counted', 'industry': 'Insurance', 'kind': 'Deletes', 'context': 'The source deleted cancelled quotes physically.', 'architecture': 'Incremental load by updated_at.', 'volume': 'Illustrative.',
         'problem': 'The copy had more quotes than the source.', 'symptoms': ul('Extra rows had no counterpart in the source.'), 'impact': 'Conversion rates were understated.',
         'investigation': ol('Compared key lists of source and copy.'), 'root_cause': 'Hard deletes leave nothing for a watermark to find.', 'mitigation': 'Removed the extra keys.',
         'solution': 'A nightly comparison of key columns only, which is cheap, removes or flags rows whose keys have gone. The source team was asked to add soft deletes for the future.',
         'steps': ol('Read source keys only.', 'Compare with copy keys.', 'Flag or remove missing ones.', 'Ask for soft deletes.'), 'code': tested('Key comparison', 'watermarks/loads.py'),
         'alternatives': ul('Change data capture.'), 'tradeoffs': 'An extra read of the key column.', 'validation': 'Counts match after the comparison.', 'monitoring': 'Keys removed per night.',
         'interview': '"A deleted row cannot tell you it is gone."'},
    ],
    'questions': [
        Q(1, 'E', 'full-incr', 'Conceptual', 'What is the difference between a full and an incremental load?', 'All or changes.', 'A full load reads the whole source and replaces the copy. An incremental load reads only rows changed since the last run, identified by a watermark.', 'Incremental saves reading, full is simpler and always complete.', 'CDC as a third option.', 'Thinking incremental is always better.', 'All every time, or only what changed.'),
        Q(2, 'E', 'watermark', 'Multiple choice', 'What is a watermark in an incremental load?', 'How far.', 'The saved value that marks how far the last run read, such as the largest updated_at.', 'The next run starts from it.', 'None needed.', 'Confusing it with event-time watermarks in streaming.', 'Where the last run stopped.', '#concepts',
          options=['The saved value that marks how far the last run read', 'A logo on a report', 'A column with row numbers', 'The time a job is scheduled'], answer=0),
        Q(3, 'E', 'deletes', 'Conceptual', 'Why can a watermark not detect hard deletes?', 'Nothing to read.', 'A deleted row no longer exists in the source, so no query on updated_at can return it. The copy keeps it until something compares keys or reads a log.', 'Deletes leave no trace in the table.', 'Soft deletes or CDC.', 'Expecting incremental loads to remove rows.', 'Gone rows cannot announce themselves.', '#lab'),
        Q(4, 'E', 'upsert', 'Conceptual', 'Why should incremental loads upsert by key rather than insert?', 'Repeats.', 'Because safe strategies read some rows again (greater or equal, look-back, reruns). An upsert updates the existing row; an insert would create duplicates.', 'Rereading must be harmless.', 'Delete and insert by key range.', 'Plain inserts with overlap.', 'Read again safely.', '#lab'),
        Q(5, 'I', 'gt-ge', 'Debugging', 'A load uses updated_at greater than the watermark, and a few rows with exactly the watermark time are missing. Why?', 'Same second.', 'Several rows can share the same updated_at; some were committed after the extraction read that value. Greater than skips them next time. Use greater or equal with upserts.', 'Timestamps are not unique.', 'Watermark on (updated_at, key) pairs.', 'Blaming the network.', 'Equal is not done yet.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'Write the extraction query for policy(policy_id, status, updated_at) using a watermark :wm and a look-back of 10 units.', 'Greater or equal, minus.', 'SELECT policy_id, status, updated_at\nFROM policy\nWHERE updated_at >= :wm - 10\nORDER BY updated_at, policy_id;', 'Catches late commits within the window.', 'A look-back in time units on timestamp columns.', 'Strictly greater than :wm.', 'Look back, then upsert.', '#lab',
          output='With :wm = 100 at the second extraction: policies 3 (95), 7, 8 (100), 2 (150) and 9 (160).'),
        Q(7, 'I', 'coding', 'Coding', 'Write a function that upserts a batch of rows (dict key -> row) into a target dict and returns the new watermark as the largest updated_at in the batch, or the old one if the batch is empty.', 'Update, then max.', "def apply(target, batch, wm):\n    target.update(batch)\n    return max((r['updated_at'] for r in batch.values()), default=wm)", 'The watermark comes from what was loaded.', 'Store it in the same transaction.', 'Computing the watermark from source max before loading.', 'Load, then mark.', '#lab',
          output="apply({}, {7: {'updated_at': 100}}, None) returns 100; apply(t, {}, 100) returns 100."),
        Q(8, 'I', 'save-first', 'Scenario', 'Why must the watermark be saved after the load, not before?', 'Failure in between.', 'If the load fails after the watermark moved, the next run starts beyond the rows that were never written, and they are lost. Saving after (or in the same transaction) makes a failure a simple rerun.', 'State must follow data.', 'Transactional update of data and watermark.', 'Saving it first to "mark the run".', 'Mark after the work is done.', '#lab'),
        Q(9, 'A', 'window', 'Scenario', 'How do you choose the length of the look-back window?', 'Longest delay.', 'Longer than the longest gap between updated_at being set and the commit, including batch jobs and clock differences between servers. Ask the source owner, check transaction logs, and add margin. Refuse shorter windows in metadata checks.', 'Too short misses rows, too long rereads more.', 'Measure late arrivals inside the window.', 'Picking a round number without evidence.', 'Longer than the slowest commit.', '#lab'),
        Q(10, 'A', 'column', 'Scenario', 'Which questions do you ask before trusting updated_at as a watermark?', 'Set always?', 'Is it set on every insert and update, including bulk fixes and administrative scripts? By the database or by the application? Can it go backwards? Do several servers with different clocks write it? Is it indexed for range reads?', 'The watermark is only as good as the column.', 'A database-maintained row version or log sequence.', 'Assuming the name means what it says.', 'Verify the column before relying on it.', '#concepts'),
        Q(11, 'A', 'cdc', 'Technology selection', 'When would you use CDC instead of watermarks?', 'Log order.', 'When the source allows log access and the table matters: CDC reads changes in commit order, so late commits, equal timestamps and deletes are handled, with low load on the source. Watermarks remain for sources that offer only queries or APIs.', 'Logs see what queries cannot.', 'Database change tracking features.', 'Using CDC for small tables where a full load is enough.', 'Log when possible, watermark when not.', '#concepts'),
        Q(12, 'A', 'full-default', 'Architecture design', 'A framework must choose between full and incremental per dataset. What rule would you put in metadata?', 'Size and capability.', 'Full by default for tables below a size threshold or without a reliable change column. Incremental with look-back and upsert above it, CDC where available for critical tables. Key comparison for incremental tables whose source deletes physically. Record the choice and reason per dataset.', 'Simple where possible, clever where needed.', 'Full loads weekly plus incremental daily.', 'Incremental everywhere to save time.', 'Full by default, incremental by need.', '#concepts'),
        Q(13, 'X', 'reconcile', 'Architecture design', 'How would you prove that an incremental copy is complete?', 'Compare.', 'Regularly compare counts and sums of important columns per key range or day between source and copy, compare key lists for deletes, and alert on differences. Store results so trends show. Run a full comparison after any change to the load strategy.', 'Proof needs comparison, not success messages.', 'Hash-based comparison of rows.', 'Trusting that every run succeeded.', 'Reconcile, do not assume.', '#concepts'),
        Q(14, 'X', 'backfill', 'Scenario', 'A bug made the incremental load miss three weeks of changes. How do you repair the copy?', 'Bounded reload.', 'Reload the affected range with the watermark set to its start minus the look-back, upserting by key, or run a full load if the range is large. Then run a key comparison for deletes and a reconciliation. Record the incident and the reason in the run log.', 'Idempotent loads make repairs simple.', 'A parallel copy built and swapped.', 'Patching individual rows by hand.', 'Reset, reload, reconcile.', '#concepts'),
        Q(15, 'X', 'multi-column', 'Open-ended', 'A source has no updated_at column at all. What are your options?', 'Other signals.', 'Ask the owner to add one maintained by the database; use database change tracking or CDC; use a row version column if the database has one; compare hashes of rows between runs; or keep a full load if the table is small enough. Choose by size, access and how often it changes.', 'There is always a way, at a cost.', 'Partition-level full loads by date.', 'Using an id watermark and missing updates.', 'No change column: ask, log, hash or reload.', '#concepts'),
    ],
    'mistakes': [
        M('updated_at greater than watermark', 'It looks obviously right.', 'Rows with equal or late timestamps missing.', 'Greater or equal, look-back, upsert.', 'Sources that commit in timestamp order.'),
        M('Id as watermark', 'Ids increase.', 'Updates and deletes missing.', 'A change column or CDC.', 'Append-only sources.'),
        M('Saving the watermark first', 'It marks the run.', 'Rows lost after failures.', 'Save after, or in the same transaction.', 'None.'),
        M('Ignoring hard deletes', 'Incremental seems complete.', 'Copy larger than source.', 'Key comparison, soft deletes or CDC.', 'Append-only sources.')],
    'decision': {'intro': 'Which strategy for which source?', 'rows': [
        ('Small table', 'Full load', 'Simple, complete, sees deletes.'),
        ('Large table with reliable updated_at', 'Greater or equal with look-back and upsert', 'Catches late and equal timestamps.'),
        ('Large table with hard deletes', 'Add a key comparison', 'Watermarks cannot see deletes.'),
        ('Critical table with log access', 'CDC', 'Commit order, deletes included.'),
        ('Append-only events', 'Id or offset watermark', 'No updates to miss.')]},
    'assessment': {
        'quiz': [
            Z('Full', 'How many rows did the full reload read?', ['24', '15', '10', '9'], 'All rows at every run.'),
            Z('Equal', 'Which policy did "greater than" miss because of an equal timestamp?', ['8', '3', '5', '2'], 'updated_at 100, committed at 101.'),
            Z('Late', 'Which policy needed the look-back?', ['3', '8', '7', '10'], 'updated_at 95, committed at 105.'),
            Z('Delete', 'What finally removed policy 5 from the copy?', ['A key comparison', 'The look-back', 'Greater or equal', 'Nothing'], 'Deletes need keys or logs.'),
            Z('Order', 'What went wrong when the watermark was saved first?', ['Rows from the failed run were never read again', 'Rows were duplicated', 'The look-back failed', 'Deletes were applied twice'], 'State moved without the data.'),
            Z('Id', 'Why did "id greater than last id" miss policy 2?', ['It was an update to an old row', 'It was deleted', 'It was late', 'Its id was too large'], 'Ids do not change on update.')],
        'assignment': '<p>Choose a table you know and describe its change behaviour: how updated_at is set, the longest transaction, how deletes happen. Simulate a day of changes including a late commit, an equal timestamp and a delete. Implement two strategies, one simple and one safe, show their results, and add a failure in one run. Write half a page recommending a strategy and its metadata settings.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: realistic change model 2, two strategies with results 3, failure handling 2, recommendation 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Greater or equal, minus a look-back, upsert by key.', 'The window must exceed the slowest commit.', 'Save the watermark after the data.', 'Deletes need keys, flags or logs.', 'Full loads are fine for small tables.'],
        'terms': [('Full load', 'Read all, replace.'), ('Incremental load', 'Read changes since the last run.'), ('Watermark', 'How far the last run got.'), ('Look-back window', 'Reading slightly before the watermark.'), ('Upsert', 'Insert or update by key.')],
        'configs': [('load_type', 'full or incremental', 'Full by default'), ('lookback', 'longer than the slowest commit', 'Checked in metadata'), ('key_compare', 'nightly or weekly', 'For hard deletes')],
        'practices': ['Verify the watermark column with the owner.', 'Reconcile counts and sums regularly.', 'Prefer CDC for critical tables.'],
        'talking': ['The row was older than the watermark when it finally arrived.', 'We marked the work done before doing it.', 'A deleted row cannot tell you it is gone.']},
    'references': [
        {'title': 'PostgreSQL: transaction isolation', 'url': 'https://www.postgresql.org/docs/current/transaction-iso.html', 'version': 'current', 'note': 'Why rows can become visible after an extraction has read past their timestamp.'},
        {'title': 'Debezium connector for PostgreSQL', 'url': 'https://debezium.io/documentation/reference/stable/connectors/postgresql.html', 'version': 'stable', 'note': 'Change data capture from the log, including deletes.'},
        {'title': 'About change tracking (SQL Server)', 'url': 'https://learn.microsoft.com/en-us/sql/relational-databases/track-changes/about-change-tracking-sql-server', 'version': 'current', 'note': 'A database feature that tracks changed keys without timestamps.'},
        {'title': 'Incremental Load Reference (MiTechShots)', 'url': 'https://mitechshots.com/Incremental%20Load%20Reference.html', 'version': 'current', 'note': 'This site\'s quick reference on incremental patterns.'}],
}
