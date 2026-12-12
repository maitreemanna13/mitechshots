"""Chapter: MERGE, CDC processing and SCD Type 2 on Delta (Module 4).

Original explanations, examples and diagrams. Tested code: tools/course_code/delta_merge and the silver step of
tools/course_code/lakehouse_pipeline (delta-spark 3.2.0).
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'merge-cdc-scd2',
    'title': 'MERGE, CDC Processing and SCD Type 2 on Delta',
    'description': 'Apply CDC batches to Delta tables with MERGE: duplicates, ordering, deletes, reruns, and an SCD Type 2 '
                   'dimension kept with a single statement.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'PySpark 3.5.0, Delta Lake 3.2.0, Python 3.10.',
    'lab_minutes': 50,
    'prerequisites': ['Slowly Changing Dimensions (Module 1), CDC with Debezium (Module 3) and Delta Lake Internals.'],
    'objectives': [
        'Explain why a raw CDC batch cannot be merged directly.',
        'Write a MERGE that survives duplicates, out-of-order changes, deletes and reruns.',
        'Maintain an SCD Type 2 dimension with one MERGE.',
        'Handle the case MERGE alone does not: an old change that arrives after a delete.',
        'Reduce what a MERGE has to read and rewrite.',
    ],
    'why': '<p>MERGE looks like one statement that solves CDC. It is the last step of four: pick the latest change per key, decide '
           'what a delete means, guard against old changes, then merge. Skip one and the job either fails with a multiple-match '
           'error or, worse, succeeds with wrong data.</p>'
           '<p>The lab feeds one awkward batch (three changes for the same key, one of them old, plus a delete and an insert) to a '
           'naive MERGE, then to a correct one, then builds history with SCD Type 2. Every result is checked twice, because jobs '
           'are retried.</p>',
    'roles': ['Data Engineer', 'Analytics Engineer'],
    'outcomes': ['A CDC MERGE that can be rerun safely.', 'An SCD Type 2 load in one statement.',
                 'A checklist for reviewing MERGE jobs.'],
    'concepts': {
        'simple': ul(
            '<strong>MERGE</strong> compares source rows with a target table on a condition, then updates, deletes or inserts.',
            '<strong>CDC batch</strong>: changes from a database, each with a key, an operation and an order (a log position, '
            'sequence number or commit time).',
            '<strong>Idempotent</strong>: running the same batch twice gives the same table.',
            '<strong>SCD Type 2</strong>: keep every version of a row with a validity range and a current flag.'),
        'intermediate': '''
<p><strong>One source row per target row.</strong> The lab batch holds three changes for id 1. The naive MERGE is rejected with
<code>DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE</code>: Delta will not guess which change should win.</p>
<p><strong>The correct shape.</strong> Keep the latest change per key with <code>row_number()</code> ordered by sequence, then
merge with three clauses: delete when the operation is a delete, update when it is not, insert when there is no match and the
change is not a delete. The lab's metrics read: updated 1, deleted 1, inserted 1.</p>
<p><strong>A sequence guard.</strong> <code>s.seq &gt; t.seq</code> ignores a change older than what the table already has. It also
makes the rerun harmless: applying the same batch again changes nothing.</p>''',
        'advanced': '''
<p><strong>The gap: a late change after a delete.</strong> Once the row is gone, so is its sequence number. If an update with
seq 8 arrives after a delete with seq 13, there is no target row to compare with and the MERGE inserts it: a deleted customer
returns. Two fixes: keep a tombstone (an <code>is_deleted</code> flag plus the sequence) and filter it in a view, or keep recent
deletes in a side table and anti-join them before merging. Choose a retention longer than the longest possible delay.</p>
<p><strong>SCD Type 2 in one MERGE.</strong> A changed customer needs two actions: close the old row and insert a new one, but
MERGE takes one action per source row. So the source is doubled: each change appears once with its key, to close the current row
or insert a new customer, and changed customers appear again with a NULL key, which never matches and so is inserted.</p>
<p><strong>Reading less.</strong> MERGE must find every file that could hold a match. Add a partition or range predicate to the
ON clause when you can prove it is safe, cluster the target by the merge key, and broadcast a small source.</p>''',
        'architect': '''
<p><strong>Where each concern lives.</strong> Keep raw changes in bronze, unmerged, so that any silver table can be rebuilt.
Deduplicate and merge in silver. Build Type 2 history only for attributes where somebody asks "what was it then?", since
history multiplies rows and complicates every join.</p>
<p><strong>One writer per table.</strong> Two MERGE jobs on one table will conflict sooner or later. Union their sources or
separate them by partition.</p>
<p><strong>Managed alternatives.</strong> Databricks pipelines offer declarative CDC (AUTO CDC, earlier called APPLY CHANGES) that
handles ordering, deletes and Type 2 from a key and a sequence column. Understanding the hand-written version is how you check
that its settings are right.</p>''',
    },
    'diagrams': [
        {'id': 'steps', 'title': 'From raw batch to safe MERGE',
         'caption': 'From the lab: five changes become three actions.',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="st-t st-d" class="dg">
<title id="st-t">Four steps of CDC processing</title>
<desc id="st-d">Five changes enter. Keeping the latest per key leaves three. The sequence guard compares with the target. MERGE updates one row, deletes one and inserts one.</desc>
<rect class="dg-box" x="10" y="35" width="130" height="64" rx="4"/><g class="dg-acc"><rect x="175" y="35" width="130" height="64" rx="4"/><rect x="340" y="35" width="130" height="64" rx="4"/><rect x="505" y="35" width="125" height="64" rx="4"/></g>
<g class="dg-txt"><text x="20" y="62">raw batch</text><text x="185" y="62">latest per key</text><text x="350" y="62">seq guard</text><text x="515" y="62">MERGE</text></g>
<g class="dg-mut"><text x="20" y="84">5 changes</text><text x="185" y="84">3 changes</text><text x="350" y="84">s.seq &gt; t.seq</text><text x="515" y="84">1 u, 1 d, 1 i</text></g>
<g class="dg-line"><line x1="140" y1="67" x2="175" y2="67"/><line x1="305" y1="67" x2="340" y2="67"/><line x1="470" y1="67" x2="505" y2="67"/></g></svg>'''},
        {'id': 'resurrect', 'title': 'How a deleted row comes back',
         'caption': 'The guard needs a row to compare with. A tombstone keeps one.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="re-t re-d" class="dg">
<title id="re-t">Late change after a delete</title>
<desc id="re-d">Hard delete: after delete at seq 13 the row is gone, and a late update with seq 8 is inserted. Tombstone: the row stays with is_deleted true and seq 13, so seq 8 is ignored.</desc>
<g class="dg-txt"><text x="10" y="22">hard delete</text><text x="10" y="104">tombstone</text></g>
<g class="dg-box"><rect x="120" y="8" width="150" height="48" rx="4"/><rect x="300" y="8" width="140" height="48" rx="4"/><rect x="120" y="90" width="150" height="48" rx="4"/><rect x="300" y="90" width="140" height="48" rx="4"/></g>
<rect class="dg-warn" x="470" y="8" width="160" height="48" rx="4"/><rect class="dg-acc" x="470" y="90" width="160" height="48" rx="4"/>
<g class="dg-txt"><text x="130" y="28">delete, seq 13</text><text x="310" y="28">late u, seq 8</text><text x="480" y="28">inserted again</text><text x="130" y="110">delete, seq 13</text><text x="310" y="110">late u, seq 8</text><text x="480" y="110">ignored</text></g>
<g class="dg-mut"><text x="130" y="47">row removed</text><text x="310" y="47">no match</text><text x="480" y="47">wrong</text><text x="130" y="129">flag kept, seq 13</text><text x="310" y="129">8 is not &gt; 13</text><text x="480" y="129">correct</text></g>
<g class="dg-line"><line x1="270" y1="32" x2="300" y2="32"/><line x1="440" y1="32" x2="470" y2="32"/><line x1="270" y1="114" x2="300" y2="114"/><line x1="440" y1="114" x2="470" y2="114"/></g></svg>'''},
        {'id': 'scd2', 'title': 'The staged union for SCD Type 2',
         'caption': 'From the lab: customer 1 moves, customer 2 does not change, customer 3 is new.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="s2-t s2-d" class="dg">
<title id="s2-t">Staged union</title>
<desc id="s2-d">Source rows with key 1, 2 and 3 and one extra row with a NULL key for customer 1. Key 1 matches and closes Bristol at 12. The NULL row inserts York from 12. Key 2 matches with no change. Key 3 inserts Hull from 10.</desc>
<g class="dg-txt"><text x="10" y="18">source row</text><text x="300" y="18">effect on the dimension</text></g>
<g class="dg-acc"><rect x="10" y="28" width="250" height="32" rx="3"/><rect x="10" y="68" width="250" height="32" rx="3"/><rect x="10" y="148" width="250" height="32" rx="3"/></g><rect class="dg-box" x="10" y="108" width="250" height="32" rx="3"/>
<g class="dg-txt"><text x="20" y="49">key 1, York</text><text x="20" y="89">key NULL, customer 1, York</text><text x="20" y="129">key 2, Bath</text><text x="20" y="169">key 3, Hull</text></g>
<g class="dg-mut"><text x="300" y="49">match: close Bristol, valid_to 12</text><text x="300" y="89">no match: insert York from 12, current</text><text x="300" y="129">match, same city: nothing</text><text x="300" y="169">no match: insert Hull from 10, current</text></g>
<g class="dg-line"><line x1="260" y1="44" x2="294" y2="44"/><line x1="260" y1="84" x2="294" y2="84"/><line x1="260" y1="124" x2="294" y2="124"/><line x1="260" y1="164" x2="294" y2="164"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Apply an awkward CDC batch correctly, prove reruns are safe, and keep Type 2 history.',
        'setup': '<p>Java 8, 11 or 17, PySpark 3.5 and <code>pip install delta-spark==3.2.0</code>.</p>',
        'steps': [
            '<strong>Work out by hand</strong> the final table for <code>BATCH</code> in <code>merge_lab.py</code>.',
            '<strong>Run</strong> <code>python merge_lab.py</code> and read the naive MERGE\'s error.',
            '<strong>Compare</strong> the table after the first and second application.',
            '<strong>Trace</strong> the Type 2 result: which source row produced each line?',
            '<strong>Cause the gap</strong>: merge a late update for id 2 with seq 8 and watch the customer return. Then add a '
            'tombstone and repeat.',
            '<strong>Read</strong> <code>_silver_batch</code> in <code>pipeline.py</code>: the same pattern inside a stream.',
        ],
        'code': [
            tested('merge_lab.py', 'delta_merge/merge_lab.py', 'delta_merge/merge_lab'),
            tested('pipeline.py: the pattern in a streaming silver step', 'lakehouse_pipeline/pipeline.py'),
            snippet('Tombstones instead of hard deletes', '''MERGE INTO customers t USING latest s ON t.id = s.id
WHEN MATCHED AND s.seq > t.seq THEN UPDATE SET
     name = s.name, city = s.city, seq = s.seq, is_deleted = (s.op = 'd')
WHEN NOT MATCHED THEN INSERT (id, name, city, seq, is_deleted)
     VALUES (s.id, s.name, s.city, s.seq, s.op = 'd');

CREATE VIEW customers_current AS SELECT id, name, city FROM customers WHERE NOT is_deleted;'''),
        ],
        'verify': ul('The naive MERGE is rejected for multiple source matches.',
                     'After the correct MERGE: (1, York, 12) and (3, Hull, 10); customer 2 is deleted.',
                     'Applying the batch again gives the same two rows.',
                     'The dimension has 4 rows, customer 1 twice, and still 4 after a rerun.'),
        'extend': ul('Add the tombstone version to the lab with a test for the late update.',
                     'Add a late-arriving change to the Type 2 load (seq between two versions) and split the range correctly.'),
    },
    'scenarios': [
        {'id': 'sc-ghosts', 'title': 'Customers who came back after deletion', 'industry': 'Telecoms', 'kind': 'Data quality',
         'context': 'Two CDC topics could deliver out of order after a connector restart.',
         'architecture': 'Kafka to bronze, hourly MERGE.', 'volume': 'Illustrative.',
         'problem': 'Some closed accounts were active again.', 'symptoms': ul('Accounts with no open contract.'),
         'impact': 'Bills sent to former customers.',
         'investigation': ol('Listed bronze changes for one account by sequence and by arrival.'),
         'root_cause': 'Old updates merged after a hard delete.', 'mitigation': 'Deleted the returned rows.',
         'solution': 'Tombstones with a sequence, and a view for consumers.',
         'steps': ol('Add the flag.', 'Rebuild silver from bronze.', 'Publish the view.'),
         'code': snippet('Find them', "SELECT id FROM bronze.account_changes GROUP BY id\nHAVING max_by(op, seq) = 'd' "
                         "AND max_by(op, arrived_at) <> 'd';"),
         'alternatives': ul('A side table of recent deletes.'), 'tradeoffs': 'Deleted rows stay until purged.',
         'validation': 'Replay with shuffled arrival order.', 'monitoring': 'Changes older than the target\'s sequence.',
         'interview': '"A sequence guard needs something to compare with after a delete."'},
        {'id': 'sc-slow-merge', 'title': 'A MERGE that read the whole table', 'industry': 'E-commerce', 'kind': 'Performance',
         'context': 'Each batch changed recent orders in a table covering years.', 'architecture': 'Delta partitioned by month.',
         'volume': 'Illustrative.', 'problem': 'The job took longer every month.',
         'symptoms': ul('Files scanned equal to files in the table.'), 'impact': 'Missed refresh times.',
         'investigation': ol('Read operationMetrics in the history.', 'Compared scanned with rewritten files.'),
         'root_cause': 'ON contained only order_id, so no partition could be skipped.', 'mitigation': 'Larger cluster.',
         'solution': 'Added the order month to ON, because an order never changes month.',
         'steps': ol('Prove the month is fixed.', 'Add the predicate.', 'Compare results with the old version.'),
         'code': snippet('Let Delta skip partitions', 'ON t.order_month = s.order_month AND t.order_id = s.order_id'),
         'alternatives': ul('Liquid clustering by order_id.'), 'tradeoffs': 'Wrong if a key can move partition: you get duplicates.',
         'validation': 'Same table content from both versions.', 'monitoring': 'Files scanned per MERGE.',
         'interview': '"Only prune the MERGE on something that cannot change."'},
        {'id': 'sc-history', 'title': 'Type 2 rows for changes nobody made', 'industry': 'Insurance', 'kind': 'Modelling',
         'context': 'A nightly full extract fed a Type 2 policyholder dimension.', 'architecture': 'Snapshot compare and MERGE.',
         'volume': 'Illustrative.', 'problem': 'The dimension grew every night.',
         'symptoms': ul('Versions with identical business values.'), 'impact': 'Slow joins and confusing history.',
         'investigation': ol('Compared neighbouring versions column by column.'),
         'root_cause': 'A last-updated timestamp was part of the comparison.', 'mitigation': 'Removed duplicate versions.',
         'solution': 'Compare a hash of tracked attributes only.',
         'steps': ol('List tracked columns.', 'Hash them.', 'Merge on a hash difference.'),
         'code': snippet('Compare only what matters', "sha2(concat_ws('|', coalesce(city, '~'), coalesce(tier, '~')), 256) AS attr_hash"),
         'alternatives': ul('Null-safe comparison of each column.'), 'tradeoffs': 'The list of tracked columns must be kept.',
         'validation': 'A night with no changes adds no rows.', 'monitoring': 'New versions per run.',
         'interview': '"Type 2 tracks chosen attributes, not every column."'},
    ],
    'questions': [
        Q(1, 'E', 'merge', 'Conceptual', 'Which three things can MERGE do to a target table?', 'Match or not.',
          'Update or delete matched rows, and insert unmatched ones.', 'One atomic commit for all.',
          'Delta also supports WHEN NOT MATCHED BY SOURCE.', 'Running separate statements.', 'One commit, three actions.'),
        Q(2, 'E', 'cdc', 'Conceptual', 'Why does a CDC batch need an ordering column?', 'Which is last?',
          'To know which change to a key is the newest, whatever order they arrive in.', 'Arrival order is not change order.',
          'Log position or commit sequence.', 'Ordering by load time.', 'Order by the source\'s sequence.'),
        Q(3, 'E', 'error', 'Multiple choice', 'Several source rows match one target row in an updating MERGE. Delta:',
          'It does not guess.', 'Fails the statement.', 'The result would be ambiguous.', 'Deduplicate the source.',
          'Adding DISTINCT over all columns.', 'One source row per target row.', '#lab',
          options=['Applies them in order', 'Uses the first', 'Fails the statement', 'Uses the last'], answer=2),
        Q(4, 'E', 'scd2', 'Conceptual', 'What marks the current row in an SCD Type 2 table?', 'Two ways.',
          'An is_current flag, or an empty end date.', 'Queries need the latest version cheaply.', 'A current view.',
          'Using the largest surrogate key.', 'Flag or open end date.'),
        Q(5, 'I', 'sql', 'SQL', 'Keep the latest change per id from table batch(id, city, op, seq).', 'Window function.',
          'SELECT id, city, op, seq FROM (\n  SELECT *, row_number() OVER (PARTITION BY id ORDER BY seq DESC) AS rn FROM batch)\n'
          'WHERE rn = 1 ORDER BY id;', 'One row per key, highest sequence.', 'max_by(struct(*), seq).', 'GROUP BY with max on each '
          'column, which mixes rows.', 'Latest per key by sequence.', '#lab',
          output="For the lab batch: (1, York, u, 12), (2, Bath, d, 13), (3, Hull, i, 10)."),
        Q(6, 'I', 'rerun', 'Scenario', 'The job crashed after the MERGE committed and the scheduler reruns it. What happens?',
          'Guard.', 'Nothing changes: no source sequence is greater than the target\'s.', 'The guard makes the MERGE idempotent.',
          'Recording processed batch ids.', 'Assuming a rerun is always safe.', 'Same batch, same table.', '#lab'),
        Q(7, 'I', 'delete', 'Debugging', 'A batch inserts a customer whose only change is a delete. Where is the bug?',
          'Third clause.', 'WHEN NOT MATCHED lacks a condition that the operation is not a delete.',
          'The key is absent, so it goes to the insert branch.', 'Insert a tombstone on purpose.', 'Filtering deletes earlier, '
          'which loses them.', 'Guard the insert branch too.', '#lab'),
        Q(8, 'I', 'scd2', 'Scenario', 'Why does the Type 2 MERGE add changed customers to the source twice?', 'Two actions.',
          'One copy matches and closes the old row; the other has a NULL key, never matches, and inserts the new version.',
          'MERGE takes one action per source row.', 'Two statements, which are not atomic together.',
          'Expecting update and insert from one row.', 'Double the source, keep one commit.', '#diagrams'),
        Q(9, 'A', 'tombstone', 'Scenario', 'An update with an older sequence arrives after a hard delete. What happens and how do '
          'you stop it?', 'Nothing to compare.', 'It is inserted and the row returns. Keep a tombstone with the sequence, or '
          'anti-join recent deletes.', 'The guard needs the old sequence.', 'Enforce ordering per key upstream.',
          'Trusting the guard alone.', 'Deletes need memory.', '#diagrams'),
        Q(10, 'A', 'pruning', 'Debugging', 'A MERGE with a partition predicate created duplicate keys. Why?', 'Moved rows.',
          'A key changed partition. The old row was outside the predicate, so the change was inserted as new.',
          'Pruning hid the match.', 'Cluster by key instead.', 'Pruning on a column that can change.',
          'Prune only on immutable columns.', '#scenarios'),
        Q(11, 'A', 'pyspark', 'PySpark', 'Run a MERGE for each micro-batch of a stream.', 'foreachBatch.',
          "def upsert(df, batch_id):\n    df.createOrReplaceTempView('changes')\n    df.sparkSession.sql(MERGE_SQL)\n\n"
          "(stream.writeStream.foreachBatch(upsert)\n .option('checkpointLocation', chk).trigger(availableNow=True).start())",
          'A batch can be replayed after a failure, so MERGE_SQL must be idempotent.', 'Declarative CDC pipelines.',
          'Appending inside foreachBatch.', 'foreachBatch is at-least-once; MERGE makes it safe.', '#lab',
          output='Each batch is merged once in effect, even if it is replayed.'),
        Q(12, 'A', 'compare', 'Debugging', 'City changed from NULL to Leeds and the Type 2 load missed it. Why?', 'NULL logic.',
          't.city <> s.city is NULL when one side is NULL, so the clause is not true.', 'SQL three-valued logic.',
          'NOT (t.city <=> s.city), or a hash with a placeholder.', 'Comparing with = or <> only.',
          'Use null-safe comparison.', '#scenarios'),
        Q(13, 'X', 'design', 'Architecture design', 'Design silver for 60 CDC tables without 60 hand-written jobs.', 'Metadata.',
          'One tested merge function driven by configuration (key, sequence column, delete policy, history or not), raw changes '
          'in bronze, and the same tests for every table.', 'One pattern, reviewed once.', 'Declarative CDC on a platform.',
          'Copying notebooks.', 'Configuration over copies.', '#concepts'),
        Q(14, 'X', 'late', 'Architecture design', 'A change arrives late for a Type 2 dimension, between two existing versions. What '
          'must the load do?', 'Split a range.', 'Find the version covering its time, end it at the late change, and insert the '
          'late version ending where the next begins.', 'Ranges must stay without gaps or overlaps.',
          'Rebuild that key from bronze.', 'Appending it as the current version.', 'Rebuilding one key is often safer.'),
        Q(15, 'X', 'choice', 'Technology selection', 'Overwrite a partition or MERGE: how do you choose?', 'Share of rows changed.',
          'Overwrite when most of the partition changes and you have complete input; MERGE when few rows change or input is only '
          'changes.', 'MERGE pays to find matches.', 'Append with a latest-row view.', 'MERGE by default.',
          'Match the operation to the share of rows that change.', '#decision'),
    ],
    'mistakes': [
        M('Merging a raw batch', 'It works until a key changes twice.', 'Multiple-match errors.',
          'Keep the latest change per key.', 'Sources that guarantee one row per key.'),
        M('Hard deletes with late data', 'The table looks tidy.', 'Deleted keys return.', 'Tombstones with a sequence.',
          'Strict ordering per key.'),
        M('Comparing with <> in Type 2', 'It reads naturally.', 'Changes to or from NULL are missed.',
          'Null-safe comparison or a hash.', 'Columns that cannot be NULL.'),
        M('Pruning on a mutable column', 'It makes the job fast.', 'Duplicate keys in two partitions.',
          'Prune only on columns that never change.', 'None.')],
    'decision': {'intro': 'Which write pattern fits the change?', 'rows': [
        ('Few changed rows by key', 'MERGE with a sequence guard', 'Rewrites only what matches.'),
        ('Most of a day replaced, full input', 'replaceWhere overwrite', 'No matching needed.'),
        ('Events that never change', 'Append', 'Cheapest.'),
        ('Out-of-order deletes possible', 'MERGE with tombstones', 'Keeps the sequence.'),
        ('"What was it then?" is asked', 'SCD Type 2', 'Keeps versions.')]},
    'assessment': {
        'quiz': [
            Z('MERGE', 'The first step for a raw CDC batch is to:', ['Keep the latest change per key', 'MERGE it',
              'Sort by arrival time', 'Drop the deletes'], 'One source row per target row.'),
            Z('Guard', 's.seq > t.seq in the MATCHED clauses:', ['Ignores old or repeated changes', 'Sorts the batch',
              'Speeds up the scan', 'Detects deletes'], 'It also makes reruns safe.'),
            Z('Deletes', 'A tombstone is:', ['A row kept with a deleted flag and its sequence', 'A deleted file',
              'A failed commit', 'A NULL key'], 'It remembers the delete.'),
            Z('SCD2', 'The NULL merge key is used to:', ['Force an insert of the new version', 'Delete old versions',
              'Skip unchanged rows', 'Handle missing customers'], 'It can never match.'),
            Z('Streaming', 'Inside foreachBatch a MERGE should be idempotent because:', ['A batch can be replayed',
              'Batches are sorted', 'Delta requires it', 'It runs on the driver'], 'At-least-once execution.'),
            Z('Pruning', 'Which column is safe to add to ON for pruning?', ['An order creation month that never changes',
              'Order status', 'Last-updated date', 'Customer city'], 'It must be immutable for the key.')],
        'assignment': '<p>Write a reusable function that applies a CDC batch to any table from a small configuration: key, sequence '
                      'column and delete policy. Test it with duplicates, reordering, a rerun and a late change after a '
                      'delete.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: function 4, tests 5, notes 1. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Latest per key, guard, then MERGE.', 'Guard the insert branch against deletes.',
                  'Deletes need a memory.', 'Type 2 doubles the source with NULL keys.', 'Compare null-safely.'],
        'terms': [('Sequence guard', 'Apply only newer changes.'), ('Tombstone', 'A remembered delete.'),
                  ('Staged union', 'Source doubled for Type 2.'), ('Idempotent', 'Same batch twice, same table.'),
                  ('replaceWhere', 'Atomic overwrite of selected rows.')],
        'configs': [('WHEN NOT MATCHED BY SOURCE', 'off', 'Act on target rows missing from a full snapshot'),
                    ('mergeSchema / autoMerge', 'false', 'Schema evolution in MERGE'),
                    ('delta.enableChangeDataFeed', 'false', 'Pass changes downstream')],
        'practices': ['Test every MERGE twice with the same input.', 'Keep raw changes in bronze.', 'One writer per table.'],
        'talking': ['MERGE is the last step of four.', 'A sequence guard needs something to compare with.',
                    'Prune only on what cannot change.']},
    'references': [
        {'title': 'Delta Lake documentation: Table deletes, updates and merges', 'url': 'https://docs.delta.io/latest/delta-update.html',
         'version': 'latest', 'note': 'MERGE semantics, SCD Type 2 and CDC examples.'},
        {'title': 'Delta Lake documentation: Change Data Feed', 'url': 'https://docs.delta.io/latest/delta-change-data-feed.html',
         'version': 'latest', 'note': 'Passing merged changes downstream.'},
        {'title': 'Delta Lake documentation: Concurrency control', 'url': 'https://docs.delta.io/latest/concurrency-control.html',
         'version': 'latest', 'note': 'What conflicts with a MERGE.'}],
}
