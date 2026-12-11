"""Chapter: Spark architecture and execution: driver, executors, jobs, stages and tasks (Module 2, Advanced
Apache Spark and PySpark).

Written from the Apache Spark 3.5 documentation and general practice; explanations, code, examples and diagrams
are original. Lab code: tools/course_code/spark_exec, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'spark-execution-lifecycle',
    'title': 'Spark Architecture and Execution: Driver, Executors, Jobs, Stages and Tasks',
    'description': 'See how Spark turns your code into jobs, stages and tasks, and count them yourself: lazy '
                   'evaluation, shuffles, partitions, caching and skipped stages.',
    'level': 'I',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Apache Spark 3.5. Lab tested with PySpark 3.5.0, Python 3.10 and Java 8 in local mode.',
    'lab_minutes': 50,
    'prerequisites': [
        'Basic PySpark DataFrame code (select, filter, groupBy, join).',
        'PySpark and Java installed locally (pip install pyspark==3.5.0 and a Java 8, 11 or 17 runtime).',
    ],
    'objectives': [
        'Describe the roles of the driver, executors and cluster manager, and the two deploy modes.',
        'Explain lazy evaluation, and which operations are transformations and which are actions.',
        'Predict how many stages and tasks an action creates from its shuffles and partition counts.',
        'Tell narrow from wide transformations, and repartition from coalesce, by their physical plans.',
        'Recognise skipped stages and explain why cached or shuffled data lets Spark skip work.',
    ],
    'why': '<p>Every Spark performance problem is eventually described in terms of jobs, stages and tasks: "stage 14 '
           'has one task that runs for forty minutes", "this job shuffles twice", "the driver ran out of memory". '
           'Engineers who cannot map their code onto these units guess at fixes; engineers who can usually find the '
           'cause in minutes.</p>'
           '<p>This chapter builds that mapping. The lab runs ten small actions and counts, from Spark\'s own status '
           'tracker, exactly how many jobs, stages and tasks each one created. Once you can predict those numbers '
           'before running the code, the Spark UI becomes readable and the rest of this module makes sense.</p>',
    'roles': ['Data Engineer', 'Senior Data Engineer', 'Big Data Engineer', 'Analytics Engineer'],
    'outcomes': [
        'A table of ten actions with their jobs, stages, skipped stages and tasks, measured, not estimated.',
        'The ability to predict 8, 9, 24 or 33 tasks for an action from its plan and partition counts.',
        'A working vocabulary for the Spark UI chapters later in the module.',
    ],
    'concepts': {
        'simple': '''
<p>A Spark application has one <strong>driver</strong> and some <strong>executors</strong>.</p>
<ul>
<li>The <strong>driver</strong> runs your program. It turns DataFrame code into a plan, splits the plan into work,
hands the work out, and collects results that you ask for (for example with <code>collect()</code>).</li>
<li><strong>Executors</strong> are processes on worker machines. Each has some CPU cores and memory. They run the
work, keep cached data, and write shuffle files.</li>
<li>A <strong>cluster manager</strong> (Spark standalone, YARN or Kubernetes) starts the executors.</li>
</ul>
<p>Data is split into <strong>partitions</strong>. One <strong>task</strong> processes one partition on one
core.</p>
<p>Spark is <strong>lazy</strong>. <code>filter</code>, <code>withColumn</code>, <code>groupBy</code> and
<code>join</code> are <strong>transformations</strong>: they only describe work. Nothing runs until an
<strong>action</strong> such as <code>count</code>, <code>collect</code>, <code>show</code> or <code>write</code>
asks for a result. In the lab, two transformations with no action start 0 jobs.</p>''',
        'intermediate': '''
<p><strong>Action, job, stage, task.</strong> Each action starts one or more <strong>jobs</strong>. The scheduler
splits a job into <strong>stages</strong> at every <strong>shuffle</strong>, and runs one task per partition in
each stage.</p>
<p><strong>Narrow and wide.</strong> A narrow transformation (filter, select, withColumn, coalesce) needs only the
rows of one input partition, so it stays in the same stage. A wide transformation (groupBy, join, distinct,
repartition, orderBy) needs rows with the same key from every partition, so it requires a
<strong>shuffle</strong>: tasks write their output by key, and the next stage reads it. A shuffle appears as an
<code>Exchange</code> in the physical plan.</p>
<p><strong>Counting tasks.</strong> In the lab the input has 8 partitions and
<code>spark.sql.shuffle.partitions</code> is 16:</p>
<ul>
<li>filter and collect: 1 stage, 8 tasks.</li>
<li>groupBy and collect: 2 stages, 8 + 16 = 24 tasks.</li>
<li>count: 2 stages, 8 + 1 = 9 tasks (partial counts per partition, then one final task adds them).</li>
<li>join of two shuffled inputs, then count: 4 stages, 8 + 8 + 16 + 1 = 33 tasks.</li>
</ul>
<p><strong>repartition versus coalesce.</strong> <code>repartition(4)</code> shuffles every row (one exchange, an
extra stage). <code>coalesce(2)</code> merges existing partitions without a shuffle (no exchange), so it is cheap,
but it also reduces the parallelism of the work before it in the same stage.</p>''',
        'advanced': '''
<p><strong>From code to tasks.</strong> The driver parses DataFrame or SQL code into a logical plan; the
Catalyst optimiser rewrites it and chooses a physical plan; whole-stage code generation compiles each stage's
operators into Java code. The DAG scheduler splits the physical plan into stages at shuffle boundaries and submits
them in dependency order; the task scheduler sends each stage's tasks to executor cores, preferring executors that
hold the data (locality).</p>
<p><strong>Skipped stages.</strong> Shuffle output is kept on executors. If a later job needs the same shuffle, its
map stage is shown as skipped. Caching works the same way at a higher level: in the lab the second action on a
cached aggregate runs 16 tasks over the cached partitions and skips the 8-task stage that would have rebuilt
them. Skipped stages are good news in the Spark UI; recomputed ones are a hint that something should be cached or
that shuffle files were lost (for example when an executor died).</p>
<p><strong>Not every wide operation shuffles in the way you expect.</strong> <code>orderBy(...).limit(3)</code>
ran as a single 8-task stage: Spark plans it as a top-k per partition and merges the small results, instead of a
full sort with a range shuffle. Read the physical plan rather than assuming.</p>
<p><strong>Adaptive Query Execution</strong> (on by default since Spark 3.2) can change partition counts and join
strategies at run time from shuffle statistics. The lab switches it off so the counts are predictable; later
chapters switch it on and measure the difference.</p>''',
        'architect': '''
<p><strong>Deploy modes.</strong> In <em>client</em> mode the driver runs where you submit (a laptop, a notebook
server, an edge node); in <em>cluster</em> mode it runs inside the cluster. Production batch jobs normally use
cluster mode, so the driver is not lost when the submitting machine disconnects and is close to the executors.</p>
<p><strong>The driver is a single point of failure and a bottleneck.</strong> Anything that brings data to it
(<code>collect</code>, <code>toPandas</code>, broadcasting large tables, huge numbers of tiny tasks or files)
uses its memory and CPU. Keep results distributed and write them out instead.</p>
<p><strong>Sizing the unit of work.</strong> Tasks are the unit of parallelism, retry and skew. Too few
partitions leave cores idle and make each task large; too many add scheduling overhead and small files. A common
starting point is tasks a few times the total executor cores, with each shuffle partition processing tens to a few
hundred megabytes, then tuning from the Spark UI. Later chapters cover AQE, which adjusts this automatically.</p>
<p><strong>Spark Connect</strong> (Spark 3.4 and later) separates a thin client from the driver over a network
protocol, so applications and notebooks no longer run the driver in their own process. The execution model on
the cluster (jobs, stages, tasks) is unchanged.</p>''',
    },
    'diagrams': [
        {
            'id': 'components',
            'title': 'Driver, cluster manager and executors',
            'caption': 'The driver plans and schedules; executors run tasks, one per core at a time, and keep cached '
                       'and shuffle data.',
            'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="cp-t cp-d" class="dg">
<title id="cp-t">Spark application components</title>
<desc id="cp-d">The driver contains the Spark session, the Catalyst optimiser, the DAG scheduler and the task scheduler. It asks the cluster manager for executors. Two executors each have cores running tasks, a block store for cached data, and shuffle files.</desc>
<rect class="dg-acc" x="20" y="20" width="200" height="190" rx="4"/>
<text class="dg-txt" x="120" y="42" text-anchor="middle">Driver</text>
<g class="dg-mut"><text x="35" y="70">SparkSession</text><text x="35" y="95">Catalyst: plans</text><text x="35" y="120">DAG scheduler: stages</text><text x="35" y="145">Task scheduler: tasks</text><text x="35" y="170">results of collect()</text></g>
<rect class="dg-box" x="250" y="20" width="140" height="50" rx="4"/><text class="dg-txt" x="320" y="42" text-anchor="middle">Cluster manager</text><text class="dg-mut" x="320" y="60" text-anchor="middle">YARN, K8s, standalone</text>
<rect class="dg-box" x="420" y="20" width="200" height="85" rx="4"/><text class="dg-txt" x="430" y="40">Executor 1</text>
<rect class="dg-warn" x="430" y="50" width="40" height="22" rx="3"/><rect class="dg-warn" x="476" y="50" width="40" height="22" rx="3"/><text class="dg-mut" x="525" y="66">2 cores = 2 tasks</text>
<text class="dg-mut" x="430" y="95">cache blocks, shuffle files</text>
<rect class="dg-box" x="420" y="125" width="200" height="85" rx="4"/><text class="dg-txt" x="430" y="145">Executor 2</text>
<rect class="dg-warn" x="430" y="155" width="40" height="22" rx="3"/><rect class="dg-warn" x="476" y="155" width="40" height="22" rx="3"/><text class="dg-mut" x="525" y="171">2 cores = 2 tasks</text>
<text class="dg-mut" x="430" y="200">cache blocks, shuffle files</text>
<g class="dg-line"><line x1="220" y1="45" x2="250" y2="45"/><line x1="390" y1="45" x2="420" y2="60"/><line x1="220" y1="140" x2="420" y2="70"/><line x1="220" y1="150" x2="420" y2="170"/></g>
</svg>''',
        },
        {
            'id': 'job-stages',
            'title': 'One groupBy action as a job of two stages',
            'caption': 'From the lab: 8 input partitions give 8 map tasks; the shuffle writes by key; 16 shuffle '
                       'partitions give 16 reduce tasks. 24 tasks in total.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="js-t js-d" class="dg">
<title id="js-t">A job split into stages at a shuffle</title>
<desc id="js-d">Stage one: range, compute k, partial count, eight tasks, writes shuffle files. Exchange hash partitioning by k into 16 partitions. Stage two: final count, sixteen tasks, results returned to the driver by collect.</desc>
<rect class="dg-box" x="20" y="30" width="230" height="130" rx="4"/><text class="dg-txt" x="30" y="52">Stage 1: 8 tasks</text>
<g class="dg-mut"><text x="30" y="78">range, k = id % 100</text><text x="30" y="98">partial count per k</text><text x="30" y="118">write shuffle files</text></g>
<g class="dg-warn"><rect x="30" y="130" width="22" height="18" rx="2"/><rect x="56" y="130" width="22" height="18" rx="2"/><rect x="82" y="130" width="22" height="18" rx="2"/><rect x="108" y="130" width="22" height="18" rx="2"/><rect x="134" y="130" width="22" height="18" rx="2"/><rect x="160" y="130" width="22" height="18" rx="2"/><rect x="186" y="130" width="22" height="18" rx="2"/><rect x="212" y="130" width="22" height="18" rx="2"/></g>
<rect class="dg-acc" x="270" y="70" width="100" height="50" rx="4"/><text class="dg-txt" x="320" y="92" text-anchor="middle">Exchange</text><text class="dg-mut" x="320" y="110" text-anchor="middle">hash(k), 16</text>
<rect class="dg-box" x="390" y="30" width="230" height="130" rx="4"/><text class="dg-txt" x="400" y="52">Stage 2: 16 tasks</text>
<g class="dg-mut"><text x="400" y="78">read shuffle by k</text><text x="400" y="98">final count per k</text><text x="400" y="118">100 rows to driver</text></g>
<g class="dg-warn"><rect x="400" y="130" width="11" height="18" rx="2"/><rect x="413" y="130" width="11" height="18" rx="2"/><rect x="426" y="130" width="11" height="18" rx="2"/><rect x="439" y="130" width="11" height="18" rx="2"/><rect x="452" y="130" width="11" height="18" rx="2"/><rect x="465" y="130" width="11" height="18" rx="2"/><rect x="478" y="130" width="11" height="18" rx="2"/><rect x="491" y="130" width="11" height="18" rx="2"/><rect x="504" y="130" width="11" height="18" rx="2"/><rect x="517" y="130" width="11" height="18" rx="2"/><rect x="530" y="130" width="11" height="18" rx="2"/><rect x="543" y="130" width="11" height="18" rx="2"/><rect x="556" y="130" width="11" height="18" rx="2"/><rect x="569" y="130" width="11" height="18" rx="2"/><rect x="582" y="130" width="11" height="18" rx="2"/><rect x="595" y="130" width="11" height="18" rx="2"/></g>
<g class="dg-line"><line x1="250" y1="95" x2="270" y2="95"/><line x1="370" y1="95" x2="390" y2="95"/></g>
<text class="dg-mut" x="20" y="190">collect() is the action: one job, two stages, 8 + 16 = 24 tasks.</text>
</svg>''',
        },
        {
            'id': 'measured',
            'title': 'Tasks per action, measured',
            'caption': 'Task counts from the lab\'s status tracker. Shuffles add stages; caching lets the second action '
                       'skip one.',
            'svg': '''<svg viewBox="0 0 640 240" role="img" aria-labelledby="ms-t ms-d" class="dg">
<title id="ms-t">Tasks run by each action in the lab</title>
<desc id="ms-d">Transformations only: 0 tasks. Coalesce 2 and count: 3. Filter and collect: 8. Count: 9. Repartition 4 and count: 13. Cached aggregate second action: 16. GroupBy and collect: 24. Join and count: 33.</desc>
<g class="dg-txt"><text x="20" y="28">transformations only</text><text x="20" y="54">coalesce(2) + count</text><text x="20" y="80">filter + collect</text><text x="20" y="106">count</text><text x="20" y="132">repartition(4) + count</text><text x="20" y="158">cached, second action</text><text x="20" y="184">groupBy + collect</text><text x="20" y="210">join + count</text></g>
<rect class="dg-box" x="200" y="42" width="30" height="18" rx="2"/><text class="dg-mut" x="236" y="56">3</text>
<rect class="dg-box" x="200" y="68" width="80" height="18" rx="2"/><text class="dg-mut" x="286" y="82">8</text>
<rect class="dg-box" x="200" y="94" width="90" height="18" rx="2"/><text class="dg-mut" x="296" y="108">9</text>
<rect class="dg-acc" x="200" y="120" width="130" height="18" rx="2"/><text class="dg-mut" x="336" y="134">13</text>
<rect class="dg-warn" x="200" y="146" width="160" height="18" rx="2"/><text class="dg-mut" x="366" y="160">16 (1 stage skipped)</text>
<rect class="dg-acc" x="200" y="172" width="240" height="18" rx="2"/><text class="dg-mut" x="446" y="186">24</text>
<rect class="dg-acc" x="200" y="198" width="330" height="18" rx="2"/><text class="dg-mut" x="536" y="212">33</text>
<text class="dg-mut" x="200" y="28">0 (no job at all)</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Run ten actions and count, from Spark\'s status tracker, the jobs, stages, skipped stages and tasks '
                'each one creates; relate them to shuffle exchanges and partition counts.',
        'setup': '<p>Python 3.9 or later, <code>pip install pyspark==3.5.0</code>, and a Java 8, 11 or 17 runtime. '
                 'The lab runs in local mode (<code>local[4]</code>) with the Spark UI off; it needs no cluster. AQE '
                 'and broadcast joins are switched off so the counts are fixed. No timings are printed.</p>',
        'steps': [
            '<strong>Read <code>measure</code>.</strong> It runs one action under a job group and asks the status '
            'tracker which jobs, stages and tasks belonged to it.',
            '<strong>Predict first.</strong> Before running, write down your expected stages and tasks for each '
            'experiment, using 8 input partitions and 16 shuffle partitions.',
            '<strong>Run it.</strong> <code>python exec_lab.py</code>. Compare with your predictions.',
            '<strong>Lazy evaluation.</strong> Experiment 1 has transformations and no action: 0 jobs.',
            '<strong>Shuffles.</strong> Match each extra stage to an Exchange in the plan section: groupBy 1, '
            'repartition 1, join 2, coalesce 0.',
            '<strong>Caching.</strong> Compare experiments 9 and 10: 24 tasks, then 16 with one stage skipped.',
            '<strong>Run the tests.</strong> <code>python -m unittest test_exec.py</code>.',
        ],
        'code': [
            {'title': 'exec_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_exec/exec_lab.py',
             'output': 'spark_exec/exec_lab'},
            {'title': 'test_exec.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_exec/test_exec.py'},
        ],
        'verify': '''<ul>
<li>Transformations only: 0 jobs, 0 tasks.</li>
<li>Tasks: filter and collect 8; count 9; groupBy 24; repartition(4) 13; coalesce(2) 3; orderBy and limit 8;
join 33.</li>
<li>Cached aggregate: 24 tasks the first time; 16 tasks and 1 skipped stage the second time.</li>
<li>Exchanges: filter 0, groupBy 1, repartition 1, coalesce 0, join 2. Partitions 8, 16, 4, 2.</li>
</ul>''',
        'extend': '''<ul>
<li>Set <code>spark.sql.shuffle.partitions</code> to 4 and predict every task count before re-running.</li>
<li>Switch broadcast joins back on (remove the threshold setting) and count the join's stages again. Which
exchange disappears?</li>
<li>Turn on AQE and re-run the groupBy experiment. Why does the second stage now have fewer tasks?</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-driver-oom',
            'title': 'The driver dies at the end of a successful job',
            'industry': 'E-commerce',
            'kind': 'Production incident',
            'context': 'A nightly job computed product recommendations and then called toPandas() to write a CSV for '
                       'a downstream team.',
            'architecture': 'Spark on Kubernetes in cluster mode; driver with modest memory.',
            'volume': 'Illustrative: tens of millions of result rows.',
            'problem': 'All stages complete, then the driver is killed for exceeding its memory limit.',
            'symptoms': '<ul><li>Executors idle at the end; driver memory climbs; the pod is OOM-killed.</li></ul>',
            'impact': 'Missed delivery to the downstream team every few nights as data grows.',
            'investigation': '<ol><li>Find the last action: toPandas() brings all rows to the driver.</li><li>Check '
                             'the result size.</li></ol>',
            'root_cause': 'A distributed result was collected into one process.',
            'mitigation': 'Increase driver memory temporarily.',
            'solution': 'Write the result from the executors (Parquet or CSV to object storage) and let the consumer '
                        'read files; never collect unbounded results.',
            'steps': '<ol><li>Replace toPandas() with a distributed write.</li><li>Agree the file contract with the '
                     'consumer.</li><li>Add a guard on any collect.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Write from executors instead of collecting',
                     'src': '''(recs
 .repartition(32)                       # sensible file count
 .write.mode("overwrite")
 .option("header", True)
 .csv("s3://bucket/exports/recommendations/run_date=2026-12-10/"))'''},
            'alternatives': '<ul><li>toLocalIterator() for modest results that must pass through the driver.</li></ul>',
            'tradeoffs': 'Many files instead of one; far more robust.',
            'validation': 'Driver memory flat at the end of the job.',
            'monitoring': 'Driver memory and result-size alerts.',
            'interview': '"The job succeeded on executors and then collected everything to the driver. We wrote the '
                         'result from the executors instead."',
        },
        {
            'id': 'sc-hidden-double-compute',
            'title': 'A pipeline that read its source three times',
            'industry': 'Telecommunications',
            'kind': 'Performance',
            'context': 'A job filtered call records, then ran count() for logging, show() for debugging and write() '
                       'for output.',
            'architecture': 'Spark on YARN reading from object storage.',
            'volume': 'Illustrative: billions of records a day.',
            'problem': 'Run time and storage reads roughly tripled after debugging statements were added.',
            'symptoms': '<ul><li>Three jobs in the UI each reading all input files.</li></ul>',
            'impact': 'Missed SLA and higher storage request costs.',
            'investigation': '<ol><li>List jobs per action in the Spark UI.</li><li>See each recompute from the '
                             'source.</li></ol>',
            'root_cause': 'Each action re-executes the lineage; nothing was cached.',
            'mitigation': 'Remove debugging actions.',
            'solution': 'Keep one action in production paths; if several are needed, cache or persist the shared '
                        'result once and unpersist afterwards; log counts from write metrics instead of count().',
            'steps': '<ol><li>Remove count() and show().</li><li>Persist where reuse is real.</li><li>Read row counts '
                     'from the write output.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Persist once when several actions reuse a '
                                                                          'result',
                     'src': '''filtered = calls.filter("call_date = '2026-12-10'").persist()
filtered.write.mode("overwrite").parquet(out_path)
summary = filtered.groupBy("region").count().collect()   # reuses cached partitions
filtered.unpersist()'''},
            'alternatives': '<ul><li>Write first, then read the written output for checks.</li></ul>',
            'tradeoffs': 'Caching uses executor memory; only cache what is reused.',
            'validation': 'One full scan per run in the UI.',
            'monitoring': 'Jobs per run and input bytes read.',
            'interview': '"Every action recomputed from the source. We kept one action, cached the shared result where '
                         'two were needed, and read counts from write metrics."',
        },
        {
            'id': 'sc-coalesce-slow',
            'title': 'coalesce(1) made the whole job single-threaded',
            'industry': 'Finance',
            'kind': 'Performance',
            'context': 'A team needed one output file and added coalesce(1) before writing.',
            'architecture': 'Spark job with a heavy transformation before the write.',
            'volume': 'Illustrative: hundreds of gigabytes input.',
            'problem': 'The job took many times longer; only one task ran in the final stage.',
            'symptoms': '<ul><li>One task processing all data; other cores idle.</li></ul>',
            'impact': 'SLA missed.',
            'investigation': '<ol><li>Read the stage in the UI: one task.</li><li>See coalesce has no exchange, so '
                             'the transformation ran inside that one task.</li></ol>',
            'root_cause': 'coalesce reduces partitions without a shuffle, so the preceding narrow work in the same '
                          'stage also runs on one partition.',
            'mitigation': 'Use repartition(1), which shuffles, so earlier work stays parallel.',
            'solution': 'Avoid a single file where possible; if required, repartition(1) after the heavy work, or '
                        'merge files in a separate small step.',
            'steps': '<ol><li>Replace coalesce(1) with repartition(1).</li><li>Discuss whether one file is really '
                     'needed.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Keep heavy work parallel',
                     'src': '''# coalesce(1): the transform runs in one task
# repartition(1): the transform runs in parallel, then one task writes
result = heavy_transform(df).repartition(1)
result.write.mode("overwrite").parquet(out_path)'''},
            'alternatives': '<ul><li>Let the consumer read many files.</li></ul>',
            'tradeoffs': 'repartition adds a shuffle; much cheaper than serialising the work.',
            'validation': 'The heavy stage runs with many tasks again.',
            'monitoring': 'Task counts per stage.',
            'interview': '"coalesce(1) has no shuffle, so the transformation before it ran in one task. repartition(1) '
                         'kept it parallel and only the write was single-threaded."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['components'], 'format': 'Conceptual',
         'q': 'What do the driver and the executors each do?',
         'hint': 'Plan and schedule versus run.',
         'solution': 'The driver runs the program, builds and optimises plans, splits them into stages and tasks, '
                     'schedules tasks and receives collected results. Executors run tasks, cache data and write and '
                     'serve shuffle files.',
         'why': 'Different failure modes follow from different roles.', 'alternatives': 'Spark Connect adds a thin '
                                                                                        'client in front of the driver.',
         'mistakes': 'Thinking the driver processes the data.', 'interview': 'Driver plans; executors execute.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['laziness'], 'format': 'Multiple choice',
         'q': 'Which of these starts a Spark job?',
         'options': ['filter', 'withColumn', 'groupBy', 'count'], 'answer': 3, 'hint': 'Action.',
         'solution': 'count is an action; the others are transformations.', 'why': 'Spark is lazy.',
         'alternatives': 'collect, show, write also trigger jobs.', 'mistakes': 'Expecting groupBy to run '
                                                                               'immediately.',
         'interview': 'Transformations describe; actions run.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['stages'], 'format': 'Conceptual',
         'q': 'What decides where one stage ends and the next begins?',
         'hint': 'Exchange.',
         'solution': 'A shuffle (an Exchange in the physical plan). Narrow transformations are pipelined into one '
                     'stage; a wide one needs data from all partitions, so it starts a new stage.',
         'why': 'Shuffle output must be complete before the next stage reads it.',
         'alternatives': 'Broadcast joins avoid a shuffle on one side.', 'mistakes': 'One stage per transformation.',
         'interview': 'Stages break at shuffles.', 'related': ['#diagrams']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['tasks'], 'format': 'Conceptual',
         'q': 'How many tasks does a stage have?',
         'hint': 'Partitions.',
         'solution': 'One per partition of the data the stage processes: input partitions for the first stage, '
                     'shuffle partitions after a shuffle.',
         'why': 'A task is one partition on one core.', 'alternatives': 'AQE may coalesce shuffle partitions.',
         'mistakes': 'Assuming tasks equal cores.', 'interview': 'Tasks = partitions.', 'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['prediction'], 'format': 'Scenario',
         'q': 'Input has 8 partitions and spark.sql.shuffle.partitions is 16, AQE off. How many stages and tasks '
              'does df.groupBy("k").count().collect() run?',
         'hint': 'One shuffle.',
         'solution': 'Two stages: 8 map tasks and 16 reduce tasks, 24 in total (as measured in the lab).',
         'why': 'groupBy adds one exchange.', 'alternatives': 'With AQE on, the second stage may have fewer tasks.',
         'mistakes': 'Forgetting the shuffle stage.', 'interview': 'Count exchanges, then partitions per stage.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['count'], 'format': 'Debugging',
         'q': 'Why does a simple df.count() show two stages, the second with one task?',
         'hint': 'Partial and final aggregation.',
         'solution': 'Each partition computes a partial count in stage one; the partial counts are shuffled to a '
                     'single partition where one task adds them.',
         'why': 'Aggregations split into partial and final steps.', 'alternatives': 'Metadata-based counts in '
                                                                                   'some table formats.',
         'mistakes': 'Thinking the extra stage is a bug.', 'interview': 'Partial counts, one final task.',
         'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['coalesce'], 'format': 'Debugging',
         'q': 'After adding coalesce(1) before a write, the whole transformation runs in one task. Why, and what is '
              'the fix?',
         'hint': 'No exchange.',
         'solution': 'coalesce merges partitions without a shuffle, so it stays in the same stage as the preceding '
                     'narrow work, which then runs on one partition. repartition(1) shuffles, keeping earlier work '
                     'parallel.',
         'why': 'Stage boundaries come only from exchanges.', 'alternatives': 'Write many files.',
         'mistakes': 'Using coalesce to reduce output files after heavy narrow work.',
         'interview': 'coalesce is narrow; it shrinks the whole stage.', 'related': ['#scenarios']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['caching'], 'format': 'Scenario',
         'q': 'In the Spark UI a stage is shown as "skipped". Is that a problem?',
         'hint': 'Reused output.',
         'solution': 'No. Its output (shuffle files or cached blocks) already existed, so Spark did not run it '
                     'again. The lab\'s second action on a cached aggregate skips one stage and runs 16 instead of 24 '
                     'tasks.',
         'why': 'Spark reuses materialised intermediate data.', 'alternatives': 'Recomputed stages appear when '
                                                                                'shuffle files are lost.',
         'mistakes': 'Treating skipped stages as failures.', 'interview': 'Skipped means reused.',
         'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['join'], 'format': 'Scenario',
         'q': 'A sort-merge join of two inputs (8 partitions each) is followed by count(). Predict stages and tasks '
              'with 16 shuffle partitions.',
         'hint': 'Both sides shuffle.',
         'solution': 'Four stages: 8 tasks per input side, 16 for the join, 1 for the final count: 33 tasks, as '
                     'measured in the lab.',
         'why': 'Each side needs an exchange on the join key; count adds a final stage.',
         'alternatives': 'A broadcast join removes one side\'s exchange.',
         'mistakes': 'Expecting the join to run in the scan stage.', 'interview': 'Two exchanges plus a final '
                                                                                  'aggregation.',
         'related': ['advanced-spark-pyspark/join-strategies']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['plans'], 'format': 'Debugging',
         'q': 'orderBy(col).limit(3).collect() ran as one stage with no exchange. Why not a full sort?',
         'hint': 'Top-k.',
         'solution': 'Spark plans a top-k (TakeOrderedAndProject): each task keeps its own top rows and the driver '
                     'merges the small results, so no range shuffle is needed.',
         'why': 'The optimiser recognises sort followed by a small limit.',
         'alternatives': 'A full orderBy then write does shuffle.', 'mistakes': 'Assuming every orderBy is '
                                                                                'expensive.',
         'interview': 'Read the physical plan; sort plus limit is top-k.',
         'related': ['advanced-spark-pyspark/catalyst-tungsten-plans']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['deploy'], 'format': 'Technology selection',
         'q': 'Client mode or cluster mode for a production batch job?',
         'hint': 'Where does the driver run?',
         'solution': 'Cluster mode: the driver runs in the cluster, close to executors, and survives the submitting '
                     'machine disconnecting. Client mode suits interactive work, where the driver must be local.',
         'why': 'Driver placement affects reliability and latency.', 'alternatives': 'Managed platforms decide this '
                                                                                     'for you.',
         'mistakes': 'Running production jobs from a laptop in client mode.', 'interview': 'Cluster mode for batch.',
         'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['partitions'], 'format': 'Configuration',
         'q': 'What does spark.sql.shuffle.partitions control, and why is the default of 200 often wrong?',
         'hint': 'Tasks after a shuffle.',
         'solution': 'The number of partitions (and tasks) after a shuffle in DataFrame and SQL work. 200 is too '
                     'many for small data (overhead, small files) and too few for very large data (huge tasks, '
                     'spills). Size it from data volume per partition, or let AQE coalesce partitions.',
         'why': 'One fixed number cannot suit all data sizes.', 'alternatives': 'AQE advisory partition size.',
         'mistakes': 'Never changing it.', 'interview': 'Size shuffle partitions from data, or use AQE.',
         'related': ['advanced-spark-pyspark/aqe-partition-sizing']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['driver'], 'format': 'Architecture design',
         'q': 'List the ways a driver becomes a bottleneck and how to design around each.',
         'hint': 'Data to the driver; too many tasks.',
         'solution': 'collect or toPandas of large results (write from executors); broadcasting large tables (use '
                     'shuffle joins or raise only with evidence); very many tiny tasks or files (fewer, larger '
                     'partitions; compaction); huge plans from long loops of transformations (checkpoint or break '
                     'the pipeline); many concurrent jobs in one application (separate applications or pools).',
         'why': 'There is one driver per application.', 'alternatives': 'Spark Connect for client isolation.',
         'mistakes': 'Only raising driver memory.', 'interview': 'Keep data and scheduling load off the driver.',
         'related': ['advanced-spark-pyspark/memory-management-oom']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['locality'], 'format': 'Conceptual',
         'q': 'What is data locality in task scheduling, and does it matter on cloud object storage?',
         'hint': 'Where the data lives.',
         'solution': 'The scheduler prefers to run a task where its data is (in memory, on the same node, the same '
                     'rack). With HDFS this saves network reads; with object storage input is remote for every '
                     'executor, so locality matters mainly for cached blocks and shuffle data.',
         'why': 'Locality waits trade latency for less network.', 'alternatives': 'Tune spark.locality.wait.',
         'mistakes': 'Expecting HDFS-style locality on object storage.', 'interview': 'Locality matters for cache '
                                                                                      'and shuffle on cloud storage.',
         'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['debugging'], 'format': 'Open-ended',
         'q': 'A colleague says "my Spark job is slow". What do you ask for first, in terms of this chapter?',
         'hint': 'Jobs, stages, tasks.',
         'solution': 'Which job and stage takes the time; how many tasks that stage has; whether task durations are '
                     'even or one task dominates (skew); shuffle read and write sizes and spill; whether stages are '
                     'recomputed instead of skipped; and how many actions the code runs.',
         'why': 'These locate the cause before any tuning.', 'alternatives': 'Event logs and a history server for '
                                                                            'past runs.',
         'mistakes': 'Changing configuration before locating the slow stage.',
         'interview': 'Find the slow stage, then its tasks.',
         'related': ['advanced-spark-pyspark/spark-ui-diagnosis']},
    ],
    'mistakes': [
        {'title': 'Collecting large results', 'why': 'Driver out of memory.', 'detect': 'Driver memory spikes at the '
                                                                                       'end.',
         'instead': 'Write from executors.', 'caveat': 'Small, bounded results are fine.'},
        {'title': 'Several actions on an uncached lineage', 'why': 'Repeated reads and computation.',
         'detect': 'Several jobs scanning the same input.', 'instead': 'One action, or persist shared results.',
         'caveat': 'Caching costs memory.'},
        {'title': 'coalesce(1) after heavy work', 'why': 'Work runs in one task.', 'detect': 'One-task stage doing '
                                                                                           'everything.',
         'instead': 'repartition(1) or many files.', 'caveat': 'coalesce is right for light final steps.'},
        {'title': 'Untuned shuffle partitions', 'why': 'Tiny or huge tasks.', 'detect': 'Task sizes far from tens to '
                                                                                       'hundreds of MB.',
         'instead': 'Size from data or enable AQE.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Common choices that change jobs, stages and tasks.',
        'rows': [
            ('Fewer output partitions after light work', 'coalesce(n)', 'No shuffle.'),
            ('Fewer or more partitions after heavy work', 'repartition(n)', 'Shuffle keeps work parallel.'),
            ('Result reused by several actions', 'persist, then unpersist', 'Skips recomputation.'),
            ('Large result', 'Distributed write', 'Keeps the driver small.'),
            ('Batch job in production', 'Cluster deploy mode', 'Driver near executors.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'How many jobs do transformations with no action start?', 'options': ['0', '1', 'One per '
                                                                                        'transformation', '2'],
             'answer': 0, 'explain': 'Lazy evaluation.', 'topic': 'Laziness'},
            {'q': 'groupBy then collect with 8 input and 16 shuffle partitions runs how many tasks?',
             'options': ['8', '16', '24', '128'], 'answer': 2, 'explain': '8 + 16.', 'topic': 'Tasks'},
            {'q': 'Which adds a shuffle?', 'options': ['coalesce(2)', 'filter', 'repartition(4)', 'withColumn'],
             'answer': 2, 'explain': 'repartition always exchanges.', 'topic': 'Shuffles'},
            {'q': 'A skipped stage means:', 'options': ['It failed', 'Its output already existed',
                                                        'It was cancelled', 'It had no data'],
             'answer': 1, 'explain': 'Reused shuffle or cache.', 'topic': 'Caching'},
            {'q': 'In the lab, the join plus count runs how many stages?', 'options': ['2', '3', '4', '5'],
             'answer': 2, 'explain': 'Two scans, join, final count.', 'topic': 'Joins'},
            {'q': 'Where does the driver run in cluster deploy mode?', 'options': ['On the submitting machine',
                                                                                  'Inside the cluster',
                                                                                  'On every executor', 'Nowhere'],
             'answer': 1, 'explain': 'Cluster mode.', 'topic': 'Deploy'},
        ],
        'assignment': '<p>Take a PySpark job you know (or write one with a read, two joins, an aggregation and a write). '
                      'Predict its jobs, stages and tasks; measure them with the lab\'s <code>measure</code> function; '
                      'explain every difference; then change one thing (shuffle partitions, a cache, a coalesce) and '
                      'predict and measure again.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: predictions 3, measurement 2, explanations 3, second '
                   'iteration 2. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Driver plans and schedules; executors run tasks.', 'Transformations are lazy; actions start jobs.',
                  'Stages break at shuffles (Exchange).', 'Tasks = partitions in the stage.',
                  'coalesce is narrow; repartition shuffles.', 'Skipped stages reuse shuffle or cache.',
                  'Keep large results off the driver.'],
        'terms': [('Job', 'Work started by one action.'), ('Stage', 'Tasks between shuffles.'), ('Task', 'One '
                  'partition processed on one core.'), ('Shuffle', 'Redistribution of rows by key across '
                  'partitions.'), ('Narrow transformation', 'Needs only one input partition.'),
                  ('Wide transformation', 'Needs data from all partitions.')],
        'configs': [('spark.sql.shuffle.partitions', '200 (default)', 'Partitions after a DataFrame shuffle'),
                    ('spark.sql.adaptive.enabled', 'true (default since 3.2)', 'AQE'),
                    ('spark.sql.autoBroadcastJoinThreshold', '10 MB (default)', 'Broadcast joins'),
                    ('spark.submit.deployMode', 'client or cluster', 'Driver placement')],
        'practices': ['Predict stages and tasks before running.', 'Read the physical plan for Exchanges.',
                      'One action per production path where possible.', 'Write results; do not collect them.'],
        'talking': ['Stages break at shuffles; tasks are partitions.', 'Skipped stages are reuse, not failure.',
                    'The driver is the bottleneck to protect.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Cluster Mode Overview',
         'url': 'https://spark.apache.org/docs/3.5.0/cluster-overview.html', 'version': 'Spark 3.5.0',
         'note': 'Driver, executors, cluster managers, glossary of job, stage and task.'},
        {'title': 'Apache Spark 3.5: RDD Programming Guide (transformations, actions, shuffle operations)',
         'url': 'https://spark.apache.org/docs/3.5.0/rdd-programming-guide.html', 'version': 'Spark 3.5.0',
         'note': 'Lazy evaluation and shuffles.'},
        {'title': 'Apache Spark 3.5: Configuration', 'url': 'https://spark.apache.org/docs/3.5.0/configuration.html',
         'version': 'Spark 3.5.0', 'note': 'Shuffle partitions, AQE, broadcast threshold, deploy mode.'},
        {'title': 'PySpark 3.5 API: SparkContext.statusTracker',
         'url': 'https://spark.apache.org/docs/3.5.0/api/python/reference/api/pyspark.SparkContext.statusTracker.html',
         'version': 'PySpark 3.5.0', 'note': 'Used by the lab to count jobs, stages and tasks.'},
    ],
}
