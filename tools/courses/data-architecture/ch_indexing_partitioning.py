"""Chapter: Indexing, partitioning, bucketing and materialised views (Module 1, Advanced SQL and Enterprise Data
Modelling).

Written from the PostgreSQL, SQLite, Apache Spark, Apache Iceberg and Delta Lake documentation. No performance
figures are claimed: the lab measures files, bytes and rows, which are deterministic.
Lab code: tools/course_code/data_layout, run by tools/test_course_code.py (Python standard library only).
"""

CHAPTER = {
    'slug': 'indexing-partitioning-bucketing',
    'title': 'Indexing, Partitioning, Bucketing and Materialised Views',
    'description': 'Choose the physical layout that makes queries cheap: indexes, partition pruning, the '
                   'small-files trap, bucketed joins and summary tables that stay correct.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'PostgreSQL 17 (declarative partitioning, materialised views), Apache Spark 3.5, Apache Iceberg 1.x, '
                'Delta Lake 3.x. Lab tested with Python 3.10 and its bundled SQLite 3.40, standard library only.',
    'lab_minutes': 60,
    'prerequisites': [
        'Reading execution plans (previous chapter) or equivalent experience.',
        'Knowing what a data lake file format (Parquet or CSV in folders) looks like.',
    ],
    'objectives': [
        'Choose between B-tree, composite, covering and partial indexes for a workload, and count their write cost.',
        'Design partitioning that enables pruning, and recognise over-partitioning and the small-files problem.',
        'Explain how bucketing (and storage-partitioned joins) removes shuffles, and its conditions.',
        'Decide when to use materialised views or summary tables, and keep them correct under late and changed data.',
        'Choose the layout feature that fits each engine: indexes in OLTP and PostgreSQL, partitioning and clustering '
        'in lakehouses and cloud warehouses.',
    ],
    'why': '<p>The cheapest data to process is data you never read. Every physical layout feature in this chapter '
           'exists to skip work: an index skips rows, partitioning skips files, bucketing skips a shuffle, and a '
           'materialised view skips recomputation. On cloud platforms, skipping work is also skipping cost.</p>'
           '<p>Each feature has a price. Indexes slow writes. Too many partitions create thousands of tiny files '
           'that make every query slower. Buckets must match exactly to help. Summary tables become silently wrong '
           'when source rows change. Choosing layout is therefore a design decision with trade-offs, and senior '
           'engineers are expected to make it from the workload, not from habit.</p>',
    'roles': ['Senior Data Engineer', 'Data Platform Engineer', 'Lakehouse Engineer', 'Database Developer',
              'Data Architect'],
    'outcomes': [
        'Measured pruning: from 24,000 rows read to the 508 the query needs.',
        'A demonstration of over-partitioning: 4,768 files averaging 5 rows each.',
        'A bucketed join that moves no rows, and an incremental summary that matches a full recompute until an '
        'update breaks it.',
        'A layout decision guide by workload and engine.',
    ],
    'concepts': {
        'simple': '''
<p>Four tools, one idea: avoid reading what the query does not need.</p>
<ul>
<li>An <strong>index</strong> is a sorted structure that points to rows, so a query can jump to the rows it wants.
Used mostly in transactional databases and PostgreSQL-style warehouses.</li>
<li><strong>Partitioning</strong> splits a table into separate pieces by a column's value, for example one folder
per month. A query for March reads only March: this is <strong>partition pruning</strong>.</li>
<li><strong>Bucketing</strong> splits data into a fixed number of files by a hash of a column (for example
account_id). Two tables bucketed the same way on the join key can be joined bucket by bucket without moving data.
</li>
<li>A <strong>materialised view</strong> or <strong>summary table</strong> stores the result of a query (daily
totals per region) so reports read the small result instead of recomputing it from the large table.</li>
</ul>
<p>In the lab, the same question ("March, North region") read 24,000 rows from an unpartitioned file and 508 rows
from a table partitioned by month and region. Both answers were identical.</p>''',
        'intermediate': '''
<p><strong>Index types.</strong> A B-tree index supports equality, ranges and sorting. Composite indexes follow the
leftmost-prefix rule (equality columns first, range last). A covering index includes every column a query needs.
A <strong>partial index</strong> indexes only rows matching a condition (<code>WHERE status = 'open'</code>), which
keeps it small when queries target a small subset: in the lab it holds 480 of 24,000 rows and is used only by
queries whose filter implies its condition. Every index adds work to every insert, update and delete of its
columns.</p>
<p><strong>Choosing a partition key.</strong> Partition by the column most queries filter on with equality or a
range, usually a date. The key must have low enough cardinality that each partition holds a substantial amount of
data. Queries must filter on the partition column in a form the engine can map to partitions: a filter on a
derived value that the engine cannot map reads everything (the lab's last case in experiment 1).</p>
<p><strong>Over-partitioning.</strong> Partitioning by a high-cardinality column (account, customer) or by too many
columns creates many small files. In the lab, month plus account produced 4,768 files of about 5 rows each. Each
file has fixed costs (listing, opening, reading footers, scheduling a task), so many small files make queries slower
and metadata larger. Databricks\' documentation, for example, recommends against partitioning tables smaller than
about a terabyte and suggests partitions of at least a gigabyte.</p>
<p><strong>Materialised views.</strong> In PostgreSQL a materialised view is refreshed in full with
<code>REFRESH MATERIALIZED VIEW</code> (with <code>CONCURRENTLY</code>, readers are not blocked, which requires a
unique index); there is no built-in incremental refresh. Several cloud warehouses maintain some materialised views
automatically, with restrictions on the query shapes allowed. Otherwise, pipelines maintain summary tables
themselves.</p>''',
        'advanced': '''
<p><strong>Lakehouse layout beyond folders.</strong> Apache Iceberg uses <em>hidden partitioning</em>: the table
records a transform such as <code>days(ts)</code>, <code>month(ts)</code>, <code>bucket(16, id)</code> or
<code>truncate(...)</code>, and queries that filter on the source column still prune; partition layouts can evolve
without rewriting old data. Delta Lake keeps column statistics per file for <em>data skipping</em>, and
<code>OPTIMIZE ... ZORDER BY</code> or liquid clustering co-locates related values so that more files can be
skipped. Cloud warehouses do similar work with clustering keys and per-block statistics. The principle is the same:
keep min and max values per file tight for the columns you filter on.</p>
<p><strong>Bucketing conditions.</strong> A bucketed join avoids a shuffle only if both sides are bucketed on the
join key with compatible bucket counts and the same hash function, and the engine knows it (Spark bucketing works
with tables written by <code>saveAsTable</code> with <code>bucketBy</code>; Delta Lake does not support Spark
bucketing). Mismatched bucket counts generally force a shuffle; Spark can coalesce buckets when one count is a
multiple of the other, but this is off by default. Iceberg tables partitioned with the bucket transform can use
storage-partitioned joins in recent Spark versions. Buckets also inherit skew: one huge key fills one bucket.</p>
<p><strong>Incremental maintenance.</strong> An append-only refresh with a high-water mark (process rows with ID or
ingestion time above the last one processed) is simple and correct only if old rows never change. The lab shows the
failure: one update to an old row leaves the summary 100 out. Options: recompute affected partitions (all summary
rows for the dates that changed); process change data capture events including updates and deletes; or schedule a
periodic full rebuild as a correction. Late-arriving rows for old dates are inserts, not updates, and an
append-based refresh handles them if the high-water mark is on ingestion order rather than business date.</p>''',
        'architect': '''
<p>Layout decisions should follow the workload, be written down and be revisited.</p>
<ol>
<li><strong>Start from access patterns.</strong> List the top queries by frequency and cost, their filters, joins
and grain. Partition on the filter almost everyone uses, cluster on the next most common ones, and index (in OLTP
and PostgreSQL) for selective lookups.</li>
<li><strong>Size to the platform.</strong> File and partition sizes matter more than partition counts: aim for
files large enough to amortise per-file overhead, and compact regularly when streaming or micro-batch writes create
small files.</li>
<li><strong>Separate serving from storage.</strong> A large fact table rarely serves dashboards well directly.
Summary tables and materialised views at the grain dashboards need, with a declared refresh method and freshness
target, cost less and are faster. Treat each as a product with an owner and a reconciliation test against its
source.</li>
<li><strong>Prefer evolvable layouts.</strong> Hidden partitioning and clustering that can change without rewriting
history reduce the cost of getting the first choice wrong.</li>
</ol>
<p>Record each layout decision as an architecture decision record: the workload assumed, the choice and the
measure that would trigger a change. Layout chosen for last year's queries is a common hidden cost.</p>''',
    },
    'diagrams': [
        {
            'id': 'pruning',
            'title': 'Partition pruning: read only the folders a query can match',
            'caption': 'Rows read for "March, North" in the lab. Pruning removes whole folders before any file is '
                       'opened; the answer is identical in every case.',
            'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="pp-t pp-d" class="dg">
<title id="pp-t">Rows read with and without partition pruning</title>
<desc id="pp-d">Unpartitioned: 24,000 rows read. Partitioned by month, pruning on month: 1,997 rows. Partitioned by month and region, pruning on both: 508 rows, exactly the rows the query needs. Partitioned by month and region but with a predicate not mapped to the partition columns: 24,000 rows.</desc>
<g class="dg-mut"><text x="10" y="34">unpartitioned</text><text x="10" y="74">by month, pruned</text><text x="10" y="114">by month/region, pruned</text><text x="10" y="154">by month/region, not mapped</text></g>
<rect class="dg-warn" x="200" y="20" width="400" height="22" rx="3"/><text class="dg-txt" x="590" y="36" text-anchor="end">24,000</text>
<rect class="dg-box" x="200" y="60" width="33" height="22" rx="3"/><text class="dg-txt" x="242" y="76">1,997</text>
<rect class="dg-acc" x="200" y="100" width="9" height="22" rx="3"/><text class="dg-txt" x="218" y="116">508</text>
<rect class="dg-warn" x="200" y="140" width="400" height="22" rx="3"/><text class="dg-txt" x="590" y="156" text-anchor="end">24,000</text>
<text class="dg-mut" x="10" y="196">Folders: txn_month=2026-03/region=North/part-0.csv. Bars are rows read, to scale.</text>
</svg>''',
        },
        {
            'id': 'bucketed-join',
            'title': 'Bucketed join: matching buckets join locally',
            'caption': 'Both tables hashed on account_id into the same number of buckets: bucket i of one table '
                       'can only match bucket i of the other, so no rows are shuffled.',
            'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="bj-t bj-d" class="dg">
<title id="bj-t">Joining two tables bucketed on the same key</title>
<desc id="bj-d">Transactions and accounts are each split into 8 buckets by a hash of account_id. Bucket 0 of transactions joins only bucket 0 of accounts, bucket 1 with bucket 1, and so on, with no data movement. Without bucketing, all 24,000 transaction rows and 400 account rows would be shuffled.</desc>
<text class="dg-txt" x="20" y="22">transactions (8 buckets)</text><text class="dg-txt" x="420" y="22">accounts (8 buckets)</text>
<g class="dg-box"><rect x="20" y="34" width="180" height="26" rx="4"/><rect x="20" y="66" width="180" height="26" rx="4"/><rect x="20" y="120" width="180" height="26" rx="4"/>
<rect x="420" y="34" width="180" height="26" rx="4"/><rect x="420" y="66" width="180" height="26" rx="4"/><rect x="420" y="120" width="180" height="26" rx="4"/></g>
<g class="dg-txt"><text x="30" y="52">bucket 0</text><text x="30" y="84">bucket 1</text><text x="30" y="138">bucket 7</text>
<text x="430" y="52">bucket 0</text><text x="430" y="84">bucket 1</text><text x="430" y="138">bucket 7</text></g>
<text class="dg-mut" x="110" y="110" text-anchor="middle">...</text><text class="dg-mut" x="510" y="110" text-anchor="middle">...</text>
<g class="dg-line"><line x1="200" y1="47" x2="420" y2="47"/><line x1="200" y1="79" x2="420" y2="79"/><line x1="200" y1="133" x2="420" y2="133"/></g>
<text class="dg-mut" x="310" y="42" text-anchor="middle">join locally</text>
<text class="dg-mut" x="20" y="176">Requires: same key, compatible bucket counts, same hash, and an engine that knows the layout.</text>
</svg>''',
        },
        {
            'id': 'refresh',
            'title': 'Incremental refresh with a high-water mark, and its blind spot',
            'caption': 'Appending rows above the last processed ID keeps the summary equal to a full recompute, '
                       'until an old row is updated. The lab shows the summary out by exactly that update (100).',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="rf-t rf-d" class="dg">
<title id="rf-t">High-water-mark refresh of a summary table</title>
<desc id="rf-d">Rows 1 to 20,000 are summarised in the first refresh, rows 20,001 to 24,000 in the second. The summary matches a full recompute. An update to row 5, below the high-water mark, is not seen, so the summary differs from the source by 100.</desc>
<rect class="dg-box" x="20" y="40" width="430" height="36" rx="4"/><text class="dg-txt" x="235" y="63" text-anchor="middle">rows 1 to 20,000: refresh 1</text>
<rect class="dg-acc" x="450" y="40" width="170" height="36" rx="4"/><text class="dg-txt" x="535" y="63" text-anchor="middle">20,001 to 24,000: refresh 2</text>
<line class="dg-line" x1="450" y1="30" x2="450" y2="86"/><text class="dg-mut" x="450" y="24" text-anchor="middle">high-water mark</text>
<rect class="dg-warn" x="24" y="44" width="16" height="28" rx="2"/>
<text class="dg-txt" x="20" y="110">row 5 updated (+100) after refresh 1: below the mark, never reprocessed</text>
<text class="dg-mut" x="20" y="134">Fix: recompute affected dates, consume CDC updates and deletes, or rebuild periodically.</text>
<text class="dg-mut" x="20" y="156">Late inserts are fine if the mark follows ingestion order, not business date.</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Measure what partitioning, over-partitioning, bucketing, a partial index and an incremental summary '
                'table do to the work a query needs, using counts rather than timings.',
        'setup': '<p>Python 3.9 or later, standard library only. The lab writes Hive-style folders '
                 '(<code>txn_month=2026-03/region=North/part-0.csv</code>) to a temporary directory and deletes them. '
                 'CSV is used so you can open the files; Parquet adds per-file statistics, but the pruning and '
                 'small-files effects are the same. Data is synthetic and seeded. Writing about 4,800 small files can '
                 'take a while on some filesystems, which is itself a lesson.</p>',
        'steps': [
            '<strong>Run it.</strong> <code>python layout_lab.py</code>.',
            '<strong>Experiment 1, pruning.</strong> Compare rows read for "March, North" with no partitioning, by '
            'month, and by month and region; then the same layout with a predicate the engine cannot map to the '
            'folders.',
            '<strong>Experiment 2, over-partitioning.</strong> Month plus account gives 4,768 files of about 5 rows. '
            'Count the files a one-month query must open.',
            '<strong>Experiment 3, bucketing.</strong> With both sides bucketed on account_id, the join needs no '
            'shuffle; note the bucket size range.',
            '<strong>Experiment 4, summary table.</strong> Initial and incremental refreshes match a full recompute; '
            'then one update to an old row breaks it.',
            '<strong>Experiment 5, partial index.</strong> The index holds only open transactions and is used only '
            'when the query\'s filter implies <code>status = \'open\'</code>.',
            '<strong>Run the tests.</strong> <code>python -m unittest test_layout.py</code>.',
        ],
        'code': [
            {'title': 'layout_lab.py: the five experiments', 'lang': 'python', 'status': 'tested',
             'file': 'data_layout/layout_lab.py', 'output': 'data_layout/layout_lab'},
            {'title': 'test_layout.py: pruning, no lost rows, consistent buckets', 'lang': 'python',
             'status': 'tested', 'file': 'data_layout/test_layout.py'},
        ],
        'verify': '''<ul>
<li>Pruning on month and region reads 1 file and 508 rows, exactly the rows needed.</li>
<li>The unmapped predicate reads all 48 files and 24,000 rows.</li>
<li>Over-partitioning: 4,768 files; a one-month query opens 399 of them.</li>
<li>Bucketed join: 0 rows shuffled, 24,000 joined rows; buckets hold between 2,857 and 3,081 rows.</li>
<li>Summary: identical to a full recompute after two refreshes; 100 out after the update.</li>
<li>Partial index: used for <code>status = 'open'</code>, not for <code>'settled'</code>.</li>
</ul>''',
        'extend': '''<ul>
<li>Change the refresh so it recomputes every summary row for dates touched since the last refresh (track an
<code>updated_at</code> column). Re-run the update test.</li>
<li>Make one account produce half of all transactions and re-run the bucketing experiment. What happens to the
largest bucket?</li>
<li>Write a compaction step for experiment 2 that rewrites each month into one file and compare files opened.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-small-files',
            'title': 'A lakehouse table that got slower every day',
            'industry': 'Telecommunications',
            'kind': 'Performance degradation',
            'context': 'A telecoms operator streams network events into a lakehouse table used for daily quality '
                       'reports.',
            'architecture': 'Micro-batch ingestion every minute; table partitioned by date and cell tower ID.',
            'volume': 'Illustrative: tens of thousands of towers, events every few seconds.',
            'problem': 'Report queries and even table listing became slower week after week.',
            'symptoms': '<ul><li>Millions of files, most of a few kilobytes.</li><li>Query planning time grows with '
                        'the file count.</li><li>Each micro-batch writes a file to every active tower partition.</li></ul>',
            'impact': 'Reports late; storage request costs rising.',
            'investigation': '<ol><li>Count files and average size per partition.</li><li>Relate the partition key '
                             '(tower) cardinality to the batch frequency.</li></ol>',
            'root_cause': 'Over-partitioning on a high-cardinality column combined with frequent small writes.',
            'mitigation': 'Run compaction on recent partitions nightly.',
            'solution': 'Partition by date only; cluster (or Z-order) by tower ID so tower queries still skip files; '
                        'schedule compaction; increase the micro-batch interval where latency allows.',
            'steps': '<ol><li>Create the new table layout and backfill.</li><li>Switch writers.</li><li>Schedule '
                     'OPTIMIZE or the platform\'s compaction.</li><li>Monitor file counts.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Delta Lake: re-layout and compact',
                     'src': '''CREATE TABLE network_events_v2
USING DELTA
PARTITIONED BY (event_date)
AS SELECT * FROM network_events;

OPTIMIZE network_events_v2 WHERE event_date >= current_date() - INTERVAL 7 DAYS
ZORDER BY (tower_id);'''},
            'alternatives': '<ul><li>Liquid clustering on (event_date, tower_id), where available, instead of '
                            'partitioning plus Z-order.</li><li>Iceberg with a days() transform and sort order.</li></ul>',
            'tradeoffs': 'Fewer, larger files help reads but compaction costs compute; longer batches add latency.',
            'validation': 'Row counts equal before and after; tower queries read fewer files.',
            'monitoring': 'Files per partition and average file size, alerting below a threshold.',
            'interview': '"Partitioning by tower plus minute-level writes created millions of tiny files. I '
                         'partitioned by date only, clustered by tower so queries still skip data, scheduled '
                         'compaction and monitored file size."',
        },
        {
            'id': 'sc-mv-stale',
            'title': 'A regulatory summary that disagreed with the ledger after corrections',
            'industry': 'Banking',
            'kind': 'Data correctness',
            'context': 'A bank publishes daily liquidity totals from a summary table refreshed every hour.',
            'architecture': 'Summary maintained by appending aggregates of new transactions above a high-water mark.',
            'volume': 'Illustrative: millions of postings a day; a few hundred corrections a week.',
            'problem': 'Back-office corrections (reversals and amended amounts) made the summary drift from the '
                       'ledger.',
            'symptoms': '<ul><li>The difference grows over time and jumps after correction batches.</li><li>A full '
                        'recompute matches the ledger.</li></ul>',
            'impact': 'Figures reported internally were wrong until month-end rebuilds.',
            'investigation': '<ol><li>Compare summary and recompute by date: differences only on dates with '
                             'corrections.</li><li>Confirm corrections update existing rows.</li></ol>',
            'root_cause': 'The refresh assumed append-only data, but corrections updated old rows.',
            'mitigation': 'Daily full recompute for the last 35 days.',
            'solution': 'Drive the refresh from CDC including updates and deletes, recomputing each affected '
                        'date-and-entity group; keep a daily reconciliation with the ledger.',
            'steps': '<ol><li>Capture changed keys per run.</li><li>Delete and recompute summary rows for those '
                     'keys.</li><li>Reconcile daily.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Recompute affected groups',
                     'src': '''-- changed_dates: business dates touched by inserts, updates or deletes since the last run
DELETE FROM daily_liquidity WHERE posting_date IN (SELECT posting_date FROM changed_dates);
INSERT INTO daily_liquidity (posting_date, entity, total)
SELECT posting_date, entity, SUM(amount)
FROM posting
WHERE posting_date IN (SELECT posting_date FROM changed_dates)
GROUP BY posting_date, entity;'''},
            'alternatives': '<ul><li>A warehouse materialised view maintained by the platform, if the query shape is '
                            'supported.</li><li>Full recompute each hour if the data is small enough.</li></ul>',
            'tradeoffs': 'Recomputing affected groups is correct and bounded; full recompute is simplest but costs '
                         'more as history grows.',
            'validation': 'Inject corrections in tests; summary equals recompute.',
            'monitoring': 'Daily reconciliation difference must be zero.',
            'interview': '"The summary was maintained append-only, but corrections updated old rows. I switched '
                         'to recomputing every group touched by a change, using CDC, and added a daily '
                         'reconciliation."',
        },
        {
            'id': 'sc-index-write',
            'title': 'Twelve indexes on an ingestion table',
            'industry': 'E-commerce',
            'kind': 'Performance incident',
            'context': 'An e-commerce company\'s order events table in PostgreSQL serves both ingestion and ad-hoc '
                       'analysis.',
            'architecture': 'One table; analysts added indexes over time for their queries.',
            'volume': 'Illustrative: sustained inserts with peaks during sales events.',
            'problem': 'During a sales peak, ingestion fell behind and the queue grew.',
            'symptoms': '<ul><li>Twelve indexes, several unused or duplicates by prefix.</li><li>Insert latency '
                        'rises with table size.</li></ul>',
            'impact': 'Order status pages showed stale data during the peak.',
            'investigation': '<ol><li>List index usage from the statistics views (scans per index).</li><li>Find '
                             'indexes with zero scans since the last reset and duplicate prefixes.</li></ol>',
            'root_cause': 'Every insert maintained twelve indexes, most of which served rare or no queries.',
            'mitigation': 'Drop unused indexes after confirming with owners.',
            'solution': 'Separate serving: replicate to an analytical store for ad-hoc queries; keep only indexes '
                        'the application needs on the ingestion table.',
            'steps': '<ol><li>Review index usage.</li><li>Drop unused and duplicate indexes.</li><li>Move analysis '
                     'to a replica or warehouse.</li><li>Add index review to change control.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Find unused indexes (PostgreSQL)',
                     'src': '''SELECT relname AS table_name, indexrelname AS index_name, idx_scan
FROM pg_stat_user_indexes
WHERE idx_scan = 0
ORDER BY relname, indexrelname;'''},
            'alternatives': '<ul><li>Partial indexes for the few selective analyst queries.</li><li>Partitioning '
                            'the table by date so old partitions can carry different indexes.</li></ul>',
            'tradeoffs': 'Fewer indexes speed writes; analysts need another place to query.',
            'validation': 'Insert throughput test at peak volume; critical queries keep their plans.',
            'monitoring': 'Index usage and insert latency dashboards.',
            'interview': '"Twelve indexes were maintained on every insert, several unused. I removed unused and '
                         'duplicate ones, moved analysis to a replica and made index changes part of review."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['partitioning'], 'format': 'Conceptual',
         'q': 'What is partition pruning, and what must a query do for it to happen?',
         'hint': 'Folders skipped before reading.',
         'solution': 'The engine skips partitions whose key values cannot match the filter. The query must filter '
                     'on the partition column (or, with hidden partitioning, its source column) in a form the '
                     'engine can map to partition values.',
         'why': 'Unread partitions cost nothing.',
         'alternatives': 'File-level data skipping with min and max statistics.',
         'mistakes': 'Filtering on a derived expression the engine cannot map.',
         'interview': 'Pruning skips partitions; the filter must reference the partition key.',
         'related': ['#lab']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['index', 'writes'], 'format': 'Multiple choice',
         'q': 'What is the main cost of adding an index?',
         'options': ['Slower reads', 'Extra work on every insert, update and delete of indexed columns, plus '
                     'storage', 'It changes query results', 'None'], 'answer': 1,
         'hint': 'Who keeps the index up to date?',
         'solution': 'Indexes must be maintained on writes and take space.',
         'why': 'Read speed is paid for by writers.',
         'alternatives': 'Partial indexes reduce both costs.',
         'mistakes': 'Adding an index per query.',
         'interview': 'Indexes trade write cost and space for read speed.',
         'related': ['#scenarios']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['small-files'], 'format': 'Conceptual',
         'q': 'Why are many small files slow even when the total data is small?',
         'hint': 'Per-file overhead.',
         'solution': 'Each file must be listed, opened and read (including metadata such as Parquet footers) and '
                     'often becomes a task. With thousands of tiny files, fixed overhead dominates and metadata '
                     'grows.',
         'why': 'Overhead is per file, not per byte.',
         'alternatives': 'Compaction and larger batches.',
         'mistakes': 'Partitioning by high-cardinality columns.',
         'interview': 'Small files multiply fixed per-file costs; I compact and partition coarsely.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['materialised-view'], 'format': 'Conceptual',
         'q': 'What is the difference between a view and a materialised view?',
         'hint': 'Is the result stored?',
         'solution': 'A view is a stored query, computed each time it is read. A materialised view stores the '
                     'result and must be refreshed to reflect source changes.',
         'why': 'Materialising trades freshness for speed.',
         'alternatives': 'Summary tables maintained by pipelines.',
         'mistakes': 'Assuming a materialised view is always current.',
         'interview': 'A view recomputes; a materialised view stores and needs refreshing.',
         'related': ['#concepts']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['partition-key'], 'format': 'Technology selection',
         'q': 'A 3 TB event table is queried mostly by event date (last 7 or 30 days) and often by customer_id. '
              'Propose a layout for a lakehouse.',
         'hint': 'Partition coarse, cluster fine.',
         'solution': 'Partition (or use a days/month transform) by event date; cluster, Z-order or sort within '
                     'partitions by customer_id so customer filters can skip files; compact to large files.',
         'why': 'Date gives coarse pruning; clustering gives file skipping without small files.',
         'alternatives': 'Liquid clustering on both columns where available.',
         'mistakes': 'Partitioning by customer_id.',
         'interview': 'Partition by the common time filter, cluster by the selective key.',
         'related': ['#scenarios']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['partial-index'], 'format': 'Configuration',
         'q': 'Only 2% of orders are "open", and the operations dashboard queries open orders by warehouse. Write '
              'an index for PostgreSQL and explain when it will be used.',
         'hint': 'Index only the rows the dashboard needs.',
         'solution': "CREATE INDEX ix_open_orders ON orders (warehouse_id) WHERE status = 'open'; it is used when "
                     "the query's WHERE clause implies status = 'open'.",
         'why': 'It is small and cheap to maintain, and selective.',
         'alternatives': 'A composite index on (status, warehouse_id), larger and maintained for all rows.',
         'mistakes': 'Parameterising status in the query, which may prevent the planner from proving the condition.',
         'interview': 'Partial indexes target hot subsets; the query must imply the predicate.',
         'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['bucketing'], 'format': 'Conceptual',
         'q': 'Under what conditions does bucketing remove a shuffle from a join?',
         'hint': 'Both sides, same layout.',
         'solution': 'Both tables bucketed on the join key, with compatible bucket counts and the same hash '
                     'function, and the engine aware of the layout (for example Spark tables written with bucketBy '
                     'and saveAsTable). Otherwise at least one side is shuffled.',
         'why': 'Matching buckets guarantee matching keys are co-located.',
         'alternatives': 'Broadcast the small side.',
         'mistakes': 'Bucketing only one side.',
         'interview': 'Same key, same count, same hash, known to the engine.',
         'related': ['#diagrams']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['refresh'], 'format': 'Scenario',
         'q': 'Your summary table is refreshed by appending aggregates of rows with id above the last processed id. '
              'Name two kinds of source change that make it wrong, and one that does not.',
         'hint': 'Updates, deletes, late inserts.',
         'solution': 'Updates and deletes of already processed rows make it wrong. Late-arriving inserts for old '
                     'business dates do not, if ids follow ingestion order.',
         'why': 'The high-water mark only sees new ids.',
         'alternatives': 'Recompute affected groups from CDC.',
         'mistakes': 'Using business date as the high-water mark, which misses late inserts.',
         'interview': 'Append refresh handles late inserts but not updates or deletes.',
         'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['iceberg'], 'format': 'Conceptual',
         'q': 'What problem does Iceberg\'s hidden partitioning solve compared with Hive-style partition columns?',
         'hint': 'Who has to know the partition column?',
         'solution': 'With Hive-style partitions, users must filter on a separate partition column (for example '
                     'event_date derived from event_ts) to get pruning. Iceberg records the transform (days(event_ts)) '
                     'in table metadata, so filters on event_ts prune automatically, and the partition spec can '
                     'evolve without rewriting old data.',
         'why': 'It removes a user-dependent step and allows layout evolution.',
         'alternatives': 'Generated columns in Delta Lake.',
         'mistakes': 'Assuming every engine reading the table supports the transform.',
         'interview': 'Hidden partitioning prunes on the source column and evolves without rewrites.',
         'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['skew', 'bucketing'], 'format': 'Debugging',
         'q': 'A bucketed join is still slow, and one task runs far longer than the rest. Why?',
         'hint': 'What is in the biggest bucket?',
         'solution': 'Key skew: a hot key lands in one bucket, so one task processes most of the data. Confirm by '
                     'row counts per bucket and per key. Options: handle hot keys separately, salt them, or use a '
                     'different strategy for the hot subset.',
         'why': 'Hashing spreads keys, not rows.',
         'alternatives': 'AQE skew join handling for shuffled joins.',
         'mistakes': 'Increasing the bucket count, which does not split one key.',
         'interview': 'Buckets inherit key skew; I treat hot keys separately.',
         'related': ['advanced-spark-pyspark/data-skew-production-troubleshooting']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['postgres', 'partitioning'], 'format': 'Configuration',
         'q': 'In PostgreSQL, how would you make a 2-billion-row transaction table easier to maintain and prune, '
              'and what changes for indexes and queries?',
         'hint': 'Declarative range partitioning.',
         'solution': 'Range-partition by month on the transaction date (PARTITION BY RANGE). Old partitions can be '
                     'detached or dropped quickly for retention; indexes are created per partition (an index on '
                     'the parent cascades to partitions); queries must filter on the date to prune; unique '
                     'constraints must include the partition key.',
         'why': 'Partitions turn retention and maintenance into metadata operations.',
         'alternatives': 'BRIN indexes for naturally ordered append-only data.',
         'mistakes': 'Too many tiny partitions (daily for years), increasing planning overhead.',
         'interview': 'Monthly range partitions for pruning and cheap retention; uniqueness includes the key.',
         'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['materialised-view'], 'format': 'Technology selection',
         'q': 'When would you choose a platform-maintained materialised view over a pipeline-maintained summary '
              'table?',
         'hint': 'Freshness, supported shapes, control.',
         'solution': 'Choose the platform MV when its supported query shapes fit, freshness needs are high and you '
                     'want the platform to handle updates and deletes. Choose a summary table when logic is complex '
                     '(joins, windows, business rules), you need control over refresh timing, versioning and '
                     'testing, or the platform does not maintain MVs incrementally.',
         'why': 'MVs reduce engineering but constrain logic.',
         'alternatives': 'Semantic-layer aggregate caching.',
         'mistakes': 'Assuming PostgreSQL materialised views refresh incrementally.',
         'interview': 'Platform MVs for simple, fresh aggregates; pipelines for complex, governed ones.',
         'related': ['advanced-sql-data-modelling/mdm-reference-semantic-layers']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Design the physical layout and serving strategy for a card-transactions platform: 5 years of history, '
              'fraud analysts querying recent data by card, finance querying monthly aggregates, and regulators '
              'requesting historical extracts.',
         'hint': 'Different consumers, different structures.',
         'solution': 'Base table partitioned by transaction date (monthly or daily transform), clustered by card '
                     'ID; compaction; recent-data serving view or store optimised for card lookups; monthly '
                     'aggregate tables for finance, maintained by recomputing changed months; retention and archive '
                     'tiers for older partitions with documented extract procedures; reconciliation of aggregates '
                     'to the base table.',
         'why': 'One layout cannot serve all access patterns cheaply.',
         'alternatives': 'A key-value store for real-time card lookups.',
         'mistakes': 'Serving every consumer from the base table.',
         'interview': 'Partition by time, cluster by the lookup key, serve aggregates separately, reconcile.',
         'related': ['advanced-sql-data-modelling/fact-table-types']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['governance'], 'format': 'Open-ended',
         'q': 'How do you keep layout decisions right as workloads change?',
         'hint': 'Measure, record, revisit.',
         'solution': 'Record each decision (workload assumed, choice, trigger for review); monitor bytes scanned, '
                     'files per partition, pruning ratios and top queries; review quarterly; prefer layouts that '
                     'can evolve without rewrites.',
         'why': 'Workloads drift; layouts do not adjust themselves.',
         'alternatives': 'Automatic clustering services, with cost monitoring.',
         'mistakes': 'Choosing layout once at table creation.',
         'interview': 'Layout is a recorded decision with a trigger to revisit.',
         'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['indexes', 'oltp'], 'format': 'Scenario',
         'q': 'An application team asks you to approve five new indexes on a write-heavy table. How do you decide?',
         'hint': 'Evidence for each.',
         'solution': 'For each index: the query it serves, its frequency and importance, the plan with and '
                     'without it, overlap with existing indexes (prefixes), and write overhead measured at peak. '
                     'Approve indexes that serve important queries without duplicating others; suggest partial or '
                     'composite alternatives; remove unused ones.',
         'why': 'Each index is a permanent cost for every write.',
         'alternatives': 'Serve analytical queries from a replica.',
         'mistakes': 'Approving by default or refusing by default.',
         'interview': 'Each index needs a query, a plan and a write-cost check.',
         'related': ['advanced-sql-data-modelling/execution-plans-query-tuning']},
    ],
    'mistakes': [
        {'title': 'Partitioning by a high-cardinality column', 'why': 'Creates many small files and slow planning.',
         'detect': 'Average file size far below the platform\'s recommendation; huge file counts.',
         'instead': 'Partition by a coarse column (date); cluster by the selective one.',
         'caveat': 'Very large tables with strict tenant isolation may partition by tenant deliberately.'},
        {'title': 'Filters that defeat pruning', 'why': 'Functions or derived values hide the partition column.',
         'detect': 'Plans or query profiles showing all partitions read.',
         'instead': 'Filter on the partition column directly, or use hidden partitioning.',
         'caveat': 'Some engines can prune through simple casts; verify rather than assume.'},
        {'title': 'Append-only refresh of mutable data', 'why': 'Updates and deletes are never reflected.',
         'detect': 'Summary drifts from recompute after corrections.',
         'instead': 'Recompute affected groups from CDC, or rebuild periodically.',
         'caveat': 'Truly immutable event streams can use append refresh safely.'},
        {'title': 'Indexes for every query', 'why': 'Write throughput and storage suffer.',
         'detect': 'Indexes with zero scans; duplicated prefixes.',
         'instead': 'Review usage; consolidate; use partial indexes.',
         'caveat': 'Foreign key columns used in joins and deletes usually deserve indexes.'},
    ],
    'decision': {
        'intro': 'Pick the layout feature by the access pattern and the engine.',
        'rows': [
            ('Selective lookups in OLTP or PostgreSQL', 'B-tree or composite index', 'Seek to few rows.'),
            ('Queries on a small hot subset', 'Partial index', 'Small, cheap to maintain.'),
            ('Large table filtered by date', 'Partition by date (or a time transform)', 'Prune whole partitions.'),
            ('Secondary selective filter in a lakehouse', 'Clustering, Z-order or sort order', 'File skipping without '
             'small files.'),
            ('Repeated large joins on the same key', 'Bucketing or storage-partitioned joins', 'Avoid shuffles.'),
            ('Dashboards on fixed aggregates', 'Materialised view or summary table', 'Read small results.'),
            ('Streaming writes', 'Compaction schedule', 'Keep file sizes healthy.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'In the lab, how many rows were read for "March, North" with month-and-region pruning?',
             'options': ['24,000', '1,997', '508', '48'], 'answer': 2,
             'explain': 'Exactly the matching rows.', 'topic': 'Lab'},
            {'q': 'Which partition key is usually best for a large event table?',
             'options': ['customer_id', 'event date', 'event_id', 'a random number'], 'answer': 1,
             'explain': 'Low enough cardinality and the most common filter.', 'topic': 'Partitioning'},
            {'q': 'A partial index on orders WHERE status = \'open\' is used by:',
             'options': ['Any query on orders', 'Queries whose filter implies status = \'open\'',
                         'Only full scans', 'Inserts'], 'answer': 1,
             'explain': 'The planner must prove the predicate.', 'topic': 'Indexes'},
            {'q': 'Which change breaks an append-only high-water-mark refresh?',
             'options': ['A new row', 'A late insert for an old date', 'An update to an already processed row',
                         'A new region value'], 'answer': 2,
             'explain': 'It is below the mark.', 'topic': 'Refresh'},
            {'q': 'PostgreSQL REFRESH MATERIALIZED VIEW CONCURRENTLY requires:',
             'options': ['A partitioned table', 'A unique index on the materialised view', 'A trigger',
                         'Superuser'], 'answer': 1,
             'explain': 'Rows are matched by the unique index.', 'topic': 'Materialised views'},
            {'q': 'Why can\'t more buckets fix a skewed bucketed join?',
             'options': ['Buckets are fixed forever', 'All rows of one key still hash to one bucket',
                         'Hashing is random', 'Buckets are sorted'], 'answer': 1,
             'explain': 'Hashing spreads keys, not rows of the same key.', 'topic': 'Bucketing'},
        ],
        'assignment': '<p>For a table you know (or the lab\'s transactions with a tenfold volume assumption), write '
                      'a layout decision record: the top five queries, the chosen partitioning, clustering or '
                      'indexes, any summary tables with their refresh method, the expected file sizes, and the '
                      'measures that would trigger a review. Support at least two choices with a measurement from '
                      'the lab or your platform.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: workload analysis 2, layout choices 3, refresh design 2, '
                   'evidence 2, review triggers 1. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Layout exists to skip work.', 'Index: skip rows. Partition: skip files. Bucket: skip shuffles. '
                  'Summary: skip recomputation.', 'Partition coarse, cluster fine.', 'Small files are a tax on '
                  'every query.', 'Buckets must match exactly and inherit skew.', 'Append refresh misses updates and '
                  'deletes.'],
        'terms': [('Partition pruning', 'Skipping partitions that cannot match a filter.'),
                  ('Partial index', 'An index over rows matching a condition.'),
                  ('Bucketing', 'Hashing rows into a fixed number of files by a key.'),
                  ('Hidden partitioning', 'Iceberg partition transforms recorded in metadata.'),
                  ('Data skipping', 'Using per-file statistics to skip files.'),
                  ('High-water mark', 'The last processed position for incremental loads.')],
        'configs': [('PARTITION BY RANGE', 'PostgreSQL declarative partitioning', 'Monthly or daily ranges'),
                    ('REFRESH MATERIALIZED VIEW CONCURRENTLY', 'PostgreSQL MV refresh', 'Needs a unique index'),
                    ('bucketBy + saveAsTable', 'Spark bucketing', 'Not supported by Delta Lake'),
                    ('OPTIMIZE ... ZORDER BY', 'Delta Lake compaction and clustering', 'Recent partitions'),
                    ('days(ts), bucket(n, col)', 'Iceberg partition transforms', 'Hidden partitioning')],
        'practices': ['Start from the top queries.', 'Size files, not partitions.', 'Compact streaming tables.',
                      'Reconcile summaries with sources.', 'Record layout decisions.'],
        'talking': ['The cheapest data is data you never read.', 'Partition coarse, cluster fine.',
                    'A summary table is a product with an owner and a reconciliation.'],
    },
    'references': [
        {'title': 'PostgreSQL documentation: Table Partitioning',
         'url': 'https://www.postgresql.org/docs/current/ddl-partitioning.html', 'version': 'PostgreSQL 17',
         'note': 'Declarative partitioning and pruning.'},
        {'title': 'PostgreSQL documentation: Partial Indexes',
         'url': 'https://www.postgresql.org/docs/current/indexes-partial.html', 'version': 'PostgreSQL 17',
         'note': 'When the planner can use a partial index.'},
        {'title': 'PostgreSQL documentation: REFRESH MATERIALIZED VIEW',
         'url': 'https://www.postgresql.org/docs/current/sql-refreshmaterializedview.html', 'version': 'PostgreSQL 17',
         'note': 'Full and concurrent refresh.'},
        {'title': 'Apache Iceberg documentation: Partitioning', 'url': 'https://iceberg.apache.org/docs/latest/partitioning/',
         'version': 'Iceberg 1.x', 'note': 'Hidden partitioning and transforms.'},
        {'title': 'Delta Lake documentation: Optimizations (compaction, Z-order, data skipping)',
         'url': 'https://docs.delta.io/latest/optimizations-oss.html', 'version': 'Delta Lake 3.x',
         'note': 'OPTIMIZE and ZORDER BY.'},
        {'title': 'Apache Spark documentation: Bucketing, Sorting and Partitioning',
         'url': 'https://spark.apache.org/docs/latest/sql-data-sources-load-save-functions.html#bucketing-sorting-and-partitioning',
         'version': 'Spark 3.5', 'note': 'bucketBy and partitionBy.'},
    ],
}
