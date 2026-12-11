"""Chapter: Adaptive Query Execution and partition sizing (Module 2, Advanced Apache Spark and PySpark).

Written from the Apache Spark 3.5 documentation and general practice; explanations, code, examples and diagrams
are original. Lab code: tools/course_code/spark_aqe, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'aqe-partition-sizing',
    'title': 'Adaptive Query Execution and Partition Sizing',
    'description': 'How AQE re-plans Spark queries at run time: coalescing shuffle partitions, switching joins to '
                   'broadcast and splitting skewed partitions, measured.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Spark 3.5 (AQE on by default since 3.2). Lab tested with PySpark 3.5.0, Python 3.10 and '
                'Java 8 in local mode.',
    'lab_minutes': 50,
    'prerequisites': [
        'Shuffles and join strategies (previous chapters).',
    ],
    'objectives': [
        'Explain why static plans choose partition counts and join strategies from estimates.',
        'Describe AQE\'s three main optimisations and the statistics each uses.',
        'Read AQEShuffleRead and query stage nodes in a final adaptive plan.',
        'Size shuffle partitions with the AQE settings rather than one global number.',
        'Know what AQE cannot fix.',
    ],
    'why': '<p>Before a query runs, Spark guesses: how many partitions a shuffle needs, how big each side of a join '
           'is. The guesses are often wrong after filters, aggregates and UDFs. A wrong partition count means '
           'thousands of tiny tasks or a few huge ones; a wrong size estimate means shuffling a million rows to join '
           'a table that would have fitted in a broadcast.</p>'
           '<p>Adaptive Query Execution (AQE) waits for each shuffle stage to finish, looks at the real sizes, and '
           're-plans the rest of the query. In the lab it turns 200 reduce partitions into 1, a sort-merge join into a '
           'broadcast join, and one partition holding 40% of the data into several tasks, with identical results.</p>',
    'roles': ['Senior Data Engineer', 'Big Data Engineer', 'Platform Engineer'],
    'outcomes': [
        'A measured before-and-after table for three AQE optimisations.',
        'A partition sizing approach based on bytes per partition.',
        'A checklist of AQE settings to review on a platform.',
    ],
    'concepts': {
        'simple': '''
<p>Spark splits a query into stages at each shuffle. Without AQE, the whole plan is fixed before any stage runs.
With AQE (<code>spark.sql.adaptive.enabled</code>, on by default since Spark 3.2), Spark runs the stages up to a
shuffle, measures what was written, and re-plans what comes next.</p>
<p>It does three main things:</p>
<ul>
<li><strong>Coalesces partitions:</strong> merges many small shuffle partitions into fewer, reasonably sized ones.</li>
<li><strong>Switches join strategy:</strong> turns a sort-merge join into a broadcast join when one side turns out
to be small.</li>
<li><strong>Splits skewed partitions:</strong> breaks an oversized join partition into several tasks.</li>
</ul>
<p>Results do not change; only how the work is divided.</p>''',
        'intermediate': '''
<p><strong>Measured in the lab</strong> (200 shuffle partitions, 1,000,000 fact rows):</p>
<ul>
<li>An aggregate with 1,000 groups: 200 reduce partitions without AQE, 1 with AQE.</li>
<li>A join to an aggregated dimension of 1,000 rows: SortMergeJoin without AQE (Spark could not know the size
before running the aggregate); BroadcastHashJoin with AQE.</li>
<li>A join where key 0 holds 400,000 rows: without AQE one task gets 403,600 rows (key 0 plus other keys hashed to
the same partition); with AQE the plan shows <code>SortMergeJoin(skew=true)</code>, 1 skewed partition split into 4.</li>
</ul>
<p><strong>Reading the plan.</strong> Before execution, <code>explain()</code> shows
<code>AdaptiveSparkPlan isFinalPlan=false</code> and the static plan. After execution the final plan shows
<code>ShuffleQueryStage</code> and <code>BroadcastQueryStage</code> nodes (the measured stages) and
<code>AQEShuffleRead</code> nodes, whose metrics give the number of partitions read, coalesced and split.</p>
<p><strong>Local shuffle reader.</strong> When AQE converts a join to broadcast after the large side has already
been shuffled, it reads that shuffle output locally, one task per map output (8 in the lab), instead of fetching by
reduce partition.</p>''',
        'advanced': '''
<p><strong>Settings that matter</strong> (Spark 3.5 defaults):</p>
<ul>
<li><code>spark.sql.adaptive.advisoryPartitionSizeInBytes</code> (64 MB): target size when coalescing and
when splitting skew.</li>
<li><code>spark.sql.adaptive.coalescePartitions.parallelismFirst</code> (true): favours keeping at least the
default parallelism over reaching the advisory size; set it to false on busy clusters so the advisory size is
respected.</li>
<li><code>spark.sql.adaptive.coalescePartitions.initialPartitionNum</code>: start high (for example several times
the expected need) and let AQE coalesce down.</li>
<li><code>spark.sql.adaptive.autoBroadcastJoinThreshold</code>: run-time broadcast threshold; defaults to the static
<code>spark.sql.autoBroadcastJoinThreshold</code>.</li>
<li><code>spark.sql.adaptive.skewJoin.skewedPartitionFactor</code> (5) and
<code>skewedPartitionThresholdInBytes</code> (256 MB): a partition is skewed if it is larger than both the factor
times the median and the threshold.</li>
</ul>
<p>The lab lowers the byte targets to 256 KB so the effects appear with small data; production values are in
megabytes.</p>
<p><strong>Limits.</strong> AQE works at shuffle boundaries: a query with no shuffle gets nothing. Skew-join
handling applies to sort-merge and shuffled hash joins with a skewed side that can be split (for example not the
preserved side of some outer joins). It does not fix skew in aggregations or window functions, a single huge key
in the build side of a hash join, or slow input reads. Statistics come from shuffle output bytes, so expensive
work before the first shuffle is already done by the time AQE knows anything.</p>''',
        'architect': '''
<p><strong>Partition sizing policy.</strong> Size partitions in bytes, not by a global count. A useful target is
tens to a couple of hundred megabytes of shuffle data per task, so tasks run long enough to amortise scheduling
but fit comfortably in executor memory. With AQE, set a generous initial partition number and an advisory size,
and let coalescing produce the count per stage; that works across small and large runs of the same job.</p>
<p><strong>Platform defaults.</strong> Keep AQE on everywhere; review jobs that switch it off. Set the run-time
broadcast threshold explicitly and monitor broadcast sizes. Decide whether parallelismFirst suits shared clusters.
Record the final adaptive plan (it appears in the SQL tab of the Spark UI and in event logs), not only the initial
explain output, when investigating performance.</p>
<p><strong>AQE and caching or repartitioning.</strong> An explicit <code>repartition(n)</code> is a request for
exactly n partitions and is respected; <code>repartition(col)</code> without a number can be coalesced. Writes
that depend on a fixed number of output files should say so explicitly.</p>''',
    },
    'diagrams': [
        {
            'id': 'aqe-loop',
            'title': 'How AQE re-plans between stages',
            'caption': 'Each shuffle stage runs, reports real sizes, and the rest of the plan is optimised again.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="al-t al-d" class="dg">
<title id="al-t">Adaptive query execution loop</title>
<desc id="al-d">Static plan, then run the stages whose inputs are ready, collect shuffle statistics, re-optimise the remaining plan using real sizes, and repeat until the final stage runs.</desc>
<rect class="dg-box" x="20" y="70" width="110" height="44" rx="4"/><text class="dg-txt" x="32" y="97">static plan</text>
<rect class="dg-box" x="170" y="70" width="130" height="44" rx="4"/><text class="dg-txt" x="182" y="90">run ready</text><text class="dg-txt" x="182" y="106">shuffle stages</text>
<rect class="dg-acc" x="340" y="70" width="130" height="44" rx="4"/><text class="dg-txt" x="352" y="90">measure bytes</text><text class="dg-txt" x="352" y="106">per partition</text>
<rect class="dg-box" x="510" y="70" width="110" height="44" rx="4"/><text class="dg-txt" x="522" y="90">re-optimise</text><text class="dg-txt" x="522" y="106">the rest</text>
<g class="dg-line"><line x1="130" y1="92" x2="170" y2="92"/><line x1="300" y1="92" x2="340" y2="92"/><line x1="470" y1="92" x2="510" y2="92"/>
<polyline points="565,114 565,160 235,160 235,114" fill="none"/></g>
<text class="dg-mut" x="300" y="180">repeat until the final stage</text>
<text class="dg-mut" x="20" y="40">coalesce partitions, switch to broadcast, split skewed partitions</text>
</svg>''',
        },
        {
            'id': 'aqe-coalesce-switch',
            'title': 'Coalescing and join switching, from the lab',
            'caption': 'Same query, same rows: AQE reads 1 partition instead of 200, and broadcasts a 1,000-row '
                       'aggregate instead of sort-merging it.',
            'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="cs-t cs-d" class="dg">
<title id="cs-t">Coalesced partitions and switched join</title>
<desc id="cs-d">Aggregate: 200 reduce partitions without AQE, 1 with AQE. Join to an aggregated dimension: sort-merge join with 200 plus 200 partitions without AQE; broadcast hash join with AQE, the fact side read locally in 8 tasks.</desc>
<text class="dg-txt" x="20" y="24">Aggregate, 1,000 groups</text>
<rect class="dg-warn" x="20" y="36" width="270" height="34" rx="4"/><text class="dg-txt" x="30" y="58">AQE off: 200 reduce tasks</text>
<rect class="dg-acc" x="20" y="80" width="270" height="34" rx="4"/><text class="dg-txt" x="30" y="102">AQE on: 1 coalesced partition</text>
<text class="dg-txt" x="340" y="24">Join to aggregated dimension</text>
<rect class="dg-warn" x="340" y="36" width="280" height="34" rx="4"/><text class="dg-txt" x="350" y="58">AQE off: SortMergeJoin, 200 + 200</text>
<rect class="dg-acc" x="340" y="80" width="280" height="34" rx="4"/><text class="dg-txt" x="350" y="102">AQE on: BroadcastHashJoin</text>
<text class="dg-mut" x="340" y="136">fact read locally: 8 tasks</text>
<text class="dg-mut" x="20" y="180">Results identical in both modes.</text>
</svg>''',
        },
        {
            'id': 'aqe-skew',
            'title': 'Splitting a skewed join partition',
            'caption': 'From the lab: one partition held 403,600 of 1,000,000 rows. AQE split it into 4 and '
                       'duplicated the matching partition of the other side for each split.',
            'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="sk-t sk-d" class="dg">
<title id="sk-t">Skew join split</title>
<desc id="sk-d">Without AQE, one task joins a partition of 403600 fact rows. With AQE, that partition is split into 4 pieces, and the matching dimension partition is read once per piece, so 4 tasks share the work.</desc>
<text class="dg-txt" x="20" y="24">AQE off</text>
<rect class="dg-warn" x="20" y="36" width="260" height="40" rx="4"/><text class="dg-txt" x="30" y="61">1 task: 403,600 fact rows</text>
<rect class="dg-box" x="20" y="90" width="80" height="24" rx="3"/><rect class="dg-box" x="110" y="90" width="80" height="24" rx="3"/><rect class="dg-box" x="200" y="90" width="80" height="24" rx="3"/>
<g class="dg-mut"><text x="30" y="107">small</text><text x="120" y="107">small</text><text x="210" y="107">small</text></g>
<text class="dg-txt" x="340" y="24">AQE on: SortMergeJoin(skew=true)</text>
<g class="dg-acc"><rect x="340" y="36" width="62" height="40" rx="3"/><rect x="408" y="36" width="62" height="40" rx="3"/><rect x="476" y="36" width="62" height="40" rx="3"/><rect x="544" y="36" width="62" height="40" rx="3"/></g>
<g class="dg-txt"><text x="350" y="61">1/4</text><text x="418" y="61">2/4</text><text x="486" y="61">3/4</text><text x="554" y="61">4/4</text></g>
<text class="dg-mut" x="340" y="100">each piece joined with a copy of</text><text class="dg-mut" x="340" y="118">the matching dimension partition</text>
<text class="dg-mut" x="20" y="180">1 skewed partition, 4 splits; small partitions coalesced.</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Run three queries with AQE off and on, read the final adaptive plan, and confirm that coalescing, '
                'join switching and skew splitting happened without changing results.',
        'setup': '<p>Python 3.9 or later, <code>pip install pyspark==3.5.0</code>, Java 8, 11 or 17. Local mode, a '
                 'minute or two. <code>spark_metrics.py</code> in this lab also walks adaptive plans: it follows '
                 '<code>AdaptiveSparkPlan</code> into its final plan and each query stage into the stage it '
                 'measured.</p>',
        'steps': [
            '<strong>Read the three queries:</strong> <code>aggregate</code>, <code>switch_join</code> and '
            '<code>skewed_join</code>.',
            '<strong>Note the settings</strong> in <code>experiments</code>: byte targets lowered to 256 KB so the '
            'effects appear with lab-sized data.',
            '<strong>Predict</strong> the reduce partitions and join operator for each query in each mode.',
            '<strong>Run it.</strong> <code>python aqe_lab.py</code>.',
            '<strong>Compare</strong> the off and on rows; read the coalesced, skewed and split counts.',
            '<strong>Check</strong> the largest partition without AQE and the result equality line. Then run the '
            'tests.',
        ],
        'code': [
            {'title': 'aqe_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_aqe/aqe_lab.py',
             'output': 'spark_aqe/aqe_lab'},
            {'title': 'spark_metrics.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_aqe/spark_metrics.py'},
            {'title': 'test_aqe_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_aqe/test_aqe_lab.py'},
        ],
        'verify': '''<ul>
<li>Aggregate: 200 reduce partitions off, 1 on.</li>
<li>Join switch: SortMergeJoin off, BroadcastHashJoin on.</li>
<li>Skewed join: SortMergeJoin(skew=true) on, with 1 skewed partition and 4 splits.</li>
<li>Largest partition without AQE: 403,600 rows. Same results: True.</li>
</ul>''',
        'extend': '''<ul>
<li>Restore the default byte targets (64 MB and 256 MB). Which effects disappear at this data size, and why?</li>
<li>Set <code>spark.sql.adaptive.coalescePartitions.parallelismFirst</code> to false and compare partitions.</li>
<li>Make the skewed join a left outer join with the hot key on the left. Is the skew still split?</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-tiny-tasks',
            'title': 'Thousands of tiny tasks after a filter',
            'industry': 'Media',
            'kind': 'Performance',
            'context': 'A job ran with spark.sql.shuffle.partitions set to 2,000 for its largest daily input.',
            'architecture': 'Batch PySpark job; AQE switched off years ago after an upgrade issue.',
            'volume': 'Illustrative: most daily runs processed a small fraction of the peak data.',
            'problem': 'Small runs took as long as large ones.',
            'symptoms': '<ul><li>2,000 tasks per shuffle stage, most finishing in milliseconds.</li><li>Thousands '
                        'of small output files.</li></ul>',
            'impact': 'Wasted cluster time; small-file problems downstream.',
            'investigation': '<ol><li>Spark UI task counts and shuffle read sizes.</li><li>Configuration review: '
                             'AQE off.</li></ol>',
            'root_cause': 'A fixed partition count sized for the peak.',
            'mitigation': 'Lower the count for small runs.',
            'solution': 'Re-enable AQE with an advisory partition size; keep a high initial partition number so peak '
                        'runs still have enough parallelism.',
            'steps': '<ol><li>Enable AQE in a test environment.</li><li>Compare plans and outputs.</li><li>Roll '
                     'out.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Size by bytes, not by count',
                     'src': '''spark.conf.set("spark.sql.adaptive.enabled", "true")
spark.conf.set("spark.sql.adaptive.coalescePartitions.initialPartitionNum", "2000")
spark.conf.set("spark.sql.adaptive.advisoryPartitionSizeInBytes", "128MB")'''},
            'alternatives': '<ul><li>Compute a partition count from input size per run.</li></ul>',
            'tradeoffs': 'Coalescing may reduce parallelism on idle clusters.',
            'validation': 'Task counts scale with data; outputs unchanged.',
            'monitoring': 'Tasks per stage and shuffle bytes per task.',
            'interview': '"A fixed count sized for peak days made small days slow. AQE coalescing sized partitions '
                         'by bytes instead."',
        },
        {
            'id': 'sc-skew-not-fixed',
            'title': 'AQE on, skew still there',
            'industry': 'E-commerce',
            'kind': 'Production incident',
            'context': 'A team enabled AQE expecting it to fix a slow job with a hot customer key.',
            'architecture': 'Aggregation by customer, then a window function.',
            'volume': 'Illustrative: one customer with a large share of events.',
            'problem': 'One task still ran far longer than the rest.',
            'symptoms': '<ul><li>No skew=true in the plan; one long task in the aggregate stage.</li></ul>',
            'impact': 'SLA misses continued.',
            'investigation': '<ol><li>Find the slow operator: an aggregation, not a join.</li></ol>',
            'root_cause': 'AQE skew handling applies to joins, not aggregations or windows.',
            'mitigation': 'Process the hot key separately.',
            'solution': 'Two-phase aggregation with a salt for the hot key, or partial aggregation before the window.',
            'steps': '<ol><li>Identify hot keys.</li><li>Salt and aggregate twice.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Salted two-phase aggregation',
                     'src': '''salted = events.withColumn("salt", (F.rand(seed=7) * 16).cast("int"))
partial = salted.groupBy("customer_id", "salt").agg(F.sum("amount").alias("part"))
totals = partial.groupBy("customer_id").agg(F.sum("part").alias("amount"))'''},
            'alternatives': '<ul><li>Pre-aggregate upstream.</li></ul>',
            'tradeoffs': 'An extra shuffle.',
            'validation': 'Same totals; task times even.',
            'monitoring': 'Max task time versus median per stage.',
            'interview': '"AQE splits skewed joins, not aggregations. We salted the aggregation."',
        },
        {
            'id': 'sc-explain-misread',
            'title': 'Reading the wrong plan',
            'industry': 'Finance',
            'kind': 'Investigation',
            'context': 'An engineer concluded from explain() that a join was sort-merge and hand-tuned it.',
            'architecture': 'AQE on.',
            'volume': 'Illustrative.',
            'problem': 'Tuning had no effect.',
            'symptoms': '<ul><li>explain() showed isFinalPlan=false.</li></ul>',
            'impact': 'Wasted effort.',
            'investigation': '<ol><li>Compare with the final plan in the SQL tab.</li></ol>',
            'root_cause': 'The initial plan was not the executed one: AQE had already switched to broadcast.',
            'mitigation': 'None needed.',
            'solution': 'Investigate from the final adaptive plan (Spark UI SQL tab, event logs, or explain after '
                        'execution).',
            'steps': '<ol><li>Run the query.</li><li>Read the final plan.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Explain after running',
                     'src': '''df.write.format("noop").mode("overwrite").save()   # or any action on df
df.explain()   # shows isFinalPlan=true for this DataFrame once it has executed'''},
            'alternatives': '<ul><li>Spark UI SQL tab.</li></ul>',
            'tradeoffs': 'None.',
            'validation': 'Final plan shows the real strategy.',
            'monitoring': 'Capture final plans in run records.',
            'interview': '"With AQE, read the final plan, not the initial one."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['aqe'], 'format': 'Conceptual',
         'q': 'What is Adaptive Query Execution?',
         'hint': 'Re-planning.',
         'solution': 'A Spark SQL feature that re-optimises the remaining plan after each shuffle stage, using real '
                     'statistics from the stages that have run.',
         'why': 'Estimates are often wrong.', 'alternatives': 'Cost-based optimisation with table statistics.',
         'mistakes': 'Thinking it changes results.', 'interview': 'Re-plan at shuffle boundaries with real sizes.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['aqe'], 'format': 'Multiple choice',
         'q': 'Since which Spark version is AQE on by default?', 'options': ['2.4', '3.0', '3.2', '3.5'], 'answer': 2,
         'hint': 'After 3.0.', 'solution': '3.2.', 'why': 'Matured in 3.0 and 3.1.', 'alternatives': 'None.',
         'mistakes': 'Assuming old clusters have it on.', 'interview': 'On by default since 3.2.',
         'related': ['#concepts']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['coalesce'], 'format': 'Conceptual',
         'q': 'What does partition coalescing do?',
         'hint': 'Small partitions.',
         'solution': 'Merges adjacent small shuffle partitions into fewer partitions near the advisory size.',
         'why': 'Fewer, better-sized tasks.', 'alternatives': 'Manual partition counts.',
         'mistakes': 'Setting huge fixed counts.', 'interview': 'Merge small partitions after measuring.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['plan'], 'format': 'Debugging',
         'q': 'What does isFinalPlan=false mean in explain output?',
         'hint': 'Not run yet.',
         'solution': 'The plan shown is the initial plan; AQE may change it during execution.',
         'why': 'Statistics are not known yet.', 'alternatives': 'Read the SQL tab after the run.',
         'mistakes': 'Tuning from the initial plan.', 'interview': 'Initial plan, not the executed one.',
         'related': ['#scenarios']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['join'], 'format': 'Conceptual',
         'q': 'Why could AQE broadcast the aggregated dimension in the lab when static planning could not?',
         'hint': 'Estimate vs measurement.',
         'solution': 'The static planner cannot know the aggregate\'s output size (broadcasting was also off for '
                     'static planning). After the aggregate\'s shuffle stage ran, AQE saw a small size below its '
                     'run-time threshold and re-planned as a broadcast join.',
         'why': 'Real sizes.', 'alternatives': 'Broadcast hint.', 'mistakes': 'Expecting the switch without a '
                                                                            'shuffle stage first.',
         'interview': 'Measured size below the AQE broadcast threshold.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['skew'], 'format': 'Conceptual',
         'q': 'When does AQE treat a join partition as skewed?',
         'hint': 'Two conditions.',
         'solution': 'When it is larger than skewedPartitionFactor times the median partition size and larger than '
                     'skewedPartitionThresholdInBytes.',
         'why': 'Avoid splitting normal partitions.', 'alternatives': 'Salting.',
         'mistakes': 'Expecting small-data skew to trigger with default thresholds.',
         'interview': 'Factor times median and above an absolute threshold.', 'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['skew'], 'format': 'Conceptual',
         'q': 'How does AQE split a skewed sort-merge join partition without losing matches?',
         'hint': 'The other side.',
         'solution': 'It splits the skewed side\'s partition by map output blocks into several pieces and joins each '
                     'piece with a full copy of the other side\'s matching partition.',
         'why': 'Every piece sees all possible matches.', 'alternatives': 'Salting with replication.',
         'mistakes': 'Assuming both sides are split.', 'interview': 'Split one side, replicate the other.',
         'related': ['#diagrams']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['sizing'], 'format': 'Configuration',
         'q': 'How would you set partition sizing for a job whose input varies from 10 GB to 2 TB?',
         'hint': 'Bytes, not counts.',
         'solution': 'AQE on, a high initialPartitionNum sized for the largest runs, and an advisory partition size '
                     '(for example 64 to 256 MB); coalescing produces fewer partitions on small runs.',
         'why': 'One configuration fits all runs.', 'alternatives': 'Compute counts per run.',
         'mistakes': 'A fixed count for the peak.', 'interview': 'High initial count, advisory size, coalesce.',
         'related': ['#scenarios']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['limits'], 'format': 'Conceptual',
         'q': 'Name three problems AQE does not fix.',
         'hint': 'Boundaries and operators.',
         'solution': 'Skew in aggregations or windows; slow or skewed input scans before the first shuffle; '
                     'queries with no shuffle; a huge single key on a hash build side; small output files written '
                     'without a shuffle.',
         'why': 'AQE acts at shuffle boundaries on joins and partitioning.', 'alternatives': 'Salting, compaction.',
         'mistakes': 'Treating AQE as a cure-all.', 'interview': 'Shuffle boundaries and joins only.',
         'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['parallelism'], 'format': 'Configuration',
         'q': 'What does coalescePartitions.parallelismFirst control, and when would you set it to false?',
         'hint': 'Default parallelism versus advisory size.',
         'solution': 'When true, coalescing keeps at least the cluster\'s default parallelism even if partitions '
                     'end up below the advisory size. On shared or busy clusters, false makes Spark respect the '
                     'advisory size and use fewer, larger tasks.',
         'why': 'Balances parallelism against overhead.', 'alternatives': 'minPartitionSize.',
         'mistakes': 'Ignoring it and wondering why partitions are small.',
         'interview': 'False to honour the advisory size.', 'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['local-reader'], 'format': 'Conceptual',
         'q': 'What is the local shuffle reader?',
         'hint': 'After a join switch.',
         'solution': 'When AQE converts a join to broadcast after the other side was already shuffled, it reads that '
                     'shuffle output per map task, locally, instead of by reduce partition, avoiding network fetches.',
         'why': 'The shuffle already happened; reading it cheaply limits the waste.', 'alternatives': 'None.',
         'mistakes': 'Assuming the switch saves the shuffle write.',
         'interview': 'Local reads of already-written shuffle data.', 'related': ['#lab']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['repartition'], 'format': 'Debugging',
         'q': 'You call repartition(400) before a write but AQE is on. How many partitions do you get?',
         'hint': 'Explicit counts.',
         'solution': '400; an explicit number of partitions is respected. repartition by columns without a number '
                     'can be coalesced.',
         'why': 'User intent is kept.', 'alternatives': 'coalesce or repartitionByRange.',
         'mistakes': 'Expecting AQE to override explicit counts.', 'interview': 'Explicit counts are respected.',
         'related': ['#concepts']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['platform'], 'format': 'Architecture design',
         'q': 'Write platform defaults for AQE on a shared cluster.',
         'hint': 'On, sizes, monitoring.',
         'solution': 'AQE on; advisory size set for typical executor memory; parallelismFirst false; a modest '
                     'run-time broadcast threshold with monitoring; skew thresholds at defaults unless measured; '
                     'final plans captured in event logs; jobs that disable AQE reviewed.',
         'why': 'Consistency.', 'alternatives': 'Per-job tuning only.', 'mistakes': 'Copying settings between '
                                                                                   'clusters without measuring.',
         'interview': 'On by default, sized by bytes, monitored.', 'related': ['#scenarios']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['verify'], 'format': 'Open-ended',
         'q': 'How do you show that enabling AQE is safe for an existing job?',
         'hint': 'Results and plans.',
         'solution': 'Run both modes on representative input; compare outputs with order-independent checksums or '
                     'exceptAll; compare final plans, task counts and shuffle bytes; check outputs that depend on '
                     'partition counts (file counts, order-dependent logic).',
         'why': 'Semantics should not change, but hidden order dependence can surface.',
         'alternatives': 'Shadow runs.', 'mistakes': 'Comparing only row counts.',
         'interview': 'Checksums plus plan and task comparison.', 'related': ['#lab']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['design'], 'format': 'Open-ended',
         'q': 'Why can a job become non-deterministic when AQE is turned on, and how do you prevent it?',
         'hint': 'Order and partition ids.',
         'solution': 'Logic that depends on partition boundaries or row order (first() without ordering, '
                     'monotonically_increasing_id, spark_partition_id, unordered window frames) can change when '
                     'partitioning changes. Make such logic explicit: order deterministically and avoid depending on '
                     'partition layout.',
         'why': 'AQE changes partitioning, not semantics of well-defined queries.',
         'alternatives': 'Pin partitioning explicitly.', 'mistakes': 'Blaming AQE for latent bugs.',
         'interview': 'AQE exposes order-dependent logic.', 'related': ['#concepts']},
    ],
    'mistakes': [
        {'title': 'Fixed partition counts sized for the peak', 'why': 'Tiny tasks on normal days.',
         'detect': 'Many millisecond tasks.', 'instead': 'AQE coalescing with an advisory size.',
         'caveat': 'Explicit counts for fixed output layouts.'},
        {'title': 'Tuning from the initial plan', 'why': 'AQE changes it.', 'detect': 'isFinalPlan=false.',
         'instead': 'Read the final plan.', 'caveat': 'None.'},
        {'title': 'Expecting AQE to fix aggregation skew', 'why': 'Skew handling is for joins.',
         'detect': 'One long task in an aggregate stage.', 'instead': 'Salting or pre-aggregation.',
         'caveat': 'None.'},
        {'title': 'Switching AQE off globally after one issue', 'why': 'Loses all three optimisations.',
         'detect': 'adaptive.enabled=false in defaults.', 'instead': 'Disable the specific rule or fix the job.',
         'caveat': 'Short-term incident workaround.'},
    ],
    'decision': {
        'intro': 'Use AQE features for these situations.',
        'rows': [
            ('Partition counts wrong for some runs', 'Coalescing with an advisory size', 'Sizes by bytes.'),
            ('Join side small only after filters or aggregates', 'Run-time broadcast switch', 'Uses real size.'),
            ('Hot keys in a sort-merge join', 'Skew join split', 'Spreads one partition over tasks.'),
            ('Hot keys in an aggregation or window', 'Salting or pre-aggregation', 'AQE does not split these.'),
            ('Fixed output file count required', 'Explicit repartition(n)', 'Respected by AQE.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'In the lab, AQE coalesced 200 aggregate partitions into:', 'options': ['1', '8', '16', '200'],
             'answer': 0, 'explain': 'Small output.', 'topic': 'Coalescing'},
            {'q': 'AQE re-plans at:', 'options': ['Every operator', 'Shuffle boundaries', 'File reads', 'Writes'],
             'answer': 1, 'explain': 'Stages produce statistics.', 'topic': 'AQE'},
            {'q': 'The skewed join plan shows:', 'options': ['BroadcastHashJoin', 'SortMergeJoin(skew=true)',
                                                            'CartesianProduct', 'ShuffledHashJoin'], 'answer': 1,
             'explain': 'Skew split.', 'topic': 'Skew'},
            {'q': 'AQE skew handling covers:', 'options': ['Aggregations', 'Windows', 'Joins', 'Scans'], 'answer': 2,
             'explain': 'Joins.', 'topic': 'Limits'},
            {'q': 'explain() before running shows:', 'options': ['isFinalPlan=true', 'isFinalPlan=false',
                                                                 'No plan', 'Spark UI'], 'answer': 1,
             'explain': 'Initial plan.', 'topic': 'Plans'},
            {'q': 'repartition(400) with AQE on gives:', 'options': ['Coalesced', '400 partitions', '200', '1'],
             'answer': 1, 'explain': 'Explicit counts are respected.', 'topic': 'Repartition'},
        ],
        'assignment': '<p>Take one job, run it with AQE off and on, and record per stage: reduce partitions, join '
                      'strategies, skew splits and shuffle bytes from the final plan. Prove results are equal, and '
                      'propose partition sizing settings with reasons.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: measurements 4, equality proof 3, settings 3. Pass: 4 of '
                   '6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['AQE re-plans at shuffle boundaries using real sizes.', 'Coalesce, switch to broadcast, split '
                  'skew.', 'Read the final plan.', 'Size by bytes per partition.', 'Explicit repartition(n) is '
                  'respected.', 'Skew handling is for joins only.'],
        'terms': [('AQE', 'Adaptive Query Execution.'), ('Query stage', 'A measured part of the plan up to a shuffle '
                                                                       'or broadcast.'),
                  ('AQEShuffleRead', 'Node reading coalesced, split or local shuffle partitions.'),
                  ('Advisory size', 'Target bytes per partition.'), ('Local shuffle reader', 'Reads shuffle output '
                                                                                            'per map task.')],
        'configs': [('spark.sql.adaptive.enabled', 'true (default)', 'AQE on'),
                    ('spark.sql.adaptive.advisoryPartitionSizeInBytes', '64MB (default)', 'Target partition size'),
                    ('spark.sql.adaptive.coalescePartitions.parallelismFirst', 'true (default)',
                     'Favour parallelism'),
                    ('spark.sql.adaptive.skewJoin.skewedPartitionFactor', '5 (default)', 'Skew factor'),
                    ('spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes', '256MB (default)',
                     'Skew minimum size')],
        'practices': ['Keep AQE on.', 'High initial partitions, advisory size.', 'Capture final plans.',
                      'Prove equal results.'],
        'talking': ['AQE uses measured sizes.', 'It cannot fix aggregation skew.', 'Read isFinalPlan=true.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Performance Tuning, Adaptive Query Execution',
         'url': 'https://spark.apache.org/docs/3.5.0/sql-performance-tuning.html', 'version': 'Spark 3.5.0',
         'note': 'Coalescing, join conversion, skew join settings and defaults.'},
        {'title': 'Apache Spark 3.5: Configuration (Spark SQL)',
         'url': 'https://spark.apache.org/docs/3.5.0/configuration.html', 'version': 'Spark 3.5.0',
         'note': 'Full list of spark.sql.adaptive settings.'},
        {'title': 'Apache Spark 3.5: Web UI (SQL tab)',
         'url': 'https://spark.apache.org/docs/3.5.0/web-ui.html', 'version': 'Spark 3.5.0',
         'note': 'Where the final adaptive plan and its metrics appear after a query runs.'},
    ],
}
