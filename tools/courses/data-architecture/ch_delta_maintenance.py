"""Chapter: OPTIMIZE, VACUUM, deletion vectors and liquid clustering (Module 4).

Original explanations, examples and diagrams. Tested code: tools/course_code/delta_maintenance (delta-spark 3.2.0).
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'optimize-vacuum-clustering',
    'title': 'OPTIMIZE, VACUUM, Deletion Vectors and Liquid Clustering',
    'description': 'Keep Delta tables healthy: compact small files, remove old ones without breaking time travel, and use '
                   'deletion vectors and liquid clustering.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'PySpark 3.5.0, Delta Lake 3.2.0, Python 3.10. Databricks features as documented in December 2026.',
    'lab_minutes': 45,
    'prerequisites': ['Delta Lake Internals (this module) and File Layout and Small Files (Module 2).'],
    'objectives': [
        'Explain what OPTIMIZE changes and what it leaves on disk.',
        'Run VACUUM safely and say exactly what stops working afterwards.',
        'Describe how deletion vectors change the cost of a DELETE.',
        'Choose between partitioning, Z-ordering and liquid clustering.',
        'Write a maintenance schedule with thresholds and checks.',
    ],
    'why': '<p>Every Delta write adds files and removes none. Left alone, a busy table collects small files that slow reads and '
           'old files that cost storage. The maintenance commands fix both, and each has a side effect: OPTIMIZE competes with '
           'writers, and VACUUM ends time travel.</p>'
           '<p>The lab counts files at every step, shows the safety check refusing a careless VACUUM, then shows a trap: after '
           'VACUUM an old version still returns a row count, although its data files are gone.</p>',
    'roles': ['Data Engineer', 'Platform Engineer'],
    'outcomes': ['A maintenance schedule you can defend.', 'A safe VACUUM procedure.', 'A layout choice for large tables.'],
    'concepts': {
        'simple': ul(
            '<strong>OPTIMIZE</strong> combines small files into larger ones. The data does not change.',
            '<strong>VACUUM</strong> deletes files that no recent version of the table uses. The default retention is 7 days.',
            '<strong>Deletion vector</strong>: a small record of which rows in a file are deleted, so that the file need not be '
            'rewritten straight away.',
            '<strong>Liquid clustering</strong> (<code>CLUSTER BY</code>) keeps rows with similar key values in the same files, '
            'and lets you change the keys later.'),
        'intermediate': '''
<p><strong>Compaction adds files before it saves any.</strong> In the lab, 12 appends leave 12 live files. OPTIMIZE turns them
into 1, but 13 Parquet files are now on disk: the old 12 stay for time travel and for readers still using them. Only VACUUM
reduces storage.</p>
<p><strong>VACUUM and its guard.</strong> Delta refuses a retention shorter than the configured 168 hours, because a long query or
an unfinished write may still need those files. The lab disables the check to make the effect visible; do not do this on a
shared table. <code>DRY RUN</code> lists what would be deleted.</p>
<p><strong>A DELETE, two ways.</strong> Deleting one row out of 1,000 without deletion vectors removes 1 file and adds 1. With
them, no data file is rewritten and 1 deletion vector is added. Readers apply it until a later OPTIMIZE or purge rewrites the
file.</p>''',
        'advanced': '''
<p><strong>The count trap.</strong> After VACUUM, <code>count(*)</code> on version 5 still works in the lab, because Delta answers
it from row counts stored in the log. <code>sum(value)</code> must open the files and fails. To check whether a version can be
restored, read data; do not count it.</p>
<p><strong>Partition, Z-order or cluster?</strong> Partitioning creates folders and suits low-cardinality columns in very large
tables, such as a date. Z-ordering sorts files by several columns, has to be requested at each OPTIMIZE and rewrites widely.
Liquid clustering stores the choice in the table, clusters incrementally, copes with high cardinality and can change keys. It
replaces the other two on a table; you do not combine them.</p>
<p><strong>A limit found while testing this lab.</strong> On open-source Delta 3.2, <code>OPTIMIZE</code> fails for a table
clustered by a single column ("Cannot do Hilbert clustering by zero or one column"). The lab clusters by two. Check your own
version before you rely on one key.</p>''',
        'architect': '''
<p><strong>Maintenance is part of the table design.</strong> For each table decide who runs it, how long history must be kept,
and what triggers compaction. Trigger on evidence, such as files per partition or average file size, not only on the calendar.</p>
<p><strong>Retention is a business decision.</strong> It must be longer than the longest running job and the time you need to notice
a bad load. It must also be short enough for erasure requests, because a deleted person stays in old files until VACUUM.</p>
<p><strong>Who does the work.</strong> Predictive optimisation on Databricks runs OPTIMIZE, VACUUM and ANALYZE for Unity Catalog
managed tables. Elsewhere, and for external tables, it is your job. Do not run both against the same tables.</p>''',
    },
    'diagrams': [
        {'id': 'files', 'title': 'Files on disk through OPTIMIZE and VACUUM',
         'caption': 'From the lab. Storage grows before it shrinks.',
         'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="fi-t fi-d" class="dg">
<title id="fi-t">Live files and files on disk</title>
<desc id="fi-d">After 12 appends: 12 live, 12 on disk. After OPTIMIZE: 1 live, 13 on disk. After VACUUM: 1 live, 1 on disk.</desc>
<rect class="dg-box" x="10" y="25" width="170" height="64" rx="4"/><rect class="dg-warn" x="235" y="25" width="170" height="64" rx="4"/><rect class="dg-acc" x="460" y="25" width="170" height="64" rx="4"/>
<g class="dg-txt"><text x="22" y="50">12 appends</text><text x="247" y="50">OPTIMIZE</text><text x="472" y="50">VACUUM</text></g>
<g class="dg-mut"><text x="22" y="72">12 live, 12 on disk</text><text x="247" y="72">1 live, 13 on disk</text><text x="472" y="72">1 live, 1 on disk</text><text x="472" y="112">old versions unreadable</text></g>
<g class="dg-line"><line x1="180" y1="57" x2="235" y2="57"/><line x1="405" y1="57" x2="460" y2="57"/></g></svg>'''},
        {'id': 'dv', 'title': 'Deleting one row with and without deletion vectors',
         'caption': 'From the lab: one file of 1,000 rows, one row deleted.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="dv-t dv-d" class="dg">
<title id="dv-t">Deletion vectors</title>
<desc id="dv-d">Without: the file is removed and a new file with 999 rows is written. With: the file stays and a deletion vector marks one row; readers skip it.</desc>
<g class="dg-txt"><text x="10" y="42">without</text><text x="10" y="112">with</text></g>
<g class="dg-box"><rect x="90" y="15" width="180" height="46" rx="4"/><rect x="90" y="85" width="180" height="46" rx="4"/></g><rect class="dg-warn" x="330" y="15" width="300" height="46" rx="4"/><rect class="dg-acc" x="330" y="85" width="300" height="46" rx="4"/>
<g class="dg-txt"><text x="102" y="42">file, 1,000 rows</text><text x="342" y="35">new file, 999 rows</text><text x="102" y="112">file, 1,000 rows</text><text x="342" y="105">same file + deletion vector</text></g>
<g class="dg-mut"><text x="342" y="53">1 removed, 1 added</text><text x="342" y="123">0 removed, 0 added, 1 vector</text></g>
<g class="dg-line"><line x1="270" y1="38" x2="330" y2="38"/><line x1="270" y1="108" x2="330" y2="108"/></g></svg>'''},
        {'id': 'retention', 'title': 'Choosing a retention period',
         'caption': 'Two lower limits and one upper limit.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="rt-t rt-d" class="dg">
<title id="rt-t">Limits on retention</title>
<desc id="rt-d">Retention must be longer than the longest job and longer than the time to notice a bad load, and shorter than the erasure deadline.</desc>
<line class="dg-line" x1="20" y1="60" x2="620" y2="60"/>
<rect class="dg-warn" x="20" y="42" width="180" height="36" rx="3"/><rect class="dg-acc" x="210" y="42" width="240" height="36" rx="3"/><rect class="dg-warn" x="460" y="42" width="160" height="36" rx="3"/>
<g class="dg-txt"><text x="30" y="65">too short</text><text x="220" y="65">acceptable retention</text><text x="470" y="65">too long</text></g>
<g class="dg-mut"><text x="20" y="100">longest job, time to notice</text><text x="460" y="100">erasure deadline</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Run every maintenance command on a real table, count the files each time, and write a schedule from the '
                'evidence.',
        'setup': '<p>Java 8, 11 or 17, PySpark 3.5 and <code>pip install delta-spark==3.2.0</code>. The lab switches off '
                 'VACUUM\'s safety check on its own temporary table; never do that on shared data.</p>',
        'steps': [
            '<strong>Predict</strong> live files and files on disk after the appends, after OPTIMIZE and after VACUUM.',
            '<strong>Run</strong> <code>python maint_lab.py</code>.',
            '<strong>Explain</strong> why <code>count(*)</code> and <code>sum(value)</code> disagree for version 5.',
            '<strong>Compare</strong> the two DELETE metrics lines.',
            '<strong>Write</strong> a function <code>needs_compaction(table)</code> from <code>DESCRIBE DETAIL</code> (files and '
            'size), and call OPTIMIZE only when it returns true.',
        ],
        'code': [
            tested('maint_lab.py', 'delta_maintenance/maint_lab.py', 'delta_maintenance/maint_lab'),
            snippet('A weekly maintenance job', '''-- 1. compact only recent days, after the nightly MERGE has finished
OPTIMIZE silver.events WHERE event_date >= current_date() - INTERVAL 8 DAYS;

-- 2. look before deleting, and keep the result
VACUUM silver.events RETAIN 336 HOURS DRY RUN;
VACUUM silver.events RETAIN 336 HOURS;

-- 3. record the state for trend charts: numFiles and sizeInBytes
DESCRIBE DETAIL silver.events;'''),
        ],
        'verify': ul('12 live files become 1; 13 data files are on disk until VACUUM leaves 1.',
                     'VACUUM RETAIN 0 HOURS is refused while the check is on.',
                     'After VACUUM, count(*) on version 5 works and sum(value) fails.',
                     'One deleted row costs a rewritten file without deletion vectors, and none with them.'),
        'extend': ul('Add a concurrent append during OPTIMIZE and confirm that both commit.',
                     'Add <code>REORG TABLE ... APPLY (PURGE)</code> after the deletion-vector DELETE and count files again.'),
    },
    'scenarios': [
        {'id': 'sc-vacuum-zero', 'title': 'A VACUUM that broke a running report', 'industry': 'Finance', 'kind': 'Incident',
         'context': 'Someone reduced retention to free storage quickly.', 'architecture': 'Delta tables read by long monthly '
         'reports.', 'volume': 'Illustrative.', 'problem': 'A report failed after two hours with missing files.',
         'symptoms': ul('File-not-found errors in one query.', 'Other queries fine.'), 'impact': 'Month-end delayed.',
         'investigation': ol('Compared the query\'s start with the VACUUM entry in table history.'),
         'root_cause': 'The safety check was disabled and retention set to zero.', 'mitigation': 'Reran the report.',
         'solution': 'Check enabled for all jobs, retention set as a table property, VACUUM run by one service account.',
         'steps': ol('Remove the override.', 'Set the property.', 'Restrict who can run it.'),
         'code': snippet('Set retention on the table', "ALTER TABLE gl.entries SET TBLPROPERTIES (\n  "
                         "'delta.deletedFileRetentionDuration' = 'interval 14 days');"),
         'alternatives': ul('Managed tables with predictive optimisation.'), 'tradeoffs': 'Old files cost storage for longer.',
         'validation': 'Ran VACUUM during a long test query.', 'monitoring': 'VACUUM operations in history.',
         'interview': '"Retention protects readers that have already started."'},
        {'id': 'sc-small', 'title': 'A streaming table with too many files', 'industry': 'IoT', 'kind': 'Performance',
         'context': 'A stream wrote every 30 seconds to many date and region partitions.', 'architecture': 'Structured Streaming '
         'to Delta.', 'volume': 'Illustrative.', 'problem': 'Simple daily queries slowed week by week.',
         'symptoms': ul('Very small average file size.', 'Long planning time.'), 'impact': 'Dashboards timed out.',
         'investigation': ol('Divided sizeInBytes by numFiles.', 'Counted files per partition.'),
         'root_cause': 'Frequent commits multiplied by many partitions, and no compaction.', 'mitigation': 'One large OPTIMIZE.',
         'solution': 'Region removed from partitioning, longer trigger, and daily OPTIMIZE of closed days.',
         'steps': ol('Fix the causes.', 'Then compact.', 'Track average file size.'),
         'code': snippet('Average file size', 'DESCRIBE DETAIL iot.readings;  -- sizeInBytes / numFiles'),
         'alternatives': ul('Liquid clustering by date and region.'), 'tradeoffs': 'Slightly higher latency.',
         'validation': 'File count flat for a month.', 'monitoring': 'Average file size per table.',
         'interview': '"Fix what creates small files before you clean them up."'},
        {'id': 'sc-erasure', 'title': 'An erasure request that was not finished', 'industry': 'Healthcare', 'kind': 'Compliance',
         'context': 'A patient\'s rows were deleted on request.', 'architecture': 'Delta with deletion vectors.',
         'volume': 'Not applicable.', 'problem': 'An auditor found the rows through time travel.',
         'symptoms': ul('VERSION AS OF returned the patient.'), 'impact': 'A finding in the audit.',
         'investigation': ol('Checked history for a purge and a VACUUM.'),
         'root_cause': 'DELETE with deletion vectors leaves values in the file, and old versions remain.',
         'mitigation': 'Purged and vacuumed the table.',
         'solution': 'A monthly purge and VACUUM for tables with personal data, inside the legal deadline.',
         'steps': ol('DELETE in every layer.', 'REORG with PURGE.', 'VACUUM after retention.', 'Keep evidence.'),
         'code': snippet('Finish the erasure', 'DELETE FROM silver.patients WHERE patient_id = :id;\nREORG TABLE silver.patients '
                         'APPLY (PURGE);\n-- after the retention period\nVACUUM silver.patients;'),
         'alternatives': ul('Encrypt per person and delete the key.'), 'tradeoffs': 'Shorter history.',
         'validation': 'Older versions can no longer return the rows.', 'monitoring': 'Days from request to VACUUM.',
         'interview': '"DELETE hides rows; purge and VACUUM remove them."'},
    ],
    'questions': [
        Q(1, 'E', 'optimize', 'Conceptual', 'Does OPTIMIZE change query results?', 'Rearranged.',
          'No. It rewrites the same rows into fewer files.', 'Its log entries carry dataChange=false.', 'Writing larger files in '
          'the first place.', 'Fearing data loss.', 'Same rows, fewer files.', 'lakehouse-databricks/delta-lake-internals'),
        Q(2, 'E', 'vacuum', 'Conceptual', 'What does VACUUM delete?', 'Unused and old.',
          'Files not used by the current table and older than the retention period.', 'History needs them until then.',
          'Nothing else frees this storage.', 'Thinking it deletes rows.', 'Unused files past retention.'),
        Q(3, 'E', 'retention', 'Multiple choice', 'The default retention for VACUUM is:', 'One week.', '7 days (168 hours).',
          'It protects running readers and time travel.', 'Set delta.deletedFileRetentionDuration.', 'Setting it to zero.',
          '168 hours.', options=['24 hours', '7 days', '30 days', 'None'], answer=1),
        Q(4, 'E', 'storage', 'Scenario', 'Storage went up after OPTIMIZE. Why?', 'Old files stay.',
          'New files were written and the old ones stay until VACUUM.', 'The lab has 13 files on disk for 1 live file.',
          'Plan VACUUM after OPTIMIZE.', 'Reporting a bug.', 'It grows before it shrinks.', '#diagrams'),
        Q(5, 'I', 'trap', 'Debugging', 'count(*) on an old version works but a SUM fails. What happened?', 'Log statistics.',
          'VACUUM removed the files. The count comes from statistics in the log.', 'No file is opened for the count.',
          'Test with a real read.', 'Declaring the version restorable.', 'Count is metadata, sum is data.', '#lab'),
        Q(6, 'I', 'dv', 'Conceptual', 'What do deletion vectors make cheaper, and who pays?', 'Write now, read later.',
          'DELETE, and often UPDATE and MERGE. Readers apply the vectors until files are rewritten.', 'The rewrite is postponed.',
          'Copy-on-write.', 'Believing the data is gone.', 'Merge-on-read for Delta.', '#diagrams'),
        Q(7, 'I', 'cluster', 'Technology selection', 'Queries filter by customer_id (millions of values). Partition by it?',
          'Cardinality.', 'No. Use liquid clustering, or Z-order where it is not available.',
          'Partitioning would create millions of small folders.', 'Bucket the id.', 'One partition per customer.',
          'High cardinality: cluster.', '#decision'),
        Q(8, 'I', 'sql', 'SQL', 'Show what a VACUUM with 14 days\' retention would delete.', 'DRY RUN.',
          'VACUUM silver.events RETAIN 336 HOURS DRY RUN;', '14 days are 336 hours.', 'Set the table property.',
          'Running it without looking.', 'Look, then delete.', '#lab', output='A list of file paths; nothing is deleted.'),
        Q(9, 'A', 'conflict', 'Scenario', 'OPTIMIZE and a nightly MERGE overlap and the MERGE fails at times. Fix it.',
          'OPTIMIZE removes files.', 'Run OPTIMIZE after the MERGE, or limit it to partitions the MERGE does not touch.',
          'The MERGE had read files that OPTIMIZE removed.', 'Row-level concurrency where the platform has it.',
          'Only adding retries.', 'Separate them in time or space.', 'lakehouse-databricks/delta-lake-internals'),
        Q(10, 'A', 'trigger', 'Configuration', 'What would you use to trigger compaction instead of a fixed schedule?', 'Evidence.',
          'Files per partition or average file size from DESCRIBE DETAIL, checked after writes.', 'Work follows need.',
          'Auto compaction.', 'OPTIMIZE on every table every night.', 'Compact on a threshold.', '#lab'),
        Q(11, 'A', 'cluster', 'Debugging', 'On open-source Delta 3.2, OPTIMIZE fails with a Hilbert clustering error. Why?',
          'How many keys?', 'The table is clustered by one column, which that version cannot do. Use two keys or test a newer '
          'version.', 'The lab hit the same error.', 'Z-order by one column.', 'Assuming platform and open source behave alike.',
          'Test the version you run.', '#concepts'),
        Q(12, 'A', 'erasure', 'Scenario', 'With deletion vectors on, when is a deleted value physically gone?', 'Two more steps.',
          'After the file is rewritten (OPTIMIZE or REORG PURGE) and the old file is vacuumed past retention.',
          'The vector only marks the row.', 'Key destruction.', 'Reporting erasure after the DELETE.',
          'Delete, purge, vacuum.', '#scenarios'),
        Q(13, 'X', 'retention', 'Architecture design', 'Set retention for a ledger and for a table of personal data.',
          'Three limits.', 'Ledger: long enough to find and repair a bad close, with a copy for audit. Personal data: longer than '
          'the longest job, shorter than the erasure deadline.', 'Different risks, different limits.', 'One default with '
          'exceptions.', 'One number for all.', 'Retention is a business decision.', '#diagrams'),
        Q(14, 'X', 'platform', 'Architecture design', 'You have 2,000 tables. Design maintenance.', 'Automate and except.',
          'Managed tables with predictive optimisation by default. For the rest, one job that reads table details, applies '
          'thresholds and logs results, plus owners for exceptions.', 'People cannot schedule 2,000 tables.',
          'Per-team jobs.', 'A cron entry per table.', 'Default automatic, exceptions owned.',
          'lakehouse-databricks/lakehouse-ops-monitoring'),
        Q(15, 'X', 'layout', 'Open-ended', 'When would you still choose partitioning over liquid clustering?', 'Deletes by day.',
          'Very large tables where whole days are loaded, replaced or dropped, or when some engine that uses the table does not '
          'support clustering.', 'Partition operations are metadata-only.', 'Cluster by date as well.',
          'Keeping partitions out of habit.', 'Partition for lifecycle, cluster for filters.', '#decision'),
    ],
    'mistakes': [
        M('VACUUM with a tiny retention', 'Storage needs to fall today.', 'Running queries lose files.',
          'Keep the check on; set retention per table.', 'A private test table.'),
        M('Only OPTIMIZE, never VACUUM', 'Queries are fast again.', 'Storage keeps growing.', 'Schedule both.',
          'History must be kept.'),
        M('Partitioning by an id', 'Queries filter on it.', 'Thousands of tiny folders.', 'Cluster by it.', 'None.'),
        M('Checking a restore with count(*)', 'It is quick.', 'The restore fails later.', 'Read a data column.', 'None.')],
    'decision': {'intro': 'Layout and maintenance choices.', 'rows': [
        ('Filter on high-cardinality columns', 'Liquid clustering', 'Adapts, and keys can change.'),
        ('Load and drop whole days', 'Partition by date', 'Whole-partition operations are cheap.'),
        ('Frequent small deletes', 'Deletion vectors', 'No rewrite at write time.'),
        ('Managed tables on Databricks', 'Predictive optimisation', 'Runs the commands for you.'),
        ('External tables', 'Your own threshold-based job', 'Nobody else will do it.')]},
    'assessment': {
        'quiz': [
            Z('OPTIMIZE', 'Right after OPTIMIZE, files on disk:', ['Increase', 'Decrease', 'Stay the same', 'Are all deleted'],
              'New files are added; old ones remain.'),
            Z('VACUUM', 'The main thing VACUUM takes away is:', ['Access to older versions', 'Current rows', 'The schema',
              'Table permissions'], 'Their files are gone.'),
            Z('Deletion vectors', 'A one-row DELETE with deletion vectors:', ['Adds a vector and rewrites no data file',
              'Rewrites the file', 'Deletes the file', 'Runs VACUUM'], 'As the lab\'s metrics show.'),
            Z('Layout', 'Liquid clustering keys:', ['Can be changed later', 'Are fixed at creation', 'Must be dates',
              'Create folders'], 'Existing data is reclustered over time.'),
            Z('Trap', 'Which query proves an old version is still readable?', ['SELECT sum(value)', 'SELECT count(*)',
              'DESCRIBE DETAIL', 'DESCRIBE HISTORY'], 'It opens data files.'),
            Z('Scheduling', 'OPTIMIZE is best run:', ['After the writers, on settled data', 'During the main MERGE',
              'Before every query', 'Only once'], 'It removes files that writers may have read.')],
        'assignment': '<p>Write a maintenance job that reads table details, decides with thresholds, compacts, runs a dry run '
                      'before VACUUM and logs what it did to a Delta table. Test it on one table that needs work and one that does '
                      'not.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: decision logic 4, safety 3, tests and log 3. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4},
    'revision': {
        'notes': ['OPTIMIZE rewrites; VACUUM deletes.', 'Storage grows before it shrinks.', 'VACUUM ends time travel.',
                  'count(*) can come from the log.', 'Deletion vectors postpone the rewrite.', 'Cluster for filters, partition for '
                  'lifecycle.'],
        'terms': [('Retention', 'How long unused files are kept.'), ('Deletion vector', 'Marks deleted rows in a file.'),
                  ('Liquid clustering', 'Changeable, incremental data layout.'), ('Z-order', 'Sort by several columns at OPTIMIZE.'),
                  ('Purge', 'Rewrite files to drop deleted values.')],
        'configs': [('delta.deletedFileRetentionDuration', 'interval 7 days', 'VACUUM retention'),
                    ('delta.logRetentionDuration', 'interval 30 days', 'Commit history kept'),
                    ('delta.enableDeletionVectors', 'false (open source)', 'Mark rows instead of rewriting files'),
                    ('spark.databricks.delta.retentionDurationCheck.enabled', 'true', 'Leave it on')],
        'practices': ['Dry run before VACUUM.', 'Compact after writers finish.', 'Trigger on thresholds.'],
        'talking': ['Retention protects readers that have already started.', 'DELETE hides; purge and VACUUM remove.',
                    'Fix what creates small files first.']},
    'references': [
        {'title': 'Delta Lake documentation: Optimizations', 'url': 'https://docs.delta.io/latest/optimizations-oss.html',
         'version': 'latest', 'note': 'OPTIMIZE, Z-ordering and data skipping.'},
        {'title': 'Delta Lake documentation: Table utility commands', 'url': 'https://docs.delta.io/latest/delta-utility.html',
         'version': 'latest', 'note': 'VACUUM, history and detail.'},
        {'title': 'Delta Lake documentation: Liquid clustering', 'url': 'https://docs.delta.io/latest/delta-clustering.html',
         'version': 'latest', 'note': 'CLUSTER BY and its limits.'},
        {'title': 'Delta Lake documentation: Deletion vectors', 'url': 'https://docs.delta.io/latest/delta-deletion-vectors.html',
         'version': 'latest', 'note': 'Which operations use them, and REORG PURGE.'}],
}
