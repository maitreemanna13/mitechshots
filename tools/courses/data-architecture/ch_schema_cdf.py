"""Chapter: Schema enforcement, schema evolution and Change Data Feed (Module 4).

Original explanations, examples and diagrams. Tested code: tools/course_code/delta_schema (delta-spark 3.2.0).
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'schema-evolution-cdf',
    'title': 'Schema Enforcement, Schema Evolution and Change Data Feed',
    'description': 'How Delta rejects bad writes, how to add, rename and drop columns safely, and how Change Data Feed '
                   'drives incremental pipelines downstream.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'PySpark 3.5.0, Delta Lake 3.2.0, Python 3.10.',
    'lab_minutes': 45,
    'prerequisites': ['Delta Lake Internals (this module).'],
    'objectives': [
        'Predict which writes Delta accepts and which it rejects.',
        'Evolve a schema on purpose with mergeSchema, and know what existing rows show.',
        'Rename and drop columns with column mapping, and explain what that does to readers.',
        'Read Change Data Feed and use it to update a downstream table incrementally.',
        'Plan a breaking schema change across several consumers.',
    ],
    'why': '<p>Schemas change. The question is whether the change arrives as a decision or as a surprise. Delta refuses '
           'unexpected columns and types by default, so a surprise becomes an error at the write, close to its cause.</p>'
           '<p>The other half of the problem is downstream: once a table changes, what must be recomputed? Change Data Feed '
           'answers with the changed rows instead of the whole table. The lab runs both on a real Delta table and prints every '
           'change row.</p>',
    'roles': ['Data Engineer', 'Analytics Engineer'],
    'outcomes': ['A safe process for schema changes.', 'An incremental consumer built on Change Data Feed.'],
    'concepts': {
        'simple': ul(
            '<strong>Schema enforcement</strong>: a write whose columns or types do not fit the table is rejected.',
            '<strong>Schema evolution</strong>: you allow the table schema to change, for example with '
            '<code>mergeSchema</code>.',
            '<strong>Column mapping</strong>: a setting that separates a column\'s name from its name in the files, so it can be '
            'renamed or dropped without rewriting data.',
            '<strong>Change Data Feed (CDF)</strong>: the rows inserted, updated and deleted between two versions of a table.'),
        'intermediate': '''
<p><strong>What is rejected.</strong> In the lab, an append with an extra <code>country</code> column fails with a schema
mismatch, and an append with <code>id</code> as text fails because the types cannot be merged. A <em>missing</em> nullable
column is accepted and stored as NULL, which is the case to watch: enforcement does not protect you from a producer that
stops sending a field.</p>
<p><strong>Adding a column.</strong> With <code>mergeSchema</code> the same append succeeds. Existing rows show NULL for the
new column; no file is rewritten.</p>
<p><strong>Reading changes.</strong> With <code>delta.enableChangeDataFeed</code> set, an update appears as two rows,
<code>update_preimage</code> and <code>update_postimage</code>, next to <code>insert</code> and <code>delete</code>, each with
its commit version.</p>''',
        'advanced': '''
<p><strong>Rename and drop.</strong> Parquet files store column names, so without column mapping a rename would lose the link
to old files; the lab shows Delta refusing it. After <code>delta.columnMapping.mode = 'name'</code> both operations are
metadata changes: the history shows RENAME COLUMN and DROP COLUMNS with no rewrite. The price is a higher protocol version, so
older readers can no longer open the table, and some streaming reads stop after such a change until they are restarted with
care.</p>
<p><strong>A dropped column is still in the files.</strong> If it held personal data, dropping it is not erasure. Rewrite the
files and let VACUUM remove the old ones.</p>
<p><strong>Using CDF correctly.</strong> Store the last version processed, read from the version after it, keep only the latest
change per key, ignore pre-images unless you need the old value, and apply with MERGE. CDF starts when you enable it and is
kept only as long as the history: after VACUUM, old change ranges may no longer be readable.</p>''',
        'architect': '''
<p><strong>Compatible and breaking changes.</strong> Adding a nullable column is compatible. Renaming, dropping, narrowing a
type or changing the meaning of a value is breaking, even when the engine allows it. For breaking changes use expand and
contract: add the new column, fill both, move consumers, then remove the old one.</p>
<p><strong>Where to allow evolution.</strong> Automatic evolution suits bronze, where losing a field is worse than having an
extra one. Silver and gold are contracts: change them through review.</p>
<p><strong>CDF or recompute?</strong> CDF pays when few rows change in a large table and the downstream result can be updated by
key. For aggregates such as distinct counts, recomputing the affected partitions is often simpler and easier to trust.</p>''',
    },
    'diagrams': [
        {'id': 'enforce', 'title': 'What happens to each write',
         'caption': 'From the lab, except the missing column, which Delta documents as NULL.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="en-t en-d" class="dg">
<title id="en-t">Schema enforcement outcomes</title>
<desc id="en-d">Same columns: accepted. Extra column: rejected, or accepted with mergeSchema. Wrong type: rejected. Missing nullable column: accepted as NULL.</desc>
<rect class="dg-acc" x="10" y="10" width="620" height="34" rx="3"/><rect class="dg-warn" x="10" y="54" width="620" height="34" rx="3"/><rect class="dg-warn" x="10" y="98" width="620" height="34" rx="3"/><rect class="dg-box" x="10" y="142" width="620" height="34" rx="3"/>
<g class="dg-txt"><text x="22" y="32">same columns</text><text x="22" y="76">extra column</text><text x="22" y="120">wrong type</text><text x="22" y="164">missing nullable column</text></g>
<g class="dg-mut"><text x="230" y="32">accepted</text><text x="230" y="76">rejected, unless you allow mergeSchema</text><text x="230" y="120">rejected</text><text x="230" y="164">accepted as NULL: monitor it yourself</text></g></svg>'''},
        {'id': 'cdf', 'title': 'Change Data Feed rows for four commits',
         'caption': 'From the lab. A consumer that has processed version 2 reads only the last 4 change rows.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="cd-t cd-d" class="dg">
<title id="cd-t">Change rows by version</title>
<desc id="cd-d">Version 1 insert: 3 insert rows. Version 2 update: a pre-image of 200 and a post-image of 250. Version 3 delete: 1 delete row. Version 4 merge: pre-image, post-image and an insert.</desc>
<g class="dg-box"><rect x="10" y="10" width="620" height="34" rx="3"/><rect x="10" y="52" width="620" height="34" rx="3"/></g>
<g class="dg-acc"><rect x="10" y="104" width="620" height="34" rx="3"/><rect x="10" y="146" width="620" height="34" rx="3"/></g>
<g class="dg-txt"><text x="22" y="32">v1 INSERT</text><text x="22" y="74">v2 UPDATE</text><text x="22" y="126">v3 DELETE</text><text x="22" y="168">v4 MERGE</text></g>
<g class="dg-mut"><text x="150" y="32">insert x3</text><text x="150" y="74">id 2: update_preimage 200, update_postimage 250</text><text x="150" y="126">id 3: delete</text><text x="150" y="168">id 1: pre 100, post 120; id 4: insert 400</text></g></svg>'''},
        {'id': 'expand', 'title': 'Expand and contract for a breaking change',
         'caption': 'Each step can be undone until the last one.',
         'svg': '''<svg viewBox="0 0 640 110" role="img" aria-labelledby="ec-t ec-d" class="dg">
<title id="ec-t">Expand and contract</title>
<desc id="ec-d">Step 1 add the new column. Step 2 write both columns. Step 3 move consumers. Step 4 drop the old column.</desc>
<g class="dg-acc"><rect x="10" y="25" width="135" height="56" rx="4"/><rect x="170" y="25" width="135" height="56" rx="4"/><rect x="330" y="25" width="135" height="56" rx="4"/></g><rect class="dg-warn" x="490" y="25" width="140" height="56" rx="4"/>
<g class="dg-txt"><text x="20" y="50">1. add new</text><text x="180" y="50">2. write both</text><text x="340" y="50">3. move readers</text><text x="500" y="50">4. drop old</text></g>
<g class="dg-mut"><text x="20" y="70">nullable</text><text x="180" y="70">and backfill</text><text x="340" y="70">check usage</text><text x="500" y="70">last, after a wait</text></g>
<g class="dg-line"><line x1="145" y1="53" x2="170" y2="53"/><line x1="305" y1="53" x2="330" y2="53"/><line x1="465" y1="53" x2="490" y2="53"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Make every kind of schema change on a Delta table and consume its changes incrementally.',
        'setup': '<p>Java 8, 11 or 17, PySpark 3.5 and <code>pip install delta-spark==3.2.0</code>.</p>',
        'steps': [
            '<strong>Predict</strong> which of the writes in section 1 fail, then run <code>python schema_lab.py</code>.',
            '<strong>Check</strong> the history line: which schema changes wrote data files?',
            '<strong>Trace</strong> the change rows of versions 1 to 4 against the SQL that made them.',
            '<strong>Build</strong> the incremental consumer below for the <code>accounts</code> table: keep a target copy and '
            'the last version applied, then make more changes and apply only those.',
            '<strong>Prove</strong> it: compare the copy with the source after every run.',
        ],
        'code': [
            tested('schema_lab.py', 'delta_schema/schema_lab.py', 'delta_schema/schema_lab'),
            snippet('Pattern: apply changes since the last processed version', '''-- :last is stored with the target after each successful run
MERGE INTO accounts_copy t
USING (
  SELECT id, balance, _change_type
  FROM (SELECT *, row_number() OVER (PARTITION BY id ORDER BY _commit_version DESC) AS rn
        FROM table_changes('accounts', :last + 1)
        WHERE _change_type <> 'update_preimage')
  WHERE rn = 1
) s ON t.id = s.id
WHEN MATCHED AND s._change_type = 'delete' THEN DELETE
WHEN MATCHED THEN UPDATE SET balance = s.balance
WHEN NOT MATCHED AND s._change_type <> 'delete' THEN INSERT (id, balance) VALUES (s.id, s.balance);'''),
        ],
        'verify': ul('The extra column and the text id are rejected; with mergeSchema, rows 1 and 2 show NULL for country.',
                     'The rename is refused before column mapping and accepted after it.',
                     'History ends with RENAME COLUMN and DROP COLUMNS, with no WRITE after them.',
                     'Four change rows are returned from version 3 onwards.'),
        'extend': ul('Add a test to the consumer: run it twice with the same version and show the copy does not change.',
                     'Update one row three times in one interval and show that only the last value is applied.'),
    },
    'scenarios': [
        {'id': 'sc-null-feed', 'title': 'A field that faded to NULL', 'industry': 'Travel', 'kind': 'Incident',
         'context': 'A partner stopped sending the loyalty number.', 'architecture': 'Files to Delta with enforcement on.',
         'volume': 'Illustrative.', 'problem': 'Loyalty reports shrank over two weeks.',
         'symptoms': ul('No failed writes.', 'Rising NULL rate.'), 'impact': 'Members missed credits.',
         'investigation': ol('Plotted NULL rate by load date.', 'Asked the partner.'),
         'root_cause': 'A missing nullable column is accepted.', 'mitigation': 'Backfilled from a partner extract.',
         'solution': 'A NOT NULL constraint where the field is required, and a NULL-rate check elsewhere.',
         'steps': ol('Classify required fields.', 'Add constraints.', 'Add checks.'),
         'code': snippet('Make it required', 'ALTER TABLE bookings ADD CONSTRAINT has_member CHECK (member_id IS NOT NULL);'),
         'alternatives': ul('A contract test on the partner\'s files.'), 'tradeoffs': 'A constraint fails the whole write.',
         'validation': 'A file without the field now fails.', 'monitoring': 'NULL rate per column per load.',
         'interview': '"Enforcement catches extra and wrong, not missing."'},
        {'id': 'sc-rename', 'title': 'The rename that stopped three teams', 'industry': 'Manufacturing', 'kind': 'Change management',
         'context': 'An engineer renamed a column to match a naming standard.', 'architecture': 'Gold table with several readers.',
         'volume': 'Not applicable.', 'problem': 'Reports and a stream failed.',
         'symptoms': ul('Column not found.', 'A stream stopped on a schema change.'), 'impact': 'Half a day of outage.',
         'investigation': ol('Read DESCRIBE HISTORY.'), 'root_cause': 'A breaking change made in one step.',
         'mitigation': 'Renamed it back.', 'solution': 'Expand and contract, with usage checked before the drop.',
         'steps': ol('Add the new name.', 'Fill both.', 'Move readers.', 'Drop.'),
         'code': snippet('Find the change (Databricks SQL)', "SELECT version, timestamp, operation, operationParameters\nFROM (DESCRIBE HISTORY "
                         "gold.machine_day) WHERE operation LIKE '%COLUMN%';"),
         'alternatives': ul('A view that keeps the old names.'), 'tradeoffs': 'Two columns for a while.',
         'validation': 'No query uses the old column for two weeks.', 'monitoring': 'Schema changes per table.',
         'interview': '"The engine allowing it does not make it compatible."'},
        {'id': 'sc-cdf-gap', 'title': 'An incremental job that skipped a week', 'industry': 'Utilities', 'kind': 'Recovery',
         'context': 'A consumer of Change Data Feed was paused for a migration.', 'architecture': 'CDF to a reporting table.',
         'volume': 'Illustrative.', 'problem': 'On restart its starting version was no longer readable.',
         'symptoms': ul('Missing file errors on the change read.'), 'impact': 'Reporting out of date.',
         'investigation': ol('Compared the pause with the VACUUM retention.'),
         'root_cause': 'Old change data had been vacuumed.', 'mitigation': 'Full reload.',
         'solution': 'A documented fallback: full refresh when the gap is older than retention, and an alert on consumer lag.',
         'steps': ol('Store the last version.', 'Alert on age.', 'Automate the fallback.'),
         'code': snippet('Lag in versions (Databricks SQL)', "SELECT max(version) - :last AS versions_behind FROM (DESCRIBE HISTORY silver.meters);"),
         'alternatives': ul('Longer retention.'), 'tradeoffs': 'Longer retention stores more files.',
         'validation': 'Paused a test consumer past retention.', 'monitoring': 'Age of the last processed version.',
         'interview': '"Every incremental consumer needs a full-refresh path."'},
    ],
    'questions': [
        Q(1, 'E', 'enforcement', 'Conceptual', 'An append has one column the table lacks. What does Delta do by default?', 'Safe.',
          'It rejects the write with a schema mismatch.', 'Schema enforcement.', 'mergeSchema to allow it.',
          'Expecting the column to be dropped quietly.', 'Reject unless allowed.', '#lab'),
        Q(2, 'E', 'evolution', 'Conceptual', 'After mergeSchema adds a column, what do old rows show?', 'No rewrite.',
          'NULL.', 'Old files do not contain the column.', 'Backfill with UPDATE.', 'Expecting a default value.',
          'NULL until backfilled.', '#lab'),
        Q(3, 'E', 'cdf', 'Multiple choice', 'How many change rows does updating one row produce?', 'Before and after.',
          'Two: a pre-image and a post-image.', 'The feed keeps both values.', 'Filter out pre-images.',
          'Double counting updates.', 'Pre-image and post-image.', '#diagrams', options=['One', 'Two', 'Three', 'None'], answer=1),
        Q(4, 'E', 'mapping', 'Conceptual', 'Why does a rename need column mapping?', 'Names in files.',
          'Parquet files store column names; mapping keeps the old physical name behind a new logical one.',
          'No rewrite is needed.', 'Rewriting the table.', 'Thinking a rename is always free.', 'Logical against physical names.'),
        Q(5, 'I', 'pyspark', 'PySpark', 'Allow one append to add columns, without changing the default for others.', 'An option.',
          "df.write.format('delta').mode('append').option('mergeSchema', 'true').save(path)", 'The scope is one write.',
          'The session setting for automatic merge.', 'Switching it on for the whole session.', 'Evolve per write, on purpose.',
          '#lab', output='The append succeeds and the table gains the new column.'),
        Q(6, 'I', 'missing', 'Scenario', 'A producer stops sending a nullable column. Which protection catches it?', 'Not '
          'enforcement.', 'A NOT NULL or CHECK constraint if it is required, or a NULL-rate check.',
          'Missing nullable columns are accepted.', 'Contract tests at the source.', 'Relying on enforcement.',
          'Monitor what may be missing.', '#scenarios'),
        Q(7, 'I', 'cdf', 'SQL', 'Read the changes of table accounts from version 3 onwards.', 'table_changes.',
          "SELECT * FROM table_changes('accounts', 3);", 'The start version is included.',
          'The readChangeFeed option in PySpark.', 'Starting at the version already processed.', 'Start at last + 1.', '#lab',
          output='In the lab table: 4 change rows, one delete, one update pair and one insert.'),
        Q(8, 'I', 'layers', 'Configuration', 'In which layer would you allow automatic schema evolution?', 'Where is loss worse?',
          'Bronze. Silver and gold change through review.', 'Bronze must not lose fields; gold is a contract.',
          'Raw text in bronze, which never needs evolving.', 'Evolving gold automatically.', 'Flexible in, strict out.'),
        Q(9, 'A', 'consumer', 'Debugging', 'A CDF consumer\'s MERGE fails with several source rows matching one target row. Why?',
          'Several versions.', 'A key changed more than once in the range, or pre-images were kept. Keep the latest change per '
          'key.', 'MERGE needs one source row per target row.', 'Process one version at a time.', 'Adding DISTINCT.',
          'Latest change per key, then MERGE.', 'lakehouse-databricks/merge-cdc-scd2'),
        Q(10, 'A', 'privacy', 'Scenario', 'You dropped a column that held phone numbers. Is the data gone?', 'Files.',
          'No. The values are still in existing files and in older versions until files are rewritten and vacuumed.',
          'A drop is metadata only.', 'REORG TABLE ... APPLY (PURGE), then VACUUM.', 'Reporting it as erased.',
          'Dropping hides; rewriting and VACUUM erase.'),
        Q(11, 'A', 'choice', 'Technology selection', 'Downstream needs distinct customers per day. CDF or recompute?',
          'Can you subtract?', 'Recompute the affected days. A distinct count cannot be adjusted from change rows alone.',
          'Not every aggregate is incremental.', 'Keep a customer-per-day table and count it.', 'Adding and subtracting counts.',
          'Use CDF to find the days, recompute those.'),
        Q(12, 'A', 'compatibility', 'Conceptual', 'A price column changes from including tax to excluding it. Type and name stay. '
          'Compatible?', 'Meaning.', 'No. It is a breaking change that no engine will detect.', 'Schema is not semantics.',
          'A new column name and a documented switch date.', 'Shipping it as a fix.', 'Meaning is part of the contract.'),
        Q(13, 'X', 'process', 'Architecture design', 'Design the process for a breaking change to a gold table with 12 consumers.',
          'Expand and contract.', 'Announce, add the new column, fill both, move consumers with a date, check usage from query '
          'logs, then drop after a quiet period.', 'Each step is reversible.', 'A new table version beside the old one.',
          'One big release.', 'Expand, migrate, verify, contract.', '#diagrams'),
        Q(14, 'X', 'recovery', 'Architecture design', 'How should a CDF consumer behave when its start version is no longer '
          'available?', 'Fallback.', 'Detect it, do a full refresh from a fixed version, record that version, then continue '
          'incrementally.', 'Retention is finite.', 'Longer retention.', 'Skipping to the newest version.',
          'Incremental with a full-refresh path.', '#scenarios'),
        Q(15, 'X', 'sharing', 'Open-ended', 'When would you give another team CDF instead of the table?', 'Who keeps the copy?',
          'When they maintain their own copy or react to changes, and can handle ordering, deletes and gaps. Otherwise share the '
          'table.', 'A feed moves work to the consumer.', 'Share a view.', 'Offering a feed by default.',
          'Share state first, changes when needed.'),
    ],
    'mistakes': [
        M('Turning on automatic merge everywhere', 'It stops the errors.', 'Misspelt columns appear in silver.',
          'Allow evolution per write.', 'Bronze ingestion.'),
        M('Counting pre-images', 'They look like ordinary rows.', 'Updates counted twice.', 'Filter update_preimage.',
          'You need the old value to adjust a sum.'),
        M('No full-refresh path', 'Incremental works in tests.', 'A long pause breaks the consumer.',
          'Build and test the fallback.', 'None.'),
        M('Treating a dropped column as erased', 'Queries no longer show it.', 'Old versions still return it.',
          'Purge files, then VACUUM.', 'Non-sensitive data.')],
    'decision': {'intro': 'Choose the smallest change that consumers can live with.', 'rows': [
        ('New optional field', 'mergeSchema on that write', 'Compatible.'),
        ('Required field missing from a source', 'Constraint or NULL-rate check', 'Enforcement accepts it.'),
        ('Rename or drop with many readers', 'Expand and contract', 'Breaking even if allowed.'),
        ('Few changes in a big table', 'Change Data Feed and MERGE', 'Work follows the changes.'),
        ('Distinct counts or medians', 'Recompute affected partitions', 'Not updatable from changes.')]},
    'assessment': {
        'quiz': [
            Z('Enforcement', 'Which write does Delta accept by default?', ['One missing a nullable column',
              'One with an extra column', 'One with text in an INT column', 'None of these'], 'It is stored as NULL.'),
            Z('Mapping', 'With column mapping, RENAME COLUMN:', ['Changes metadata only', 'Rewrites every file',
              'Copies the table', 'Deletes the history'], 'Physical names stay the same.'),
            Z('CDF', 'A consumer that finished version 7 should start at:', ['8', '7', '0', 'The latest version'],
              'The start version is included.'),
            Z('CDF', 'Before MERGE, the change rows should be:', ['Reduced to the latest per key', 'Sorted by value',
              'Written to bronze', 'Grouped by type'], 'One source row per target row.'),
            Z('Compatibility', 'Which change is compatible?', ['Adding a nullable column', 'Renaming a column',
              'Changing units', 'Dropping a column'], 'Existing readers keep working.'),
            Z('Privacy', 'Dropping a column removes its values from storage:', ['Only after files are rewritten and vacuumed',
              'At once', 'After 24 hours', 'When history is read'], 'The drop is metadata only.')],
        'assignment': '<p>Build the incremental consumer from the lab as a function that takes the last version and returns the '
                      'new one. Test it with inserts, repeated updates, deletes and a second run, then write the runbook entry '
                      'for a consumer that is older than retention.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: consumer 4, tests 4, runbook 2. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4},
    'revision': {
        'notes': ['Extra and wrong are rejected; missing is not.', 'mergeSchema adds columns; old rows show NULL.',
                  'Column mapping makes rename and drop metadata changes.', 'An update gives two change rows.',
                  'CDF lasts as long as the history.'],
        'terms': [('Schema enforcement', 'Rejecting writes that do not fit.'), ('Column mapping', 'Logical names over physical names.'),
                  ('Pre-image', 'The row before an update.'), ('Post-image', 'The row after an update.'),
                  ('Expand and contract', 'Add, migrate, then remove.')],
        'configs': [('mergeSchema', 'false', 'Allow new columns in one write'),
                    ('delta.columnMapping.mode', 'none', 'Set to name for rename and drop'),
                    ('delta.enableChangeDataFeed', 'false', 'Record row changes')],
        'practices': ['Evolve per write.', 'Store the last processed version.', 'Review changes to silver and gold.'],
        'talking': ['Enforcement catches extra and wrong, not missing.', 'Meaning is part of the contract.',
                    'Every incremental consumer needs a full-refresh path.']},
    'references': [
        {'title': 'Delta Lake documentation: Table batch reads and writes', 'url': 'https://docs.delta.io/latest/delta-batch.html',
         'version': 'latest', 'note': 'Schema validation and automatic schema update.'},
        {'title': 'Delta Lake documentation: Column mapping', 'url': 'https://docs.delta.io/latest/delta-column-mapping.html',
         'version': 'latest', 'note': 'Rename, drop and protocol versions.'},
        {'title': 'Delta Lake documentation: Change Data Feed', 'url': 'https://docs.delta.io/latest/delta-change-data-feed.html',
         'version': 'latest', 'note': 'Change types and reading ranges.'}],
}
