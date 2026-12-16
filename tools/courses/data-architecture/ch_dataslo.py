"""Chapter: SLAs, SLOs and SLIs for data platforms (Module 10).

Original explanations, examples and diagrams. Tested code: tools/course_code/dataslo. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'sla-slo-sli',
    'title': 'SLAs, SLOs and SLIs for Data Platforms',
    'description': 'Defining freshness, completeness and quality indicators for data, setting objectives and error '
                   'budgets, and alerting on burn rate without noise.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). Simulated, seeded history.',
    'lab_minutes': 40,
    'prerequisites': ['Capacity planning (this module). The availability case study in Module 9 helps.'],
    'objectives': [
        'Distinguish SLAs, SLOs and SLIs and who owns each.',
        'Define data SLIs: freshness, completeness, correctness and availability of the serving layer.',
        'Compute SLO attainment and an error budget from history.',
        'Design multi-window burn-rate alerts that suit the data\'s natural cycle.',
        'Agree an error budget policy with data consumers.',
    ],
    'why': '<p>Calder Mutual\'s finance team was promised "fresh data". After a six-hour source outage and a slow upstream week, nobody could say whether the promise had been kept, and the on-call engineer had been paged dozens of times for breaches that fixed themselves within the hour.</p>'
           '<p>The lab replays 30 days of an hourly claims load. Data was at most two hours old in 98.55% of minutes against a 99% objective: 628 bad minutes against a budget of 432. Alert rules copied from a web service (1 hour with 5 minutes, and 6 hours with 30 minutes) fire 38 times on this sawtooth data. Windows suited to hourly batches (6 hours and 1 hour for pages, 3 days and 6 hours for tickets) fire 5 times, all during the two real incidents.</p>',
    'roles': ['Data Engineer', 'Data Platform Owner', 'Data Architect'],
    'outcomes': ['Data SLIs you can compute.', 'An error budget and policy.', 'Alerts that page for real problems.'],
    'concepts': {
        'simple': ul(
            '<strong>SLI</strong>: service level indicator, a measured value (share of minutes with data under two hours old).',
            '<strong>SLO</strong>: service level objective, the internal target for an SLI (99% over 30 days).',
            '<strong>SLA</strong>: service level agreement, a promise to a customer with consequences if broken; usually looser than the SLO.',
            '<strong>Error budget</strong>: how much the SLI may fall short: 1% of 43,200 minutes is 432 minutes.',
            '<strong>Burn rate</strong>: how fast the budget is being used compared with an even pace.'),
        'intermediate': '''
<p><strong>Data SLIs.</strong> Services measure requests; data platforms measure the data. Common SLIs: <em>freshness</em> (age of the newest available data at each minute, or the share of minutes under a threshold); <em>completeness</em> (rows loaded against rows expected, or late-arriving share); <em>correctness</em> (share of loads passing quality checks); <em>availability</em> of the serving layer (queries that succeed within a latency threshold). In the lab, completeness and quality are each 98.32% of loads, and freshness is 98.55% of minutes.</p>
<p><strong>Measure from the consumer\'s side.</strong> Freshness should be the age of data the consumer can actually query, not the time a job finished. A job that succeeds but publishes to the wrong table leaves consumers stale. Measure at the serving table: <code>now() - max(data_up_to)</code>.</p>
<p><strong>Choose objectives with consumers.</strong> Ask what the data is used for and what a breach costs. Finance\'s daily close may need data by 06:00 every working day (a deadline SLO); fraud scoring needs minutes. Start with an objective you meet most of the time today, then tighten it if consumers need more.</p>''',
        'advanced': '''
<p><strong>Burn-rate alerts.</strong> Alert when the budget is being consumed fast enough to matter, using two windows: a long one to confirm the trend and a short one to confirm it is still happening (and to stop the alert soon after recovery). Common settings for request-based services page at a burn rate of 14.4 over 1 hour and 5 minutes, which would spend 2% of a 30-day budget in an hour.</p>
<p><strong>Match windows to the data\'s cycle.</strong> Hourly loads make data age rise and fall every hour, so short windows see bursts of bad minutes even when nothing is wrong for long. In the lab the service-style rules (1 hour with 5 minutes, 6 hours with 30 minutes) fire 38 times. Using 6 hours and 1 hour at 14.4 to page and 3 days and 6 hours at 1 for tickets gives 5 alerts: the outage on day 18 and the slow week from day 24, with two short pages inside that week. Windows should be several times longer than the load interval.</p>
<p><strong>Naive alerts.</strong> Alerting on every breach of the threshold fires 40 times in the lab and teaches people to ignore pages. Budget-based alerts fire when the objective is at risk, which is what consumers care about.</p>''',
        'architect': '''
<p><strong>Error budget policy.</strong> Agree in advance what happens when the budget runs out: pause risky changes to the pipeline, prioritise reliability work, and tell consumers. In the lab the budget is overspent by 196 minutes; the policy, not a debate, decides the next sprint.</p>
<p><strong>SLAs sit behind SLOs.</strong> Set external SLAs looser than internal SLOs, so you learn about problems before a contract is breached. Make SLAs specific: which tables, which SLI, what measurement window, what exclusions (planned maintenance, upstream outages beyond your control), and what consequence.</p>
<p><strong>Platform view.</strong> Publish SLIs per data product on a status page or catalogue entry, with lineage so a breach upstream is visible downstream. Freshness checks in transformation tools (for example source freshness in dbt) and lineage events (for example OpenLineage) provide the raw signals.</p>
<p><strong>Few, meaningful SLOs.</strong> Three to five SLOs per data product (freshness, completeness, correctness, and serving availability where relevant) are enough. Each needs an owner and a dashboard.</p>''',
    },
    'diagrams': [
        {'id': 'terms', 'title': 'SLI, SLO, SLA and error budget',
         'caption': 'From the lab. A 99% freshness objective over 30 days allows 432 bad minutes; the history used 628.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="sl-t sl-d" class="dg">
<title id="sl-t">SLI, SLO, SLA and error budget</title>
<desc id="sl-d">The SLI measures the share of minutes with data at most 120 minutes old: 98.55 percent. The SLO targets 99 percent over 30 days. The SLA to customers is looser. The error budget is 432 minutes; 628 were used, overspent by 196.</desc>
<rect class="dg-box" x="10" y="20" width="190" height="60" rx="6"/><rect class="dg-acc" x="225" y="20" width="190" height="60" rx="6"/><rect class="dg-box" x="440" y="20" width="190" height="60" rx="6"/>
<g class="dg-txt"><text x="22" y="42">SLI: measured</text><text x="237" y="42">SLO: internal target</text><text x="452" y="42">SLA: promise</text></g>
<g class="dg-mut"><text x="22" y="64">98.55% of minutes fresh</text><text x="237" y="64">99% over 30 days</text><text x="452" y="64">looser, with consequences</text></g>
<rect class="dg-box" x="10" y="110" width="620" height="30" rx="4"/><rect class="dg-warn" x="10" y="110" width="427" height="30"/>
<line class="dg-line" x1="304" y1="100" x2="304" y2="150"/>
<g class="dg-txt"><text x="20" y="130">628 bad minutes used</text></g>
<g class="dg-mut"><text x="260" y="168">budget 432</text><text x="445" y="130">overspent by 196</text></g></svg>'''},
        {'id': 'windows', 'title': 'Alert windows and the hourly sawtooth',
         'caption': 'From the lab. Short windows see every hourly peak; longer windows see only real incidents.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="aw-t aw-d" class="dg">
<title id="aw-t">Data age sawtooth and alert windows</title>
<desc id="aw-d">Data age rises each hour and drops when a load lands, forming a sawtooth below the 120-minute threshold. During the slow week some peaks cross the threshold. Service-style windows of 1 hour and 5 minutes fired 38 alerts; batch-suited windows of 6 hours and 1 hour, and 3 days and 6 hours, fired 5.</desc>
<line class="dg-line" x1="20" y1="150" x2="620" y2="150"/>
<line class="dg-line" x1="20" y1="70" x2="620" y2="70" stroke-dasharray="5 4"/>
<g class="dg-line"><polyline fill="none" points="20,140 70,110 72,140 122,110 124,140 174,110 176,140 226,110 228,140 300,60 302,140 372,62 374,140 446,58 448,140 498,110 500,140 550,110 552,140 602,110"/></g>
<g class="dg-mut"><text x="26" y="64">120 min threshold</text><text x="26" y="168">normal hours</text><text x="300" y="168">slow hours cross the line</text></g>
<rect class="dg-warn" x="20" y="176" width="290" height="20" rx="3"/><rect class="dg-acc" x="330" y="176" width="290" height="20" rx="3"/>
<g class="dg-txt"><text x="28" y="191">1 h + 5 min windows: 38 alerts</text><text x="338" y="191">6 h + 1 h, 3 d + 6 h: 5 alerts</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Compute data SLIs and an error budget from 30 days of history, then compare alerting rules.',
        'setup': '<p>Python 3.10 or later. Nothing to install. The history is simulated and seeded, with two injected incidents.</p>',
        'steps': [
            '<strong>Read</strong> <code>history.py</code>. Where are the outage and the slow week injected?',
            '<strong>Run</strong> <code>python dataslo_lab.py</code>. Is the freshness SLO met? By how much is the budget overspent?',
            '<strong>Change</strong> the freshness threshold to 90 minutes. What happens to attainment and alerts?',
            '<strong>Read</strong> <code>slo.py</code>. Why do both windows have to exceed the threshold before an alert opens?',
            '<strong>Add</strong> a deadline SLO: data up to midnight available by 02:00 each day. How many days met it?',
            '<strong>Write</strong> an error budget policy for the finance consumer: what changes when the budget is overspent?',
        ],
        'code': [
            tested('history.py: simulated loads and data age', 'dataslo/history.py'),
            tested('slo.py: SLIs, burn rate and alerts', 'dataslo/slo.py'),
            tested('dataslo_lab.py', 'dataslo/dataslo_lab.py', 'dataslo/dataslo_lab'),
            tested('test_dataslo.py', 'dataslo/test_dataslo.py'),
        ],
        'verify': ul('Freshness 98.55% of minutes against 99%; 628 bad minutes against 432.', 'Service-style windows: 38 alerts; batch-suited windows: 5.', 'A naive breach alert fires 40 times.'),
        'extend': ul('Compute completeness per day and alert on it.', 'Publish SLIs as a small JSON status file for a catalogue page.'),
    },
    'scenarios': [
        {'id': 'sc-pager', 'title': 'Forty pages a month', 'industry': 'Insurance', 'kind': 'Alert noise', 'context': 'A freshness alert fired whenever data passed two hours old.', 'architecture': 'Hourly loads into a warehouse.', 'volume': 'Illustrative.',
         'problem': 'On-call engineers ignored pages.', 'symptoms': ul('Most pages resolved themselves within the hour.'), 'impact': 'A real outage was noticed late.',
         'investigation': ol('Compared alerts with budget use.'), 'root_cause': 'Alerting on every breach.', 'mitigation': 'Muted the alert at night.',
         'solution': 'Burn-rate alerts with windows several times the load interval; pages only when the objective is at risk.',
         'steps': ol('Define SLO.', 'Pick windows for the cycle.', 'Review alerts monthly.'), 'code': snippet('Rules', '''page:   burn >= 14.4 over 6 h AND over 1 h
ticket: burn >= 1    over 3 days AND over 6 h''', 'text'),
         'alternatives': ul('Deadline-based alerts.'), 'tradeoffs': 'Slightly later pages for small issues.', 'validation': 'Replay history.', 'monitoring': 'Alerts per month.',
         'interview': '"Page on the budget, not on every breach."'},
        {'id': 'sc-wrongtable', 'title': 'Green job, stale data', 'industry': 'Retail', 'kind': 'Measuring the wrong thing', 'context': 'Freshness was measured from job completion times.', 'architecture': 'Orchestrated loads.', 'volume': 'Illustrative.',
         'problem': 'Dashboards were stale while monitoring showed green.', 'symptoms': ul('Jobs succeeded but wrote to a renamed table.'), 'impact': 'Decisions on old data.',
         'investigation': ol('Checked max timestamps in the serving table.'), 'root_cause': 'SLI measured at the producer.', 'mitigation': 'Fixed the table name.',
         'solution': 'Freshness SLI computed from the serving table the consumer queries.',
         'steps': ol('Measure at the consumer.', 'Alert on that.', 'Keep job alerts for diagnosis.'), 'code': snippet('Serving-side freshness', '''SELECT 'claims_daily' AS table_name,
       EXTRACT(EPOCH FROM now() - MAX(data_up_to)) / 60 AS age_minutes
FROM reporting.claims_daily;'''),
         'alternatives': ul('Lineage-based checks.'), 'tradeoffs': 'A query per table per check.', 'validation': 'Matches what users see.', 'monitoring': 'Age per table.',
         'interview': '"Measure freshness where the consumer reads."'},
        {'id': 'sc-sla', 'title': 'The SLA tighter than the SLO', 'industry': 'Data provider', 'kind': 'SLA design', 'context': 'A data feed was sold with a 99.9% delivery SLA.', 'architecture': 'Daily files to customers.', 'volume': 'Illustrative.',
         'problem': 'Internal targets were 99%; penalties followed.', 'symptoms': ul('Breaches discovered by customers.'), 'impact': 'Credits paid.',
         'investigation': ol('Compared SLA with SLO and history.'), 'root_cause': 'Contract written without engineering input.', 'mitigation': 'Extra on-call cover.',
         'solution': 'SLA renegotiated below demonstrated performance, internal SLO tighter than SLA, exclusions written down.',
         'steps': ol('Measure history.', 'SLO tighter than SLA.', 'Write exclusions.'), 'code': snippet('SLA terms', '''metric: daily file delivered by 06:00 UTC
target: 99.0% of business days per quarter
internal SLO: 99.5%
exclusions: announced maintenance; upstream outages beyond the provider's control''', 'text'),
         'alternatives': ul('Tiered SLAs at higher price.'), 'tradeoffs': 'Less ambitious promise.', 'validation': 'Quarterly review.', 'monitoring': 'Delivery times.',
         'interview': '"Promise less than you achieve, and know what you achieve."'},
    ],
    'questions': [
        Q(1, 'E', 'terms', 'Conceptual', 'Define SLI, SLO and SLA.', 'Measure, target, promise.', 'SLI: a measured indicator. SLO: an internal target for it. SLA: an external promise with consequences, usually looser than the SLO.', 'Different owners and uses.', 'KPIs.', 'Using the terms interchangeably.', 'Measure, target, promise.'),
        Q(2, 'E', 'datasli', 'Multiple choice', 'Which is a data freshness SLI?', 'Consumer view.', 'Share of minutes in which the newest queryable data is under two hours old.', 'Measures what users see.', 'Job duration.', 'Measuring job success instead.', 'Age at the consumer.', '#lab',
          options=['Share of minutes with queryable data under two hours old', 'Number of jobs run', 'CPU utilisation', 'Rows in the table'], answer=0),
        Q(3, 'E', 'budget', 'Conceptual', 'What is an error budget for a 99% SLO over 30 days in minutes?', '1% of 43,200.', '432 minutes in which the SLI may be bad.', 'Allowed failure.', 'Request-based budgets.', 'Treating 99% as perfect.', '1% of the window.'),
        Q(4, 'E', 'completeness', 'Conceptual', 'How would you measure completeness?', 'Expected rows.', 'Rows loaded against rows expected (from source counts or control totals), as a share of loads meeting a tolerance such as 99.5%.', 'Catches partial loads.', 'Late-data share.', 'Assuming success means complete.', 'Compare with expected.'),
        Q(5, 'I', 'sql', 'SQL', 'Table minutes(minute, age_min). Return the share of minutes with age_min at most 120, as a percentage.', 'Conditional average.', 'SELECT ROUND(100.0 * AVG(CASE WHEN age_min <= 120 THEN 1 ELSE 0 END), 2) AS fresh_pct\nFROM minutes;', 'The freshness SLI.', 'Filter and count.', 'Averaging ages instead.', 'Share under threshold.', '#lab',
          output='With ages 10, 200, 50 and 130: 50.0.'),
        Q(6, 'I', 'coding', 'Coding', 'Write data_age_at(loads, minute): loads are (finished_minute, data_up_to_minute); return minute minus the largest data_up_to among loads finished by then, or None.', 'Filter, max.', 'def data_age_at(loads, minute):\n    done = [up_to for finished, up_to in loads if finished <= minute]\n    return minute - max(done) if done else None', 'The SLI at one minute.', 'Precompute with a sweep.', 'Using the latest finished load instead of the newest data.', 'Newest available data.', '#lab',
          output='Loads (75, 60), (140, 120), (130, 0) at minute 135 give 75; at minute 10 give None.'),
        Q(7, 'I', 'windows', 'Scenario', 'Why did 1-hour and 5-minute alert windows fire 38 times on hourly data?', 'Sawtooth.', 'Data age rises every hour; short windows see each peak as a burst of bad minutes; windows several times the load interval smooth that out.', 'Match the cycle.', 'Deadline alerts.', 'Copying service alert rules.', 'Windows longer than the cycle.', '#lab'),
        Q(8, 'I', 'twowindows', 'Conceptual', 'Why use two windows in burn-rate alerts?', 'Confirm and reset.', 'The long window shows the budget is really being spent; the short window shows it still is, so alerts start on real problems and stop soon after recovery.', 'Precision and quick reset.', 'Single window with long duration.', 'One short window.', 'Long confirms, short resets.', '#concepts'),
        Q(9, 'A', 'policy', 'Scenario', 'The freshness budget is overspent by 196 minutes. What does a good policy say?', 'Agreed in advance.', 'Pause risky pipeline changes, prioritise fixes for the causes (source outage handling, slow upstream), inform consumers, and review the SLO if it is unrealistic.', 'Budgets drive priorities.', 'Raise the threshold quietly.', 'Ignoring the budget.', 'Policy decides.', '#concepts'),
        Q(10, 'A', 'deadline', 'Architecture design', 'Finance needs yesterday\'s data by 06:00. How do you express that as an SLO?', 'Deadline.', 'Share of business days on which data up to midnight is queryable by 06:00, target such as 99% per quarter; measured at the serving table.', 'Fits batch consumers.', 'Rolling freshness.', 'Using minute-level freshness for a daily need.', 'Deadline SLO.', '#lab'),
        Q(11, 'A', 'exclusions', 'Scenario', 'What should an external data SLA state?', 'Specifics.', 'Datasets covered, the SLI and how it is measured, target and window, exclusions (maintenance, upstream outages), reporting and consequences.', 'Removes ambiguity.', 'Best-effort terms.', 'A single number.', 'Measure, target, window, exclusions.', '#scenarios'),
        Q(12, 'A', 'measure', 'Debugging', 'Monitoring is green but users say data is stale. What is wrong?', 'Where you measure.', 'The SLI is measured at the producer (job success) instead of at the serving table; measure max(data_up_to) where consumers read.', 'Consumer view.', 'Lineage checks.', 'Trusting job status.', 'Measure at the consumer.', '#scenarios'),
        Q(13, 'X', 'multi', 'Open-ended', 'A data product has freshness, completeness and correctness SLOs. How do you report one health status?', 'Worst of.', 'Show each SLI separately and a status that is the worst of them; never average them, because a perfect freshness score hides incomplete data.', 'Clarity for consumers.', 'Weighted score.', 'Averaging SLIs.', 'Worst-of status.', '#concepts'),
        Q(14, 'X', 'upstream', 'Open-ended', 'How should SLOs handle failures caused by upstream systems?', 'Count, then attribute.', 'Count them against the SLO (consumers feel them) but attribute causes; use the evidence to agree upstream SLOs and to design for upstream failure (buffers, fallbacks).', 'Honest measurement.', 'Exclude upstream failures.', 'Hiding them.', 'Count and attribute.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design the SLO set and alerting for the Calder Mutual claims data product.', 'Full set.', 'Freshness (2 hours, 99% of minutes), deadline (06:00, 99% of business days), completeness (99.5% rows, 99% of loads), correctness (checks pass, 99% of loads); burn-rate alerts with windows suited to hourly loads; budget policy; status page; monthly review.', 'Measurable promises.', 'Fewer SLOs at first.', 'Copying service SLO templates.', 'Data SLIs, fitted alerts, policy.', '#lab'),
    ],
    'mistakes': [
        M('Measuring job success', 'Easy to collect.', 'Green dashboards, stale data.', 'Measure at the serving table.', 'Diagnostic use.'),
        M('Alerting on every breach', 'Simple.', 'Ignored pages.', 'Burn-rate alerts.', 'Hard deadlines.'),
        M('Service windows for batch data', 'Copied templates.', 'Noise.', 'Windows longer than the cycle.', 'Streaming data.'),
        M('SLA tighter than SLO', 'Sales pressure.', 'Penalties.', 'SLO tighter than SLA.', 'None.')],
    'decision': {'intro': 'Which SLI for which consumer need?', 'rows': [
        ('Continuous dashboards', 'Freshness share of minutes', 'Age over time.'),
        ('Daily close', 'Deadline SLO', 'By a time each day.'),
        ('Partial loads hurt', 'Completeness', 'Rows against expected.'),
        ('Trust in numbers', 'Correctness', 'Checks passed.'),
        ('Query serving', 'Availability and latency', 'Requests succeed fast.')]},
    'assessment': {
        'quiz': [
            Z('Fresh', 'Freshness attainment in the lab history?', ['98.55%', '99%', '94.09%', '99.24%'], 'Below the objective.'),
            Z('Budget', 'Error budget for 99% over 30 days?', ['432 minutes', '43.2 minutes', '628 minutes', '196 minutes'], '1% of 43,200.'),
            Z('Over', 'By how much was the budget overspent?', ['196 minutes', '0', '432 minutes', '628 minutes'], '628 - 432.'),
            Z('Noise', 'Alerts with service-style windows?', ['38', '5', '40', '1'], 'Too short for hourly data.'),
            Z('Fit', 'Alerts with batch-suited windows?', ['5', '38', '0', '15'], 'Real incidents only.'),
            Z('SLA', 'How should an SLA relate to the SLO?', ['Looser than the SLO', 'Tighter than the SLO', 'Identical', 'Unrelated'], 'Learn before customers do.')],
        'assignment': '<p>For one data product you know, define three SLIs measured at the serving layer, set SLOs with the consumer, compute 30 days of attainment (or simulate it with the lab), design burn-rate alerts suited to its load cycle, and write the error budget policy.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: SLIs 3, SLOs and attainment 3, alerts and policy 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['SLI measures, SLO targets, SLA promises.', 'Data SLIs: freshness, completeness, correctness, serving availability.', 'Measure where consumers read.', 'Burn-rate alerts with two windows.', 'Windows longer than the load cycle.'],
        'terms': [('SLI', 'Service level indicator.'), ('SLO', 'Service level objective.'), ('SLA', 'Service level agreement.'), ('Error budget', 'Allowed shortfall.'), ('Burn rate', 'Budget spend relative to an even pace.')],
        'configs': [('freshness threshold', 'SLI', 'For example 120 minutes'), ('window', 'SLO', 'Often 28 or 30 days'), ('alert rules', 'burn, long and short window', 'Fitted to the load cycle')],
        'practices': ['Few SLOs per data product.', 'Owner per SLO.', 'Monthly review of alerts and budgets.'],
        'talking': ['Page on the budget, not on every breach.', 'Measure freshness where the consumer reads.', 'Promise less than you achieve, and know what you achieve.']},
    'references': [
        {'title': 'Google SRE book: service level objectives', 'url': 'https://sre.google/sre-book/service-level-objectives/', 'version': 'online edition', 'note': 'SLIs, SLOs and SLAs.'},
        {'title': 'Google SRE workbook: alerting on SLOs', 'url': 'https://sre.google/workbook/alerting-on-slos/', 'version': 'online edition', 'note': 'Multi-window, multi-burn-rate alerts.'},
        {'title': 'Google SRE workbook: implementing SLOs', 'url': 'https://sre.google/workbook/implementing-slos/', 'version': 'online edition', 'note': 'Choosing and measuring SLIs.'},
        {'title': 'dbt: source freshness', 'url': 'https://docs.getdbt.com/reference/resource-properties/freshness', 'version': 'current', 'note': 'Freshness checks on sources.'},
        {'title': 'OpenLineage documentation', 'url': 'https://openlineage.io/docs/', 'version': 'current', 'note': 'Lineage events for data observability.'}],
}
