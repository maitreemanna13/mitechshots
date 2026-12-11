"""Chapter: Join strategies: broadcast, sort-merge and shuffled hash joins (Module 2, Advanced Apache Spark and
PySpark).

Written from the Apache Spark 3.5 documentation and general practice; explanations, code, examples and diagrams
are original. Lab code: tools/course_code/spark_joins, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'join-strategies',
    'title': 'Join Strategies: Broadcast, Sort-Merge and Shuffled Hash Joins',
    'description': 'Know which join Spark picks and why: broadcast hash, sort-merge, shuffled hash and nested '
                   'loop joins, hints, thresholds and outer-join limits, measured.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Apache Spark 3.5. Lab tested with PySpark 3.5.0, Python 3.10 and Java 8 in local mode.',
    'lab_minutes': 50,
    'prerequisites': [
        'Shuffles and physical plans (previous chapters).',
    ],
    'objectives': [
        'Describe how broadcast hash, sort-merge, shuffled hash and nested loop joins execute.',
        'Predict the strategy Spark chooses from join type, condition, sizes, hints and settings.',
        'Use join hints and the broadcast threshold deliberately, and know when hints are ignored.',
        'Recognise outer-join and non-equi-join constraints on strategy choice.',
        'Verify a strategy change from the plan and prove results are unchanged.',
    ],
    'why': '<p>Joins are where most Spark jobs spend their time, and the strategy decides the cost. A broadcast '
           'join of a million-row fact to a thousand-row dimension shuffles nothing; the same join as a sort-merge '
           'join shuffles 1,001,000 rows and sorts both sides. The results are identical; the work is not.</p>'
           '<p>Spark usually chooses well, but it relies on size estimates, settings and the join\'s shape. This '
           'chapter shows how it decides, how to steer it, and how to check what it actually did.</p>',
    'roles': ['Senior Data Engineer', 'Big Data Engineer', 'Analytics Engineer'],
    'outcomes': [
        'A measured comparison of seven joins: operator, exchanges, sorts, rows shuffled and rows broadcast.',
        'Evidence that every strategy returns the same rows.',
        'A decision table for choosing and forcing strategies.',
    ],
    'concepts': {
        'simple': '''
<p>Spark has several ways to join two tables:</p>
<ul>
<li><strong>Broadcast hash join:</strong> the small table is copied to every executor and held in memory as a hash
table; the large table is joined where it already is. No shuffle of the large table.</li>
<li><strong>Sort-merge join:</strong> both tables are shuffled by the join key, sorted, then merged. Works for any
size; the default for large equi-joins.</li>
<li><strong>Shuffled hash join:</strong> both tables are shuffled by key; one side of each partition is built into a
hash table. No sort.</li>
<li><strong>Nested loop join:</strong> every row of one side is compared with every row of the other. Used for
conditions that are not equalities (ranges, inequalities).</li>
</ul>
<p>Spark broadcasts automatically when it estimates one side is under
<code>spark.sql.autoBroadcastJoinThreshold</code> (10 MB by default).</p>''',
        'intermediate': '''
<p><strong>Measured in the lab</strong> (1,000,000-row fact, 1,000-row dimension):</p>
<ul>
<li>Sort-merge: 2 exchanges, 2 sorts, 1,001,000 rows shuffled.</li>
<li>Broadcast (hint or automatic): 0 exchanges, 0 sorts, 1,000 rows broadcast.</li>
<li>Shuffled hash (hint): 2 exchanges, no sorts, 1,001,000 rows shuffled.</li>
</ul>
<p>All three return the same 833,328 rows.</p>
<p><strong>Hints.</strong> <code>F.broadcast(df)</code> or the <code>BROADCAST</code> hint, <code>MERGE</code>
(sort-merge), <code>SHUFFLE_HASH</code> and <code>SHUFFLE_REPLICATE_NL</code> (nested loop). In SQL:
<code>SELECT /*+ BROADCAST(d) */ ...</code>. A hint is a request: Spark ignores it when the strategy cannot
execute the join correctly.</p>
<p><strong>Outer joins.</strong> The side whose rows must all be kept (the left side of a left join) cannot be the
broadcast side, because no single executor sees all of the other side to decide which preserved rows are
unmatched. In the lab, a left join with the right side broadcast is a broadcast hash join; asking to broadcast the
left side is ignored and Spark falls back to sort-merge. A full outer join cannot use a broadcast hash join.</p>''',
        'advanced': '''
<p><strong>How Spark chooses</strong> for an equi-join (simplified, Spark 3.5):</p>
<ol>
<li>Hints, in priority order: BROADCAST, MERGE, SHUFFLE_HASH, SHUFFLE_REPLICATE_NL, if valid for the join type.</li>
<li>Broadcast hash join if a valid build side is estimated below the broadcast threshold.</li>
<li>Shuffled hash join if sort-merge is not preferred (<code>spark.sql.join.preferSortMergeJoin=false</code>) and a
side is small enough per partition to build a hash table, or if keys are not sortable.</li>
<li>Sort-merge join otherwise.</li>
</ol>
<p>For non-equi conditions: broadcast nested loop join if a side can be broadcast, else a Cartesian product (inner)
or broadcast nested loop join. In the lab the range join on amount bands broadcasts 5 rows and compares each of the
1,000,000 fact rows against them.</p>
<p><strong>Estimates can be wrong.</strong> The threshold applies to Spark's size estimate, which after filters,
UDFs or file formats without statistics may be far off. Adaptive Query Execution corrects this at run time: after a
shuffle stage reveals the real size, it can switch a planned sort-merge join to a broadcast join
(<code>spark.sql.adaptive.autoBroadcastJoinThreshold</code>).</p>
<p><strong>Broadcast costs.</strong> The broadcast side is collected to the driver, then sent to every executor,
and held in memory as a hash table in each. Broadcasting hundreds of megabytes to hundreds of executors stresses
the driver and memory, and <code>spark.sql.broadcastTimeout</code> (300 seconds by default) can expire.</p>''',
        'architect': '''
<p><strong>Design for cheap joins:</strong></p>
<ul>
<li>Keep dimensions narrow and filtered so they broadcast; select only the columns the join needs.</li>
<li>For repeated large-to-large joins on the same key, store both tables bucketed (or with a table format's
partitioning that supports storage-partitioned joins) so the join needs no exchange.</li>
<li>Pre-aggregate the large side before joining when the output grain allows it.</li>
<li>Replace range joins on large tables with equi-joins on a derived key (a band or date bucket) where possible.</li>
</ul>
<p><strong>Policy on hints.</strong> Hints freeze a decision that data growth may invalidate: a "small" dimension
broadcast today may be gigabytes next year. Prefer AQE and good statistics; use hints with a comment explaining
the size assumption, and monitor broadcast sizes.</p>
<p><strong>Skew</strong> affects shuffle-based joins only; broadcast joins are immune to skew on the large side.
That is one reason broadcasting the small side is often the first fix for a skewed join (see the data skew
chapter).</p>''',
    },
    'diagrams': [
        {
            'id': 'broadcast-vs-smj',
            'title': 'Broadcast hash join versus sort-merge join',
            'caption': 'From the lab. Broadcasting 1,000 rows avoids shuffling and sorting 1,001,000.',
            'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="bs-t bs-d" class="dg">
<title id="bs-t">Broadcast hash join and sort-merge join</title>
<desc id="bs-d">Broadcast hash join: the 1000-row dimension is sent to each executor and the fact partitions are joined in place with no shuffle. Sort-merge join: both fact and dimension are shuffled by key into partitions, each side sorted, then merged; 1001000 rows shuffled.</desc>
<text class="dg-txt" x="20" y="22">Broadcast hash join</text>
<rect class="dg-acc" x="20" y="35" width="130" height="34" rx="4"/><text class="dg-txt" x="30" y="57">dim, 1,000 rows</text>
<g class="dg-box"><rect x="200" y="30" width="120" height="26" rx="3"/><rect x="200" y="62" width="120" height="26" rx="3"/><rect x="200" y="94" width="120" height="26" rx="3"/></g>
<g class="dg-mut"><text x="208" y="48">fact part + hash</text><text x="208" y="80">fact part + hash</text><text x="208" y="112">fact part + hash</text></g>
<g class="dg-line"><line x1="150" y1="52" x2="200" y2="43"/><line x1="150" y1="52" x2="200" y2="75"/><line x1="150" y1="52" x2="200" y2="107"/></g>
<text class="dg-mut" x="20" y="140">0 exchanges, 0 sorts</text>
<text class="dg-txt" x="360" y="22">Sort-merge join</text>
<rect class="dg-box" x="360" y="35" width="100" height="30" rx="4"/><text class="dg-txt" x="370" y="55">fact 1M</text>
<rect class="dg-box" x="360" y="80" width="100" height="30" rx="4"/><text class="dg-txt" x="370" y="100">dim 1,000</text>
<rect class="dg-warn" x="480" y="35" width="70" height="75" rx="4"/><text class="dg-txt" x="487" y="68">shuffle</text><text class="dg-txt" x="487" y="86">+ sort</text>
<rect class="dg-box" x="570" y="35" width="60" height="75" rx="4"/><text class="dg-txt" x="578" y="76">merge</text>
<g class="dg-line"><line x1="460" y1="50" x2="480" y2="60"/><line x1="460" y1="95" x2="480" y2="85"/><line x1="550" y1="72" x2="570" y2="72"/></g>
<text class="dg-mut" x="360" y="140">2 exchanges, 2 sorts, 1,001,000 rows shuffled</text>
<text class="dg-mut" x="20" y="200">Same 833,328 output rows from both.</text>
</svg>''',
        },
        {
            'id': 'strategy-tree',
            'title': 'How Spark chooses (equi-joins)',
            'caption': 'Simplified decision order in Spark 3.5. Hints are honoured only when valid for the join type.',
            'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="st-t st-d" class="dg">
<title id="st-t">Join strategy selection</title>
<desc id="st-d">First, a valid hint decides. Otherwise, if a valid build side is under the broadcast threshold, broadcast hash join. Otherwise, if sort-merge is not preferred and one side is small per partition, shuffled hash join. Otherwise sort-merge join. Non-equi conditions use broadcast nested loop join or a Cartesian product.</desc>
<rect class="dg-box" x="20" y="20" width="260" height="34" rx="4"/><text class="dg-txt" x="30" y="42">1 valid hint? use it</text>
<rect class="dg-acc" x="20" y="70" width="260" height="34" rx="4"/><text class="dg-txt" x="30" y="92">2 side under threshold? broadcast hash</text>
<rect class="dg-box" x="20" y="120" width="260" height="34" rx="4"/><text class="dg-txt" x="30" y="142">3 hash preferred, side small? shuffled hash</text>
<rect class="dg-warn" x="20" y="170" width="260" height="34" rx="4"/><text class="dg-txt" x="30" y="192">4 otherwise sort-merge</text>
<g class="dg-line"><line x1="150" y1="54" x2="150" y2="70"/><line x1="150" y1="104" x2="150" y2="120"/><line x1="150" y1="154" x2="150" y2="170"/></g>
<rect class="dg-box" x="330" y="70" width="290" height="84" rx="4"/>
<text class="dg-txt" x="340" y="92">Not an equality condition?</text>
<text class="dg-mut" x="340" y="116">broadcast nested loop join if a side</text><text class="dg-mut" x="340" y="134">can be broadcast; else Cartesian product</text>
<text class="dg-mut" x="330" y="190">AQE may switch 4 to 2 at run time.</text>
</svg>''',
        },
        {
            'id': 'outer-sides',
            'title': 'Which side an outer join can broadcast',
            'caption': 'From the lab: broadcasting the right side of a left join works; asking to broadcast the left '
                       'side is ignored and Spark uses sort-merge.',
            'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="os-t os-d" class="dg">
<title id="os-t">Broadcast side restrictions for outer joins</title>
<desc id="os-d">Left outer join: right side can be broadcast, left cannot. Right outer join: left side can be broadcast, right cannot. Full outer join: no broadcast hash join. Inner join: either side.</desc>
<g class="dg-txt"><text x="20" y="30">join type</text><text x="200" y="30">can broadcast</text><text x="400" y="30">cannot broadcast</text></g>
<g class="dg-mut"><text x="20" y="56">inner</text><text x="20" y="80">left outer</text><text x="20" y="104">right outer</text><text x="20" y="128">full outer</text></g>
<g class="dg-acc"><rect x="200" y="42" width="120" height="20" rx="3"/><rect x="200" y="66" width="120" height="20" rx="3"/><rect x="200" y="90" width="120" height="20" rx="3"/></g>
<g class="dg-txt"><text x="208" y="57">either side</text><text x="208" y="81">right</text><text x="208" y="105">left</text></g>
<g class="dg-warn"><rect x="400" y="66" width="120" height="20" rx="3"/><rect x="400" y="90" width="120" height="20" rx="3"/><rect x="400" y="114" width="120" height="20" rx="3"/></g>
<g class="dg-txt"><text x="408" y="81">left</text><text x="408" y="105">right</text><text x="408" y="129">both</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Run the same joins under different strategies and settings, read the operator, exchanges, sorts and '
                'rows moved from each executed plan, and confirm identical results.',
        'setup': '<p>Python 3.9 or later, <code>pip install pyspark==3.5.0</code>, Java 8, 11 or 17. Local mode, about '
                 'a minute. Automatic broadcast is switched off at the start so the default strategy is visible, then '
                 'switched on for one experiment.</p>',
        'steps': [
            '<strong>Read <code>tables</code>.</strong> A 1,000,000-row fact (200 of its 1,200 merchant ids have no '
            'dimension row), a 1,000-row dimension and 5 amount bands.',
            '<strong>Predict</strong> the operator, exchanges and sorts for each experiment.',
            '<strong>Run it.</strong> <code>python joins_lab.py</code>.',
            '<strong>Equi-joins.</strong> Compare sort-merge, broadcast and shuffled hash rows.',
            '<strong>Threshold.</strong> With the 10 MB threshold on, Spark broadcasts without a hint.',
            '<strong>Outer joins.</strong> One broadcast works, one is ignored.',
            '<strong>Range join.</strong> Broadcast nested loop join over 5 bands. Then run the tests.',
        ],
        'code': [
            {'title': 'joins_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_joins/joins_lab.py',
             'output': 'spark_joins/joins_lab'},
            {'title': 'spark_metrics.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_joins/spark_metrics.py'},
            {'title': 'test_joins_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_joins/test_joins_lab.py'},
        ],
        'verify': '''<ul>
<li>Sort-merge: 2 exchanges, 2 sorts, 1,001,000 shuffled. Broadcast: 0, 0, 0, 1,000 broadcast.</li>
<li>Shuffled hash: 2 exchanges, 0 sorts.</li>
<li>Inner joins: 833,328 rows each; left joins: 1,000,000.</li>
<li>Left join with left side broadcast requested: SortMergeJoin.</li>
<li>Range join: BroadcastNestedLoopJoin, 5 rows broadcast, 1,000,000 out. Same rows: True.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a full outer join with a broadcast hint. Which operator appears?</li>
<li>Turn on AQE, filter the dimension inside a subquery so Spark cannot estimate its size, and check whether AQE
switches to a broadcast join at run time.</li>
<li>Replace the range join with an equi-join on <code>floor(amount / 200)</code>. Compare operators and rows.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-broadcast-oom',
            'title': 'A broadcast that grew until the driver failed',
            'industry': 'Retail',
            'kind': 'Production incident',
            'context': 'A product dimension was broadcast with a hint written when it had 50,000 rows.',
            'architecture': 'Nightly sales job joining to the dimension with F.broadcast.',
            'volume': 'Illustrative: the dimension grew to tens of millions of rows with many attributes.',
            'problem': 'Driver out-of-memory errors and broadcast timeouts.',
            'symptoms': '<ul><li>Failures in the broadcast exchange; driver memory spikes.</li></ul>',
            'impact': 'Nightly reporting failed.',
            'investigation': '<ol><li>Measure the broadcast side\'s size.</li><li>Find the hard-coded hint.</li></ol>',
            'root_cause': 'A hint fixed a size assumption that no longer held.',
            'mitigation': 'Remove the hint; let Spark choose sort-merge.',
            'solution': 'Select only needed columns and filter to active products so the dimension is small again; '
                        'rely on AQE and statistics instead of a hint; alert on broadcast size.',
            'steps': '<ol><li>Remove the hint.</li><li>Narrow the dimension.</li><li>Enable AQE.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Narrow, then let Spark decide',
                     'src': '''products_small = (products.filter("is_active")
                          .select("product_id", "category", "brand"))
sales.join(products_small, "product_id")   # no hint; AQE may still broadcast if small'''},
            'alternatives': '<ul><li>Bucket both tables if both are large.</li></ul>',
            'tradeoffs': 'Without the hint, Spark may sort-merge when estimates are poor.',
            'validation': 'Broadcast size within limits; job stable.',
            'monitoring': 'Broadcast exchange data size per run.',
            'interview': '"A broadcast hint outlived its size assumption. We narrowed the dimension and let AQE decide."',
        },
        {
            'id': 'sc-range-join',
            'title': 'An IP-range lookup that never finished',
            'industry': 'Cyber security',
            'kind': 'Performance',
            'context': 'Firewall events were joined to IP ranges with between conditions.',
            'architecture': 'Range join between a large event table and a large range table.',
            'volume': 'Illustrative: billions of events, millions of ranges.',
            'problem': 'The join ran as a Cartesian product.',
            'symptoms': '<ul><li>CartesianProduct or BroadcastNestedLoopJoin in the plan; output stalled.</li></ul>',
            'impact': 'Detection pipeline delayed.',
            'investigation': '<ol><li>Read the plan.</li><li>Count candidate comparisons.</li></ol>',
            'root_cause': 'Non-equi conditions cannot use hash or sort-merge joins.',
            'mitigation': 'Restrict to recent events.',
            'solution': 'Add an equality on a derived bucket (for example the first octets of the IP, with ranges '
                        'exploded to each bucket they cover), then apply the range condition within buckets.',
            'steps': '<ol><li>Derive bucket keys.</li><li>Explode ranges per bucket.</li><li>Join on bucket, filter '
                     'on range.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Equi-join on a bucket, then range filter',
                     'src': '''events_b = events.withColumn("bucket", F.col("ip_num") / (1 << 16)).withColumn("bucket", F.floor("bucket"))
ranges_b = ranges.withColumn("bucket", F.explode(F.sequence(F.floor(F.col("lo") / (1 << 16)),
                                                            F.floor(F.col("hi") / (1 << 16)))))
events_b.join(ranges_b, "bucket").filter("ip_num BETWEEN lo AND hi")'''},
            'alternatives': '<ul><li>Broadcast the range table if it is small enough.</li></ul>',
            'tradeoffs': 'Exploding ranges adds rows on the small side.',
            'validation': 'Same matches on a sample; plan shows an equi-join.',
            'monitoring': 'Rows per bucket.',
            'interview': '"A range join became a nested loop. We added an equality on a bucket key so Spark could '
                         'hash or sort-merge, then filtered the range."',
        },
        {
            'id': 'sc-estimate-wrong',
            'title': 'A small filtered table joined with sort-merge',
            'industry': 'Logistics',
            'kind': 'Performance',
            'context': 'A large shipments table was joined to depots filtered by a Python UDF.',
            'architecture': 'Static planning with AQE off.',
            'volume': 'Illustrative: a few hundred depots after filtering.',
            'problem': 'The join shuffled billions of shipment rows.',
            'symptoms': '<ul><li>SortMergeJoin though one side was tiny.</li></ul>',
            'impact': 'Long runs.',
            'investigation': '<ol><li>Check Spark\'s size estimate for the filtered side: unknown, so large.</li></ol>',
            'root_cause': 'Spark could not estimate the size after the UDF filter.',
            'mitigation': 'Broadcast hint.',
            'solution': 'Enable AQE so the real size switches the join to broadcast at run time; replace the UDF '
                        'with built-ins.',
            'steps': '<ol><li>Enable AQE.</li><li>Rewrite the filter.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Let AQE use real sizes',
                     'src': '''spark.conf.set("spark.sql.adaptive.enabled", "true")
spark.conf.set("spark.sql.adaptive.autoBroadcastJoinThreshold", "64MB")'''},
            'alternatives': '<ul><li>A hint with a documented size assumption.</li></ul>',
            'tradeoffs': 'AQE needs a shuffle stage to measure.',
            'validation': 'Plan shows a broadcast join after AQE.',
            'monitoring': 'Join strategies in key jobs.',
            'interview': '"Spark could not estimate the filtered side, so it planned sort-merge. AQE switched it to '
                         'broadcast using the real size."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['strategies'], 'format': 'Conceptual',
         'q': 'Name Spark\'s main join strategies and when each is used.',
         'hint': 'Four.',
         'solution': 'Broadcast hash join (one small side), sort-merge join (large equi-joins, default), shuffled '
                     'hash join (when hash is preferred or hinted), broadcast nested loop join or Cartesian product '
                     '(non-equi conditions).',
         'why': 'Different costs for different shapes.', 'alternatives': 'Storage-partitioned joins with '
                                                                         'compatible table layouts.',
         'mistakes': 'Assuming all joins shuffle.', 'interview': 'Broadcast, sort-merge, shuffled hash, nested loop.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['broadcast'], 'format': 'Multiple choice',
         'q': 'Default spark.sql.autoBroadcastJoinThreshold:', 'options': ['1 MB', '10 MB', '100 MB', '1 GB'],
         'answer': 1, 'hint': 'Default.', 'solution': '10 MB.', 'why': 'Conservative to protect memory.',
         'alternatives': 'AQE has its own threshold setting.', 'mistakes': 'Raising it far without checking memory.',
         'interview': '10 MB by default.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['broadcast'], 'format': 'Conceptual',
         'q': 'Why does a broadcast join avoid shuffling the large table?',
         'hint': 'Where the small table goes.',
         'solution': 'The small table is copied to every executor, so each partition of the large table can be '
                     'joined locally.',
         'why': 'No need to co-locate keys.', 'alternatives': 'Bucketing co-locates both sides.',
         'mistakes': 'Broadcasting the large side.', 'interview': 'Move the small table, not the big one.',
         'related': ['#diagrams']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['hints'], 'format': 'Conceptual',
         'q': 'How do you request a broadcast join in PySpark and in SQL?',
         'hint': 'Function and comment hint.',
         'solution': 'F.broadcast(df) or df.hint("broadcast") in PySpark; SELECT /*+ BROADCAST(d) */ in SQL.',
         'why': 'Overrides size estimates.', 'alternatives': 'Raise the threshold.', 'mistakes': 'Hinting tables '
                                                                                                 'that will grow.',
         'interview': 'broadcast() or the BROADCAST hint.', 'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['outer'], 'format': 'Debugging',
         'q': 'You hint to broadcast the left side of a left outer join, but the plan shows SortMergeJoin. Why?',
         'hint': 'Preserved side.',
         'solution': 'The preserved side of an outer join cannot be the broadcast build side; Spark ignores the '
                     'invalid hint. Broadcast the right side instead, or accept sort-merge.',
         'why': 'Unmatched preserved rows need the whole other side.', 'alternatives': 'Rewrite as right join if '
                                                                                      'semantics allow.',
         'mistakes': 'Assuming hints are always obeyed.', 'interview': 'Outer joins broadcast only the non-preserved '
                                                                       'side.',
         'related': ['#diagrams']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['smj'], 'format': 'Conceptual',
         'q': 'Why does a sort-merge join have Sort operators on both sides?',
         'hint': 'Merge.',
         'solution': 'After shuffling by key, each partition of both sides is sorted by key so matching keys can be '
                     'merged in one pass.',
         'why': 'Merge needs sorted inputs.', 'alternatives': 'Shuffled hash join skips sorts.',
         'mistakes': 'Thinking the sort is a global order.', 'interview': 'Shuffle, sort per partition, merge.',
         'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['shj'], 'format': 'Technology selection',
         'q': 'When might a shuffled hash join beat a sort-merge join?',
         'hint': 'Sorting cost.',
         'solution': 'When one side is much smaller per partition, so building a hash table is cheap and avoids '
                     'sorting both sides. Risky if partitions of the build side do not fit in memory.',
         'why': 'Saves sorts.', 'alternatives': 'Broadcast if the side is small overall.',
         'mistakes': 'Using it with skewed build sides.', 'interview': 'Hash when the build side is small per '
                                                                       'partition.',
         'related': ['#concepts']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['nonequi'], 'format': 'Debugging',
         'q': 'A join on amount BETWEEN lo AND hi runs as BroadcastNestedLoopJoin. Is that wrong?',
         'hint': 'Non-equi.',
         'solution': 'No; non-equi conditions cannot use hash or sort-merge joins. It is fine when the broadcast side '
                     'is tiny (5 bands in the lab); for large range tables add an equi-join on a derived bucket.',
         'why': 'Comparisons grow with the product of sizes.', 'alternatives': 'Band the values into a key.',
         'mistakes': 'Range joins between two large tables.', 'interview': 'Non-equi means nested loop; add a bucket '
                                                                           'key.',
         'related': ['#scenarios']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['aqe'], 'format': 'Configuration',
         'q': 'How can AQE change a join strategy at run time?',
         'hint': 'Real sizes after a shuffle stage.',
         'solution': 'After a shuffle stage completes, AQE knows the real size of that side; if it is below '
                     'spark.sql.adaptive.autoBroadcastJoinThreshold it replans the sort-merge join as a broadcast '
                     'join.',
         'why': 'Estimates are often wrong after filters.', 'alternatives': 'Statistics and CBO.',
         'mistakes': 'Expecting AQE to change joins with no shuffle stage before them.',
         'interview': 'AQE converts sort-merge to broadcast from real sizes.',
         'related': ['advanced-spark-pyspark/aqe-partition-sizing']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['broadcast-cost'], 'format': 'Architecture design',
         'q': 'What are the costs and limits of broadcasting a 500 MB table to 200 executors?',
         'hint': 'Driver, network, memory.',
         'solution': 'The driver collects and serialises it; each executor receives and builds a hash table, often '
                     'several times the serialised size in memory; network traffic multiplies; the broadcast timeout '
                     'may expire. Usually narrow or filter it, or use sort-merge.',
         'why': 'Broadcast cost scales with executors.', 'alternatives': 'Bucketing.',
         'mistakes': 'Raising the threshold to gigabytes.', 'interview': 'Broadcast small, narrow tables only.',
         'related': ['#scenarios']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['skew'], 'format': 'Scenario',
         'q': 'A sort-merge join has one huge task due to a hot key. How can join strategy help?',
         'hint': 'Broadcast is immune to skew.',
         'solution': 'If the other side is small enough, broadcast it: no shuffle, so the hot key is not '
                     'concentrated. Otherwise use AQE skew-join handling or salting.',
         'why': 'Skew comes from shuffling by key.', 'alternatives': 'Isolate hot keys.',
         'mistakes': 'Adding executors.', 'interview': 'Broadcast first; else AQE skew join or salting.',
         'related': ['advanced-spark-pyspark/data-skew-production-troubleshooting']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['bucketing'], 'format': 'Architecture design',
         'q': 'How do you remove the exchanges from a recurring large-to-large join?',
         'hint': 'Pre-partition storage.',
         'solution': 'Write both tables bucketed by the join key into the same number of buckets (or use '
                     'storage-partitioned joins with a supporting table format), so Spark knows matching keys are '
                     'already co-located.',
         'why': 'The distribution requirement is already satisfied.', 'alternatives': 'Pre-joined tables.',
         'mistakes': 'Different bucket counts or keys.', 'interview': 'Co-partitioned storage avoids the shuffle.',
         'related': ['advanced-sql-data-modelling/indexing-partitioning-bucketing']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['policy'], 'format': 'Architecture design',
         'q': 'Write a team policy on join hints.',
         'hint': 'When, how documented, how monitored.',
         'solution': 'Prefer AQE and statistics; allow hints only with a comment stating the size assumption and '
                     'evidence; monitor broadcast sizes and alert above a limit; review hints when tables grow; '
                     'never broadcast tables expected to grow without bound.',
         'why': 'Hints freeze decisions.', 'alternatives': 'Ban hints entirely.', 'mistakes': 'Unreviewed hints.',
         'interview': 'Hints documented, measured, reviewed.', 'related': ['#scenarios']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['modelling'], 'format': 'Open-ended',
         'q': 'How can data modelling make joins cheaper before tuning Spark?',
         'hint': 'Narrow dimensions, grain.',
         'solution': 'Narrow, conformed dimensions that broadcast; surrogate integer keys; facts at a grain that '
                     'avoids joining detail when aggregates suffice; pre-joined wide tables for heavy read paths; '
                     'avoid range joins by modelling bands as keys.',
         'why': 'The cheapest join is a small or avoided one.', 'alternatives': 'Denormalise.',
         'mistakes': 'Joining raw wide tables repeatedly.', 'interview': 'Model for broadcastable dimensions.',
         'related': ['advanced-sql-data-modelling/dimensional-modelling-grain']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['verify'], 'format': 'Open-ended',
         'q': 'How do you prove a join strategy change did not change results?',
         'hint': 'Multiset equality.',
         'solution': 'Compare counts and order-independent aggregates (sums, hashes) or exceptAll both ways on a '
                     'representative sample, as the lab does; include NULL keys and unmatched rows in the test data.',
         'why': 'Strategy changes should not change semantics, but hints and rewrites can.',
         'alternatives': 'Golden-output tests.', 'mistakes': 'Comparing only row counts.',
         'interview': 'Multiset equality tests on edge-case data.', 'related': ['#lab']},
    ],
    'mistakes': [
        {'title': 'Hard-coded broadcast hints', 'why': 'Tables grow.', 'detect': 'Broadcast failures or timeouts.',
         'instead': 'AQE, narrow dimensions, documented hints.', 'caveat': 'Stable tiny tables are fine.'},
        {'title': 'Expecting invalid hints to apply', 'why': 'Spark ignores them silently.', 'detect': 'Plan shows '
                                                                                                     'another join.',
         'instead': 'Check the plan.', 'caveat': 'None.'},
        {'title': 'Large range joins', 'why': 'Nested loop cost.', 'detect': 'BroadcastNestedLoopJoin or Cartesian '
                                                                             'with large sides.',
         'instead': 'Bucket keys plus filters.', 'caveat': 'Tiny lookup sides are fine.'},
        {'title': 'Joining wide tables', 'why': 'Bigger shuffles and broadcasts.', 'detect': 'Large exchange or '
                                                                                            'broadcast sizes.',
         'instead': 'Select join columns.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Choose the join strategy by shape and size.',
        'rows': [
            ('One side small and stable', 'Broadcast hash join', 'No shuffle of the large side.'),
            ('Both sides large, equi-join', 'Sort-merge join', 'Scales to any size.'),
            ('Build side small per partition, sort costly', 'Shuffled hash join', 'Skips sorts.'),
            ('Range or inequality condition', 'Nested loop with small side, or bucket key', 'Only option for non-equi.'),
            ('Repeated large join on one key', 'Bucketed tables', 'No exchange.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Rows shuffled by the sort-merge join in the lab:', 'options': ['0', '1,000', '1,001,000',
                                                                                 '833,328'],
             'answer': 2, 'explain': 'Both sides.', 'topic': 'Sort-merge'},
            {'q': 'Sorts in a shuffled hash join:', 'options': ['0', '1', '2', '4'], 'answer': 0,
             'explain': 'Hash, not sort.', 'topic': 'Shuffled hash'},
            {'q': 'A left join can broadcast:', 'options': ['Left', 'Right', 'Both', 'Neither'], 'answer': 1,
             'explain': 'Non-preserved side.', 'topic': 'Outer joins'},
            {'q': 'A range condition uses:', 'options': ['Sort-merge', 'Broadcast hash', 'Nested loop',
                                                         'Shuffled hash'], 'answer': 2,
             'explain': 'Non-equi.', 'topic': 'Non-equi'},
            {'q': 'Which is immune to skew on the large side?', 'options': ['Sort-merge', 'Shuffled hash',
                                                                            'Broadcast hash', 'None'], 'answer': 2,
             'explain': 'No shuffle.', 'topic': 'Skew'},
            {'q': 'AQE can convert sort-merge to:', 'options': ['Cartesian', 'Broadcast hash', 'Nested loop',
                                                                'Nothing'], 'answer': 1,
             'explain': 'From real sizes.', 'topic': 'AQE'},
        ],
        'assignment': '<p>For three joins in a real or sample pipeline, record the strategy, exchanges, sorts and rows '
                      'moved; justify whether each is right for the data sizes; change one (narrowing, AQE, bucketing '
                      'or a documented hint), re-measure and prove results are unchanged.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: analysis 3, change 3, measurements 2, equality proof 2. '
                   'Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Broadcast small sides; no shuffle of the large side.', 'Sort-merge: shuffle, sort, merge.',
                  'Shuffled hash: shuffle, hash, no sort.', 'Non-equi: nested loop.', 'Outer joins broadcast only '
                  'the non-preserved side.', 'Hints are requests; check the plan.', 'AQE fixes bad estimates.'],
        'terms': [('BHJ', 'Broadcast hash join.'), ('SMJ', 'Sort-merge join.'), ('SHJ', 'Shuffled hash join.'),
                  ('BNLJ', 'Broadcast nested loop join.'), ('Build side', 'Side turned into a hash table.')],
        'configs': [('spark.sql.autoBroadcastJoinThreshold', '10 MB (default)', 'Automatic broadcast'),
                    ('spark.sql.broadcastTimeout', '300 s (default)', 'Broadcast wait'),
                    ('spark.sql.join.preferSortMergeJoin', 'true (default)', 'Prefer SMJ over SHJ'),
                    ('spark.sql.adaptive.autoBroadcastJoinThreshold', 'unset: uses the static threshold',
                     'AQE run-time broadcast')],
        'practices': ['Narrow dimensions.', 'Document hints.', 'Monitor broadcast sizes.', 'Prove equal results.'],
        'talking': ['Move the small table.', 'Hints can be ignored.', 'Non-equi needs a bucket key at scale.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Join hints (SQL reference)',
         'url': 'https://spark.apache.org/docs/3.5.0/sql-ref-syntax-qry-select-hints.html', 'version': 'Spark 3.5.0',
         'note': 'BROADCAST, MERGE, SHUFFLE_HASH, SHUFFLE_REPLICATE_NL and priorities.'},
        {'title': 'Apache Spark 3.5: Performance Tuning (join strategy hints, AQE)',
         'url': 'https://spark.apache.org/docs/3.5.0/sql-performance-tuning.html', 'version': 'Spark 3.5.0',
         'note': 'Broadcast threshold and AQE join conversion.'},
        {'title': 'PySpark 3.5 API: pyspark.sql.functions.broadcast',
         'url': 'https://spark.apache.org/docs/3.5.0/api/python/reference/pyspark.sql/api/pyspark.sql.functions.broadcast.html',
         'version': 'PySpark 3.5.0', 'note': 'Broadcast marker in the DataFrame API.'},
    ],
}
