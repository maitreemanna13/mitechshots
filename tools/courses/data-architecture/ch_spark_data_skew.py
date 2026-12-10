"""Chapter: Data skew and production troubleshooting (Module 2, Advanced Apache Spark and PySpark).

Facts checked against the Apache Spark 3.5 SQL performance tuning page and configuration reference, and against
the OptimizeSkewedJoin rule in the Spark 3.5 source. Lab code: tools/course_code/spark_skew, run by
tools/test_course_code.py with PySpark 3.5.0.
"""

S = 'advanced-spark-pyspark'

CHAPTER = {
    'slug': 'data-skew-production-troubleshooting',
    'title': 'Data Skew and Production Troubleshooting in Spark',
    'description': 'Find, prove and fix data skew in Spark joins and aggregations: hot keys, NULL keys, AQE skew '
                   'joins, salting, with a tested PySpark lab.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Apache Spark 3.5 (lab tested with PySpark 3.5.0, Python 3.10, Java 8). Configuration names and '
                'defaults checked against the Spark 3.5 documentation; they are unchanged in the 4.x documentation '
                'at the time of review.',
    'lab_minutes': 60,
    'prerequisites': [
        'Comfortable with PySpark DataFrames: <code>join</code>, <code>groupBy</code>, <code>filter</code>.',
        'Know what a shuffle is and that a sort-merge join shuffles both sides by the join key.',
        'Can open the Spark UI (or the Spark History Server) and find a stage.',
    ],
    'objectives': [
        'Recognise skew from the Spark UI: task-time distribution, shuffle read size per task and spill.',
        'Profile a key column and prove which keys cause the imbalance, including NULL and default values.',
        'Choose between broadcast, Adaptive Query Execution (AQE) skew handling, NULL isolation, salting and a '
        'separate hot-key path, and explain why.',
        'Prove a fix returns exactly the same rows as the original query before it reaches production.',
        'Put monitoring in place so the next hot key is caught before it breaks an SLA.',
    ],
    'why': '<p>Most slow Spark jobs that "suddenly" miss their SLA are not short of hardware. One task in one stage '
           'is processing far more data than the others, and every other executor sits idle waiting for it. Adding '
           'nodes does not help, because the work that is late cannot be divided by the scheduler: it is all one '
           'key in one partition. Skew is one of the most common causes of long-running stages, executor '
           'out-of-memory errors and heavy disk spill, and it is a standard topic in senior data engineering '
           'interviews because the fix depends on understanding how a shuffle assigns rows to tasks.</p>',
    'roles': ['Senior Data Engineer', 'Lead Data Engineer', 'Big Data Engineer', 'Data Platform Engineer',
              'Databricks Engineer', 'Data Architect (for platform standards and design reviews)'],
    'outcomes': [
        'A repeatable troubleshooting method for a slow or failing stage, from symptom to proven root cause.',
        'Working PySpark code for NULL isolation and dynamic hot-key salting, with a correctness check.',
        'A decision guide you can use in a design review or an interview.',
    ],
    'concepts': {
        'simple': '''
<p>Spark splits a big job into many small <strong>tasks</strong> that run at the same time. Before a join or a
group-by, Spark <strong>shuffles</strong> the data: every row is sent to a partition chosen from its key, so that
all rows with the same key meet in the same task.</p>
<p>That rule is what makes joins correct, and it is also what makes skew possible. If one customer has 30% of all
transactions, 30% of the rows go to one task. The stage cannot finish until that task finishes. A stage with
200 tasks where 199 take a minute and one takes an hour takes an hour.</p>
<p><strong>Skew</strong> means the work is unevenly spread across tasks because the data is unevenly spread across
keys.</p>''',
        'intermediate': '''
<p>For a sort-merge join, Spark hash-partitions both sides on the join key into
<code>spark.sql.shuffle.partitions</code> partitions (default 200). The partition for a row is the hash of its key
modulo the number of partitions. Three consequences follow:</p>
<ul>
<li><strong>A hot key cannot be split by adding partitions.</strong> Every row of the key has the same hash, so it
lands in the same partition however many partitions there are. More partitions only shrink the normal ones.</li>
<li><strong>All NULL keys land in one partition.</strong> NULL hashes to a single value. In an outer join the NULL
rows of the preserved side are shuffled (they must appear in the result), and they all go to the same task, even
though none of them can ever match.</li>
<li><strong>Default values behave like hot keys.</strong> Values such as <code>'UNKNOWN'</code>, <code>0</code>,
<code>-1</code> or an empty string, written when a source field is missing, often hold a large share of the rows.</li>
</ul>
<p>In the Spark UI, skew shows as a stage whose task summary has a maximum duration and shuffle read size far
above the median (75th percentile values close to the median, maximum many times higher), and as spill on a
few tasks only.</p>''',
        'advanced': '''
<p><strong>Adaptive Query Execution</strong> (AQE, <code>spark.sql.adaptive.enabled</code>, on by default since
Spark 3.2) re-optimises the plan at run time using the actual shuffle statistics. Its skew join handling
(<code>spark.sql.adaptive.skewJoin.enabled</code>, default true) treats a shuffle partition as skewed when it is
larger than <code>skewedPartitionFactor</code> (default 5.0) times the median partition size <em>and</em> larger
than <code>skewedPartitionThresholdInBytes</code> (default 256MB). It then splits that partition into several
tasks and replicates the matching partition of the other side to each of them.</p>
<p>Limits that matter in practice:</p>
<ul>
<li>The documentation describes skew handling for sort-merge joins. In the Spark 3.5 source the rule also handles
shuffled hash joins, and which side may be split depends on the join type: the left side for inner, cross, left
semi, left anti and left outer joins; the right side for inner, cross and right outer joins. A <strong>full outer
join is never split</strong>, because splitting either side would duplicate unmatched rows of the other.</li>
<li>AQE compares <strong>shuffle bytes</strong>, measured on the map output, after serialisation and compression.
A hot key whose rows compress very well can stay under the threshold while still dominating the row count. The
lab shows this.</li>
<li>Skew handling applies to joins. A skewed <code>groupBy</code> is softened by map-side partial aggregation for
functions such as <code>sum</code> and <code>count</code>, but not for <code>collect_list</code> or
<code>countDistinct</code>, and a window function partitioned by a hot key gets no AQE help at all.</li>
<li>If splitting would require an extra shuffle, AQE does not apply it unless
<code>spark.sql.adaptive.forceOptimizeSkewedJoin</code> (since 3.3.0, default false) is set.</li>
</ul>
<p>When AQE cannot help, the manual techniques are: drop or isolate NULL keys before the join, broadcast the small
side (<code>spark.sql.autoBroadcastJoinThreshold</code>, default 10MB, or a <code>broadcast()</code> hint), salt
the hot keys, aggregate in two phases, or route the hot keys through a separate path and union the results.</p>''',
        'architect': '''
<p>At platform level, skew is a data property, not a job property. The same hot keys appear in every pipeline that
joins on that column, so the remedies belong in shared standards rather than in one-off job fixes:</p>
<ul>
<li><strong>Contracts and defaults.</strong> Producers should send NULL, not a sentinel such as
<code>'UNKNOWN'</code>, for a missing key, and the data contract should say so. Sentinels hide data-quality
problems and create hot keys.</li>
<li><strong>Key profiling as a platform service.</strong> A daily job that records the top keys and their share
per large table and join column lets pipelines salt dynamically and lets alerts fire when a new hot key appears
(for example a new marketplace merchant onboarding).</li>
<li><strong>Platform defaults.</strong> Keep AQE on, set the advisory partition size for the platform's typical
data, and document when teams may override skew thresholds.</li>
<li><strong>Modelling choices.</strong> A many-to-one join from a huge fact table to a dimension is the usual skew
shape. A model that pre-aggregates the hot entity, or keeps a separate table for platform-scale customers, can
remove the problem upstream.</li>
<li><strong>Cost.</strong> A skewed stage keeps a whole cluster allocated for one task. On a pay-per-use
platform that idle time is a direct cost, so skew belongs in cost reviews as well as performance reviews.</li>
</ul>''',
    },
    'diagrams': [
        {
            'id': 'skew-shuffle',
            'title': 'How a hot key and NULL keys concentrate in a few shuffle partitions',
            'caption': 'Rows per partition from the lab (300,000 rows, 16 partitions, hashed on customer_id). '
                       'Partition 11 holds customer C0000001 (30% of rows), partition 6 customer C0000002 (10%), partition 10 every NULL key.',
            'svg': '''<svg viewBox="0 0 640 260" role="img" aria-labelledby="skew-shuffle-t skew-shuffle-d" class="dg">
<title id="skew-shuffle-t">Rows per shuffle partition after hashing on customer_id</title>
<desc id="skew-shuffle-d">Sixteen bars. Fourteen are about 7,500 rows. Partition 6 has 37,290 rows, mostly the second hot customer; partition 10 has 67,305 rows including 60,000 NULL keys; partition 11 has 97,545 rows, mostly the hottest customer.</desc>
<line class="dg-line" x1="40" y1="220" x2="630" y2="220"/>
<g class="dg-box">
<rect x="48" y="205" width="28" height="15"/><rect x="84" y="205" width="28" height="15"/><rect x="120" y="206" width="28" height="14"/>
<rect x="156" y="205" width="28" height="15"/><rect x="192" y="205" width="28" height="15"/><rect x="228" y="205" width="28" height="15"/>
<rect x="300" y="204" width="28" height="16"/><rect x="336" y="206" width="28" height="14"/><rect x="372" y="205" width="28" height="15"/>
<rect x="480" y="205" width="28" height="15"/><rect x="516" y="205" width="28" height="15"/><rect x="552" y="205" width="28" height="15"/><rect x="588" y="204" width="28" height="16"/>
</g>
<rect class="dg-hot" x="264" y="146" width="28" height="74"/>
<rect class="dg-null" x="408" y="86" width="28" height="119"/>
<rect class="dg-box" x="408" y="205" width="28" height="15"/>
<rect class="dg-hot" x="444" y="26" width="28" height="194"/>
<text class="dg-txt" x="278" y="140" text-anchor="middle">37k</text>
<text class="dg-txt" x="422" y="80" text-anchor="middle">67k</text>
<text class="dg-txt" x="458" y="20" text-anchor="middle">98k</text>
<text class="dg-mut" x="62" y="238" text-anchor="middle">0</text><text class="dg-mut" x="278" y="238" text-anchor="middle">6</text>
<text class="dg-mut" x="422" y="238" text-anchor="middle">10</text><text class="dg-mut" x="458" y="238" text-anchor="middle">11</text>
<text class="dg-mut" x="602" y="238" text-anchor="middle">15</text>
<text class="dg-mut" x="335" y="256" text-anchor="middle">shuffle partition</text>
<text class="dg-txt" x="60" y="40">median about 7,500 rows</text>
<text class="dg-txt" x="60" y="60">largest 97,545 rows (12.9x)</text>
<rect class="dg-null" x="490" y="40" width="12" height="12"/><text class="dg-txt" x="508" y="51">NULL keys</text>
<rect class="dg-hot" x="490" y="60" width="12" height="12"/><text class="dg-txt" x="508" y="71">hot customers</text>
</svg>''',
        },
        {
            'id': 'skew-fixes',
            'title': 'Choosing a skew remedy',
            'caption': 'A decision path for a skewed join. Check correctness first, then the cheapest remedy that works.',
            'svg': '''<svg viewBox="0 0 640 300" role="img" aria-labelledby="skew-fixes-t skew-fixes-d" class="dg">
<title id="skew-fixes-t">Decision path for a skewed join</title>
<desc id="skew-fixes-d">Start with the dominant keys. If they are NULL or a sentinel, isolate or fix them at source. Else if the other side is small, broadcast it. Else if AQE can split the join type and the skewed bytes exceed the threshold, rely on AQE. Otherwise salt the hot keys or route them through a separate path.</desc>
<defs><marker id="skew-ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" class="dg-arrow"/></marker></defs>
<rect class="dg-box" x="200" y="8" width="240" height="36" rx="6"/><text class="dg-txt" x="320" y="31" text-anchor="middle">Profile keys: which dominate?</text>
<rect class="dg-box" x="200" y="68" width="240" height="36" rx="6"/><text class="dg-txt" x="320" y="91" text-anchor="middle">NULL or sentinel value?</text>
<rect class="dg-box" x="200" y="128" width="240" height="36" rx="6"/><text class="dg-txt" x="320" y="151" text-anchor="middle">Other side small enough to broadcast?</text>
<rect class="dg-box" x="200" y="188" width="240" height="36" rx="6"/><text class="dg-txt" x="320" y="211" text-anchor="middle">Join type splittable, bytes over threshold?</text>
<rect class="dg-acc" x="470" y="68" width="160" height="36" rx="6"/><text class="dg-txt" x="550" y="91" text-anchor="middle">Isolate, fix at source</text>
<rect class="dg-acc" x="470" y="128" width="160" height="36" rx="6"/><text class="dg-txt" x="550" y="151" text-anchor="middle">Broadcast join</text>
<rect class="dg-acc" x="470" y="188" width="160" height="36" rx="6"/><text class="dg-txt" x="550" y="211" text-anchor="middle">AQE skew join</text>
<rect class="dg-acc" x="200" y="250" width="240" height="36" rx="6"/><text class="dg-txt" x="320" y="273" text-anchor="middle">Salt hot keys or separate path</text>
<g class="dg-line" marker-end="url(#skew-ar)">
<line x1="320" y1="44" x2="320" y2="66"/><line x1="320" y1="104" x2="320" y2="126"/><line x1="320" y1="164" x2="320" y2="186"/><line x1="320" y1="224" x2="320" y2="248"/>
<line x1="440" y1="86" x2="468" y2="86"/><line x1="440" y1="146" x2="468" y2="146"/><line x1="440" y1="206" x2="468" y2="206"/>
</g>
<text class="dg-mut" x="454" y="80" text-anchor="middle">yes</text><text class="dg-mut" x="454" y="140" text-anchor="middle">yes</text><text class="dg-mut" x="454" y="200" text-anchor="middle">yes</text>
<text class="dg-mut" x="334" y="120">no</text><text class="dg-mut" x="334" y="180">no</text><text class="dg-mut" x="334" y="242">no</text>
</svg>''',
        },
        {
            'id': 'skew-salting',
            'title': 'Salting a hot key',
            'caption': 'The fact side gives each hot-key row one of N salt values; the dimension row of the hot key is '
                       'replicated N times. The join key becomes (customer_id, salt), so the hot key spreads over N tasks.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="skew-salt-t skew-salt-d" class="dg">
<title id="skew-salt-t">Salting spreads one hot key over several tasks</title>
<desc id="skew-salt-d">Before: all 90,000 rows of customer C0000001 go to one task. After salting with 8 values, the fact rows are split into 8 groups of about 11,250 rows, each joined with one of 8 copies of the customer row.</desc>
<text class="dg-txt" x="20" y="24">Before</text>
<rect class="dg-hot" x="20" y="36" width="250" height="30" rx="4"/><text class="dg-txt-inv" x="145" y="56" text-anchor="middle">C0000001: 90,000 rows, 1 task</text>
<text class="dg-txt" x="340" y="24">After: key (customer_id, salt)</text>
<g class="dg-acc">
<rect x="340" y="36" width="64" height="26" rx="4"/><rect x="410" y="36" width="64" height="26" rx="4"/><rect x="480" y="36" width="64" height="26" rx="4"/><rect x="550" y="36" width="64" height="26" rx="4"/>
<rect x="340" y="68" width="64" height="26" rx="4"/><rect x="410" y="68" width="64" height="26" rx="4"/><rect x="480" y="68" width="64" height="26" rx="4"/><rect x="550" y="68" width="64" height="26" rx="4"/>
</g>
<text class="dg-mut" x="477" y="112" text-anchor="middle">8 tasks of about 11,250 rows each</text>
<text class="dg-txt" x="20" y="150">Dimension side</text>
<rect class="dg-box" x="20" y="160" width="250" height="30" rx="4"/><text class="dg-txt" x="145" y="180" text-anchor="middle">C0000001, segment: 1 row</text>
<g class="dg-box">
<rect x="340" y="160" width="30" height="30" rx="4"/><rect x="374" y="160" width="30" height="30" rx="4"/><rect x="408" y="160" width="30" height="30" rx="4"/><rect x="442" y="160" width="30" height="30" rx="4"/>
<rect x="476" y="160" width="30" height="30" rx="4"/><rect x="510" y="160" width="30" height="30" rx="4"/><rect x="544" y="160" width="30" height="30" rx="4"/><rect x="578" y="160" width="30" height="30" rx="4"/>
</g>
<text class="dg-mut" x="474" y="210" text-anchor="middle">replicated once per salt value (0 to 7)</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Build a deliberately skewed join, prove where the skew comes from, fix it three ways, and prove '
                'every fix returns exactly the same rows as the original query.',
        'setup': '''<p>You need Python 3.9 or later, Java 8, 11 or 17, and PySpark 3.5 (<code>pip install pyspark==3.5.0</code>).
The lab runs in local mode on a laptop: no cluster, no cloud account and no cost. Save the three files below in one
folder and run them from that folder.</p>
<p>The data is synthetic: 300,000 transactions for about 8,000 customers. Customer <code>C0000001</code> has 30% of
the rows, <code>C0000002</code> has 10%, and 20% have no customer at all (NULL). The required result is a
<strong>left join</strong>: every transaction is kept, with the customer's segment where one exists.</p>''',
        'steps': [
            '<strong>Generate the data</strong> (<code>lab_data.py</code>). It is deterministic, so your numbers will '
            'match the recorded output exactly.',
            '<strong>Profile the key</strong> (<code>profile_keys.py</code>): count rows per key, then count rows per '
            'shuffle partition when the data is hashed on the join key, as a sort-merge join does.',
            '<strong>Fix and verify</strong> (<code>fix_skew.py</code>): isolate NULL keys, salt the hot keys found from '
            'the data, and let AQE split the skewed partition. Each result is compared with the baseline using '
            '<code>exceptAll</code> in both directions.',
            '<strong>Read the plan.</strong> Run the AQE query yourself with <code>.explain()</code> after '
            '<code>.collect()</code> and find <code>SortMergeJoin(skew=true)</code> and '
            '<code>AQEShuffleRead coalesced and skewed</code> in the final plan.',
        ],
        'code': [
            {'title': 'lab_data.py: synthetic, deterministic skewed data', 'lang': 'python', 'status': 'tested',
             'file': 'spark_skew/lab_data.py'},
            {'title': 'profile_keys.py: prove where the skew is', 'lang': 'python', 'status': 'tested',
             'file': 'spark_skew/profile_keys.py', 'output': 'spark_skew/profile_keys'},
            {'title': 'fix_skew.py: three fixes and a correctness check', 'lang': 'python', 'status': 'tested',
             'file': 'spark_skew/fix_skew.py', 'output': 'spark_skew/fix_skew'},
        ],
        'verify': '''<ul>
<li>The profile shows partition 10 holding all 60,000 NULL rows and partition 11 the hot customer.</li>
<li>Fix A alone does not improve the ratio (13.0x): the NULL partition was not the largest. Removing NULLs is
still right, because those rows were shuffled for nothing.</li>
<li>Fix B brings the largest partition down from 97,545 to 23,250 rows (1.5x the median).</li>
<li>AQE detects the skew only when payload columns are shuffled. With the key column alone the hot key compresses
to almost nothing and stays below the threshold: AQE measures bytes, not rows.</li>
<li>All three fixes print <code>same rows as baseline: True</code>.</li>
</ul>''',
        'extend': '''<ul>
<li>Change the join to <code>inner</code> and run <code>explain()</code>. Spark adds an <code>isnotnull</code>
filter on the join key before the shuffle (it infers it from the join condition), so NULL keys are not shuffled
for an inner join. That is why NULL skew mostly appears in outer joins.</li>
<li>Change the join to <code>full</code> with the AQE settings from Fix C and check the plan: there is no
<code>skew=true</code>, because a full outer join cannot be split.</li>
<li>Choose <code>SALTS</code> from the data: for a hot key with share <em>s</em> of the rows and a target of
no partition above <em>k</em> times the median, how many salts do you need?</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-marketplace-merchant',
            'title': 'A marketplace merchant breaks the nightly card-transaction enrichment',
            'industry': 'Retail banking (card payments)',
            'kind': 'Performance incident',
            'context': 'A retail bank enriches every card transaction with merchant attributes each night. Fraud '
                       'analytics and the regulatory card-scheme report read the enriched table at 06:00.',
            'architecture': 'Daily batch on a managed Spark platform. Transactions land as Parquet partitioned by '
                            'date; the merchant dimension is a Delta table. One PySpark job joins them with a '
                            'sort-merge join (the merchant table is about 4 GB, too large to broadcast) and writes '
                            'the result partitioned by date.',
            'volume': 'About 900 million transactions a day (roughly 400 GB compressed); 3 million merchants; '
                      'shuffle partitions set to 2,000.',
            'problem': 'After a large online marketplace started processing all its sellers\' payments through one '
                       'merchant ID, the job started finishing after 06:00 several days a week.',
            'symptoms': '<ul><li>One stage takes most of the job time; in its task summary the median task takes '
                        'about a minute and the maximum takes well over an hour.</li><li>The slow task\'s shuffle read is '
                        'tens of GB; the 75th percentile is a few hundred MB.</li><li>The slow task spills to disk; '
                        'others do not. Cluster CPU is mostly idle for the last part of the stage.</li></ul>',
            'impact': 'Fraud models score the previous day late, and the regulatory report misses its internal '
                      'deadline; the operations team re-runs reports manually.',
            'investigation': '<ol><li>Open the slow stage in the Spark UI and compare the maximum and median '
                             'task duration and shuffle read: a large gap with a normal 75th percentile is skew, not '
                             'an undersized cluster.</li><li>Profile the join key: <code>groupBy(merchant_id).count()'
                             '.orderBy(desc("count")).limit(20)</code>. One merchant has about a quarter of the '
                             'rows.</li><li>Check the physical plan: AQE is on, but the final plan has no '
                             '<code>skew=true</code>.</li><li>Check the configuration: the platform team had '
                             'raised <code>skewedPartitionThresholdInBytes</code> to 10GB months earlier to stop AQE '
                             'splitting another job; the skewed partition here is just below that.</li></ol>',
            'root_cause': 'A single merchant ID now holds a large share of the fact rows, so one shuffle partition '
                          'holds them all; AQE\'s skew handling did not trigger because a platform-wide override '
                          'had raised its byte threshold above the partition size.',
            'mitigation': 'Restore the default threshold for this job only (<code>spark.conf.set</code> in the job, '
                          'not the cluster policy) and re-run; confirm the final plan shows '
                          '<code>SortMergeJoin(skew=true)</code>.',
            'solution': 'Keep AQE skew handling at platform defaults, with job-level overrides only by exception '
                        'and documented. Add dynamic salting for keys above a share threshold, driven by a daily '
                        'key-profile table, so the job stays balanced even when AQE is not enough (for example if '
                        'the join is later changed to a full outer join).',
            'steps': '<ol><li>Remove the cluster-level threshold override; add it to the one job that needed it '
                     'with a comment and an owner.</li><li>Create a daily <code>key_profile</code> table: table, column, '
                     'key, rows, share.</li><li>In the enrichment job, read the hot keys for '
                     '<code>merchant_id</code> and salt them (fact: <code>txn_id % N</code>; dimension: replicate N '
                     'times).</li><li>Add a row-count and checksum comparison against the old output on a full day '
                     'of data.</li><li>Release behind a configuration flag; keep the old code path for one week.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Hot keys read from a profile table',
                     'src': '''hot = [r.key for r in spark.table("platform.key_profile")
        .where("table_name = 'card_txn' AND column_name = 'merchant_id' AND share > 0.01")
        .select("key").collect()]
salts = 16  # sized so share / salts stays close to the median partition share
is_hot = F.col("merchant_id").isin(hot)
txn_s = txn.withColumn("salt", F.when(is_hot, F.col("txn_id") % salts).otherwise(F.lit(0)))
mer_s = merchants.withColumn("salt", F.explode(
    F.when(is_hot, F.sequence(F.lit(0), F.lit(salts - 1))).otherwise(F.array(F.lit(0)))))
enriched = txn_s.join(mer_s, ["merchant_id", "salt"], "left").drop("salt")'''},
            'alternatives': '<ul><li>Rely on AQE alone: simplest, but depends on the join type and on byte '
                            'statistics.</li><li>Separate path: join the hot merchant\'s rows with a broadcast of its '
                            'single dimension row, join the rest normally, and union. Very efficient for one or two '
                            'known keys; more code paths to test.</li><li>Ask for a sub-merchant ID from the scheme '
                            'data so the hot key becomes many keys: the best model, but depends on another team.</li></ul>',
            'tradeoffs': 'Salting adds a column, replicates a few dimension rows and makes the code harder to read. '
                         'AQE is free but invisible: a later configuration change can silently switch it off, as '
                         'happened here. The separate path is fastest for known keys but breaks when a new hot key '
                         'appears.',
            'validation': 'Run old and new jobs on the same day of data; compare row counts, a sum of amounts and '
                          '<code>exceptAll</code> on a sample of partitions. In the Spark UI the stage\'s maximum task '
                          'time should be within a few times the median.',
            'monitoring': 'Alert when any key\'s share in <code>key_profile</code> crosses the threshold for the first '
                          'time; record stage duration and max/median task-time ratio per run; review every '
                          'cluster-level Spark override quarterly.',
            'interview': '"The stage was waiting on one task with tens of GB of shuffle read while the median was '
                         'a few hundred MB, which is skew, not capacity. Profiling the join key showed one merchant '
                         'with about a quarter of the rows. AQE should have split it, but a platform override had '
                         'raised the skew threshold. I restored the default for the job, then made the fix robust '
                         'with dynamic salting from a daily key profile, proved the output identical with a '
                         'row-level comparison, and added an alert for new hot keys."',
        },
        {
            'id': 'sc-null-claims',
            'title': 'NULL policy IDs make an insurance claims join run out of memory',
            'industry': 'Insurance',
            'kind': 'Failure (executor out of memory)',
            'context': 'An insurer builds a daily claims fact table for actuarial and fraud teams. Every claim must '
                       'appear, including claims not yet matched to a policy (phone claims, third-party claims).',
            'architecture': 'A PySpark job left-joins <code>claims</code> to <code>policies</code> on '
                            '<code>policy_id</code>, then to several dimensions. Runs on a fixed-size cluster.',
            'volume': '60 million claim lines; about 35% have no <code>policy_id</code> at intake; 12 million policies.',
            'problem': 'The job fails at the claims-to-policies join with executor out-of-memory errors after a new '
                       'intake channel increased the share of unmatched claims.',
            'symptoms': '<ul><li>Task failures with <code>ExecutorLostFailure</code> and container killed for '
                        'exceeding memory limits, always in the same stage.</li><li>The failing task is always the same '
                        'partition; its shuffle read is many times the others.</li><li>Retries fail the same way.</li></ul>',
            'impact': 'No claims fact for the day; fraud triage works from the previous day\'s data.',
            'investigation': '<ol><li>Count rows per key, including NULLs: <code>groupBy("policy_id").count()</code> '
                             'shows NULL as the largest key.</li><li>Note the join type: a left join must keep NULL-key '
                             'rows, so Spark shuffles them, and NULL hashes to one partition.</li><li>Check the plan: '
                             'no <code>isnotnull</code> filter on the claims side (it exists only for inner '
                             'joins).</li></ol>',
            'root_cause': 'All claims without a policy ID were shuffled to one partition, because they must be kept '
                          'by the left join and NULL always hashes to the same partition, although none of them can '
                          'match a policy.',
            'mitigation': 'Split the input: join only claims with a policy ID, and union the NULL-ID claims back with '
                          'NULL policy columns.',
            'solution': 'Make NULL isolation a standard step in the shared join helper for left and full outer joins '
                        'on nullable keys, and add a data-quality check on the share of NULL keys.',
            'steps': '<ol><li>Add <code>left_join_preserving_nulls(left, right, key)</code> to the team library.</li>'
                     '<li>Replace the direct join.</li><li>Add a check: share of NULL <code>policy_id</code> by intake '
                     'channel, with a warning threshold.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative',
                     'title': 'NULL isolation as a reusable helper (Fix A in the lab is the tested version)',
                     'src': '''def left_join_preserving_nulls(left, right, key):
    """Left join that never shuffles NULL keys: they cannot match, so they skip the join."""
    nulls = left.filter(F.col(key).isNull())
    for c in right.columns:
        if c != key:
            nulls = nulls.withColumn(c, F.lit(None).cast(right.schema[c].dataType))
    keyed = left.filter(F.col(key).isNotNull()).join(right, key, "left")
    return keyed.unionByName(nulls)'''},
            'alternatives': '<ul><li>Replace NULL with a random negative surrogate before the join: spreads the '
                            'rows, but writes fake keys that must be cleaned again.</li><li>Raise executor memory: '
                            'treats the symptom; fails again at the next growth step.</li></ul>',
            'tradeoffs': 'The union adds one extra plan branch and requires the NULL branch to match the joined '
                         'schema exactly; <code>unionByName</code> and an explicit cast keep it safe.',
            'validation': 'Compare the new output with the old on a day that succeeded before the failure: same '
                          'row count, same count of NULL policy rows, <code>exceptAll</code> empty both ways.',
            'monitoring': 'NULL share per intake channel; stage max/median task-time ratio; executor memory failures '
                          'per job.',
            'interview': '"The failing task was always the same partition. A left join keeps NULL keys, so Spark '
                         'shuffles them, and NULL hashes to one partition: a third of the data went to one task. '
                         'Those rows can never match, so I joined only non-NULL keys and unioned the NULL rows back '
                         'with typed NULL columns, then proved the output identical."',
        },
        {
            'id': 'sc-sentinel-window',
            'title': 'A sentinel session ID stalls a sessionisation window function',
            'industry': 'E-commerce (clickstream analytics)',
            'kind': 'Performance incident with a data-quality cause',
            'context': 'An online retailer builds sessions from web and app events to feed conversion dashboards.',
            'architecture': 'Events arrive from Kafka into bronze Delta tables; a batch job ranks events per session '
                            'with <code>row_number()</code> over <code>Window.partitionBy("session_id").orderBy("ts")</code>.',
            'volume': 'About 2 billion events a day.',
            'problem': 'After an app release, the sessionisation job runs for hours; turning AQE skew settings up '
                       'and down changes nothing.',
            'symptoms': '<ul><li>One task in the window stage runs far longer than the rest and spills heavily.</li>'
                        '<li>No skew-related change in the plan, whatever the AQE settings.</li></ul>',
            'impact': 'Dashboards show the previous day; marketing decisions on a campaign launch are delayed.',
            'investigation': '<ol><li>Profile <code>session_id</code>: the value <code>"0"</code> holds a large share '
                             'of the day\'s events.</li><li>Trace it: the new app version sends <code>"0"</code> when it '
                             'has not yet created a session, instead of omitting the field.</li><li>Confirm AQE cannot '
                             'help: skew join handling applies to joins, not to window partitions.</li></ol>',
            'root_cause': 'A producer bug writes a sentinel session ID for events without a session; the window '
                          'function must sort all of them in one task, and AQE has no skew remedy for windows.',
            'mitigation': 'Exclude the sentinel from the window step and process those events separately as '
                          '"unsessionised" (they have no meaningful order within a session anyway).',
            'solution': 'Fix the producer to omit the field; add a contract rule that <code>session_id</code> must '
                        'not be a sentinel; quarantine violating events at the bronze-to-silver step.',
            'steps': '<ol><li>Hotfix: filter <code>session_id = "0"</code> before the window and union the rows back '
                     'with NULL rank.</li><li>Raise a defect with the app team; add the contract rule.</li><li>Add a '
                     'quality check on the top key share of <code>session_id</code>.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Keep sentinel values out of the window',
                     'src': '''SENTINELS = ["0", "", "UNKNOWN"]
bad = F.col("session_id").isNull() | F.col("session_id").isin(SENTINELS)
w = Window.partitionBy("session_id").orderBy("ts")
ranked = events.filter(~bad).withColumn("seq", F.row_number().over(w))
unsessioned = events.filter(bad).withColumn("seq", F.lit(None).cast("int"))
result = ranked.unionByName(unsessioned)'''},
            'alternatives': '<ul><li>Salt the window: only valid if the function can be computed in parts, which '
                            '<code>row_number</code> over a whole session cannot.</li><li>Increase partitions: does not '
                            'split one key.</li></ul>',
            'tradeoffs': 'Excluding the sentinel changes the result for those rows (no sequence number). That is '
                         'correct here, because they are not a real session, but it must be agreed with the '
                         'dashboard owners.',
            'validation': 'Compare session counts and per-session event counts for real session IDs before and after; '
                          'they must be identical. Count the unsessionised rows and report them.',
            'monitoring': 'Top key share per day for <code>session_id</code>; contract violations per producer and app '
                          'version.',
            'interview': '"AQE settings made no difference because AQE handles skewed joins, not window partitions. '
                         'Profiling showed a sentinel session ID from a new app release. I kept those rows out of the '
                         'window, unioned them back unsequenced, fixed the contract with the producer and added a '
                         'top-key check."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['skew', 'shuffle'], 'format': 'Conceptual',
         'q': 'What is data skew in Spark, and why does it make a stage slow even on a large cluster?',
         'hint': 'Think about how many tasks can work on one key.',
         'solution': 'Skew is an uneven distribution of rows across shuffle partitions, usually because a few keys '
                     'hold most of the rows. All rows of a key go to the same partition, and one partition is '
                     'processed by one task, so the stage waits for the largest task while other executors are idle.',
         'why': 'A stage completes when its last task completes; adding executors does not split a partition.',
         'alternatives': 'Skew can also come from uneven input files (for example one huge gzip file, which cannot be '
                         'split), not only from keys.',
         'mistakes': 'Saying skew means "too much data" or that more nodes fix it.',
         'interview': 'Skew is uneven work per task caused by uneven data per key; the stage is as slow as its '
                      'largest task, so it is a distribution problem, not a capacity problem.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['skew', 'spark-ui'], 'format': 'Multiple choice',
         'q': 'In a stage\'s task summary, which pattern most clearly suggests data skew?',
         'options': ['All task durations are long and similar', 'Median and 75th percentile are similar, maximum '
                     'is many times higher, with much larger shuffle read', 'Many tasks failed with '
                     'FileNotFoundException', 'The stage has more tasks than executor cores'],
         'answer': 1,
         'hint': 'Compare typical tasks with the worst one.',
         'solution': 'The second option: typical tasks are similar, but a few have far more shuffle read and take '
                     'far longer.',
         'why': 'Uniformly long tasks point to too little parallelism or slow I/O; skew is an outlier pattern.',
         'alternatives': 'Also look at spill per task: skewed tasks often spill while others do not.',
         'mistakes': 'Treating more tasks than cores as a problem: tasks simply run in waves.',
         'interview': 'I look at max versus median duration and shuffle read in the stage summary; a large gap '
                      'with a normal 75th percentile is skew.',
         'related': ['#concepts']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['skew', 'partitions'], 'format': 'Conceptual',
         'q': 'A colleague raises spark.sql.shuffle.partitions from 200 to 2,000 to fix a skewed join. Will it help?',
         'hint': 'Where does a single key go when there are more partitions?',
         'solution': 'Not for a hot key. All rows of one key still hash to one partition; more partitions only make '
                     'the other partitions smaller. It can help a little if the large partition holds several '
                     'medium keys that now separate.',
         'why': 'Hash partitioning places a key by its hash, so a key is never split by changing the count.',
         'alternatives': 'AQE skew join, salting, broadcast or a separate path actually split the hot key\'s work.',
         'mistakes': 'Expecting a linear improvement from more partitions.',
         'interview': 'More partitions cannot split one key; I would profile the key first.',
         'related': ['#concepts']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['null', 'joins'], 'format': 'Multiple choice',
         'q': 'In which join can NULL join keys create skew by being shuffled to one partition?',
         'options': ['Inner join', 'Left outer join where the left side has NULL keys', 'Left semi join',
                     'Broadcast hash join'],
         'answer': 1,
         'hint': 'Which joins must keep rows that cannot match?',
         'solution': 'The left outer join: NULL-key rows of the left side must be in the result, so they are '
                     'shuffled, and they all hash to one partition. For inner joins Spark infers an isnotnull '
                     'filter and drops them before the shuffle.',
         'why': 'NULL never equals anything, but outer joins preserve unmatched rows.',
         'alternatives': 'Right outer and full outer joins have the same issue on their preserved sides.',
         'mistakes': 'Assuming NULL keys are always dropped by joins.',
         'interview': 'Outer joins preserve NULL-key rows and shuffle them to one partition; I isolate them because '
                      'they cannot match.',
         'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['profiling', 'pyspark'], 'format': 'PySpark',
         'q': 'Write PySpark that prints the five most frequent values of customer_id in df, including NULL, with '
              'their share of all rows.',
         'hint': 'groupBy keeps NULL as a group.',
         'solution': 'total = df.count()\n(df.groupBy("customer_id").count()\n   .withColumn("share", F.round(F.col("count") / total, 4))\n   .orderBy(F.desc("count")).limit(5).show())',
         'output': 'For the lab data: C0000001 90000 0.3; NULL 60000 0.2; C0000002 30000 0.1; then '
                   'ordinary keys with about 15 rows each.',
         'why': 'A share, not just a count, tells you whether a key can dominate a partition.',
         'alternatives': 'approx_count_distinct and sampling (df.sample(0.01)) for very large tables.',
         'mistakes': 'Filtering out NULL before profiling and missing the NULL hot key.',
         'interview': 'I profile key shares, NULL included, before deciding on a remedy.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['aqe', 'configuration'], 'format': 'Configuration',
         'q': 'Which settings control when AQE treats a shuffle partition as skewed in a join, and what are the '
              'Spark 3.5 defaults?',
         'hint': 'There are two conditions, and both must hold.',
         'solution': 'spark.sql.adaptive.enabled (true) and spark.sql.adaptive.skewJoin.enabled (true) turn it on. '
                     'A partition is skewed if it is larger than skewedPartitionFactor (5.0) times the median '
                     'partition size and larger than skewedPartitionThresholdInBytes (256MB).',
         'why': 'The factor finds outliers; the byte threshold stops AQE from splitting partitions that are only '
                'relatively large but small in absolute terms.',
         'alternatives': 'advisoryPartitionSizeInBytes (64MB) sets the target size for the split pieces and for '
                         'coalescing.',
         'mistakes': 'Assuming either condition alone is enough.',
         'interview': 'AQE splits a partition above five times the median and above 256MB by default; I check '
                      'both when it does not trigger.',
         'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['broadcast', 'joins'], 'format': 'Scenario',
         'q': 'A 2 TB fact table joins a 40 MB reference table on a skewed key. What is the simplest fix, and what '
              'do you check before using it?',
         'hint': 'Which join strategy has no shuffle on the large side?',
         'solution': 'Broadcast the reference table (F.broadcast(ref) or raise autoBroadcastJoinThreshold, default '
                     '10MB). A broadcast hash join does not shuffle the fact table, so its skew no longer matters. '
                     'Check the executor and driver memory for the table\'s in-memory size (often larger than on '
                     'disk), and that the join type allows the small side to be broadcast.',
         'why': 'Skew is a shuffle problem; removing the shuffle on the skewed side removes it.',
         'alternatives': 'AQE can switch to a broadcast join at run time when the actual size is small.',
         'mistakes': 'Broadcasting a table whose in-memory size is much larger than its file size and causing '
                     'driver out-of-memory errors.',
         'interview': 'If the other side fits in memory I broadcast it: no shuffle on the skewed side means no skew.',
         'related': ['#decision']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['aggregation', 'skew'], 'format': 'Conceptual',
         'q': 'Why is a hot key usually less damaging in groupBy(...).sum() than in a join, and when is it still a '
              'problem?',
         'hint': 'What happens before the shuffle in an aggregation?',
         'solution': 'Spark performs partial aggregation on the map side, so each map task sends one partial sum per '
                     'key, not every row. The hot key\'s shuffle data is small. It is still a problem for functions '
                     'that cannot be combined into a small partial result, such as collect_list, or distinct '
                     'counts with very many distinct values per key.',
         'why': 'Partial aggregation reduces rows per key before the shuffle.',
         'alternatives': 'Two-phase aggregation with a salt for non-combinable cases.',
         'mistakes': 'Salting every groupBy by default and adding cost for no benefit.',
         'interview': 'Combinable aggregates are partially computed map-side, so hot keys hurt joins much more than '
                      'sums; collect_list is the exception.',
         'related': ['#concepts']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['aqe', 'joins'], 'format': 'Debugging',
         'q': 'AQE is enabled, the partition is 2 GB against a 60 MB median, yet the final plan shows no skew '
              'handling. The join is a full outer join. Explain, and give a fix.',
         'hint': 'Which side could AQE split without changing the result?',
         'solution': 'AQE cannot split either side of a full outer join: splitting one side would replicate the '
                     'other side\'s partition, and its unmatched rows would appear more than once. Fix: split the '
                     'logic, for example a left outer join plus the right side\'s unmatched rows from a left anti '
                     'join, each of which can be split; or isolate and salt the hot keys manually.',
         'why': 'In Spark 3.5\'s OptimizeSkewedJoin the left side is splittable for inner, cross, left semi, left '
                'anti and left outer joins and the right side for inner, cross and right outer joins.',
         'alternatives': 'Separate hot-key path with a broadcast of the matching rows.',
         'mistakes': 'Lowering thresholds repeatedly, expecting AQE to eventually act.',
         'interview': 'Full outer joins cannot be split by AQE, so I rewrite into splittable joins or salt.',
         'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['salting', 'pyspark'], 'format': 'PySpark',
         'q': 'Write the salting step for a left join of txn to cust on customer_id, where hot is a Python list of '
              'hot keys and SALTS = 8. Explain why the dimension side uses explode.',
         'hint': 'Each salted fact row must still find its dimension row.',
         'solution': 'is_hot = F.col("customer_id").isin(hot)\ntxn_s = txn.withColumn("salt", F.when(is_hot, F.col("txn_id") % SALTS).otherwise(F.lit(0)))\ncust_s = cust.withColumn("salt", F.explode(F.when(is_hot, F.sequence(F.lit(0), F.lit(SALTS - 1))).otherwise(F.array(F.lit(0)))))\nresult = txn_s.join(cust_s, ["customer_id", "salt"], "left").drop("salt")\n\nThe fact row for a hot key can have any salt from 0 to 7, so the dimension row must exist once for each '
                     'salt value; explode replicates it. Non-hot keys keep salt 0 on both sides.',
         'output': 'In the lab: dimension rows 20,016 (was 20,002: 2 hot keys times 7 extra copies); largest '
                   'partition 23,250 rows against 97,545 before.',
         'why': 'The salt must be deterministic (txn_id % SALTS, not rand()) so retries produce the same result.',
         'alternatives': 'Salt every key (simpler, replicates the whole dimension N times) or a separate hot-key path.',
         'mistakes': 'Using rand() for the salt; forgetting to replicate the dimension row; salting both sides '
                     'randomly so rows never meet.',
         'interview': 'I salt only measured hot keys with a deterministic salt and replicate their dimension rows, '
                      'then prove the result matches the baseline.',
         'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['aqe', 'compression'], 'format': 'Debugging',
         'q': 'In a test, AQE detects skew when the query sums amount per segment, but not when it only counts rows '
              'per segment, on the same join. Why?',
         'hint': 'What does AQE measure: rows or bytes?',
         'solution': 'AQE compares shuffle partition sizes in bytes as written by the map tasks, after '
                     'serialisation and compression. When only the key column is needed, the hot key\'s rows are '
                     'the same string repeated, which compresses to very little, so the partition stays below the '
                     'byte threshold. With payload columns the bytes grow and the threshold is crossed.',
         'why': 'Column pruning means the shuffle carries only the columns the query needs.',
         'alternatives': 'Lower the thresholds for that job, or salt manually if row counts drive the cost.',
         'mistakes': 'Assuming AQE sees row counts.',
         'interview': 'AQE works on shuffle bytes after compression, so a well-compressing hot key can slip under '
                      'the threshold; I check the plan, not the setting.',
         'related': ['#lab']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['correctness', 'testing'], 'format': 'Coding',
         'q': 'How do you prove a skew fix returns exactly the same result as the original query, including '
              'duplicate rows? Write the check.',
         'hint': 'subtract removes duplicates; you need a multiset comparison.',
         'solution': 'def same_rows(expected, actual):\n    cols = sorted(expected.columns)\n    e, a = expected.select(cols), actual.select(cols)\n    return e.exceptAll(a).count() == 0 and a.exceptAll(e).count() == 0',
         'output': 'True for each of the lab\'s three fixes.',
         'why': 'exceptAll keeps duplicates, so the check fails if a fix duplicates or drops rows (a common salting '
                'bug); checking both directions catches extra and missing rows.',
         'alternatives': 'For very large outputs: compare counts and sums per partition column, then exceptAll on '
                         'a sample of partitions.',
         'mistakes': 'Comparing only counts, or using subtract, which ignores duplicates.',
         'interview': 'I compare old and new output as multisets with exceptAll in both directions, plus counts '
                      'and checksums at scale.',
         'related': ['#lab']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['architecture', 'platform'], 'format': 'Architecture design',
         'q': 'Design a platform-level approach so that new hot keys do not keep breaking SLAs across 300 '
              'pipelines.',
         'hint': 'Skew is a property of the data, shared by every pipeline using the column.',
         'solution': 'A daily key-profile service records top keys and shares for the large tables\' join columns; '
                     'a shared join helper reads it to salt hot keys and isolate NULLs; platform defaults keep AQE on '
                     'with documented, owned per-job overrides; data contracts forbid sentinel keys; alerts fire '
                     'when a key first crosses a share threshold and when a stage\'s max/median task ratio exceeds a '
                     'limit; design reviews check the join type against what AQE can split.',
         'why': 'Central detection and shared remedies scale; per-job tuning does not.',
         'alternatives': 'Rely only on AQE (lower effort, misses windows and full outer joins); model changes such as '
                         'separate tables for platform-scale customers.',
         'mistakes': 'Cluster-wide threshold overrides that silently disable skew handling for other jobs.',
         'interview': 'I treat skew as a data property: profile once, share the remedy, alert on change, and '
                      'govern overrides.',
         'related': ['#scenarios']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['sizing', 'salting'], 'format': 'Open-ended',
         'q': 'A hot key has 12% of 3 TB of shuffle data and the cluster uses 1,500 partitions. How many salt values '
              'would you choose, and what limits the choice?',
         'hint': 'Compare the hot key\'s bytes with a typical partition.',
         'solution': 'A typical partition is about 3 TB / 1,500 = 2 GB; the hot key is about 360 GB, roughly 180 '
                     'partitions\' worth. To bring each salted piece near a typical partition you need on the order '
                     'of 180 salts. Limits: the dimension rows of the hot key are replicated once per salt (cheap for '
                     'one row, expensive if the key has many dimension rows), and too many salts add tasks and '
                     'overhead. Validate on real data and check the result in the Spark UI.',
         'why': 'The salt count should follow from the hot key\'s size relative to the target partition size, not '
                'from a habit like "use 10".',
         'alternatives': 'A separate path with broadcast of the hot key\'s matching rows avoids replication cost '
                         'entirely.',
         'mistakes': 'One fixed salt count for all keys of very different sizes.',
         'interview': 'I size salts from bytes per hot key divided by the target partition size, then check the '
                      'replication cost on the other side.',
         'related': ['#lab']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['troubleshooting', 'leadership'], 'format': 'Scenario',
         'q': 'An executive asks why the cloud bill rose while the nightly job got slower, and the proposed fix is '
              'a larger cluster. How do you respond?',
         'hint': 'Where is the time going, and does a bigger cluster change it?',
         'solution': 'Show the stage timeline: most of the job time is one long task while the rest of the cluster '
                     'is idle but billed. A larger cluster adds idle capacity and cost without shortening the long '
                     'task. Propose the skew fix with a validation plan and measure stage time and cost per run '
                     'before and after, on the team\'s own cluster.',
         'why': 'Skew turns capacity into waste; the business case is cost and SLA together.',
         'alternatives': 'Short-term: autoscaling down during the straggler phase limits waste but does not fix the SLA.',
         'mistakes': 'Promising a specific speed-up before measuring.',
         'interview': 'I explain that a skewed stage bills a whole cluster for one task, show the evidence, and '
                      'commit to measured, not promised, improvements.',
         'related': ['#scenarios']},
    ],
    'mistakes': [
        {'title': 'Raising shuffle partitions to fix a hot key',
         'why': 'One key always hashes to one partition.',
         'detect': 'The largest task\'s shuffle read barely changes after the change.',
         'instead': 'Profile keys, then use AQE skew handling, salting, broadcast or a separate path.',
         'caveat': 'More partitions can help when the large partition holds several medium keys.'},
        {'title': 'Using rand() as the salt',
         'why': 'A retried task recomputes different salts, which can duplicate or lose rows.',
         'detect': 'Result counts differ between runs or after task retries.',
         'instead': 'Derive the salt from a stable column, for example txn_id % N.',
         'caveat': 'A seeded rand() is still order-dependent; prefer a column.'},
        {'title': 'Fixing skew without a correctness check',
         'why': 'Salting and NULL isolation change the plan; a missing replication or a wrong union drops or '
                'duplicates rows.',
         'detect': 'Counts or sums differ from the previous output.',
         'instead': 'Compare with exceptAll both ways on test data and counts and checksums on production data.',
         'caveat': 'Non-deterministic sources (current time, random IDs) need to be fixed before comparing.'},
        {'title': 'Cluster-wide skew-threshold overrides',
         'why': 'A change made for one job silently disables AQE skew handling for all others.',
         'detect': 'Spark configuration in cluster policy differs from defaults without an owner.',
         'instead': 'Override per job, documented, with an owner and a review date.',
         'caveat': 'Some platforms set their own defaults; check the platform documentation.'},
        {'title': 'Replacing NULL keys with a sentinel value',
         'why': 'A sentinel such as UNKNOWN is a real key: it matches in joins and becomes a hot key.',
         'detect': 'Top-key profile shows UNKNOWN, 0, -1 or empty string.',
         'instead': 'Keep NULL for missing keys and isolate NULL rows in outer joins.',
         'caveat': 'Dimensional models use an explicit "unknown member" row on purpose; keep it, but do not join '
                   'billions of rows to it through a shuffle.'},
    ],
    'decision': {
        'intro': 'Start from the cause, then pick the cheapest remedy that addresses it. Always prove correctness.',
        'rows': [
            ('Dominant key is NULL in an outer join', 'Isolate NULL rows and union them back',
             'They cannot match, so shuffling them is pure waste.'),
            ('Dominant key is a sentinel (UNKNOWN, 0, -1)', 'Fix at source; isolate meanwhile',
             'It is a data-quality defect, not a real entity.'),
            ('Other side fits in executor memory', 'Broadcast join', 'No shuffle on the skewed side.'),
            ('Sort-merge join of a splittable type, skewed bytes above threshold', 'AQE skew join (default on)',
             'No code change; verify skew=true in the final plan.'),
            ('Full outer join, window function or bytes below threshold', 'Salting or a separate hot-key path',
             'AQE cannot help in these cases.'),
            ('Non-combinable aggregation (collect_list) on a hot key', 'Two-phase aggregation with a salt',
             'Partial aggregation does not reduce these.'),
            ('New hot keys appear over time', 'Key-profile table plus dynamic salting and alerts',
             'Static lists go stale.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Partition 10 in the lab holds every NULL key. What property of hashing causes this?',
             'options': ['NULL is converted to an empty string', 'Every NULL value hashes to the same value',
                         'Spark sends NULLs to the last partition', 'Parquet stores NULLs together'],
             'answer': 1, 'explain': 'Equal values, including NULL, produce the same hash, so they share a partition.',
             'topic': 'Hash partitioning'},
            {'q': 'Which AQE configuration was added in Spark 3.3 to apply skew join handling even when it adds a '
                  'shuffle?',
             'options': ['spark.sql.adaptive.skewJoin.enabled', 'spark.sql.adaptive.forceOptimizeSkewedJoin',
                         'spark.sql.adaptive.coalescePartitions.enabled', 'spark.sql.adaptive.localShuffleReader.enabled'],
             'answer': 1, 'explain': 'forceOptimizeSkewedJoin, default false.', 'topic': 'AQE configuration'},
            {'q': 'Which join type can AQE never split for skew?',
             'options': ['Inner', 'Left outer', 'Full outer', 'Left anti'],
             'answer': 2, 'explain': 'Splitting either side of a full outer join would duplicate unmatched rows.',
             'topic': 'AQE skew join limits'},
            {'q': 'Why must the salt be derived from a column rather than rand()?',
             'options': ['rand() is slow', 'Retried tasks must reproduce the same salts', 'rand() cannot be used in '
                         'joins', 'Salts must be strings'],
             'answer': 1, 'explain': 'Determinism keeps results correct under task retries.',
             'topic': 'Salting'},
            {'q': 'A window function partitioned by a hot key is slow. Which statement is true?',
             'options': ['AQE skew join handling splits it', 'Broadcast fixes it', 'AQE skew join handling does not '
                         'apply; isolate or redesign', 'More shuffle partitions split the key'],
             'answer': 2, 'explain': 'AQE skew handling applies to joins.', 'topic': 'Windows and skew'},
            {'q': 'What is the default spark.sql.autoBroadcastJoinThreshold?',
             'options': ['1 MB', '10 MB', '64 MB', '256 MB'],
             'answer': 1, 'explain': '10485760 bytes, 10 MB.', 'topic': 'Broadcast joins'},
            {'q': 'Which comparison proves a fix neither drops nor duplicates rows?',
             'options': ['count() on both', 'subtract() one way', 'exceptAll() in both directions',
                         'distinct().count() on both'],
             'answer': 2, 'explain': 'exceptAll respects duplicates; both directions catch extra and missing rows.',
             'topic': 'Correctness checks'},
            {'q': 'An inner join on a nullable key: are NULL-key rows shuffled?',
             'options': ['Yes, always', 'No, Spark infers an isnotnull filter before the shuffle',
                         'Only with AQE on', 'Only in Spark 4'],
             'answer': 1, 'explain': 'The optimizer infers isnotnull from the equality condition for inner joins.',
             'topic': 'NULL keys and join types'},
        ],
        'assignment': '<p>Take one real or sample dataset you work with (or the NYC taxi public data) and a join '
                      'from your work. Produce: (1) a key profile with the top 10 keys and NULL share; (2) rows per '
                      'shuffle partition before and after your chosen fix; (3) a correctness check; (4) a one-page '
                      'note explaining the choice using the decision guide.</p>',
        'scoring': '<p>One point per quiz question (8). Assignment: profile 2, partition evidence 2, correctness check '
                   '3, explanation 3. Pass: 6 of 8 on the quiz, 7 of 10 on the assignment.</p>',
        'pass_mark': 6,
    },
    'revision': {
        'notes': ['A stage is as slow as its largest task.', 'One key always goes to one partition; more partitions '
                  'do not split it.', 'NULL keys all hash to one partition; outer joins shuffle them, inner joins drop '
                  'them first.', 'AQE splits skewed join partitions above 5x median and 256MB, measured in shuffle bytes.',
                  'AQE cannot split full outer joins and does not handle windows.', 'Always prove a fix with exceptAll '
                  'both ways.'],
        'terms': [('Skew', 'Uneven rows or bytes per partition caused by uneven key distribution.'),
                  ('Hot key', 'A key holding a large share of the rows.'),
                  ('Salting', 'Adding a sub-key to split a hot key across tasks.'),
                  ('AQE', 'Adaptive Query Execution: run-time re-optimisation from shuffle statistics.'),
                  ('Straggler', 'A task much slower than the rest of its stage.')],
        'configs': [('spark.sql.adaptive.enabled', 'true', 'AQE on (default since 3.2.0)'),
                    ('spark.sql.adaptive.skewJoin.enabled', 'true', 'Skew join handling'),
                    ('spark.sql.adaptive.skewJoin.skewedPartitionFactor', '5.0', 'Times the median'),
                    ('spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes', '256MB', 'Minimum size'),
                    ('spark.sql.adaptive.advisoryPartitionSizeInBytes', '64MB', 'Target size'),
                    ('spark.sql.adaptive.forceOptimizeSkewedJoin', 'false', 'Since 3.3.0'),
                    ('spark.sql.autoBroadcastJoinThreshold', '10MB', 'Broadcast size limit'),
                    ('spark.sql.shuffle.partitions', '200', 'Shuffle partitions')],
        'practices': ['Profile keys before tuning.', 'Fix sentinels at source.', 'Override Spark settings per job, '
                      'never cluster-wide without an owner.', 'Monitor max/median task ratio per stage.'],
        'talking': ['Skew is a distribution problem, not a capacity problem.', 'AQE measures bytes, not rows.',
                    'I prove correctness before speed.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Performance Tuning (Adaptive Query Execution)',
         'url': 'https://spark.apache.org/docs/3.5.0/sql-performance-tuning.html', 'version': 'Spark 3.5.0',
         'note': 'AQE, coalescing, skew join settings and defaults.'},
        {'title': 'Apache Spark 3.5: Configuration', 'url': 'https://spark.apache.org/docs/3.5.0/configuration.html',
         'version': 'Spark 3.5.0', 'note': 'Shuffle and broadcast settings.'},
        {'title': 'Apache Spark 3.5: Monitoring and Instrumentation (Web UI and History Server)',
         'url': 'https://spark.apache.org/docs/3.5.0/monitoring.html', 'version': 'Spark 3.5.0',
         'note': 'Stage and task metrics used to diagnose skew.'},
        {'title': 'Apache Spark source: OptimizeSkewedJoin (branch-3.5)',
         'url': 'https://github.com/apache/spark/blob/branch-3.5/sql/core/src/main/scala/org/apache/spark/sql/execution/adaptive/OptimizeSkewedJoin.scala',
         'version': 'branch-3.5', 'note': 'Which join types can be split, and on which side.'},
    ],
}
