"""Chapter: Columnar file formats (Module 9).

Original explanations, examples and diagrams. Tested code: tools/course_code/columnar. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'columnar-file-formats',
    'title': 'Columnar File Formats: Parquet, ORC and Avro',
    'description': 'Why analytical engines store data by column, how row groups and statistics let queries skip data, '
                   'and when a row format fits better.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library model). Parquet, ORC and Avro as described in their specifications.',
    'lab_minutes': 35,
    'prerequisites': ['Storage engines (this module). Basic SQL aggregation.'],
    'objectives': [
        'Explain why a columnar layout reads fewer bytes for analytical queries.',
        'Describe row groups, column chunks and footer statistics in Parquet.',
        'Use sort order and partitioning so that statistics can skip data.',
        'Choose between Parquet, ORC, Avro and row formats for a use case.',
        'Avoid layouts that defeat skipping, such as many small files or random order.',
    ],
    'why': '<p>A Calder Mutual analyst asked for total claim amounts by region. The query needed two of eight columns, yet the job read every byte of every row. Then a filter on March claims read the whole year. Neither problem was the query engine: both came from how the data was laid out on disk.</p>'
           '<p>The lab stores 100,000 claims both ways. The columnar layout reads 9% of the bytes the row layout reads for the region total. With dates in load order, statistics on row groups skip 8 of 10 groups for a March filter; shuffle the same rows and nothing can be skipped. Sorting by region helps a region filter instead, which shows you cannot sort for every filter at once.</p>',
    'roles': ['Data Engineer', 'Analytics Engineer', 'Data Architect'],
    'outcomes': ['A clear model of columnar storage.', 'Layout rules that make skipping work.', 'A format choice you can justify.'],
    'concepts': {
        'simple': ul(
            '<strong>Row format</strong>: each record stored together (CSV, JSON lines, Avro). Good for writing and reading whole records.',
            '<strong>Columnar format</strong>: each column stored together (Parquet, ORC). Good for reading a few columns of many rows.',
            '<strong>Row group</strong>: a horizontal slice of a Parquet file; ORC calls it a stripe.',
            '<strong>Column chunk</strong>: one column\'s values inside one row group.',
            '<strong>Statistics</strong>: per-chunk facts such as minimum, maximum and null count, kept in metadata.'),
        'intermediate': '''
<p><strong>Read only what you need.</strong> Analytical queries touch a few columns of many rows. In a row layout the engine must read every column to reach the ones it wants. In a columnar layout it reads only the needed column chunks. In the lab the region total reads 1,128,710 bytes instead of 12,214,776, because the long notes column and five others are never touched. This is <em>projection pushdown</em>.</p>
<p><strong>Skip what cannot match.</strong> A Parquet file ends with a footer holding the schema and, for each row group and column chunk, statistics such as minimum and maximum. If March is outside a group\'s date range, the engine skips the group without reading it. This is <em>predicate pushdown</em>. In the lab, date-ordered data lets a March filter read 2 of 10 groups.</p>
<p><strong>Columns compress well.</strong> Values in one column share a type and often repeat, so dictionary and run-length encodings and general compression work far better than on mixed rows. The next chapter measures this.</p>''',
        'advanced': '''
<p><strong>Statistics are only as good as the order.</strong> Shuffle the same rows and every group\'s date range covers the whole year, so nothing is skipped (10 of 10 read). Sorting or clustering the data by the column you filter on most makes ranges narrow. Sort by region and a region filter reads 3 of 10 groups, but the date filter loses its benefit. Multi-column clustering (for example Z-ordering in some lakehouse tools) is a compromise across two or three columns.</p>
<p><strong>Partitioning is coarser skipping.</strong> Directory partitions (<code>claim_month=2026-03/</code>) let engines skip whole files by path before opening any footer. Use them for low-cardinality columns that almost every query filters on, such as a date. Too many partitions create many small files.</p>
<p><strong>Sizes matter.</strong> Every file and row group has fixed overhead: a footer to read, metadata to plan with, a task to schedule. Thousands of tiny files make planning slow and statistics useless. Aim for files and row groups large enough to amortise that, and compact small files regularly. Check your engine\'s guidance rather than a fixed number.</p>''',
        'architect': '''
<p><strong>Choosing a format.</strong> Parquet is the common choice for analytical tables in lakes and lakehouses, and table formats (Delta Lake, Iceberg, Hudi) store their data in it. ORC fills the same role, historically in the Hive ecosystem, with stripes, indexes and statistics. Avro is a row format with an embedded schema and good schema-evolution rules; it suits messages, streaming and record-at-a-time writes. Arrow is an in-memory columnar format for moving data between processes without conversion, not a storage format for lakes.</p>
<p><strong>Typical layout.</strong> Land raw events as Avro or JSON lines, convert to Parquet in the bronze-to-silver step, partition by date, sort or cluster by the most common filter within partitions, and compact small files on a schedule.</p>
<p><strong>Schema evolution.</strong> Adding a nullable column is safe in all three formats. Renaming and type changes need care: Avro resolves by name with defaults; Parquet readers often match by name or position; table formats add column IDs so renames are safe. Test evolution with your actual readers.</p>
<p><strong>Do not</strong> store analytical tables as CSV or JSON for long: no types, no statistics, poor compression, and every query reads every byte.</p>''',
    },
    'diagrams': [
        {'id': 'layout', 'title': 'Row layout and columnar layout',
         'caption': 'From the lab. A query needing region and amount reads two column chunks per row group.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="cl-t cl-d" class="dg">
<title id="cl-t">Row and columnar layouts</title>
<desc id="cl-d">Left: a row file where each record holds all eight columns, so a query reads everything. Right: a Parquet-style file with row groups; each group holds separate column chunks, and the footer holds schema and min and max statistics. A query on region and amount reads only those chunks: 9 percent of the bytes in the lab.</desc>
<rect class="dg-warn" x="10" y="30" width="250" height="24" rx="3"/><rect class="dg-warn" x="10" y="60" width="250" height="24" rx="3"/><rect class="dg-warn" x="10" y="90" width="250" height="24" rx="3"/>
<g class="dg-txt"><text x="10" y="20">row file: all columns read</text><text x="300" y="20">columnar file</text></g>
<g class="dg-mut"><text x="18" y="47">id, policy, date, region, amount ...</text><text x="18" y="77">id, policy, date, region, amount ...</text><text x="18" y="107">id, policy, date, region, amount ...</text>
<text x="10" y="150">12,214,776 bytes for the region total</text></g>
<rect class="dg-box" x="300" y="30" width="330" height="50" rx="4"/><rect class="dg-box" x="300" y="88" width="330" height="50" rx="4"/>
<rect class="dg-box" x="310" y="40" width="40" height="30" rx="2"/><rect class="dg-box" x="355" y="40" width="40" height="30" rx="2"/><rect class="dg-acc" x="400" y="40" width="40" height="30" rx="2"/><rect class="dg-acc" x="445" y="40" width="40" height="30" rx="2"/><rect class="dg-box" x="490" y="40" width="40" height="30" rx="2"/>
<rect class="dg-box" x="310" y="98" width="40" height="30" rx="2"/><rect class="dg-box" x="355" y="98" width="40" height="30" rx="2"/><rect class="dg-acc" x="400" y="98" width="40" height="30" rx="2"/><rect class="dg-acc" x="445" y="98" width="40" height="30" rx="2"/><rect class="dg-box" x="490" y="98" width="40" height="30" rx="2"/>
<rect class="dg-acc" x="300" y="146" width="330" height="26" rx="4"/>
<g class="dg-mut"><text x="540" y="60">group 1</text><text x="540" y="118">group 2</text></g>
<g class="dg-txt"><text x="310" y="164">footer: schema, min and max per chunk</text><text x="300" y="192">1,128,710 bytes: 9%</text></g></svg>'''},
        {'id': 'skip', 'title': 'Skipping row groups with statistics',
         'caption': 'From the lab. The same rows, two orders: only the date-ordered file can skip groups for March.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="sk-t sk-d" class="dg">
<title id="sk-t">Row group skipping</title>
<desc id="sk-d">Ten row groups. Date-ordered: each group covers a narrow date range, and a March filter reads 2 groups and skips 8. Shuffled: every group covers January to December, so all 10 are read.</desc>
<g class="dg-txt"><text x="10" y="28">date order</text><text x="10" y="108">shuffled</text></g>
<rect class="dg-box" x="110" y="12" width="46" height="26" rx="3"/><rect class="dg-acc" x="161" y="12" width="46" height="26" rx="3"/><rect class="dg-acc" x="212" y="12" width="46" height="26" rx="3"/><rect class="dg-box" x="263" y="12" width="46" height="26" rx="3"/><rect class="dg-box" x="314" y="12" width="46" height="26" rx="3"/><rect class="dg-box" x="365" y="12" width="46" height="26" rx="3"/><rect class="dg-box" x="416" y="12" width="46" height="26" rx="3"/><rect class="dg-box" x="467" y="12" width="46" height="26" rx="3"/><rect class="dg-box" x="518" y="12" width="46" height="26" rx="3"/><rect class="dg-box" x="569" y="12" width="46" height="26" rx="3"/>
<g class="dg-mut"><text x="110" y="58">read 2, skip 8: 515,728 bytes</text></g>
<rect class="dg-warn" x="110" y="92" width="46" height="26" rx="3"/><rect class="dg-warn" x="161" y="92" width="46" height="26" rx="3"/><rect class="dg-warn" x="212" y="92" width="46" height="26" rx="3"/><rect class="dg-warn" x="263" y="92" width="46" height="26" rx="3"/><rect class="dg-warn" x="314" y="92" width="46" height="26" rx="3"/><rect class="dg-warn" x="365" y="92" width="46" height="26" rx="3"/><rect class="dg-warn" x="416" y="92" width="46" height="26" rx="3"/><rect class="dg-warn" x="467" y="92" width="46" height="26" rx="3"/><rect class="dg-warn" x="518" y="92" width="46" height="26" rx="3"/><rect class="dg-warn" x="569" y="92" width="46" height="26" rx="3"/>
<g class="dg-mut"><text x="110" y="138">every group spans Jan to Dec: read 10, skip 0: 2,578,703 bytes</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Measure bytes read in row and columnar layouts, and see when statistics skip row groups.',
        'setup': '<p>Python 3.10 or later. Nothing to install. The model stores values as text and counts bytes; it has no encoding or compression. If you have DuckDB or PyArrow, the extension shows the same ideas on real Parquet files.</p>',
        'steps': [
            '<strong>Read</strong> <code>colstore.py</code>. Find where statistics are computed and where a group is skipped.',
            '<strong>Run</strong> <code>python columnar_lab.py</code>. Why does the column layout read 9%?',
            '<strong>Add</strong> <code>notes</code> to the region query. How much does one wide column cost?',
            '<strong>Change</strong> the row group size to 1,000 and 50,000. How do groups read and bytes change for March?',
            '<strong>Sort by region within each month</strong> and run both filters. What do you gain and lose?',
            '<strong>Write a filter</strong> on amount between 10,000 and 11,000. Can anything be skipped? Why not?',
        ],
        'code': [
            tested('colstore.py: row and columnar layouts', 'columnar/colstore.py'),
            tested('columnar_lab.py', 'columnar/columnar_lab.py', 'columnar/columnar_lab'),
            tested('test_columnar.py', 'columnar/test_columnar.py'),
            snippet('The same ideas on real Parquet with DuckDB (untested here)', '''COPY (SELECT * FROM claims ORDER BY claim_date)
  TO 'claims.parquet' (FORMAT parquet, ROW_GROUP_SIZE 10000);

-- row group statistics from the footer
SELECT row_group_id, path_in_schema, stats_min, stats_max
FROM parquet_metadata('claims.parquet')
WHERE path_in_schema = 'claim_date';

EXPLAIN ANALYZE
SELECT region, sum(amount) FROM 'claims.parquet'
WHERE claim_date BETWEEN '2026-03-01' AND '2026-03-31'
GROUP BY region;''', 'sql', 'untested'),
        ],
        'verify': ul('Region total: 1,128,710 bytes against 12,214,776 (9%).', 'March: date order reads 2 groups and skips 8; shuffled reads all 10.', 'Region filter: region order reads 3 groups; date order reads 10.'),
        'extend': ul('Add per-partition directories by month and skip by path before statistics.', 'Add a null count statistic and use it for IS NULL filters.'),
    },
    'scenarios': [
        {'id': 'sc-csv', 'title': 'The data lake of CSV files', 'industry': 'Insurance', 'kind': 'Format choice', 'context': 'Claims extracts were landed as CSV and queried directly.', 'architecture': 'Object storage queried by a SQL engine.', 'volume': 'Illustrative.',
         'problem': 'Every query scanned every byte, and types were guessed.', 'symptoms': ul('Slow, costly queries.', 'Amounts read as text.'), 'impact': 'High scan costs and wrong sums.',
         'investigation': ol('Compared bytes scanned to bytes needed.'), 'root_cause': 'Row text format with no types or statistics.', 'mitigation': 'Narrower queries.',
         'solution': 'CSV stays in raw landing; a silver step writes typed Parquet partitioned by month and sorted by date.',
         'steps': ol('Define types.', 'Convert in silver.', 'Partition and sort.'), 'code': snippet('Convert to partitioned Parquet (Spark SQL)', '''CREATE TABLE silver.claims
USING parquet
PARTITIONED BY (claim_month)
AS SELECT *, date_format(claim_date, 'yyyy-MM') AS claim_month
FROM bronze.claims_csv
SORT BY claim_date;''', 'sql', 'untested'),
         'alternatives': ul('A lakehouse table format over Parquet.'), 'tradeoffs': 'A conversion step.', 'validation': 'Row counts and sums match.', 'monitoring': 'Bytes scanned per query.',
         'interview': '"CSV is for landing, not for querying."'},
        {'id': 'sc-small', 'title': 'A million tiny files', 'industry': 'Telematics', 'kind': 'Small files', 'context': 'A streaming job wrote Parquet every few seconds per partition.', 'architecture': 'Stream to object storage.', 'volume': 'Illustrative.',
         'problem': 'Queries spent most of their time planning.', 'symptoms': ul('Huge file counts.', 'Tiny row groups with useless statistics.'), 'impact': 'Slow dashboards.',
         'investigation': ol('Counted files per partition.'), 'root_cause': 'Small writes, no compaction.', 'mitigation': 'One-off compaction.',
         'solution': 'Longer trigger intervals plus scheduled compaction into larger, sorted files.',
         'steps': ol('Tune trigger.', 'Schedule compaction.', 'Monitor file sizes.'), 'code': snippet('File count health check', '''files_per_partition > target  -> compact
median_file_size < target     -> compact''', 'text'),
         'alternatives': ul('A table format with automatic compaction.'), 'tradeoffs': 'Slightly later data.', 'validation': 'Planning time falls.', 'monitoring': 'File counts and sizes.',
         'interview': '"Every file has a fixed cost."'},
        {'id': 'sc-order', 'title': 'Statistics that never skipped', 'industry': 'Retail', 'kind': 'Sort order', 'context': 'Order data was written in parallel from hashed shards.', 'architecture': 'Parquet tables filtered by order date.', 'volume': 'Illustrative.',
         'problem': 'Date filters read every file despite statistics.', 'symptoms': ul('Every row group spanning months.'), 'impact': 'Full scans.',
         'investigation': ol('Read footer statistics.'), 'root_cause': 'Random order made min/max ranges wide.', 'mitigation': 'Rewrote one hot table.',
         'solution': 'Data is sorted by order date within each write, and partitioned by month.',
         'steps': ol('Sort before write.', 'Check statistics.', 'Partition by month.'), 'code': snippet('Inspect statistics (DuckDB)', '''SELECT row_group_id, stats_min, stats_max
FROM parquet_metadata('orders/*.parquet')
WHERE path_in_schema = 'order_date';''', 'sql', 'untested'),
         'alternatives': ul('Clustering across two columns.'), 'tradeoffs': 'Sort cost on write.', 'validation': 'Groups skipped per query.', 'monitoring': 'Bytes scanned.',
         'interview': '"Statistics only help if the data is in order."'},
    ],
    'questions': [
        Q(1, 'E', 'columnar', 'Conceptual', 'Why do analytical queries read fewer bytes from a columnar file?', 'Columns.', 'They read only the column chunks they need, not whole rows: in the lab 9% of the bytes for a two-column query.', 'Projection pushdown.', 'Row formats for whole-record access.', 'Selecting every column anyway.', 'Read only needed columns.'),
        Q(2, 'E', 'rowgroup', 'Multiple choice', 'What is a Parquet row group?', 'Horizontal slice.', 'A horizontal slice of the file containing one column chunk per column.', 'The unit of skipping and parallelism.', 'ORC stripes.', 'Confusing it with a partition.', 'Slice of rows, chunk per column.', '#concepts',
          options=['A horizontal slice of rows with one chunk per column', 'One column for the whole file', 'A directory partition', 'An index file'], answer=0),
        Q(3, 'E', 'stats', 'Conceptual', 'How do min/max statistics speed up a filter?', 'Skip.', 'If the filter range lies outside a chunk\'s minimum and maximum, the engine skips that row group without reading its data.', 'Predicate pushdown.', 'Bloom filters for equality.', 'Expecting it to work on unsorted data.', 'Skip by range.'),
        Q(4, 'E', 'avro', 'Conceptual', 'When does Avro fit better than Parquet?', 'Rows.', 'For record-at-a-time writing and reading, such as messages and streams, where an embedded schema and schema evolution matter more than column scans.', 'Row format with schemas.', 'JSON with a registry.', 'Using Avro for analytical tables.', 'Avro for messages, Parquet for analytics.'),
        Q(5, 'I', 'sql', 'SQL', 'Table row_groups(grp, min_date, max_date) holds statistics. Return the groups a filter for 2026-03-01 to 2026-03-31 must read.', 'Overlap.', "SELECT grp\nFROM row_groups\nWHERE max_date >= '2026-03-01'\n  AND min_date <= '2026-03-31'\nORDER BY grp;", 'A group is read when its range overlaps the filter.', 'Partition pruning by path.', 'Requiring the range to lie inside the filter.', 'Overlap test.', '#lab',
          output="With groups 1 (2026-01-01..2026-02-06), 2 (2026-02-06..2026-03-14), 3 (2026-03-14..2026-04-19), 4 (2026-04-19..2026-05-25): groups 2 and 3."),
        Q(6, 'I', 'coding', 'Coding', 'Write to_columns(rows) that turns a list of dicts with the same keys into a dict of column name to list of values.', 'Transpose.', 'def to_columns(rows):\n    if not rows:\n        return {}\n    return {c: [r[c] for r in rows] for c in rows[0]}', 'The heart of a columnar writer.', 'Arrow builders.', 'Assuming every row has the same keys without checking.', 'Transpose rows to columns.', '#lab',
          output="[{'id': 1, 'amt': 5}, {'id': 2, 'amt': 7}] gives {'id': [1, 2], 'amt': [5, 7]}."),
        Q(7, 'I', 'order', 'Debugging', 'A date filter on Parquet reads every row group even though statistics exist. Why?', 'Order.', 'The data is not ordered by date, so every group\'s min and max span the whole range; nothing can be excluded. Sort or cluster by date when writing.', 'Statistics need narrow ranges.', 'Partition by date.', 'Blaming the engine.', 'Order makes statistics useful.', '#lab'),
        Q(8, 'I', 'partition', 'Technology selection', 'Partition by month, by customer id, or not at all, for a claims table filtered mostly by date?', 'Cardinality.', 'By month: low cardinality and used by almost every query. Customer id would create a huge number of tiny partitions.', 'Coarse skipping by path.', 'Clustering on customer within months.', 'Partitioning on high-cardinality columns.', 'Partition on the common, coarse filter.', '#concepts'),
        Q(9, 'A', 'sortchoice', 'Architecture design', 'Queries filter on date (most) and on region (often). How would you lay out the table?', 'Both.', 'Partition by month; within each partition sort or cluster by region then date, or use multi-column clustering; measure groups skipped for both query types.', 'One sort cannot serve every filter.', 'Separate copies for each access path.', 'Sorting by a column nobody filters on.', 'Partition coarse, cluster fine.', '#lab'),
        Q(10, 'A', 'small', 'Scenario', 'Why do many small Parquet files hurt?', 'Overhead.', 'Each file has a footer to read, metadata to plan with and a task to run; tiny row groups have weak statistics and poor compression. Compact regularly.', 'Fixed costs per file.', 'Table-format auto compaction.', 'Writing every few seconds without compaction.', 'Every file has a fixed cost.', '#scenarios'),
        Q(11, 'A', 'evolve', 'Scenario', 'How should you add, rename and drop columns safely in a Parquet lake?', 'IDs.', 'Adding nullable columns is safe. Renames and drops are risky when readers match by name or position; table formats with column IDs (Iceberg, Delta column mapping) make them safe. Test with real readers.', 'Readers decide.', 'Write new tables for breaking changes.', 'Renaming in place on raw Parquet.', 'Add freely, rename with care.', '#concepts'),
        Q(12, 'A', 'arrow', 'Conceptual', 'How is Arrow different from Parquet?', 'Memory vs disk.', 'Arrow is an in-memory columnar format for processing and passing data between systems without conversion; Parquet is an on-disk format with encodings, compression and statistics.', 'Different jobs.', 'Feather files.', 'Using Arrow IPC files as a data lake.', 'Arrow in memory, Parquet on disk.', '#concepts'),
        Q(13, 'X', 'costmodel', 'Open-ended', 'Estimate bytes scanned for a query on a 1 TB Parquet table with 40 columns of similar size, reading 3 columns, filtered on a month out of 24 with month partitions.', 'Multiply fractions.', 'About 1 TB × 3/40 × 1/24, roughly 3 GB before compression differences, if partition pruning works. Statistics within the month may cut further. State the assumptions: equal column sizes and even months.', 'Projection and pruning multiply.', 'Measure with EXPLAIN ANALYZE.', 'Forgetting that columns differ in size.', 'Fractions multiply.', '#concepts'),
        Q(14, 'X', 'nested', 'Open-ended', 'How does Parquet store nested data, and what should you watch for?', 'Levels.', 'It flattens nested fields into columns and records repetition and definition levels to rebuild structure. Deeply nested or very wide structs make many columns; flatten in silver if queries use a few fields.', 'Columnar even when nested.', 'Store JSON as a string column.', 'Nesting everything from raw JSON.', 'Flatten what you query.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design the file layout for a 5-year claims table queried by month, region and status by 200 analysts.', 'Layout plan.', 'Parquet under a table format; partition by month; cluster by region within months; target sensible file sizes with scheduled compaction; collect statistics; publish expected bytes per typical query and monitor bytes scanned.', 'Layout decides cost.', 'Materialised aggregates for top dashboards.', 'Partitioning on every filter column.', 'Partition, cluster, compact, measure.', '#lab'),
    ],
    'mistakes': [
        M('Querying CSV or JSON directly for analytics', 'Easy to land.', 'Full scans and type errors.', 'Convert to Parquet in silver.', 'Tiny reference files.'),
        M('Writing unsorted data', 'Parallel writers.', 'Statistics never skip.', 'Sort or cluster on write.', 'Tables always fully scanned.'),
        M('Too many small files', 'Frequent writes.', 'Slow planning.', 'Compact on a schedule.', 'None.'),
        M('Partitioning on high-cardinality columns', 'Seems precise.', 'Millions of tiny partitions.', 'Partition coarse, cluster fine.', 'None.')],
    'decision': {'intro': 'Which format or layout for which need?', 'rows': [
        ('Analytical table', 'Parquet (under a table format)', 'Column reads and statistics.'),
        ('Messages and streams', 'Avro with a schema registry', 'Record-at-a-time with evolution.'),
        ('In-memory exchange', 'Arrow', 'No conversion between tools.'),
        ('Common coarse filter', 'Partition by it', 'Skip by path.'),
        ('Frequent fine filter', 'Sort or cluster by it', 'Narrow statistics.')]},
    'assessment': {
        'quiz': [
            Z('Bytes', 'Share of row-layout bytes read by the columnar region total in the lab?', ['9%', '25%', '50%', '100%'], '2 of 8 columns, and narrow ones.'),
            Z('March', 'Groups read for March with date-ordered data?', ['2 of 10', '10 of 10', '1 of 10', '5 of 10'], '8 skipped.'),
            Z('Shuf', 'Why did the shuffled file skip nothing?', ['Every group spanned the whole year', 'No statistics', 'Groups too small', 'Wrong filter'], 'Wide ranges.'),
            Z('Region', 'Groups read for region = east after sorting by region?', ['3 of 10', '10 of 10', '1 of 10', '7 of 10'], 'East sorts first.'),
            Z('Footer', 'Where does Parquet keep row group statistics?', ['In the file footer metadata', 'In a separate index file', 'In the file name', 'Nowhere'], 'Footer.'),
            Z('Avro', 'Avro is best described as...', ['A row format with an embedded schema', 'A columnar format', 'An in-memory format', 'A table format'], 'Rows with schemas.')],
        'assignment': '<p>Pick a table you query often. Record its format, partitioning, sort order, file count and median file size. Run three typical queries and note bytes scanned. Propose a new layout, estimate the bytes it would scan, and test it on a copy (or in the lab model).</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: current layout 3, proposal 3, measurement 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Columnar: read only needed columns.', 'Row groups with footer statistics allow skipping.', 'Order makes statistics useful.', 'Partition coarse, cluster fine.', 'Avro for messages, Parquet for analytics, Arrow in memory.'],
        'terms': [('Row group', 'Horizontal slice of a Parquet file.'), ('Column chunk', 'One column in one row group.'), ('Footer', 'File metadata with schema and statistics.'), ('Projection pushdown', 'Reading only needed columns.'), ('Predicate pushdown', 'Skipping data using filters.')],
        'configs': [('ROW_GROUP_SIZE', 'DuckDB COPY option', 'Rows per row group'), ('PARTITIONED BY', 'table DDL', 'Directory partitions'), ('SORT BY / clustering', 'writer', 'Narrow statistics')],
        'practices': ['Convert raw text to Parquet early.', 'Sort on write.', 'Compact small files.'],
        'talking': ['CSV is for landing, not for querying.', 'Statistics only help if the data is in order.', 'Every file has a fixed cost.']},
    'references': [
        {'title': 'Apache Parquet: file format', 'url': 'https://parquet.apache.org/docs/file-format/', 'version': 'current', 'note': 'Row groups, column chunks and pages.'},
        {'title': 'Apache Parquet: metadata', 'url': 'https://parquet.apache.org/docs/file-format/metadata/', 'version': 'current', 'note': 'Footer and statistics.'},
        {'title': 'Apache ORC specification', 'url': 'https://orc.apache.org/specification/ORCv1/', 'version': 'v1', 'note': 'Stripes, indexes and statistics.'},
        {'title': 'Apache Avro documentation', 'url': 'https://avro.apache.org/docs/', 'version': 'current', 'note': 'Row format with schemas and evolution.'},
        {'title': 'Apache Arrow: columnar format', 'url': 'https://arrow.apache.org/docs/format/Columnar.html', 'version': 'current', 'note': 'In-memory columnar layout.'},
        {'title': 'DuckDB: reading and writing Parquet', 'url': 'https://duckdb.org/docs/stable/data/parquet/overview', 'version': 'stable', 'note': 'Parquet options and metadata functions.'}],
}
