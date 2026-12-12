"""Chapter: Databricks compute (Module 4, Modern Data Lakehouse and Databricks).

Written from the Databricks documentation on compute (all-purpose and jobs compute, pools, serverless compute, SQL
warehouses, access modes); explanations, code, examples and diagrams are original. Databricks is a paid platform and
is not used by this course's tests: the lab is a tested cost-and-delay model in tools/course_code/compute_model, and
Databricks configuration examples are marked illustrative.
"""

CHAPTER = {
    'slug': 'databricks-compute',
    'title': 'Databricks Compute: Job, All-Purpose, Serverless and SQL Warehouses',
    'description': 'What each kind of Databricks compute is for, how it is billed and started, and how to choose '
                   'between them with a model of idle time, start-up delay and rate.',
    'level': 'I',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Databricks documentation as of December 2026 (features and names change; check your cloud\'s '
                'documentation). Model tested with Python 3.10.',
    'lab_minutes': 35,
    'prerequisites': ['Data Lake, Data Warehouse and Lakehouse (this module).'],
    'objectives': [
        'Describe all-purpose compute, jobs compute, pools, serverless compute and SQL warehouses.',
        'Explain how auto-termination, start-up time and per-minute rate combine into cost and delay.',
        'Model a day of workload under each choice from assumptions you control.',
        'Choose access modes and policies that keep compute governed.',
        'Recognise the common cost mistakes: interactive clusters running jobs and long idle timeouts.',
    ],
    'why': '<p>Most Databricks bills are decided less by how fast queries run than by what compute is running when '
           'nobody is using it, and by which kind of compute a workload lands on. A scheduled job on an interactive '
           'cluster that never shuts down can cost many times the same job on jobs compute.</p>'
           '<p>Databricks prices differ by cloud, region, tier and contract, so this chapter does not quote prices. '
           'The lab is a small model: you enter rates and start-up times from your own account, and it shows billed '
           'time and delay for a day of runs.</p>',
    'roles': ['Data Engineer', 'Platform Engineer', 'FinOps Analyst'],
    'outcomes': ['A compute choice for each workload type.', 'A tested cost-and-delay model.',
                 'A checklist of compute policies.'],
    'concepts': {
        'simple': '''
<ul>
<li><strong>All-purpose compute</strong>: a cluster people attach notebooks to. It stays up until it has been idle for
its auto-termination time, and it is billed while it is up.</li>
<li><strong>Jobs compute</strong>: a cluster created for one job run and terminated when the run ends. Databricks
generally prices it below all-purpose compute.</li>
<li><strong>Pools</strong>: a set of idle, ready instances that clusters can take from, so they start faster. Idle
pool instances cost cloud instance time but no DBUs.</li>
<li><strong>Serverless compute</strong> (for notebooks, jobs and pipelines): Databricks runs the machines; it starts
quickly and you pay for use, with the cloud instances included in its rate.</li>
<li><strong>SQL warehouses</strong>: compute for SQL and BI tools, in serverless, pro and classic types, with
auto-stop.</li>
<li><strong>DBU</strong> (Databricks Unit): the unit Databricks bills in; the rate per DBU depends on compute type,
tier and cloud.</li>
</ul>''',
        'intermediate': '''
<p><strong>The model's day</strong> (14 runs, 214 minutes of work; assumed relative rates all-purpose 1.0, jobs 0.5,
serverless 0.8 per minute; start-up 5 minutes classic, 1 from a pool, 0.5 serverless):</p>
<ul>
<li>All-purpose, 120-minute auto-termination: 1,452.0 units billed, because the cluster never stops between
two-hourly runs. Only 1 run waits for start-up.</li>
<li>All-purpose, 10-minute auto-termination: 397.0 units, but 12 runs wait 5 minutes each.</li>
<li>Jobs compute, new cluster per run: 142.0 units; every run waits 5 minutes (70 minutes in total).</li>
<li>Jobs compute from a warm pool: 114.0 units, 14 minutes of waiting, plus 2,880 idle instance-minutes billed by
the cloud provider.</li>
<li>Serverless jobs: 176.8 units and 7 minutes of waiting.</li>
</ul>
<p>Change the assumptions and the ranking can change; the structure does not: idle time dominates all-purpose
cost, start-up dominates jobs compute delay, and pools trade cloud instance cost for faster starts.</p>''',
        'advanced': '''
<p><strong>Access modes.</strong> With Unity Catalog, classic compute runs in an access mode that decides who can use
it and how isolation works: <em>standard</em> (formerly shared) lets several users share a cluster with
isolation between them; <em>dedicated</em> (formerly single user) is assigned to one user or group. Some workloads
need dedicated access, for example certain machine learning libraries and low-level RDD APIs; check the current
limitations list.</p>
<p><strong>Policies.</strong> Compute policies limit what users can create: maximum size, allowed instance types,
mandatory auto-termination, required tags. Policies are the main control against runaway cost, because most waste
comes from settings nobody reviewed.</p>
<p><strong>Autoscaling and spot.</strong> Autoscaling adds and removes workers between a minimum and maximum; it helps
uneven workloads and hurts short, steady ones that pay the scaling delay. Spot (preemptible) instances lower cost for
workers; keep the driver on on-demand capacity so a reclaimed instance does not kill the job.</p>
<p><strong>SQL warehouses.</strong> Serverless warehouses start in seconds and suit bursty BI; classic and pro run in
your account. Size by concurrency and query complexity, and set auto-stop: an idle warehouse is the BI version of an
idle all-purpose cluster.</p>''',
        'architect': '''
<p><strong>A default mapping.</strong> Scheduled production jobs on jobs compute or serverless jobs; interactive
development on small all-purpose clusters with short auto-termination, or serverless notebooks; BI on SQL warehouses;
streaming on jobs compute that runs continuously. Every exception should be written down with its reason.</p>
<p><strong>Govern with tags.</strong> Require tags (team, cost centre, environment) through policies, and report cost
by tag from the billing system tables (see the security and cost chapter). Untagged spend is unmanaged spend.</p>
<p><strong>Decide with your numbers.</strong> Serverless removes start-up waiting and idle cost but has its own rate;
whether it is cheaper depends on how much idle time and start-up your classic compute really has. Measure a month,
put the figures into the lab's model, and decide per workload.</p>''',
    },
    'diagrams': [
        {
            'id': 'compute-kinds',
            'title': 'Which compute for which work',
            'caption': 'A default mapping; exceptions should be recorded with their reasons.',
            'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="ck-t ck-d" class="dg">
<title id="ck-t">Compute types and workloads</title>
<desc id="ck-d">Interactive development maps to all-purpose compute with short auto-termination or serverless notebooks. Scheduled jobs map to jobs compute, pools or serverless jobs. BI and SQL map to SQL warehouses. Streaming maps to continuously running jobs compute.</desc>
<g class="dg-box"><rect x="10" y="20" width="200" height="38" rx="4"/><rect x="10" y="68" width="200" height="38" rx="4"/><rect x="10" y="116" width="200" height="38" rx="4"/><rect x="10" y="164" width="200" height="38" rx="4"/></g>
<g class="dg-txt"><text x="20" y="44">interactive development</text><text x="20" y="92">scheduled jobs</text><text x="20" y="140">BI and SQL</text><text x="20" y="188">streaming</text></g>
<g class="dg-acc"><rect x="270" y="20" width="360" height="38" rx="4"/><rect x="270" y="68" width="360" height="38" rx="4"/><rect x="270" y="116" width="360" height="38" rx="4"/><rect x="270" y="164" width="360" height="38" rx="4"/></g>
<g class="dg-txt"><text x="280" y="44">all-purpose (short idle timeout) or serverless</text><text x="280" y="92">jobs compute, pools, or serverless jobs</text><text x="280" y="140">SQL warehouses with auto-stop</text><text x="280" y="188">jobs compute, running continuously</text></g>
<g class="dg-line"><line x1="210" y1="39" x2="270" y2="39"/><line x1="210" y1="87" x2="270" y2="87"/><line x1="210" y1="135" x2="270" y2="135"/><line x1="210" y1="183" x2="270" y2="183"/></g>
</svg>''',
        },
        {
            'id': 'idle-cost',
            'title': 'Where all-purpose cost goes',
            'caption': 'From the lab\'s model: two-hourly runs keep a 120-minute auto-termination cluster up all day.',
            'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="ic-t ic-d" class="dg">
<title id="ic-t">Idle time on all-purpose compute</title>
<desc id="ic-d">A timeline of 24 hours. Short work blocks every two hours. With 120-minute auto-termination the cluster never stops, so the whole day is billed. With 10-minute auto-termination it stops between runs but every run waits for start-up.</desc>
<g class="dg-txt"><text x="10" y="40">120 min timeout</text><text x="10" y="100">10 min timeout</text></g>
<rect class="dg-warn" x="140" y="25" width="480" height="24" rx="3"/>
<g class="dg-acc"><rect x="140" y="25" width="5" height="24"/><rect x="180" y="25" width="5" height="24"/><rect x="220" y="25" width="5" height="24"/><rect x="260" y="25" width="5" height="24"/><rect x="300" y="25" width="5" height="24"/><rect x="340" y="25" width="5" height="24"/><rect x="380" y="25" width="5" height="24"/><rect x="420" y="25" width="5" height="24"/><rect x="460" y="25" width="5" height="24"/><rect x="500" y="25" width="5" height="24"/><rect x="540" y="25" width="5" height="24"/><rect x="580" y="25" width="5" height="24"/></g>
<g class="dg-acc"><rect x="140" y="85" width="12" height="24"/><rect x="180" y="85" width="12" height="24"/><rect x="220" y="85" width="12" height="24"/><rect x="260" y="85" width="12" height="24"/><rect x="300" y="85" width="12" height="24"/><rect x="340" y="85" width="12" height="24"/><rect x="380" y="85" width="12" height="24"/><rect x="420" y="85" width="12" height="24"/><rect x="460" y="85" width="12" height="24"/><rect x="500" y="85" width="12" height="24"/><rect x="540" y="85" width="12" height="24"/><rect x="580" y="85" width="12" height="24"/></g>
<g class="dg-mut"><text x="140" y="70">billed all day: 1,452 units</text><text x="140" y="130">billed 397 units; 12 runs wait 5 minutes</text></g>
</svg>''',
        },
        {
            'id': 'trade-offs',
            'title': 'The three levers',
            'caption': 'Every compute choice trades idle cost, start-up delay and rate against each other.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="to-t to-d" class="dg">
<title id="to-t">Compute trade-offs</title>
<desc id="to-d">Idle cost is high for all-purpose with long timeouts. Start-up delay is high for new jobs clusters and low for pools and serverless. Rate per unit differs by compute type.</desc>
<g class="dg-box"><rect x="10" y="20" width="190" height="130" rx="4"/><rect x="225" y="20" width="190" height="130" rx="4"/><rect x="440" y="20" width="190" height="130" rx="4"/></g>
<g class="dg-txt"><text x="22" y="46">idle cost</text><text x="237" y="46">start-up delay</text><text x="452" y="46">rate per minute</text></g>
<g class="dg-mut"><text x="22" y="74">long auto-termination</text><text x="22" y="94">idle SQL warehouses</text><text x="22" y="114">idle pool instances</text>
<text x="237" y="74">new jobs cluster: high</text><text x="237" y="94">pool: lower</text><text x="237" y="114">serverless: lowest</text>
<text x="452" y="74">jobs below all-purpose</text><text x="452" y="94">serverless: own rate</text><text x="452" y="114">Photon: own rate</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Model a day of scheduled runs under five compute choices and explain the differences.',
        'setup': '<p>Python 3.10 or later. No Databricks account needed. All rates and start-up times are '
                 'assumptions at the top of <code>compute_lab.py</code>.</p>',
        'steps': [
            '<strong>Read</strong> <code>RUNS</code> and the assumptions in <code>compute_lab.py</code>.',
            '<strong>Predict</strong> which choice bills least and which delays runs most.',
            '<strong>Run</strong> <code>python compute_lab.py</code>.',
            '<strong>Replace</strong> the assumptions with figures from your own account (or published list '
            'prices for your cloud and region) and rerun.',
            '<strong>Run</strong> <code>python -m unittest test_compute.py</code>.',
        ],
        'code': [
            {'title': 'compute.py', 'lang': 'python', 'status': 'tested', 'file': 'compute_model/compute.py'},
            {'title': 'compute_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'compute_model/compute_lab.py',
             'output': 'compute_model/compute_lab'},
            {'title': 'test_compute.py', 'lang': 'python', 'status': 'tested',
             'file': 'compute_model/test_compute.py'},
            {'title': 'A job task on jobs compute (Jobs API, abridged)', 'lang': 'json', 'status': 'illustrative',
             'src': '''{
  "name": "nightly_sales",
  "job_clusters": [{
    "job_cluster_key": "etl",
    "new_cluster": {
      "spark_version": "<runtime version>",
      "node_type_id": "<instance type>",
      "autoscale": {"min_workers": 2, "max_workers": 8},
      "custom_tags": {"team": "sales", "env": "prod"}
    }
  }],
  "tasks": [{"task_key": "build_gold", "job_cluster_key": "etl",
             "notebook_task": {"notebook_path": "/Repos/etl/build_gold"}}]
}'''},
        ],
        'verify': '''<ul>
<li>All-purpose with 120-minute auto-termination: 1,452.0 units, 1 run delayed.</li>
<li>Jobs compute: 142.0 units, 14 runs delayed, 70 minutes of delay in total.</li>
<li>Warm pool: 114.0 units and 2,880 idle instance-minutes.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a model for a SQL warehouse with auto-stop serving dashboard queries.</li>
<li>Make the pool size depend on peak concurrency and see when it pays off.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-job-on-interactive',
            'title': 'Nightly jobs on the team\'s interactive cluster',
            'industry': 'Retail', 'kind': 'Cost incident',
            'context': 'Jobs were pointed at a shared all-purpose cluster "to save start-up time".',
            'architecture': 'One all-purpose cluster with a 4-hour auto-termination.',
            'volume': 'Illustrative.',
            'problem': 'Monthly spend far above plan.',
            'symptoms': '<ul><li>The cluster was up around the clock.</li><li>Job usage billed at the all-purpose '
                        'rate.</li></ul>',
            'impact': 'Budget overrun; noisy-neighbour slowdowns for analysts.',
            'investigation': '<ol><li>Billing by SKU and job id.</li><li>Cluster uptime against job run time.'
                             '</li></ol>',
            'root_cause': 'Scheduled work on interactive compute with a long idle timeout.',
            'mitigation': 'Shortened auto-termination.',
            'solution': 'Jobs moved to jobs compute with a pool for the start-up-sensitive ones; policy requires '
                        'auto-termination of 30 minutes or less on all-purpose compute.',
            'steps': '<ol><li>Move jobs.</li><li>Add pool.</li><li>Policy.</li></ol>',
            'code': {'lang': 'json', 'status': 'illustrative', 'title': 'Policy fragment',
                     'src': '''{
  "autotermination_minutes": {"type": "range", "maxValue": 30},
  "custom_tags.team": {"type": "unlimited", "isOptional": false}
}'''},
            'alternatives': '<ul><li>Serverless jobs.</li></ul>',
            'tradeoffs': 'Start-up time on each run.',
            'validation': 'Cost per run before and after.',
            'monitoring': 'Jobs billed on all-purpose SKUs.',
            'interview': '"Scheduled work belongs on jobs compute; interactive clusters bill while idle."',
        },
        {
            'id': 'sc-sla-startup',
            'title': 'A five-minute SLA and a five-minute start-up',
            'industry': 'Logistics', 'kind': 'Design',
            'context': 'Frequent small jobs had to finish within minutes of their trigger.',
            'architecture': 'Jobs compute, new cluster per run.',
            'volume': 'Illustrative.',
            'problem': 'Start-up time used most of the SLA.',
            'symptoms': '<ul><li>Run duration mostly cluster start.</li></ul>',
            'impact': 'Missed SLAs.',
            'investigation': '<ol><li>Split run time into start-up and work.</li></ol>',
            'root_cause': 'Cluster creation on every run.',
            'mitigation': 'Batched triggers.',
            'solution': 'A warm pool sized for peak concurrency, or serverless jobs; compared with the model using '
                        'measured start-up times.',
            'steps': '<ol><li>Measure.</li><li>Model.</li><li>Choose.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'The lab\'s comparison',
                     'src': '''jobs compute, new cluster per run   delay 70.0 min over 14 runs
jobs compute from a warm pool       delay 14.0 min, plus idle instance minutes
serverless jobs                     delay  7.0 min'''},
            'alternatives': '<ul><li>One continuous streaming job.</li></ul>',
            'tradeoffs': 'Idle pool instances cost cloud time.',
            'validation': 'SLA met for a month.',
            'monitoring': 'Start-up time per run.',
            'interview': '"For short SLAs, start-up time is the problem; pools or serverless remove it."',
        },
        {
            'id': 'sc-untagged',
            'title': 'A third of spend with no owner',
            'industry': 'Banking', 'kind': 'Governance',
            'context': 'Finance asked which teams drove platform cost.',
            'architecture': 'Many workspaces, free-form cluster creation.',
            'volume': 'Illustrative.',
            'problem': 'Large share of usage without tags.',
            'symptoms': '<ul><li>"(untagged)" the largest line in cost reports.</li></ul>',
            'impact': 'No accountability.',
            'investigation': '<ol><li>Usage by custom tag in the billing system table.</li></ol>',
            'root_cause': 'Tags were optional.',
            'mitigation': 'Manual attribution by cluster name.',
            'solution': 'Policies that require team and environment tags on all compute.',
            'steps': '<ol><li>Policies.</li><li>Migrate users.</li><li>Report monthly.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Untagged usage',
                     'src': '''SELECT usage_date, sum(usage_quantity) AS dbus
FROM system.billing.usage
WHERE custom_tags['team'] IS NULL
GROUP BY usage_date ORDER BY usage_date;'''},
            'alternatives': '<ul><li>Workspace per team.</li></ul>',
            'tradeoffs': 'Friction for users.',
            'validation': 'Untagged share near zero.',
            'monitoring': 'Untagged spend per week.',
            'interview': '"Untagged spend is unmanaged spend; policies make tags mandatory."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['compute'], 'format': 'Conceptual',
         'q': 'What is the difference between all-purpose and jobs compute?',
         'hint': 'Lifetime.', 'solution': 'All-purpose compute is shared and interactive and stays up until idle for '
                                          'its timeout; jobs compute is created for one run and terminated after.',
         'why': 'Lifetime decides idle cost.', 'alternatives': 'Serverless.', 'mistakes': 'Running jobs on '
                                                                                            'all-purpose.',
         'interview': 'Interactive versus per-run.', 'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['pools'], 'format': 'Multiple choice',
         'q': 'Idle instances in a pool are billed as:',
         'options': ['DBUs and cloud instance time', 'Cloud instance time only', 'Nothing', 'DBUs only'],
         'answer': 1, 'hint': 'Documentation.', 'solution': 'Cloud instance time only.',
         'why': 'No DBUs while idle.', 'alternatives': 'None.', 'mistakes': 'Assuming pools are free.',
         'interview': 'Pools trade instance cost for start-up.', 'related': ['#concepts']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['warehouse'], 'format': 'Conceptual',
         'q': 'What is a SQL warehouse for?',
         'hint': 'BI.', 'solution': 'Running SQL queries from editors, dashboards and BI tools, with sizing for '
                                    'concurrency and auto-stop.',
         'why': 'Different workload from ETL.', 'alternatives': 'All-purpose clusters (worse fit).',
         'mistakes': 'No auto-stop.', 'interview': 'Warehouses for SQL.', 'related': ['#concepts']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['dbu'], 'format': 'Conceptual',
         'q': 'Why does this course not quote Databricks prices?',
         'hint': 'Variation.', 'solution': 'Rates differ by cloud, region, tier, compute type and contract, and '
                                           'change over time; use your own price sheet or list prices.',
         'why': 'Accuracy.', 'alternatives': 'None.', 'mistakes': 'Using old price blogs.',
         'interview': 'Model with your own numbers.', 'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using compute.py, what does an all-purpose cluster bill for runs (0, 10) and (30, 10) with rate 1.0, '
              'a 20-minute timeout and 5-minute start-up, and what are the delays?',
         'hint': 'It stays up between runs.',
         'solution': "from compute import all_purpose\n"
                     "r = all_purpose([(0, 10), (30, 10)], 1.0, 20, 5)\n"
                     "print(r['billed_units'], r['delays'])",
         'output': '60.0 [5, 0]',
         'why': '5 start-up + 10 + 15 idle + 10 + 20 idle tail.', 'alternatives': 'None.',
         'mistakes': 'Forgetting the idle tail.', 'interview': 'Idle is billed.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using compute.py, what do two runs of 10 and 20 minutes cost on jobs compute at 0.5 per minute with a '
              '5-minute start-up?',
         'hint': 'Start-up is billed too.',
         'solution': "from compute import per_run\n"
                     "print(per_run([(0, 10), (60, 20)], 0.5, 5)['billed_units'])",
         'output': '20.0', 'why': '0.5 x (15 + 25).', 'alternatives': 'None.',
         'mistakes': 'Ignoring start-up.', 'interview': 'Start-up is paid time.', 'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['policy'], 'format': 'Configuration',
         'q': 'Which three compute policy rules prevent most waste?',
         'hint': 'Idle, size, tags.', 'solution': 'A maximum auto-termination for all-purpose compute, limits on '
                                                  'size and instance types, and mandatory cost tags.',
         'why': 'Most waste is unreviewed settings.', 'alternatives': 'Budgets and alerts.',
         'mistakes': 'No policies.', 'interview': 'Policies are the cost control.', 'related': ['#scenarios']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['spot'], 'format': 'Scenario',
         'q': 'You use spot instances for a long job. Where should the driver run?',
         'hint': 'Reclamation.', 'solution': 'On on-demand capacity; losing the driver fails the job, while lost '
                                             'workers can be replaced.',
         'why': 'Resilience.', 'alternatives': 'All on-demand for strict SLAs.',
         'mistakes': 'Spot driver.', 'interview': 'Spot workers, on-demand driver.', 'related': ['#concepts']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['access'], 'format': 'Conceptual',
         'q': 'What decides between standard and dedicated access mode?',
         'hint': 'Sharing and features.', 'solution': 'Standard lets many users share compute with isolation; '
                                                      'dedicated is for one user or group and supports workloads '
                                                      'standard mode limits. Check the current limitations list.',
         'why': 'Governance and compatibility.', 'alternatives': 'Serverless.',
         'mistakes': 'Dedicated clusters shared informally.', 'interview': 'Access mode by workload.',
         'related': ['lakehouse-databricks/unity-catalog']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['autoscale'], 'format': 'Scenario',
         'q': 'When does autoscaling hurt?',
         'hint': 'Short, steady jobs.', 'solution': 'For short or steady workloads, the delay of adding workers and '
                                                    'the churn cost more than fixed sizing.',
         'why': 'Scaling is not instant.', 'alternatives': 'Fixed size.', 'mistakes': 'Autoscale everywhere.',
         'interview': 'Autoscale uneven workloads.', 'related': ['#concepts']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['serverless'], 'format': 'Technology selection',
         'q': 'How do you decide whether serverless jobs are cheaper for you?',
         'hint': 'Idle and start-up.', 'solution': 'Measure current billed time, idle and start-up per workload; '
                                                   'model it with serverless rates; compare per workload, not '
                                                   'overall.',
         'why': 'Depends on your idle time.', 'alternatives': 'Pools.', 'mistakes': 'Deciding from list rates '
                                                                                       'alone.',
         'interview': 'Model with measured numbers.', 'related': ['#lab']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['warehouse'], 'format': 'Architecture design',
         'q': 'BI usage peaks at 9 a.m. and is near zero at night. Configure the warehouse.',
         'hint': 'Auto-stop and scaling.', 'solution': 'Serverless or auto-scaling warehouse sized for peak '
                                                       'concurrency, short auto-stop, and query monitoring for slow '
                                                       'dashboards.',
         'why': 'Bursty load.', 'alternatives': 'Classic with schedules.', 'mistakes': 'Always-on large '
                                                                                         'warehouse.',
         'interview': 'Size for peak, stop when idle.', 'related': ['#concepts']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['strategy'], 'format': 'Architecture design',
         'q': 'Write the compute standard for a 200-person data organisation.',
         'hint': 'Default mapping plus governance.', 'solution': 'Workload-to-compute mapping, policies per persona, '
                                                                 'mandatory tags, maximum timeouts, pools or '
                                                                 'serverless for SLA jobs, monthly cost review by '
                                                                 'tag, and an exception process.',
         'why': 'Defaults prevent waste.', 'alternatives': 'Per-team freedom.', 'mistakes': 'No standard.',
         'interview': 'Defaults, policies, review.', 'related': ['lakehouse-databricks/lakehouse-security-cost']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['migration'], 'format': 'Scenario',
         'q': 'A team insists their jobs must run on all-purpose compute. How do you handle it?',
         'hint': 'Ask why.', 'solution': 'Find the real need (start-up time, libraries, debugging); meet it with '
                                         'pools, init scripts or a job cluster definition; show the cost difference '
                                         'with their own numbers.',
         'why': 'Solve the need, not the habit.', 'alternatives': 'Grant an exception with a review date.',
         'mistakes': 'Refusing without alternatives.', 'interview': 'Find the need.', 'related': ['#scenarios']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['finops'], 'format': 'Open-ended',
         'q': 'How would you show the board that compute spend is under control?',
         'hint': 'Unit cost.', 'solution': 'Cost per business unit of work (per pipeline run, per report, per GB '
                                           'processed) over time, untagged share, idle share, and savings from '
                                           'policy changes, all from billing tables.',
         'why': 'Totals alone hide growth.', 'alternatives': 'Budgets.', 'mistakes': 'Only total spend.',
         'interview': 'Unit economics.', 'related': ['lakehouse-databricks/lakehouse-security-cost']},
    ],
    'mistakes': [
        {'title': 'Scheduled jobs on all-purpose compute', 'why': 'Higher rate and idle time.',
         'detect': 'Job usage on all-purpose SKUs.', 'instead': 'Jobs compute or serverless.', 'caveat': 'None.'},
        {'title': 'Long auto-termination', 'why': 'Billed while idle.', 'detect': 'Uptime far above work time.',
         'instead': 'Short timeouts by policy.', 'caveat': 'Some start-up waiting.'},
        {'title': 'No auto-stop on warehouses', 'why': 'Idle BI compute.', 'detect': 'Warehouse up overnight.',
         'instead': 'Auto-stop.', 'caveat': 'First query waits.'},
        {'title': 'Optional tags', 'why': 'No accountability.', 'detect': 'Untagged spend.',
         'instead': 'Mandatory tags in policies.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Default compute by workload.',
        'rows': [
            ('Scheduled batch job', 'Jobs compute or serverless jobs', 'No idle time.'),
            ('Short SLA job', 'Pool-backed jobs compute or serverless', 'Faster start-up.'),
            ('Interactive development', 'Small all-purpose, short timeout, or serverless notebooks', 'Fast feedback.'),
            ('Dashboards and SQL', 'SQL warehouse with auto-stop', 'Concurrency.'),
            ('Continuous streaming', 'Jobs compute, always on', 'Predictable.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Jobs compute is:', 'options': ['Created per run and terminated after', 'Always on',
                                                  'Only for SQL', 'Shared by notebooks'],
             'answer': 0, 'explain': 'Per run.', 'topic': 'Compute'},
            {'q': 'All-purpose compute is billed:', 'options': ['While it is up, including idle time',
                                                               'Only while queries run', 'Per query',
                                                               'Never'],
             'answer': 0, 'explain': 'Up time.', 'topic': 'Cost'},
            {'q': 'Pools speed up:', 'options': ['Cluster start-up', 'Queries', 'Writes', 'Downloads'],
             'answer': 0, 'explain': 'Ready instances.', 'topic': 'Pools'},
            {'q': 'The best control against runaway compute settings is:', 'options': ['Compute policies',
                                                                                      'Training only',
                                                                                      'Bigger budgets',
                                                                                      'Fewer users'],
             'answer': 0, 'explain': 'Enforced limits.', 'topic': 'Governance'},
            {'q': 'On spot instances, keep this on on-demand:', 'options': ['The driver', 'All workers', 'Nothing',
                                                                           'Storage'],
             'answer': 0, 'explain': 'Driver loss fails the job.', 'topic': 'Spot'},
            {'q': 'Serverless is cheaper when:', 'options': ['Your measured idle and start-up time is high',
                                                            'Always', 'Never', 'Only for SQL'],
             'answer': 0, 'explain': 'Depends on your figures.', 'topic': 'Serverless'},
        ],
        'assignment': '<p>Export a month of usage for three workloads, put measured run times, start-up and rates '
                      'into the lab\'s model, and recommend compute for each with the expected change in cost and '
                      'delay.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: data 3, model 3, recommendation 4. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['All-purpose: interactive, billed while up.', 'Jobs compute: per run.',
                  'Pools: faster start, idle instance cost, no DBUs.', 'Serverless: fast start, own rate.',
                  'SQL warehouses: BI, auto-stop.', 'Policies and tags control cost.'],
        'terms': [('DBU', 'Databricks billing unit.'), ('Auto-termination', 'Idle time before a cluster stops.'),
                  ('Pool', 'Ready idle instances.'), ('Access mode', 'Sharing and isolation setting.'),
                  ('Compute policy', 'Rules on what compute users can create.'),
                  ('SQL warehouse', 'Compute for SQL and BI.')],
        'configs': [('autotermination_minutes', 'set by policy', 'Idle timeout'),
                    ('autoscale.min_workers / max_workers', '-', 'Autoscaling range'),
                    ('custom_tags', 'team, env', 'Cost attribution'),
                    ('instance_pool_id', '-', 'Use a pool'),
                    ('auto_stop_mins (warehouse)', 'short', 'Warehouse idle stop')],
        'practices': ['Jobs on jobs compute.', 'Short timeouts.', 'Mandatory tags.', 'Model with your numbers.'],
        'talking': ['Idle time drives cost.', 'Start-up drives delay.', 'Policies beat training.'],
    },
    'references': [
        {'title': 'Databricks documentation: Compute', 'url': 'https://docs.databricks.com/en/compute/index.html',
         'version': 'current', 'note': 'Compute types, access modes and configuration.'},
        {'title': 'Databricks documentation: Pool configuration reference',
         'url': 'https://docs.databricks.com/en/compute/pools.html', 'version': 'current',
         'note': 'Idle instances and billing.'},
        {'title': 'Databricks documentation: Serverless compute',
         'url': 'https://docs.databricks.com/en/compute/serverless/index.html', 'version': 'current',
         'note': 'Serverless for notebooks, jobs and pipelines.'},
        {'title': 'Databricks documentation: SQL warehouses',
         'url': 'https://docs.databricks.com/en/compute/sql-warehouse/index.html', 'version': 'current',
         'note': 'Warehouse types and sizing.'},
    ],
}
