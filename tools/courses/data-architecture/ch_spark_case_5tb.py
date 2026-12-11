"""Chapter: Case study: a 5 TB pipeline that misses its SLA (Module 2, Advanced Apache Spark and PySpark).

The organisation, pipeline and volumes are fictional and illustrative. Explanations, code, examples and diagrams are
original. Lab code: tools/course_code/spark_case, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'spark-5tb-sla-case-study',
    'title': 'Case Study: A 5 TB Pipeline That Misses Its SLA',
    'description': 'A capstone: diagnose and fix a slow PySpark pipeline step by step, pruning, built-ins, '
                   'broadcast and output sizing, proving each step keeps the same output.',
    'level': 'E',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Spark 3.5. Lab tested with PySpark 3.5.0, Python 3.10 and Java 8 in local mode on a scaled-'
                'down copy of the pipeline.',
    'lab_minutes': 75,
    'prerequisites': [
        'The earlier chapters of this module, especially joins, skew, files, UI diagnosis and benchmarking.',
    ],
    'objectives': [
        'Investigate a missed SLA from evidence instead of guesses.',
        'Order fixes by expected effect and risk.',
        'Apply one change at a time and measure each.',
        'Prove every change leaves the output unchanged.',
        'Present the investigation as a short engineering report.',
    ],
    'why': '<p>Real performance problems rarely have one cause. A pipeline that misses its SLA usually combines '
           'several: it reads more than it needs, pushes rows through Python, shuffles a skewed join and writes '
           'thousands of small files. Fixing them in the wrong order, or several at once, hides which change '
           'helped and risks changing the results.</p>'
           '<p>This capstone follows one fictional pipeline from the incident to a fixed version. The lab runs a '
           'scaled-down copy, applies four fixes one at a time, and measures the work after each, with an '
           'unchanged output checksum at every step.</p>',
    'roles': ['Lead Data Engineer', 'Senior Data Engineer', 'Data Platform Engineer'],
    'outcomes': [
        'A step-by-step, measured fix of a realistic pipeline.',
        'An investigation and fix order you can reuse.',
        'A report template for performance work.',
    ],
    'concepts': {
        'simple': '''
<p><strong>The situation (fictional).</strong> A payments company produces a daily report: revenue by merchant
category and amount band for the last 7 days of card transactions. The transaction table holds about 5 TB over
recent months, partitioned by day. The report must be ready by 06:00; it now finishes after 09:00 most days.</p>
<p><strong>The pipeline</strong>, written when data was small:</p>
<ul>
<li>filters the 7-day window with a Python UDF;</li>
<li>computes the amount band with another Python UDF;</li>
<li>joins every transaction to the merchant table with the default sort-merge join, where one marketplace merchant
has 30% of all transactions;</li>
<li>repartitions the small result into hundreds of partitions before writing.</li>
</ul>''',
        'intermediate': '''
<p><strong>Investigation, from the Spark UI and event logs</strong> (the method of the UI chapter):</p>
<ol>
<li>The scan stage reads every day partition, not seven: the date filter is not pruning.</li>
<li>BatchEvalPython appears twice in the SQL plan: rows are serialised to Python for both UDFs.</li>
<li>The join's reduce stage has one task reading thousands of times the median records: skew on the marketplace
merchant.</li>
<li>The output folder holds hundreds of tiny files that slow every reader of the report table.</li>
</ol>
<p><strong>Fix order:</strong> read less first (largest, safest), then remove Python, then fix the join shape, then
fix the output. Each fix is applied alone and measured.</p>''',
        'advanced': '''
<p><strong>Measured on the scaled-down copy</strong> (100,000 transactions over 20 days, 2,000 merchants, 48
shuffle partitions):</p>
<ul>
<li><strong>v0 original:</strong> 20 partitions read, 135,000 rows sent to Python, 37,813 rows shuffled, busiest
task reads 10,881 records, 30 output files.</li>
<li><strong>v1 prune</strong> (built-in date filter): 7 partitions read; rows to Python fall to 35,000.</li>
<li><strong>v2 built-ins</strong> (band with when/otherwise): 0 rows to Python.</li>
<li><strong>v3 broadcast</strong> (broadcast the 2,000-row merchant table): rows shuffled 78; busiest task 4 records:
the skewed join shuffle is gone.</li>
<li><strong>v4 output</strong> (2 output partitions): 2 files instead of 30.</li>
</ul>
<p>Every step writes the same 39 rows with the same checksum.</p>
<p><strong>Things that did not need fixing.</strong> The merchant table has eight columns, six of them wide, but the
plan's ReadSchema shows Spark already reads only <code>merchant_id</code> and <code>category</code>: column pruning
did that automatically. Checking the plan before "optimising" avoids wasted work.</p>
<p><strong>At full scale</strong> the same changes act on terabytes: reading 7 of many day partitions, no Python
serialisation, no shuffle of the transaction side of the join, and a sensible number of output files. Expected
timings must still be confirmed by a scale test, as the benchmarking chapter explains; the work reductions are what
the small copy proves.</p>''',
        'architect': '''
<p><strong>Beyond the fix:</strong></p>
<ul>
<li><strong>Guardrails:</strong> automated event-log checks after each run (partitions read, Python rows, skew
ratio, output files) alert before the SLA slips again.</li>
<li><strong>Coding standards:</strong> no Python UDFs where built-in functions exist; date filters written against
partition columns; broadcast decisions documented with size assumptions.</li>
<li><strong>Data design:</strong> the marketplace merchant is a known hot key; downstream models that join on
merchant should plan for it (broadcast the dimension, or isolate the key).</li>
<li><strong>Capacity:</strong> after the fixes, re-measure the rate and resize the cluster with the sizing
calculator; without that, the saving does not reach the bill.</li>
<li><strong>Change management:</strong> each fix shipped separately with its measurements and equality check, so a
regression can be traced to one change.</li>
</ul>''',
    },
    'diagrams': [
        {
            'id': 'case-pipeline',
            'title': 'The original pipeline and its four problems',
            'caption': 'Each problem shows up as a specific metric in the Spark UI or event log.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="cp-t cp-d" class="dg">
<title id="cp-t">Original pipeline problems</title>
<desc id="cp-d">Scan all day partitions because of a UDF date filter; Python UDF for the band; sort-merge join skewed by a marketplace merchant; repartition into many small output files.</desc>
<g class="dg-warn"><rect x="10" y="40" width="140" height="60" rx="4"/><rect x="170" y="40" width="140" height="60" rx="4"/><rect x="330" y="40" width="140" height="60" rx="4"/><rect x="490" y="40" width="140" height="60" rx="4"/></g>
<g class="dg-txt"><text x="20" y="64">scan all days</text><text x="180" y="64">Python UDFs</text><text x="340" y="64">skewed SMJ</text><text x="500" y="64">many tiny files</text></g>
<g class="dg-mut"><text x="20" y="84">UDF date filter</text><text x="180" y="84">rows to Python</text><text x="340" y="84">hot merchant</text><text x="500" y="84">over-partitioned</text></g>
<g class="dg-line"><line x1="150" y1="70" x2="170" y2="70"/><line x1="310" y1="70" x2="330" y2="70"/><line x1="470" y1="70" x2="490" y2="70"/></g>
<g class="dg-mut"><text x="20" y="130">partitions read</text><text x="180" y="130">BatchEvalPython</text><text x="340" y="130">busiest vs median</text><text x="500" y="130">files written</text></g>
<text class="dg-mut" x="10" y="180">Bottom row: the metric that reveals each problem.</text>
</svg>''',
        },
        {
            'id': 'case-steps',
            'title': 'Work after each fix, from the lab',
            'caption': 'One change per step; the output checksum is identical at every step.',
            'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="cs-t cs-d" class="dg">
<title id="cs-t">Measured work per step</title>
<desc id="cs-d">v0: 20 partitions, 135000 rows to Python, 37813 shuffled, busiest task 10881, 30 files. v1: 7 partitions, 35000 to Python. v2: 0 to Python. v3: 78 shuffled, busiest task 4. v4: 2 files.</desc>
<g class="dg-txt"><text x="20" y="28">step</text><text x="140" y="28">partitions</text><text x="240" y="28">to Python</text><text x="350" y="28">shuffled</text><text x="450" y="28">busiest</text><text x="550" y="28">files</text></g>
<g class="dg-mut"><text x="20" y="60">v0 original</text><text x="20" y="95">v1 prune</text><text x="20" y="130">v2 built-ins</text><text x="20" y="165">v3 broadcast</text><text x="20" y="200">v4 output</text></g>
<g class="dg-warn"><rect x="135" y="44" width="80" height="24" rx="3"/><rect x="235" y="44" width="90" height="24" rx="3"/><rect x="345" y="44" width="80" height="24" rx="3"/><rect x="445" y="44" width="80" height="24" rx="3"/><rect x="545" y="44" width="60" height="24" rx="3"/></g>
<g class="dg-txt"><text x="145" y="61">20</text><text x="245" y="61">135,000</text><text x="355" y="61">37,813</text><text x="455" y="61">10,881</text><text x="555" y="61">30</text></g>
<g class="dg-acc"><rect x="135" y="79" width="80" height="24" rx="3"/><rect x="235" y="114" width="90" height="24" rx="3"/><rect x="345" y="149" width="80" height="24" rx="3"/><rect x="445" y="149" width="80" height="24" rx="3"/><rect x="545" y="184" width="60" height="24" rx="3"/></g>
<g class="dg-txt"><text x="145" y="96">7</text><text x="245" y="96">35,000</text><text x="245" y="131">0</text><text x="355" y="166">78</text><text x="455" y="166">4</text><text x="555" y="201">2</text></g>
</svg>''',
        },
        {
            'id': 'case-method',
            'title': 'The investigation method',
            'caption': 'Evidence, ranked fixes, one change at a time, equality checks, then capacity.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="cm-t cm-d" class="dg">
<title id="cm-t">Investigation method</title>
<desc id="cm-d">Collect evidence from UI and event logs, rank fixes by effect and risk, apply one change, measure work and check equality, repeat, then resize capacity and add guardrails.</desc>
<g class="dg-box"><rect x="10" y="50" width="110" height="56" rx="4"/><rect x="135" y="50" width="110" height="56" rx="4"/><rect x="260" y="50" width="110" height="56" rx="4"/><rect x="385" y="50" width="110" height="56" rx="4"/></g>
<rect class="dg-acc" x="510" y="50" width="120" height="56" rx="4"/>
<g class="dg-txt"><text x="20" y="74">evidence</text><text x="145" y="74">rank fixes</text><text x="270" y="74">one change</text><text x="395" y="74">measure +</text><text x="520" y="74">resize and</text></g>
<g class="dg-mut"><text x="20" y="92">UI, event logs</text><text x="145" y="92">effect, risk</text><text x="270" y="92">at a time</text><text x="395" y="92">equality check</text><text x="520" y="92">add guardrails</text></g>
<g class="dg-line"><line x1="120" y1="78" x2="135" y2="78"/><line x1="245" y1="78" x2="260" y2="78"/><line x1="370" y1="78" x2="385" y2="78"/><line x1="495" y1="78" x2="510" y2="78"/>
<polyline points="440,106 440,140 315,140 315,106" fill="none"/></g>
<text class="dg-mut" x="330" y="160">repeat</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Fix a scaled-down copy of the pipeline in four measured steps, proving the output is unchanged at '
                'each step.',
        'setup': '<p>Python 3.9 or later, <code>pip install pyspark==3.5.0</code>, Java 8, 11 or 17. Local mode; the lab '
                 'takes a few minutes because the original version sends rows through Python. It writes to a '
                 'temporary folder and deletes it at the end.</p>',
        'steps': [
            '<strong>Read <code>pipeline</code>.</strong> Each <code>step</code> value switches on one fix.',
            '<strong>Before running, predict</strong> which metric each step changes.',
            '<strong>Run it.</strong> <code>python case_lab.py</code>.',
            '<strong>For each step,</strong> explain the change in the metrics and connect it to the plan '
            '(use <code>explain()</code> on <code>pipeline(spark, root, step)</code>).',
            '<strong>Write the report</strong> described in the assignment. Then run the tests.',
        ],
        'code': [
            {'title': 'case_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_case/case_lab.py',
             'output': 'spark_case/case_lab'},
            {'title': 'spark_metrics.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_case/spark_metrics.py'},
            {'title': 'test_case_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_case/test_case_lab.py'},
        ],
        'verify': '''<ul>
<li>Partitions read 20 then 7 from v1; rows to Python 135,000, 35,000, then 0 from v2.</li>
<li>From v3: rows shuffled 78 and busiest task 4 (from 37,813 and 10,881).</li>
<li>v4: 2 output files (from 30).</li>
<li>Same 39 rows with the same checksum at every step.</li>
</ul>''',
        'extend': '''<ul>
<li>Instead of broadcasting in v3, enable AQE skew-join handling. Compare the busiest task.</li>
<li>Add a v5 that writes the output partitioned by day. How many files, and is that better for readers?</li>
<li>Enable event logs and run the UI chapter\'s checker on v0 and v4.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-case-incident',
            'title': 'The incident: report late for two weeks',
            'industry': 'Payments (fictional)',
            'kind': 'Production incident',
            'context': 'The daily category revenue report used by finance and risk teams.',
            'architecture': 'Nightly PySpark job on a fixed cluster reading a day-partitioned Parquet table.',
            'volume': 'Illustrative: about 5 TB of transactions, growing.',
            'problem': 'Finished after 09:00 against a 06:00 SLA.',
            'symptoms': '<ul><li>Long scan stage; Python stages; one long join task; many output files.</li></ul>',
            'impact': 'Morning risk review delayed.',
            'investigation': '<ol><li>Stage timeline.</li><li>SQL plan: no PartitionFilters, BatchEvalPython, '
                             'SortMergeJoin.</li><li>Task summary: skew.</li><li>Output file count.</li></ol>',
            'root_cause': 'Four independent inefficiencies that grew with data volume.',
            'mitigation': 'Start the job earlier while fixes were prepared.',
            'solution': 'Prune with built-in filters, replace UDFs, broadcast the merchant table, size the output.',
            'steps': '<ol><li>v1 prune.</li><li>v2 built-ins.</li><li>v3 broadcast.</li><li>v4 output.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'The fixed pipeline',
                     'src': '''tx = (spark.read.parquet(tx_path)
        .filter(F.col("day") >= F.date_sub(F.current_date(), 7))
        .withColumn("band", F.when(F.col("amount") < 50, "small")
                             .when(F.col("amount") < 200, "medium").otherwise("large")))
report = (tx.join(F.broadcast(spark.read.parquet(merchant_path)), "merchant_id")
            .groupBy("day", "category", "band")
            .agg(F.count("*").alias("transactions"), F.round(F.sum("amount"), 2).alias("revenue")))
report.repartition(2).write.mode("overwrite").parquet(report_path)'''},
            'alternatives': '<ul><li>A larger cluster (rejected: does not fix skew or Python).</li></ul>',
            'tradeoffs': 'Broadcast depends on the merchant table staying small; documented and monitored.',
            'validation': 'Checksums equal per step; SLA met in a scale test.',
            'monitoring': 'Event-log checks after each run.',
            'interview': '"Four problems, fixed in order of size and safety, one at a time, with checksums."',
        },
        {
            'id': 'sc-case-pushback',
            'title': 'Pushback: "just add nodes"',
            'industry': 'Payments (fictional)',
            'kind': 'Decision',
            'context': 'Management proposed doubling the cluster.',
            'architecture': 'Same pipeline.',
            'volume': 'Illustrative.',
            'problem': 'More nodes would cost more without fixing the skewed task.',
            'symptoms': '<ul><li>One task holding 30% of the join.</li></ul>',
            'impact': 'Avoidable cost.',
            'investigation': '<ol><li>Estimate the effect: the skewed task does not get faster with more nodes.</li></ol>',
            'root_cause': 'Parallelism cannot split one task.',
            'mitigation': 'Temporary scale-up during the fix.',
            'solution': 'Fix the work; then right-size the cluster from the new measured rate.',
            'steps': '<ol><li>Show the task summary.</li><li>Present the fix plan.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'Evidence summary',
                     'src': '''join stage: busiest task reads ~30% of the stage's records
more executors: the busiest task is unchanged
broadcast fix: no join shuffle, no busiest task'''},
            'alternatives': '<ul><li>AQE skew join.</li></ul>',
            'tradeoffs': 'Engineering time instead of spend.',
            'validation': 'Measured before and after.',
            'monitoring': 'Cost per run.',
            'interview': '"Adding nodes would not shorten one skewed task; fixing the join would."',
        },
        {
            'id': 'sc-case-regression',
            'title': 'Six months later: the merchant table grows',
            'industry': 'Payments (fictional)',
            'kind': 'Prevention',
            'context': 'A new product added many attributes and merchants.',
            'architecture': 'The fixed pipeline with a broadcast.',
            'volume': 'Illustrative.',
            'problem': 'Risk of broadcast failures as the dimension grows.',
            'symptoms': '<ul><li>Broadcast size rising in run metrics.</li></ul>',
            'impact': 'Avoided by monitoring.',
            'investigation': '<ol><li>Trend of broadcast rows and bytes.</li></ol>',
            'root_cause': 'Growth against a size assumption.',
            'mitigation': 'Select only join columns (Spark already prunes, but make it explicit).',
            'solution': 'Alert on broadcast size; fall back to AQE-managed joins with skew handling if it grows too '
                        'large.',
            'steps': '<ol><li>Add an alert.</li><li>Document the threshold.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Check before broadcasting',
                     'src': '''merchant_rows = merchants.count()
use_broadcast = merchant_rows < 2_000_000          # documented assumption, reviewed quarterly
dim = F.broadcast(merchants) if use_broadcast else merchants'''},
            'alternatives': '<ul><li>AQE run-time broadcast only.</li></ul>',
            'tradeoffs': 'An extra count.',
            'validation': 'Alert fires in a test.',
            'monitoring': 'Broadcast rows per run.',
            'interview': '"Every optimisation has an assumption; we monitor it."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['method'], 'format': 'Conceptual',
         'q': 'Why fix one thing at a time?',
         'hint': 'Attribution.', 'solution': 'To know which change helped, and to trace regressions to one change.',
         'why': 'Evidence.', 'alternatives': 'None.', 'mistakes': 'Bundled fixes.',
         'interview': 'One change, one measurement.', 'related': ['#lab']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['pruning'], 'format': 'Multiple choice',
         'q': 'Partitions read after v1 in the lab:', 'options': ['20', '7', '1', '0'], 'answer': 1,
         'hint': 'Window.', 'solution': '7.', 'why': 'Built-in date filter.', 'alternatives': 'None.',
         'mistakes': 'UDF filters.', 'interview': '7 of 20.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['python'], 'format': 'Conceptual',
         'q': 'Why did rows to Python fall from 135,000 to 35,000 at v1, before the UDFs were removed?',
         'hint': 'Fewer rows read.',
         'solution': 'The date UDF no longer runs, and the band UDF now sees only the 35,000 rows in the 7 pruned '
                     'days.',
         'why': 'Reading less reduces all later work.', 'alternatives': 'None.', 'mistakes': 'Fixing UDFs first.',
         'interview': 'Pruning shrinks everything downstream.', 'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['equality'], 'format': 'Conceptual',
         'q': 'What proves the fixes did not change the report?',
         'hint': 'Checksums.', 'solution': 'Identical row counts and checksums of the written output at every step.',
         'why': 'Correctness.', 'alternatives': 'exceptAll both ways.', 'mistakes': 'Counts only.',
         'interview': 'Same checksum each step.', 'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['order'], 'format': 'Scenario',
         'q': 'Why prune first?',
         'hint': 'Size and risk.',
         'solution': 'It usually removes the most work with the least risk, and it shrinks the input to every later '
                     'step.',
         'why': 'Biggest, safest win.', 'alternatives': 'Fix whatever is slowest first.',
         'mistakes': 'Tuning joins over unnecessary data.', 'interview': 'Read less first.', 'related': ['#concepts']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['skew'], 'format': 'Debugging',
         'q': 'Why did broadcasting remove the busiest task?',
         'hint': 'No shuffle.',
         'solution': 'With the merchant table broadcast, transactions are joined where they are read; there is no '
                     'join shuffle, so the hot merchant\'s rows are not sent to one task.',
         'why': 'Skew comes from shuffling by key.', 'alternatives': 'AQE skew join, salting.',
         'mistakes': 'Adding nodes.', 'interview': 'Broadcast avoids the skewed shuffle.',
         'related': ['advanced-spark-pyspark/join-strategies']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['pruning'], 'format': 'Debugging',
         'q': 'Why did narrowing the merchant table not appear as a separate fix?',
         'hint': 'ReadSchema.',
         'solution': 'Spark\'s column pruning already read only merchant_id and category; the plan showed it.',
         'why': 'Check before optimising.', 'alternatives': 'Explicit select for readability.',
         'mistakes': 'Optimising what the optimiser already does.', 'interview': 'Read the plan first.',
         'related': ['#concepts']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['files'], 'format': 'Conceptual',
         'q': 'Why does the output file count matter if the job already finished?',
         'hint': 'Readers.',
         'solution': 'Every reader of the report table pays per-file costs; many tiny files slow all downstream '
                     'queries.',
         'why': 'Write once, read many.', 'alternatives': 'Compaction.', 'mistakes': 'Ignoring readers.',
         'interview': 'Size output for readers.',
         'related': ['advanced-spark-pyspark/small-files-pruning-caching']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['scale'], 'format': 'Open-ended',
         'q': 'What does the scaled-down lab prove, and what does it not?',
         'hint': 'Work versus time.',
         'solution': 'It proves the work reductions and unchanged output; it does not prove production run times, '
                     'which need a scale test on representative data and cluster.',
         'why': 'Honest claims.', 'alternatives': 'Shadow runs.', 'mistakes': 'Quoting small-scale timings.',
         'interview': 'Work proven small, time confirmed at scale.',
         'related': ['advanced-spark-pyspark/benchmarking-cost-optimisation']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['nodes'], 'format': 'Scenario',
         'q': 'Argue against "just add nodes" with evidence from this case.',
         'hint': 'One task.',
         'solution': 'The join stage\'s busiest task carries about 30% of the stage\'s records; more nodes do not make '
                     'one task faster, and Python and full scans scale cost with data. Fix the work, then resize.',
         'why': 'Parallelism limits.', 'alternatives': 'Temporary scale-up.', 'mistakes': 'Spending first.',
         'interview': 'More nodes do not split a task.', 'related': ['#scenarios']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['alternatives'], 'format': 'Technology selection',
         'q': 'Broadcast or AQE skew join for v3?',
         'hint': 'Dimension size.',
         'solution': 'Broadcast while the merchant table is small: no shuffle of transactions at all. AQE skew join '
                     'if it grows beyond broadcast limits: it still shuffles but splits the hot partition.',
         'why': 'Different costs.', 'alternatives': 'Salting.', 'mistakes': 'Permanent hints without monitoring.',
         'interview': 'Broadcast small, AQE when large.', 'related': ['advanced-spark-pyspark/aqe-partition-sizing']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['guardrails'], 'format': 'Architecture design',
         'q': 'Which automated checks would have caught this before the SLA slipped?',
         'hint': 'Event logs.',
         'solution': 'Partitions read versus expected window, rows sent to Python, busiest/median task ratio, output '
                     'file count, and run time trend.',
         'why': 'Early warning.', 'alternatives': 'Manual reviews.', 'mistakes': 'Only alerting on failure.',
         'interview': 'Work metrics per run with thresholds.',
         'related': ['advanced-spark-pyspark/spark-ui-diagnosis']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['report'], 'format': 'Open-ended',
         'q': 'Outline a one-page report on this investigation for engineering leadership.',
         'hint': 'Problem, evidence, changes, results, next steps.',
         'solution': 'Impact on the SLA; evidence per problem; changes in order with measured work reductions and '
                     'equality checks; scale-test results; capacity and cost change; guardrails and owners.',
         'why': 'Decisions need evidence.', 'alternatives': 'Slides.', 'mistakes': 'Jargon without numbers.',
         'interview': 'Evidence, changes, results, prevention.', 'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['prevention'], 'format': 'Architecture design',
         'q': 'How do you stop the same problems reappearing in new pipelines?',
         'hint': 'Standards and checks.',
         'solution': 'Coding standards (built-ins, partition filters), review checklists, shared run diagnostics, '
                     'templates with output sizing, and training with this case.',
         'why': 'Patterns repeat.', 'alternatives': 'Linters for UDF use.', 'mistakes': 'Fixing one job only.',
         'interview': 'Standards, checks, templates.', 'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['capacity'], 'format': 'Scenario',
         'q': 'After the fixes the job finishes in a fraction of the time. What should happen to the cluster?',
         'hint': 'Sizing.',
         'solution': 'Re-measure the processing rate, resize with the sizing calculator and headroom, and confirm '
                     'node-hours per run fall; otherwise the saving is not realised.',
         'why': 'Cost follows capacity.', 'alternatives': 'Share the cluster.', 'mistakes': 'Leaving it unchanged.',
         'interview': 'Resize from the new rate.',
         'related': ['advanced-spark-pyspark/cluster-sizing-100gb-10tb']},
    ],
    'mistakes': [
        {'title': 'Adding nodes first', 'why': 'Does not fix skew or Python.', 'detect': 'Cost up, SLA still missed.',
         'instead': 'Fix the work.', 'caveat': 'Temporary relief.'},
        {'title': 'Bundling fixes', 'why': 'No attribution.', 'detect': 'One big change.',
         'instead': 'One change per step.', 'caveat': 'None.'},
        {'title': 'Skipping equality checks', 'why': 'Silent wrong answers.', 'detect': 'Row count drift.',
         'instead': 'Checksums per step.', 'caveat': 'None.'},
        {'title': 'Optimising what Spark already does', 'why': 'Wasted effort.', 'detect': 'No plan change.',
         'instead': 'Read the plan first.', 'caveat': 'Explicit code can aid readability.'},
    ],
    'decision': {
        'intro': 'Fix order used in this case.',
        'rows': [
            ('Reads unneeded partitions', 'Built-in partition filters', 'Biggest, safest reduction.'),
            ('Rows sent to Python', 'Built-in functions', 'Removes serialisation.'),
            ('Skewed join with a small side', 'Broadcast', 'No shuffle of the large side.'),
            ('Many tiny output files', 'Size the output', 'Helps every reader.'),
            ('Job now much faster', 'Resize the cluster', 'Realises the saving.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Rows to Python in v0:', 'options': ['35,000', '100,000', '135,000', '0'], 'answer': 2,
             'explain': 'Two UDFs.', 'topic': 'Python'},
            {'q': 'Busiest task after v3:', 'options': ['10,881', '1,000', '4', '0'], 'answer': 2,
             'explain': 'No join shuffle.', 'topic': 'Skew'},
            {'q': 'Output files after v4:', 'options': ['30', '7', '2', '1'], 'answer': 2,
             'explain': 'Two partitions.', 'topic': 'Files'},
            {'q': 'First fix in the order:', 'options': ['Broadcast', 'Pruning', 'Output files', 'More nodes'],
             'answer': 1, 'explain': 'Read less first.', 'topic': 'Order'},
            {'q': 'The small lab proves:', 'options': ['Production timings', 'Work reductions and equal output',
                                                       'Cost savings', 'Nothing'], 'answer': 1,
             'explain': 'Scale test for time.', 'topic': 'Claims'},
            {'q': 'Narrowing the merchant table changed:', 'options': ['Everything', 'Nothing, Spark already pruned',
                                                                       'Skew', 'Files'], 'answer': 1,
             'explain': 'Column pruning.', 'topic': 'Plans'},
        ],
        'assignment': '<p>Write the one-page engineering report for this case using the lab\'s measurements: problem, '
                      'evidence, each change with its metrics and equality check, what a scale test must confirm, '
                      'capacity changes and guardrails. Then apply the same method to one slow job of your own.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: evidence 3, changes and metrics 3, honesty about scale 2, '
                   'prevention 2. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Evidence first: UI and event logs.', 'Read less, then remove Python, then fix joins, then output.',
                  'One change at a time.', 'Checksums at every step.', 'Small copies prove work; scale tests prove '
                  'time.', 'Resize after fixing.'],
        'terms': [('SLA', 'Agreed completion time.'), ('Work metric', 'Deterministic count of work.'),
                  ('Hot key', 'A key with a large share of rows.'), ('Guardrail', 'Automated check per run.'),
                  ('Scale test', 'Validation at production size.')],
        'configs': [('spark.sql.autoBroadcastJoinThreshold', '10MB (default)', 'Automatic broadcast'),
                    ('spark.sql.adaptive.enabled', 'true (default)', 'AQE'),
                    ('spark.sql.shuffle.partitions', '200 (default)', 'Shuffle partitions'),
                    ('spark.eventLog.enabled', 'true (recommended)', 'Evidence for diagnosis')],
        'practices': ['Measure before changing.', 'Fix in order of size and safety.', 'Prove equality.',
                      'Add guardrails.'],
        'talking': ['Four problems, one at a time.', 'More nodes do not split a task.', 'Every optimisation has an '
                                                                                         'assumption to monitor.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Performance Tuning', 'url': 'https://spark.apache.org/docs/3.5.0/sql-performance-tuning.html',
         'version': 'Spark 3.5.0', 'note': 'Join hints, AQE, file settings.'},
        {'title': 'Apache Spark 3.5: Monitoring and Instrumentation',
         'url': 'https://spark.apache.org/docs/3.5.0/monitoring.html', 'version': 'Spark 3.5.0',
         'note': 'Event logs and History Server for the investigation.'},
        {'title': 'PySpark 3.5 API: pyspark.sql.functions.when',
         'url': 'https://spark.apache.org/docs/3.5.0/api/python/reference/pyspark.sql/api/pyspark.sql.functions.when.html',
         'version': 'PySpark 3.5.0', 'note': 'Built-in replacement for the band UDF.'},
    ],
}
