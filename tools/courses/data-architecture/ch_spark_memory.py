"""Chapter: Memory management, garbage collection and out-of-memory errors (Module 2, Advanced Apache Spark and
PySpark).

Written from the Apache Spark 3.5 documentation and general practice; explanations, code, examples and diagrams
are original. Lab code: tools/course_code/spark_memory, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'memory-management-oom',
    'title': 'Memory Management, Garbage Collection and Out-of-Memory Errors',
    'description': 'How Spark divides executor and driver memory, why jobs run out of it, and how to tell heap, '
                   'overhead, Python and driver failures apart, with a calculator.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Spark 3.5 (unified memory manager). Lab tested with PySpark 3.5.0, Python 3.10 and Java 8 '
                'in local mode.',
    'lab_minutes': 45,
    'prerequisites': [
        'Shuffles and spills (earlier chapter).',
    ],
    'objectives': [
        'Calculate an executor\'s container size, unified memory, user memory and per-task execution memory.',
        'Explain how execution and storage memory borrow from each other.',
        'Classify an out-of-memory failure by where it happened: heap, overhead, Python worker or driver.',
        'Choose fixes that reduce memory need before adding memory.',
        'Use caching deliberately and release it.',
    ],
    'why': '<p>"Out of memory" is not one problem. A container killed by the cluster manager for exceeding its '
           'limit, a Java heap error inside a task, a Python worker using memory the JVM knows nothing about, and a '
           'driver collecting too much data all look like memory failures, but each has a different cause and fix. '
           'Doubling executor memory fixes some of them, wastes money on others, and does nothing for the rest.</p>'
           '<p>This chapter builds the memory layout from Spark\'s own formula, checks it against a running Spark, '
           'and reproduces a driver result-size failure with the fixes that avoid it.</p>',
    'roles': ['Senior Data Engineer', 'Big Data Engineer', 'Platform Engineer'],
    'outcomes': [
        'A memory calculator verified against Spark\'s memory manager.',
        'A classification of memory failures by symptom and location.',
        'A fix order that starts with reducing memory need.',
    ],
    'concepts': {
        'simple': '''
<p>An executor's memory has several parts:</p>
<ul>
<li><strong>Heap</strong> (<code>spark.executor.memory</code>): the JVM's memory. Spark keeps 300 MB reserved,
splits the rest into <em>unified memory</em> (60%, for execution and caching) and <em>user memory</em> (40%, for
your objects, UDF data structures and Spark's internal metadata).</li>
<li><strong>Overhead</strong> (<code>spark.executor.memoryOverhead</code>): memory outside the heap for the JVM
itself, network buffers and native libraries. Default: 10% of the heap, at least 384 MB.</li>
<li><strong>Python memory</strong> (<code>spark.executor.pyspark.memory</code>, unset by default): for Python
workers running UDFs. If unset, Python workers use overhead memory.</li>
</ul>
<p>The cluster manager grants a container of heap plus overhead plus Python and off-heap memory, and kills the
executor if it uses more.</p>''',
        'intermediate': '''
<p><strong>Unified memory</strong> is shared between <em>execution</em> (sorts, hash tables for joins and
aggregations, shuffle buffers) and <em>storage</em> (cached data and broadcast variables). Either can borrow from
the other when it is free. Execution can evict cached blocks to reclaim memory, but not below the protected storage
region (<code>spark.memory.storageFraction</code>, half of unified memory by default). Storage cannot evict
execution.</p>
<p><strong>Per-task memory.</strong> Execution memory is shared among the tasks running at once on an executor.
With N tasks running, each may use up to 1/N of the execution pool and is guaranteed at least 1/(2N) before it
must spill. More cores per executor means less memory per task.</p>
<p><strong>From the lab</strong>, a 16 GB heap with 5 cores: container 18,022 MB (with 1,638 MB overhead),
unified 9,650 MB, user 6,434 MB, and at most 1,930 MB of execution memory per task (965 MB if cached data fills the
protected storage region). Adding 2 GB of PySpark memory makes the container 20,070 MB and leaves the JVM regions
unchanged.</p>''',
        'advanced': '''
<p><strong>Where memory failures come from:</strong></p>
<ul>
<li><strong>Container killed for exceeding memory limits</strong> (YARN or Kubernetes, exit codes such as 137 or
"OOMKilled"): memory outside the heap grew beyond overhead: Python workers, Arrow buffers, native libraries, many
threads. Fix by setting <code>spark.executor.pyspark.memory</code> or raising overhead, and by reducing Python-side
data (batch sizes, avoiding large objects in UDFs).</li>
<li><strong>java.lang.OutOfMemoryError: Java heap space in a task</strong>: something held too much on the heap that
could not spill: a huge single group in <code>collect_list</code>, a very large broadcast hash table, a skewed key in
a shuffled hash join, user code building large structures. Spilling handles sorts and aggregations; it does not
handle one value or one group larger than memory.</li>
<li><strong>GC overhead limit exceeded or long GC pauses</strong>: the heap is nearly full of live objects; often
too many cores per executor for the memory, or caching more than fits.</li>
<li><strong>Driver failures</strong>: <code>collect()</code> or <code>toPandas()</code> of large results, large
broadcasts built on the driver, or very many tasks and files tracked in driver memory.
<code>spark.driver.maxResultSize</code> (1 GB by default) stops a collect before it exhausts the driver; the lab
sets it to 1 MB and shows the failure.</li>
</ul>
<p><strong>Off-heap memory</strong> (<code>spark.memory.offHeap.enabled</code>) moves execution and storage memory
outside the JVM heap, reducing GC pressure; it must be added to the container size explicitly.</p>''',
        'architect': '''
<p><strong>Fix order for memory problems:</strong></p>
<ol>
<li>Reduce the data in memory: project only needed columns, filter early, pre-aggregate, avoid
<code>collect_list</code> of unbounded groups.</li>
<li>Fix the shape: skewed keys, oversized broadcasts, a few huge partitions (more or better-sized partitions spread
the same data over more tasks).</li>
<li>Rebalance the executor: fewer cores per executor gives each task more memory without more hardware.</li>
<li>Add the right kind of memory: heap for JVM errors, overhead or PySpark memory for container kills, driver memory
only for legitimate driver needs.</li>
</ol>
<p><strong>Executor shape.</strong> A common starting point is 4 to 5 cores per executor and enough heap for each
task's share of execution memory to suit the workload; very large heaps (tens of gigabytes per executor with many
cores) tend to have longer GC pauses. Measure with the Spark UI's executor and stage metrics (spill, GC time, peak
execution memory) rather than guessing.</p>
<p><strong>Caching policy.</strong> Cache only data reused several times in the same application, cache after
filtering and projection, use MEMORY_AND_DISK so eviction does not force recomputation, and unpersist when done.
Caching everything takes execution memory away from sorts and joins and can make jobs slower.</p>''',
    },
    'diagrams': [
        {
            'id': 'executor-memory',
            'title': 'Executor memory layout',
            'caption': 'From the lab, a 16 GB heap with 5 cores (MB). The container also includes overhead and any '
                       'PySpark or off-heap memory.',
            'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="em-t em-d" class="dg">
<title id="em-t">Executor memory regions</title>
<desc id="em-d">Container of 18022 MB: heap 16384 MB and overhead 1638 MB. The heap holds reserved 300 MB, user memory 6434 MB and unified memory 9650 MB. Unified memory is shared by execution and storage; the protected storage region is 4825 MB.</desc>
<rect class="dg-box" x="20" y="30" width="600" height="160" rx="6"/>
<text class="dg-txt" x="30" y="22">container 18,022</text>
<rect class="dg-box" x="30" y="45" width="480" height="135" rx="4"/><text class="dg-txt" x="40" y="62">JVM heap 16,384</text>
<rect class="dg-warn" x="520" y="45" width="90" height="135" rx="4"/><text class="dg-txt" x="528" y="66">overhead</text><text class="dg-txt" x="528" y="84">1,638</text>
<rect class="dg-box" x="40" y="72" width="50" height="100" rx="3"/><text class="dg-mut" x="44" y="126">300</text>
<rect class="dg-box" x="98" y="72" width="140" height="100" rx="3"/><text class="dg-txt" x="106" y="118">user 6,434</text>
<rect class="dg-acc" x="246" y="72" width="256" height="100" rx="3"/><text class="dg-txt" x="256" y="92">unified 9,650</text>
<line class="dg-line" x1="374" y1="100" x2="374" y2="168" stroke-dasharray="4 3"/>
<text class="dg-mut" x="256" y="130">execution</text><text class="dg-mut" x="382" y="130">storage</text>
<text class="dg-mut" x="382" y="148">(protected 4,825)</text>
<text class="dg-mut" x="20" y="214">Per task with 5 tasks running: up to 1,930 of execution memory.</text>
</svg>''',
        },
        {
            'id': 'oom-map',
            'title': 'Where a memory failure happened',
            'caption': 'Read the error and where it occurred before changing any setting.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="om-t om-d" class="dg">
<title id="om-t">Memory failure classification</title>
<desc id="om-d">Container killed by the cluster manager: memory outside the heap, fix with overhead or PySpark memory and less Python-side data. Java heap space in a task: unspillable data such as a huge group or broadcast. GC overhead: too much live data per executor. Driver errors: collect, toPandas or large broadcasts.</desc>
<g class="dg-box"><rect x="20" y="20" width="290" height="80" rx="4"/><rect x="330" y="20" width="290" height="80" rx="4"/><rect x="20" y="120" width="290" height="80" rx="4"/><rect x="330" y="120" width="290" height="80" rx="4"/></g>
<g class="dg-txt"><text x="30" y="42">Container killed (137, OOMKilled)</text><text x="340" y="42">Java heap space in a task</text><text x="30" y="142">GC overhead, long GC pauses</text><text x="340" y="142">Driver: maxResultSize, driver OOM</text></g>
<g class="dg-mut"><text x="30" y="64">outside the heap: Python, native</text><text x="30" y="84">fix: overhead, pyspark.memory</text>
<text x="340" y="64">data that cannot spill</text><text x="340" y="84">fix: skew, broadcast size, groups</text>
<text x="30" y="164">too much live data per executor</text><text x="30" y="184">fix: fewer cores, less caching</text>
<text x="340" y="164">collect, toPandas, big broadcasts</text><text x="340" y="184">fix: write or aggregate instead</text></g>
</svg>''',
        },
        {
            'id': 'cores-vs-memory',
            'title': 'Same heap, more cores, less per task',
            'caption': 'Per-task execution memory ceiling with every core busy and no cached data, from the '
                       'calculator.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="cm-t cm-d" class="dg">
<title id="cm-t">Per-task memory by executor shape</title>
<desc id="cm-d">4 GB heap with 4 cores: 569 MB per task. 16 GB with 5 cores: 1930 MB. 32 GB with 8 cores: 2435 MB.</desc>
<g class="dg-mut"><text x="20" y="42">4g, 4 cores</text><text x="20" y="82">16g, 5 cores</text><text x="20" y="122">32g, 8 cores</text></g>
<g class="dg-acc"><rect x="150" y="28" width="57" height="20" rx="3"/><rect x="150" y="68" width="193" height="20" rx="3"/><rect x="150" y="108" width="244" height="20" rx="3"/></g>
<g class="dg-txt"><text x="215" y="43">569 MB</text><text x="351" y="83">1,930 MB</text><text x="402" y="123">2,435 MB</text></g>
<text class="dg-mut" x="20" y="158">Doubling the heap while nearly doubling cores adds little per task.</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Compute executor memory layouts, confirm the formula against Spark\'s memory manager, reproduce a '
                'driver result-size failure with two fixes, and observe a cache filled and released.',
        'setup': '<p>Python 3.9 or later, <code>pip install pyspark==3.5.0</code>, Java 8, 11 or 17. Local mode, under '
                 'a minute. The lab starts Spark with <code>spark.driver.maxResultSize=1m</code> so the driver limit '
                 'is reached with a small result.</p>',
        'steps': [
            '<strong>Read <code>layout</code>.</strong> Work out the 4 GB, 4-core row by hand first: overhead, unified, '
            'user, per task.',
            '<strong>Run it.</strong> <code>python memory_lab.py</code>.',
            '<strong>Check section 2:</strong> the calculator agrees with Spark\'s UnifiedMemoryManager for this JVM.',
            '<strong>Section 3:</strong> <code>collect()</code> fails; aggregating or streaming succeeds.',
            '<strong>Section 4:</strong> 8 of 8 partitions cached, the plan reads the cache, 0 after '
            '<code>unpersist()</code>. Then run the tests.',
        ],
        'code': [
            {'title': 'memory_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_memory/memory_lab.py',
             'output': 'spark_memory/memory_lab'},
            {'title': 'spark_metrics.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_memory/spark_metrics.py'},
            {'title': 'test_memory_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_memory/test_memory_lab.py'},
        ],
        'verify': '''<ul>
<li>16g, 5 cores: container 18,022, unified 9,650, per task 1,930 MB.</li>
<li>2 GB PySpark memory adds exactly 2,048 MB to the container and nothing to unified memory.</li>
<li>Calculator equals Spark's memory manager: True.</li>
<li>collect() fails on maxResultSize; the aggregate returns 300,000 rows counted; 300,000 rows streamed.</li>
<li>8 of 8 partitions cached; 0 after unpersist.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a row for an executor with off-heap memory enabled. Which numbers change?</li>
<li>Change <code>MAX_RESULT</code> to <code>"64m"</code>. Does collect succeed? What would happen with
10 million rows?</li>
<li>Persist with <code>MEMORY_ONLY</code> and check <code>getRDDStorageInfo()</code> memory and disk sizes.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-container-killed',
            'title': 'Executors killed while the heap looked fine',
            'industry': 'Insurance',
            'kind': 'Production incident',
            'context': 'A PySpark job scoring policies with a Python UDF that loaded a model per worker.',
            'architecture': 'YARN, 16 GB heap, 5 cores per executor, default overhead.',
            'volume': 'Illustrative: tens of millions of rows per run.',
            'problem': 'Executors lost with "Container killed by YARN for exceeding memory limits".',
            'symptoms': '<ul><li>No Java heap errors; GC normal.</li><li>Lost executors and task retries.</li></ul>',
            'impact': 'Runs doubled in length; occasional failures after retries.',
            'investigation': '<ol><li>Classify: container kill, so outside the heap.</li><li>Count Python workers: '
                             'one per core, each holding a model.</li></ol>',
            'root_cause': 'Five Python workers each loading a model exceeded the overhead memory.',
            'mitigation': 'Raise overhead.',
            'solution': 'Set spark.executor.pyspark.memory for the Python workers explicitly; load the model once per '
                        'worker with a lazily initialised global; consider fewer cores per executor.',
            'steps': '<ol><li>Measure Python memory per worker.</li><li>Size pyspark.memory.</li><li>Retest.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'spark-defaults.conf',
                     'src': '''spark.executor.memory          16g
spark.executor.cores           5
spark.executor.pyspark.memory  6g
spark.executor.memoryOverhead  2g'''},
            'alternatives': '<ul><li>Score outside Spark in a service.</li></ul>',
            'tradeoffs': 'Larger containers mean fewer executors per node.',
            'validation': 'No container kills over a week.',
            'monitoring': 'Lost executors and exit codes.',
            'interview': '"It was a container kill, not a heap error: Python workers lived outside the heap. We sized '
                         'PySpark memory explicitly."',
        },
        {
            'id': 'sc-collect-list',
            'title': 'Java heap space from one customer\'s history',
            'industry': 'Telecoms',
            'kind': 'Production incident',
            'context': 'A job built a list of all events per customer with collect_list.',
            'architecture': 'Aggregation by customer.',
            'volume': 'Illustrative: a few test accounts had hundreds of millions of events.',
            'problem': 'OutOfMemoryError: Java heap space in one task.',
            'symptoms': '<ul><li>One task failing repeatedly; others fine.</li></ul>',
            'impact': 'Daily job failed.',
            'investigation': '<ol><li>Find the key of the failing task.</li><li>Count events per customer.</li></ol>',
            'root_cause': 'One group\'s list was larger than the task\'s memory and cannot spill.',
            'mitigation': 'Exclude test accounts.',
            'solution': 'Cap lists (most recent N events with a window and filter), or store events and query them '
                        'instead of building lists; filter known test accounts.',
            'steps': '<ol><li>Cap list sizes.</li><li>Filter test accounts.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Keep the latest 100 events per customer',
                     'src': '''w = Window.partitionBy("customer_id").orderBy(F.desc("event_ts"))
recent = (events.withColumn("rn", F.row_number().over(w)).filter("rn <= 100")
                .groupBy("customer_id").agg(F.collect_list("event_type").alias("recent_events")))'''},
            'alternatives': '<ul><li>Aggregate counts instead of lists.</li></ul>',
            'tradeoffs': 'Truncated history in the output.',
            'validation': 'Max list length bounded.',
            'monitoring': 'Largest group size per run.',
            'interview': '"Spill handles many rows, not one enormous value. We bounded the group."',
        },
        {
            'id': 'sc-topandas',
            'title': 'A notebook that took down the driver',
            'industry': 'Retail',
            'kind': 'Production incident',
            'context': 'An analyst raised maxResultSize to 0 (unlimited) to make toPandas() work on a large table.',
            'architecture': 'Shared interactive cluster.',
            'volume': 'Illustrative: tens of gigabytes of results.',
            'problem': 'Driver out of memory; all notebooks on the cluster lost their sessions.',
            'symptoms': '<ul><li>Driver restarts.</li></ul>',
            'impact': 'Interrupted work for the whole team.',
            'investigation': '<ol><li>Driver logs show the collect.</li></ol>',
            'root_cause': 'Removing the safety limit let one collect exhaust the driver.',
            'mitigation': 'Restore the limit.',
            'solution': 'Aggregate or sample in Spark before converting; write large results to storage; keep the '
                        'cluster default limit.',
            'steps': '<ol><li>Restore the default.</li><li>Teach aggregate-then-collect.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Aggregate before toPandas',
                     'src': '''summary = sales.groupBy("region", "month").agg(F.sum("amount").alias("amount"))
pdf = summary.toPandas()   # small result'''},
            'alternatives': '<ul><li>toLocalIterator for streaming review.</li></ul>',
            'tradeoffs': 'Less raw data locally.',
            'validation': 'No driver restarts.',
            'monitoring': 'Driver memory and result sizes.',
            'interview': '"maxResultSize is a safety limit. We moved the work into Spark instead of removing it."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['layout'], 'format': 'Conceptual',
         'q': 'What are the main regions of an executor\'s heap?',
         'hint': 'Reserved, user, unified.',
         'solution': '300 MB reserved; unified memory (spark.memory.fraction, 60% of the rest) for execution and '
                     'storage; user memory (the remaining 40%) for user objects and metadata.',
         'why': 'Explains where memory goes.', 'alternatives': 'Off-heap memory.',
         'mistakes': 'Thinking all of the heap is for caching.', 'interview': 'Reserved, user, unified.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['overhead'], 'format': 'Multiple choice',
         'q': 'Default executor memory overhead for a 2 GB heap:', 'options': ['204 MB', '384 MB', '512 MB', '2 GB'],
         'answer': 1, 'hint': 'Minimum.', 'solution': '384 MB, the minimum, because 10% is less.',
         'why': 'JVM and native needs.', 'alternatives': 'Set explicitly.', 'mistakes': 'Forgetting the minimum.',
         'interview': 'max(384 MB, 10%).', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['driver'], 'format': 'Conceptual',
         'q': 'What does spark.driver.maxResultSize protect against?',
         'hint': 'collect.',
         'solution': 'Results sent to the driver (collect, toPandas) larger than the limit fail the job instead of '
                     'exhausting driver memory.',
         'why': 'Driver failure affects the whole application.', 'alternatives': 'Write results out.',
         'mistakes': 'Setting it to unlimited.', 'interview': 'A safety limit on results to the driver.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['cache'], 'format': 'Conceptual',
         'q': 'Why does persist() alone not cache anything?',
         'hint': 'Lazy.',
         'solution': 'Persist marks the plan; data is cached when an action computes it.',
         'why': 'Spark is lazy.', 'alternatives': 'count() after persist.',
         'mistakes': 'Measuring before an action.', 'interview': 'Lazy until an action.', 'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['unified'], 'format': 'Conceptual',
         'q': 'How do execution and storage memory share the unified region?',
         'hint': 'Borrow and evict.',
         'solution': 'Each can borrow free memory from the other. Execution can evict cached blocks down to the '
                     'protected storage region; storage cannot evict execution.',
         'why': 'Sorts and joins must not fail because of caching.', 'alternatives': 'Static memory manager (removed).',
         'mistakes': 'Expecting cached data to be permanent.', 'interview': 'Execution evicts storage, not vice versa.',
         'related': ['#concepts']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['per-task'], 'format': 'Scenario',
         'q': 'A 16 GB heap with 5 cores: what is the per-task execution memory ceiling?',
         'hint': 'Unified divided by tasks.',
         'solution': 'Unified = (16,384 - 300) x 0.6 = 9,650 MB; per task up to 9,650 / 5 = 1,930 MB with no cached '
                     'data.',
         'why': 'Determines spill.', 'alternatives': 'Fewer cores.', 'mistakes': 'Dividing the whole heap.',
         'interview': 'Unified over concurrent tasks.', 'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['container'], 'format': 'Debugging',
         'q': 'Executors are killed for exceeding container memory but there are no heap errors. What is happening?',
         'hint': 'Outside the heap.',
         'solution': 'Memory outside the JVM heap (Python workers, native buffers) exceeded the overhead. Set '
                     'spark.executor.pyspark.memory or raise overhead, and reduce Python-side memory.',
         'why': 'The cluster manager enforces the whole container.', 'alternatives': 'Fewer cores.',
         'mistakes': 'Raising heap memory.', 'interview': 'Container kill means off-heap usage.',
         'related': ['#scenarios']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['spill'], 'format': 'Conceptual',
         'q': 'Why can a task run out of heap even though Spark spills?',
         'hint': 'Single values.',
         'solution': 'Spilling works for many records in sorts and aggregation buffers; a single huge group value '
                     '(collect_list), a broadcast hash table or user data structures cannot be spilled.',
         'why': 'Spill granularity.', 'alternatives': 'Bound groups.', 'mistakes': 'Assuming spill prevents all OOM.',
         'interview': 'Spill handles many rows, not one huge object.', 'related': ['#scenarios']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['gc'], 'format': 'Debugging',
         'q': 'Stage GC time is a large fraction of task time. What do you check?',
         'hint': 'Live data.',
         'solution': 'Caching volume, cores per executor relative to heap, large user objects in UDFs, and data '
                     'formats creating many objects; reduce live data or tasks per executor.',
         'why': 'GC cost scales with live objects.', 'alternatives': 'Off-heap memory.',
         'mistakes': 'Only raising heap.', 'interview': 'Reduce live objects per executor.', 'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['shape'], 'format': 'Architecture design',
         'q': 'Choose between 4 executors of 64 GB and 16 cores, and 16 executors of 16 GB and 4 cores.',
         'hint': 'Per task memory, GC, failure blast radius.',
         'solution': 'Same total cores and memory; per-task memory is similar. Smaller executors usually have '
                     'shorter GC pauses and lose less work per executor failure; larger ones share broadcasts and '
                     'cache across more tasks. Start with moderate sizes and measure.',
         'why': 'Shape affects GC and resilience.', 'alternatives': 'Workload-specific pools.',
         'mistakes': 'Maximal executors by default.', 'interview': 'Moderate executors, measured.',
         'related': ['advanced-spark-pyspark/cluster-sizing-100gb-10tb']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['broadcast'], 'format': 'Debugging',
         'q': 'Driver out-of-memory during a join. What could cause it?',
         'hint': 'Broadcasts go through the driver.',
         'solution': 'A broadcast of a large table: the driver collects and serialises the side before sending it. '
                     'Narrow or stop broadcasting it, or check AQE thresholds.',
         'why': 'Broadcast build happens on the driver.', 'alternatives': 'Sort-merge join.',
         'mistakes': 'Raising executor memory.', 'interview': 'Broadcasts pass through the driver.',
         'related': ['advanced-spark-pyspark/join-strategies']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['python'], 'format': 'Configuration',
         'q': 'What does spark.executor.pyspark.memory change?',
         'hint': 'Container and limit.',
         'solution': 'It reserves memory for Python workers in the container request and limits each executor\'s '
                     'Python memory, so Python usage is accounted for instead of consuming overhead.',
         'why': 'Python memory is invisible to the JVM.', 'alternatives': 'Raise overhead.',
         'mistakes': 'Leaving Python memory unaccounted.', 'interview': 'Explicit memory for Python workers.',
         'related': ['#lab']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['triage'], 'format': 'Open-ended',
         'q': 'Write a triage guide for memory failures.',
         'hint': 'Location first.',
         'solution': 'Identify where (driver, executor heap, container, Python) from the error and logs; check for '
                     'skew, large groups or broadcasts; check cores per executor and caching; fix data shape before '
                     'resizing; resize the right region; verify with spill, GC and peak memory metrics.',
         'why': 'Different failures need different fixes.', 'alternatives': 'Automatic retries.',
         'mistakes': 'Doubling memory for everything.', 'interview': 'Classify, reduce, rebalance, resize.',
         'related': ['#diagrams']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['cache'], 'format': 'Architecture design',
         'q': 'When is caching harmful?',
         'hint': 'Memory competition.',
         'solution': 'When data is used once, when cached before filtering, when it pushes execution memory into '
                     'spills or evictions, or when it is never released in long-running applications.',
         'why': 'Caching competes with execution.', 'alternatives': 'Write intermediate results to storage.',
         'mistakes': 'Caching every DataFrame.', 'interview': 'Cache reused, filtered data; unpersist.',
         'related': ['advanced-spark-pyspark/small-files-pruning-caching']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['cost'], 'format': 'Open-ended',
         'q': 'How do you right-size memory for a recurring job?',
         'hint': 'Peaks and spill.',
         'solution': 'Collect peak execution memory, spill and GC metrics across runs; reduce memory when there is '
                     'no spill and peaks are low; increase per-task memory where spill dominates; account for '
                     'Python and overhead separately; re-check after data growth.',
         'why': 'Memory is cost.', 'alternatives': 'Autoscaling.', 'mistakes': 'Sizing from one run.',
         'interview': 'Measure peaks and spill over many runs.',
         'related': ['advanced-spark-pyspark/benchmarking-cost-optimisation']},
    ],
    'mistakes': [
        {'title': 'Raising heap for container kills', 'why': 'The excess is outside the heap.',
         'detect': 'Exit 137 or OOMKilled without heap errors.', 'instead': 'Overhead or PySpark memory.',
         'caveat': 'None.'},
        {'title': 'Unlimited maxResultSize', 'why': 'Driver failure takes down the application.',
         'detect': 'maxResultSize=0.', 'instead': 'Aggregate or write results.', 'caveat': 'None.'},
        {'title': 'Many cores per executor with little heap', 'why': 'Little memory per task.',
         'detect': 'Spill and GC.', 'instead': 'Fewer cores or more memory.', 'caveat': 'I/O-bound jobs.'},
        {'title': 'Caching without unpersist', 'why': 'Starves execution.', 'detect': 'Storage tab full.',
         'instead': 'Unpersist when done.', 'caveat': 'Short applications.'},
    ],
    'decision': {
        'intro': 'Fix memory problems by where they occur.',
        'rows': [
            ('Container killed, no heap error', 'pyspark.memory or overhead', 'Memory is outside the heap.'),
            ('Heap error in one task', 'Fix skew or group size', 'Unspillable data.'),
            ('Heavy spill everywhere', 'Fewer cores or more heap per executor', 'More memory per task.'),
            ('Driver result failures', 'Aggregate, write, or stream', 'Keep the safety limit.'),
            ('High GC time', 'Less caching or smaller executors', 'Fewer live objects.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Unified memory for a 4 GB heap (MB):', 'options': ['2,278', '2,458', '3,796', '4,096'],
             'answer': 0, 'explain': '(4,096 - 300) x 0.6.', 'topic': 'Layout'},
            {'q': 'Storage can evict execution memory:', 'options': ['Always', 'Never', 'Below 50%', 'With AQE'],
             'answer': 1, 'explain': 'Only execution evicts storage.', 'topic': 'Unified'},
            {'q': 'A container kill with no heap error points to:', 'options': ['Heap', 'Outside the heap',
                                                                                 'Driver', 'Disk'], 'answer': 1,
             'explain': 'Overhead or Python.', 'topic': 'Failures'},
            {'q': 'collect_list of a huge group can fail because:', 'options': ['It spills', 'One value cannot spill',
                                                                                 'AQE', 'Broadcast'], 'answer': 1,
             'explain': 'Spill granularity.', 'topic': 'Spill'},
            {'q': 'In the lab, cached partitions after unpersist:', 'options': ['8', '4', '1', '0'], 'answer': 3,
             'explain': 'Released.', 'topic': 'Cache'},
            {'q': 'More cores on the same heap means:', 'options': ['More memory per task', 'Less memory per task',
                                                                    'No change', 'Less overhead'], 'answer': 1,
             'explain': 'Shared pool.', 'topic': 'Per task'},
        ],
        'assignment': '<p>For one production job, compute the executor layout, collect spill, GC time and peak memory '
                      'per stage, classify any memory failures, and propose a sizing change with expected '
                      'per-task memory, cost implications and a verification plan.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: layout 3, classification 3, proposal 4. Pass: 4 of 6 and 7 '
                   'of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Container = heap + overhead + Python + off-heap.', 'Heap = 300 MB + user + unified.',
                  'Unified = (heap - 300 MB) x 0.6.', 'Per task: up to 1/N of the execution pool.',
                  'Execution evicts storage down to the protected region.', 'Classify failures by location.',
                  'Keep maxResultSize.'],
        'terms': [('Unified memory', 'Shared execution and storage region.'), ('User memory', 'Heap for user '
                                                                                             'objects.'),
                  ('Overhead', 'Non-heap container memory.'), ('Protected storage', 'Cache not evictable by '
                                                                                    'execution.'),
                  ('maxResultSize', 'Limit on results sent to the driver.')],
        'configs': [('spark.executor.memory', '1g (default)', 'Heap'),
                    ('spark.executor.memoryOverheadFactor', '0.10 (default)', 'Overhead, min 384 MB'),
                    ('spark.memory.fraction', '0.6 (default)', 'Unified share'),
                    ('spark.memory.storageFraction', '0.5 (default)', 'Protected storage'),
                    ('spark.driver.maxResultSize', '1g (default)', 'Driver result limit'),
                    ('spark.executor.pyspark.memory', 'unset (default)', 'Python worker memory')],
        'practices': ['Classify before resizing.', 'Bound group sizes.', 'Moderate executor shapes.',
                      'Cache deliberately.'],
        'talking': ['Spill is not a cure for huge values.', 'Container kills are outside the heap.',
                    'Driver limits are safety features.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Tuning Spark, memory management overview',
         'url': 'https://spark.apache.org/docs/3.5.0/tuning.html', 'version': 'Spark 3.5.0',
         'note': 'Unified memory, fractions, GC tuning.'},
        {'title': 'Apache Spark 3.5: Configuration (memory management, application properties)',
         'url': 'https://spark.apache.org/docs/3.5.0/configuration.html', 'version': 'Spark 3.5.0',
         'note': 'executor.memory, memoryOverhead, pyspark.memory, driver.maxResultSize defaults.'},
        {'title': 'PySpark 3.5 API: DataFrame.persist',
         'url': 'https://spark.apache.org/docs/3.5.0/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.persist.html',
         'version': 'PySpark 3.5.0', 'note': 'Storage levels.'},
    ],
}
