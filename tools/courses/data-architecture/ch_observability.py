"""Chapter: Pipeline observability: metrics, logs and traces (Module 14).

Original explanations, examples and diagrams. Tested code: tools/course_code/observability (Python standard library).
All data is generated. Larkspur Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'pipeline-observability',
    'title': 'Pipeline Observability: Metrics, Logs and Traces That Explain a Green Run',
    'description': 'Instrument a batch pipeline with metrics, structured logs and trace spans, find anomalies with '
                   'robust scores, and follow ids from symptom to cause.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library, simulated clock). OpenTelemetry and Databricks system tables shown as untested snippets.',
    'lab_minutes': 40,
    'prerequisites': ['SLAs, SLOs and SLIs for data platforms (Module 10).', 'Error handling, notifications and extensibility (Module 8).'],
    'objectives': [
        'Say what metrics, logs and traces each answer, and how ids connect them.',
        'Emit structured JSON logs that carry trace and span ids.',
        'Find the critical path of a run from its spans.',
        'Detect anomalies with median and MAD instead of fixed thresholds.',
        'Choose ratios over raw counts when volumes swing.',
    ],
    'why': '<p>Monitoring tells you whether a job succeeded. Observability tells you whether the data is right and, when it is not, why. Larkspur Bank\'s day 15 report run finishes with every task OK, yet it took 109.6 minutes against 67.6 the day before, and validate rejected 3,430 rows.</p>'
           '<p>The lab instruments the pipeline as a trace with one span per task, JSON logs that carry the same ids, and metrics per task. Two anomalies stand out against 14 days of history: validate\'s pass ratio (robust z -47.7) and transform\'s duration (z 25.7). The rejected row count alone scores only -1.9, because daily volume swings hide it. Filtering logs by span id gives the causes: "amount is null" and a skewed partition holding 38% of rows.</p>',
    'roles': ['Data Engineer', 'Data Reliability Engineer', 'Platform Engineer', 'Data Architect'],
    'outcomes': ['A telemetry standard for pipelines.', 'Anomaly detection on pipeline metrics.', 'A symptom-to-cause workflow.'],
    'concepts': {
        'simple': ul(
            '<strong>Metrics</strong> are numbers over time (duration, rows in, rows out). They tell you <em>that</em> something changed.',
            '<strong>Logs</strong> are events with detail. They tell you <em>why</em>.',
            '<strong>Traces</strong> link the steps of one run as spans with parents and timings. They tell you <em>where</em> and in what order.',
            '<strong>Shared ids</strong> (trace id, span id) let you jump from a metric to the span to its logs.'),
        'intermediate': '''
<p><strong>A trace per run.</strong> Give every run a trace id and every task a span with start, end, status and parent. The trace for day 15 shows tasks starting when their upstream tasks finish, and the critical path (extract_cards, land, validate, transform, aggregate, publish) shows which tasks set the end time. fx_rates and extract_payments are not on it: speeding them up changes nothing.</p>
<p><strong>Structured logs.</strong> Write one JSON object per line with time, level, trace id, span id, event name and fields. Free text such as "rejected some rows" cannot be counted or filtered; <code>{"event": "rows_rejected", "count": 3430, "reason": "amount is null"}</code> can.</p>
<p><strong>Data metrics, not just job metrics.</strong> Emit rows in, rows out, rejects, bytes, freshness and null rates per task, not only duration and status. A job that runs on time and drops 2% of rows is healthy by job metrics and broken by data metrics.</p>''',
        'advanced': '''
<p><strong>Robust anomaly scores.</strong> Fixed thresholds break as volumes grow. Compare today with history using the median and the median absolute deviation (MAD): <code>z = (x - median) / (1.4826 * MAD)</code>. One bad day does not move the median, so the baseline stays honest.</p>
<p><strong>Ratios beat counts.</strong> Validate\'s output count varies by a few thousand rows a day, so 3,430 extra rejects score only -1.9. Its pass ratio is normally 99.8% with a tiny spread, so 97.9% scores -47.7. Prefer ratios such as pass rate, output over input and nulls over rows wherever volumes swing.</p>
<p><strong>Cardinality.</strong> Labels such as task, pipeline and environment are cheap. Labels such as merchant id or file name multiply metric series and costs; put those in logs, where the skew warning carries <code>merchant_id=M0042</code>.</p>''',
        'architect': '''
<p><strong>A telemetry standard.</strong> Every pipeline emits the same metric names, the same log schema and the same trace ids, through a shared library rather than per-team code. OpenTelemetry gives a vendor-neutral API and wire format for all three signals.</p>
<p><strong>Where it lands.</strong> On Databricks, the jobs system tables hold run and task timings, and pipeline event logs hold expectation results. On AWS, CloudWatch holds metrics with anomaly detection bands and Logs Insights queries structured logs. Keep data metrics in a Delta table too, so quality history can be joined to business data.</p>
<p><strong>From signal to action.</strong> Alert on SLO-relevant symptoms (late, incomplete, wrong) rather than on every cause, and link each alert to a runbook and to the trace of the run. Chapter 8 covers what happens after the page.</p>''',
    },
    'diagrams': [
        {'id': 'signals', 'title': 'Three signals joined by ids',
         'caption': 'From the lab: a metric anomaly points to a span; the span id filters the logs that explain it.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="sg-t sg-d" class="dg">
<title id="sg-t">Metrics, traces and logs</title>
<desc id="sg-d">Metric: validate pass ratio 97.9% against median 99.8%, z -47.7. Trace: span run-15/validate on the critical path. Logs filtered by span id: rows_rejected 3430, reason amount is null.</desc>
<rect class="dg-box" x="20" y="40" width="180" height="80"/><text class="dg-txt" x="30" y="62">metric: that</text>
<text class="dg-mut" x="30" y="85">pass ratio 97.9%</text><text class="dg-mut" x="30" y="103">z -47.7</text>
<rect class="dg-box" x="230" y="40" width="180" height="80"/><text class="dg-txt" x="240" y="62">trace: where</text>
<text class="dg-mut" x="240" y="85">span run-15/validate</text><text class="dg-mut" x="240" y="103">on critical path</text>
<rect class="dg-warn" x="440" y="40" width="180" height="80"/><text class="dg-txt" x="450" y="62">logs: why</text>
<text class="dg-mut" x="450" y="85">rows_rejected 3,430</text><text class="dg-mut" x="450" y="103">amount is null</text>
<line class="dg-line" x1="200" y1="80" x2="230" y2="80"/><line class="dg-line" x1="410" y1="80" x2="440" y2="80"/>
<text class="dg-mut" x="20" y="150">ids: trace_id = run-15, span_id = run-15/validate</text></svg>'''},
        {'id': 'trace', 'title': 'Day 15 trace and critical path',
         'caption': 'Transform takes 66.6 minutes instead of about 23; it is on the critical path, so the run ends 42 minutes late.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="tr-t tr-d" class="dg">
<title id="tr-t">Trace timeline</title>
<desc id="tr-d">extract_cards 0 to 19, extract_payments 0 to 12, fx_rates 0 to 2, land 19 to 25, validate 25 to 33, transform 33 to 100, aggregate 100 to 107, publish 107 to 110 minutes.</desc>
<g class="dg-txt"><text x="10" y="25">extract_cards</text><text x="10" y="45">extract_payments</text><text x="10" y="65">fx_rates</text><text x="10" y="85">land</text>
<text x="10" y="105">validate</text><text x="10" y="125">transform</text><text x="10" y="145">aggregate</text><text x="10" y="165">publish</text></g>
<rect class="dg-box" x="140" y="15" width="72" height="12"/><rect class="dg-box" x="140" y="35" width="45" height="12"/><rect class="dg-box" x="140" y="55" width="8" height="12"/>
<rect class="dg-box" x="212" y="75" width="23" height="12"/><rect class="dg-warn" x="235" y="95" width="31" height="12"/><rect class="dg-warn" x="266" y="115" width="253" height="12"/>
<rect class="dg-box" x="519" y="135" width="25" height="12"/><rect class="dg-box" x="544" y="155" width="12" height="12"/>
<text class="dg-mut" x="140" y="192">0                       minutes after 01:00                       110</text></svg>'''},
    ],
    'lab': {
        'goal': 'Simulate 15 days of a traced pipeline, find what is wrong with a green run, and explain it from the logs.',
        'setup': '<p>Python 3.10 or later; standard library only. The clock is simulated, so results repeat exactly.</p>',
        'steps': [
            '<strong>Run</strong> <code>python obs_lab.py</code>. Which signal told you <em>that</em>, which <em>where</em> and which <em>why</em>?',
            '<strong>Explain</strong> why validate\'s rows_out scores -1.9 while its pass ratio scores -47.7.',
            '<strong>Make</strong> fx_rates take 60 minutes. Does the run end later? Use the critical path to explain.',
            '<strong>Replace</strong> the robust z-score with mean and standard deviation, then add a second bad day. What happens to detection?',
            '<strong>Add</strong> a <code>status=\'ERROR\'</code> span when the pass ratio is below 99%, so the run is no longer green.',
        ],
        'code': [
            tested('obs.py: telemetry, critical path, anomalies', 'observability/obs.py'),
            tested('obs_lab.py', 'observability/obs_lab.py', 'observability/obs_lab'),
            tested('test_obs.py', 'observability/test_obs.py'),
        ],
        'verify': ul('Day 15: 109.6 minutes against 67.6, every task OK.', 'Anomalies: validate pass_ratio z -47.7, transform duration z 25.7.', 'Logs: amount is null (3,430 rows) and skew on merchant_id=M0042.'),
        'extend': ul('Export the spans in OpenTelemetry JSON format.', 'Store metrics in a table and write the anomaly query in SQL.'),
    },
    'scenarios': [
        {'id': 'sc-green', 'title': 'The green run that dropped 2%', 'industry': 'Banking', 'kind': 'Silent data loss', 'context': 'Daily regulatory report.', 'architecture': 'Orchestrated batch DAG.', 'volume': '163,000 rows.',
         'problem': '3,430 rows rejected.', 'symptoms': ul('All tasks OK.', 'Totals low.'), 'impact': 'Understated report.',
         'investigation': ol('Pass ratio anomaly.', 'Span logs.'), 'root_cause': 'Producer sent null amounts.', 'mitigation': 'Rows re-sent.',
         'solution': 'Emit pass ratio per task; fail the span below an agreed floor.',
         'steps': ol('Metric per task.', 'Robust baseline.', 'Floor in contract.'),
         'code': snippet('OpenTelemetry span (untested)', '''from opentelemetry import trace
tracer = trace.get_tracer("larkspur.report")
with tracer.start_as_current_span("validate") as span:
    good, bad = validate(rows)
    span.set_attribute("rows.in", len(rows))
    span.set_attribute("rows.rejected", len(bad))
    if len(good) / len(rows) < 0.99:
        span.set_status(trace.Status(trace.StatusCode.ERROR, "pass ratio below floor"))''', 'python', 'untested'),
         'alternatives': ul('Quality gate task.'), 'tradeoffs': 'More failed runs.', 'validation': 'Inject nulls.', 'monitoring': 'Pass ratio.',
         'interview': '"A job can be healthy and its data broken; emit data metrics."'},
        {'id': 'sc-skew', 'title': 'The 42-minute delay', 'industry': 'Banking', 'kind': 'Performance', 'context': 'Merchant sale.', 'architecture': 'Spark transform.', 'volume': '38% of rows on one key.',
         'problem': 'Report late.', 'symptoms': ul('Transform 3 times longer.'), 'impact': 'SLO missed.',
         'investigation': ol('Critical path.', 'Span logs: skew warning.'), 'root_cause': 'Skewed join key.', 'mitigation': 'Salting.',
         'solution': 'Log partition skew per task; enable adaptive skew handling.',
         'steps': ol('Measure skew.', 'Log key.', 'Tune.'), 'code': snippet('Databricks jobs system table (untested)', '''SELECT task_key, period_start_time, period_end_time,
       timestampdiff(MINUTE, period_start_time, period_end_time) AS minutes
FROM system.lakeflow.job_task_run_timeline
WHERE job_id = :job_id AND period_start_time >= current_date() - INTERVAL 15 DAYS''', 'sql', 'untested'),
         'alternatives': ul('More compute.'), 'tradeoffs': 'Cost.', 'validation': 'Replay the day.', 'monitoring': 'Duration z-score.',
         'interview': '"Speed up the critical path; nothing else moves the end time."'},
        {'id': 'sc-noise', 'title': 'The alert nobody read', 'industry': 'Banking', 'kind': 'Alerting', 'context': 'Fixed thresholds.', 'architecture': 'CloudWatch alarms.', 'volume': '600 alarms a month.',
         'problem': 'Real alert missed.', 'symptoms': ul('Alarms on every volume swing.'), 'impact': 'Late detection.',
         'investigation': ol('Alarm review.'), 'root_cause': 'Thresholds on raw counts.', 'mitigation': 'Ratios and anomaly bands.',
         'solution': 'Robust baselines on ratios; alert on symptoms tied to SLOs.',
         'steps': ol('Replace counts with ratios.', 'Anomaly bands.', 'Runbook links.'), 'code': snippet('Rule', '''alert if |robust_z(pass_ratio)| >= 4 or |robust_z(duration)| >= 4''', 'text'),
         'alternatives': ul('CloudWatch anomaly detection.'), 'tradeoffs': 'Tuning period.', 'validation': 'Back-test on history.', 'monitoring': 'Alert precision.',
         'interview': '"Ratios beat counts when volumes swing."'},
    ],
    'questions': [
        Q(1, 'E', 'three', 'Conceptual', 'What do metrics, logs and traces each answer?', 'That, why, where.', 'Metrics show that something changed; logs explain why; traces show where and in what order.', 'Foundations.', 'Dashboards.', 'Logs only.', 'That, why, where.'),
        Q(2, 'E', 'ids', 'Multiple choice', 'What connects the three signals?', 'Ids.', 'Trace and span ids carried in every log line, span and metric label.', 'Design.', 'Timestamps only.', 'Free text.', 'Shared ids.', '#concepts',
          options=['Trace and span ids', 'Timestamps only', 'Job names in free text', 'Email alerts'], answer=0),
        Q(3, 'E', 'struct', 'Conceptual', 'Why structured logs?', 'Queryable.', 'JSON fields can be filtered, counted and joined; free text cannot.', 'Logging.', 'Plain text.', 'print statements.', 'Queryable.'),
        Q(4, 'E', 'data', 'Conceptual', 'Name three data metrics a task should emit.', 'Data.', 'Rows in, rows out (or pass ratio), rejects; also freshness and null rates.', 'Metrics.', 'Duration only.', 'Job status only.', 'Rows in and out.'),
        Q(5, 'I', 'ratio', 'Scenario', 'Why did the pass ratio flag the incident when rows_out did not?', 'Spread.', 'Daily volume swings make the count noisy (z -1.9); the ratio is stable, so 97.9% against 99.8% scores -47.7.', 'Analysis.', 'Lower thresholds.', 'Alerting on counts.', 'Ratio.', '#lab'),
        Q(6, 'I', 'critical', 'Scenario', 'fx_rates takes 60 minutes instead of 2. Does the run end later?', 'Path.', 'No: fx_rates finishes at 61 minutes, before transform ends at about 100, so aggregate still waits for transform.', 'Traces.', 'Always later.', 'Optimising off-path tasks.', 'Off critical path.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write a robust z-score.', 'Median and MAD.', "import statistics\ndef robust_z(history, x):\n    med = statistics.median(history)\n    mad = statistics.median(abs(h - med) for h in history) * 1.4826\n    return (x - med) / (mad or 1e-9)", 'Anomalies.', 'Mean and SD.', 'One bad day shifts the mean.', 'Median/MAD.', '#lab',
          output='robust_z([22, 23, 21, 24, 22, 23], 66.6) -> about 59.5'),
        Q(8, 'I', 'sql', 'SQL', 'Query structured logs for WARN events of one span.', 'Filter.', "SELECT t, event, fields\nFROM pipeline_logs\nWHERE trace_id = 'run-15' AND span_id = 'run-15/validate'\n  AND level IN ('WARN', 'ERROR')\nORDER BY t;", 'Logs.', 'grep.', 'Unstructured logs.', 'Filter by span.', '#lab',
          output="rows_rejected  {count: 3430, reason: 'amount is null'}"),
        Q(9, 'A', 'cardinality', 'Scenario', 'Should merchant_id be a metric label?', 'Cost.', 'No: high cardinality multiplies series. Put it in logs or span attributes.', 'Metrics.', 'Yes.', 'Label explosion.', 'Logs.', '#concepts'),
        Q(10, 'A', 'green', 'Scenario', 'How do you stop a green run that drops 2% of rows?', 'Floor.', 'Set an agreed pass-ratio floor in the contract and mark the span ERROR (and hold publish) below it.', 'Control.', 'Manual review.', 'Logging only.', 'Fail on data.', '#lab'),
        Q(11, 'A', 'standard', 'Scenario', 'Twenty teams log differently. What do you do?', 'Standard.', 'A shared telemetry library with fixed metric names, log schema and trace ids; OpenTelemetry for the wire format.', 'Platform.', 'Per-team dashboards.', 'Free choice.', 'One standard.', '#concepts'),
        Q(12, 'A', 'alert', 'Scenario', 'What should page on-call?', 'Symptoms.', 'SLO-relevant symptoms (late, incomplete, wrong) with a runbook and trace link; causes go to dashboards.', 'Alerting.', 'Every anomaly.', 'Paging on causes.', 'Symptoms.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design observability for Larkspur Bank\'s data platform.', 'Components.', 'Telemetry library (metrics, JSON logs, spans with shared ids); data metrics per task; storage (Databricks system tables, Delta metrics table, CloudWatch); robust anomaly detection on ratios; SLO alerts with runbooks; trace view per run; retention and cost limits.', 'Synthesis.', 'Job status only.', 'Unconnected tools.', 'Standard plus ids.', '#concepts'),
        Q(14, 'X', 'baseline', 'Open-ended', 'When does a robust z-score mislead?', 'Limits.', 'With trends, seasonality, very short history or zero spread; use seasonal baselines, detrending and minimum MAD.', 'Statistics.', 'Fixed thresholds.', 'Blind trust.', 'Seasonality.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools for pipeline observability on Databricks and AWS?', 'Stack.', 'OpenTelemetry SDK; Databricks jobs system tables and pipeline event logs; Delta metrics tables; CloudWatch metrics with anomaly detection and Logs Insights; X-Ray or an OpenTelemetry backend for traces.', 'Tooling.', 'One vendor.', 'Tool before standard.', 'Standard first.', '#concepts'),
    ],
    'mistakes': [
        M('Job status as health', 'Simple.', 'Green runs with wrong data.', 'Data metrics.', 'None.'),
        M('Free-text logs', 'Easy.', 'Cannot filter or count.', 'JSON with ids.', 'Local debugging.'),
        M('Thresholds on raw counts', 'Intuitive.', 'Noise hides incidents.', 'Ratios and robust scores.', 'Stable volumes.'),
        M('High-cardinality labels', 'Detail.', 'Cost explosion.', 'Logs for detail.', 'Few values.')],
    'decision': {'intro': 'Which signal for which question?', 'rows': [
        ('Did something change?', 'Metrics with anomaly bands', 'Cheap, aggregated.'),
        ('Where and in what order?', 'Traces', 'Critical path.'),
        ('Why?', 'Structured logs by span id', 'Detail.'),
        ('Is the data right?', 'Data metrics and quality results', 'Beyond job status.')]},
    'assessment': {
        'quiz': [
            Z('Time', 'Day 15 run time?', ['109.6 min', '67.6 min', '66.6 min', '22.9 min'], 'Transform slow.'),
            Z('Ratio', 'Pass ratio z-score?', ['-47.7', '-1.9', '25.7', '0'], 'Stable ratio.'),
            Z('Count', 'rows_out z-score?', ['-1.9', '-47.7', '25.7', '4.0'], 'Noisy.'),
            Z('Reason', 'Why were rows rejected?', ['amount is null', 'invalid currency', 'skew', 'timeout'], 'From logs.'),
            Z('Path', 'Not on the critical path?', ['fx_rates', 'transform', 'land', 'publish'], 'Finishes early.'),
            Z('Skew', 'Share on the skewed key?', ['38%', '2%', '100%', '10%'], 'merchant_id=M0042.')],
        'assignment': '<p>For a pipeline you know, define the telemetry standard (metrics, log schema, span ids), the data metrics per task, the anomaly method and baselines, the alerts tied to SLOs, and the path from alert to logs.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: standard 3, data metrics 2, anomalies 2, alerting 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Metrics: that. Traces: where. Logs: why.', 'Ids join them.', 'Emit data metrics.', 'Median and MAD.', 'Ratios over counts.', 'Labels low-cardinality.'],
        'terms': [('Span', 'One timed step in a trace.'), ('Trace', 'All spans of one run.'), ('Critical path', 'Chain that sets the end time.'), ('MAD', 'Median absolute deviation.'), ('Cardinality', 'Number of distinct label values.')],
        'configs': [('DAG', 'obs.py', 'Task dependencies'), ('threshold', 'obs.py', '|z| >= 4'), ('1.4826', 'obs.py', 'MAD scale factor')],
        'practices': ['Telemetry library.', 'JSON logs with ids.', 'Data metrics per task.', 'Runbook per alert.'],
        'talking': ['A green run can carry wrong data.', 'Ratios beat counts when volumes swing.', 'Speed up the critical path only.']},
    'references': [
        {'title': 'OpenTelemetry: traces', 'url': 'https://opentelemetry.io/docs/concepts/signals/traces/', 'version': 'current', 'note': 'Spans and context.'},
        {'title': 'Databricks: jobs system tables', 'url': 'https://docs.databricks.com/aws/en/admin/system-tables/jobs', 'version': 'current', 'note': 'Run and task timings.'},
        {'title': 'Amazon CloudWatch anomaly detection', 'url': 'https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Anomaly_Detection.html', 'version': 'current', 'note': 'Bands.'},
        {'title': 'Google SRE book: monitoring distributed systems', 'url': 'https://sre.google/sre-book/monitoring-distributed-systems/', 'version': '2016', 'note': 'Symptoms versus causes.'}],
}
