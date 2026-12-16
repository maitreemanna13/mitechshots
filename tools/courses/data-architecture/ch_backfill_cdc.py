"""Chapter: Backfill, incremental loads and CDC for migration (Module 12).

Original explanations, examples and diagrams. Tested code: tools/course_code/cdc (Python standard library and SQLite;
triggers stand in for log-based CDC). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'backfill-incremental-cdc',
    'title': 'Backfill, Incremental Loads and CDC: Moving Data While the Source Keeps Changing',
    'description': 'Chunked backfills, CDC start positions, timestamp watermarks and idempotent replay, '
                   'tested on a SQLite source that changes during the copy.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10, SQLite 3 (standard library). AWS DMS, Debezium and GoldenGate behaviour described as of 2026-12-16.',
    'lab_minutes': 40,
    'prerequisites': ['Dependency discovery and migration waves (this module).', 'Change data capture basics (Module 3).'],
    'objectives': [
        'Explain why the CDC position must be taken before the backfill starts.',
        'Bound a chunked backfill and explain what happens otherwise.',
        'Compare log-based CDC with timestamp watermarks, including deletes.',
        'Make change application idempotent and resumable.',
        'Size the catch-up from the change rate.',
    ],
    'why': '<p>Calder Mutual\'s first full copy of the claims table took nine days, while claims kept changing. The team then started CDC and found thousands of rows that disagreed with the source.</p>'
           '<p>The lab backfills 5,000 rows in 10 chunks while 400 changes happen, then 300 more. Capturing changes from a position recorded before the backfill gives an exact copy after 700 changes. Starting CDC after the backfill leaves 99 rows missing, 22 extra and 127 different. A timestamp watermark catches every insert and update but leaves 65 deleted rows behind. Replaying the full log a second time changes nothing. With ten times the change rate, the late CDC start gets 2,113 rows wrong, and the early position still gives an exact copy.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Migration Lead'],
    'outcomes': ['A backfill and CDC design.', 'A catch-up estimate.', 'Idempotent apply logic.'],
    'concepts': {
        'simple': ul(
            '<strong>Backfill</strong>: the one-off copy of existing data. <strong>Incremental</strong>: later changes only.',
            '<strong>CDC</strong> reads changes (inserts, updates, deletes) from the database log, in commit order.',
            '<strong>Watermark</strong>: a column such as updated_at used to pull rows changed since last time.',
            '<strong>Rule</strong>: record the CDC position first, then backfill, then replay changes from that position.'),
        'intermediate': '''
<p><strong>Why the position comes first.</strong> A long backfill copies early chunks days before late ones; changes to early chunks after they were copied exist only in the log. Starting CDC after the backfill misses them, which is exactly the 99 missing, 22 extra and 127 different rows in the lab.</p>
<p><strong>Bound the backfill.</strong> Fix the upper key (or a snapshot) when the backfill starts. Rows inserted later belong to CDC. Without a bound, a busy table can keep the backfill chasing new inserts.</p>
<p><strong>Tools.</strong> AWS DMS supports "full load and ongoing replication", recording the start position for you; Debezium takes a snapshot then streams from a recorded log position; on Databricks, applying changes uses MERGE or the declarative <code>AUTO CDC</code> flow (formerly APPLY CHANGES) in Lakeflow pipelines.</p>''',
        'advanced': '''
<p><strong>Idempotent apply.</strong> Upsert the after-image by key and delete by key, in log order. Then replaying changes the target already contains is harmless, so restarts can resume from a slightly earlier position safely. Store the last applied position with the target, in the same transaction where possible.</p>
<p><strong>Watermarks miss things.</strong> They cannot see deletes (unless soft-deleted), miss updates that do not touch the column (batch fixes, triggers disabled), and struggle with clock skew and long transactions committing with old timestamps. Use an overlap window and periodic full reconciliation, or use log-based CDC.</p>
<p><strong>Catch-up maths.</strong> The target catches up only if its apply rate exceeds the source change rate. At 2,000 changes a second with an apply rate of 5,000, a nine-day backlog of about 1.56 billion changes takes about 6 days, because the net rate is only 3,000 a second.</p>''',
        'architect': '''
<p><strong>Log retention is a hard constraint.</strong> The source must keep logs from the recorded position until the target has caught up: backfill time plus catch-up time plus a margin. Agree it with the source DBAs before the backfill starts.</p>
<p><strong>Large tables.</strong> Backfill from a consistent export (snapshot, backup restore, or storage-level copy) when that is faster than querying, but record the log position that the export corresponds to.</p>
<p><strong>Ordering and keys.</strong> Changes must be applied in commit order per key. Tables without primary keys cannot be applied reliably; add a key or use full-row comparison. Watch for schema changes in the log during long migrations.</p>''',
    },
    'diagrams': [
        {'id': 'timeline', 'title': 'Where CDC must start',
         'caption': 'From the lab: a CDC position before the backfill converges; a start after it does not.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="cd-t cd-d" class="dg">
<title id="cd-t">CDC timeline</title>
<desc id="cd-d">The timeline shows position recorded, backfill with 400 changes, then 300 more changes. Replaying from the recorded position gives 0 differences. Starting after the backfill leaves 248 differences.</desc>
<line class="dg-line" x1="20" y1="90" x2="620" y2="90"/>
<rect class="dg-box" x="80" y="70" width="280" height="40" rx="4"/><rect class="dg-box" x="370" y="70" width="180" height="40" rx="4"/>
<g class="dg-txt"><text x="90" y="95">backfill · 400 changes</text><text x="380" y="95">300 more changes</text></g>
<line class="dg-acc" x1="70" y1="40" x2="70" y2="130"/><line class="dg-warn" x1="365" y1="40" x2="365" y2="130"/>
<g class="dg-mut"><text x="20" y="34">CDC from here: 700 changes, exact</text><text x="300" y="150">CDC from here: 99 missing, 22 extra, 127 different</text>
<text x="20" y="180">watermark instead: 65 deleted rows left behind</text></g></svg>'''},
        {'id': 'methods', 'title': 'Change capture methods',
         'caption': 'What each method can see.',
         'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="mt-t mt-d" class="dg">
<title id="mt-t">Methods</title>
<desc id="mt-d">Log-based CDC sees inserts, updates and deletes in commit order. Timestamp watermarks see inserts and updates that touch the column, not deletes. Full compare sees everything but is expensive.</desc>
<g class="dg-txt"><text x="10" y="30">method</text><text x="230" y="30">inserts</text><text x="320" y="30">updates</text><text x="410" y="30">deletes</text><text x="500" y="30">cost</text></g>
<g class="dg-mut"><text x="10" y="64">log-based CDC</text><text x="230" y="64">yes</text><text x="320" y="64">yes</text><text x="410" y="64">yes</text><text x="500" y="64">log access</text>
<text x="10" y="98">timestamp watermark</text><text x="230" y="98">yes</text><text x="320" y="98">if stamped</text><text x="410" y="98">no</text><text x="500" y="98">low</text>
<text x="10" y="132">full compare</text><text x="230" y="132">yes</text><text x="320" y="132">yes</text><text x="410" y="132">yes</text><text x="500" y="132">high</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Backfill a changing SQLite table and compare three catch-up methods.',
        'setup': '<p>Python 3.10 or later; standard library only (sqlite3). Triggers stand in for a database log.</p>',
        'steps': [
            '<strong>Run</strong> <code>python cdc_lab.py</code>. Explain each of the 99 missing, 22 extra and 127 different rows by category.',
            '<strong>Remove</strong> the upper key bound in <code>backfill</code> (carefully, with a chunk limit). What happens?',
            '<strong>Change</strong> one update in <code>churn</code> so it does not set updated_at. What does the watermark miss now?',
            '<strong>Apply</strong> the log out of order (newest first). Does the target still converge?',
            '<strong>Store</strong> the position in a table in the target and resume from it after a simulated crash.',
            '<strong>Estimate</strong> catch-up time for your largest table from its change rate.',
        ],
        'code': [
            tested('cdc.py: source, triggers, backfill, apply', 'cdc/cdc.py'),
            tested('cdc_lab.py', 'cdc/cdc_lab.py', 'cdc/cdc_lab'),
            tested('test_cdc.py', 'cdc/test_cdc.py'),
        ],
        'verify': ul('CDC from the recorded position: 700 changes, exact match.', 'Late CDC start: 99 missing, 22 extra, 127 different.', 'Watermark: 65 extra rows.', 'Second replay: still exact.'),
        'extend': ul('Add soft deletes so the watermark can see them.', 'Add an overlap window to the watermark and count duplicates.'),
    },
    'scenarios': [
        {'id': 'sc-late', 'title': 'CDC started after the copy', 'industry': 'Insurance', 'kind': 'CDC', 'context': 'Nine-day full copy, then CDC.', 'architecture': 'Oracle to Delta.', 'volume': 'Billions of rows.',
         'problem': 'Thousands of differences.', 'symptoms': ul('Reconciliation failures in early chunks.'), 'impact': 'Re-copy needed.',
         'investigation': ol('Compared by key range.'), 'root_cause': 'Position taken after backfill.', 'mitigation': 'Re-ran with the right position.',
         'solution': 'Record the log position first; backfill; replay from the position.',
         'steps': ol('Record position.', 'Backfill.', 'Replay.'), 'code': snippet('Order', '''start = last_seq(src)
backfill(src, [tgt], ...)
apply_log(src, tgt, start)''', 'python'),
         'alternatives': ul('DMS full load and CDC.'), 'tradeoffs': 'Longer log retention.', 'validation': 'Zero differences.', 'monitoring': 'Replication lag.',
         'interview': '"Position first, then copy."'},
        {'id': 'sc-ghost', 'title': 'Ghost rows in the lakehouse', 'industry': 'Retail', 'kind': 'Watermark', 'context': 'updated_at incremental loads.', 'architecture': 'Batch ELT.', 'volume': 'Illustrative.',
         'problem': 'Cancelled orders still in reports.', 'symptoms': ul('Counts above source.'), 'impact': 'Overstated revenue.',
         'investigation': ol('Compared keys.'), 'root_cause': 'Deletes invisible to watermarks.', 'mitigation': 'Weekly full compare.',
         'solution': 'Log-based CDC, or soft deletes plus periodic key reconciliation.',
         'steps': ol('Switch method.', 'Reconcile keys.', 'Monitor.'), 'code': snippet('Find', '''SELECT t.id FROM target t LEFT JOIN source s ON s.id = t.id WHERE s.id IS NULL''', 'sql'),
         'alternatives': ul('Soft delete flags.'), 'tradeoffs': 'Log access needed.', 'validation': 'Key counts equal.', 'monitoring': 'Extra keys.',
         'interview': '"Watermarks cannot see deletes."'},
        {'id': 'sc-retention', 'title': 'The log was gone', 'industry': 'Banking', 'kind': 'Retention', 'context': 'Backfill took longer than planned.', 'architecture': 'Log-based CDC.', 'volume': 'Large.',
         'problem': 'Log purged before catch-up.', 'symptoms': ul('CDC task failed: position not found.'), 'impact': 'Restart from scratch.',
         'investigation': ol('Checked retention.'), 'root_cause': 'Retention shorter than backfill plus catch-up.', 'mitigation': 'Extended retention.',
         'solution': 'Agree retention covering backfill, catch-up and margin before starting.',
         'steps': ol('Estimate durations.', 'Set retention.', 'Monitor.'), 'code': snippet('Rule', '''retention >= backfill + catch_up + margin''', 'text'),
         'alternatives': ul('Faster snapshot export.'), 'tradeoffs': 'Disk on source.', 'validation': 'Retention check.', 'monitoring': 'Oldest retained position.',
         'interview': '"Log retention is a hard constraint."'},
    ],
    'questions': [
        Q(1, 'E', 'order', 'Conceptual', 'In what order do you take the CDC position and run the backfill?', 'First.', 'Record the position, then backfill, then replay from the position.', 'Correctness.', 'Snapshot with position.', 'Starting CDC after.', 'Position first.'),
        Q(2, 'E', 'deletes', 'Multiple choice', 'What can a timestamp watermark not see?', 'Gone rows.', 'Deletes.', 'Limits.', 'Soft deletes.', 'Trusting watermarks.', 'Deletes.', '#concepts',
          options=['Deletes', 'Inserts', 'Updates that set updated_at', 'New tables'], answer=0),
        Q(3, 'E', 'bound', 'Conceptual', 'Why fix the upper key when a backfill starts?', 'Chasing.', 'New inserts belong to CDC; without a bound the backfill can chase inserts for ever.', 'Termination.', 'Snapshot.', 'Unbounded loops.', 'Stop chasing.'),
        Q(4, 'E', 'tools', 'Conceptual', 'Name three log-based CDC tools.', 'Common.', 'AWS DMS, Debezium, Oracle GoldenGate.', 'Landscape.', 'Fivetran, Qlik Replicate.', 'Watermark scripts.', 'DMS, Debezium, GoldenGate.'),
        Q(5, 'I', 'coding', 'Coding', 'Write an idempotent apply step for one change.', 'Upsert or delete.', "def apply(tgt, op, image):\n    if op == 'D':\n        tgt.execute('DELETE FROM claims WHERE id = ?', (image[0],))\n    else:\n        tgt.execute('INSERT OR REPLACE INTO claims VALUES (?,?,?,?,?)', image)", 'Safe replays.', 'MERGE in Delta.', 'Plain INSERT.', 'Upsert after-image.', '#lab',
          output='Replaying the full log twice leaves 0 differences.'),
        Q(6, 'I', 'late', 'Debugging', 'Rows in early chunks disagree after migration. Why?', 'Timing.', 'They changed after being copied, before CDC started; the changes were never captured.', 'Diagnosis.', 'Re-copy chunks.', 'Blaming the tool.', 'Late CDC start.', '#lab'),
        Q(7, 'I', 'catch', 'Scenario', 'Source changes 2,000 a second; apply does 5,000. Backlog 1.56 billion. Catch-up time?', 'Net rate.', '1.56e9 / 3,000 ≈ 520,000 s ≈ 6 days. Net rate is apply minus change, not apply alone.', 'Sizing.', 'Parallel apply.', 'Using 5,000 alone.', 'About 6 days.', '#concepts'),
        Q(8, 'I', 'resume', 'Scenario', 'Where do you store the applied position?', 'With the data.', 'In the target, in the same transaction as the applied changes where possible.', 'Exactly once.', 'Checkpoint files.', 'Separate store updated later.', 'Same transaction.', '#concepts'),
        Q(9, 'A', 'retention', 'Scenario', 'How long must source logs be retained?', 'Sum.', 'At least backfill plus catch-up plus a margin, from the recorded position.', 'Constraint.', 'Archive logs.', 'Default retention.', 'Backfill plus catch-up plus margin.', '#concepts'),
        Q(10, 'A', 'nokey', 'Scenario', 'A table has no primary key. What now?', 'Identity.', 'Add a key or a unique combination; otherwise use full-row comparison and reloads.', 'Apply needs keys.', 'Row hashes.', 'Apply blindly.', 'Add a key.', '#concepts'),
        Q(11, 'A', 'export', 'Scenario', 'A 40 TB table backfills too slowly by query. Options?', 'Bulk.', 'Use a consistent export, backup restore or storage copy with its log position, then CDC from it.', 'Speed.', 'Parallel chunks.', 'Losing the position.', 'Export with position.', '#concepts'),
        Q(12, 'A', 'databricks', 'Configuration', 'How do you apply CDC into Delta?', 'Declarative.', 'MERGE by key in order, or AUTO CDC (formerly APPLY CHANGES) in Lakeflow declarative pipelines with a sequence column.', 'Target.', 'Overwrite partitions.', 'Unordered MERGE.', 'MERGE or AUTO CDC.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the claims backfill and CDC for Calder Mutual.', 'End to end.', 'DMS full load and ongoing replication (or snapshot export with position), retention agreed, landing to S3, AUTO CDC into Delta, position stored with target, catch-up estimated, reconciliation before cutover.', 'Complete.', 'Debezium on MSK.', 'Watermarks only.', 'Position, backfill, replay, reconcile.', '#lab'),
        Q(14, 'X', 'schema', 'Open-ended', 'How do you handle schema changes during a long CDC?', 'Drift.', 'Freeze changes where possible; otherwise capture DDL, evolve the target schema in step, and test apply on changed tables.', 'Long runs.', 'Pause and resync.', 'Ignoring DDL.', 'Freeze or evolve in step.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Watermarks or log-based CDC for the migration?', 'Deletes and load.', 'Log-based CDC for correctness and low source load; watermarks only where deletes are impossible or soft, with periodic reconciliation.', 'Trade-off.', 'Full reloads for small tables.', 'Watermarks everywhere.', 'Log-based by default.', '#concepts'),
    ],
    'mistakes': [
        M('Starting CDC after the backfill', 'Seems logical.', 'Lost changes.', 'Position first.', 'Static tables.'),
        M('Watermarks for deletes', 'Simple.', 'Ghost rows.', 'Log-based CDC.', 'Soft deletes.'),
        M('Unbounded backfill', 'Copies everything.', 'Never finishes.', 'Fix the upper key.', 'Append-free tables.'),
        M('Short log retention', 'Default settings.', 'Restart.', 'Plan retention.', 'Quick copies.')],
    'decision': {'intro': 'Which capture method?', 'rows': [
        ('Deletes matter, log access possible', 'Log-based CDC', 'Complete.'),
        ('Append-only or soft deletes', 'Watermark with overlap', 'Simple.'),
        ('Small table', 'Full reload', 'Cheap.'),
        ('Huge table', 'Export with position, then CDC', 'Speed.')]},
    'assessment': {
        'quiz': [
            Z('Exact', 'Which method matched the source?', ['CDC from a position taken before', 'CDC started after', 'Watermark', 'None'], 'Position first.'),
            Z('Ghost', 'How many extra rows did the watermark leave?', ['65', '22', '0', '99'], 'Deletes.'),
            Z('Missing', 'Why were 99 rows missing with late CDC?', ['Inserted during backfill above the bound', 'Deleted', 'Duplicates', 'Schema change'], 'CDC\'s job.'),
            Z('Replay', 'What did the second replay change?', ['Nothing', '700 rows', '65 rows', 'Everything'], 'Idempotent.'),
            Z('Chunks', 'How many chunks?', ['10', '20', '5', '500'], 'Bounded.'),
            Z('Net', 'Catch-up depends on…', ['Apply rate minus change rate', 'Apply rate only', 'Table size only', 'Chunk size'], 'Net rate.')],
        'assignment': '<p>Design backfill and CDC for one large, busy table: method, where the position is recorded, backfill approach and bound, retention, apply logic, position storage, catch-up estimate and reconciliation.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: ordering 3, apply 2, retention and catch-up 3, reconciliation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Position, backfill, replay.', 'Bound the backfill.', 'Watermarks miss deletes.', 'Idempotent apply in order.', 'Store position with data.', 'Retention covers everything.'],
        'terms': [('Backfill', 'One-off historical copy.'), ('CDC', 'Changes from the log.'), ('Watermark', 'Column-based incremental.'), ('After-image', 'Row as it is after the change.'), ('Position', 'Log location to resume from.')],
        'configs': [('chunk', 'cdc.run', 'Backfill chunk size'), ('changes_per_chunk', 'cdc.run', 'Change rate'), ('start_seq', 'cdc.run', 'CDC position')],
        'practices': ['Full load plus CDC tasks.', 'Reconcile before cutover.', 'Monitor lag.', 'Agree retention.'],
        'talking': ['Position first, then copy.', 'Watermarks cannot see deletes.', 'Catch-up is net rate.']},
    'references': [
        {'title': 'AWS DMS: full load and CDC tasks', 'url': 'https://docs.aws.amazon.com/dms/latest/userguide/CHAP_Task.CDC.html', 'version': 'current', 'note': 'Start positions.'},
        {'title': 'Debezium documentation: snapshots', 'url': 'https://debezium.io/documentation/', 'version': '3.x', 'note': 'Snapshot then stream.'},
        {'title': 'Databricks: AUTO CDC APIs', 'url': 'https://docs.databricks.com/aws/en/ldp/cdc', 'version': 'current', 'note': 'Applying changes.'},
        {'title': 'SQLite: CREATE TRIGGER', 'url': 'https://www.sqlite.org/lang_createtrigger.html', 'version': '3', 'note': 'Lab mechanism.'}],
}
