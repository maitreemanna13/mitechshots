"""Chapter: Shuffles, spills and serialization (Module 2, Advanced Apache Spark and PySpark).

Written from the Apache Spark 3.5 documentation and general practice; explanations, code, examples and diagrams
are original. Lab code: tools/course_code/spark_shuffle, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'shuffle-spill-serialization',
    'title': 'Shuffles, Spills and Serialization',
    'description': 'Measure what a shuffle moves and why: partial aggregation, shuffle width, block counts, '
                   'forced spills and the JVM-to-Python boundary.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Apache Spark 3.5. Lab tested with PySpark 3.5.0, Python 3.10 and Java 8 in local mode.',
    'lab_minutes': 55,
    'prerequisites': [
        'Spark execution and physical plans (previous two chapters).',
    ],
    'objectives': [
        'Explain how a shuffle works: map-side files, blocks, fetches, and why it is the most expensive step.',
        'Reduce shuffle volume with partial aggregation, early projection and sensible partition counts.',
        'Recognise spills, explain their cause, and decide between more memory and more partitions.',
        'Know which serialisation applies where: Tungsten rows, Java or Kryo for RDDs, pickle and Arrow for Python.',
        'Read shuffle and spill metrics in plans and the Spark UI.',
    ],
    'why': '<p>Most slow Spark stages are slow because of what they shuffle: too many rows, too wide rows, too many '
           'tiny blocks, or more data than fits in memory, which then spills to disk. These are all measurable. In '
           'the lab, the same aggregation shuffles 8,000 rows written one way and 1,000,000 written another; '
           'dropping two unused columns cuts shuffled bytes from 104 MB to 24 MB.</p>'
           '<p>This chapter explains the shuffle mechanism and gives you the measurements to reason about it, so '
           'tuning becomes a calculation rather than trial and error.</p>',
    'roles': ['Senior Data Engineer', 'Big Data Engineer', 'Data Platform Engineer'],
    'outcomes': [
        'Measured shuffle records, bytes and blocks for five variations of the same work.',
        'A forced spill that changes nothing in the result, only where the data went.',
        'A rule of thumb for each shuffle cost and its fix.',
    ],
    'concepts': {
        'simple': '''
<p>A <strong>shuffle</strong> moves rows between executors so that rows with the same key end up in the same
partition. It is needed for groupBy, joins (unless one side is broadcast), distinct, repartition and global sorts.</p>
<p>It is expensive because every row involved is <strong>serialised</strong> (turned into bytes), written to local
disk, sent over the network, and read back.</p>
<p>When an operation needs more memory than it has, Spark <strong>spills</strong>: it writes sorted chunks to local
disk and merges them later. The result is the same, just slower.</p>
<p>Three simple habits reduce shuffle cost: aggregate before shuffling where possible, select only the columns you
need before a wide operation, and use a sensible number of shuffle partitions.</p>''',
        'intermediate': '''
<p><strong>How a shuffle works.</strong> Each map task sorts its output by target partition and writes one data
file plus an index. Each reduce task fetches its block from every map task's file. Blocks therefore number up to
map tasks times reduce partitions: 8 x 16 = 128 in the lab, and 1,592 with 200 partitions (empty blocks are not
fetched). Many tiny blocks mean many small reads and network requests.</p>
<p><strong>Partial aggregation.</strong> For groupBy with sum, count, min or max, Spark aggregates within each map
task first and shuffles one row per key per task: 8 x 1,000 = 8,000 rows in the lab. Repartitioning by the key
before grouping forces every row through the shuffle (1,000,000), with the same result.</p>
<p><strong>Width matters.</strong> The shuffle carries whole rows. The lab's four-column rows shuffle 104,000,000
uncompressed bytes; the two needed columns, 24,000,000. Catalyst prunes columns automatically when it can, but a
cache, a UDF taking whole rows, or a select("*") before the shuffle prevents it.</p>
<p><strong>Compression.</strong> Shuffle files are compressed by default (<code>spark.shuffle.compress</code>, codec
from <code>spark.io.compression.codec</code>, lz4 by default), so disk and network bytes are lower than the
uncompressed size.</p>''',
        'advanced': '''
<p><strong>Spills.</strong> Execution memory per task is roughly the executor's execution pool divided by the
concurrently running tasks. When a sort or aggregation buffer outgrows it, Spark writes the buffer to disk in
sorted runs and merges them. The Spark UI shows "Spill (memory)" and "Spill (disk)"; the plan's Sort node has a
spill size metric. The lab forces spills with an internal test setting and shows the output is identical (same row
count and order checksum): spills cost time, never correctness.</p>
<p><strong>Fixing spills</strong>: more, smaller shuffle partitions (less data per task); fewer concurrent tasks per
executor (more memory each); more executor memory; or less data (earlier filters, narrower rows, partial
aggregation). Skew causes spills in a few tasks only: fix the skew instead (see the data skew chapter).</p>
<p><strong>Serialisation, by API:</strong></p>
<ul>
<li>DataFrames and SQL use Tungsten's binary row format; shuffling them needs no Java object serialisation, so
<code>spark.serializer</code> matters little.</li>
<li>RDDs of JVM objects use <code>spark.serializer</code>: Java serialisation by default; Kryo is faster and smaller
and is recommended for RDD-heavy jobs.</li>
<li>PySpark RDDs and Python UDFs pickle rows between the JVM and Python workers. The lab's UDF sends all 100,000
rows to Python; the equivalent built-in sends none. Pandas UDFs move data in Arrow batches, which is far cheaper
per row.</li>
</ul>''',
        'architect': '''
<p><strong>Shuffle storage and resilience.</strong> Shuffle files live on executors' local disks. If an executor
is lost, its shuffle output is lost and the map stage is recomputed. With dynamic allocation, an external shuffle
service (YARN, standalone) or shuffle tracking (Kubernetes) keeps shuffle data available when executors are
removed. Local disks should be fast (local SSD) for shuffle-heavy workloads.</p>
<p><strong>Design to shuffle less:</strong></p>
<ul>
<li>Broadcast small dimensions instead of shuffling both sides (next chapter).</li>
<li>Bucket or co-partition tables that are repeatedly joined on the same key, so joins avoid re-shuffling.</li>
<li>Aggregate at the source granularity you need once, and reuse the aggregate.</li>
<li>Let AQE coalesce small shuffle partitions instead of hand-tuning one number for all data sizes.</li>
</ul>
<p><strong>Capacity planning.</strong> Shuffle volume per day is a better predictor of cluster cost than input
volume. Track shuffle read and write bytes per job over time; a sudden rise usually means a code change removed
pruning or partial aggregation.</p>''',
    },
    'diagrams': [
        {
            'id': 'shuffle-mechanics',
            'title': 'Map files, blocks and fetches',
            'caption': 'Each map task writes one file split into one block per reduce partition. Every reduce task '
                       'fetches its block from every map file: up to maps x reduces fetches.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="sm-t sm-d" class="dg">
<title id="sm-t">Shuffle write and read</title>
<desc id="sm-d">Three map tasks each write a file divided into four blocks, one per reduce partition. Four reduce tasks each fetch one block from each of the three files.</desc>
<g class="dg-txt"><text x="20" y="20">map tasks write</text><text x="430" y="20">reduce tasks fetch</text></g>
<g class="dg-box"><rect x="20" y="35" width="200" height="40" rx="4"/><rect x="20" y="95" width="200" height="40" rx="4"/><rect x="20" y="155" width="200" height="40" rx="4"/></g>
<g class="dg-acc"><rect x="30" y="45" width="40" height="20" rx="2"/><rect x="30" y="105" width="40" height="20" rx="2"/><rect x="30" y="165" width="40" height="20" rx="2"/></g>
<g class="dg-warn"><rect x="76" y="45" width="40" height="20" rx="2"/><rect x="76" y="105" width="40" height="20" rx="2"/><rect x="76" y="165" width="40" height="20" rx="2"/></g>
<g class="dg-box"><rect x="122" y="45" width="40" height="20" rx="2"/><rect x="168" y="45" width="40" height="20" rx="2"/><rect x="122" y="105" width="40" height="20" rx="2"/><rect x="168" y="105" width="40" height="20" rx="2"/><rect x="122" y="165" width="40" height="20" rx="2"/><rect x="168" y="165" width="40" height="20" rx="2"/></g>
<rect class="dg-acc" x="430" y="35" width="180" height="32" rx="4"/><text class="dg-txt" x="440" y="56">reduce 1 (3 blocks)</text>
<rect class="dg-warn" x="430" y="80" width="180" height="32" rx="4"/><text class="dg-txt" x="440" y="101">reduce 2 (3 blocks)</text>
<rect class="dg-box" x="430" y="125" width="180" height="32" rx="4"/><text class="dg-txt" x="440" y="146">reduce 3</text>
<rect class="dg-box" x="430" y="170" width="180" height="32" rx="4"/><text class="dg-txt" x="440" y="191">reduce 4</text>
<g class="dg-line"><line x1="70" y1="55" x2="430" y2="51"/><line x1="70" y1="115" x2="430" y2="51"/><line x1="70" y1="175" x2="430" y2="51"/><line x1="116" y1="55" x2="430" y2="96"/><line x1="116" y1="115" x2="430" y2="96"/><line x1="116" y1="175" x2="430" y2="96"/></g>
<text class="dg-mut" x="240" y="215">3 maps x 4 reduces = 12 blocks. The lab: 8 x 16 = 128.</text>
</svg>''',
        },
        {
            'id': 'shuffle-volume',
            'title': 'Same answer, very different shuffles',
            'caption': 'Measured in the lab. Partial aggregation and early projection cut what crosses the network.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="sv-t sv-d" class="dg">
<title id="sv-t">Shuffle records and bytes for equivalent queries</title>
<desc id="sv-d">groupBy with partial aggregation shuffles 8000 records; repartition then groupBy shuffles 1000000. Shuffling all four columns moves 104 million uncompressed bytes; only the two needed columns, 24 million.</desc>
<text class="dg-txt" x="20" y="28">records shuffled</text>
<text class="dg-mut" x="20" y="54">groupBy</text><rect class="dg-acc" x="200" y="42" width="4" height="18" rx="1"/><text class="dg-mut" x="212" y="56">8,000</text>
<text class="dg-mut" x="20" y="80">repartition, groupBy</text><rect class="dg-warn" x="200" y="68" width="400" height="18" rx="2"/><text class="dg-txt" x="210" y="82">1,000,000</text>
<text class="dg-txt" x="20" y="120">bytes shuffled (uncompressed)</text>
<text class="dg-mut" x="20" y="146">two columns</text><rect class="dg-acc" x="200" y="134" width="92" height="18" rx="2"/><text class="dg-mut" x="300" y="148">24 MB</text>
<text class="dg-mut" x="20" y="172">four columns</text><rect class="dg-warn" x="200" y="160" width="400" height="18" rx="2"/><text class="dg-txt" x="210" y="174">104 MB</text>
</svg>''',
        },
        {
            'id': 'spill',
            'title': 'What a spill is',
            'caption': 'A task whose buffer exceeds its memory writes sorted runs to local disk and merges them. In '
                       'the lab the forced-spill run returns exactly the same rows in the same order.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="sp-t sp-d" class="dg">
<title id="sp-t">Spill to disk during a sort</title>
<desc id="sp-d">Rows fill an in-memory sort buffer. When the buffer is full it is sorted and written to disk as a run. At the end, the runs on disk and the final buffer are merged into the sorted output.</desc>
<rect class="dg-box" x="20" y="60" width="120" height="50" rx="4"/><text class="dg-txt" x="80" y="90" text-anchor="middle">input rows</text>
<rect class="dg-acc" x="180" y="60" width="140" height="50" rx="4"/><text class="dg-txt" x="250" y="82" text-anchor="middle">sort buffer</text><text class="dg-mut" x="250" y="100" text-anchor="middle">execution memory</text>
<g class="dg-warn"><rect x="360" y="20" width="110" height="30" rx="3"/><rect x="360" y="60" width="110" height="30" rx="3"/><rect x="360" y="100" width="110" height="30" rx="3"/></g>
<g class="dg-txt"><text x="370" y="40">run 1 on disk</text><text x="370" y="80">run 2 on disk</text><text x="370" y="120">run 3 on disk</text></g>
<rect class="dg-box" x="510" y="60" width="110" height="50" rx="4"/><text class="dg-txt" x="565" y="90" text-anchor="middle">merge</text>
<g class="dg-line"><line x1="140" y1="85" x2="180" y2="85"/><line x1="320" y1="85" x2="360" y2="35"/><line x1="320" y1="85" x2="360" y2="75"/><line x1="320" y1="85" x2="360" y2="115"/><line x1="470" y1="35" x2="510" y2="80"/><line x1="470" y1="75" x2="510" y2="85"/><line x1="470" y1="115" x2="510" y2="90"/></g>
<text class="dg-mut" x="20" y="160">Spill costs disk writes and reads; results are identical.</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Measure shuffle records, bytes and blocks for equivalent queries, force a spill and prove the result '
                'is unchanged, and count rows crossing into Python.',
        'setup': '<p>Python 3.9 or later, <code>pip install pyspark==3.5.0</code>, Java 8, 11 or 17. Local mode; about '
                 'two minutes. The spill is forced with <code>spark.shuffle.spill.numElementsForceSpillThreshold</code>, '
                 'an internal setting meant for tests, never for production.</p>',
        'steps': [
            '<strong>Read <code>shuffle_experiments</code>.</strong> Each query is executed inside the JVM and its '
            'Exchange metrics are read: records, uncompressed bytes and blocks.',
            '<strong>Run it.</strong> <code>python shuffle_lab.py</code>.',
            '<strong>Partial aggregation.</strong> 8,000 versus 1,000,000 records for the same sums.',
            '<strong>Width.</strong> 104,000,000 versus 24,000,000 bytes.',
            '<strong>Blocks.</strong> 128 with 16 partitions; 1,592 with 200.',
            '<strong>Spill.</strong> Same rows and checksum with and without spilling.',
            '<strong>Python.</strong> 0 rows to Python for the built-in, 100,000 for the UDF. Then run the tests.',
        ],
        'code': [
            {'title': 'shuffle_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_shuffle/shuffle_lab.py',
             'output': 'spark_shuffle/shuffle_lab'},
            {'title': 'spark_metrics.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_shuffle/spark_metrics.py'},
            {'title': 'test_shuffle_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_shuffle/test_shuffle_lab.py'},
        ],
        'verify': '''<ul>
<li>Shuffle records: 8,000 (groupBy) versus 1,000,000 (repartition first).</li>
<li>Bytes: 104,000,000 (four columns) versus 24,000,000 (two).</li>
<li>Blocks: 128 and 1,592.</li>
<li>Spill: False then True, same 300,000 rows and checksum.</li>
<li>Rows to Python: 0 and 100,000; same sum.</li>
</ul>''',
        'extend': '''<ul>
<li>Replace sum with collect_list in experiment 1. Does partial aggregation still reduce records? Bytes?</li>
<li>Change the key to 100,000 distinct values. How do partial aggregation savings change, and why?</li>
<li>Set <code>spark.shuffle.compress</code> to false in a new session and compare shuffle bytes in the Spark UI.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-spill-heavy',
            'title': 'Terabytes of spill on a nightly aggregation',
            'industry': 'Advertising',
            'kind': 'Performance',
            'context': 'A nightly job aggregated impressions by campaign and hour.',
            'architecture': 'Spark on YARN, 200 shuffle partitions, large executors with many cores.',
            'volume': 'Illustrative: billions of rows a night.',
            'problem': 'Stages spent most of their time spilling.',
            'symptoms': '<ul><li>Spill (disk) many times the shuffle read size.</li><li>Task durations long and '
                        'even (not skew).</li></ul>',
            'impact': 'SLA misses.',
            'investigation': '<ol><li>Compute shuffle read per task: very large.</li><li>Check concurrent tasks per '
                             'executor.</li></ol>',
            'root_cause': 'Too few shuffle partitions for the data volume, so each task\'s buffer exceeded its share '
                          'of execution memory.',
            'mitigation': 'Raise shuffle partitions.',
            'solution': 'Size partitions to about 100 to 200 MB of shuffle data each, or enable AQE with an advisory '
                        'partition size; review cores per executor.',
            'steps': '<ol><li>Measure shuffle bytes.</li><li>Set partitions or AQE.</li><li>Re-measure spill.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Partition count from shuffle size',
                     'src': '''shuffle_bytes = 1.2e12             # from the Spark UI, illustrative
target = 150e6                       # bytes per partition
spark.conf.set("spark.sql.shuffle.partitions", str(int(shuffle_bytes / target)))'''},
            'alternatives': '<ul><li>More memory per task.</li></ul>',
            'tradeoffs': 'More partitions means more blocks and tasks.',
            'validation': 'Spill near zero; stage time down.',
            'monitoring': 'Spill per stage.',
            'interview': '"Tasks had too much data for their memory share. We sized shuffle partitions from shuffle '
                         'volume and the spill disappeared."',
        },
        {
            'id': 'sc-wide-shuffle',
            'title': 'A join that shuffled 400 columns to use 5',
            'industry': 'Insurance',
            'kind': 'Performance',
            'context': 'A policy table with hundreds of columns was cached, then joined to claims.',
            'architecture': 'Cached wide DataFrame reused in several joins.',
            'volume': 'Illustrative: tens of millions of policies.',
            'problem': 'Shuffle write far larger than the data the join needed.',
            'symptoms': '<ul><li>Shuffle bytes close to the full table size.</li></ul>',
            'impact': 'Slow joins and memory pressure.',
            'investigation': '<ol><li>Check the Exchange data size.</li><li>See the full schema in the cached '
                             'relation.</li></ol>',
            'root_cause': 'Caching the wide table fixed its schema; the join shuffled every column.',
            'mitigation': 'Select columns before the join.',
            'solution': 'Cache only the needed columns, or select before each join.',
            'steps': '<ol><li>Select needed columns.</li><li>Re-cache.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Narrow before shuffling',
                     'src': '''policies_small = policies.select("policy_id", "product", "region", "start_date", "premium")
claims.join(policies_small, "policy_id")'''},
            'alternatives': '<ul><li>Broadcast if the narrow table is small enough.</li></ul>',
            'tradeoffs': 'Separate caches per use.',
            'validation': 'Exchange data size drops proportionally.',
            'monitoring': 'Shuffle bytes per job.',
            'interview': '"The join shuffled every column of a cached wide table. Selecting five columns first cut the '
                         'shuffle to a fraction."',
        },
        {
            'id': 'sc-lost-shuffle',
            'title': 'Stages recomputed after executors were scaled down',
            'industry': 'Media',
            'kind': 'Reliability',
            'context': 'A Kubernetes cluster used dynamic allocation to save cost.',
            'architecture': 'Spark on Kubernetes without shuffle tracking.',
            'volume': 'Illustrative: long multi-stage jobs.',
            'problem': 'Completed map stages re-ran repeatedly.',
            'symptoms': '<ul><li>FetchFailed errors; stages retried; executors removed while idle.</li></ul>',
            'impact': 'Jobs took much longer than before.',
            'investigation': '<ol><li>Correlate executor removals with fetch failures.</li></ol>',
            'root_cause': 'Executors holding shuffle files were removed, losing the files.',
            'mitigation': 'Disable dynamic allocation.',
            'solution': 'Enable shuffle tracking so executors with live shuffle data are kept, or use a remote '
                        'shuffle storage option your platform supports.',
            'steps': '<ol><li>Set shuffle tracking.</li><li>Tune idle timeouts.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'Dynamic allocation on Kubernetes (spark-defaults.conf)',
                     'src': '''spark.dynamicAllocation.enabled true
spark.dynamicAllocation.shuffleTracking.enabled true
spark.dynamicAllocation.executorIdleTimeout 120s'''},
            'alternatives': '<ul><li>Fixed executor counts for critical jobs.</li></ul>',
            'tradeoffs': 'Executors held longer; less cost saving.',
            'validation': 'No FetchFailed errors.',
            'monitoring': 'Stage retries.',
            'interview': '"Scaling down removed executors holding shuffle files. Shuffle tracking kept them until no '
                         'longer needed."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['shuffle'], 'format': 'Conceptual',
         'q': 'Why is a shuffle expensive?',
         'hint': 'Four costs.',
         'solution': 'Rows are serialised, written to local disk, sent over the network and read and deserialised '
                     'again, and the next stage cannot start until map output is complete.',
         'why': 'Disk, network and CPU together.', 'alternatives': 'Broadcast joins avoid one side\'s shuffle.',
         'mistakes': 'Thinking shuffles are memory-only.', 'interview': 'Serialise, write, transfer, read.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['spill'], 'format': 'Multiple choice',
         'q': 'A spill changes:', 'options': ['The result', 'Where intermediate data is held and how long it takes',
                                             'The number of output rows', 'The schema'], 'answer': 1,
         'hint': 'Lab experiment 4.', 'solution': 'Only performance; results are identical.',
         'why': 'Spills are an implementation detail.', 'alternatives': 'None.',
         'mistakes': 'Treating spills as errors.', 'interview': 'Spills cost time, not correctness.',
         'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['partial-agg'], 'format': 'Conceptual',
         'q': 'Why does groupBy("k").sum shuffle far fewer rows than there are input rows?',
         'hint': 'Map-side combine.',
         'solution': 'Each map task aggregates its own rows first and shuffles one row per key: 8 tasks x 1,000 keys = '
                     '8,000 in the lab.',
         'why': 'Partial aggregation.', 'alternatives': 'collect_list cannot reduce data size much.',
         'mistakes': 'Repartitioning by key before aggregating.', 'interview': 'Partial then final aggregation.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['width'], 'format': 'Conceptual',
         'q': 'How does selecting fewer columns before a join help?',
         'hint': 'Shuffle carries whole rows.',
         'solution': 'Fewer bytes are serialised, written and transferred: 24 MB instead of 104 MB in the lab.',
         'why': 'Shuffle cost scales with bytes.', 'alternatives': 'Catalyst prunes automatically when it can.',
         'mistakes': 'Caching wide rows before joins.', 'interview': 'Narrow before shuffling.',
         'related': ['#diagrams']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['blocks'], 'format': 'Scenario',
         'q': '2,000 map tasks shuffle into 2,000 partitions. How many blocks, and why might that hurt?',
         'hint': 'Maps x reduces.',
         'solution': 'Up to 4,000,000 blocks. Each is tiny, so reads become many small random disk reads and '
                     'network requests, and per-block overheads dominate.',
         'why': 'Block count grows multiplicatively.', 'alternatives': 'AQE coalescing; fewer, larger partitions.',
         'mistakes': 'Raising partitions without considering map count.', 'interview': 'Blocks = maps x reduces.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['spill'], 'format': 'Debugging',
         'q': 'A stage spills heavily, with even task durations. What do you try first?',
         'hint': 'Data per task.',
         'solution': 'Increase the number of shuffle partitions (or enable AQE with a target size) so each task '
                     'processes less data; then consider fewer cores per executor or more memory.',
         'why': 'Even spill means every task has too much data for its memory share.',
         'alternatives': 'Reduce data with filters or projection.', 'mistakes': 'Only adding memory.',
         'interview': 'Even spill: more partitions. Uneven: fix skew.', 'related': ['#scenarios']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['serialisation'], 'format': 'Technology selection',
         'q': 'Does setting spark.serializer to Kryo speed up DataFrame shuffles?',
         'hint': 'Tungsten rows.',
         'solution': 'Little, because DataFrame shuffles use Tungsten\'s binary row format. Kryo helps RDD code that '
                     'shuffles or caches JVM objects.',
         'why': 'Different paths serialise differently.', 'alternatives': 'Move RDD code to DataFrames.',
         'mistakes': 'Expecting Kryo to fix DataFrame jobs.', 'interview': 'Kryo for RDDs; DataFrames use binary '
                                                                           'rows.',
         'related': ['#concepts']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['python'], 'format': 'Debugging',
         'q': 'A PySpark job is slow in a stage that has BatchEvalPython. What is happening?',
         'hint': 'Rows to Python.',
         'solution': 'Every row is pickled, sent to a Python worker, processed one at a time and sent back. Replace '
                     'the UDF with built-ins or a pandas UDF.',
         'why': 'Row-at-a-time serialisation across processes.', 'alternatives': 'Scala UDF.',
         'mistakes': 'Adding executors to speed up Python UDFs only.', 'interview': 'UDF rows cross the JVM boundary.',
         'related': ['advanced-spark-pyspark/catalyst-tungsten-plans']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['sizing'], 'format': 'Architecture design',
         'q': 'How do you choose spark.sql.shuffle.partitions for a job shuffling 600 GB?',
         'hint': 'Target bytes per partition.',
         'solution': 'Aim for roughly 100 to 200 MB of shuffle data per partition: 3,000 to 6,000 partitions; check '
                     'it is a multiple of total cores for even waves; or enable AQE with an advisory size and a '
                     'generous initial number.',
         'why': 'Balances memory per task against block overhead.', 'alternatives': 'AQE only.',
         'mistakes': 'Keeping 200 for all jobs.', 'interview': 'Partitions from shuffle bytes.',
         'related': ['advanced-spark-pyspark/aqe-partition-sizing']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['resilience'], 'format': 'Debugging',
         'q': 'You see FetchFailed errors and map stages re-running. Causes?',
         'hint': 'Where do shuffle files live?',
         'solution': 'Shuffle files were lost: executors died (often out of memory), nodes were pre-empted, or '
                     'dynamic allocation removed executors without an external shuffle service or shuffle tracking.',
         'why': 'Reducers cannot fetch missing map output.', 'alternatives': 'Decommissioning with shuffle '
                                                                            'migration where supported.',
         'mistakes': 'Only increasing retries.', 'interview': 'FetchFailed means lost shuffle output.',
         'related': ['#scenarios']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['avoid'], 'format': 'Architecture design',
         'q': 'Two large tables are joined on customer_id by many jobs. How can you avoid shuffling both every time?',
         'hint': 'Pre-partition.',
         'solution': 'Bucket both tables by customer_id into the same number of buckets (or use a table format\'s '
                     'equivalent), so joins can read matching buckets without an exchange.',
         'why': 'The layout already satisfies the join distribution.', 'alternatives': 'Broadcast if one side '
                                                                                      'becomes small.',
         'mistakes': 'Mismatched bucket counts.', 'interview': 'Bucketing removes repeated shuffles.',
         'related': ['advanced-sql-data-modelling/indexing-partitioning-bucketing']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['metrics'], 'format': 'Conceptual',
         'q': 'Which Spark UI metrics tell you a stage is shuffle-bound?',
         'hint': 'Read and write columns.',
         'solution': 'Shuffle read size and records, fetch wait time, shuffle write size and time, and spill '
                     '(memory and disk), compared with input size and task time.',
         'why': 'They show where time goes.', 'alternatives': 'Plan metrics on Exchange nodes.',
         'mistakes': 'Looking only at input size.', 'interview': 'Shuffle read, fetch wait, spill.',
         'related': ['advanced-spark-pyspark/spark-ui-diagnosis']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['capacity'], 'format': 'Architecture design',
         'q': 'Why is shuffle volume a better capacity metric than input volume?',
         'hint': 'Where cost comes from.',
         'solution': 'Input is often read once and filtered; shuffles move intermediate data through disk and '
                     'network and drive spill, executor memory and local disk needs. Tracking shuffle bytes per job '
                     'reveals regressions and predicts cluster size better.',
         'why': 'Cost follows data movement.', 'alternatives': 'Track both.',
         'mistakes': 'Sizing clusters from input size alone.', 'interview': 'Track shuffle bytes per job.',
         'related': ['advanced-spark-pyspark/cluster-sizing-100gb-10tb']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['disks'], 'format': 'Technology selection',
         'q': 'What local storage would you choose for shuffle-heavy Spark clusters?',
         'hint': 'Random I/O.',
         'solution': 'Fast local SSD or NVMe for spark.local.dir, sized for peak shuffle and spill per node; avoid '
                     'network-attached volumes with low throughput for shuffle.',
         'why': 'Shuffle and spill are local disk workloads.', 'alternatives': 'Remote shuffle services on some '
                                                                              'platforms.',
         'mistakes': 'Small root disks filling during shuffles.', 'interview': 'Local SSD for shuffle.',
         'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['review'], 'format': 'Open-ended',
         'q': 'Describe your process for reducing a job\'s shuffle cost.',
         'hint': 'Measure, then remove, shrink, size.',
         'solution': 'Measure shuffle bytes per stage; remove unnecessary shuffles (broadcast, reuse aggregates, '
                     'bucketing); shrink the remaining ones (filter early, narrow rows, partial aggregation); size '
                     'partitions (AQE or calculated); fix skew; re-measure.',
         'why': 'Order of impact.', 'alternatives': 'Change the data model to avoid the join.',
         'mistakes': 'Tuning partition counts before removing shuffles.', 'interview': 'Remove, shrink, size, '
                                                                                       'measure.',
         'related': ['advanced-spark-pyspark/benchmarking-cost-optimisation']},
    ],
    'mistakes': [
        {'title': 'Repartitioning by key before aggregating', 'why': 'Shuffles every row.', 'detect': 'Shuffle '
                                                                                                    'records = input rows.',
         'instead': 'Let groupBy do partial aggregation.', 'caveat': 'Useful when the result must be partitioned.'},
        {'title': 'Shuffling wide rows', 'why': 'Bytes scale with width.', 'detect': 'Large Exchange data size.',
         'instead': 'Select needed columns first.', 'caveat': 'None.'},
        {'title': 'Ignoring spill', 'why': 'Hidden disk I/O.', 'detect': 'Spill columns in the UI.',
         'instead': 'Smaller partitions or more memory per task.', 'caveat': 'Small spills may be acceptable.'},
        {'title': 'Excessive partitions', 'why': 'Block and task overhead.', 'detect': 'Tiny tasks, huge block '
                                                                                     'counts.',
         'instead': 'AQE coalescing or calculated counts.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Match the shuffle problem to its fix.',
        'rows': [
            ('Shuffle records near input rows', 'Aggregate before shuffling', 'Partial aggregation.'),
            ('Large bytes per row', 'Project early', 'Narrow rows.'),
            ('Even spill across tasks', 'More partitions or memory per task', 'Less data per task.'),
            ('Spill in a few tasks', 'Fix skew', 'Uneven keys.'),
            ('Repeated joins on one key', 'Bucketing', 'No repeated exchange.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'groupBy("k").sum shuffled how many records in the lab?', 'options': ['1,000', '8,000', '128',
                                                                                       '1,000,000'],
             'answer': 1, 'explain': '8 tasks x 1,000 keys.', 'topic': 'Partial aggregation'},
            {'q': 'Blocks with 8 map tasks and 16 partitions:', 'options': ['16', '24', '128', '1,000'], 'answer': 2,
             'explain': '8 x 16.', 'topic': 'Blocks'},
            {'q': 'The forced-spill run produced:', 'options': ['Different rows', 'The same rows and order',
                                                                'An error', 'Fewer rows'],
             'answer': 1, 'explain': 'Same checksum.', 'topic': 'Spill'},
            {'q': 'Rows sent to Python by the built-in expression:', 'options': ['0', '100', '100,000', 'All'],
             'answer': 0, 'explain': 'Built-ins run in the JVM.', 'topic': 'Serialisation'},
            {'q': 'Kryo mainly helps:', 'options': ['DataFrame shuffles', 'RDDs of JVM objects', 'Python UDFs',
                                                    'Parquet reads'], 'answer': 1,
             'explain': 'DataFrames use binary rows.', 'topic': 'Serialisation'},
            {'q': 'FetchFailed usually means:', 'options': ['Bad SQL', 'Lost shuffle files', 'Too few columns',
                                                            'Slow driver'],
             'answer': 1, 'explain': 'Map output missing.', 'topic': 'Resilience'},
        ],
        'assignment': '<p>Pick a shuffle-heavy job. Record shuffle records, bytes and spill per stage; apply at least '
                      'two of: removing a shuffle, narrowing rows, partial aggregation, partition sizing; re-measure '
                      'and explain each change in shuffle metrics.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: baseline 2, changes 4, measurements 2, explanation 2. '
                   'Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Shuffle: serialise, write, transfer, read.', 'Blocks = maps x reduces.', 'Partial aggregation '
                  'shuffles per key per task.', 'Narrow rows before shuffling.', 'Spills cost time, not '
                  'correctness.', 'Kryo for RDDs; DataFrames use binary rows; Python UDFs pickle rows.'],
        'terms': [('Shuffle', 'Redistribution of rows by key.'), ('Spill', 'Writing in-memory buffers to disk.'),
                  ('Partial aggregation', 'Map-side combine before shuffle.'), ('FetchFailed', 'Reducer could not '
                  'get map output.'), ('External shuffle service', 'Serves shuffle files independently of '
                  'executors.')],
        'configs': [('spark.sql.shuffle.partitions', '200 (default)', 'Reduce partitions'),
                    ('spark.shuffle.compress', 'true (default)', 'Compress shuffle files'),
                    ('spark.io.compression.codec', 'lz4 (default)', 'Codec'),
                    ('spark.serializer', 'JavaSerializer (default); Kryo recommended for RDDs', 'RDD serialisation'),
                    ('spark.dynamicAllocation.shuffleTracking.enabled', 'false (default)', 'Kubernetes dynamic '
                                                                                          'allocation')],
        'practices': ['Measure shuffle bytes per stage.', 'Remove before tuning.', 'Local SSD for shuffle.',
                      'Watch spill columns.'],
        'talking': ['Shuffle cost follows bytes and blocks.', 'Even spill: partitions; uneven: skew.', 'Built-ins '
                    'keep data in the JVM.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: RDD Programming Guide, Shuffle operations',
         'url': 'https://spark.apache.org/docs/3.5.0/rdd-programming-guide.html#shuffle-operations',
         'version': 'Spark 3.5.0', 'note': 'How shuffles work and their costs.'},
        {'title': 'Apache Spark 3.5: Tuning Spark (data serialization, memory)',
         'url': 'https://spark.apache.org/docs/3.5.0/tuning.html', 'version': 'Spark 3.5.0',
         'note': 'Kryo and memory tuning.'},
        {'title': 'Apache Spark 3.5: Configuration (shuffle behaviour)',
         'url': 'https://spark.apache.org/docs/3.5.0/configuration.html#shuffle-behavior', 'version': 'Spark 3.5.0',
         'note': 'Compression, service and tracking settings.'},
        {'title': 'Apache Spark 3.5: Job Scheduling (dynamic resource allocation)',
         'url': 'https://spark.apache.org/docs/3.5.0/job-scheduling.html', 'version': 'Spark 3.5.0',
         'note': 'External shuffle service and shuffle tracking.'},
    ],
}
