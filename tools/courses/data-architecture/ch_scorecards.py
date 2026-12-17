"""Chapter: Quality scorecards, alerts and operational dashboards (Module 14).

Original explanations, examples and diagrams. Tested code: tools/course_code/scorecards (Python standard library).
All data is generated. Larkspur Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'scorecards-dashboards',
    'title': 'Quality Scorecards, Alerts and Operational Dashboards: Budgets, Burn Rates and No Averages',
    'description': 'Build a data quality scorecard on SLIs, SLOs and error budgets, alert on burn rate instead of '
                   'every failure, and design dashboards that do not hide the worst.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Databricks SQL alerts and CloudWatch shown as untested snippets.',
    'lab_minutes': 40,
    'prerequisites': ['SLAs, SLOs and SLIs for data platforms (Module 10).', 'Data quality dimensions and profiling (this module).',
                      'Pipeline observability: metrics, logs and traces (this module).'],
    'objectives': [
        'Define a data SLI per run and an SLO target per tier.',
        'Compute error budget left, a weighted quality score and a weekly trend for each dataset.',
        'Alert on error-budget burn rate over a short and a long window.',
        'Explain why a company-wide average hides failing critical datasets.',
        'Design scorecards for owners and dashboards for operations.',
    ],
    'why': '<p>Larkspur Bank has quality checks everywhere and still finds problems late. One alert fires for every failed run, so people mute the channel. The monthly dashboard shows one number, 98.83%, and everyone relaxes. Meanwhile the tier-1 table that feeds the regulatory report is below its SLO.</p>'
           '<p>The lab runs eight datasets hourly for 28 days. Alerting on every bad run gives 63 alerts, 27 of them from a marketing feed that is inside its looser SLO. Alerting on error-budget burn rate gives 3: a page and a ticket for gold.daily_totals on day 22, and a ticket for gold.customer_360\'s slow decline. The scorecard sorts by tier and SLI rather than by an average, so gold.daily_totals shows RED at 97.62% against 99%, with its budget overspent by 138%.</p>',
    'roles': ['Data Reliability Engineer', 'Data Product Owner', 'Data Engineer', 'Head of Data'],
    'outcomes': ['A scorecard per data product.', 'Burn-rate alert rules.', 'Dashboards by audience.'],
    'concepts': {
        'simple': ul(
            '<strong>SLI</strong>: the share of runs that were good (on time and checks passed).',
            '<strong>SLO</strong>: the target for the SLI, set by tier (99% for tier 1, 95% for tier 3).',
            '<strong>Error budget</strong>: the bad runs the SLO allows. 1% of 672 runs is 6.7 bad runs in 28 days.',
            '<strong>A scorecard</strong> shows each data product against its target; <strong>a dashboard</strong> helps operators act now.'),
        'intermediate': '''
<p><strong>What goes on the scorecard.</strong> Per dataset: tier, owner, SLO, SLI over 28 days, error budget left, a weighted quality score (completeness, validity, timeliness, reconciliation), the trend against last week, and a status. RED means the SLI is below the SLO. AMBER means less than half the budget is left. Sort by tier, then by SLI, so the worst critical dataset is at the top.</p>
<p><strong>No single average.</strong> Averaging eight SLIs gives 98.83%, which looks fine. It mixes tiers with different targets, and the failing tier-1 dataset barely moves it. Report the worst tier-1 dataset, the count of RED by tier, and the list, never one number.</p>
<p><strong>Quality score versus SLI.</strong> gold.daily_totals has a 99.34% quality score but a 97.62% SLI. Averaged dimensions soften a failure; a binary good-run SLI does not. Use the SLI for the SLO and the dimensions to explain it.</p>''',
        'advanced': '''
<p><strong>Burn rate.</strong> Burn rate is the bad-run rate in a window divided by the allowed rate <code>(1 - SLO)</code>. A burn rate of 1 uses the budget exactly over the period. Page when a short window burns fast: 12 hours at 14.4 or more, which is 2% of a 28-day budget gone in 12 hours. Open a ticket when a long window burns steadily: 7 days at 2 or more. Evaluate a window only once it is full, or the first hours of a period raise false alarms.</p>
<p><strong>Why it works.</strong> Single failures inside the budget never alert, so the marketing feed (95.98% against 95%) stays quiet. A 14-hour reconciliation failure pages within the first hour. A slow decline appears as a ticket and as a falling trend on the scorecard (gold.customer_360: -2.98%, with 18% of its budget left).</p>
<p><strong>Budget policy.</strong> Agree in advance what happens when the budget is spent: freeze risky releases to that dataset, prioritise reliability work, and review the SLO itself if it is wrong. Without a policy, a budget is just another number.</p>''',
        'architect': '''
<p><strong>Audiences.</strong> Executives see RED and AMBER counts by tier and their trend. Data product owners see their scorecard, budget and open breaks. Operators see live run status, burn rates, open alerts and a link to each run\'s trace. Each view serves a decision, so don\'t build one dashboard for everyone.</p>
<p><strong>Data model.</strong> Store run results (dataset, run time, good, dimension scores) in one table, with SLO targets in the catalogue next to owner and tier. Scorecards and alerts are then queries, and every number links back to runs.</p>
<p><strong>Alert hygiene.</strong> Every alert has an owner, a runbook and a severity. Track pages per week and the share that needed action. Delete alerts nobody acts on, and group repeats into one incident.</p>''',
    },
    'diagrams': [
        {'id': 'alerts', 'title': '63 alerts or 3',
         'caption': 'From the lab: burn-rate alerting fires only on the two real problems.',
         'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="al-t al-d" class="dg">
<title id="al-t">Alert comparison</title>
<desc id="al-d">Alert on every bad run: 63 alerts, 27 from marketing_extract which is within its SLO. Burn-rate alerts: 3 — page and ticket for gold.daily_totals on day 22, ticket for gold.customer_360 on day 26.</desc>
<rect class="dg-warn" x="20" y="30" width="560" height="35"/><text class="dg-txt" x="30" y="52">every bad run: 63 alerts (27 from a feed inside its SLO)</text>
<rect class="dg-acc" x="20" y="85" width="40" height="35"/><text class="dg-txt" x="70" y="107">burn rate: 3 alerts, all real</text>
<text class="dg-mut" x="20" y="145">page: 12 h burn >= 14.4    ticket: 7-day burn >= 2</text></svg>'''},
        {'id': 'avg', 'title': 'The average that hides',
         'caption': 'One number looks healthy while a tier-1 dataset is below its SLO.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="av-t av-d" class="dg">
<title id="av-t">Average versus worst</title>
<desc id="av-d">Company-wide average SLI 98.83 percent. Worst tier-1 dataset gold.daily_totals 97.62 percent against a 99 percent SLO; budget overspent 138 percent.</desc>
<rect class="dg-box" x="20" y="40" width="280" height="70"/><text class="dg-txt" x="30" y="65">average of 8 datasets</text><text class="dg-mut" x="30" y="90">98.83% (looks fine)</text>
<rect class="dg-warn" x="340" y="40" width="280" height="70"/><text class="dg-txt" x="350" y="65">worst tier 1: gold.daily_totals</text><text class="dg-mut" x="350" y="90">97.62% vs 99%, RED</text></svg>'''},
    ],
    'lab': {
        'goal': 'Build a 28-day scorecard for eight datasets and compare naive and burn-rate alerting.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python score_lab.py</code>. Which datasets would you discuss at the weekly review, and why?',
            '<strong>Explain</strong> why gold.daily_totals has a 99.34% quality score but is RED.',
            '<strong>Change</strong> the page window to 6 hours. How many pages, and are they useful?',
            '<strong>Remove</strong> the full-window rule and find the false alarm it was preventing.',
            '<strong>Add</strong> a summary line per tier: RED, AMBER and GREEN counts.',
        ],
        'code': [
            tested('score.py: SLI, budget, scorecard, burn-rate alerts', 'scorecards/score.py'),
            tested('score_lab.py', 'scorecards/score_lab.py', 'scorecards/score_lab'),
            tested('test_score.py', 'scorecards/test_score.py'),
        ],
        'verify': ul('gold.daily_totals RED: 97.62% against 99%, budget -138%.', 'Average 98.83%.', 'Naive 63 alerts; burn-rate 3.'),
        'extend': ul('Write the scorecard as a SQL view over a run-results table.', 'Add a budget policy that blocks releases when budget is below zero.'),
    },
    'scenarios': [
        {'id': 'sc-mute', 'title': 'The muted channel', 'industry': 'Banking', 'kind': 'Alert fatigue', 'context': 'An alert per failed check.', 'architecture': 'Chat channel.', 'volume': '60+ a month.',
         'problem': 'Real alert ignored.', 'symptoms': ul('Channel muted.'), 'impact': 'Late detection.',
         'investigation': ol('Alert review: actionable share.'), 'root_cause': 'Alerting on causes, not budget.', 'mitigation': 'Burn-rate alerts.',
         'solution': 'Page on fast burn, ticket on slow burn, owners and runbooks on every alert.',
         'steps': ol('SLOs per tier.', 'Burn rules.', 'Review monthly.'),
         'code': snippet('Burn-rate query (untested)', '''SELECT dataset,
       AVG(CASE WHEN good THEN 0 ELSE 1 END) / (1 - slo) AS burn_12h
FROM run_results JOIN slo_targets USING (dataset)
WHERE run_time >= current_timestamp() - INTERVAL 12 HOURS
GROUP BY dataset, slo
HAVING burn_12h >= 14.4''', 'sql', 'untested'),
         'alternatives': ul('Static thresholds per dataset.'), 'tradeoffs': 'SLO setup effort.', 'validation': 'Back-test on history.', 'monitoring': 'Pages per week.',
         'interview': '"Alert on the budget, not on every failure."'},
        {'id': 'sc-avg', 'title': 'The 98.83% board slide', 'industry': 'Banking', 'kind': 'Reporting', 'context': 'Monthly quality KPI.', 'architecture': 'Executive dashboard.', 'volume': 'One number.',
         'problem': 'Failing tier-1 hidden.', 'symptoms': ul('KPI green.', 'Regulator finds errors.'), 'impact': 'Trust lost.',
         'investigation': ol('Per-dataset SLIs.'), 'root_cause': 'Averaging across tiers.', 'mitigation': 'New slide.',
         'solution': 'Report RED counts by tier and the worst tier-1 dataset.',
         'steps': ol('Tiered view.', 'Worst-of.', 'Trend.'), 'code': snippet('Executive view', '''tier 1: 1 RED, 1 AMBER, 1 GREEN   worst: gold.daily_totals 97.62% (SLO 99%)''', 'text'),
         'alternatives': ul('Weighted average.'), 'tradeoffs': 'Less tidy slide.', 'validation': 'Stakeholder review.', 'monitoring': 'RED count trend.',
         'interview': '"Never average away the worst critical dataset."'},
        {'id': 'sc-budget', 'title': 'The budget nobody spent wisely', 'industry': 'Banking', 'kind': 'Policy', 'context': 'Releases continued while RED.', 'architecture': 'CI/CD.', 'volume': 'Weekly releases.',
         'problem': 'More failures.', 'symptoms': ul('Budget overspent.'), 'impact': 'Repeat incidents.',
         'investigation': ol('Release history.'), 'root_cause': 'No budget policy.', 'mitigation': 'Freeze.',
         'solution': 'Agreed policy: overspent budget freezes risky releases and prioritises reliability work.',
         'steps': ol('Write policy.', 'Gate in CI.'), 'code': snippet('CI gate', '''if budget_left(dataset) < 0 and change.risk != "fix": block("error budget spent")''', 'python', 'illustrative'),
         'alternatives': ul('Manual approval.'), 'tradeoffs': 'Slower features.', 'validation': 'Policy drill.', 'monitoring': 'Budget per dataset.',
         'interview': '"A budget without a policy is just another number."'},
    ],
    'questions': [
        Q(1, 'E', 'sli', 'Conceptual', 'What is a data SLI in the lab?', 'Good runs.', 'The share of runs that were on time with checks passed.', 'Foundations.', 'Uptime.', 'Job success only.', 'Good-run share.'),
        Q(2, 'E', 'budget', 'Multiple choice', 'A 99% SLO over 672 runs allows how many bad runs?', 'Budget.', 'About 6.7.', 'SLOs.', 'Zero.', 'Treating SLO as 100%.', '1% of runs.', '#concepts',
          options=['About 6.7', '0', '67', '1'], answer=0),
        Q(3, 'E', 'scorecard', 'Conceptual', 'Name five columns on a quality scorecard.', 'Columns.', 'Tier, owner, SLO, SLI, error budget left (also quality score, trend, status).', 'Scorecards.', 'One KPI.', 'No owner.', 'Per dataset.'),
        Q(4, 'E', 'avg', 'Conceptual', 'Why not report one average?', 'Hides.', 'It mixes tiers and hides the worst critical dataset (98.83% average, tier-1 RED).', 'Reporting.', 'Simplicity.', 'Averaging.', 'Worst-of.'),
        Q(5, 'I', 'burn', 'Scenario', 'What is a burn rate of 14.4 over 12 hours?', 'Speed.', 'Budget used 14.4 times faster than allowed: 2% of a 28-day budget in 12 hours.', 'Alerting.', 'An error count.', 'Ignoring windows.', 'Fast burn.', '#concepts'),
        Q(6, 'I', 'quiet', 'Scenario', 'Why does the marketing feed not alert with burn rates?', 'Within SLO.', 'Its failures are spread out and within its 95% SLO (95.98%), so no window burns fast enough.', 'Analysis.', 'It is muted.', 'Alerting on every failure.', 'Within budget.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write a burn-rate function for a window of runs.', 'Ratio.', "def burn(runs, target):\n    bad = sum(not r['good'] for r in runs) / len(runs)\n    return bad / (1 - target)", 'Alerting.', 'Counts.', 'No target.', 'Bad rate over allowed.', '#lab',
          output='12 runs with 3 bad at 99% -> 25.0'),
        Q(8, 'I', 'sql', 'SQL', 'Compute 28-day SLI and budget left per dataset.', 'Aggregate.', "SELECT dataset, slo,\n       AVG(CASE WHEN good THEN 1.0 ELSE 0 END) AS sli,\n       1 - SUM(CASE WHEN good THEN 0 ELSE 1 END) / ((1 - slo) * COUNT(*)) AS budget_left\nFROM run_results JOIN slo_targets USING (dataset)\nWHERE run_time >= current_date() - INTERVAL 28 DAYS\nGROUP BY dataset, slo\nORDER BY sli;", 'Scorecards.', 'Spreadsheet.', 'Average of averages.', 'Group by dataset.', '#lab',
          output='gold.daily_totals  0.99  sli 0.9762  budget_left -1.38'),
        Q(9, 'A', 'qs', 'Scenario', 'Quality score 99.34% but SLI 97.62%. Which drives the SLO?', 'SLI.', 'The SLI: averaged dimensions soften failures; the binary good-run SLI does not. Dimensions explain why.', 'Design.', 'Quality score.', 'Averaged scores.', 'SLI.', '#lab'),
        Q(10, 'A', 'window', 'Scenario', 'Why evaluate burn only on full windows?', 'Cold start.', 'Partial windows at the start of a period give unstable rates and false alarms.', 'Alerting.', 'No reason.', 'Partial windows.', 'Full windows.', '#lab'),
        Q(11, 'A', 'audience', 'Scenario', 'What do executives, owners and operators each need?', 'Audiences.', 'Executives: RED/AMBER counts by tier and trend. Owners: their scorecard and budget. Operators: live runs, burn, alerts, traces.', 'Dashboards.', 'One dashboard.', 'Same view for all.', 'By decision.', '#concepts'),
        Q(12, 'A', 'policy', 'Scenario', 'The budget is overspent. What happens?', 'Policy.', 'Per the agreed policy: freeze risky releases, prioritise reliability work, review whether the SLO is right.', 'Governance.', 'Nothing.', 'No policy.', 'Agreed actions.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design scorecards and alerting for Larkspur Bank\'s 120 data products.', 'Components.', 'Run-results table; SLO, tier and owner in the catalogue; scorecard views; burn-rate rules (fast page, slow ticket) with runbooks; budget policy in CI; executive, owner and operator dashboards; alert review metrics.', 'Synthesis.', 'One dashboard.', 'Alert per failure.', 'SLO-based.', '#concepts'),
        Q(14, 'X', 'slo', 'Open-ended', 'How do you set SLO targets for new data products?', 'Setting.', 'Start from consumer needs and tier, observe a baseline for a few weeks, set slightly below achievable, review quarterly.', 'SLOs.', '100%.', 'Aspirational targets.', 'Measured baseline.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools help on Databricks and AWS?', 'Stack.', 'Delta run-results tables; Databricks SQL dashboards and alerts; data quality monitoring; CloudWatch metrics, alarms and dashboards; SNS or paging tools for routing.', 'Tooling.', 'Spreadsheet.', 'Tool before SLOs.', 'SLOs first.', '#concepts'),
    ],
    'mistakes': [
        M('Alert on every failure', 'Thorough.', 'Muted channels.', 'Burn-rate alerts.', 'Tiny critical datasets.'),
        M('One company average', 'Simple.', 'Hides the worst.', 'Worst-of by tier.', 'None.'),
        M('Averaged quality score as SLO', 'Looks precise.', 'Softens failures.', 'Binary SLI.', 'Explanatory view.'),
        M('Budget with no policy', 'Easy.', 'No change in behaviour.', 'Agreed policy.', 'None.')],
    'decision': {'intro': 'Which view for which purpose?', 'rows': [
        ('Wake someone up', 'Fast burn page', 'Budget at risk now.'),
        ('Plan work', 'Slow burn ticket and trend', 'Gradual decline.'),
        ('Weekly review', 'Scorecard by tier and SLI', 'Owners act.'),
        ('Board', 'RED counts by tier, worst tier-1', 'No averages.')]},
    'assessment': {
        'quiz': [
            Z('Naive', 'Alerts on every bad run?', ['63', '3', '27', '672'], 'Noise.'),
            Z('Burn', 'Burn-rate alerts?', ['3', '63', '0', '8'], 'Real only.'),
            Z('Avg', 'Company-wide average?', ['98.83%', '97.62%', '99%', '95.98%'], 'Hides.'),
            Z('Red', 'RED dataset?', ['gold.daily_totals', 'marketing_extract', 'gold.customer_360', 'reg_report'], 'Tier 1.'),
            Z('Budget', 'Its budget left?', ['-138%', '18%', '40%', '0%'], 'Overspent.'),
            Z('Mkt', 'marketing_extract SLI?', ['95.98%', '95%', '99.85%', '97.62%'], 'Within SLO.')],
        'assignment': '<p>For data products you know, define SLIs, SLOs by tier, the scorecard layout, burn-rate rules, a budget policy and three dashboards by audience.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: SLIs and SLOs 3, scorecard 2, alerting 3, dashboards 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['SLI per run, SLO per tier.', 'Budget = (1 - SLO) x runs.', 'Burn = bad rate / allowed rate.', 'Fast page, slow ticket.', 'Full windows only.', 'No averages across tiers.'],
        'terms': [('SLI', 'Measured good share.'), ('SLO', 'Target for the SLI.'), ('Error budget', 'Allowed bad runs.'), ('Burn rate', 'Speed of budget use.'), ('Scorecard', 'Per-product view against targets.')],
        'configs': [('DATASETS', 'score.py', 'Owner, tier, SLO'), ('fast', 'score.py', '12 h, 14.4'), ('slow', 'score.py', '168 h, 2.0')],
        'practices': ['SLOs in the catalogue.', 'Runbook per alert.', 'Monthly alert review.', 'Budget policy in CI.'],
        'talking': ['Alert on the budget, not on every failure.', 'Never average away the worst.', 'A budget without a policy is just a number.']},
    'references': [
        {'title': 'Google SRE workbook: alerting on SLOs', 'url': 'https://sre.google/workbook/alerting-on-slos/', 'version': '2018', 'note': 'Burn rates.'},
        {'title': 'Databricks: dashboards', 'url': 'https://docs.databricks.com/aws/en/dashboards/', 'version': 'current', 'note': 'AI/BI dashboards.'},
        {'title': 'Amazon CloudWatch dashboards', 'url': 'https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Dashboards.html', 'version': 'current', 'note': 'Operational views.'}],
}
