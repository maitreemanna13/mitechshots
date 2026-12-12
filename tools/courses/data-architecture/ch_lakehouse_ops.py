"""Chapter: Lakehouse Operations and Monitoring (Module 4, Modern Data Lakehouse and Databricks).

Written from the Databricks documentation on job task dependencies ("Run if"), repair runs, pipeline expectations
and predictive optimisation; explanations, code, examples and diagrams are original. Databricks is not used by this
course's tests: the lab is a tested model of the documented rules in tools/course_code/ops_model, and Databricks
code is marked illustrative.
"""

CHAPTER = {
    'slug': 'lakehouse-ops-monitoring',
    'title': 'Lakehouse Operations and Monitoring',
    'description': 'Running a lakehouse day to day: job dependencies and Run if conditions, retries and repair runs, '
                   'data quality expectations and table upkeep.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-12',
    'reviewed': '2026-12-11',
    'versions': 'Databricks documentation as of December 2026. Model tested with Python 3.10.',
    'lab_minutes': 40,
    'prerequisites': ['Databricks Compute and Workspaces, and OPTIMIZE, VACUUM and Clustering (this module).'],
    'objectives': [
        'Predict task outcomes from Run if conditions, retries and upstream failures.',
        'Explain what a repair run re-runs and why it is not idempotent.',
        'Choose warn, drop or fail for each data quality expectation.',
        'Explain what predictive optimisation maintains and where it applies.',
        'Design the monitoring signals for a nightly lakehouse job.',
    ],
    'why': '<p>Most lakehouse incidents are operational: a task skipped because something upstream failed, an alert '
           'that never fired, a repair that re-ran more than expected, bad rows that slipped through or a whole load '
           'that stopped for one bad row. Each follows a documented rule.</p>'
           '<p>The lab models a seven-task nightly job with a transient failure, a real failure, an alert task and a '
           'run log, then repairs it; and applies expectations with each action to four orders.</p>',
    'roles': ['Data Engineer', 'Platform Engineer'],
    'outcomes': ['A tested model of job dependency rules.', 'An expectations policy.',
                 'A monitoring checklist for lakehouse jobs.'],
    'concepts': {
        'simple': '''
<ul>
<li><strong>Jobs</strong> run tasks (notebooks, Python, SQL, pipelines) in a dependency graph on a schedule or
trigger.</li>
<li><strong>Retries</strong> re-run a failed task up to a set number of times; good for transient errors.</li>
<li><strong>Run if</strong> decides whether a task runs given its dependencies' results. The default is
<em>All succeeded</em>.</li>
<li><strong>Expectations</strong> are data quality rules in Lakeflow pipelines: <em>warn</em> keeps bad rows and
counts them (the default), <em>drop</em> removes them, <em>fail</em> stops the update.</li>
</ul>''',
        'intermediate': '''
<p><strong>Run if conditions</strong>: All succeeded, At least one succeeded, None failed, All done, At least one
failed and All failed. When the condition is not met, the first three mark the task <em>Upstream failed</em>; the last
two mark it <em>Excluded</em>. All done is always met.</p>
<p>In the lab, <code>build_silver</code> fails once and succeeds on retry; <code>gold_stock</code> fails.
<code>publish_dashboards</code> (All succeeded) becomes Upstream failed; <code>alert_on_call</code> (At least one
failed) runs; <code>write_run_log</code> (All done) runs regardless.</p>
<p><strong>Expectations in the lab</strong>: <code>valid_id</code> with drop removes one row;
<code>positive_amount</code> and <code>has_country</code> with warn keep their rows and count them; written 3 of 4.
Setting positive_amount to fail stops the update on order 2.</p>''',
        'advanced': '''
<p><strong>Repair runs</strong> re-run only the unsuccessful tasks and the tasks that depend on them, each from the
beginning. In the lab, after fixing <code>gold_stock</code>, the repair keeps three tasks from the first run, re-runs
gold_stock, publish_dashboards and write_run_log, and evaluates alert_on_call again, which is now Excluded because
nothing failed. Because tasks run again from the start, each must be idempotent (MERGE or overwrite by partition, not
blind appends).</p>
<p><strong>Predictive optimisation</strong> runs OPTIMIZE, VACUUM and ANALYZE automatically for Unity Catalog
managed tables, and is enabled by default. External tables still need scheduled maintenance.</p>
<p><strong>Choosing an expectation action</strong>: <em>fail</em> for rules whose violation means the input is wrong
as a whole (a key column missing everywhere); <em>drop</em> for rows that cannot be used and can be recovered from
bronze; <em>warn</em> for rules you are still learning about. Monitor warn counts, or warn becomes ignore.</p>''',
        'architect': '''
<p><strong>Signals for every production job</strong>: run outcome and duration against a baseline; tasks Upstream
failed or Excluded (silent skips); retries used (rising retries predict failures); expectation failure counts per
rule; freshness of each gold table; and cost per run from <code>system.billing.usage</code>.</p>
<p><strong>Design rules</strong>: idempotent tasks so retries and repairs are safe; an explicit alert task with
At least one failed or a job-level failure notification; a run log task with All done; schedules that do not overlap
with the job's own previous run; and managed tables so predictive optimisation handles upkeep.</p>''',
    },
    'diagrams': [
        {
            'id': 'job-graph',
            'title': 'The nightly job after the first run',
            'caption': 'From the lab: gold_stock failed, so dashboards are Upstream failed, the alert runs and the log '
                       'runs.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="jg-t jg-d" class="dg">
<title id="jg-t">Job task graph and outcomes</title>
<desc id="jg-d">ingest_bronze then build_silver succeed. build_silver feeds gold_sales, which succeeds, and gold_stock, which fails. Both gold tasks feed publish_dashboards, marked Upstream failed; alert_on_call, which runs because at least one failed; and write_run_log, which runs because all are done.</desc>
<g class="dg-acc"><rect x="10" y="85" width="110" height="40" rx="4"/><rect x="140" y="85" width="110" height="40" rx="4"/><rect x="280" y="40" width="110" height="40" rx="4"/></g>
<rect class="dg-warn" x="280" y="130" width="110" height="40" rx="4"/>
<rect class="dg-warn" x="430" y="15" width="200" height="40" rx="4"/>
<g class="dg-acc"><rect x="430" y="85" width="200" height="40" rx="4"/><rect x="430" y="155" width="200" height="40" rx="4"/></g>
<g class="dg-txt"><text x="20" y="110">ingest</text><text x="150" y="110">silver</text><text x="290" y="65">gold_sales</text><text x="290" y="155">gold_stock</text>
<text x="440" y="40">publish</text><text x="440" y="110">alert_on_call</text><text x="440" y="180">write_run_log</text></g>
<g class="dg-mut"><text x="530" y="40">Upstream failed</text><text x="150" y="145">retry 2</text><text x="290" y="195">Failed</text></g>
<g class="dg-line"><line x1="120" y1="105" x2="140" y2="105"/><line x1="250" y1="105" x2="280" y2="60"/><line x1="250" y1="105" x2="280" y2="150"/>
<line x1="390" y1="60" x2="430" y2="35"/><line x1="390" y1="150" x2="430" y2="105"/><line x1="390" y1="150" x2="430" y2="175"/></g>
</svg>''',
        },
        {
            'id': 'run-if',
            'title': 'Run if outcomes when the condition is not met',
            'caption': 'Two different labels for a task that did not run: worth telling apart in monitoring.',
            'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="ri-t ri-d" class="dg">
<title id="ri-t">Run if unmet outcomes</title>
<desc id="ri-d">All succeeded, At least one succeeded and None failed give Upstream failed when unmet. At least one failed and All failed give Excluded when unmet. All done is always met.</desc>
<rect class="dg-warn" x="10" y="15" width="620" height="36" rx="3"/>
<rect class="dg-box" x="10" y="60" width="620" height="36" rx="3"/>
<rect class="dg-acc" x="10" y="105" width="620" height="36" rx="3"/>
<g class="dg-txt"><text x="20" y="38">All succeeded, At least one succeeded, None failed: Upstream failed</text>
<text x="20" y="83">At least one failed, All failed: Excluded</text>
<text x="20" y="128">All done: always runs</text></g>
</svg>''',
        },
        {
            'id': 'expectations',
            'title': 'warn, drop and fail on the same four orders',
            'caption': 'From the lab: drop removes one row, warn keeps and counts, fail stops the update.',
            'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="ex-t ex-d" class="dg">
<title id="ex-t">Expectation actions</title>
<desc id="ex-d">Four orders enter. valid_id with drop removes the order with no id. positive_amount and has_country with warn keep their rows and count one failure each. Three rows are written. If positive_amount were set to fail, the update would stop.</desc>
<rect class="dg-box" x="10" y="50" width="110" height="50" rx="4"/>
<g class="dg-txt"><text x="22" y="80">4 orders</text></g>
<g class="dg-acc"><rect x="160" y="10" width="300" height="36" rx="3"/><rect x="160" y="57" width="300" height="36" rx="3"/></g>
<rect class="dg-warn" x="160" y="104" width="300" height="36" rx="3"/>
<g class="dg-txt"><text x="170" y="33">valid_id, drop: 1 removed</text><text x="170" y="80">2 rules, warn: kept, 1 each</text><text x="170" y="127">positive_amount, fail: stops</text></g>
<rect class="dg-box" x="500" y="50" width="130" height="50" rx="4"/>
<g class="dg-txt"><text x="512" y="80">3 written</text></g>
<g class="dg-line"><line x1="120" y1="75" x2="160" y2="75"/><line x1="460" y1="75" x2="500" y2="75"/></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Predict task outcomes, a repair run and expectation results, then check them against a tested '
                'model.',
        'setup': '<p>Python 3.10 or later. No Databricks account needed. '
                 'Part 2 also needs Java 8, 11 or 17, PySpark 3.5 and <code>pip install delta-spark==3.2.0</code>.</p>',
        'steps': [
            '<strong>Read</strong> <code>TASKS</code> in <code>ops_lab.py</code>.',
            '<strong>Predict</strong> each task\'s status when build_silver fails once and gold_stock always '
            'fails.',
            '<strong>Predict</strong> which tasks the repair run re-runs.',
            '<strong>Run</strong> <code>python ops_lab.py</code> and compare.',
            '<strong>Change</strong> alert_on_call to All failed and run again.',
            '<strong>Run</strong> <code>python -m unittest test_ops.py</code>.',
            '<strong>Part 2, operate a real pipeline</strong>: run <code>python nightly_lab.py</code>. Silver fails after its MERGE has committed, the retry must not duplicate rows, and a file that is half bad must not reach gold. Answer from the run log table which steps needed help.',
        ],
        'code': [
            {'title': 'ops.py', 'lang': 'python', 'status': 'tested', 'file': 'ops_model/ops.py'},
            {'title': 'ops_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'ops_model/ops_lab.py',
             'output': 'ops_model/ops_lab'},
            {'title': 'test_ops.py', 'lang': 'python', 'status': 'tested', 'file': 'ops_model/test_ops.py'},
            {'title': 'Part 2, nightly_lab.py: a job with a run log, retries and a quality gate', 'lang': 'python', 'status': 'tested',
             'file': 'lakehouse_pipeline/nightly_lab.py',
             'output': 'lakehouse_pipeline/nightly_lab'},
            {'title': 'Part 2, pipeline.py: the steps it runs', 'lang': 'python', 'status': 'tested',
             'file': 'lakehouse_pipeline/pipeline.py'},
            {'title': 'Part 2, test_pipeline.py', 'lang': 'python', 'status': 'tested',
             'file': 'lakehouse_pipeline/test_pipeline.py'},
            {'title': 'Expectations in a Lakeflow pipeline', 'lang': 'python', 'status': 'illustrative',
             'src': '''from pyspark import pipelines as dp

@dp.table
@dp.expect_or_drop("valid_id", "id IS NOT NULL")
@dp.expect("positive_amount", "amount > 0")
@dp.expect("has_country", "country IS NOT NULL")
def silver_orders():
    return spark.readStream.table("bronze_orders")'''},
            {'title': 'The same in SQL', 'lang': 'sql', 'status': 'illustrative',
             'src': '''CREATE OR REFRESH STREAMING TABLE silver_orders (
  CONSTRAINT valid_id EXPECT (id IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT positive_amount EXPECT (amount > 0),
  CONSTRAINT has_country EXPECT (country IS NOT NULL)
) AS SELECT * FROM STREAM(bronze_orders);'''},
        ],
        'verify': '''<ul>
<li>First run: build_silver Succeeded after 2 attempts; gold_stock Failed; publish_dashboards Upstream failed;
alert_on_call and write_run_log Succeeded.</li>
<li>Repair: three tasks kept; gold_stock, publish_dashboards and write_run_log ran again; alert_on_call
Excluded.</li>
<li>Expectations: 3 of 4 written; one failure counted per rule; fail stops on order 2.</li>
<li>Part 2: night 2 succeeds on the second attempt with correct totals; night 3 stops at the quality gate and gold keeps the previous day; the rerun publishes it.</li>
</ul>''',
        'extend': '''<ul>
<li>Add task durations and a timeout to the model.</li>
<li>Add a freshness check task that fails if a gold table was not updated today.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-silent-skip',
            'title': 'Dashboards stale, no alert',
            'industry': 'Retail', 'kind': 'Incident',
            'context': 'A gold task failed overnight; dashboards were a day old by morning.',
            'architecture': 'Job with publish task (All succeeded) and no failure notification.',
            'volume': 'Illustrative.',
            'problem': 'Nobody was told.',
            'symptoms': '<ul><li>publish task Upstream failed.</li><li>No alert.</li></ul>',
            'impact': 'Decisions made on stale data.',
            'investigation': '<ol><li>Run history.</li></ol>',
            'root_cause': 'No alert path for failures.',
            'mitigation': 'Manual re-run.',
            'solution': 'An alert task with At least one failed plus job failure notifications, and a freshness '
                        'check on gold tables.',
            'steps': '<ol><li>Alert task.</li><li>Notifications.</li><li>Freshness check.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'The lab\'s first run',
                     'src': 'publish_dashboards   All succeeded          Upstream failed  attempts -\n'
                            'alert_on_call        At least one failed    Succeeded        attempts 1'},
            'alternatives': '<ul><li>External monitoring.</li></ul>',
            'tradeoffs': 'More tasks.',
            'validation': 'Test failure triggers alert.',
            'monitoring': 'Upstream failed counts.',
            'interview': '"Skipped tasks are silent; build an explicit alert path."',
        },
        {
            'id': 'sc-repair-dupes',
            'title': 'Duplicates after a repair',
            'industry': 'Banking', 'kind': 'Data quality',
            'context': 'A repair run re-ran a task that appended to a table.',
            'architecture': 'INSERT INTO without keys.',
            'volume': 'Illustrative.',
            'problem': 'Rows written twice.',
            'symptoms': '<ul><li>Totals doubled for one day.</li></ul>',
            'impact': 'Wrong reports.',
            'investigation': '<ol><li>Table history showed two appends.</li></ol>',
            'root_cause': 'Repair re-runs tasks from the beginning; the task was not idempotent.',
            'mitigation': 'Deleted the duplicate batch.',
            'solution': 'MERGE on keys or replace the day\'s partition.',
            'steps': '<ol><li>MERGE.</li><li>Test re-runs.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Idempotent day load',
                     'src': 'INSERT INTO silver.txn REPLACE WHERE txn_date = :d\nSELECT * FROM staged WHERE txn_date '
                            '= :d;'},
            'alternatives': '<ul><li>MERGE.</li></ul>',
            'tradeoffs': 'Slightly more complex writes.',
            'validation': 'Run twice, same result.',
            'monitoring': 'Row counts per day.',
            'interview': '"Retries and repairs re-run tasks; make every task idempotent."',
        },
        {
            'id': 'sc-fail-all',
            'title': 'One bad row stopped the pipeline',
            'industry': 'Telecoms', 'kind': 'Operations',
            'context': 'An expectation used fail for a minor rule.',
            'architecture': 'Lakeflow pipeline.',
            'volume': 'Illustrative.',
            'problem': 'The update stopped for a single row.',
            'symptoms': '<ul><li>Pipeline failed with the expectation name.</li></ul>',
            'impact': 'Hours of delay.',
            'investigation': '<ol><li>Reviewed expectation actions.</li></ol>',
            'root_cause': 'fail used for a row-level rule.',
            'mitigation': 'Changed to drop.',
            'solution': 'fail only for whole-input rules; drop or warn for row rules, with metrics monitored.',
            'steps': '<ol><li>Classify rules.</li><li>Monitor counts.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'The lab\'s fail',
                     'src': 'with positive_amount set to fail: update stopped - positive_amount failed on {...}'},
            'alternatives': '<ul><li>Quarantine table.</li></ul>',
            'tradeoffs': 'Bad rows possible downstream with warn.',
            'validation': 'No stops for row issues.',
            'monitoring': 'Failure counts per rule.',
            'interview': '"fail for broken inputs, drop for bad rows, warn while learning."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['runif'], 'format': 'Conceptual',
         'q': 'What is the default Run if condition?',
         'hint': 'Docs.', 'solution': 'All succeeded.', 'why': 'Safe default.', 'alternatives': 'Others.',
         'mistakes': 'Assuming All done.', 'interview': 'All succeeded.', 'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['expectations'], 'format': 'Multiple choice',
         'q': 'The default expectation action is:', 'options': ['warn', 'drop', 'fail', 'quarantine'], 'answer': 0,
         'hint': 'Docs.', 'solution': 'warn.', 'why': 'Keeps and counts.', 'alternatives': 'drop, fail.',
         'mistakes': 'Assuming drop.', 'interview': 'warn by default.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['retries'], 'format': 'Conceptual',
         'q': 'What kind of failure do retries help with?', 'hint': 'Transient.',
         'solution': 'Transient ones (network, throttling); not bad code.', 'why': 'Same input, same bug.',
         'alternatives': 'Fix code.', 'mistakes': 'High retries hiding bugs.', 'interview': 'Transient only.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['predictive'], 'format': 'Conceptual',
         'q': 'Which tables does predictive optimisation maintain?', 'hint': 'Managed.',
         'solution': 'Unity Catalog managed tables.', 'why': 'Databricks manages them.',
         'alternatives': 'Scheduled jobs for external.', 'mistakes': 'Expecting external coverage.',
         'interview': 'Managed only.', 'related': ['#concepts']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'What does this print with ops.py?', 'hint': 'Conditions.',
         'solution': "from ops import run_job\n"
                     "t = [('load', [], 'All succeeded', 1), ('report', ['load'], 'All succeeded', 0),\n"
                     "     ('cleanup', ['load'], 'All done', 0)]\n"
                     "print(run_job(t, lambda n, a: n != 'load'))",
         'output': "({'load': 'Failed', 'report': 'Upstream failed', 'cleanup': 'Succeeded'}, "
                   "{'load': 2, 'report': 0, 'cleanup': 1})",
         'why': 'One retry, then failure.', 'alternatives': 'Not applicable.', 'mistakes': 'Forgetting retries.',
         'interview': 'Trace the graph.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['runif'], 'format': 'Scenario',
         'q': 'An alert task uses At least one failed and nothing failed. What is its status?',
         'hint': 'Unmet.', 'solution': 'Excluded.', 'why': 'Documented label.', 'alternatives': 'Not applicable.',
         'mistakes': 'Expecting Upstream failed.', 'interview': 'Excluded.', 'related': ['#diagrams']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['repair'], 'format': 'Conceptual',
         'q': 'What does a repair run re-run?', 'hint': 'Lab section 2.',
         'solution': 'Unsuccessful tasks and the tasks that depend on them, from the beginning.',
         'why': 'Avoid redoing good work.', 'alternatives': 'Full re-run.', 'mistakes': 'Assuming resume.',
         'interview': 'Failed plus dependants.', 'related': ['#lab']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['expectations'], 'format': 'SQL',
         'q': 'Write a constraint that drops rows with a null id.',
         'hint': 'ON VIOLATION.', 'solution': 'CONSTRAINT valid_id EXPECT (id IS NOT NULL) ON VIOLATION DROP ROW',
         'output': 'Rows with a null id are not written; the failing count is recorded for valid_id.',
         'why': 'Row-level rule.', 'alternatives': 'warn.', 'mistakes': 'FAIL UPDATE for row rules.',
         'interview': 'DROP ROW.', 'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['idempotency'], 'format': 'Debugging',
         'q': 'After a repair, a table has duplicate rows. Why?', 'hint': 'From the beginning.',
         'solution': 'The re-run task appended again; it was not idempotent.', 'why': 'Repairs re-run tasks.',
         'alternatives': 'MERGE or REPLACE WHERE.', 'mistakes': 'Blind appends.', 'interview': 'Idempotent tasks.',
         'related': ['#scenarios']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Design the alerting for a nightly job.', 'hint': 'Paths.',
         'solution': 'Job failure notifications, an alert task with At least one failed, a run log with All done, '
                     'and gold freshness checks.',
         'why': 'Failures and skips both visible.', 'alternatives': 'External monitor.',
         'mistakes': 'Only success notifications.', 'interview': 'Explicit alert path.',
         'related': ['#scenarios']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['expectations'], 'format': 'Technology selection',
         'q': 'warn, drop or fail for "the file has zero rows"?', 'hint': 'Whole input.',
         'solution': 'fail (or a check task that fails): the input as a whole is wrong.', 'why': 'Not a row issue.',
         'alternatives': 'Alert only.', 'mistakes': 'warn and continue.', 'interview': 'Whole-input rules fail.',
         'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['maintenance'], 'format': 'Configuration',
         'q': 'Which tables still need scheduled OPTIMIZE and VACUUM?', 'hint': 'Predictive optimisation scope.',
         'solution': 'External tables and any table where predictive optimisation is disabled.',
         'why': 'Scope.', 'alternatives': 'Convert to managed.', 'mistakes': 'Assuming all covered.',
         'interview': 'Check scope.', 'related': ['lakehouse-databricks/optimize-vacuum-clustering']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['signals'], 'format': 'Open-ended',
         'q': 'List the monitoring signals for a production lakehouse job.', 'hint': 'Architect concepts.',
         'solution': 'Outcome, duration against baseline, skipped tasks, retries used, expectation counts, gold '
                     'freshness, cost per run.',
         'why': 'Cover failure, quality, timeliness and cost.', 'alternatives': 'Status only.',
         'mistakes': 'No freshness check.', 'interview': 'Four kinds of signal.', 'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['retries'], 'format': 'Scenario',
         'q': 'Retries per run have risen over a month though runs succeed. What do you do?',
         'hint': 'Leading signal.', 'solution': 'Investigate: rising retries usually precede failures (throttling, '
                                               'growing data, unstable source).',
         'why': 'Hidden degradation.', 'alternatives': 'Raise retries.', 'mistakes': 'Ignoring it.',
         'interview': 'Retries are a signal.', 'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['cost'], 'format': 'SQL',
         'q': 'Write a query for DBUs per job from system.billing.usage.', 'hint': 'usage_metadata.',
         'solution': 'SELECT usage_metadata.job_id, sum(usage_quantity) AS dbus FROM system.billing.usage WHERE '
                     'usage_metadata.job_id IS NOT NULL GROUP BY 1 ORDER BY dbus DESC;',
         'output': 'One row per job with its total DBUs, largest first.',
         'why': 'Cost per job.', 'alternatives': 'Tags.', 'mistakes': 'Ignoring corrections in record_type.',
         'interview': 'Cost is a signal.', 'related': ['lakehouse-databricks/lakehouse-security-cost']},
    ],
    'mistakes': [
        {'title': 'No alert path', 'why': 'Skipped tasks are silent.', 'detect': 'Stale dashboards.',
         'instead': 'Alert task and notifications.', 'caveat': 'None.'},
        {'title': 'Non-idempotent tasks', 'why': 'Retries and repairs duplicate.', 'detect': 'Duplicates.',
         'instead': 'MERGE or REPLACE WHERE.', 'caveat': 'None.'},
        {'title': 'fail for row rules', 'why': 'One row stops everything.', 'detect': 'Frequent stops.',
         'instead': 'drop or warn.', 'caveat': 'None.'},
        {'title': 'warn without monitoring', 'why': 'Becomes ignore.', 'detect': 'Rising counts unseen.',
         'instead': 'Alert on counts.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Operational choices.',
        'rows': [
            ('Publish only when all inputs are good', 'All succeeded', 'Default.'),
            ('Alert on failure', 'At least one failed', 'Excluded otherwise.'),
            ('Always log', 'All done', 'Always runs.'),
            ('Bad row, recoverable', 'drop', 'Counted.'),
            ('Broken input', 'fail', 'Stops the update.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'All done is met:', 'options': ['Always', 'Only on success', 'Only on failure', 'Never'],
             'answer': 0, 'explain': 'Always met.', 'topic': 'Run if'},
            {'q': 'Unmet All succeeded gives:', 'options': ['Upstream failed', 'Excluded', 'Skipped', 'Failed'],
             'answer': 0, 'explain': 'Documented.', 'topic': 'Run if'},
            {'q': 'A repair run re-runs:', 'options': ['Unsuccessful tasks and dependants', 'All tasks',
                                                       'Only the first task', 'Nothing'],
             'answer': 0, 'explain': 'Documented.', 'topic': 'Repair'},
            {'q': 'drop expectations:', 'options': ['Remove failing rows and count them', 'Stop the update',
                                                    'Keep rows', 'Delete the table'],
             'answer': 0, 'explain': 'Row-level.', 'topic': 'Expectations'},
            {'q': 'Predictive optimisation runs:', 'options': ['OPTIMIZE, VACUUM and ANALYZE', 'Only VACUUM',
                                                               'MERGE', 'Backups'],
             'answer': 0, 'explain': 'Documented.', 'topic': 'Maintenance'},
            {'q': 'Tasks should be:', 'options': ['Idempotent', 'Append-only', 'Manual', 'Untested'],
             'answer': 0, 'explain': 'Retries and repairs.', 'topic': 'Design'},
        ],
        'assignment': '<p>Design a nightly job graph with Run if conditions, retries, an alert path and '
                      'expectations; extend the model with durations and a freshness check, and test it.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: design 4, model 3, tests 3. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Default Run if: All succeeded.', 'Unmet: Upstream failed or Excluded.',
                  'Repair: failed plus dependants, from the start.', 'Expectations: warn, drop, fail.',
                  'Predictive optimisation: managed tables.', 'Idempotent tasks.'],
        'terms': [('Run if', 'Task condition on dependencies.'), ('Repair run', 'Re-run of failed tasks.'),
                  ('Expectation', 'Data quality rule.'), ('Predictive optimisation', 'Automatic table upkeep.'),
                  ('Upstream failed', 'Not run: condition unmet.'), ('Excluded', 'Not run: failure condition '
                                                                                  'unmet.')],
        'configs': [('Run if', 'All succeeded', 'Task condition'), ('Retries', '0', 'Transient failures'),
                    ('ON VIOLATION', 'warn', 'Expectation action'),
                    ('Predictive optimisation', 'Enabled by default', 'Managed table upkeep')],
        'practices': ['Alert task.', 'Idempotent writes.', 'Monitor expectation counts.', 'Freshness checks.'],
        'talking': ['Skips are silent.', 'Repairs re-run from the start.', 'fail for inputs, drop for rows.'],
    },
    'references': [
        {'title': 'Databricks documentation: Configure task dependencies (Run if)',
         'url': 'https://docs.databricks.com/aws/en/jobs/run-if', 'version': 'current',
         'note': 'Conditions and outcomes.'},
        {'title': 'Databricks documentation: Repair job failures',
         'url': 'https://docs.databricks.com/aws/en/jobs/repair-job-failures', 'version': 'current',
         'note': 'What a repair re-runs.'},
        {'title': 'Databricks documentation: Manage data quality with pipeline expectations',
         'url': 'https://docs.databricks.com/aws/en/ldp/expectations', 'version': 'current',
         'note': 'warn, drop and fail.'},
        {'title': 'Databricks documentation: Predictive optimization',
         'url': 'https://docs.databricks.com/aws/en/optimizations/predictive-optimization', 'version': 'current',
         'note': 'Scope and operations.'},
    ],
}
