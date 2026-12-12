"""Chapter: Apache Iceberg and Apache Hudi, and choosing a table format (Module 4).

Original explanations, examples and diagrams. Tested code: an Iceberg 1.6.1 lab on Spark 3.5 and a row-level update
model (tools/course_code/table_formats). Hudi is not installed where this course is tested, so its code is untested.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'iceberg-hudi-comparison',
    'title': 'Apache Iceberg and Apache Hudi: Choosing a Table Format',
    'description': 'How Iceberg and Hudi store tables, copy-on-write against merge-on-read, partition evolution, and how '
                   'to choose between them and Delta Lake.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Apache Iceberg 1.6.1 on PySpark 3.5.0 (tested). Hudi documentation as of December 2026 (untested).',
    'lab_minutes': 50,
    'prerequisites': ['Delta Lake Internals (this module).'],
    'objectives': [
        'Describe how Iceberg and Hudi record which files form a table.',
        'Use hidden partitioning and change a partition scheme without rewriting old data.',
        'Explain copy-on-write and merge-on-read, and who pays for each.',
        'Plan compaction for a table that receives CDC updates.',
        'Choose a table format from engines, write pattern and operations, not from feature lists.',
    ],
    'why': '<p>Delta Lake, Iceberg and Hudi solve the same problem with different metadata. Feature tables go out of date '
           'quickly; the design differences do not. Two of them affect daily work: how partitions are handled, and whether '
           'updates rewrite files or leave merge work for readers.</p>'
           '<p>The Iceberg lab runs on a laptop and shows hidden partitioning, partition evolution and delete files, '
           'including a delete file that survives compaction. The model then counts what a CDC feed costs under each '
           'update strategy.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Platform Engineer'],
    'outcomes': ['Hands-on Iceberg maintenance.', 'A compaction plan backed by counts.',
                 'A defensible table format decision.'],
    'concepts': {
        'simple': ul(
            '<strong>Delta Lake</strong> keeps an ordered log of commits beside the data.',
            '<strong>Iceberg</strong> keeps a tree: a metadata file points to snapshots, a snapshot to a manifest list, that '
            'to manifests, and those to data files. A catalogue holds the pointer to the current metadata file.',
            '<strong>Hudi</strong> keeps a timeline of actions and groups files by record key, which makes keyed upserts '
            'its natural workload.'),
        'intermediate': '''
<p><strong>Hidden partitioning (Iceberg).</strong> You declare <code>PARTITIONED BY (days(ts))</code> and query on
<code>ts</code>. There is no separate date column to forget in a filter. The lab's filter on <code>ts</code> returns the 3
rows of the second day.</p>
<p><strong>Partition evolution.</strong> The lab switches from days to hours. Old files keep partition spec 0, new files
use spec 1, and one query covers both. In Delta you would change partition columns by rewriting the table, or use
liquid clustering instead.</p>
<p><strong>Copy-on-write and merge-on-read.</strong> Copy-on-write rewrites every file that contains a changed row.
Merge-on-read writes the change beside the file and lets readers combine them. Hudi names its two table types after
them; Iceberg sets the mode per operation; Delta uses deletion vectors.</p>''',
        'advanced': '''
<p><strong>The cost moves, it does not vanish.</strong> In the model, 10 updated rows per batch over 24 batches make
copy-on-write rewrite 240,000,000 rows. Merge-on-read writes 480, but by the end a reader opens 340 files and has
100,000,000 rows in files with pending changes. Compacting every 4 batches writes as much as copy-on-write
(240,000,480): compaction that runs too often gives back the saving.</p>
<p><strong>Dangling deletes.</strong> In the lab a merge-on-read delete leaves one position delete file.
<code>rewrite_data_files</code> rewrites the data, yet the delete file is still listed: it no longer matches any row but
has not been removed. <code>rewrite_position_delete_files</code> clears it. Iceberg maintenance is several procedures:
data files, delete files, manifests, snapshot expiry and orphan files.</p>
<p><strong>A delete can be free.</strong> If a delete covers every row of a file, Iceberg drops the file from metadata and
writes nothing. Partitioning by what you delete (a day, for retention) uses this.</p>''',
        'architect': '''
<p><strong>Choose in this order.</strong> First the engines that must <em>write</em> the table, and how well each supports
the format today; test this, because support changes by version. Then the catalogue, since it controls commits and
access. Then the write pattern. Features come last.</p>
<p><strong>Interoperability layers</strong> (Delta UniForm, Apache XTable) publish metadata for another format over the
same Parquet files. They help readers. They do not make a table multi-writer across formats, and they lag when a new
feature is used.</p>
<p><strong>Standardise.</strong> Two formats mean two maintenance regimes and two sets of failure modes. Pick a default and
write down what justifies an exception.</p>''',
    },
    'diagrams': [
        {'id': 'metadata', 'title': 'Three ways to answer "which files are in the table?"',
         'caption': 'A log to replay, a tree to walk, and a timeline over file groups.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="mt-t mt-d" class="dg">
<title id="mt-t">Metadata designs</title>
<desc id="mt-d">Delta: checkpoint plus JSON commits list files. Iceberg: catalogue pointer, metadata file, manifest list, manifests, data files. Hudi: timeline of actions over file groups holding a base file and log files.</desc>
<g class="dg-txt"><text x="10" y="20">Delta Lake</text><text x="225" y="20">Iceberg</text><text x="440" y="20">Hudi</text></g>
<g class="dg-acc"><rect x="10" y="32" width="190" height="32" rx="3"/><rect x="225" y="32" width="190" height="32" rx="3"/><rect x="440" y="32" width="190" height="32" rx="3"/></g>
<g class="dg-box"><rect x="10" y="80" width="190" height="32" rx="3"/><rect x="10" y="176" width="190" height="32" rx="3"/>
<rect x="225" y="80" width="190" height="32" rx="3"/><rect x="225" y="128" width="190" height="32" rx="3"/><rect x="225" y="176" width="190" height="32" rx="3"/>
<rect x="440" y="80" width="190" height="32" rx="3"/><rect x="440" y="128" width="190" height="32" rx="3"/></g>
<g class="dg-mut"><text x="20" y="52">checkpoint</text><text x="20" y="100">JSON commits after it</text><text x="20" y="196">Parquet files</text>
<text x="235" y="52">catalogue: current pointer</text><text x="235" y="100">metadata file, snapshots</text><text x="235" y="148">manifest list, manifests</text><text x="235" y="196">data and delete files</text>
<text x="450" y="52">timeline of actions</text><text x="450" y="100">file group: base file</text><text x="450" y="148">plus log files (MOR)</text></g>
<g class="dg-line"><line x1="105" y1="64" x2="105" y2="80"/><line x1="105" y1="112" x2="105" y2="176"/><line x1="320" y1="64" x2="320" y2="80"/><line x1="320" y1="112" x2="320" y2="128"/><line x1="320" y1="160" x2="320" y2="176"/><line x1="535" y1="64" x2="535" y2="80"/><line x1="535" y1="112" x2="535" y2="128"/></g></svg>'''},
        {'id': 'cow-mor', 'title': 'The same trickle of updates, three strategies',
         'caption': 'From the model: 100 files of 1,000,000 rows, 24 batches of 10 updated rows.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="cm-t cm-d" class="dg">
<title id="cm-t">Copy-on-write against merge-on-read</title>
<desc id="cm-d">Copy-on-write writes 240,000,000 rows and readers open 100 files. Merge-on-read compacted every 12 batches writes 200,000,480 and readers open up to 220. Merge-on-read without compaction writes 480 rows and readers open 340 files.</desc>
<g class="dg-txt"><text x="10" y="18">strategy</text><text x="250" y="18">rows written</text><text x="440" y="18">files a reader opens</text></g>
<g class="dg-box"><rect x="10" y="30" width="620" height="36" rx="3"/><rect x="10" y="76" width="620" height="36" rx="3"/></g>
<rect class="dg-warn" x="10" y="122" width="620" height="36" rx="3"/>
<g class="dg-txt"><text x="20" y="53">copy-on-write</text><text x="20" y="99">merge-on-read, every 12</text><text x="20" y="145">merge-on-read, never</text></g>
<g class="dg-mut"><text x="250" y="53">240,000,000</text><text x="440" y="53">100</text><text x="250" y="99">200,000,480</text><text x="440" y="99">up to 220</text><text x="250" y="145">480</text><text x="440" y="145">up to 340, and growing</text></g></svg>'''},
        {'id': 'dangling', 'title': 'Why compaction can leave a delete file behind',
         'caption': 'From the Iceberg lab. Two procedures are needed to get back to data files only.',
         'svg': '''<svg viewBox="0 0 640 110" role="img" aria-labelledby="da-t da-d" class="dg">
<title id="da-t">Dangling delete file</title>
<desc id="da-d">After a merge-on-read delete: 4 data files and 1 position delete file. After rewrite_data_files: still 4 and 1. After rewrite_position_delete_files: 4 data files only.</desc>
<rect class="dg-warn" x="10" y="20" width="170" height="60" rx="4"/><rect class="dg-warn" x="235" y="20" width="170" height="60" rx="4"/><rect class="dg-acc" x="460" y="20" width="170" height="60" rx="4"/>
<g class="dg-txt"><text x="20" y="44">after DELETE</text><text x="245" y="44">rewrite data files</text><text x="470" y="44">rewrite deletes</text></g>
<g class="dg-mut"><text x="20" y="65">4 data, 1 delete</text><text x="245" y="65">4 data, 1 delete</text><text x="470" y="65">4 data</text></g>
<g class="dg-line"><line x1="180" y1="50" x2="235" y2="50"/><line x1="405" y1="50" x2="460" y2="50"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Operate a real Iceberg table through change, then use counts to plan compaction for a CDC feed.',
        'setup': '<p>Java 8, 11 or 17 and PySpark 3.5. Spark downloads <code>iceberg-spark-runtime-3.5_2.12:1.6.1</code> on '
                 'the first run. The table uses a local Hadoop catalogue, which is for learning only: production tables '
                 'need a catalogue that commits atomically.</p>',
        'steps': [
            '<strong>Run</strong> <code>python iceberg_lab.py</code> and follow the file counts in section 4.',
            '<strong>Inspect</strong> the metadata tables it uses: <code>snapshots</code>, <code>files</code>, '
            '<code>partitions</code>.',
            '<strong>Run</strong> <code>python rowlevel_lab.py</code> and find the compaction interval that gives back the '
            'saving.',
            '<strong>Change</strong> the model to your own table: files, rows per file, updates per batch.',
            '<strong>Write</strong> a maintenance plan: which procedures, how often, and what you watch.',
        ],
        'code': [
            tested('iceberg_lab.py', 'table_formats/iceberg_lab.py', 'table_formats/iceberg_lab'),
            tested('rowlevel.py: the model', 'table_formats/rowlevel.py'),
            tested('rowlevel_lab.py', 'table_formats/rowlevel_lab.py', 'table_formats/rowlevel_lab'),
            tested('test_rowlevel.py', 'table_formats/test_rowlevel.py'),
            snippet('A keyed upsert into a Hudi merge-on-read table', '''(changes.write.format("hudi")
    .option("hoodie.table.name", "accounts")
    .option("hoodie.datasource.write.table.type", "MERGE_ON_READ")
    .option("hoodie.datasource.write.operation", "upsert")
    .option("hoodie.datasource.write.recordkey.field", "account_id")
    .option("hoodie.datasource.write.precombine.field", "updated_at")   # the latest change wins
    .mode("append").save("/lake/accounts"))''', 'python', 'untested'),
        ],
        'verify': ul('Spec 0 has 3 data files and spec 1 has 1; one query covers both.',
                     'The copy-on-write delete adds no delete file; the merge-on-read delete adds 1.',
                     'rewrite_data_files rewrites 2 files and the delete file is still there; '
                     'rewrite_position_delete_files removes it.',
                     'Compacting every 4 batches writes 240,000,480 rows, no better than copy-on-write.'),
        'extend': ul('Add <code>expire_snapshots</code> to the lab and show which time travel stops working.',
                     'Add a budget to the model: the cheapest compaction interval that keeps readers under 200 files.'),
    },
    'scenarios': [
        {'id': 'sc-cdc-mor', 'title': 'Writes got cheap, then every query slowed', 'industry': 'Banking', 'kind': 'Performance',
         'context': 'An account table took CDC batches every few minutes.', 'architecture': 'Iceberg, merge-on-read deletes '
         'and updates.', 'volume': 'Illustrative.', 'problem': 'Query times grew through the day.',
         'symptoms': ul('Delete files increasing in the files metadata table.'), 'impact': 'Late branch reports.',
         'investigation': ol('Counted data and delete files per partition.', 'Compared with the compaction schedule.'),
         'root_cause': 'Compaction ran weekly.', 'mitigation': 'Ran compaction by hand.',
         'solution': 'Compaction triggered by delete files per partition, on the partitions that changed.',
         'steps': ol('Measure.', 'Set a threshold.', 'Schedule both rewrite procedures.'),
         'code': snippet('What to measure', 'SELECT partition, content, count(*) AS files\nFROM lab.db.payments.files '
                         'GROUP BY partition, content;'),
         'alternatives': ul('Copy-on-write with larger, rarer batches.'), 'tradeoffs': 'More background compute.',
         'validation': 'Files per query stable over a week.', 'monitoring': 'Delete files per partition.',
         'interview': '"Merge-on-read needs a compaction plan on the first day."'},
        {'id': 'sc-partition', 'title': 'A partition scheme that outgrew itself', 'industry': 'IoT', 'kind': 'Design',
         'context': 'Events were partitioned by month when volumes were small.', 'architecture': 'Iceberg table.',
         'volume': 'Illustrative.', 'problem': 'Daily queries read a whole month.', 'symptoms': ul('Large scans for one day.'),
         'impact': 'Slow dashboards.', 'investigation': ol('Read the scan\'s planned files.'),
         'root_cause': 'Monthly partitions for daily questions.', 'mitigation': 'Extra filters.',
         'solution': 'Evolved the partition spec to days; rewrote only recent months.',
         'steps': ol('Evolve.', 'Rewrite recent partitions.', 'Check the plan.'),
         'code': snippet('Evolve the spec', 'ALTER TABLE events REPLACE PARTITION FIELD months(ts) WITH days(ts);'),
         'alternatives': ul('A new table and a backfill.'), 'tradeoffs': 'Old months stay coarse until rewritten.',
         'validation': 'Planned files before and after.', 'monitoring': 'Files read per query.',
         'interview': '"Evolution changes new files; old files change only if you rewrite them."'},
        {'id': 'sc-two-formats', 'title': 'Three formats in one company', 'industry': 'Media', 'kind': 'Governance',
         'context': 'Teams chose formats separately.', 'architecture': 'Delta, Iceberg and Hudi side by side.',
         'volume': 'Not applicable.', 'problem': 'Nobody could maintain all three.',
         'symptoms': ul('Uncompacted tables.', 'Duplicate copies between teams.'), 'impact': 'Rising cost and slow delivery.',
         'investigation': ol('Listed writers and readers per table.'), 'root_cause': 'No default format.',
         'mitigation': 'Stopped new tables in the least used format.',
         'solution': 'One default chosen from the writing engines, with a short exception process.',
         'steps': ol('Inventory.', 'Decide.', 'Migrate by table value.'),
         'code': snippet('Inventory', 'table, format, writers, readers, size, owner, last compaction', 'text'),
         'alternatives': ul('An interoperability layer for readers.'), 'tradeoffs': 'Some teams must move.',
         'validation': 'Copies removed.', 'monitoring': 'Tables per format.',
         'interview': '"The second format costs more than the missing feature."'},
    ],
    'questions': [
        Q(1, 'E', 'iceberg', 'Conceptual', 'What does the catalogue hold for an Iceberg table?', 'A pointer.',
          'The location of the current metadata file. A commit swaps that pointer atomically.', 'One winner per commit.',
          'Delta\'s next log file plays the same role.', 'Saying the catalogue lists data files.', 'The catalogue is the '
          'commit point.', '#diagrams'),
        Q(2, 'E', 'partitioning', 'Conceptual', 'What is hidden partitioning?', 'Who mentions the partition?',
          'The table derives partitions from a column with a transform, and queries filter the column itself.',
          'Nobody can forget the partition filter.', 'Generated columns in Delta.', 'Thinking partitions are not used.',
          'Filter on the data, get pruning.', '#lab'),
        Q(3, 'E', 'mor', 'Multiple choice', 'Merge-on-read makes which side do more work?', 'Read the name.',
          'Readers, until compaction.', 'Changes are stored beside the files.', 'Copy-on-write.', 'Not planning compaction.',
          'Cheaper writes, dearer reads.', options=['Writers', 'Readers', 'The catalogue', 'Nobody'], answer=1),
        Q(4, 'E', 'hudi', 'Conceptual', 'What is Hudi\'s record key for?', 'Upserts.',
          'It identifies a row, so an incoming change can be routed to the file group holding it.', 'Upserts need identity.',
          'A MERGE condition in Delta or Iceberg.', 'Using a non-unique key.', 'Key plus ordering field gives upserts.'),
        Q(5, 'I', 'coding', 'Coding', 'What does the model report for copy-on-write with these inputs?',
          'Files touched times rows per file.', "from rowlevel import simulate\nprint(simulate(files=10, rows_per_file=1000, "
          "updates_per_batch=3, batches=2, mode='cow'))",
          'Each batch touches 3 files and rewrites 3 x 1000 rows; twice.', 'Work it out by hand first.',
          'Counting only the updated rows.', 'Small updates, whole files.', '#lab',
          output="{'written': 6000, 'files_per_read': 10, 'merged_rows_per_read': 0}"),
        Q(6, 'I', 'evolution', 'Scenario', 'After changing the partition spec, old queries still scan as before on old data. '
          'Why?', 'Specs per file.', 'Existing files keep the old spec until rewritten.', 'Evolution is metadata only.',
          'rewrite_data_files on selected partitions.', 'Expecting an automatic rewrite.', 'New files use the new spec.',
          '#lab'),
        Q(7, 'I', 'deletes', 'Debugging', 'A merge-on-read DELETE produced no delete file. Is something wrong?',
          'What if a whole file matches?', 'No. Every row in the file matched, so Iceberg dropped the file in metadata.',
          'Cheaper than any delete file.', 'Partition by what you delete.', 'Reporting a bug.', 'Whole-file deletes are free.'),
        Q(8, 'I', 'maintenance', 'Configuration', 'Name the routine maintenance an Iceberg table needs.', 'Five things grow.',
          'Compact data files, rewrite delete files, rewrite manifests, expire snapshots, remove orphan files.',
          'Each kind of file accumulates separately.', 'A platform that does it for you.', 'Only compacting data files.',
          'Plan maintenance with the table.', '#lab'),
        Q(9, 'A', 'compaction', 'Scenario', 'Compacting every 4 batches saves nothing in the model. Why?',
          'Dirty files.', 'After 4 batches most touched files are different ones, so compaction rewrites 40 whole files for '
          '40 changed rows, the same as copy-on-write.', 'Savings need several changes to share one rewrite.',
          'Compact when a file has enough changes.', 'Compacting on a fixed, frequent schedule.',
          'Compaction pays when changes pile up in the same files.', '#lab'),
        Q(10, 'A', 'dangling', 'Debugging', 'After rewrite_data_files a position delete file remains. What do you do?',
          'It matches nothing.', 'Run rewrite_position_delete_files; confirm with the files metadata table.',
          'Rewriting data does not remove every delete file.', 'Let snapshot and delete maintenance run on schedule.',
          'Deleting the file by hand.', 'Dangling deletes need their own clean-up.', '#lab'),
        Q(11, 'A', 'choice', 'Technology selection', 'Heavy keyed upserts from many databases, Spark only. Which formats do you '
          'shortlist?', 'Write pattern and engine.', 'Hudi, built around keyed upserts, and Delta or Iceberg with '
          'merge-on-read; measure all on your data.', 'All three can do it; operations differ.', 'Copy-on-write with larger '
          'batches.', 'Choosing from a blog benchmark.', 'Shortlist by pattern, decide by test.', '#decision'),
        Q(12, 'A', 'catalogue', 'Architecture design', 'Why is a Hadoop catalogue unsuitable for production on object '
          'storage?', 'Atomic rename.', 'It relies on atomic rename of files, which object stores may not provide, so '
          'concurrent commits can be lost.', 'The commit must have one winner.', 'REST, Glue, Hive or Unity catalogues.',
          'Copying a tutorial into production.', 'The catalogue is part of correctness.'),
        Q(13, 'X', 'strategy', 'Architecture design', 'Define a company standard for table formats.', 'Default plus exception.',
          'A default chosen from writing engines and catalogue, required maintenance, naming, and a review for '
          'exceptions that names an owner.', 'Standards reduce operations.', 'Per-domain defaults.', 'Banning alternatives '
          'without a process.', 'One default, few justified exceptions.', '#scenarios'),
        Q(14, 'X', 'interop', 'Open-ended', 'What do UniForm and XTable solve, and what do they not?', 'Readers.',
          'They expose one set of Parquet files as another format for readers. They do not give two formats safe concurrent '
          'writes, and new features can block conversion.', 'Metadata is translated after commits.', 'One format everywhere.',
          'Treating them as multi-master.', 'Interop for reads, one format for writes.'),
        Q(15, 'X', 'migration', 'Scenario', 'You must move a 200-table estate from Hudi to Iceberg. How do you order it?',
          'Value and risk.', 'By consumers blocked today, then by ease: append-only tables first, heavy upsert tables last, '
          'each with reconciliation and a rollback.', 'Early wins test the process.', 'Interop metadata while moving.',
          'Alphabetical or all at once.', 'Order by value and risk; reconcile each.',
          'lakehouse-databricks/hadoop-lakehouse-case-study'),
    ],
    'mistakes': [
        M('Merge-on-read with no compaction', 'Writes look wonderful.', 'Delete files keep growing.',
          'Schedule data and delete rewrites.', 'Tables that are rarely read.'),
        M('Choosing by feature checklist', 'Checklists are easy to find.', 'The writing engine lacks the feature.',
          'Test your engines on your pattern.', 'None.'),
        M('Expecting evolution to rewrite old data', 'The new spec is visible.', 'Old partitions still scan widely.',
          'Rewrite the partitions that matter.', 'Old data nobody queries.'),
        M('A learning catalogue in production', 'It needs no service.', 'Lost commits under concurrency.',
          'Use a catalogue with atomic commits.', 'Single-user experiments.')],
    'decision': {'intro': 'Starting points to test with your own engines and data.', 'rows': [
        ('Databricks is the main engine', 'Delta Lake', 'Native there; Iceberg is also supported.'),
        ('Several engines from different vendors write', 'Iceberg', 'Open catalogue protocol and wide engine support.'),
        ('Constant keyed upserts with Spark', 'Shortlist Hudi', 'Designed around record keys.'),
        ('Few updates, many reads', 'Copy-on-write', 'Readers pay nothing.'),
        ('Frequent small updates', 'Merge-on-read and compaction', 'Writers stay cheap; plan the merge.')]},
    'assessment': {
        'quiz': [
            Z('Iceberg', 'An Iceberg commit becomes visible when:', ['The catalogue pointer moves to new metadata',
              'The Parquet file is written', 'A manifest is created', 'VACUUM runs'], 'One atomic swap.'),
            Z('Partitioning', 'After REPLACE PARTITION FIELD, existing files:', ['Keep the old spec',
              'Are rewritten at once', 'Become unreadable', 'Are deleted'], 'Evolution is metadata only.'),
            Z('Updates', 'In the model, merge-on-read without compaction writes 480 rows because:',
              ['Each update writes a new row and a delete record', 'Files are compressed', 'Updates are skipped',
               'Only metadata changes'], '240 updates, two records each.'),
            Z('Maintenance', 'A dangling delete file is cleared by:', ['rewrite_position_delete_files',
              'rewrite_data_files alone', 'A new INSERT', 'Dropping a partition field'], 'As the lab shows.'),
            Z('Hudi', 'Hudi routes an update using:', ['The record key', 'The file name', 'The snapshot id',
              'The partition spec'], 'Keys map to file groups.'),
            Z('Choice', 'The first question when choosing a format is:', ['Which engines must write it?',
              'Which has most stars?', 'Which is newest?', 'Which compresses best?'], 'Writers decide.')],
        'assignment': '<p>Take one table you know. Model its update pattern, choose a strategy and compaction interval, and '
                      'write a one-page format decision covering writers, catalogue, maintenance and exit.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: model 3, maintenance plan 3, decision 4. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4},
    'revision': {
        'notes': ['Delta: log. Iceberg: tree. Hudi: timeline and file groups.', 'Hidden partitioning filters the column.',
                  'Evolution affects new files only.', 'Merge-on-read moves cost to readers.',
                  'Compact data files and delete files.'],
        'terms': [('Manifest', 'List of data files with statistics.'), ('Position delete', 'File naming deleted row positions.'),
                  ('Dangling delete', 'A delete file that matches no row.'), ('File group', 'Hudi files for a set of keys.'),
                  ('Partition spec', 'A numbered partition scheme.')],
        'configs': [('write.delete.mode', 'copy-on-write', 'Iceberg delete strategy'),
                    ('write.update.mode', 'copy-on-write', 'Iceberg update strategy'),
                    ('write.merge.mode', 'copy-on-write', 'Iceberg MERGE strategy')],
        'practices': ['Test the writing engines.', 'Plan compaction on day one.', 'Keep one default format.'],
        'talking': ['The cost moves, it does not vanish.', 'The catalogue is the commit point.',
                    'Interop for reads, one format for writes.']},
    'references': [
        {'title': 'Apache Iceberg: Table specification', 'url': 'https://iceberg.apache.org/spec/', 'version': 'current',
         'note': 'Snapshots, manifests and delete files.'},
        {'title': 'Apache Iceberg: Spark procedures', 'url': 'https://iceberg.apache.org/docs/latest/spark-procedures/',
         'version': 'latest', 'note': 'The rewrite, expiry and orphan-file procedures.'},
        {'title': 'Apache Iceberg: Evolution', 'url': 'https://iceberg.apache.org/docs/latest/evolution/', 'version': 'latest',
         'note': 'Schema and partition evolution.'},
        {'title': 'Apache Hudi: Table and query types', 'url': 'https://hudi.apache.org/docs/table_types', 'version': 'current',
         'note': 'Copy-on-write and merge-on-read tables.'}],
}
