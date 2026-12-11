"""Chapter: Catalyst, Tungsten and reading physical plans (Module 2, Advanced Apache Spark and PySpark).

Written from the Apache Spark 3.5 documentation and general practice; explanations, code, examples and diagrams
are original. Lab code: tools/course_code/spark_plans, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'catalyst-tungsten-plans',
    'title': 'Catalyst, Tungsten and Reading Physical Plans',
    'description': 'Read Spark plans: column pruning, constant folding, predicate pushdown, '
                   'row-group skipping, Python UDF costs and whole-stage code generation, measured.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Apache Spark 3.5. Lab tested with PySpark 3.5.0, Python 3.10 and Java 8 in local mode.',
    'lab_minutes': 55,
    'prerequisites': [
        'Spark architecture and execution (previous chapter).',
        'Parquet basics: columnar files with row groups and column statistics.',
    ],
    'objectives': [
        'Name the stages from DataFrame code to running tasks: analysis, logical optimisation, physical planning, '
        'code generation.',
        'Read a physical plan and find scans, pushed filters, read schemas, exchanges and Python evaluation nodes.',
        'Explain why pushed filters save more when data is laid out by the filter column.',
        'Show why a Python UDF blocks pushdown and code generation, and what to use instead.',
        'Use explain modes to check an optimisation instead of assuming it happened.',
    ],
    'why': '<p>Spark rewrites your query before it runs it. Most of the time the rewrites help: unused columns are '
           'not read, filters move to the data source, operators fuse into compiled code. Sometimes your code stops '
           'them: one Python UDF in a filter can turn a scan of 5,730 rows into a scan of every row. The physical '
           'plan shows exactly which rewrites happened.</p>'
           '<p>Reading plans is the core diagnostic skill for Spark performance. This chapter reads them with you '
           'and measures, from Spark\'s own metrics, what each optimisation saved.</p>',
    'roles': ['Senior Data Engineer', 'Big Data Engineer', 'Analytics Engineer', 'Data Platform Engineer'],
    'outcomes': [
        'Measured pushdown: 5,730 of 200,000 rows scanned when data is sorted by the filter column; all 200,000 '
        'when it is not, or when the filter is a Python UDF.',
        'A plan-reading checklist you can apply to any slow query.',
        'Clear rules for when a UDF is acceptable.',
    ],
    'concepts': {
        'simple': '''
<p>When you write DataFrame or SQL code, Spark does not run it as written. The <strong>Catalyst</strong>
optimiser first builds a plan and improves it:</p>
<ul>
<li><strong>Column pruning:</strong> only the columns you use are read. In the lab, selecting 2 of 6 columns makes
the Parquet scan read only those 2.</li>
<li><strong>Constant folding:</strong> <code>1000 * 900</code> becomes <code>900000</code> once, before any row is
processed.</li>
<li><strong>Predicate pushdown:</strong> filters move as close to the data as possible, into the file reader when it
supports them.</li>
</ul>
<p><strong>Tungsten</strong> is the name for Spark's execution engine work: a compact binary row format, memory
managed by Spark rather than as Java objects, and <strong>whole-stage code generation</strong>, which compiles a
chain of operators into one Java function.</p>
<p>You see the result with <code>df.explain()</code>.</p>''',
        'intermediate': '''
<p><strong>The phases.</strong> Spark parses your code into an unresolved logical plan, resolves names against the
catalogue (analysis), applies rule-based rewrites (logical optimisation), chooses physical operators such as which
join algorithm to use (physical planning), and generates code for each stage.</p>
<p><strong><code>explain</code> modes.</strong> <code>df.explain()</code> prints the physical plan;
<code>explain("extended")</code> adds the logical plans; <code>explain("formatted")</code> gives a numbered
operator list with details underneath, which is the easiest to read; <code>explain("codegen")</code> shows
generated code; <code>explain("cost")</code> adds statistics where available.</p>
<p><strong>Reading a scan node.</strong> In a Parquet scan look for:</p>
<ul>
<li><code>ReadSchema</code>: the columns actually read.</li>
<li><code>PushedFilters</code>: filters handed to the reader. The lab shows
<code>[IsNotNull(id), GreaterThanOrEqual(id,195000)]</code>.</li>
<li><code>PartitionFilters</code>: filters on partition columns that remove whole directories.</li>
</ul>
<p><strong>Pushed does not mean free.</strong> Parquet uses each row group's minimum and maximum to skip groups
that cannot match. In the lab, with data sorted by <code>id</code>, the scan returns 5,730 rows for a filter that
keeps 5,000. The same filter on data in random order scans all 200,000 rows, because every row group contains
some high ids. Spark still applies the Filter after the scan, which is why the scan count is above 5,000.</p>''',
        'advanced': '''
<p><strong>Python UDFs are opaque.</strong> Catalyst cannot see inside a Python function, so it cannot push it into
the scan, reorder it or fold it. Rows are serialised, sent to a Python worker process, evaluated and sent back
(<code>BatchEvalPython</code> in the plan). In the lab the UDF version of the same filter scans 200,000 rows and
pushes nothing. It also splits whole-stage code generation: 3 generated blocks instead of 2.</p>
<p><strong>Alternatives, in order of preference:</strong> built-in functions in <code>pyspark.sql.functions</code>
(fully optimisable); SQL expressions; vectorised pandas UDFs (<code>ArrowEvalPython</code>; still opaque to the
optimiser but much cheaper per row than row-at-a-time Python UDFs); Scala or Java UDFs for logic that must be
custom and fast.</p>
<p><strong>Filters through joins.</strong> A filter written after a join on a column from one side is pushed below
the join (predicate pushdown through joins). In the lab, filtering <code>channel = 'web'</code> after the join
means only 66,667 of 200,000 transaction rows are shuffled. Rules like this are why writing filters "late" is
usually harmless, unless a UDF or a non-deterministic expression stops the optimiser.</p>
<p><strong>Cost-based optimisation</strong> (<code>spark.sql.cbo.enabled</code>, off by default) uses table and
column statistics from <code>ANALYZE TABLE</code> to choose join order and build sides. Adaptive Query Execution
re-plans at run time from shuffle statistics and is covered later in this module.</p>''',
        'architect': '''
<p><strong>Data layout decides how much pushdown saves.</strong> The optimiser can only skip what the storage lets
it skip. Sorting or clustering data by commonly filtered columns (and, in table formats, Z-ordering or liquid
clustering) makes row-group and file statistics selective. Choose those columns from real query filters.</p>
<p><strong>Standards for teams:</strong></p>
<ul>
<li>Built-in functions first; a Python UDF needs a reason in code review.</li>
<li>Check plans of important jobs into the repository, or assert on them in tests (the lab's tests assert that
pushdown happened), so a later change that removes pushdown is caught.</li>
<li>Avoid non-deterministic expressions and UDFs in join and filter conditions on large tables.</li>
</ul>
<p><strong>Catalyst works only with what it can see.</strong> Data read through custom readers, RDD code, or
<code>collect</code>-and-rebuild patterns loses optimisation. Keep pipelines in the DataFrame or SQL API end to
end where possible.</p>''',
    },
    'diagrams': [
        {
            'id': 'catalyst-phases',
            'title': 'From code to generated stages',
            'caption': 'Catalyst plans and rewrites; Tungsten executes. Each arrow is a place where your code can help '
                       'or block the next step.',
            'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="cp2-t cp2-d" class="dg">
<title id="cp2-t">Catalyst and Tungsten phases</title>
<desc id="cp2-d">DataFrame or SQL code becomes an unresolved logical plan, then an analysed plan using the catalogue, then an optimised logical plan by rules, then a physical plan with chosen operators, then whole-stage generated code that runs as tasks.</desc>
<g class="dg-box"><rect x="10" y="40" width="100" height="56" rx="4"/><rect x="130" y="40" width="100" height="56" rx="4"/><rect x="250" y="40" width="110" height="56" rx="4"/><rect x="380" y="40" width="110" height="56" rx="4"/></g>
<rect class="dg-acc" x="510" y="40" width="120" height="56" rx="4"/>
<g class="dg-txt"><text x="60" y="64" text-anchor="middle">code</text><text x="180" y="64" text-anchor="middle">analysed</text><text x="305" y="64" text-anchor="middle">optimised</text><text x="435" y="64" text-anchor="middle">physical</text><text x="570" y="64" text-anchor="middle">generated</text></g>
<g class="dg-mut"><text x="60" y="84" text-anchor="middle">DataFrame, SQL</text><text x="180" y="84" text-anchor="middle">names resolved</text><text x="305" y="84" text-anchor="middle">prune, fold, push</text><text x="435" y="84" text-anchor="middle">join type, scans</text><text x="570" y="84" text-anchor="middle">Java per stage</text></g>
<g class="dg-line"><line x1="110" y1="68" x2="130" y2="68"/><line x1="230" y1="68" x2="250" y2="68"/><line x1="360" y1="68" x2="380" y2="68"/><line x1="490" y1="68" x2="510" y2="68"/></g>
<text class="dg-mut" x="10" y="25">Catalyst (planning, on the driver)</text><text class="dg-mut" x="510" y="25">Tungsten</text>
<text class="dg-mut" x="10" y="130">A Python UDF is a black box to every step after "analysed".</text>
</svg>''',
        },
        {
            'id': 'row-groups',
            'title': 'Why sorted data makes pushdown pay',
            'caption': 'From the lab: the same pushed filter scans 5,730 rows when the file is in id order and all '
                       '200,000 when ids are scattered across row groups.',
            'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="rg2-t rg2-d" class="dg">
<title id="rg2-t">Row-group statistics with sorted and unsorted data</title>
<desc id="rg2-d">Sorted file: each row group covers a narrow id range, so only the last group overlaps id at least 195000 and is read. Unsorted file: every row group covers nearly the full id range, so every group must be read.</desc>
<text class="dg-txt" x="20" y="30">sorted by id</text>
<g class="dg-box"><rect x="150" y="15" width="70" height="26" rx="3"/><rect x="225" y="15" width="70" height="26" rx="3"/><rect x="300" y="15" width="70" height="26" rx="3"/><rect x="375" y="15" width="70" height="26" rx="3"/></g>
<rect class="dg-acc" x="450" y="15" width="70" height="26" rx="3"/>
<g class="dg-mut"><text x="155" y="33">0..39k</text><text x="230" y="33">39k..</text><text x="305" y="33">..</text><text x="380" y="33">..</text><text x="455" y="33">..199k</text></g>
<text class="dg-mut" x="530" y="33">5,730 read</text>
<text class="dg-txt" x="20" y="100">random order</text>
<g class="dg-acc"><rect x="150" y="85" width="70" height="26" rx="3"/><rect x="225" y="85" width="70" height="26" rx="3"/><rect x="300" y="85" width="70" height="26" rx="3"/><rect x="375" y="85" width="70" height="26" rx="3"/><rect x="450" y="85" width="70" height="26" rx="3"/></g>
<g class="dg-mut"><text x="155" y="103">0..199k</text><text x="230" y="103">0..199k</text><text x="305" y="103">0..199k</text><text x="380" y="103">0..199k</text><text x="455" y="103">0..199k</text></g>
<text class="dg-mut" x="530" y="103">200,000 read</text>
<text class="dg-mut" x="20" y="150">Filter: id &gt;= 195000. Highlighted row groups overlap the range and must be read.</text>
<text class="dg-mut" x="20" y="170">Row-group ranges are schematic; the counts are measured.</text>
</svg>''',
        },
        {
            'id': 'udf-cost',
            'title': 'Built-in expression versus Python UDF',
            'caption': 'Same result, 5,000 rows. The built-in filter is pushed into the scan; the UDF forces a full '
                       'scan and a round trip to Python.',
            'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="ud-t ud-d" class="dg">
<title id="ud-t">Plans with a built-in filter and a Python UDF filter</title>
<desc id="ud-d">Built-in: Parquet scan with pushed filter returns 5730 rows, filter keeps 5000, inside generated code. UDF: Parquet scan with no pushed filters returns 200000 rows, rows go to BatchEvalPython in a Python worker and back, filter keeps 5000.</desc>
<text class="dg-txt" x="20" y="30">built-in</text>
<rect class="dg-acc" x="120" y="12" width="200" height="30" rx="4"/><text class="dg-txt" x="130" y="32">Scan, PushedFilters</text>
<rect class="dg-box" x="350" y="12" width="120" height="30" rx="4"/><text class="dg-txt" x="360" y="32">Filter</text>
<text class="dg-mut" x="490" y="32">5,730 to 5,000</text>
<line class="dg-line" x1="320" y1="27" x2="350" y2="27"/>
<text class="dg-txt" x="20" y="110">Python UDF</text>
<rect class="dg-warn" x="120" y="92" width="200" height="30" rx="4"/><text class="dg-txt" x="130" y="112">Scan, PushedFilters []</text>
<rect class="dg-warn" x="350" y="92" width="120" height="30" rx="4"/><text class="dg-txt" x="360" y="112">BatchEvalPython</text>
<rect class="dg-box" x="350" y="135" width="120" height="30" rx="4"/><text class="dg-txt" x="360" y="155">Python worker</text>
<text class="dg-mut" x="490" y="112">200,000 to 5,000</text>
<g class="dg-line"><line x1="320" y1="107" x2="350" y2="107"/><line x1="410" y1="122" x2="410" y2="135"/></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Write the same data twice (sorted and unsorted), then measure column pruning, constant folding, '
                'predicate pushdown, row-group skipping, a Python UDF\'s cost, filter pushdown through a join and '
                'whole-stage code generation.',
        'setup': '<p>Python 3.9 or later, <code>pip install pyspark==3.5.0</code>, and Java 8, 11 or 17. Runs in '
                 'local mode; temporary Parquet files are written to your temp folder and removed afterwards. '
                 '<code>spark_metrics.py</code> reads row and file counts from the executed plan. It sets '
                 '<code>PYSPARK_PYTHON</code> to the running interpreter so Python UDF workers use the same Python '
                 'version as the driver.</p>',
        'steps': [
            '<strong>Read <code>write_data</code>.</strong> The same 200,000 rows are written sorted by id and in '
            'scrambled order, with small (64 KB) row groups.',
            '<strong>Run it.</strong> <code>python plans_lab.py</code> (under a minute locally).',
            '<strong>Pruning and folding.</strong> Compare the two ReadSchema lines; confirm 1000 * 900 was folded.',
            '<strong>Pushdown.</strong> Same PushedFilters on both copies; 5,730 rows scanned versus 200,000.',
            '<strong>UDF.</strong> Same result, no pushed filters, BatchEvalPython, 200,000 rows scanned.',
            '<strong>Join.</strong> The filter written after the join was moved below it: 66,667 transaction rows '
            'shuffled, not 200,000.',
            '<strong>Explore.</strong> Call <code>explain("formatted")</code> on each query in a shell. Then run '
            '<code>python -m unittest test_plans_lab.py</code>.',
        ],
        'code': [
            {'title': 'plans_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_plans/plans_lab.py',
             'output': 'spark_plans/plans_lab'},
            {'title': 'spark_metrics.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_plans/spark_metrics.py'},
            {'title': 'test_plans_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_plans/test_plans_lab.py'},
        ],
        'verify': '''<ul>
<li>ReadSchema with two columns: <code>struct&lt;id:bigint,amount:double&gt;</code>.</li>
<li>Sorted copy: 5,730 rows scanned, 5,000 returned. Unsorted: 200,000 scanned, 5,000 returned.</li>
<li>UDF: PushedFilters [], BatchEvalPython present, 200,000 scanned.</li>
<li>Join: filter below the join; 71,667 rows shuffled (66,667 + 5,000 accounts).</li>
<li>Code generation blocks: 2 without the UDF, 3 with it.</li>
</ul>''',
        'extend': '''<ul>
<li>Rewrite the UDF as a vectorised pandas UDF. Which plan node replaces BatchEvalPython, and is the filter
pushed?</li>
<li>Write the sorted copy with the default row-group size (128 MB). How many rows does the sorted scan read now,
and why?</li>
<li>Partition the data by <code>channel</code> and filter on it. Find PartitionFilters in the plan.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-udf-scan',
            'title': 'A "small" date filter that read the whole table',
            'industry': 'Retail',
            'kind': 'Performance',
            'context': 'A team parsed event timestamps with a Python UDF and filtered on the result for yesterday.',
            'architecture': 'Spark reading Parquet sorted by event time.',
            'volume': 'Illustrative: years of events, one day needed.',
            'problem': 'The daily job read every file.',
            'symptoms': '<ul><li>PushedFilters empty; BatchEvalPython in the plan; input size equals table size.'
                        '</li></ul>',
            'impact': 'Long run times and storage request costs.',
            'investigation': '<ol><li>Read the physical plan.</li><li>Find the UDF in the filter.</li></ol>',
            'root_cause': 'The optimiser cannot push a Python UDF into the scan.',
            'mitigation': 'Add a filter on the raw timestamp column alongside the UDF.',
            'solution': 'Replace the UDF with built-in functions (to_timestamp, date_trunc) and filter on the stored '
                        'column so the predicate is pushed.',
            'steps': '<ol><li>Rewrite with built-ins.</li><li>Assert PushedFilters in a test.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Built-ins instead of a parsing UDF',
                     'src': '''from pyspark.sql import functions as F

day = F.lit("2026-12-09").cast("date")
events.filter((F.col("event_ts") >= day) & (F.col("event_ts") < F.date_add(day, 1)))'''},
            'alternatives': '<ul><li>Store a parsed, partitioned date column.</li></ul>',
            'tradeoffs': 'Built-ins can be less flexible than Python, but are optimisable.',
            'validation': 'Input bytes drop to one day; plan shows the pushed filter.',
            'monitoring': 'Plan assertions in tests.',
            'interview': '"A Python UDF in the filter blocked pushdown, so every file was read. Built-in functions '
                         'restored pushdown."',
        },
        {
            'id': 'sc-unsorted-pushdown',
            'title': 'Pushdown in the plan, but no files skipped',
            'industry': 'Telecommunications',
            'kind': 'Data layout',
            'context': 'Queries filtered by customer, and the plan showed the customer filter pushed.',
            'architecture': 'Parquet files written in ingestion order.',
            'volume': 'Illustrative: billions of rows.',
            'problem': 'Each lookup still read most of the table.',
            'symptoms': '<ul><li>PushedFilters present; rows scanned near the table size.</li></ul>',
            'impact': 'Slow lookups.',
            'investigation': '<ol><li>Compare scan output rows with result rows.</li><li>Inspect row-group '
                             'min and max for customer id.</li></ol>',
            'root_cause': 'Every row group contained a wide range of customer ids, so statistics could not exclude '
                          'any.',
            'mitigation': 'None quick.',
            'solution': 'Cluster the data by customer id (sort within files, or Z-order or liquid clustering in a '
                        'table format) so row groups cover narrow ranges.',
            'steps': '<ol><li>Rewrite with clustering.</li><li>Measure rows scanned before and after.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Cluster before writing',
                     'src': '''(calls.repartitionByRange(200, "customer_id")
      .sortWithinPartitions("customer_id")
      .write.mode("overwrite").parquet(path))'''},
            'alternatives': '<ul><li>Bloom filter indexes where supported.</li></ul>',
            'tradeoffs': 'Clustering costs a sort at write time.',
            'validation': 'Rows scanned close to rows returned.',
            'monitoring': 'Scan selectivity for key queries.',
            'interview': '"Pushdown was happening but statistics could not exclude anything. Clustering by the filter '
                         'column made it effective."',
        },
        {
            'id': 'sc-plan-regression',
            'title': 'A refactor that silently removed pruning',
            'industry': 'Finance',
            'kind': 'Regression',
            'context': 'A helper function was changed to select("*") before passing data on.',
            'architecture': 'Wide Parquet tables (hundreds of columns).',
            'volume': 'Illustrative: hundreds of columns, few used.',
            'problem': 'Jobs read many times more data after the refactor.',
            'symptoms': '<ul><li>ReadSchema lists every column.</li></ul>',
            'impact': 'Cost and run time increases.',
            'investigation': '<ol><li>Diff the physical plans before and after.</li></ol>',
            'root_cause': 'The helper materialised all columns through a cache before the select.',
            'mitigation': 'Revert.',
            'solution': 'Select needed columns before caching; add a test asserting ReadSchema for critical jobs.',
            'steps': '<ol><li>Fix the helper.</li><li>Add plan tests.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Assert on the plan in a test',
                     'src': '''plan = df._jdf.queryExecution().executedPlan().toString()
assert "ReadSchema: struct<account_id:string,amount:decimal(18,2)>" in plan'''},
            'alternatives': '<ul><li>Compare input bytes in CI on sample data.</li></ul>',
            'tradeoffs': 'Plan tests depend on Spark version strings.',
            'validation': 'ReadSchema back to the needed columns.',
            'monitoring': 'Input bytes per run.',
            'interview': '"Caching before selecting stopped column pruning. We fixed the order and added plan '
                         'assertions."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['catalyst'], 'format': 'Conceptual',
         'q': 'Name three optimisations Catalyst applies without being asked.',
         'hint': 'Columns, constants, filters.',
         'solution': 'Column pruning, constant folding and predicate pushdown (also filter combination and pushdown '
                     'through joins).',
         'why': 'They reduce data read and work done.', 'alternatives': 'Cost-based join reordering when enabled.',
         'mistakes': 'Hand-optimising what Catalyst already does.', 'interview': 'Prune, fold, push.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['explain'], 'format': 'Multiple choice',
         'q': 'Which explain mode gives a numbered operator list with details, easiest to read?',
         'options': ['simple', 'extended', 'formatted', 'codegen'], 'answer': 2, 'hint': 'Spark 3.',
         'solution': 'explain("formatted").', 'why': 'Separates the tree from operator details.',
         'alternatives': 'extended for logical plans.', 'mistakes': 'Only reading the simple plan.',
         'interview': 'formatted for reading, extended for rewrites.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['scan'], 'format': 'Conceptual',
         'q': 'What do ReadSchema and PushedFilters in a Parquet scan tell you?',
         'hint': 'Columns and filters.',
         'solution': 'ReadSchema lists the columns read; PushedFilters lists filters handed to the reader to skip '
                     'row groups.',
         'why': 'They show pruning and pushdown.', 'alternatives': 'PartitionFilters for partition columns.',
         'mistakes': 'Assuming pushed means rows were skipped.', 'interview': 'Columns read, filters pushed.',
         'related': ['#diagrams']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['tungsten'], 'format': 'Conceptual',
         'q': 'What is whole-stage code generation?',
         'hint': 'Fusing operators.',
         'solution': 'Spark compiles a chain of operators in a stage into one Java function, avoiding per-row '
                     'virtual calls between operators.',
         'why': 'Less overhead per row.', 'alternatives': 'Vectorised columnar execution in some engines.',
         'mistakes': 'Thinking it changes results.', 'interview': 'Operators fused into generated code.',
         'related': ['#concepts']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['pushdown'], 'format': 'Debugging',
         'q': 'The filter is in PushedFilters, but the scan still returns all rows. Why?',
         'hint': 'Row-group statistics.',
         'solution': 'Every row group\'s min and max range overlaps the filter, usually because data is not '
                     'ordered by that column. In the lab: 200,000 rows scanned unsorted versus 5,730 sorted.',
         'why': 'Readers skip only groups whose statistics exclude the filter.',
         'alternatives': 'Bloom filters, partitioning, clustering.', 'mistakes': 'Blaming Spark instead of layout.',
         'interview': 'Pushdown needs selective statistics.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['udf'], 'format': 'Debugging',
         'q': 'You see BatchEvalPython and PushedFilters [] in a plan. What happened and what do you change?',
         'hint': 'Python UDF in a filter.',
         'solution': 'A Python UDF is evaluated row by row in Python and cannot be pushed down. Replace it with '
                     'built-in functions; if impossible, a pandas UDF, and add a pushable filter on raw columns.',
         'why': 'The optimiser cannot inspect Python code.', 'alternatives': 'A Scala UDF.',
         'mistakes': 'Caching the input to "speed up" the UDF.', 'interview': 'Built-ins first.',
         'related': ['#diagrams']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['join'], 'format': 'Scenario',
         'q': 'You filter on a dimension-side column after a join. Does Spark join everything first?',
         'hint': 'Pushdown through joins.',
         'solution': 'No. Catalyst pushes deterministic filters on one side below the join, so fewer rows are '
                     'shuffled (the lab shuffles 66,667 instead of 200,000 transaction rows).',
         'why': 'Filter pushdown through inner joins is a standard rule.',
         'alternatives': 'Write the filter before the join for clarity.', 'mistakes': 'Assuming written order is '
                                                                                     'execution order.',
         'interview': 'Filters move below joins when safe.', 'related': ['#lab']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['explain'], 'format': 'Configuration',
         'q': 'How do you check, in an automated test, that a job keeps column pruning?',
         'hint': 'Plan string.',
         'solution': 'Get the executed plan string (df._jdf.queryExecution().executedPlan().toString() or capture '
                     'explain output) and assert on ReadSchema, as the lab\'s tests do.',
         'why': 'Regressions are caught before production.', 'alternatives': 'Assert input bytes on sample data.',
         'mistakes': 'Fragile full-plan comparisons.', 'interview': 'Assert the key plan facts.',
         'related': ['#scenarios']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['udf'], 'format': 'Technology selection',
         'q': 'Rank built-ins, SQL expressions, pandas UDFs, Python UDFs and Scala UDFs for a custom transformation '
              'on a large table.',
         'hint': 'Optimiser visibility and per-row cost.',
         'solution': 'Built-ins and SQL expressions first (optimisable, code-generated); a Scala or Java UDF if '
                     'custom logic must be fast; pandas UDFs for Python logic (vectorised via Arrow); row-at-a-time '
                     'Python UDFs last.',
         'why': 'Each step down adds opacity or serialisation cost.', 'alternatives': 'Precompute in an upstream '
                                                                                     'system.',
         'mistakes': 'Python UDFs for simple string or date logic.', 'interview': 'Built-ins, then JVM UDFs, then '
                                                                                  'pandas UDFs.',
         'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['codegen'], 'format': 'Debugging',
         'q': 'Why did adding a Python UDF increase the number of WholeStageCodegen blocks from 2 to 3?',
         'hint': 'What cannot be generated.',
         'solution': 'The Python evaluation node cannot be compiled into generated Java, so the operators before '
                     'and after it are generated separately.',
         'why': 'Code generation fuses only supported operators.', 'alternatives': 'Built-ins keep one block.',
         'mistakes': 'Ignoring plan fragmentation.', 'interview': 'Opaque nodes break code generation.',
         'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['cbo'], 'format': 'Configuration',
         'q': 'What does cost-based optimisation need, and why is it off by default?',
         'hint': 'Statistics.',
         'solution': 'Table and column statistics collected with ANALYZE TABLE, kept current. Without fresh '
                     'statistics it can choose worse plans, so it is opt-in (spark.sql.cbo.enabled). AQE, using run-'
                     'time statistics, is on by default instead.',
         'why': 'Stale statistics mislead.', 'alternatives': 'Join hints.', 'mistakes': 'Enabling CBO without '
                                                                                         'maintaining statistics.',
         'interview': 'CBO needs maintained statistics; AQE uses live ones.',
         'related': ['advanced-spark-pyspark/aqe-partition-sizing']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['pruning'], 'format': 'Debugging',
         'q': 'A job reads every column of a wide table although it uses three. What could stop column pruning?',
         'hint': 'What hides column use.',
         'solution': 'Caching or persisting the full DataFrame before selecting; converting to RDD or pandas; a UDF '
                     'taking a struct of all columns; select("*") into a format that needs all columns.',
         'why': 'Catalyst prunes only through operators it can see.', 'alternatives': 'Select early.',
         'mistakes': 'Caching wide raw data.', 'interview': 'Select needed columns before caching or leaving the '
                                                            'DataFrame API.',
         'related': ['#scenarios']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['layout'], 'format': 'Architecture design',
         'q': 'Design a table layout so the three most common filters on a large fact table skip most data.',
         'hint': 'Partitioning plus clustering.',
         'solution': 'Partition on a low-cardinality, always-filtered column (date); cluster within partitions by '
                     'the next most selective filter (Z-order or liquid clustering for two columns); keep files '
                     'large enough; check scan rows against result rows for the three queries.',
         'why': 'Statistics must be selective for each filter.', 'alternatives': 'Separate copies per access '
                                                                                'pattern.',
         'mistakes': 'Partitioning on high-cardinality columns.', 'interview': 'Partition coarse, cluster fine, '
                                                                               'measure.',
         'related': ['advanced-spark-pyspark/small-files-pruning-caching']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['determinism'], 'format': 'Conceptual',
         'q': 'Why might the optimiser refuse to push a filter containing rand() or a non-deterministic UDF?',
         'hint': 'Results must not change.',
         'solution': 'Moving a non-deterministic expression changes how many times or on which rows it is '
                     'evaluated, which can change results, so Catalyst keeps it in place.',
         'why': 'Rewrites must preserve semantics.', 'alternatives': 'Mark Python UDFs deterministic only if they '
                                                                     'truly are.',
         'mistakes': 'Marking non-deterministic UDFs as deterministic.', 'interview': 'Non-determinism blocks '
                                                                                      'rewrites.',
         'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['review'], 'format': 'Open-ended',
         'q': 'What would you check in a physical plan during a code review of a critical job?',
         'hint': 'A checklist.',
         'solution': 'Scans: ReadSchema, PushedFilters, PartitionFilters; number of Exchanges and why; join '
                     'strategies; Python evaluation nodes; repeated scans of the same source; sorts that are not '
                     'needed; broadcast sizes.',
         'why': 'Each is a common cost driver.', 'alternatives': 'Compare with a baseline plan.',
         'mistakes': 'Reviewing code but not the plan.', 'interview': 'Scans, exchanges, joins, Python nodes.',
         'related': ['advanced-spark-pyspark/spark-ui-diagnosis']},
    ],
    'mistakes': [
        {'title': 'Python UDFs for simple logic', 'why': 'No pushdown, serialisation, split code generation.',
         'detect': 'BatchEvalPython in plans.', 'instead': 'Built-in functions.', 'caveat': 'Some logic needs '
                                                                                            'custom code.'},
        {'title': 'Trusting PushedFilters alone', 'why': 'Statistics may skip nothing.',
         'detect': 'Scan rows near table size.', 'instead': 'Cluster by filter columns.', 'caveat': 'None.'},
        {'title': 'Caching before selecting', 'why': 'Defeats pruning.', 'detect': 'Full ReadSchema.',
         'instead': 'Select, then cache.', 'caveat': 'None.'},
        {'title': 'Not reading plans', 'why': 'Guesswork tuning.', 'detect': 'Configuration changes without plan '
                                                                           'evidence.',
         'instead': 'explain("formatted") first.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Choose how to express logic so the optimiser can help.',
        'rows': [
            ('Logic expressible with built-ins', 'pyspark.sql.functions or SQL', 'Fully optimised.'),
            ('Custom logic, performance critical', 'Scala or Java UDF', 'JVM, no Python round trip.'),
            ('Custom Python logic over batches', 'pandas UDF', 'Vectorised via Arrow.'),
            ('Frequent filter on a column', 'Cluster or partition by it', 'Selective statistics.'),
            ('Need to confirm an optimisation', 'explain("formatted") and plan tests', 'Evidence, not assumption.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'In the lab, how many rows does the sorted copy scan for the pushed filter?',
             'options': ['5,000', '5,730', '100,000', '200,000'], 'answer': 1,
             'explain': 'Only overlapping row groups.', 'topic': 'Pushdown'},
            {'q': 'Which plan node shows a row-at-a-time Python UDF?',
             'options': ['ArrowEvalPython', 'BatchEvalPython', 'Exchange', 'Project'], 'answer': 1,
             'explain': 'Pandas UDFs show ArrowEvalPython.', 'topic': 'UDF'},
            {'q': 'Constant folding means:', 'options': ['Removing columns', 'Computing literal expressions once',
                                                         'Pushing filters', 'Caching'], 'answer': 1,
             'explain': '1000 * 900 becomes 900000.', 'topic': 'Catalyst'},
            {'q': 'Where did the channel filter end up in the join query?',
             'options': ['After the join', 'Below the join', 'In a UDF', 'Removed'], 'answer': 1,
             'explain': 'Pushed through the join.', 'topic': 'Joins'},
            {'q': 'Why can a UDF not be pushed into the Parquet reader?',
             'options': ['It is slow', 'It is opaque Python code', 'Parquet has no filters', 'It is cached'],
             'answer': 1, 'explain': 'The optimiser cannot translate it.', 'topic': 'UDF'},
            {'q': 'Which mode shows generated Java code?', 'options': ['formatted', 'cost', 'codegen', 'simple'],
             'answer': 2, 'explain': 'explain("codegen").', 'topic': 'Tungsten'},
        ],
        'assignment': '<p>Take three queries from a real or sample job. For each, record the formatted plan, the '
                      'columns read, pushed and partition filters, exchanges and any Python nodes. Make one change per '
                      'query that improves the plan (rewrite a UDF, reorder a cache, cluster data), measure rows '
                      'scanned before and after with the lab\'s helper, and add a plan assertion test.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: plan reading 3, improvements 3, measurements 2, tests 2. '
                   'Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Analysis, optimisation, physical planning, code generation.', 'ReadSchema shows pruning.',
                  'PushedFilters shows pushdown; row-group statistics decide savings.',
                  'Python UDFs block pushdown and split code generation.', 'Filters move below joins.',
                  'Assert plan facts in tests.'],
        'terms': [('Catalyst', 'Spark SQL\'s query optimiser.'), ('Tungsten', 'Spark\'s execution engine '
                  'improvements: binary rows, managed memory, code generation.'), ('Predicate pushdown', 'Moving '
                  'filters into the data source.'), ('Column pruning', 'Reading only needed columns.'),
                  ('Row group', 'Horizontal chunk of a Parquet file with column statistics.')],
        'configs': [('explain("formatted")', 'Readable plan', 'Diagnosis'),
                    ('spark.sql.cbo.enabled', 'false (default)', 'Cost-based optimisation'),
                    ('parquet.block.size', '128 MB (default)', 'Row-group size at write'),
                    ('spark.sql.parquet.filterPushdown', 'true (default)', 'Parquet pushdown')],
        'practices': ['Built-ins before UDFs.', 'Select before cache.', 'Cluster by common filters.',
                      'Plan assertions for critical jobs.'],
        'talking': ['Read the plan before tuning.', 'Pushed is not skipped; layout decides.', 'A Python UDF is a '
                    'black box to Catalyst.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: EXPLAIN statement',
         'url': 'https://spark.apache.org/docs/3.5.0/sql-ref-syntax-qry-explain.html', 'version': 'Spark 3.5.0',
         'note': 'Explain modes.'},
        {'title': 'Apache Spark 3.5: Performance Tuning', 'url': 'https://spark.apache.org/docs/3.5.0/sql-performance-tuning.html',
         'version': 'Spark 3.5.0', 'note': 'Optimiser, hints, AQE.'},
        {'title': 'Apache Spark 3.5: Parquet Files', 'url': 'https://spark.apache.org/docs/3.5.0/sql-data-sources-parquet.html',
         'version': 'Spark 3.5.0', 'note': 'Filter pushdown configuration.'},
        {'title': 'PySpark 3.5: Python User-defined Table and Scalar Functions (Arrow and pandas UDFs)',
         'url': 'https://spark.apache.org/docs/3.5.0/api/python/user_guide/sql/arrow_pandas.html',
         'version': 'PySpark 3.5.0', 'note': 'Vectorised UDFs.'},
    ],
}
