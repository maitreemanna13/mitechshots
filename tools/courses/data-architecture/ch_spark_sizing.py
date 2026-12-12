"""Chapter: Cluster sizing from 100 GB to 10 TB (Module 2, Advanced Apache Spark and PySpark).

Written from the Apache Spark 3.5 documentation and general practice; explanations, code, examples and diagrams
are original. Lab code: tools/course_code/spark_sizing, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'cluster-sizing-100gb-10tb',
    'title': 'Cluster Sizing from 100 GB to 10 TB',
    'description': 'Size Spark clusters from measured work, not guesses: core-hours, SLA, executor shape, node fit, '
                   'partitions and memory per task, with a tested calculator.',
    'level': 'E',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Spark 3.5 defaults for memory overhead and unified memory. Calculator tested with Python '
                '3.10; it does not need Spark.',
    'lab_minutes': 40,
    'prerequisites': [
        'Memory management (previous chapter) and AQE partition sizing.',
    ],
    'objectives': [
        'Turn a measured processing rate and an SLA into cores, executors and nodes.',
        'Choose an executor shape that fits the node and gives tasks enough memory.',
        'Derive scan tasks and shuffle partitions from data volume.',
        'Show how sizing changes with volume, rate and SLA.',
        'Explain why sizing must be validated by measurement.',
    ],
    'why': '<p>Cluster sizes are often copied from another job or chosen by habit, then adjusted after failures. '
           'Sizing can instead start from three facts: how much data a run processes, how fast this job processes '
           'it per core (measured), and when it must finish. From those, cores, executors, nodes and partitions '
           'follow by arithmetic.</p>'
           '<p>The calculator in this chapter makes every step visible. Its throughput figure is a placeholder you '
           'replace with your own measurement; the point is the method, which shows for example that badly shaped '
           'executors can almost double the node-hours for the same work.</p>',
    'roles': ['Lead Data Engineer', 'Data Platform Engineer', 'Data Architect'],
    'outcomes': [
        'A sizing calculator with tests.',
        'Sizing tables for 100 GB, 1 TB and 10 TB under four assumptions.',
        'A validation plan for any sizing estimate.',
    ],
    'concepts': {
        'simple': '''
<p>Sizing answers: how many cores, in what executor shape, on how many nodes, with how many partitions?</p>
<ol>
<li><strong>Work</strong> = input size / measured rate. If a job processes 10 MB of input per core per second, 1 TB
(1,048,576 MB) needs about 104,858 core-seconds, about 29.1 core-hours.</li>
<li><strong>Cores</strong> = work / time available. Plan to finish in part of the SLA (the lab uses 70%) to allow for
retries, skew and busy clusters.</li>
<li><strong>Executors</strong> = cores / cores per executor. <strong>Nodes</strong> = executors / executors that fit
on one node.</li>
<li><strong>Partitions</strong>: scan tasks from input size and split size (128 MB); shuffle partitions from shuffle
bytes and a target size (the lab uses 200 MB).</li>
</ol>''',
        'intermediate': '''
<p><strong>From the lab</strong> (placeholder rate 10 MB per core-second, 60-minute SLA, 5-core executors with 18 GB
heap, 16-core 128 GB nodes):</p>
<ul>
<li>100 GB: 2.8 core-hours, 5 cores, 1 executor, 1 node.</li>
<li>1 TB: 29.1 core-hours, 45 cores, 9 executors, 3 nodes, 8,192 scan tasks, 2,622 shuffle partitions.</li>
<li>10 TB: 291.3 core-hours, 420 cores, 84 executors, 28 nodes, 81,920 scan tasks, 26,215 shuffle partitions,
19.4 node-hours.</li>
</ul>
<p><strong>Sensitivity:</strong> if the measured rate is half, cores and nodes double (10 TB: 835 cores, 56 nodes).
With a 4-hour SLA, 10 TB needs 105 cores on 7 nodes, and the node-hours stay at 19.4: a longer window lowers the
peak size, not the total work.</p>
<p><strong>Node fit:</strong> with 15 usable cores per node, 5-core executors fit three per node. 8-core executors
fit only one, leaving 7 cores idle: 10 TB then needs 53 nodes and 36.4 node-hours, and each task gets 1,359 MB of
execution memory instead of 2,175 MB.</p>''',
        'advanced': '''
<p><strong>Where the rate comes from.</strong> Run the job, or a representative sample of it, on a known cluster and
divide input megabytes by total executor core-seconds (from the event log or Spark UI). Measure several runs and
data sizes: the rate changes with joins, skew, file layout and how much of the work is shuffle. A rate measured on
10 GB may not hold at 10 TB if the job then spills or skews.</p>
<p><strong>Executor shape.</strong> Common starting points are 4 to 5 cores per executor, with heap chosen so each
task's share of execution memory suits the job (more for wide joins and aggregations, less for simple scans). Check
that cores and memory fit the node together: the limit is the smaller of usable cores divided by executor cores, and
usable memory divided by the container size (heap plus overhead).</p>
<p><strong>Partitions.</strong> Scan tasks follow from file sizes and split settings. Shuffle partitions should give
each reduce task a manageable amount of data; with AQE, set the initial number high and let coalescing reduce it.
The calculator also keeps at least one shuffle partition per core.</p>
<p><strong>Waves.</strong> Tasks divided by cores gives the number of waves. Many waves of short tasks waste time on
scheduling; one wave of very large tasks makes stragglers expensive. Tens to a few hundred waves at these volumes
are normal for scans.</p>''',
        'architect': '''
<p><strong>Sizing is a hypothesis.</strong> The calculator turns assumptions into a starting cluster. Then measure:
total core-seconds, spill, GC time, skew (busiest versus median task), shuffle bytes and idle executors. Adjust the
rate and shape, and repeat. Re-measure when data grows by a large factor, when the job changes, or when the platform
changes.</p>
<p><strong>Fixed versus elastic.</strong> On autoscaling platforms, set the minimum for steady load and the maximum
from the sizing for the worst expected volume. Dynamic allocation releases idle executors, which suits jobs with
uneven stages.</p>
<p><strong>Cost.</strong> Node-hours are the cost driver. Shape mistakes that strand cores or memory raise node-hours
without making the job faster. A longer SLA lowers the cluster's peak size but not the work; it can allow cheaper
capacity such as spot or pre-emptible nodes, where the job tolerates lost executors.</p>
<p><strong>What sizing cannot fix:</strong> skew (one task still runs long), small files (per-file costs), poor
pruning (reading too much). Fix these first: they change the rate you measure.</p>''',
    },
    'diagrams': [
        {
            'id': 'sizing-chain',
            'title': 'From volume to nodes',
            'caption': 'Each step is arithmetic on measured or chosen inputs.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="sc-t sc-d" class="dg">
<title id="sc-t">Sizing chain</title>
<desc id="sc-d">Input size divided by the measured rate gives core-seconds. Divided by the planned time gives cores. Divided by cores per executor gives executors. Divided by executors per node gives nodes.</desc>
<g class="dg-box"><rect x="10" y="50" width="110" height="50" rx="4"/><rect x="140" y="50" width="110" height="50" rx="4"/><rect x="270" y="50" width="110" height="50" rx="4"/><rect x="400" y="50" width="110" height="50" rx="4"/></g>
<rect class="dg-acc" x="530" y="50" width="100" height="50" rx="4"/>
<g class="dg-txt"><text x="20" y="72">input MB</text><text x="150" y="72">core-seconds</text><text x="280" y="72">cores</text><text x="410" y="72">executors</text><text x="540" y="80">nodes</text></g>
<g class="dg-mut"><text x="20" y="90">per run</text><text x="150" y="90">/ rate (measured)</text><text x="280" y="90">/ SLA x headroom</text><text x="410" y="90">/ cores each</text></g>
<g class="dg-line"><line x1="120" y1="75" x2="140" y2="75"/><line x1="250" y1="75" x2="270" y2="75"/><line x1="380" y1="75" x2="400" y2="75"/><line x1="510" y1="75" x2="530" y2="75"/></g>
<text class="dg-mut" x="10" y="140">nodes = executors / min(usable cores / executor cores, usable memory / container)</text>
</svg>''',
        },
        {
            'id': 'sizing-10tb',
            'title': '10 TB under four assumptions',
            'caption': 'From the calculator. Node-hours change with rate and executor shape, not with the SLA.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="st-t st-d" class="dg">
<title id="st-t">Nodes and node-hours for 10 TB</title>
<desc id="st-d">Baseline: 28 nodes, 19.4 node-hours. Half rate: 56 nodes, 39.1 node-hours. Four-hour SLA: 7 nodes, 19.4 node-hours. 8-core executors: 53 nodes, 36.4 node-hours.</desc>
<g class="dg-mut"><text x="20" y="42">baseline</text><text x="20" y="82">half the rate</text><text x="20" y="122">4-hour SLA</text><text x="20" y="162">8-core executors</text></g>
<g class="dg-acc"><rect x="170" y="28" width="98" height="20" rx="3"/><rect x="170" y="108" width="98" height="20" rx="3"/></g>
<g class="dg-warn"><rect x="170" y="68" width="197" height="20" rx="3"/><rect x="170" y="148" width="183" height="20" rx="3"/></g>
<g class="dg-txt"><text x="276" y="43">19.4 node-h, 28 nodes</text><text x="375" y="83">39.1 node-h, 56 nodes</text><text x="276" y="123">19.4 node-h, 7 nodes</text><text x="361" y="163">36.4 node-h, 53 nodes</text></g>
</svg>''',
        },
        {
            'id': 'node-fit',
            'title': 'Executor shape and node fit',
            'caption': 'A 16-core node with 1 core reserved: three 5-core executors use 15 cores; one 8-core executor '
                       'strands 7.',
            'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="nf-t nf-d" class="dg">
<title id="nf-t">Executors per node</title>
<desc id="nf-d">Three executors of 5 cores fill 15 usable cores. One executor of 8 cores leaves 7 cores idle because a second does not fit.</desc>
<text class="dg-txt" x="20" y="24">5-core executors</text>
<g class="dg-acc"><rect x="20" y="34" width="150" height="30" rx="3"/><rect x="175" y="34" width="150" height="30" rx="3"/><rect x="330" y="34" width="150" height="30" rx="3"/></g>
<rect class="dg-box" x="485" y="34" width="30" height="30" rx="3"/>
<g class="dg-txt"><text x="30" y="54">5 cores</text><text x="185" y="54">5 cores</text><text x="340" y="54">5 cores</text></g><text class="dg-mut" x="490" y="54">OS</text>
<text class="dg-txt" x="20" y="94">8-core executors</text>
<rect class="dg-acc" x="20" y="104" width="240" height="30" rx="3"/><rect class="dg-warn" x="265" y="104" width="215" height="30" rx="3"/>
<rect class="dg-box" x="485" y="104" width="30" height="30" rx="3"/>
<text class="dg-txt" x="30" y="124">8 cores</text><text class="dg-txt" x="275" y="124">7 cores idle</text><text class="dg-mut" x="490" y="124">OS</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Use a tested calculator to size 100 GB, 1 TB and 10 TB jobs, and see how the result changes with the '
                'measured rate, the SLA and the executor shape.',
        'setup': '<p>Python 3.9 or later. No Spark or Java needed.</p>',
        'steps': [
            '<strong>Read <code>size</code>.</strong> Follow each line: core-seconds, cores, executors, node fit, '
            'scan tasks, shuffle partitions, node-hours.',
            '<strong>Work out</strong> the 1 TB row by hand before running.',
            '<strong>Run it.</strong> <code>python sizing.py</code>.',
            '<strong>Compare tables 1 and 2</strong> (rate halves) and <strong>1 and 3</strong> (longer SLA).',
            '<strong>Table 4:</strong> explain the node count from node fit. Then run the tests.',
        ],
        'code': [
            {'title': 'sizing.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_sizing/sizing.py',
             'output': 'spark_sizing/sizing'},
            {'title': 'test_sizing.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_sizing/test_sizing.py'},
        ],
        'verify': '''<ul>
<li>1 TB baseline: 29.1 core-hours, 45 cores, 9 executors, 3 nodes.</li>
<li>10 TB: 28 nodes at the baseline; 56 at half the rate; 7 with a 4-hour SLA; 53 with 8-core executors.</li>
<li>Node-hours for 10 TB: 19.4 for both the 1-hour and 4-hour SLA.</li>
<li>Per-task memory: 2,175 MB with 5 cores, 1,359 MB with 8 cores, same heap.</li>
</ul>''',
        'extend': '''<ul>
<li>Find the executor heap at which memory, not cores, limits executors per node on the default node.</li>
<li>Add a cost per node-hour parameter and compare shapes by cost.</li>
<li>Measure a rate on one of the earlier Spark labs from its event log and plug it in.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-copied-cluster',
            'title': 'A cluster size copied from another team',
            'industry': 'Retail',
            'kind': 'Cost review',
            'context': 'A new 200 GB nightly job used the same 40-node cluster as a 5 TB job.',
            'architecture': 'Separate job clusters per pipeline.',
            'volume': 'Illustrative: 200 GB per night.',
            'problem': 'Cost far above the job\'s needs; most executors idle.',
            'symptoms': '<ul><li>Low executor utilisation in the Spark UI.</li></ul>',
            'impact': 'Avoidable spend.',
            'investigation': '<ol><li>Measure core-seconds from the event log.</li><li>Compute the rate.</li></ol>',
            'root_cause': 'Sizing by analogy instead of by work.',
            'mitigation': 'Dynamic allocation.',
            'solution': 'Size from measured core-seconds and the SLA; re-check quarterly.',
            'steps': '<ol><li>Measure.</li><li>Size.</li><li>Validate a run.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Size from the measured rate',
                     'src': '''from sizing import Job, size
measured_rate = 12.5     # MB per core-second, from three recent runs' event logs
print(size(Job(input_gb=200, rate_mb_per_core_s=measured_rate, sla_minutes=90)))'''},
            'alternatives': '<ul><li>Autoscaling with a low minimum.</li></ul>',
            'tradeoffs': 'Less headroom for growth.',
            'validation': 'SLA met with high utilisation.',
            'monitoring': 'Core-seconds and utilisation per run.',
            'interview': '"We sized from measured core-seconds rather than copying another job\'s cluster."',
        },
        {
            'id': 'sc-growth',
            'title': 'Ten times the data after an acquisition',
            'industry': 'Banking',
            'kind': 'Capacity planning',
            'context': 'A pipeline processing 1 TB per day would process 10 TB after a merger.',
            'architecture': 'Fixed-size cluster.',
            'volume': 'Illustrative: 1 TB growing to 10 TB.',
            'problem': 'Estimate capacity before the data arrives.',
            'symptoms': '<ul><li>None yet.</li></ul>',
            'impact': 'Risk of missed SLAs at cut-over.',
            'investigation': '<ol><li>Measure the rate at 1 TB.</li><li>Test at a larger sample to check the rate '
                             'holds.</li></ol>',
            'root_cause': 'Not applicable.',
            'mitigation': 'Not applicable.',
            'solution': 'Size with the calculator; validate on a synthetic or replayed larger dataset; fix skew and '
                        'file layout first, since they change the rate at scale.',
            'steps': '<ol><li>Measure.</li><li>Scale test.</li><li>Size with headroom.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Compare rates at two sizes',
                     'src': '''rate_1tb = mb_read_1tb / core_seconds_1tb
rate_3tb = mb_read_3tb / core_seconds_3tb
print(f"rate change at 3x data: {rate_3tb / rate_1tb:.2f}")'''},
            'alternatives': '<ul><li>Elastic capacity.</li></ul>',
            'tradeoffs': 'Testing costs.',
            'validation': 'Scale test meets SLA.',
            'monitoring': 'Rate per run as volume grows.',
            'interview': '"We measured the rate at two sizes to check it held, then sized from it."',
        },
        {
            'id': 'sc-shape',
            'title': 'Big executors, idle cores',
            'industry': 'Media',
            'kind': 'Cost review',
            'context': 'Executors were set to 12 cores on 16-core nodes.',
            'architecture': 'Static allocation.',
            'volume': 'Illustrative.',
            'problem': 'Node-hours high for the work done.',
            'symptoms': '<ul><li>Only one executor per node.</li></ul>',
            'impact': 'A fifth of each node\'s usable cores unused (3 of 15).',
            'investigation': '<ol><li>Executors per node versus usable cores.</li></ol>',
            'root_cause': 'Executor shape did not divide the node.',
            'mitigation': 'None.',
            'solution': 'Choose a shape that divides usable cores and memory: 5 cores for 15 usable, with memory per '
                        'executor fitting three containers.',
            'steps': '<ol><li>Recalculate.</li><li>Compare node-hours.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Compare shapes',
                     'src': '''for cores in (3, 5, 12):
    r = size(Job(2048), executor=Executor(cores=cores, heap_gb=6 * cores // 2))
    print(cores, r["executors_per_node"], r["nodes"], round(r["node_hours"], 1))'''},
            'alternatives': '<ul><li>Different node types.</li></ul>',
            'tradeoffs': 'More executors, more JVMs.',
            'validation': 'Node-hours drop.',
            'monitoring': 'Executors per node.',
            'interview': '"Shape must fit the node; stranded cores are paid for and unused."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['method'], 'format': 'Conceptual',
         'q': 'What three inputs does sizing start from?',
         'hint': 'Volume, rate, time.',
         'solution': 'Data volume per run, a measured processing rate per core, and the SLA.',
         'why': 'Work divided by time gives cores.', 'alternatives': 'Analogy with other jobs.',
         'mistakes': 'Guessing the rate.', 'interview': 'Volume, measured rate, SLA.', 'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['nodes'], 'format': 'Multiple choice',
         'q': '5-core executors on 16-core nodes with 1 core reserved: executors per node?',
         'options': ['2', '3', '4', '16'], 'answer': 1, 'hint': '15 / 5.', 'solution': '3.',
         'why': 'Usable cores.', 'alternatives': 'Memory may limit further.', 'mistakes': 'Using all 16.',
         'interview': '15 // 5 = 3.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['partitions'], 'format': 'Conceptual',
         'q': 'How many scan tasks does 1 TB of input need with 128 MB splits?',
         'hint': 'Divide.',
         'solution': '1,048,576 MB / 128 MB = 8,192.',
         'why': 'Split size sets scan tasks.', 'alternatives': 'File sizes may change it.',
         'mistakes': 'Forgetting file packing.', 'interview': '8,192.', 'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['sla'], 'format': 'Conceptual',
         'q': 'Why plan to finish in 70% of the SLA?',
         'hint': 'Variability.',
         'solution': 'To absorb retries, skew, input growth and shared-cluster contention.',
         'why': 'SLAs are about reliability.', 'alternatives': 'Larger headroom for critical jobs.',
         'mistakes': 'Sizing to exactly the SLA.', 'interview': 'Headroom for the unexpected.',
         'related': ['#concepts']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['rate'], 'format': 'Scenario',
         'q': 'How do you measure the processing rate of a job?',
         'hint': 'Event logs.',
         'solution': 'Input megabytes divided by total executor core-seconds (task run time summed), from the event '
                     'log or Spark UI, over several runs.',
         'why': 'The rate drives everything.', 'alternatives': 'Sample runs.',
         'mistakes': 'Wall-clock time times cluster size, which includes idle time.',
         'interview': 'MB per core-second from task metrics.',
         'related': ['advanced-spark-pyspark/benchmarking-cost-optimisation']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['sla'], 'format': 'Conceptual',
         'q': 'Does a longer SLA reduce cost?',
         'hint': 'Work versus peak.',
         'solution': 'Not the work: core-hours and fully used node-hours stay the same. It reduces peak cluster size, '
                     'which can allow cheaper or shared capacity.',
         'why': 'Cost follows work.', 'alternatives': 'Spot capacity.', 'mistakes': 'Expecting savings from '
                                                                                   'stretching alone.',
         'interview': 'Same work, smaller peak.', 'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['shape'], 'format': 'Debugging',
         'q': 'Why did 8-core executors need 53 nodes instead of 28 for the same work?',
         'hint': 'Node fit.',
         'solution': 'Only one 8-core executor fits in 15 usable cores, so 7 cores per node are idle and more nodes '
                     'are needed.',
         'why': 'Stranded capacity.', 'alternatives': '7- or 5-core executors.',
         'mistakes': 'Choosing shapes without the node.', 'interview': 'Shape must divide the node.',
         'related': ['#diagrams']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['shuffle'], 'format': 'Configuration',
         'q': 'How do you set shuffle partitions for 5 TB of shuffle data?',
         'hint': 'Bytes per partition.',
         'solution': 'Divide shuffle bytes by a target (for example 200 MB): about 26,000. With AQE, use that as the '
                     'initial number and an advisory size so coalescing adjusts per stage.',
         'why': 'Manageable tasks.', 'alternatives': 'Fixed counts.', 'mistakes': 'The default of 200.',
         'interview': 'Shuffle bytes / target size.', 'related': ['advanced-spark-pyspark/aqe-partition-sizing']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['memory'], 'format': 'Architecture design',
         'q': 'How does executor shape affect memory per task?',
         'hint': 'Shared pool.',
         'solution': 'Execution memory is shared by the tasks running on an executor, so more cores on the same heap '
                     'means less per task (2,175 MB with 5 cores, 1,359 MB with 8 on 18 GB).',
         'why': 'Spill and OOM risk.', 'alternatives': 'More heap per core.', 'mistakes': 'Adding cores only.',
         'interview': 'Memory per task = unified / cores.',
         'related': ['advanced-spark-pyspark/memory-management-oom']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['scale'], 'format': 'Scenario',
         'q': 'Why might a rate measured at 100 GB not hold at 10 TB?',
         'hint': 'Non-linear effects.',
         'solution': 'At scale, shuffles may spill, skewed keys grow, broadcasts may no longer fit, file listing and '
                     'metadata grow, and joins can change strategy; each lowers the rate.',
         'why': 'Work is not always linear in input.', 'alternatives': 'Scale tests.',
         'mistakes': 'Extrapolating linearly.', 'interview': 'Validate at scale.', 'related': ['#scenarios']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['waves'], 'format': 'Conceptual',
         'q': 'What are task waves and why do they matter?',
         'hint': 'Tasks / cores.',
         'solution': 'The number of rounds needed to run a stage\'s tasks on the available cores. Many tiny waves '
                     'add scheduling overhead; a single wave of huge tasks makes stragglers costly.',
         'why': 'Balance.', 'alternatives': 'Adjust split or partition sizes.', 'mistakes': 'Ignoring task counts.',
         'interview': 'Tasks divided by cores.', 'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['elastic'], 'format': 'Technology selection',
         'q': 'Fixed clusters or dynamic allocation for a nightly batch?',
         'hint': 'Uneven stages.',
         'solution': 'Dynamic allocation with a sized maximum suits jobs with uneven stages and shared clusters; '
                     'fixed clusters suit steady, predictable workloads and simpler cost tracking.',
         'why': 'Idle executors cost money.', 'alternatives': 'Serverless Spark.',
         'mistakes': 'No maximum.', 'interview': 'Elastic with a sized ceiling.', 'related': ['#concepts']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['process'], 'format': 'Open-ended',
         'q': 'Describe a repeatable sizing process for a platform team.',
         'hint': 'Measure, calculate, validate, review.',
         'solution': 'Collect core-seconds and bytes per run automatically; compute rates; size with a shared '
                     'calculator and headroom policy; validate with a run; review quarterly and on large data or code '
                     'changes; track node-hours per job.',
         'why': 'Sizing drifts.', 'alternatives': 'Ad hoc tuning.', 'mistakes': 'One-off sizing.',
         'interview': 'A measured, repeated process.', 'related': ['#scenarios']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['fix-first'], 'format': 'Open-ended',
         'q': 'What should you fix before sizing a job?',
         'hint': 'Things that change the rate.',
         'solution': 'Skew, small files, missing pruning, unnecessary shuffles and Python UDFs that could be built-in '
                     'functions; they change the rate and can make sizing irrelevant.',
         'why': 'Hardware does not fix inefficiency.', 'alternatives': 'None.',
         'mistakes': 'Scaling up a bad job.', 'interview': 'Fix the job, then size it.',
         'related': ['advanced-spark-pyspark/data-skew-production-troubleshooting']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['tradeoff'], 'format': 'Architecture design',
         'q': 'An SLA is tightened from 4 hours to 1 hour. What changes, and what risks appear?',
         'hint': 'Cores x4.',
         'solution': 'About four times the cores and nodes at peak, similar node-hours if utilisation holds. Risks: '
                     'more shuffle partitions and tasks, driver load, cluster availability, and skew becoming the '
                     'limit since one long task cannot be parallelised.',
         'why': 'Parallelism has limits.', 'alternatives': 'Incremental processing.',
         'mistakes': 'Assuming linear speed-up.', 'interview': 'More cores, and skew becomes the limit.',
         'related': ['#lab']},
    ],
    'mistakes': [
        {'title': 'Sizing by analogy', 'why': 'Different work.', 'detect': 'Idle or overloaded executors.',
         'instead': 'Measured rate.', 'caveat': 'A starting point only.'},
        {'title': 'Shapes that do not fit the node', 'why': 'Stranded cores or memory.',
         'detect': 'Executors per node times cores below usable cores.', 'instead': 'Divide the node.',
         'caveat': 'None.'},
        {'title': 'Linear extrapolation', 'why': 'Rates change with scale.', 'detect': 'SLA misses after growth.',
         'instead': 'Scale tests.', 'caveat': 'Simple scans scale well.'},
        {'title': 'No headroom', 'why': 'Retries and skew.', 'detect': 'Frequent near-misses.',
         'instead': 'Plan for part of the SLA.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Sizing choices and when to make them.',
        'rows': [
            ('New job', 'Measure a sample, size with headroom', 'Starts from evidence.'),
            ('Data growth', 'Re-measure at a larger size', 'Rates change.'),
            ('Tight SLA', 'More cores, then fix skew', 'Parallelism limits.'),
            ('Idle capacity', 'Smaller or elastic cluster', 'Cost.'),
            ('Spill heavy', 'More memory per task', 'Shape, not just size.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': '1 TB at 10 MB per core-second is about:', 'options': ['2.9 core-hours', '29.1 core-hours',
                                                                        '291 core-hours', '10 core-hours'],
             'answer': 1, 'explain': '1,048,576 / 10 / 3,600.', 'topic': 'Work'},
            {'q': 'Halving the measured rate:', 'options': ['Halves cores', 'Doubles cores', 'No change',
                                                            'Doubles partitions'], 'answer': 1,
             'explain': 'Twice the work.', 'topic': 'Sensitivity'},
            {'q': 'A longer SLA changes:', 'options': ['Total work', 'Peak cluster size', 'Scan tasks',
                                                       'Shuffle bytes'], 'answer': 1, 'explain': 'Same work.',
             'topic': 'SLA'},
            {'q': '8-core executors on 15 usable cores per node fit:', 'options': ['1', '2', '3', '15'], 'answer': 0,
             'explain': '15 // 8.', 'topic': 'Shape'},
            {'q': 'The processing rate should be:', 'options': ['Assumed', 'Measured', 'Vendor-provided', 'Fixed'],
             'answer': 1, 'explain': 'Job-specific.', 'topic': 'Rate'},
            {'q': 'Fix before sizing:', 'options': ['Skew and layout', 'Colours', 'Logging', 'Nothing'], 'answer': 0,
             'explain': 'They change the rate.', 'topic': 'Process'},
        ],
        'assignment': '<p>Measure the rate of one real or lab job from task metrics, size it for three volumes and two '
                      'SLAs with the calculator, choose an executor shape for your node type, and write a validation '
                      'plan.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: measurement 3, sizing 3, shape 2, validation 2. Pass: 4 of '
                   '6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Core-seconds = input MB / measured rate.', 'Cores = work / (SLA x headroom).',
                  'Nodes from executors and node fit.', 'Partitions from bytes.', 'Longer SLA: smaller peak, same '
                  'work.', 'Shape must fit the node.', 'Validate by measuring.'],
        'terms': [('Core-second', 'One core busy for one second.'), ('Node fit', 'Executors that fit on a node.'),
                  ('Headroom', 'Unused share of the SLA.'), ('Wave', 'One round of tasks across all cores.'),
                  ('Node-hour', 'One node for one hour; the main cost unit.')],
        'configs': [('spark.executor.cores', 'chosen', 'Executor shape'),
                    ('spark.executor.memory', 'chosen', 'Heap per executor'),
                    ('spark.executor.instances', 'from sizing', 'Static executor count'),
                    ('spark.dynamicAllocation.maxExecutors', 'from sizing', 'Elastic ceiling'),
                    ('spark.sql.files.maxPartitionBytes', '128MB (default)', 'Scan split size')],
        'practices': ['Measure rates.', 'Plan headroom.', 'Fit shapes to nodes.', 'Re-measure on growth.'],
        'talking': ['Sizing is a hypothesis.', 'Work sets cost; SLA sets peak.', 'Fix the job before sizing.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Configuration (application, execution and dynamic allocation)',
         'url': 'https://spark.apache.org/docs/3.5.0/configuration.html', 'version': 'Spark 3.5.0',
         'note': 'Executor cores, memory, overhead and dynamic allocation settings.'},
        {'title': 'Apache Spark 3.5: Job Scheduling (dynamic resource allocation)',
         'url': 'https://spark.apache.org/docs/3.5.0/job-scheduling.html', 'version': 'Spark 3.5.0',
         'note': 'How executors are added and removed.'},
        {'title': 'Apache Spark 3.5: Tuning Spark',
         'url': 'https://spark.apache.org/docs/3.5.0/tuning.html', 'version': 'Spark 3.5.0',
         'note': 'Level of parallelism and memory guidance.'},
    ],
}
