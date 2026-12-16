"""Chapter: Observability and audit on AWS: CloudWatch metrics, alarms, logs, SLOs and CloudTrail (Module 11).

Original explanations, examples and diagrams. Tested code: tools/course_code/aws_observe (boto3 against moto for
CloudWatch and CloudWatch Logs; alarm rules and audit checks evaluated in Python). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'observability-audit',
    'title': 'Observability and Audit on AWS: Metrics, Alarms, Logs, SLOs and CloudTrail',
    'description': 'Freshness metrics and M-of-N alarms that ignore one-off spikes, data SLOs with error budgets, '
                   'structured logs, and audits of PII access.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10, boto3 1.34, moto 5.2.7. Behaviour checked against AWS documentation on 2026-12-16.',
    'lab_minutes': 40,
    'prerequisites': ['Cloud networking (this module).', 'Data observability and SLOs (Module 9).'],
    'objectives': [
        'Publish pipeline health metrics such as freshness to CloudWatch.',
        'Choose alarm rules (M of N datapoints) that catch outages without paging on one-off spikes.',
        'Measure a data SLO and its error budget.',
        'Write structured logs and query them by field.',
        'Audit access to sensitive data with CloudTrail data events.',
    ],
    'why': '<p>Calder Mutual\'s on-call engineers muted the claims pipeline alarm: it paged for every late batch, and most recovered on their own. Then a real outage went unnoticed for an hour. Separately, an auditor asked who had read claimant PII last quarter, and nobody could answer quickly.</p>'
           '<p>The lab sends 48 hours of five-minute freshness datapoints to CloudWatch (boto3 against moto) and tests alarm rules in Python. A one-datapoint rule fires 7 times, 6 of them false. A 3-of-5 rule fires once, 10 minutes into the outage. The 99% freshness SLO allowed 5.8 bad periods in 48 hours, and 18 were used. An audit of generated CloudTrail-style events finds a 2 a.m. read of 900 objects and an unexpected backfill role.</p>',
    'roles': ['Data Engineer', 'Platform Engineer', 'Data Architect'],
    'outcomes': ['A pipeline metric set.', 'An alarm policy.', 'An audit query set.'],
    'concepts': {
        'simple': ul(
            '<strong>Metrics</strong>: numbers over time, such as data age (freshness), rows loaded and failed rows.',
            '<strong>Alarms</strong>: rules on metrics that notify people or trigger actions.',
            '<strong>Logs</strong>: events from jobs; structured as JSON so you can search by field.',
            '<strong>SLO</strong>: a target such as "99% of five-minute periods have data under 60 minutes old".',
            '<strong>CloudTrail</strong>: a record of API calls, including who read which S3 objects when data events are on.'),
        'intermediate': '''
<p><strong>Measure what users feel.</strong> For data, that is freshness (age of the newest good data), completeness (rows against expected), and correctness (failed checks). Publish them as custom CloudWatch metrics with a dimension per pipeline; the lab writes 576 datapoints and reads them back unchanged.</p>
<p><strong>M of N alarms.</strong> A CloudWatch alarm evaluates the last <code>EvaluationPeriods</code> datapoints and fires when <code>DatapointsToAlarm</code> of them breach. In the lab: 1 of 1 fires 7 times (6 false) but catches the outage at once; 2 of 3 fires once after 5 minutes; 3 of 5 fires once after 10. Pick the delay you can afford against the noise you can bear. Decide how missing data counts: for a freshness metric, missing usually means broken, so treat it as breaching.</p>
<p><strong>Structured logs.</strong> JSON logs with level, run id and step let CloudWatch Logs filter patterns such as <code>{ $.level = "ERROR" }</code> and Logs Insights queries work by field. (moto ignores JSON patterns, so the lab uses a plain-term filter and parses JSON in Python.)</p>''',
        'advanced': '''
<p><strong>SLOs and error budgets.</strong> A 99% target over 576 periods allows 5.76 bad periods. The lab used 18 (312% of budget): six late batches and a one-hour outage. Budget burn decides priorities: when it is spent, reliability work goes before features. Alert on burn rate (budget used per hour) for fast and slow burns, rather than on every breach.</p>
<p><strong>Embedded metrics and traces.</strong> The CloudWatch embedded metric format turns structured log lines into metrics without extra API calls. AWS Distro for OpenTelemetry and X-Ray trace requests through services; for pipelines, propagate a run id through every step and log it.</p>
<p><strong>Audit trails.</strong> CloudTrail records management events by default for 90 days in event history. S3 data events (object reads and writes) must be enabled and are charged. An organisation trail to a central, locked-down log archive account keeps evidence that workload accounts cannot alter.</p>''',
        'architect': '''
<p><strong>Central, tamper-resistant evidence.</strong> Organisation trails to a log archive account with S3 Object Lock and restricted access; AWS Config for configuration history; Security Hub and GuardDuty for findings. Audit queries (CloudTrail Lake or Athena over trail logs) answer "who read PII" in minutes.</p>
<p><strong>Audit with rules and baselines.</strong> The lab flags unknown principals, access outside hours, and volume over 10 times a role\'s median. Real programmes add allow-lists per dataset, alerts to the data owner, and periodic review of findings.</p>
<p><strong>Cost of observability.</strong> Custom metrics, log ingestion and data events cost money. Set log retention by class, sample debug logs, and enable data events on sensitive prefixes rather than every bucket.</p>
<p><strong>One page per pipeline.</strong> A dashboard with freshness, volume, failures, SLO burn and recent deployments shortens incidents more than more alarms.</p>''',
    },
    'diagrams': [
        {'id': 'alarm', 'title': 'Alarm rules against spikes and an outage',
         'caption': 'From the lab: 48 hours, 6 single late batches and a one-hour outage.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="al-t al-d" class="dg">
<title id="al-t">Alarms fired by rule</title>
<desc id="al-d">A rule of 1 of 1 datapoints fires 7 alarms, 6 of them false, and detects the outage at once. A 2 of 3 rule fires 1 alarm after 5 minutes. A 3 of 5 rule fires 1 alarm after 10 minutes.</desc>
<g class="dg-mut"><text x="10" y="40">1 of 1</text><text x="10" y="90">2 of 3</text><text x="10" y="140">3 of 5</text></g>
<g class="dg-warn"><rect x="80" y="26" width="10" height="20"/><rect x="110" y="26" width="10" height="20"/><rect x="140" y="26" width="10" height="20"/><rect x="170" y="26" width="10" height="20"/><rect x="200" y="26" width="10" height="20"/><rect x="230" y="26" width="10" height="20"/></g>
<rect class="dg-acc" x="270" y="26" width="10" height="20"/><rect class="dg-acc" x="270" y="76" width="10" height="20"/><rect class="dg-acc" x="270" y="126" width="10" height="20"/>
<g class="dg-txt"><text x="300" y="41">7 alarms, 6 false · outage at 0 min</text><text x="300" y="91">1 alarm · outage after 5 min</text><text x="300" y="141">1 alarm · outage after 10 min</text></g>
<text class="dg-mut" x="10" y="176">orange: false alarms from late batches · green: the outage</text></svg>'''},
        {'id': 'audit', 'title': 'Audit trail architecture',
         'caption': 'Evidence flows to an account that workloads cannot change.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="au-t au-d" class="dg">
<title id="au-t">Organisation audit flow</title>
<desc id="au-d">Workload accounts send CloudTrail management and S3 data events through an organisation trail to a log archive account with Object Lock. Athena or CloudTrail Lake queries answer audit questions, and rules raise findings to the data owner.</desc>
<rect class="dg-box" x="10" y="40" width="150" height="60" rx="6"/><rect class="dg-acc" x="230" y="40" width="170" height="60" rx="6"/><rect class="dg-box" x="470" y="40" width="160" height="60" rx="6"/>
<g class="dg-line"><line x1="160" y1="70" x2="230" y2="70"/><line x1="400" y1="70" x2="470" y2="70"/></g>
<g class="dg-txt"><text x="20" y="66">workload accounts</text><text x="240" y="66">log archive account</text><text x="480" y="66">audit queries</text></g>
<g class="dg-mut"><text x="20" y="86">trail + data events</text><text x="240" y="86">Object Lock, no deletes</text><text x="480" y="86">rules → data owner</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Publish freshness to CloudWatch, compare alarm rules, measure an SLO, filter structured logs and audit PII reads.',
        'setup': '<p>Python 3.10 or later and <code>pip install "moto[cloudwatch,logs]==5.2.7" boto3</code>. No AWS account is used. moto stores metrics, alarms and logs, but does not evaluate alarms or JSON filter patterns, so those parts run in Python. The access events are generated for the lab.</p>',
        'steps': [
            '<strong>Run</strong> <code>python observe_lab.py</code>. Which alarm rule would you page on, and which would you only send to a channel?',
            '<strong>Add</strong> a slow degradation (freshness rising 1 minute per period for 3 hours). Which rule catches it first?',
            '<strong>Change</strong> the SLO to 98%. How much budget is used now?',
            '<strong>Add</strong> a <code>rows_loaded</code> metric and an alarm when it falls under half its usual value.',
            '<strong>Add</strong> an audit rule: any read of more than 100 objects by a person (not a pipeline role).',
            '<strong>Write</strong> the Logs Insights query that counts errors by step for the last day.',
        ],
        'code': [
            tested('observe.py: metrics, alarms, SLO, logs and audit', 'aws_observe/observe.py'),
            tested('aws_local.py: boto3 against moto', 'aws_observe/aws_local.py'),
            tested('observe_lab.py', 'aws_observe/observe_lab.py', 'aws_observe/observe_lab'),
            tested('test_observe.py', 'aws_observe/test_observe.py'),
        ],
        'verify': ul('576 datapoints round-trip.', '1 of 1: 7 alarms; 3 of 5: 1 alarm after 10 minutes.', 'SLO 96.88%, 18 bad periods against a budget of 5.8.', 'Three audit findings.'),
        'extend': ul('Implement multi-window burn-rate alerts on the SLO.', 'Emit metrics with the embedded metric format instead of PutMetricData.'),
    },
    'scenarios': [
        {'id': 'sc-noise', 'title': 'The alarm everyone muted', 'industry': 'Insurance', 'kind': 'Alerting', 'context': 'A freshness alarm paged on any single late datapoint.', 'architecture': 'CloudWatch alarm 1 of 1.', 'volume': 'Several pages a day.',
         'problem': 'Alarm muted; a real outage missed.', 'symptoms': ul('Pages that resolved themselves.'), 'impact': 'An hour of stale dashboards.',
         'investigation': ol('Replayed the metric against candidate rules.'), 'root_cause': 'Single-datapoint alarm.', 'mitigation': 'Unmuted with a temporary rule.',
         'solution': '3 of 5 rule for paging; 1 of 1 to a channel; burn-rate alerts on the SLO.',
         'steps': ol('Replay history.', 'Choose rules.', 'Split paging and chat.'), 'code': snippet('Alarm (boto3)', '''cw.put_metric_alarm(AlarmName="claims-freshness", Namespace="Calder/Pipelines",
    MetricName="FreshnessMinutes", Statistic="Maximum", Period=300,
    EvaluationPeriods=5, DatapointsToAlarm=3, Threshold=60,
    ComparisonOperator="GreaterThanThreshold", TreatMissingData="breaching")''', 'python'),
         'alternatives': ul('Anomaly detection bands.'), 'tradeoffs': '10 minutes slower detection.', 'validation': 'Replay tests.', 'monitoring': 'Pages per week.',
         'interview': '"An alarm nobody trusts is no alarm."'},
        {'id': 'sc-audit', 'title': 'Who read the PII?', 'industry': 'Insurance', 'kind': 'Audit', 'context': 'An auditor asked for PII access last quarter.', 'architecture': 'CloudTrail management events only.', 'volume': 'Many buckets.',
         'problem': 'Object reads were not recorded.', 'symptoms': ul('No data events.'), 'impact': 'Audit finding.',
         'investigation': ol('Checked trail configuration.'), 'root_cause': 'Data events off.', 'mitigation': 'Enabled data events for PII prefixes.',
         'solution': 'Organisation trail with S3 data events on sensitive prefixes to a locked log archive; Athena views and audit rules.',
         'steps': ol('Enable selectively.', 'Centralise.', 'Write queries and rules.'), 'code': snippet('Audit query over trail logs (illustrative)', '''SELECT useridentity.arn, COUNT(*) AS reads
FROM cloudtrail_logs
WHERE eventname = 'GetObject' AND requestparameters LIKE '%claims/pii/%'
  AND eventtime >= '2026-10-01'
GROUP BY useridentity.arn ORDER BY reads DESC;''', 'sql', 'untested'),
         'alternatives': ul('CloudTrail Lake.'), 'tradeoffs': 'Data event cost.', 'validation': 'A test read appears.', 'monitoring': 'Findings to owners.',
         'interview': '"Turn on the evidence before the auditor asks."'},
        {'id': 'sc-logs', 'title': 'Logs nobody could search', 'industry': 'Retail', 'kind': 'Logging', 'context': 'Jobs printed free text.', 'architecture': 'CloudWatch Logs.', 'volume': 'Illustrative.',
         'problem': 'Incidents took hours to trace.', 'symptoms': ul('grep across many streams.'), 'impact': 'Slow recovery.',
         'investigation': ol('Tried to count errors by run.'), 'root_cause': 'Unstructured logs, no run id.', 'mitigation': 'Manual searches.',
         'solution': 'JSON logs with level, run id and step; Logs Insights queries; metrics from logs.',
         'steps': ol('Adopt a log schema.', 'Propagate run ids.', 'Save queries.'), 'code': snippet('Logs Insights (illustrative)', '''fields run, step
| filter level = "ERROR"
| stats count() by step''', 'text', 'untested'),
         'alternatives': ul('OpenSearch for log analytics.'), 'tradeoffs': 'Schema discipline.', 'validation': 'Query returns per-step counts.', 'monitoring': 'Error rate metric.',
         'interview': '"Logs are data; give them a schema."'},
    ],
    'questions': [
        Q(1, 'E', 'fresh', 'Conceptual', 'What is a freshness metric?', 'Age.', 'The age of the newest good data a consumer can use.', 'User-facing health.', 'Job duration.', 'Measuring only success.', 'Data age.'),
        Q(2, 'E', 'mofn', 'Multiple choice', 'An alarm with EvaluationPeriods 5 and DatapointsToAlarm 3 fires when…', 'Count.', '3 of the last 5 datapoints breach.', 'Noise control.', 'Anomaly detection.', 'Thinking 3 in a row.', '3 of 5.', '#concepts',
          options=['3 of the last 5 datapoints breach', '5 in a row breach', 'Any datapoint breaches', 'The average breaches 3 times'], answer=0),
        Q(3, 'E', 'trail', 'Conceptual', 'Are S3 object reads in CloudTrail by default?', 'Data events.', 'No; management events are, but S3 data events must be enabled (and are charged).', 'Enable selectively.', 'Server access logs.', 'Assuming they are.', 'Not by default.'),
        Q(4, 'E', 'struct', 'Conceptual', 'Why structure logs as JSON?', 'Fields.', 'Filters and queries can use fields (level, run, step) instead of text matching.', 'Searchable.', 'Text patterns.', 'Free text.', 'Query by field.'),
        Q(5, 'I', 'budget', 'Scenario', 'A 99% SLO over 576 periods: how many bad periods are allowed?', 'Multiply.', '576 × 1% = 5.76.', 'Error budget.', 'Rolling windows.', 'Rounding up silently.', '5.76.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write an M-of-N alarm evaluator returning when the alarm enters ALARM.', 'Window.', "def alarm_episodes(values, m, n, threshold):\n    starts, state = [], False\n    for i in range(len(values)):\n        window = values[max(0, i - n + 1):i + 1]\n        firing = sum(v > threshold for v in window) >= m\n        if firing and not state:\n            starts.append(i)\n        state = firing\n    return starts", 'Alarm logic.', 'Missing data handling.', 'Counting every breach.', 'Sliding window.', '#lab',
          output='3 of 5 enters ALARM once in the lab.'),
        Q(7, 'I', 'missing', 'Configuration', 'How should a freshness alarm treat missing data?', 'Missing means broken.', 'As breaching: no datapoints usually means the pipeline or its metric stopped.', 'Fail safe.', 'notBreaching for sparse metrics.', 'Ignoring missing data.', 'breaching.', '#lab'),
        Q(8, 'I', 'audit', 'Scenario', 'Which signals suggest suspicious PII access?', 'Baselines.', 'Unknown principals, unusual hours, volume far above a role\'s norm, new locations.', 'Rules plus baselines.', 'GuardDuty findings.', 'Reviewing everything by hand.', 'Who, when, how much.', '#lab'),
        Q(9, 'A', 'burn', 'Scenario', 'Why alert on SLO burn rate rather than each breach?', 'Budget.', 'It pages only when the budget is being spent fast enough to matter, and catches slow burns that single breaches miss.', 'User impact.', 'Multi-window alerts.', 'Per-breach paging.', 'Burn rate.', '#concepts'),
        Q(10, 'A', 'archive', 'Architecture design', 'How do you keep audit logs trustworthy?', 'Separation.', 'Organisation trail to a log archive account; Object Lock; no delete permissions for workload accounts; integrity validation.', 'Tamper-resistant.', 'Third-party SIEM.', 'Logs in the same account.', 'Separate locked archive.', '#concepts'),
        Q(11, 'A', 'cost', 'Scenario', 'Observability costs are rising fast. What do you change?', 'Value.', 'Retention by class, sample debug logs, data events only on sensitive prefixes, fewer high-cardinality custom metrics.', 'Cost-aware telemetry.', 'Export to cheaper stores.', 'Turning off audit.', 'Target the spend.', '#concepts'),
        Q(12, 'A', 'emf', 'Technology selection', 'PutMetricData calls or the embedded metric format for a Lambda pipeline?', 'Overhead.', 'EMF: metrics extracted from structured logs, no extra API calls in the hot path.', 'Lower overhead.', 'Batching PutMetricData.', 'Per-record API calls.', 'EMF.', '#concepts'),
        Q(13, 'X', 'set', 'Open-ended', 'Define the observability set for a critical data pipeline.', 'Signals.', 'Freshness, volume, failed checks, duration, cost per run; SLO with burn alerts; run-id logs; lineage to consumers; dashboard; audit for sensitive outputs.', 'Complete.', 'Data observability tools.', 'Job status only.', 'Health, SLO, logs, audit.', '#concepts'),
        Q(14, 'X', 'tradeoff', 'Open-ended', 'How do you choose between fast detection and fewer false alarms?', 'Costs.', 'Compare the cost of late detection with the cost of noise; replay history; page on stricter rules and notify on looser ones.', 'Data-driven.', 'Anomaly bands.', 'Guessing thresholds.', 'Replay and split.', '#lab'),
        Q(15, 'X', 'design', 'Architecture design', 'Design observability and audit for Calder Mutual.', 'End to end.', 'Custom metrics per pipeline; M-of-N paging alarms and burn-rate alerts; JSON logs with run ids; dashboards; organisation trail with data events on PII to a locked archive; audit rules to data owners; cost controls.', 'Complete.', 'Third-party only.', 'Alarms on everything.', 'Metrics, alarms, logs, audit.', '#lab'),
    ],
    'mistakes': [
        M('Single-datapoint paging', 'Fast detection.', 'Muted alarms.', 'M of N plus burn rate.', 'Hard real-time.'),
        M('No data events', 'Cost.', 'No access evidence.', 'Enable on sensitive prefixes.', 'Public data.'),
        M('Free-text logs', 'Habit.', 'Slow incidents.', 'JSON with run ids.', 'Scripts.'),
        M('Audit logs in workload accounts', 'Simple.', 'Tamperable.', 'Log archive account.', 'None.')],
    'decision': {'intro': 'Which AWS tool for which observability need?', 'rows': [
        ('Pipeline health numbers', 'CloudWatch custom metrics', 'Alarms and dashboards.'),
        ('Searchable job logs', 'CloudWatch Logs and Insights', 'Query by field.'),
        ('Who did what', 'CloudTrail', 'API audit.'),
        ('Configuration history', 'AWS Config', 'Compliance.'),
        ('Threat findings', 'GuardDuty and Security Hub', 'Detection.')]},
    'assessment': {
        'quiz': [
            Z('Noise', 'Alarms from the 1-of-1 rule in the lab?', ['7', '1', '12', '0'], '6 false.'),
            Z('Delay', 'Outage detection delay with 3 of 5?', ['10 minutes', '0 minutes', '25 minutes', 'Never'], 'From the lab.'),
            Z('Budget', 'Bad periods used against a 5.76 budget?', ['18', '6', '12', '0'], 'From the lab.'),
            Z('Missing', 'Missing freshness data should be treated as…', ['Breaching', 'Not breaching', 'Ignored', 'Average'], 'Fail safe.'),
            Z('Data', 'S3 object reads in CloudTrail need…', ['Data events enabled', 'Nothing', 'Config', 'X-Ray'], 'Not default.'),
            Z('Find', 'Which lab finding flagged a role not on the list?', ['unexpected principal', 'outside office hours', 'volume over 10x median', 'none'], 'etl-backfill.')],
        'assignment': '<p>For one pipeline, define three metrics, publish a week of history to moto, choose and justify paging and notify rules by replay, define an SLO with its budget, write a structured log schema, and write three audit rules for its sensitive output with tests.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: metrics 2, rules by replay 3, SLO 2, logs 1, audit rules 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Measure freshness, volume, failures.', 'M of N alarms trade delay for noise.', 'Missing freshness data is breaching.', 'SLOs and error budgets set priorities.', 'JSON logs with run ids.', 'Data events on sensitive prefixes to a locked archive.'],
        'terms': [('DatapointsToAlarm', 'M in an M-of-N alarm.'), ('Error budget', 'Allowed bad events under an SLO.'), ('Burn rate', 'Speed of budget use.'), ('Data events', 'CloudTrail records of object-level operations.'), ('EMF', 'Embedded metric format.')],
        'configs': [('EvaluationPeriods / DatapointsToAlarm', 'CloudWatch alarm', 'M of N'), ('TreatMissingData', 'CloudWatch alarm', 'Missing data rule'), ('EventSelectors', 'CloudTrail', 'Data events')],
        'practices': ['Replay history before changing alarms.', 'Page and notify on different rules.', 'Retention by log class.', 'Audit findings to owners.'],
        'talking': ['An alarm nobody trusts is no alarm.', 'Logs are data; give them a schema.', 'Turn on the evidence before the auditor asks.']},
    'references': [
        {'title': 'Amazon CloudWatch: using alarms (evaluating an alarm)', 'url': 'https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html', 'version': 'current', 'note': 'M of N and missing data.'},
        {'title': 'CloudWatch Logs: filter and pattern syntax', 'url': 'https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/FilterAndPatternSyntax.html', 'version': 'current', 'note': 'JSON patterns.'},
        {'title': 'CloudWatch embedded metric format', 'url': 'https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Embedded_Metric_Format.html', 'version': 'current', 'note': 'Metrics from logs.'},
        {'title': 'AWS CloudTrail: logging data events', 'url': 'https://docs.aws.amazon.com/awscloudtrail/latest/userguide/logging-data-events-with-cloudtrail.html', 'version': 'current', 'note': 'Object-level audit.'},
        {'title': 'Google SRE workbook: alerting on SLOs', 'url': 'https://sre.google/workbook/alerting-on-slos/', 'version': 'current', 'note': 'Burn-rate alerts.'}],
}
