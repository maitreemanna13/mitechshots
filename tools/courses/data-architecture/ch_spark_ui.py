"""Chapter: Diagnosing jobs from the Spark UI and event logs (Module 2, Advanced Apache Spark and PySpark).

Written from the Apache Spark 3.5 documentation and general practice; explanations, code, examples and diagrams
are original. Lab code: tools/course_code/spark_ui, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'spark-ui-diagnosis',
    'title': 'Diagnosing Jobs from the Spark UI and Event Logs',
    'description': 'Read the Spark UI and event logs like an investigator: find skew, spill and tiny tasks from '
                   'task metrics, and automate the checks with a tested script.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Spark 3.5 event log format and UI. Lab tested with PySpark 3.5.0, Python 3.10 and Java 8 in '
                'local mode.',
    'lab_minutes': 50,
    'prerequisites': [
        'Execution lifecycle, shuffles and data skew (earlier chapters).',
    ],
    'objectives': [
        'Navigate the Jobs, Stages, SQL, Storage and Executors tabs to the evidence that matters.',
        'Read a stage\'s task summary: busiest versus median task, records, spill.',
        'Enable event logs and use the History Server after an application ends.',
        'Parse an event log to diagnose stages automatically.',
        'Turn findings into specific fixes.',
    ],
    'why': '<p>"The job is slow" is not a diagnosis. The Spark UI already records which stage took longest, how '
           'work was spread across tasks, how much was shuffled and spilled, and what plan ran. Most production '
           'problems (skew, spill, too many or too few partitions, a bad join strategy, small files) leave a '
           'recognisable pattern in those numbers.</p>'
           '<p>The UI disappears when an application ends; event logs keep the same data. This chapter reads both, '
           'and builds a small script that diagnoses stages from an event log using counts only, so the same input '
           'always gives the same report.</p>',
    'roles': ['Senior Data Engineer', 'Big Data Engineer', 'Data Platform Engineer'],
    'outcomes': [
        'A diagnosis report for three jobs from a real event log.',
        'A map from UI symptoms to likely causes.',
        'A reusable event-log checker.',
    ],
    'concepts': {
        'simple': '''
<p>The Spark UI (port 4040 on the driver while an application runs) has tabs:</p>
<ul>
<li><strong>Jobs:</strong> one entry per action, with its stages.</li>
<li><strong>Stages:</strong> per stage, the task count, input, shuffle read and write, spill, and a summary of task
metrics (minimum, 25th percentile, median, 75th percentile, maximum).</li>
<li><strong>SQL / DataFrame:</strong> each query's plan, with metrics on every operator, and the final adaptive plan.</li>
<li><strong>Storage:</strong> cached data. <strong>Executors:</strong> memory, GC time, failed tasks per executor.</li>
</ul>
<p>With <code>spark.eventLog.enabled=true</code>, Spark writes every event (stage submitted, task ended with its
metrics, SQL plans) to a file. The <strong>History Server</strong> rebuilds the UI from these files after the
application ends.</p>''',
        'intermediate': '''
<p><strong>Reading a stage.</strong> Start from the slowest stage, then compare the task summary's maximum with its
median. Equal values mean balanced work; a maximum many times the median means skew. Check records as well as
time: records are not affected by a busy machine.</p>
<p><strong>From the lab's event log</strong>:</p>
<ul>
<li><code>join_customers</code>, reduce stage: 200 tasks, busiest reads 403,606 records, median 3,005 (134 times):
skew. The same single task spilled.</li>
<li><code>daily_totals</code>, reduce stage: 2,000 tasks share 2,920 records; 1,660 tasks read nothing: far too many
shuffle partitions for the data.</li>
<li><code>store_summary</code>: balanced, no findings.</li>
</ul>
<p><strong>Label your jobs.</strong> <code>sc.setJobDescription("join_customers")</code> puts the name on jobs and
stages in the UI and in the event log, which makes a long application readable.</p>''',
        'advanced': '''
<p><strong>Symptom to cause:</strong></p>
<ul>
<li>Busiest task far above the median in records: skewed key (check the join or grouping key).</li>
<li>Similar records but one slow task: a slow node, data locality or GC; check the executor and retry history.</li>
<li>Spill in many tasks: too little execution memory per task, or partitions too large.</li>
<li>Thousands of tasks with few records: too many shuffle partitions (AQE off, or a large fixed number).</li>
<li>A long gap before the first task: driver work such as listing many files or planning.</li>
<li>Shuffle read of a large table for a join with a small one: a missed broadcast; check the SQL tab.</li>
<li>Failed tasks and lost executors: memory limits or node problems; read the failure reason.</li>
</ul>
<p><strong>Event log format.</strong> One JSON object per line. <code>SparkListenerStageSubmitted</code> carries stage
info and the job properties (including the description); <code>SparkListenerTaskEnd</code> carries each task's
metrics: shuffle records read, input records, bytes spilled and run times;
<code>SparkListenerSQLExecutionStart</code> carries the plan. Spark also offers a REST API on the UI and History Server
(<code>/api/v1/applications/...</code>) with the same data.</p>
<p><strong>Stage ids are not stable.</strong> Stages that run at the same time can get ids in either order, so
compare runs by job and stage shape, not by id.</p>''',
        'architect': '''
<p><strong>Make diagnosis routine:</strong></p>
<ul>
<li>Enable event logs on every production cluster, write them to durable storage, and run a History Server with a
retention policy (<code>spark.history.fs.cleaner.*</code>). Rolling event logs keep long applications manageable.</li>
<li>Run automated checks (like the lab's script) after each run: skew ratio, spill, tiny tasks, failed tasks, shuffle
bytes. Store the results per run to see trends.</li>
<li>Require job descriptions in shared code so stages are identifiable.</li>
<li>Prefer counts (records, tasks, bytes) for alerts; time-based thresholds are noisy on shared clusters.</li>
</ul>
<p><strong>Access and privacy.</strong> Event logs and the UI can contain query text, file paths and literal values.
Restrict access with UI ACLs and storage permissions, as for any operational data.</p>''',
    },
    'diagrams': [
        {
            'id': 'ui-path',
            'title': 'A diagnosis path through the UI',
            'caption': 'Start from the slowest stage, then compare busiest and median tasks.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="up-t up-d" class="dg">
<title id="up-t">Diagnosis path</title>
<desc id="up-d">Jobs tab: find the slow job. Stages tab: the slowest stage. Task summary: busiest versus median, records, spill. SQL tab: the operator and plan. Then fix and re-measure.</desc>
<g class="dg-box"><rect x="10" y="50" width="110" height="50" rx="4"/><rect x="135" y="50" width="110" height="50" rx="4"/><rect x="260" y="50" width="120" height="50" rx="4"/><rect x="395" y="50" width="110" height="50" rx="4"/></g>
<rect class="dg-acc" x="520" y="50" width="110" height="50" rx="4"/>
<g class="dg-txt"><text x="20" y="72">Jobs</text><text x="145" y="72">Stages</text><text x="270" y="72">Task summary</text><text x="405" y="72">SQL plan</text><text x="530" y="72">fix and</text></g>
<g class="dg-mut"><text x="20" y="90">slow job</text><text x="145" y="90">slowest stage</text><text x="270" y="90">max vs median</text><text x="405" y="90">which operator</text><text x="530" y="90">re-measure</text></g>
<g class="dg-line"><line x1="120" y1="75" x2="135" y2="75"/><line x1="245" y1="75" x2="260" y2="75"/><line x1="380" y1="75" x2="395" y2="75"/><line x1="505" y1="75" x2="520" y2="75"/></g>
<text class="dg-mut" x="10" y="140">After the application ends: History Server from event logs.</text>
</svg>''',
        },
        {
            'id': 'task-shapes',
            'title': 'Three task-record patterns, from the lab',
            'caption': 'Records read per task in each job\'s reduce stage.',
            'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="ts-t ts-d" class="dg">
<title id="ts-t">Task record patterns</title>
<desc id="ts-d">Skewed: one task reads 403606 records while the median is 3005. Tiny tasks: 2000 tasks share 2920 records and 1660 read nothing. Balanced: 16 tasks with a median of 24 and maximum of 48 records.</desc>
<text class="dg-txt" x="20" y="24">join_customers: skew</text>
<g class="dg-box"><rect x="20" y="70" width="14" height="10"/><rect x="38" y="70" width="14" height="10"/><rect x="56" y="70" width="14" height="10"/><rect x="74" y="70" width="14" height="10"/><rect x="110" y="70" width="14" height="10"/><rect x="128" y="70" width="14" height="10"/></g>
<rect class="dg-warn" x="92" y="32" width="14" height="48"/>
<text class="dg-mut" x="20" y="100">max 403,606; median 3,005</text>
<text class="dg-txt" x="230" y="24">daily_totals: tiny tasks</text>
<g class="dg-box"><rect x="230" y="76" width="6" height="4"/><rect x="240" y="78" width="6" height="2"/><rect x="250" y="76" width="6" height="4"/><rect x="260" y="79" width="6" height="1"/><rect x="270" y="78" width="6" height="2"/><rect x="280" y="76" width="6" height="4"/><rect x="290" y="79" width="6" height="1"/><rect x="300" y="78" width="6" height="2"/></g>
<text class="dg-mut" x="230" y="100">2,000 tasks, 2,920 records</text>
<text class="dg-txt" x="440" y="24">store_summary: balanced</text>
<g class="dg-acc"><rect x="440" y="56" width="14" height="24"/><rect x="458" y="56" width="14" height="24"/><rect x="476" y="56" width="14" height="24"/><rect x="494" y="56" width="14" height="24"/><rect x="512" y="56" width="14" height="24"/><rect x="530" y="56" width="14" height="24"/></g>
<text class="dg-mut" x="440" y="100">16 tasks, median 24</text>
<text class="dg-mut" x="20" y="160">Records, not times: the same pattern on every run.</text>
</svg>''',
        },
        {
            'id': 'event-log',
            'title': 'What the event log holds',
            'caption': 'The lab reads two event types; the SQL plan event adds the query plan.',
            'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="el-t el-d" class="dg">
<title id="el-t">Event log events</title>
<desc id="el-d">StageSubmitted gives stage id and job description. TaskEnd gives per-task records read, input records and bytes spilled. SQLExecutionStart gives the plan. The History Server and the lab's script read the same file.</desc>
<g class="dg-box"><rect x="20" y="20" width="250" height="40" rx="4"/><rect x="20" y="70" width="250" height="40" rx="4"/><rect x="20" y="120" width="250" height="40" rx="4"/></g>
<g class="dg-txt"><text x="30" y="45">StageSubmitted</text><text x="30" y="95">TaskEnd</text><text x="30" y="145">SQLExecutionStart</text></g>
<g class="dg-mut"><text x="160" y="45">job description</text><text x="120" y="95">records, spill</text><text x="180" y="145">plan</text></g>
<rect class="dg-acc" x="380" y="45" width="240" height="40" rx="4"/><text class="dg-txt" x="390" y="70">History Server UI</text>
<rect class="dg-acc" x="380" y="100" width="240" height="40" rx="4"/><text class="dg-txt" x="390" y="125">diagnose_lab.py checks</text>
<g class="dg-line"><line x1="270" y1="90" x2="380" y2="65"/><line x1="270" y1="90" x2="380" y2="120"/></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Run three labelled jobs with event logging on, parse the event log, and diagnose each stage with '
                'count-based rules for skew, spill and tiny tasks.',
        'setup': '<p>Python 3.9 or later, <code>pip install pyspark==3.5.0</code>, Java 8, 11 or 17. Local mode, under '
                 'a minute. The lab writes its event log to a temporary folder. It sets '
                 '<code>spark.shuffle.spill.numElementsForceSpillThreshold</code> to make a sort spill after 100,000 '
                 'records, standing in for a small heap.</p>',
        'steps': [
            '<strong>Read <code>run_jobs</code>.</strong> Predict which job will show which problem.',
            '<strong>Read <code>read_event_log</code>.</strong> Note the two event types and the fields used.',
            '<strong>Run it.</strong> <code>python diagnose_lab.py</code>.',
            '<strong>Optional:</strong> keep the event log folder and open it in a History Server '
            '(<code>spark.history.fs.logDirectory</code>) to see the same stages in the UI.',
            '<strong>Explain each finding</strong> and propose a fix. Then run the tests.',
        ],
        'code': [
            {'title': 'diagnose_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_ui/diagnose_lab.py',
             'output': 'spark_ui/diagnose_lab'},
            {'title': 'spark_metrics.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_ui/spark_metrics.py'},
            {'title': 'test_diagnose_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_ui/test_diagnose_lab.py'},
        ],
        'verify': '''<ul>
<li>join_customers, 200-task stage: busiest 403,606, median 3,005, skew 134 times, spill in 1 task.</li>
<li>daily_totals, 2,000-task stage: 2,920 records, 1,660 tasks read nothing.</li>
<li>store_summary: no findings.</li>
</ul>''',
        'extend': '''<ul>
<li>Enable AQE for <code>join_customers</code> with lowered skew thresholds and rerun. What changes in the report?</li>
<li>Add a rule for failed tasks using the <code>Task End Reason</code> field.</li>
<li>Read the plan from <code>SparkListenerSQLExecutionStart</code> and report the join operator per query.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-slow-after-change',
            'title': 'Slower after a harmless-looking change',
            'industry': 'Retail',
            'kind': 'Production incident',
            'context': 'A nightly job doubled in run time after a release that added a column to a dimension.',
            'architecture': 'Fact-to-dimension join with automatic broadcast.',
            'volume': 'Illustrative.',
            'problem': 'Longer runs with no errors.',
            'symptoms': '<ul><li>A new large shuffle stage in the Jobs tab.</li></ul>',
            'impact': 'SLA at risk.',
            'investigation': '<ol><li>Compare stage lists between runs in the History Server.</li><li>SQL tab: the join '
                             'is now SortMergeJoin.</li></ol>',
            'root_cause': 'The wider dimension crossed the broadcast threshold.',
            'mitigation': 'Select only needed columns.',
            'solution': 'Project the dimension to the join columns before joining; alert on join strategy changes.',
            'steps': '<ol><li>Narrow the dimension.</li><li>Confirm the broadcast returns.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Narrow before joining',
                     'src': '''dim_small = dim.select("product_id", "category")
fact.join(dim_small, "product_id")'''},
            'alternatives': '<ul><li>AQE run-time broadcast threshold.</li></ul>',
            'tradeoffs': 'None significant.',
            'validation': 'Plan shows BroadcastHashJoin; shuffle stage gone.',
            'monitoring': 'Stage count and shuffle bytes per run.',
            'interview': '"Comparing stage lists between runs showed a new shuffle; the SQL tab showed why."',
        },
        {
            'id': 'sc-no-ui',
            'title': 'The job failed overnight and the UI was gone',
            'industry': 'Healthcare',
            'kind': 'Investigation',
            'context': 'A batch job on an ephemeral cluster failed at 03:00; the cluster was deleted.',
            'architecture': 'Job clusters per run, no event logs.',
            'volume': 'Illustrative.',
            'problem': 'No evidence beyond the driver log\'s stack trace.',
            'symptoms': '<ul><li>No UI, no metrics.</li></ul>',
            'impact': 'Guesswork and repeated failed reruns.',
            'investigation': '<ol><li>Driver log only.</li></ol>',
            'root_cause': 'Event logs were not enabled.',
            'mitigation': 'Rerun with logging.',
            'solution': 'Enable event logs to durable storage for every cluster and run a shared History Server.',
            'steps': '<ol><li>Set platform defaults.</li><li>Set retention.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'spark-defaults.conf',
                     'src': '''spark.eventLog.enabled           true
spark.eventLog.dir               s3a://ops-logs/spark-events
spark.eventLog.rolling.enabled   true
spark.history.fs.logDirectory    s3a://ops-logs/spark-events'''},
            'alternatives': '<ul><li>Managed platform history.</li></ul>',
            'tradeoffs': 'Storage for logs.',
            'validation': 'Failed runs visible in the History Server.',
            'monitoring': 'Event log retention.',
            'interview': '"Without event logs, ephemeral clusters take the evidence with them."',
        },
        {
            'id': 'sc-straggler',
            'title': 'One slow task with normal records',
            'industry': 'Telecoms',
            'kind': 'Investigation',
            'context': 'One task in a stage ran far longer than the rest.',
            'architecture': 'Shared YARN cluster.',
            'volume': 'Illustrative.',
            'problem': 'Stage time dominated by one task.',
            'symptoms': '<ul><li>Max duration far above median; max records close to median.</li></ul>',
            'impact': 'Delayed runs.',
            'investigation': '<ol><li>Compare records: not skew.</li><li>Executor tab: high GC on one host.</li></ol>',
            'root_cause': 'A node under memory pressure from other workloads.',
            'mitigation': 'Speculative execution.',
            'solution': 'Enable speculation for this job; raise the issue with the platform team about node health.',
            'steps': '<ol><li>Enable speculation.</li><li>Report the node.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'Speculation settings',
                     'src': '''spark.speculation             true
spark.speculation.multiplier  3'''},
            'alternatives': '<ul><li>Exclude bad nodes.</li></ul>',
            'tradeoffs': 'Duplicate work; unsafe for non-idempotent outputs.',
            'validation': 'Stage times even out.',
            'monitoring': 'Speculative tasks per run.',
            'interview': '"Records were even, so it was not skew; the executor tab pointed at one host."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['ui'], 'format': 'Conceptual',
         'q': 'Which UI tab shows the executed plan with operator metrics?',
         'hint': 'Queries.', 'solution': 'The SQL / DataFrame tab.', 'why': 'Links stages to operators.',
         'alternatives': 'explain().', 'mistakes': 'Only looking at stages.', 'interview': 'SQL tab.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['event-log'], 'format': 'Configuration',
         'q': 'How do you keep UI data after an application ends?',
         'hint': 'Logs.',
         'solution': 'Enable spark.eventLog.enabled with a durable spark.eventLog.dir and run a History Server.',
         'why': 'The live UI ends with the application.', 'alternatives': 'Platform history services.',
         'mistakes': 'Local log directories on ephemeral nodes.', 'interview': 'Event logs plus History Server.',
         'related': ['#scenarios']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['skew'], 'format': 'Multiple choice',
         'q': 'Which task summary pattern indicates skew?',
         'options': ['Max equal to median', 'Max many times the median', 'All tasks zero', 'Few tasks'],
         'answer': 1, 'hint': 'Spread.', 'solution': 'Max many times the median.', 'why': 'Uneven work.',
         'alternatives': 'Check records too.', 'mistakes': 'Using totals.', 'interview': 'Max versus median.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['labels'], 'format': 'PySpark',
         'q': 'Label the stages of a write so they are easy to find in the UI.',
         'hint': 'Job description.',
         'solution': 'Call sc.setJobDescription("name") before the action and setJobDescription(None) after.',
         'output': 'The lab\'s report lists stages under daily_totals, join_customers and store_summary.',
         'why': 'Readable UIs.', 'alternatives': 'setJobGroup.', 'mistakes': 'Leaving the description set.',
         'interview': 'setJobDescription.', 'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['tiny'], 'format': 'Debugging',
         'q': 'A stage has 2,000 tasks and most read nothing. What is the cause and fix?',
         'hint': 'Partitions.',
         'solution': 'Too many shuffle partitions for the data. Enable AQE coalescing or lower the partition count.',
         'why': 'Scheduling overhead.', 'alternatives': 'Size by bytes.', 'mistakes': 'One global large number.',
         'interview': 'Coalesce partitions.', 'related': ['advanced-spark-pyspark/aqe-partition-sizing']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['straggler'], 'format': 'Debugging',
         'q': 'One task is slow but reads the same records as others. What next?',
         'hint': 'Not skew.',
         'solution': 'Check the executor and host: GC, failures, locality, node health; consider speculation.',
         'why': 'Environment, not data.', 'alternatives': 'Exclude nodes.', 'mistakes': 'Salting keys.',
         'interview': 'Records equal means not skew.', 'related': ['#scenarios']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['spill'], 'format': 'Scenario',
         'q': 'Spill appears in one task only. What does that suggest?',
         'hint': 'Lab.',
         'solution': 'That task has much more data than others: usually skew. Fix the skew rather than adding memory.',
         'why': 'Spill follows data size per task.', 'alternatives': 'More memory per task.',
         'mistakes': 'Raising memory for all executors.', 'interview': 'Single-task spill points to skew.',
         'related': ['#lab']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['history'], 'format': 'Scenario',
         'q': 'A job got slower between two releases. How do you find why using the History Server?',
         'hint': 'Compare.',
         'solution': 'Compare the two runs\' stage lists, shuffle bytes and SQL plans; look for new stages, changed '
                     'join strategies or grown inputs.',
         'why': 'Differences point to causes.', 'alternatives': 'Automated run metrics.',
         'mistakes': 'Comparing by stage id.', 'interview': 'Diff the runs.', 'related': ['#scenarios']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['event-log'], 'format': 'Coding',
         'q': 'Which event and fields give per-task records read in an event log?',
         'hint': 'TaskEnd.',
         'solution': 'SparkListenerTaskEnd, Task Metrics: Shuffle Read Metrics, Total Records Read, and Input '
                     'Metrics, Records Read.',
         'output': 'Used by read_event_log in the lab.',
         'why': 'Deterministic evidence.', 'alternatives': 'REST API task lists.',
         'mistakes': 'Using durations for alerts.', 'interview': 'TaskEnd metrics.', 'related': ['#lab']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['ids'], 'format': 'Debugging',
         'q': 'Why should automated checks not key on stage ids?',
         'hint': 'Concurrency.',
         'solution': 'Stages that run at the same time can get ids in different orders between runs, as the lab '
                     'saw for the join\'s two input stages.',
         'why': 'Stable comparisons.', 'alternatives': 'Job descriptions and stage shape.',
         'mistakes': 'Hard-coding ids.', 'interview': 'Ids are not stable.', 'related': ['#concepts']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['rest'], 'format': 'Technology selection',
         'q': 'Event log parsing or the REST API?',
         'hint': 'Live versus after.',
         'solution': 'REST API for live or History Server queries without parsing; event logs for offline, batch '
                     'analysis and long-term storage.',
         'why': 'Same data, different access.', 'alternatives': 'Listeners in the application.',
         'mistakes': 'Scraping HTML.', 'interview': 'REST live, logs offline.', 'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['security'], 'format': 'Architecture design',
         'q': 'What sensitive data can event logs contain?',
         'hint': 'Plans.',
         'solution': 'Query text, literals in filters, file paths, configuration values; protect with access controls '
                     'and redaction settings (spark.redaction.regex).',
         'why': 'Operational data is still data.', 'alternatives': 'Short retention.',
         'mistakes': 'Public log buckets.', 'interview': 'Restrict and redact.', 'related': ['#concepts']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['automation'], 'format': 'Architecture design',
         'q': 'Design automated run diagnostics for a platform.',
         'hint': 'Logs, rules, trends.',
         'solution': 'Event logs to durable storage; a post-run parser computing skew ratio, spill tasks, tiny tasks, '
                     'failures, shuffle bytes per stage; results stored per job and run; alerts on thresholds and '
                     'trends; links to the History Server.',
         'why': 'Find problems before users do.', 'alternatives': 'Vendor tools.', 'mistakes': 'Time-based alerts '
                                                                                             'only.',
         'interview': 'Count-based checks after every run.', 'related': ['#lab']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['method'], 'format': 'Open-ended',
         'q': 'Describe your method for investigating a slow Spark job.',
         'hint': 'Evidence first.',
         'solution': 'Find the slowest stage; check task spread by records; check spill, shuffle and input sizes; '
                     'read the operator in the SQL tab; form a hypothesis; change one thing; compare the same metrics.',
         'why': 'Avoids guess tuning.', 'alternatives': 'None.', 'mistakes': 'Changing several settings at once.',
         'interview': 'Measure, hypothesise, change one thing, re-measure.', 'related': ['#diagrams']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['thresholds'], 'format': 'Open-ended',
         'q': 'How do you choose thresholds for skew and tiny-task alerts?',
         'hint': 'History.',
         'solution': 'Start from conservative ratios (for example 5 times the median with a minimum task count), '
                     'review alerts against real incidents, and tune per job class; prefer counts over durations.',
         'why': 'Avoid alert noise.', 'alternatives': 'Anomaly detection on run history.',
         'mistakes': 'One threshold for all jobs.', 'interview': 'Tune from history.', 'related': ['#lab']},
    ],
    'mistakes': [
        {'title': 'No event logs', 'why': 'Evidence lost with the application.', 'detect': 'No History Server '
                                                                                          'entries.',
         'instead': 'Durable event logs.', 'caveat': 'None.'},
        {'title': 'Diagnosing from durations alone', 'why': 'Noisy on shared clusters.',
         'detect': 'Conflicting conclusions between runs.', 'instead': 'Records and bytes.', 'caveat': 'Time still '
                                                                                                       'matters for SLAs.'},
        {'title': 'Unlabelled jobs', 'why': 'Hard to find stages.', 'detect': 'Generic job names.',
         'instead': 'setJobDescription.', 'caveat': 'None.'},
        {'title': 'Comparing runs by stage id', 'why': 'Ids change.', 'detect': 'Mismatched comparisons.',
         'instead': 'Job and stage shape.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Where to look for each question.',
        'rows': [
            ('Which part is slow?', 'Jobs and Stages tabs', 'Stage durations.'),
            ('Is work balanced?', 'Task summary records', 'Max versus median.'),
            ('Which operator?', 'SQL tab', 'Plan with metrics.'),
            ('Memory pressure?', 'Executors tab, spill columns', 'GC and spill.'),
            ('After the run?', 'History Server, event logs', 'Persistent evidence.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Busiest/median records in the lab\'s skewed stage:', 'options': ['1x', '5x', '134x', '2,000x'],
             'answer': 2, 'explain': '403,606 / 3,005.', 'topic': 'Skew'},
            {'q': 'Tasks reading nothing in daily_totals:', 'options': ['0', '365', '1,660', '2,000'], 'answer': 2,
             'explain': 'Too many partitions.', 'topic': 'Tiny tasks'},
            {'q': 'Event with per-task metrics:', 'options': ['JobStart', 'TaskEnd', 'StageSubmitted',
                                                              'ApplicationEnd'], 'answer': 1,
             'explain': 'TaskEnd.', 'topic': 'Event log'},
            {'q': 'Equal records but one slow task suggests:', 'options': ['Skew', 'Node or GC issue', 'Too many '
                                                                                                 'partitions',
                                                                       'Broadcast'], 'answer': 1,
             'explain': 'Not data.', 'topic': 'Stragglers'},
            {'q': 'Keep UI data after the app ends with:', 'options': ['Caching', 'Event logs', 'AQE', 'Broadcast'],
             'answer': 1, 'explain': 'History Server.', 'topic': 'History'},
            {'q': 'Stable keys for comparing runs:', 'options': ['Stage ids', 'Job description and stage shape',
                                                                 'Task ids', 'Timestamps'], 'answer': 1,
             'explain': 'Ids vary.', 'topic': 'Comparison'},
        ],
        'assignment': '<p>Collect the event log of one real or lab job, run the lab\'s checker (extended with one new '
                      'rule), explain each finding with UI evidence, fix one, and show the before-and-after report.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: rule 2, explanations 4, fix and comparison 4. Pass: 4 of 6 '
                   'and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Slowest stage first.', 'Max versus median records.', 'SQL tab for the operator.',
                  'Event logs keep the evidence.', 'Label jobs.', 'Compare runs by shape, not id.'],
        'terms': [('Event log', 'JSON lines of listener events.'), ('History Server', 'UI rebuilt from event '
                                                                                     'logs.'),
                  ('Task summary', 'Percentiles of task metrics.'), ('Straggler', 'A slow task without extra '
                                                                                  'data.'),
                  ('Job description', 'Label shown on jobs and stages.')],
        'configs': [('spark.eventLog.enabled', 'false (default)', 'Write event logs'),
                    ('spark.eventLog.dir', 'path', 'Event log location'),
                    ('spark.eventLog.rolling.enabled', 'false (default)', 'Rolling logs'),
                    ('spark.history.fs.logDirectory', 'path', 'History Server source'),
                    ('spark.ui.port', '4040 (default)', 'Live UI')],
        'practices': ['Event logs everywhere.', 'Count-based checks.', 'Descriptive job labels.',
                      'One change at a time.'],
        'talking': ['Records beat durations for diagnosis.', 'Skew shows as max versus median.',
                    'Evidence before tuning.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Web UI', 'url': 'https://spark.apache.org/docs/3.5.0/web-ui.html',
         'version': 'Spark 3.5.0', 'note': 'Tabs, stage details, SQL metrics.'},
        {'title': 'Apache Spark 3.5: Monitoring and Instrumentation',
         'url': 'https://spark.apache.org/docs/3.5.0/monitoring.html', 'version': 'Spark 3.5.0',
         'note': 'Event logs, History Server, REST API.'},
        {'title': 'PySpark 3.5 API: SparkContext.setJobDescription',
         'url': 'https://spark.apache.org/docs/3.5.0/api/python/reference/api/pyspark.SparkContext.setJobDescription.html',
         'version': 'PySpark 3.5.0', 'note': 'Labelling jobs.'},
    ],
}
