"""Chapter: Benchmarking Spark jobs and optimising cost (Module 2, Advanced Apache Spark and PySpark).

Written from the Apache Spark 3.5 documentation and general practice; explanations, code, examples and diagrams
are original. Lab code: tools/course_code/spark_benchmark, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'benchmarking-cost-optimisation',
    'title': 'Benchmarking Spark Jobs and Optimising Cost',
    'description': 'Benchmark Spark honestly: measure work as well as time, repeat runs, prove identical answers, '
                   'and turn reduced work into lower cost.',
    'level': 'E',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Spark 3.5. Lab tested with PySpark 3.5.0, Python 3.10 and Java 8 in local mode.',
    'lab_minutes': 50,
    'prerequisites': [
        'Plans, joins, file layout and sizing (earlier chapters).',
    ],
    'objectives': [
        'Design a fair benchmark: same data, warm-up, repeated runs, reported spread.',
        'Measure work (partitions, files, Python rows, shuffle, tasks) that does not vary between runs.',
        'Prove an optimised version returns the same answer.',
        'Link work reductions to cost through core-hours and node-hours.',
        'Avoid common benchmarking mistakes.',
    ],
    'why': '<p>"It ran faster" is weak evidence. A single timing on a shared cluster can differ by a large factor '
           'from the next run, caches warm up, and data sizes change. Teams adopt changes that did not help, or '
           'reject ones that did.</p>'
           '<p>Stronger evidence has two parts: work metrics that are identical on every run (partitions read, rows '
           'shuffled, rows sent to Python), and timings repeated enough to report a median and a range. Add a check '
           'that the answer is unchanged, and the comparison becomes trustworthy. Cost then follows from the work: '
           'fewer core-seconds means fewer node-hours.</p>',
    'roles': ['Lead Data Engineer', 'Data Platform Engineer', 'FinOps-minded engineers'],
    'outcomes': [
        'A baseline versus optimised comparison with seven work metrics and an equality check.',
        'An optional repeated-timing harness.',
        'A benchmark report template.',
    ],
    'concepts': {
        'simple': '''
<p>A benchmark compares versions of a job under the same conditions. Good benchmarks:</p>
<ul>
<li>use the same input data and cluster for every version;</li>
<li>run a warm-up first (JVM start-up, file system caches) and do not count it;</li>
<li>repeat each version several times and report the median and the range, not a single number;</li>
<li>check that every version returns the same answer;</li>
<li>record the work each version did, from the plan and task metrics.</li>
</ul>''',
        'intermediate': '''
<p><strong>The lab's query</strong>: revenue by customer segment for the last 7 of 30 days of orders.</p>
<ul>
<li><strong>Baseline:</strong> date filter in a Python UDF, sort-merge join, all columns.</li>
<li><strong>Optimised:</strong> built-in date filter, broadcast of the 2,000-row customer table, only needed
columns.</li>
</ul>
<p><strong>Work measured</strong> (baseline then optimised): day partitions read 30 and 7; files read 31 and 8; rows
sent to Python 600,000 and 0; rows shuffled 142,064 and 14; shuffle data 3,430,176 and 472 bytes; rows broadcast 0
and 2,000; tasks 37 and 21. Both return the same four segment totals.</p>
<p>These numbers are the same on every run, on any machine with the same data and settings. Timings are not: run
<code>python benchmark_lab.py --timings</code> to see the median and range on your machine, and run it twice to see
how much they move.</p>''',
        'advanced': '''
<p><strong>Benchmark hygiene:</strong></p>
<ul>
<li><strong>Isolate</strong> the cluster or at least record concurrent load; shared clusters add noise.</li>
<li><strong>Fix the inputs:</strong> same snapshot of data, same configuration apart from the change under test.</li>
<li><strong>Change one thing at a time</strong>, or you cannot attribute the effect.</li>
<li><strong>Measure executor time</strong> (sum of task run times, from event logs) as well as wall-clock time: it
is closer to cost and less affected by scheduling gaps.</li>
<li><strong>Watch for caching effects:</strong> a cached DataFrame, OS page cache or a warmed object store can make
later runs faster for reasons unrelated to the change.</li>
<li><strong>Use realistic scale:</strong> effects such as spill, skew or broadcast limits only appear at production
size. A small benchmark proves the work reduction; scale tests confirm timing.</li>
</ul>
<p><strong>Reporting.</strong> State the data, cluster, configuration, versions, number of runs, median and range,
work metrics and the equality check. Avoid percentages computed from single runs.</p>''',
        'architect': '''
<p><strong>From work to cost.</strong> Cloud Spark cost is roughly node-hours times price (plus storage and data
transfer). Node-hours follow core-seconds when the cluster is well sized (see the sizing chapter). Reducing bytes
read, rows shuffled and Python serialisation reduces core-seconds; a smaller or shorter cluster then captures the
saving. If the cluster size stays the same and finishes earlier but stays up (fixed clusters, idle time), the work
reduction does not become a cost reduction.</p>
<p><strong>Where savings usually come from</strong>, in order of typical size: reading less (pruning, projection,
file layout), shuffling less (broadcasts, pre-aggregation, avoiding repartitions), avoiding Python row-at-a-time
processing, fixing skew, and only then instance types and pricing models (spot or pre-emptible capacity,
commitments).</p>
<p><strong>Make it continuous.</strong> Record work metrics and core-seconds for every production run, chart them per
job, and review the top jobs by cost regularly. Regressions show up as jumps in work metrics before they show up on
the bill.</p>''',
    },
    'diagrams': [
        {
            'id': 'work-compare',
            'title': 'Work done by each version, from the lab',
            'caption': 'Counts from executed plans and task metrics. Bars are scaled per metric.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="wc-t wc-d" class="dg">
<title id="wc-t">Baseline versus optimised work</title>
<desc id="wc-d">Day partitions read: 30 baseline, 7 optimised. Rows sent to Python: 600000 and 0. Rows shuffled: 142064 and 14. Tasks: 37 and 21.</desc>
<g class="dg-mut"><text x="20" y="40">partitions read</text><text x="20" y="90">rows to Python</text><text x="20" y="140">rows shuffled</text><text x="20" y="190">tasks</text></g>
<g class="dg-warn"><rect x="170" y="26" width="300" height="14" rx="2"/><rect x="170" y="76" width="300" height="14" rx="2"/><rect x="170" y="126" width="300" height="14" rx="2"/><rect x="170" y="176" width="300" height="14" rx="2"/></g>
<g class="dg-acc"><rect x="170" y="44" width="70" height="14" rx="2"/><rect x="170" y="94" width="2" height="14" rx="1"/><rect x="170" y="144" width="2" height="14" rx="1"/><rect x="170" y="194" width="170" height="14" rx="2"/></g>
<g class="dg-txt"><text x="478" y="38">30</text><text x="248" y="56">7</text><text x="478" y="88">600,000</text><text x="180" y="106">0</text><text x="478" y="138">142,064</text><text x="180" y="156">14</text><text x="478" y="188">37</text><text x="348" y="206">21</text></g>
<text class="dg-mut" x="520" y="60">baseline (upper)</text><text class="dg-mut" x="520" y="76">optimised (lower)</text>
</svg>''',
        },
        {
            'id': 'bench-method',
            'title': 'A fair benchmark',
            'caption': 'Same inputs, warm-up, repeated runs, equality check, and work metrics beside timings.',
            'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="bm-t bm-d" class="dg">
<title id="bm-t">Benchmark method</title>
<desc id="bm-d">Fix data and configuration, warm up, repeat each version, check answers are equal, report work metrics with median and range of timings.</desc>
<g class="dg-box"><rect x="10" y="50" width="110" height="50" rx="4"/><rect x="135" y="50" width="110" height="50" rx="4"/><rect x="260" y="50" width="110" height="50" rx="4"/><rect x="385" y="50" width="110" height="50" rx="4"/></g>
<rect class="dg-acc" x="510" y="50" width="120" height="50" rx="4"/>
<g class="dg-txt"><text x="20" y="72">fix inputs</text><text x="145" y="72">warm up</text><text x="270" y="72">repeat runs</text><text x="395" y="72">same answer?</text><text x="520" y="72">report</text></g>
<g class="dg-mut"><text x="20" y="90">data, config</text><text x="145" y="90">not counted</text><text x="270" y="90">median, range</text><text x="395" y="90">checksums</text><text x="520" y="90">work + timings</text></g>
<g class="dg-line"><line x1="120" y1="75" x2="135" y2="75"/><line x1="245" y1="75" x2="260" y2="75"/><line x1="370" y1="75" x2="385" y2="75"/><line x1="495" y1="75" x2="510" y2="75"/></g>
</svg>''',
        },
        {
            'id': 'work-to-cost',
            'title': 'From less work to lower cost',
            'caption': 'Work reductions become savings only if the cluster shrinks or ends sooner.',
            'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="wt-t wt-d" class="dg">
<title id="wt-t">Work to cost</title>
<desc id="wt-d">Less data read, shuffled and sent to Python leads to fewer core-seconds, which leads to fewer node-hours if the cluster is resized or released, which leads to lower cost.</desc>
<g class="dg-box"><rect x="10" y="40" width="180" height="56" rx="4"/><rect x="220" y="40" width="130" height="56" rx="4"/><rect x="380" y="40" width="130" height="56" rx="4"/></g>
<rect class="dg-acc" x="540" y="40" width="90" height="56" rx="4"/>
<g class="dg-txt"><text x="20" y="64">less read, shuffled,</text><text x="20" y="82">sent to Python</text><text x="230" y="72">core-seconds</text><text x="390" y="64">node-hours</text><text x="550" y="72">cost</text></g>
<text class="dg-mut" x="390" y="84">if resized</text>
<g class="dg-line"><line x1="190" y1="68" x2="220" y2="68"/><line x1="350" y1="68" x2="380" y2="68"/><line x1="510" y1="68" x2="540" y2="68"/></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Compare a baseline and an optimised version of one query by deterministic work metrics, prove they '
                'give the same answer, and optionally time them with warm-up and repeats.',
        'setup': '<p>Python 3.9 or later, <code>pip install pyspark==3.5.0</code>, Java 8, 11 or 17. Local mode, about '
                 'a minute; add <code>--timings</code> for a further minute or two.</p>',
        'steps': [
            '<strong>Read <code>baseline</code> and <code>optimised</code>.</strong> List the three differences.',
            '<strong>Predict</strong> each work metric for both versions.',
            '<strong>Run it.</strong> <code>python benchmark_lab.py</code>, then again: the output is identical.',
            '<strong>Run with timings.</strong> <code>python benchmark_lab.py --timings</code> twice; compare the '
            'ranges between the two runs.',
            '<strong>Write a short benchmark report</strong> with work metrics, timings and the equality check. Then '
            'run the tests.',
        ],
        'code': [
            {'title': 'benchmark_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_benchmark/benchmark_lab.py', 'output': 'spark_benchmark/benchmark_lab'},
            {'title': 'spark_metrics.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_benchmark/spark_metrics.py'},
            {'title': 'test_benchmark_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_benchmark/test_benchmark_lab.py'},
        ],
        'verify': '''<ul>
<li>Partitions read 30 versus 7; rows to Python 600,000 versus 0.</li>
<li>Rows shuffled 142,064 versus 14; rows broadcast 0 versus 2,000; tasks 37 versus 21.</li>
<li>Same answer: True, with four segment totals.</li>
</ul>''',
        'extend': '''<ul>
<li>Apply one optimisation at a time (filter, broadcast, projection) and measure each separately.</li>
<li>Add executor run time from task metrics to the timings output.</li>
<li>Turn AQE on for the baseline. Which work metrics change?</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-noisy-benchmark',
            'title': 'A "40% faster" change that was not',
            'industry': 'Media',
            'kind': 'Engineering practice',
            'context': 'An engineer reported a configuration change made a job 40% faster from one run each.',
            'architecture': 'Shared cluster.',
            'volume': 'Illustrative.',
            'problem': 'After rollout, run times were unchanged.',
            'symptoms': '<ul><li>Large run-to-run variation in the history.</li></ul>',
            'impact': 'Time spent on a change with no effect.',
            'investigation': '<ol><li>Compare work metrics: identical.</li><li>Check cluster load during the two '
                             'runs.</li></ol>',
            'root_cause': 'Single runs on a busy shared cluster.',
            'mitigation': 'None needed.',
            'solution': 'A benchmark standard: warm-up, at least five runs, median and range, work metrics and equality '
                        'checks.',
            'steps': '<ol><li>Write the standard.</li><li>Provide a harness.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Repeat and summarise',
                     'src': '''samples = []
for _ in range(5):
    t0 = time.perf_counter(); job().write.format("noop").mode("overwrite").save()
    samples.append(time.perf_counter() - t0)
print(statistics.median(samples), min(samples), max(samples))'''},
            'alternatives': '<ul><li>Dedicated benchmark clusters.</li></ul>',
            'tradeoffs': 'More runs cost more.',
            'validation': 'Reported ranges overlap or not.',
            'monitoring': 'Run-time variance per job.',
            'interview': '"Unchanged work metrics told us the speed-up was noise."',
        },
        {
            'id': 'sc-saving-not-realised',
            'title': 'Faster job, same bill',
            'industry': 'Finance',
            'kind': 'Cost review',
            'context': 'A team halved a job\'s executor time but the monthly cost did not move.',
            'architecture': 'Fixed-size cluster kept running for a nightly window.',
            'volume': 'Illustrative.',
            'problem': 'No saving.',
            'symptoms': '<ul><li>Cluster idle after the job finished.</li></ul>',
            'impact': 'Optimisation value not captured.',
            'investigation': '<ol><li>Compare cluster uptime with job time.</li></ol>',
            'root_cause': 'The cluster was billed for the window, not for the work.',
            'mitigation': 'None.',
            'solution': 'Job clusters that terminate on completion, or a smaller cluster sized from the new core-seconds.',
            'steps': '<ol><li>Resize.</li><li>Auto-terminate.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Resize from the new rate',
                     'src': '''from sizing import Job, size
print(size(Job(input_gb=800, rate_mb_per_core_s=new_measured_rate)))'''},
            'alternatives': '<ul><li>Share the cluster with other jobs.</li></ul>',
            'tradeoffs': 'Start-up time for job clusters.',
            'validation': 'Node-hours per run fall.',
            'monitoring': 'Node-hours per job.',
            'interview': '"Less work only saves money when capacity follows it."',
        },
        {
            'id': 'sc-wrong-answer-faster',
            'title': 'Faster because it did less, wrongly',
            'industry': 'Retail',
            'kind': 'Data incident',
            'context': 'An optimisation replaced an outer join with an inner join.',
            'architecture': 'Batch reporting.',
            'volume': 'Illustrative.',
            'problem': 'Products without sales disappeared from a report.',
            'symptoms': '<ul><li>Fewer rows after the change.</li></ul>',
            'impact': 'Incorrect report.',
            'investigation': '<ol><li>Compare outputs: counts differ.</li></ol>',
            'root_cause': 'No equality check in the benchmark.',
            'mitigation': 'Revert.',
            'solution': 'Every benchmark includes an order-independent equality check on full output.',
            'steps': '<ol><li>Add checks to the harness.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Equality check',
                     'src': '''assert old.exceptAll(new).count() == 0 and new.exceptAll(old).count() == 0'''},
            'alternatives': '<ul><li>Checksums for large outputs.</li></ul>',
            'tradeoffs': 'Extra compute for checks.',
            'validation': 'Checks pass.',
            'monitoring': 'Output row counts per run.',
            'interview': '"A faster wrong answer is a bug; we check equality before timing."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['method'], 'format': 'Conceptual',
         'q': 'Why run a warm-up before timing?',
         'hint': 'First-run costs.',
         'solution': 'JVM start-up, class loading, code generation and caches make the first run slower for reasons '
                     'unrelated to the change.',
         'why': 'Fair comparison.', 'alternatives': 'Discard the first run.', 'mistakes': 'Timing cold runs only.',
         'interview': 'Exclude start-up effects.', 'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['method'], 'format': 'Multiple choice',
         'q': 'Best summary of five timing runs:', 'options': ['The fastest', 'The first', 'Median and range',
                                                              'The sum'], 'answer': 2, 'hint': 'Spread.',
         'solution': 'Median and range.', 'why': 'Shows typical value and noise.', 'alternatives': 'Percentiles.',
         'mistakes': 'Best-of-n only.', 'interview': 'Median and range.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['work'], 'format': 'Conceptual',
         'q': 'Why measure work metrics as well as time?',
         'hint': 'Determinism.',
         'solution': 'Work metrics (rows, partitions, shuffle) do not change between runs, explain why time changed, '
                     'and are unaffected by cluster load.',
         'why': 'Reliable evidence.', 'alternatives': 'Executor time.', 'mistakes': 'Time only.',
         'interview': 'Work explains time.', 'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['equality'], 'format': 'Conceptual',
         'q': 'Why check equality in a benchmark?',
         'hint': 'Faster wrong answers.',
         'solution': 'An optimisation can change results; equality proves it only changed cost.',
         'why': 'Correctness first.', 'alternatives': 'Golden outputs.', 'mistakes': 'Counts only.',
         'interview': 'Prove the same answer.', 'related': ['#scenarios']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['lab'], 'format': 'Debugging',
         'q': 'Why does the baseline send 600,000 rows to Python?',
         'hint': 'UDF filter.',
         'solution': 'The Python UDF filter must see every row, and because it blocks partition pruning all 30 days '
                     'are read.',
         'why': 'UDFs cost serialisation and block pruning.', 'alternatives': 'Built-in filters.',
         'mistakes': 'UDFs for simple comparisons.', 'interview': 'Every row crosses to Python.',
         'related': ['advanced-spark-pyspark/small-files-pruning-caching']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['executor-time'], 'format': 'Conceptual',
         'q': 'Why can executor time be a better cost proxy than wall-clock time?',
         'hint': 'Idle time.',
         'solution': 'It sums the time tasks actually ran, excluding scheduling gaps and waiting, so it tracks the '
                     'compute consumed.',
         'why': 'Cost follows compute.', 'alternatives': 'Node-hours.', 'mistakes': 'Ignoring parallelism.',
         'interview': 'Executor time tracks compute.', 'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['one-change'], 'format': 'Scenario',
         'q': 'You changed three settings and the job got faster. What is wrong with that result?',
         'hint': 'Attribution.',
         'solution': 'You cannot tell which change helped, or whether one hurt; test changes separately.',
         'why': 'Attribution.', 'alternatives': 'Factorial experiments.', 'mistakes': 'Bundled changes.',
         'interview': 'One change at a time.', 'related': ['#concepts']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['cache'], 'format': 'Debugging',
         'q': 'The second version is faster only on later runs. What might be happening?',
         'hint': 'Caches.',
         'solution': 'Caching (Spark cache, OS page cache, storage caches) or warmed JVMs; randomise order and include '
                     'warm-ups for both.',
         'why': 'Unfair conditions.', 'alternatives': 'Fresh sessions per run.', 'mistakes': 'Sequential order bias.',
         'interview': 'Control for caches.', 'related': ['#concepts']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['cost'], 'format': 'Architecture design',
         'q': 'How do work reductions become cost reductions?',
         'hint': 'Capacity.',
         'solution': 'Fewer core-seconds allow a smaller or shorter-lived cluster; only resizing or releasing capacity '
                     'turns the reduction into node-hour savings.',
         'why': 'Billing follows capacity.', 'alternatives': 'Serverless billing by usage.',
         'mistakes': 'Fixed clusters left idle.', 'interview': 'Capacity must follow work.',
         'related': ['#scenarios']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['scale'], 'format': 'Scenario',
         'q': 'Why is a small-data benchmark not enough to approve a change?',
         'hint': 'Scale effects.',
         'solution': 'Spill, skew, broadcast limits and file listing appear only at scale; small benchmarks prove work '
                     'reductions, scale tests confirm time and stability.',
         'why': 'Non-linear behaviour.', 'alternatives': 'Production shadow runs.',
         'mistakes': 'Extrapolating.', 'interview': 'Confirm at production scale.',
         'related': ['advanced-spark-pyspark/cluster-sizing-100gb-10tb']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['priorities'], 'format': 'Technology selection',
         'q': 'Where do the biggest Spark cost savings usually come from?',
         'hint': 'Read and shuffle less.',
         'solution': 'Reading less (pruning, projection, layout), shuffling less, avoiding Python row processing and '
                     'fixing skew; then instance and pricing choices.',
         'why': 'Work dominates cost.', 'alternatives': 'Spot capacity.', 'mistakes': 'Starting with instance types.',
         'interview': 'Less work first, then cheaper capacity.', 'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['report'], 'format': 'Open-ended',
         'q': 'What belongs in a benchmark report?',
         'hint': 'Reproducibility.',
         'solution': 'Data and size, cluster and configuration, versions, change tested, runs, median and range, work '
                     'metrics, equality check, and conclusions with limits.',
         'why': 'Others can reproduce it.', 'alternatives': 'Notebooks with outputs.', 'mistakes': 'Headline numbers '
                                                                                                  'only.',
         'interview': 'Reproducible, with spread and work.', 'related': ['#lab']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['continuous'], 'format': 'Architecture design',
         'q': 'Design continuous cost monitoring for Spark jobs.',
         'hint': 'Per-run metrics.',
         'solution': 'Collect core-seconds, node-hours, bytes read and shuffled per job run from event logs and '
                     'billing; chart trends; alert on jumps; review top jobs by cost regularly.',
         'why': 'Regressions show in work first.', 'alternatives': 'Vendor cost tools.',
         'mistakes': 'Monthly bill only.', 'interview': 'Per-run work and cost trends.', 'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['tradeoff'], 'format': 'Open-ended',
         'q': 'When is a slower job the better choice?',
         'hint': 'Cost and SLA.',
         'solution': 'When it meets the SLA on much cheaper capacity (smaller cluster, spot nodes), or when the faster '
                     'version is fragile or harder to maintain.',
         'why': 'Speed is not the goal; meeting needs cheaply is.', 'alternatives': 'None.',
         'mistakes': 'Optimising beyond the SLA.', 'interview': 'Meet the SLA at the lowest cost.',
         'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['claims'], 'format': 'Open-ended',
         'q': 'How do you evaluate a vendor\'s claim that a feature makes Spark faster?',
         'hint': 'Your workload.',
         'solution': 'Benchmark it on your own data and queries with the method here: same inputs, repeats, work '
                     'metrics, equality checks, cost per run.',
         'why': 'Workloads differ.', 'alternatives': 'Pilot projects.', 'mistakes': 'Accepting headline figures.',
         'interview': 'Measure on your workload.', 'related': ['#lab']},
    ],
    'mistakes': [
        {'title': 'Single runs', 'why': 'Noise.', 'detect': 'No ranges reported.', 'instead': 'Median and range.',
         'caveat': 'None.'},
        {'title': 'No equality check', 'why': 'Faster wrong answers.', 'detect': 'Row counts differ later.',
         'instead': 'Checksums or exceptAll.', 'caveat': 'None.'},
        {'title': 'Bundled changes', 'why': 'No attribution.', 'detect': 'Several settings per test.',
         'instead': 'One change at a time.', 'caveat': 'Final combined check.'},
        {'title': 'Savings not captured', 'why': 'Fixed capacity.', 'detect': 'Idle clusters.',
         'instead': 'Resize or auto-terminate.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Benchmark choices.',
        'rows': [
            ('Proving a work reduction', 'Deterministic work metrics', 'Same on every run.'),
            ('Proving a time reduction', 'Repeated runs, median and range', 'Accounts for noise.'),
            ('Proving correctness', 'Equality checks', 'Faster must be right.'),
            ('Proving cost reduction', 'Node-hours before and after', 'Capacity follows work.'),
            ('Approving for production', 'Scale test', 'Scale effects.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Rows sent to Python by the optimised version:', 'options': ['600,000', '140,000', '2,000', '0'],
             'answer': 3, 'explain': 'No UDF.', 'topic': 'Work'},
            {'q': 'Partitions read by the optimised version:', 'options': ['30', '7', '1', '0'], 'answer': 1,
             'explain': 'Pruned.', 'topic': 'Pruning'},
            {'q': 'A fair benchmark excludes:', 'options': ['Repeats', 'The warm-up run', 'Equality checks',
                                                            'Work metrics'], 'answer': 1,
             'explain': 'Start-up effects.', 'topic': 'Method'},
            {'q': 'Work metrics differ between runs:', 'options': ['Always', 'Never for the same data and settings',
                                                                   'Randomly', 'On Tuesdays'], 'answer': 1,
             'explain': 'Deterministic.', 'topic': 'Work'},
            {'q': 'Savings appear on the bill when:', 'options': ['The job is faster', 'Capacity shrinks',
                                                                  'AQE is on', 'Logs are kept'], 'answer': 1,
             'explain': 'Billing follows capacity.', 'topic': 'Cost'},
            {'q': 'Best report of timings:', 'options': ['Fastest run', 'Median and range', 'First run', 'Average of '
                                                                                                    'two'],
             'answer': 1, 'explain': 'Spread.', 'topic': 'Method'},
        ],
        'assignment': '<p>Benchmark one optimisation on a real or lab job: work metrics, five timed runs after a '
                      'warm-up for each version, an equality check, and an estimate of node-hours saved per month with '
                      'the assumptions stated.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: method 3, metrics 3, equality 2, cost estimate 2. Pass: 4 '
                   'of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Same inputs, warm-up, repeats.', 'Median and range.', 'Work metrics explain time.',
                  'Equality before speed.', 'Cost follows capacity.', 'Scale tests before approval.'],
        'terms': [('Warm-up', 'An uncounted first run.'), ('Work metric', 'A deterministic count of work done.'),
                  ('Executor time', 'Sum of task run times.'), ('Node-hour', 'Cost unit.'),
                  ('Equality check', 'Proof of unchanged output.')],
        'configs': [('noop format', 'write.format("noop")', 'Run a query without writing output'),
                    ('spark.eventLog.enabled', 'true', 'Task times for executor time'),
                    ('spark.sql.adaptive.enabled', 'record its value', 'Affects plans'),
                    ('spark.sql.shuffle.partitions', 'record its value', 'Affects tasks')],
        'practices': ['Benchmark harness in the repo.', 'One change at a time.', 'Report spread.',
                      'Track work per run.'],
        'talking': ['Work metrics do not lie.', 'Faster and wrong is a bug.', 'Savings need capacity changes.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Monitoring and Instrumentation',
         'url': 'https://spark.apache.org/docs/3.5.0/monitoring.html', 'version': 'Spark 3.5.0',
         'note': 'Task metrics, event logs and the REST API for executor time.'},
        {'title': 'Apache Spark 3.5: Performance Tuning',
         'url': 'https://spark.apache.org/docs/3.5.0/sql-performance-tuning.html', 'version': 'Spark 3.5.0',
         'note': 'Join hints, AQE and file settings used in optimisations.'},
        {'title': 'Python documentation: time.perf_counter',
         'url': 'https://docs.python.org/3/library/time.html#time.perf_counter', 'version': 'Python 3',
         'note': 'Monotonic clock for timing runs.'},
    ],
}
