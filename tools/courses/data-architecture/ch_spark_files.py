"""Chapter: Small files, pruning, pushdown and caching (Module 2, Advanced Apache Spark and PySpark).

Written from the Apache Spark 3.5 documentation and general practice; explanations, code, examples and diagrams
are original. Lab code: tools/course_code/spark_files, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'small-files-pruning-caching',
    'title': 'Small Files, Pruning, Pushdown and Caching',
    'description': 'Read less data: why small files hurt, which filters prune partitions and which read '
                   'everything, how compaction works, and when caching helps, measured.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Spark 3.5 with Parquet. Lab tested with PySpark 3.5.0, Python 3.10 and Java 8 in local '
                'mode.',
    'lab_minutes': 45,
    'prerequisites': [
        'Reading physical plans, including PushedFilters (earlier chapter).',
    ],
    'objectives': [
        'Explain the costs of small files and how Spark packs them into scan tasks.',
        'Predict which filters prune table partitions.',
        'Compact a table and prove the contents are unchanged.',
        'Decide when to cache, and confirm a cache is used.',
        'Choose a partitioning scheme that matches query filters.',
    ],
    'why': '<p>The cheapest data to process is data never read. Partition pruning, filter pushdown and sensible '
           'file sizes decide how much a query reads before any join or aggregate runs. In the lab, a filter on the '
           'partition column reads 1 of 30 day partitions; the same logic written as a Python UDF returns the same '
           'rows but reads all 30.</p>'
           '<p>Small files make every read slower: each file costs a listing, an open, footer reads and scheduling. '
           'Compaction, partitioning that matches queries, and selective caching are routine work on any data '
           'lake.</p>',
    'roles': ['Senior Data Engineer', 'Analytics Engineer', 'Data Platform Engineer'],
    'outcomes': [
        'Measured files read and partitions read for six filters.',
        'A compaction pattern with an equality check.',
        'A caching checklist.',
    ],
    'concepts': {
        'simple': '''
<p><strong>Partitioned tables</strong> store data in folders by column value, for example
<code>day=2026-01-15/</code>. A filter on the partition column lets Spark skip whole folders: <em>partition
pruning</em>.</p>
<p><strong>Filter pushdown</strong> passes filters on ordinary columns to the file reader, which uses Parquet
statistics to skip row groups that cannot match. It appears as <code>PushedFilters</code> in the plan.</p>
<p><strong>Small files</strong> are files much smaller than the reader's target split (128 MB by default). Each one
adds fixed costs: listing, opening, reading footers and metadata.</p>
<p><strong>Caching</strong> keeps a computed DataFrame in executor memory (and disk) so later queries in the same
application reuse it instead of reading and recomputing.</p>''',
        'intermediate': '''
<p><strong>Measured in the lab</strong> (240,000 rows):</p>
<ul>
<li>480 small files are read by 15 scan tasks: Spark packs several small files into one task. 4 compacted files
are read by 4 tasks. Same rows.</li>
<li>A table partitioned by day over 30 days: <code>day = '2026-01-15'</code> reads 1 partition;
a 7-day range reads 7; <code>dayofweek(day) in (1, 7)</code> reads 8 (an expression on the partition column still
prunes).</li>
<li>A filter on <code>store</code> (not a partition column) reads all 30 partitions. A Python UDF on
<code>day</code> returns the same 64,000 rows as the built-in expression but reads all 30, because Spark cannot
evaluate a Python function during planning.</li>
<li>The same query on a filtered DataFrame reads 4 files without cache, 0 with cache (the plan shows
<code>InMemoryTableScan</code>).</li>
</ul>''',
        'advanced': '''
<p><strong>How Spark packs files into tasks.</strong> It computes a maximum split size from
<code>spark.sql.files.maxPartitionBytes</code> (128 MB), <code>spark.sql.files.openCostInBytes</code> (4 MB, the
estimated cost of opening a file, added to each file's size) and the cluster's parallelism, then fills tasks with
files up to that size. Packing reduces task count but not the per-file costs of listing, opening and reading
footers.</p>
<p><strong>What prunes:</strong> filters on partition columns made of literals and built-in expressions. <strong>What
does not:</strong> filters on other columns (these may still skip row groups by statistics), Python UDFs, filters
applied after a join unless dynamic partition pruning applies, and casts that change the comparison type in ways the
optimiser cannot simplify.</p>
<p><strong>Dynamic partition pruning</strong> (on by default) prunes a partitioned fact table at run time using
the keys that survive a filter on a joined dimension, for example sales joined to a date dimension filtered to one
month.</p>
<p><strong>Over-partitioning</strong> is the other failure: partitioning by a high-cardinality column (customer,
hour) creates many small partitions and files. Partition columns should have a modest number of values that queries
actually filter on, with each partition holding at least hundreds of megabytes over time.</p>''',
        'architect': '''
<p><strong>File layout policy:</strong></p>
<ul>
<li>Target files of roughly 128 MB to 1 GB for analytical tables.</li>
<li>Partition by the column most queries filter on (often a date), at a granularity that keeps partitions large.</li>
<li>Within partitions, sort or cluster by secondary filter columns so row-group statistics can skip data.</li>
<li>Compact routinely: streaming and frequent small batches always produce small files. Table formats (Delta Lake,
Apache Iceberg, Apache Hudi) provide compaction and clustering operations and track files in metadata, which also
avoids slow directory listings.</li>
</ul>
<p><strong>Caching policy:</strong> cache within an application only when a DataFrame is reused several times and is
expensive to recompute; cache after filtering and projection; check the plan shows InMemoryTableScan; unpersist when
done. Caching is not a substitute for a good layout: it does nothing for the next application. For reuse across
applications, write an intermediate table.</p>''',
    },
    'diagrams': [
        {
            'id': 'pruning-table',
            'title': 'Which filters prune partitions',
            'caption': 'From the lab: a table partitioned by day over 30 days.',
            'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="pt-t pt-d" class="dg">
<title id="pt-t">Partitions read per filter</title>
<desc id="pt-d">day equals one date: 1 of 30 partitions. Seven-day range: 7. Day of week weekend: 8. Filter on store: 30. Python UDF on day: 30. No filter: 30.</desc>
<g class="dg-mut"><text x="20" y="42">day = one date</text><text x="20" y="72">7-day range</text><text x="20" y="102">dayofweek in (1, 7)</text><text x="20" y="132">store = 7</text><text x="20" y="162">Python UDF on day</text><text x="20" y="192">no filter</text></g>
<g class="dg-acc"><rect x="200" y="30" width="12" height="18" rx="2"/><rect x="200" y="60" width="84" height="18" rx="2"/><rect x="200" y="90" width="96" height="18" rx="2"/></g>
<g class="dg-warn"><rect x="200" y="120" width="360" height="18" rx="2"/><rect x="200" y="150" width="360" height="18" rx="2"/><rect x="200" y="180" width="360" height="18" rx="2"/></g>
<g class="dg-txt"><text x="220" y="44">1</text><text x="292" y="74">7</text><text x="304" y="104">8</text><text x="568" y="134">30</text><text x="568" y="164">30</text><text x="568" y="194">30</text></g>
<text class="dg-mut" x="20" y="220">Built-in expressions on the partition column prune; UDFs and other columns do not.</text>
</svg>''',
        },
        {
            'id': 'small-files',
            'title': 'Small files packed into scan tasks',
            'caption': 'From the lab: 480 files became 15 tasks; 4 compacted files became 4 tasks. Packing reduces '
                       'tasks, not the per-file costs.',
            'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="sf-t sf-d" class="dg">
<title id="sf-t">Small files and scan tasks</title>
<desc id="sf-d">480 small files are packed into 15 scan tasks, each still opening many files. After compaction, 4 files are read by 4 tasks. Both return 240000 rows.</desc>
<text class="dg-txt" x="20" y="24">480 small files</text>
<g class="dg-box">
<rect x="20" y="36" width="12" height="12"/><rect x="36" y="36" width="12" height="12"/><rect x="52" y="36" width="12" height="12"/><rect x="68" y="36" width="12" height="12"/><rect x="84" y="36" width="12" height="12"/><rect x="100" y="36" width="12" height="12"/><rect x="116" y="36" width="12" height="12"/><rect x="132" y="36" width="12" height="12"/>
<rect x="20" y="52" width="12" height="12"/><rect x="36" y="52" width="12" height="12"/><rect x="52" y="52" width="12" height="12"/><rect x="68" y="52" width="12" height="12"/><rect x="84" y="52" width="12" height="12"/><rect x="100" y="52" width="12" height="12"/><rect x="116" y="52" width="12" height="12"/><rect x="132" y="52" width="12" height="12"/></g>
<text class="dg-mut" x="156" y="58">...</text>
<rect class="dg-warn" x="220" y="36" width="160" height="28" rx="4"/><text class="dg-txt" x="230" y="55">15 tasks, ~32 files each</text>
<line class="dg-line" x1="180" y1="50" x2="220" y2="50"/>
<text class="dg-txt" x="20" y="104">4 compacted files</text>
<g class="dg-acc"><rect x="20" y="116" width="40" height="28" rx="3"/><rect x="66" y="116" width="40" height="28" rx="3"/><rect x="112" y="116" width="40" height="28" rx="3"/><rect x="158" y="116" width="40" height="28" rx="3"/></g>
<rect class="dg-acc" x="220" y="116" width="160" height="28" rx="4"/><text class="dg-txt" x="230" y="135">4 tasks, 1 file each</text>
<line class="dg-line" x1="198" y1="130" x2="220" y2="130"/>
<text class="dg-mut" x="410" y="90">same 240,000 rows</text>
</svg>''',
        },
        {
            'id': 'cache-use',
            'title': 'A query with and without cache',
            'caption': 'From the lab. The cache is filled by an action; later queries on that DataFrame read memory '
                       'instead of files.',
            'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="cu-t cu-d" class="dg">
<title id="cu-t">Cached and uncached query</title>
<desc id="cu-d">Without cache, the query reads 4 Parquet files and filters them. With cache, after an action fills it, the plan reads InMemoryTableScan and 0 files.</desc>
<text class="dg-txt" x="20" y="24">without cache</text>
<rect class="dg-box" x="20" y="34" width="130" height="30" rx="4"/><text class="dg-txt" x="30" y="54">4 Parquet files</text>
<rect class="dg-box" x="180" y="34" width="110" height="30" rx="4"/><text class="dg-txt" x="190" y="54">filter</text>
<rect class="dg-box" x="320" y="34" width="120" height="30" rx="4"/><text class="dg-txt" x="330" y="54">aggregate</text>
<g class="dg-line"><line x1="150" y1="49" x2="180" y2="49"/><line x1="290" y1="49" x2="320" y2="49"/></g>
<text class="dg-txt" x="20" y="104">with cache</text>
<rect class="dg-acc" x="20" y="114" width="270" height="30" rx="4"/><text class="dg-txt" x="30" y="134">InMemoryTableScan, 0 files</text>
<rect class="dg-box" x="320" y="114" width="120" height="30" rx="4"/><text class="dg-txt" x="330" y="134">aggregate</text>
<line class="dg-line" x1="290" y1="129" x2="320" y2="129"/>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Measure files and partitions read for small versus compacted files and for six filters on a '
                'day-partitioned table, and confirm when a cache is used.',
        'setup': '<p>Python 3.9 or later, <code>pip install pyspark==3.5.0</code>, Java 8, 11 or 17. Local mode, about '
                 'a minute; the lab writes Parquet to a temporary folder and deletes it at the end.</p>',
        'steps': [
            '<strong>Read <code>scan</code>.</strong> It reads files, table partitions and rows from the scan node of '
            'the executed plan, and the number of scan tasks.',
            '<strong>Predict</strong> the partitions read for each of the six filters in <code>pruning</code>.',
            '<strong>Run it.</strong> <code>python files_lab.py</code>.',
            '<strong>Compare</strong> 480 files against 15 tasks, and the UDF row against the dayofweek row.',
            '<strong>Check</strong> files read with and without cache. Then run the tests.',
        ],
        'code': [
            {'title': 'files_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_files/files_lab.py',
             'output': 'spark_files/files_lab'},
            {'title': 'spark_metrics.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_files/spark_metrics.py'},
            {'title': 'test_files_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_files/test_files_lab.py'},
        ],
        'verify': '''<ul>
<li>480 files, 15 scan tasks; 4 compacted files, 4 tasks; identical rows.</li>
<li>Partitions read: 1, 7 and 8 for the three partition filters; 30 for store and for the Python UDF.</li>
<li>UDF and dayofweek both return 64,000 rows.</li>
<li>Uncached: 4 files; cached: 0 files and InMemoryTableScan.</li>
</ul>''',
        'extend': '''<ul>
<li>Set <code>spark.sql.files.openCostInBytes</code> to <code>"64KB"</code> and rerun. How many scan tasks
do the 480 files need now?</li>
<li>Write the day table sorted by <code>store</code> within each partition and compare a
<code>store = 7</code> query's plan and rows output by the scan.</li>
<li>Join the day table to a small date dimension filtered to weekends and look for dynamic pruning in the plan.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-streaming-small-files',
            'title': 'A streaming sink with millions of files',
            'industry': 'IoT',
            'kind': 'Performance',
            'context': 'A streaming job wrote sensor data every minute to a partitioned Parquet table.',
            'architecture': 'Structured Streaming to object storage, partitioned by day and device type.',
            'volume': 'Illustrative: hundreds of small files per hour per partition.',
            'problem': 'Daily reports slowed from minutes to over an hour.',
            'symptoms': '<ul><li>Long time before the first task starts (listing).</li><li>Scan tasks each opening '
                        'thousands of files.</li></ul>',
            'impact': 'Reports late.',
            'investigation': '<ol><li>Count files and average size per partition.</li></ol>',
            'root_cause': 'Each micro-batch writes new small files; nothing compacts them.',
            'mitigation': 'Larger trigger intervals.',
            'solution': 'A scheduled compaction of closed partitions, or a table format with built-in compaction; '
                        'partition by day only.',
            'steps': '<ol><li>Compact yesterday nightly.</li><li>Drop the device type partition level.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Compact one closed partition',
                     'src': '''day = "2026-12-10"
src = f"s3://lake/sensor/day={day}"
df = spark.read.parquet(src)
target = max(1, len(df.inputFiles()) // 200)    # or derive it from total bytes / target file size
df.repartition(target).write.mode("overwrite").parquet(src + "_compacted")
# validate counts and checksums, then swap the folders'''},
            'alternatives': '<ul><li>Delta Lake OPTIMIZE or Iceberg rewrite_data_files.</li></ul>',
            'tradeoffs': 'Compaction costs compute and needs a safe swap.',
            'validation': 'File counts and row checksums before and after.',
            'monitoring': 'Files per partition and average file size.',
            'interview': '"Streaming creates small files by design; we compact closed partitions on a schedule."',
        },
        {
            'id': 'sc-udf-pruning',
            'title': 'A UDF that turned off partition pruning',
            'industry': 'Finance',
            'kind': 'Performance',
            'context': 'A helper function wrapped business-day logic in a Python UDF used in filters.',
            'architecture': 'Date-partitioned transaction table.',
            'volume': 'Illustrative: years of daily partitions.',
            'problem': 'Queries for one week read the whole table.',
            'symptoms': '<ul><li>PartitionFilters empty in the plan.</li></ul>',
            'impact': 'Slow queries and high scan cost.',
            'investigation': '<ol><li>Read the scan node: all partitions read.</li></ol>',
            'root_cause': 'Python UDFs cannot be evaluated during planning.',
            'mitigation': 'Add an explicit date range filter alongside the UDF.',
            'solution': 'Use built-in date functions or a join to a calendar table; keep a literal date range '
                        'filter.',
            'steps': '<ol><li>Rewrite with built-ins.</li><li>Check partitions read.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Range filter plus calendar join',
                     'src': '''week = tx.filter(F.col("day").between("2026-12-07", "2026-12-13"))   # prunes
business = week.join(F.broadcast(calendar.filter("is_business_day")), "day")'''},
            'alternatives': '<ul><li>Precomputed business-day column.</li></ul>',
            'tradeoffs': 'A calendar table to maintain.',
            'validation': 'Partitions read equals days in range.',
            'monitoring': 'Partitions read per query.',
            'interview': '"The UDF hid the partition filter. A literal range plus a calendar join restored pruning."',
        },
        {
            'id': 'sc-overpartitioned',
            'title': 'Partitioned by customer',
            'industry': 'SaaS',
            'kind': 'Design review',
            'context': 'A table was partitioned by customer ID so per-customer queries would be fast.',
            'architecture': 'Parquet on object storage.',
            'volume': 'Illustrative: hundreds of thousands of customers, most with little data.',
            'problem': 'Every cross-customer query was slow; writes created huge numbers of files.',
            'symptoms': '<ul><li>Hundreds of thousands of folders.</li></ul>',
            'impact': 'Slow analytics; high listing costs.',
            'investigation': '<ol><li>Partition count and sizes.</li></ol>',
            'root_cause': 'High-cardinality partition column.',
            'mitigation': 'None short of rewriting.',
            'solution': 'Partition by date; sort or cluster by customer within partitions so statistics skip data; '
                        'consider bucketing or table-format clustering.',
            'steps': '<ol><li>Rewrite the table.</li><li>Verify per-customer queries.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Partition by date, sort by customer',
                     'src': '''(events.repartition("event_date")
       .sortWithinPartitions("customer_id")
       .write.partitionBy("event_date").parquet("s3://lake/events_v2"))'''},
            'alternatives': '<ul><li>Bucketing by customer.</li></ul>',
            'tradeoffs': 'Per-customer queries rely on statistics, not folders.',
            'validation': 'Rows skipped per query.',
            'monitoring': 'Partition counts and sizes.',
            'interview': '"Partition by what queries filter on with low cardinality; cluster by the rest."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['pruning'], 'format': 'Conceptual',
         'q': 'What is partition pruning?',
         'hint': 'Folders.',
         'solution': 'Skipping whole partition folders whose values cannot match a filter on the partition column.',
         'why': 'Reads less data.', 'alternatives': 'Row-group skipping.', 'mistakes': 'Filtering on other columns.',
         'interview': 'Skip folders using partition filters.', 'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['small-files'], 'format': 'Conceptual',
         'q': 'Why are small files slow?',
         'hint': 'Per-file costs.',
         'solution': 'Each file has fixed costs: listing, opening, reading footers and metadata, scheduling. Many '
                     'small files multiply these costs for the same data.',
         'why': 'Overhead dominates.', 'alternatives': 'Compaction.', 'mistakes': 'Ignoring file counts.',
         'interview': 'Fixed per-file costs.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['cache'], 'format': 'Conceptual',
         'q': 'How do you confirm a query uses a cache?',
         'hint': 'Plan.',
         'solution': 'The plan shows InMemoryTableScan; the Storage tab shows cached partitions.',
         'why': 'cache() is lazy and plans can differ.', 'alternatives': 'getRDDStorageInfo.',
         'mistakes': 'Assuming cache() caches immediately.', 'interview': 'InMemoryTableScan in the plan.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['pushdown'], 'format': 'Conceptual',
         'q': 'What is the difference between partition pruning and filter pushdown?',
         'hint': 'Folders vs row groups.',
         'solution': 'Pruning skips partition folders using partition column filters; pushdown passes filters on '
                     'data columns to the reader, which skips row groups by statistics.',
         'why': 'Both reduce reads.', 'alternatives': 'Data skipping indexes in table formats.',
         'mistakes': 'Expecting pushdown to skip files without useful statistics.',
         'interview': 'Folders versus row groups.', 'related': ['#concepts']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['udf'], 'format': 'Debugging',
         'q': 'Why did the Python UDF filter on day read all 30 partitions?',
         'hint': 'Planning time.',
         'solution': 'Spark cannot evaluate Python functions during planning, so it cannot decide which '
                     'partitions match; it reads all and filters rows.',
         'why': 'Pruning happens before execution.', 'alternatives': 'Built-in date functions.',
         'mistakes': 'Wrapping simple logic in UDFs.', 'interview': 'UDFs block pruning.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['packing'], 'format': 'Conceptual',
         'q': 'Why did 480 files produce 15 scan tasks?',
         'hint': 'openCostInBytes.',
         'solution': 'Spark packs files into splits up to a maximum size computed from maxPartitionBytes, '
                     'openCostInBytes and parallelism, counting each file as its size plus the open cost.',
         'why': 'Fewer tasks.', 'alternatives': 'Compaction.', 'mistakes': 'Thinking packing removes file costs.',
         'interview': 'Small files are packed into tasks.', 'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['partitioning'], 'format': 'Architecture design',
         'q': 'How do you choose a partition column?',
         'hint': 'Filters and cardinality.',
         'solution': 'A column most queries filter on, with modest cardinality, so partitions stay large; usually a '
                     'date. Cluster or sort by other filter columns within partitions.',
         'why': 'Balance pruning against file counts.', 'alternatives': 'Bucketing.',
         'mistakes': 'High-cardinality partitions.', 'interview': 'Filtered, low cardinality, large partitions.',
         'related': ['#scenarios']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['compaction'], 'format': 'PySpark',
         'q': 'Write a compaction of a folder into 4 files and a check that contents are unchanged.',
         'hint': 'Order-independent checksum.',
         'solution': 'Read, repartition(4), write to a new path, compare counts and a sum of row hashes, then swap.',
         'output': 'The lab: 480 files compacted to 4, identical rows: True.',
         'why': 'Safe compaction.', 'alternatives': 'Table-format compaction.', 'mistakes': 'Overwriting the source in '
                                                                                         'place.',
         'interview': 'Write new, validate, swap.', 'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['dpp'], 'format': 'Conceptual',
         'q': 'What is dynamic partition pruning?',
         'hint': 'Join.',
         'solution': 'At run time, Spark uses the join keys that survive a filter on a dimension to prune partitions '
                     'of a partitioned fact table joined on the partition column.',
         'why': 'Filters on dimensions prune facts.', 'alternatives': 'Explicit filters.',
         'mistakes': 'Joining on non-partition columns.', 'interview': 'Prune facts using dimension filters.',
         'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['cache'], 'format': 'Technology selection',
         'q': 'Cache or write an intermediate table?',
         'hint': 'Reuse scope.',
         'solution': 'Cache for reuse within one application when it fits memory; write a table for reuse across '
                     'applications, for large data, or for recovery points.',
         'why': 'Caches disappear with the application.', 'alternatives': 'checkpoint().',
         'mistakes': 'Caching for cross-job reuse.', 'interview': 'Cache in-app, persist across apps.',
         'related': ['#concepts']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['listing'], 'format': 'Debugging',
         'q': 'A query spends minutes before the first task runs. What do you suspect?',
         'hint': 'Driver work.',
         'solution': 'File listing and metadata on a table with very many files or partitions, often in object '
                     'storage. Compact, reduce partitions, or use a table format with a file manifest.',
         'why': 'Listing runs before scheduling.', 'alternatives': 'Partition discovery caching.',
         'mistakes': 'Looking only at task metrics.', 'interview': 'Listing cost from too many files.',
         'related': ['#scenarios']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['sorting'], 'format': 'Architecture design',
         'q': 'How does sorting within partitions help filter pushdown?',
         'hint': 'Min and max.',
         'solution': 'Sorted data gives row groups narrow min and max ranges, so statistics can exclude most row '
                     'groups for a selective filter.',
         'why': 'Statistics only help when ranges are narrow.', 'alternatives': 'Z-ordering in table formats.',
         'mistakes': 'Random order.', 'interview': 'Sort for useful statistics.',
         'related': ['advanced-spark-pyspark/catalyst-tungsten-plans']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['policy'], 'format': 'Architecture design',
         'q': 'Write a file-layout standard for a data lake.',
         'hint': 'Size, partitioning, compaction, monitoring.',
         'solution': 'File size targets; partition columns by query patterns with cardinality limits; sorting or '
                     'clustering within partitions; scheduled compaction; table formats for metadata; monitoring of '
                     'files per partition and partitions read per query.',
         'why': 'Layout decides read cost.', 'alternatives': 'Per-team choices.', 'mistakes': 'No compaction.',
         'interview': 'Size, partition, cluster, compact, monitor.', 'related': ['#scenarios']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['cost'], 'format': 'Open-ended',
         'q': 'How would you estimate the saving from fixing pruning on a large table?',
         'hint': 'Bytes read.',
         'solution': 'Compare bytes and files read per query before and after across real query logs; multiply by '
                     'query frequency and compute cost per byte or per node-hour; validate on a sample.',
         'why': 'Scan cost is proportional to bytes read in most engines.', 'alternatives': 'Benchmarks.',
         'mistakes': 'Estimating from one query.', 'interview': 'Measure bytes read from logs.',
         'related': ['advanced-spark-pyspark/benchmarking-cost-optimisation']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['streaming'], 'format': 'Open-ended',
         'q': 'Design compaction for a table written by a streaming job.',
         'hint': 'Closed partitions and safe swaps.',
         'solution': 'Compact only closed partitions; use a table format\'s atomic rewrite or write-then-swap with '
                     'validation; schedule after late-data windows; monitor file counts; avoid conflicting with '
                     'active writers.',
         'why': 'Streaming creates small files continuously.', 'alternatives': 'Larger triggers.',
         'mistakes': 'Compacting the partition being written.', 'interview': 'Closed partitions, atomic rewrites.',
         'related': ['#scenarios']},
    ],
    'mistakes': [
        {'title': 'UDFs in partition filters', 'why': 'Block pruning.', 'detect': 'All partitions read.',
         'instead': 'Built-in expressions or calendar joins.', 'caveat': 'None.'},
        {'title': 'High-cardinality partition columns', 'why': 'Many small partitions and files.',
         'detect': 'Huge partition counts.', 'instead': 'Date partitions plus clustering.', 'caveat': 'None.'},
        {'title': 'No compaction for streaming tables', 'why': 'Files accumulate.', 'detect': 'Files per partition '
                                                                                           'rising.',
         'instead': 'Scheduled compaction.', 'caveat': 'None.'},
        {'title': 'Caching everything', 'why': 'Memory competition.', 'detect': 'Storage tab full; spills.',
         'instead': 'Cache reused data only.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Read less data with these choices.',
        'rows': [
            ('Queries filter by date', 'Partition by date', 'Pruning.'),
            ('Selective filters on another column', 'Sort or cluster within partitions', 'Row-group skipping.'),
            ('Many small files', 'Compaction or table-format optimise', 'Fewer per-file costs.'),
            ('Reuse within one application', 'cache() after filtering', 'Avoids rereading.'),
            ('Reuse across applications', 'Intermediate table', 'Caches end with the app.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Partitions read for day = one date in the lab:', 'options': ['0', '1', '7', '30'], 'answer': 1,
             'explain': 'Pruned.', 'topic': 'Pruning'},
            {'q': 'Partitions read for a Python UDF on day:', 'options': ['1', '8', '15', '30'], 'answer': 3,
             'explain': 'No pruning.', 'topic': 'UDF'},
            {'q': 'Scan tasks for 480 small files:', 'options': ['4', '15', '240', '480'], 'answer': 1,
             'explain': 'Packing.', 'topic': 'Small files'},
            {'q': 'A cached query plan shows:', 'options': ['FileScan', 'InMemoryTableScan', 'Exchange', 'Sort'],
             'answer': 1, 'explain': 'Cache read.', 'topic': 'Cache'},
            {'q': 'A good partition column has:', 'options': ['Unique values', 'Modest cardinality and is filtered '
                                                                               'on', 'Random values', 'Nulls'],
             'answer': 1, 'explain': 'Large partitions, used filters.', 'topic': 'Design'},
            {'q': 'Filters on non-partition columns can still skip:', 'options': ['Folders', 'Row groups', 'Nothing',
                                                                                 'Executors'], 'answer': 1,
             'explain': 'Statistics.', 'topic': 'Pushdown'},
        ],
        'assignment': '<p>For one table, measure files per partition, average file size and partitions read by its '
                      'five most frequent queries; propose a layout change with compaction, and validate it on a copy '
                      'with checksums and measured reads.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: measurements 4, design 3, validation 3. Pass: 4 of 6 and 7 '
                   'of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Partition by filtered, low-cardinality columns.', 'UDFs block pruning.', 'Small files are packed '
                  'but still costly.', 'Compact with validation.', 'Cache within an app; check InMemoryTableScan.'],
        'terms': [('Partition pruning', 'Skipping folders by partition filters.'), ('Pushdown', 'Filters passed to '
                                                                                               'the reader.'),
                  ('Compaction', 'Rewriting many small files as fewer large ones.'),
                  ('openCostInBytes', 'Estimated cost of opening a file.'),
                  ('DPP', 'Dynamic partition pruning.')],
        'configs': [('spark.sql.files.maxPartitionBytes', '128MB (default)', 'Max split size'),
                    ('spark.sql.files.openCostInBytes', '4MB (default)', 'File open cost in packing'),
                    ('spark.sql.optimizer.dynamicPartitionPruning.enabled', 'true (default)', 'DPP'),
                    ('spark.sql.parquet.filterPushdown', 'true (default)', 'Parquet pushdown')],
        'practices': ['Target large files.', 'Compact closed partitions.', 'Built-in date functions in filters.',
                      'Unpersist caches.'],
        'talking': ['Layout decides read cost.', 'UDFs hide filters.', 'Caches do not outlive applications.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Performance Tuning (file reads, caching)',
         'url': 'https://spark.apache.org/docs/3.5.0/sql-performance-tuning.html', 'version': 'Spark 3.5.0',
         'note': 'maxPartitionBytes, openCostInBytes, caching data in memory.'},
        {'title': 'Apache Spark 3.5: Parquet Files (partition discovery)',
         'url': 'https://spark.apache.org/docs/3.5.0/sql-data-sources-parquet.html', 'version': 'Spark 3.5.0',
         'note': 'Partitioned layouts, filter pushdown settings.'},
        {'title': 'PySpark 3.5 API: DataFrameWriter.partitionBy',
         'url': 'https://spark.apache.org/docs/3.5.0/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrameWriter.partitionBy.html',
         'version': 'PySpark 3.5.0', 'note': 'Writing partitioned tables.'},
    ],
}
