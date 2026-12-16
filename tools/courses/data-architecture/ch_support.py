"""Chapter: Operational support models and cost trade-offs (Module 10).

Original explanations, examples and diagrams. Tested code: tools/course_code/support. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'operations-support-model',
    'title': 'Operational Support Models and Cost Trade-offs',
    'description': 'Business hours, on-call, follow-the-sun or hybrid support compared on a year of incidents, with error '
                   'budgets, alert quality and managed-service cost.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Incident mix, fix times, team sizes and costs are labelled assumptions.',
    'lab_minutes': 40,
    'prerequisites': ['SLAs, SLOs and SLIs (this module).', 'Lakehouse operations and monitoring (Module 7).'],
    'objectives': [
        'Compare support models by time to resolve, out-of-hours load and cost.',
        'Use an error budget to show when faster recovery matters more than more people.',
        'Measure alert precision and reduce pages that need no action.',
        'Compare self-managed and managed services on total cost of ownership, including people.',
        'Write a support model for a data platform: severities, coverage, escalation and runbooks.',
    ],
    'why': '<p>Calder Mutual\'s data platform team worked business hours. Incidents at night waited until morning: over a year, 7 severity 1 incidents cost 6,164 minutes from start to fix. The team moved to 24×7 on-call and cut that to 725 minutes, but engineers were paged 92 times out of hours, mostly for low-severity issues, and two left within a year.</p>'
           '<p>The lab replays one deterministic year of 120 incidents under four support models. Paging only for severities 1 and 2 keeps the 725 minutes for severity 1, cuts out-of-hours pages from 92 to 28, and costs 5.6 units against 7.0. But no staffing model meets a 99.9% objective (525.6 minutes a year) while each severity 1 fix takes 90 minutes; automated rollback that fixes in 30 does (305 minutes). Tuning alerts takes pages from 17.3 to 5.0 a week, and a managed event log costs 162 units a year against 240 to run it yourself, unless your team runs it in 30 hours a month.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'Engineering Manager', 'SRE'],
    'outcomes': ['A support model with numbers.', 'An alert-tuning method.', 'A total-cost comparison method.'],
    'concepts': {
        'simple': ul(
            '<strong>Support model</strong>: who responds to problems, when, and how fast.',
            '<strong>Severity</strong>: how bad an incident is; it decides who is woken up.',
            '<strong>On-call</strong>: an engineer reachable outside working hours for urgent incidents.',
            '<strong>Follow-the-sun</strong>: teams in different time zones hand over so someone is always at work.',
            '<strong>Runbook</strong>: written steps for handling a known problem.'),
        'intermediate': '''
<p><strong>Time to resolve has two parts.</strong> Waiting until someone responds, and fixing. Business-hours support makes night and weekend incidents wait: 6,164 minutes for severity 1 over the lab\'s year. On-call cuts the waiting: 725. Follow-the-sun cuts it a little more (665) and removes out-of-hours pages, but needs about twice the people (10.3 units against 7.0).</p>
<p><strong>Page by severity.</strong> Severity 3 issues (a late non-critical report) can wait for morning. Paging only for severities 1 and 2 gives the same severity 1 time as full on-call, pages 28 times a year instead of 92, and costs less. Define severities by business impact, in writing, with examples.</p>
<p><strong>Error budgets set the bar.</strong> A 99.9% availability objective allows 525.6 minutes of outage a year. Seven severity 1 incidents that each take 90 minutes to fix use 630 minutes before anyone waits at all. Faster response cannot fix that; faster recovery can. With automated rollback (30 minutes), on-call reaches 305 minutes.</p>''',
        'advanced': '''
<p><strong>Alert quality.</strong> Precision is the share of alerts that needed action. At 900 alerts a year and 180 actionable (20%), on-call engineers learn to ignore pages. Removing noisy rules, alerting on symptoms that users see (late data, failed SLO) rather than causes, and routing non-urgent alerts to tickets takes the lab to 260 alerts and 65% precision, 5.0 a week, losing only 10 actionable alerts that move to daytime tickets.</p>
<p><strong>Escalation and runbooks.</strong> A tiered model: first responders follow runbooks (restart, rerun, roll back), platform engineers handle what runbooks do not cover, and component owners or vendors handle deep faults. Every severity 1 and 2 incident gets a blameless review with actions, and recurring fixes become automation.</p>
<p><strong>Total cost of ownership.</strong> Compare infrastructure plus people. Self-managing an event log at 8 units a month of infrastructure plus 120 hours of operations at 0.1 per hour is 240 a year; a managed service at 12 a month plus 15 hours is 162. If your team runs it in 30 hours a month, self-managed is 132. Measure your hours; they decide.</p>''',
        'architect': '''
<p><strong>Design for operability.</strong> Support cost follows design: idempotent jobs that can be rerun, automated rollback, clear ownership per pipeline, and data quality checks that fail loudly. Each reduces fix time or the need for people at night.</p>
<p><strong>Choose coverage per service.</strong> Not every pipeline needs 24×7 support. Tie coverage to the service objectives: real-time fraud scoring may need on-call; a monthly finance mart does not.</p>
<p><strong>Count people as cost.</strong> Include on-call allowances, training, and attrition risk from out-of-hours load. A model that pages 92 times a year has a cost that does not appear on the cloud bill.</p>
<p><strong>Review quarterly.</strong> Incident counts, time to resolve, pages per person, alert precision and support cost per service. Change the model when the numbers change.</p>''',
    },
    'diagrams': [
        {'id': 'models', 'title': 'Four support models on the same year',
         'caption': 'From the lab. Severity 1 minutes from start to resolution, out-of-hours pages and yearly cost units.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="su-t su-d" class="dg">
<title id="su-t">Support models compared</title>
<desc id="su-d">Business hours only: 6,164 severity 1 minutes, no pages, cost 5.0. 24 by 7 on-call: 725 minutes, 92 pages, cost 7.0. Follow-the-sun: 665 minutes, no pages, cost 10.3. On-call for severities 1 and 2: 725 minutes, 28 pages, cost 5.6.</desc>
<g class="dg-mut"><text x="10" y="34">business hours only</text><text x="10" y="74">24×7 on-call</text><text x="10" y="114">follow-the-sun</text><text x="10" y="154">on-call for sev 1-2</text></g>
<rect class="dg-warn" x="170" y="22" width="420" height="18" rx="2"/><rect class="dg-box" x="170" y="62" width="49" height="18" rx="2"/><rect class="dg-box" x="170" y="102" width="45" height="18" rx="2"/><rect class="dg-acc" x="170" y="142" width="49" height="18" rx="2"/>
<g class="dg-txt"><text x="420" y="58">6,164 min · 0 pages · 5.0</text><text x="228" y="76">725 min · 92 pages · 7.0</text><text x="224" y="116">665 min · 0 pages · 10.3</text><text x="228" y="156">725 min · 28 pages · 5.6</text></g>
<text class="dg-mut" x="170" y="190">bar length: severity 1 minutes</text></svg>'''},
        {'id': 'budget', 'title': 'Response is not enough: the error budget',
         'caption': 'From the lab. Severity 1 outage minutes against a 99.9% objective with 90-minute and 30-minute fixes.',
         'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="eb-t eb-d" class="dg">
<title id="eb-t">Error budget</title>
<desc id="eb-d">The budget line is 525.6 minutes. With 90-minute fixes, on-call reaches 725 and follow-the-sun 665, both over. With 30-minute automated rollback, on-call reaches 305 and follow-the-sun 245, both within budget.</desc>
<g class="dg-mut"><text x="10" y="34">on-call, 90-min fix</text><text x="10" y="70">follow-the-sun, 90-min fix</text><text x="10" y="106">on-call, 30-min rollback</text><text x="10" y="142">follow-the-sun, 30-min rollback</text></g>
<rect class="dg-warn" x="230" y="22" width="290" height="16" rx="2"/><rect class="dg-warn" x="230" y="58" width="266" height="16" rx="2"/><rect class="dg-acc" x="230" y="94" width="122" height="16" rx="2"/><rect class="dg-acc" x="230" y="130" width="98" height="16" rx="2"/>
<line class="dg-line" x1="440" y1="12" x2="440" y2="160" stroke-dasharray="5 4"/>
<g class="dg-txt"><text x="528" y="35">725</text><text x="504" y="71">665</text><text x="360" y="107">305</text><text x="336" y="143">245</text><text x="400" y="174">budget 525.6</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Compare four support models on a year of incidents, test them against an error budget, and compare alert tuning and managed-service cost.',
        'setup': '<p>Python 3.10 or later. Nothing to install. The incident year is generated deterministically; replace it with your own incident history for real decisions.</p>',
        'steps': [
            '<strong>Read</strong> <code>support.py</code>. How does an incident\'s start time change its waiting time under each model?',
            '<strong>Run</strong> <code>python support_lab.py</code>. Why does follow-the-sun cost more but page nobody?',
            '<strong>Change</strong> the severity 1 fix time to 60 minutes. Does any model meet the 99.9% budget?',
            '<strong>Add</strong> a model: on-call for severity 1 only. What happens to severity 2 minutes and pages?',
            '<strong>Change</strong> the self-managed operations hours until both options cost the same. What would you need to believe to choose self-managed?',
            '<strong>Write</strong> a support model for a platform you know: severities with examples, coverage per service, escalation tiers, runbooks and review cadence.',
        ],
        'code': [
            tested('support.py: incidents, models and costs', 'support/support.py'),
            tested('support_lab.py', 'support/support_lab.py', 'support/support_lab'),
            tested('test_support.py', 'support/test_support.py'),
        ],
        'verify': ul('120 incidents: 7, 29 and 84 by severity; 28 in business hours.', 'Severity 1 minutes: 6,164; 725; 665; 725.', 'Pages: 0; 92; 0; 28.', 'With 30-minute rollback: 305 and 245 minutes, within 525.6.', 'Managed 162 against self-managed 240 a year.'),
        'extend': ul('Add incident load per engineer per week and flag burnout risk.', 'Add escalation: severity 1 incidents not fixed in 60 minutes page a second engineer.'),
    },
    'scenarios': [
        {'id': 'sc-night', 'title': 'The overnight failure found at nine', 'industry': 'Insurance', 'kind': 'Coverage gap', 'context': 'A nightly claims load failed at 01:00; the team started at 09:00.', 'architecture': 'Batch pipelines, business-hours support.', 'volume': 'Illustrative.',
         'problem': 'Morning reports were missing; regulators\' daily file was late.', 'symptoms': ul('Failure alert unread for eight hours.'), 'impact': 'Late regulatory submission.',
         'investigation': ol('Listed incidents by start time and severity.'), 'root_cause': 'No out-of-hours coverage for a regulated deadline.', 'mitigation': 'Manual rerun at 09:30.',
         'solution': 'On-call for severities 1 and 2; the regulatory pipeline classed severity 1; automatic rerun before paging.',
         'steps': ol('Classify services.', 'Page by severity.', 'Automate first response.'), 'code': snippet('Severity routing (illustrative)', '''routes:
  - match: {severity: [1, 2]}
    action: page_on_call
  - match: {severity: [3]}
    action: create_ticket   # handled in business hours''', 'yaml'),
         'alternatives': ul('Follow-the-sun.'), 'tradeoffs': 'On-call cost and load.', 'validation': 'Time to resolve for severity 1.', 'monitoring': 'Pages per person per week.',
         'interview': '"Coverage follows the service objective, not the org chart."'},
        {'id': 'sc-noise', 'title': 'Pages nobody read', 'industry': 'E-commerce', 'kind': 'Alert noise', 'context': 'On-call received 17 pages a week, mostly harmless.', 'architecture': 'Alerts on every task failure and threshold.', 'volume': 'Illustrative.',
         'problem': 'A real outage page was missed among noise.', 'symptoms': ul('Low alert precision.', 'Acknowledged without action.'), 'impact': 'Two-hour outage of order data.',
         'investigation': ol('Labelled a quarter of alerts actionable or not.'), 'root_cause': 'Alerts on causes, retries and duplicates.', 'mitigation': 'Muted the noisiest rules.',
         'solution': 'Alert on user-visible symptoms and SLOs; send the rest to tickets; review precision monthly.',
         'steps': ol('Label alerts.', 'Remove or route noise.', 'Track precision.'), 'code': snippet('Alert precision (illustrative SQL)', '''SELECT rule_name, COUNT(*) AS alerts,
       AVG(CASE WHEN action_taken THEN 1.0 ELSE 0 END) AS precision
FROM alerts
WHERE fired_at >= CURRENT_DATE - INTERVAL '90' DAY
GROUP BY rule_name
ORDER BY precision, alerts DESC;'''),
         'alternatives': ul('Alert grouping and deduplication.'), 'tradeoffs': 'Some early warnings become tickets.', 'validation': 'Precision above an agreed level.', 'monitoring': 'Pages per week.',
         'interview': '"Every page should need a human, now."'},
        {'id': 'sc-tco', 'title': 'Cheap infrastructure, expensive people', 'industry': 'Media', 'kind': 'Cost trade-off', 'context': 'A team self-managed its event log to save on service fees.', 'architecture': 'Self-managed cluster.', 'volume': 'Illustrative.',
         'problem': 'Two engineers spent much of their time on upgrades and incidents.', 'symptoms': ul('Operations hours growing monthly.'), 'impact': 'Delayed product work.',
         'investigation': ol('Logged operations hours for a quarter.'), 'root_cause': 'People time not counted in the cost comparison.', 'mitigation': 'Froze upgrades.',
         'solution': 'Moved to a managed service after a total-cost comparison including people.',
         'steps': ol('Log hours.', 'Compare total cost.', 'Decide and revisit.'), 'code': snippet('Total cost', '''tco_year = (infra_per_month + ops_hours_per_month * cost_per_hour) * 12''', 'python'),
         'alternatives': ul('Automate operations to cut hours.'), 'tradeoffs': 'Less control; provider limits.', 'validation': 'Hours and cost after the move.', 'monitoring': 'Cost per service including people.',
         'interview': '"The cheapest infrastructure can be the most expensive system."'},
    ],
    'questions': [
        Q(1, 'E', 'parts', 'Conceptual', 'What are the two parts of time to resolve?', 'Wait and fix.', 'Waiting for someone to respond, and the time to fix once they do.', 'Different levers.', 'Automation for both.', 'Focusing only on response.', 'Respond plus fix.'),
        Q(2, 'E', 'sev', 'Multiple choice', 'Which incidents should page someone at night?', 'Impact.', 'Those whose severity, defined by business impact, cannot wait until morning.', 'Protect people and services.', 'Page everything.', 'Undefined severities.', 'By severity.', '#concepts',
          options=['High-severity incidents defined by business impact', 'Every failed task', 'Only incidents reported by customers', 'None'], answer=0),
        Q(3, 'E', 'fts', 'Conceptual', 'What does follow-the-sun trade?', 'People.', 'Fewer out-of-hours pages and fast response, for roughly twice the staff and handover overhead.', 'Cost against load.', 'On-call.', 'Ignoring handovers.', 'People for sleep.'),
        Q(4, 'E', 'budget', 'Conceptual', 'How many outage minutes a year does 99.9% allow?', 'Arithmetic.', '525.6 minutes (0.1% of 525,600).', 'Error budgets.', 'Monthly budgets.', 'Forgetting fix time.', 'Minutes in a year × 0.001.'),
        Q(5, 'I', 'sql', 'SQL', 'alerts(rule_name, action_taken boolean). Find rules with precision under 25%.', 'Share actionable.', 'SELECT rule_name,\n       AVG(CASE WHEN action_taken THEN 1.0 ELSE 0 END) AS precision\nFROM alerts\nGROUP BY rule_name\nHAVING AVG(CASE WHEN action_taken THEN 1.0 ELSE 0 END) < 0.25;', 'Find noise.', 'Label alerts weekly.', 'Muting without measuring.', 'Precision per rule.', '#scenarios',
          output='Rules to remove, rewrite or route to tickets.'),
        Q(6, 'I', 'coding', 'Coding', 'Write tco(infra_month, ops_hours_month, hour_cost, months=12).', 'Infra plus people.', 'def tco(infra_month, ops_hours_month, hour_cost, months=12):\n    return (infra_month + ops_hours_month * hour_cost) * months', 'Include people.', 'Add licences and training.', 'Infra only.', 'Both costs.', '#lab',
          output='(8, 120, 0.1) gives 240.0; (12, 15, 0.1) gives 162.0.'),
        Q(7, 'I', 'hybrid', 'Scenario', 'Why page only severities 1 and 2?', 'Same outcome, less load.', 'In the lab severity 1 time is unchanged (725 minutes) while pages fall from 92 to 28 and cost drops; severity 3 can wait for morning.', 'Protect on-call.', 'Full on-call.', 'Paging low severity.', 'Page what cannot wait.', '#lab'),
        Q(8, 'I', 'fix', 'Scenario', 'On-call is in place but the 99.9% objective is still missed. What next?', 'Fix time.', 'Reduce fix time: automated rollback, failover, rerunnable jobs and runbooks; in the lab 30-minute fixes bring severity 1 to 305 minutes.', 'Recovery over response.', 'More people.', 'Adding staff only.', 'Recover faster.', '#lab'),
        Q(9, 'A', 'symptoms', 'Architecture design', 'What should alerts fire on?', 'User-visible.', 'Symptoms users feel and SLO breaches (late or wrong data, failed delivery), not every internal cause; causes go to dashboards and tickets.', 'Precision.', 'Cause-based alerting with grouping.', 'Alerting on every retry.', 'Symptoms page, causes inform.', '#concepts'),
        Q(10, 'A', 'tiers', 'Architecture design', 'Describe a tiered escalation for a data platform.', 'Layers.', 'First responders with runbooks; platform engineers for uncovered issues; component owners and vendors for deep faults; with time limits for each step.', 'Right person, quickly.', 'Single team for everything.', 'No escalation times.', 'Runbook, platform, owner.', '#concepts'),
        Q(11, 'A', 'coverage', 'Scenario', 'Does every pipeline need 24×7 support?', 'Objectives.', 'No; tie coverage to each service\'s objectives and impact. Fraud scoring may need on-call; a monthly mart does not.', 'Spend where it matters.', 'Uniform coverage.', 'Same coverage for all.', 'Coverage per service.', '#concepts'),
        Q(12, 'A', 'people', 'Scenario', 'What costs of a support model are not on the cloud bill?', 'People.', 'On-call allowances, training, handovers, and attrition from out-of-hours load.', 'True cost.', 'Surveys of on-call load.', 'Counting only infrastructure.', 'People costs.', '#concepts'),
        Q(13, 'X', 'operability', 'Open-ended', 'How does design reduce support cost?', 'Operability.', 'Idempotent, rerunnable jobs; automated rollback and failover; clear ownership; loud quality checks; good runbooks. Each cuts fix time or night work.', 'Cheaper operations by design.', 'Bigger support teams.', 'Designing without operations input.', 'Design for operations.', '#concepts'),
        Q(14, 'X', 'review', 'Open-ended', 'What do you review quarterly about a support model?', 'Numbers.', 'Incidents by severity, time to resolve, pages per person, alert precision, cost per service, and actions from reviews; adjust coverage and automation.', 'Keep the model fit.', 'Annual review.', 'Never revisiting.', 'Measure and adjust.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Write the support model for the 10 TB-a-day platform.', 'Complete model.', 'Severity definitions with examples; on-call for severities 1 and 2 on real-time and regulatory services; business-hours tickets for the rest; tiered escalation; runbooks and automated reruns and rollback; alert precision targets; managed services where total cost favours them; quarterly review.', 'Operable platform.', 'Follow-the-sun for everything.', 'No severity definitions.', 'Severities, coverage, automation, review.', '#lab'),
    ],
    'mistakes': [
        M('Paging for everything', 'Better safe.', 'Alert fatigue; missed real pages.', 'Page by severity; tickets for the rest.', 'Early in a launch.'),
        M('Adding people to meet an SLO', 'Response looks slow.', 'Budget still missed.', 'Reduce fix time.', 'When waits dominate.'),
        M('Comparing infrastructure cost only', 'Bills are visible.', 'Hidden people cost.', 'Total cost of ownership.', 'None.'),
        M('Undefined severities', 'Judgement in the moment.', 'Inconsistent response.', 'Written definitions with examples.', 'None.')],
    'decision': {'intro': 'Which support model when? (lab assumptions)', 'rows': [
        ('Nothing urgent outside hours', 'Business hours', 'Cheapest.'),
        ('Some services with strict objectives', 'On-call for severities 1 and 2', 'Fast where needed, fewer pages.'),
        ('Global users, strict objectives, large team', 'Follow-the-sun', 'No night pages; most people.'),
        ('Budget missed despite fast response', 'Automated recovery', 'Cut fix time.'),
        ('Small team, heavy operations load', 'Managed services', 'Fewer hours.')]},
    'assessment': {
        'quiz': [
            Z('BH', 'Severity 1 minutes with business-hours support?', ['6,164', '725', '665', '305'], 'Night waits.'),
            Z('Pg', 'Out-of-hours pages with 24×7 on-call?', ['92', '28', '0', '120'], 'All severities.'),
            Z('Hy', 'Pages when only severities 1 and 2 page?', ['28', '92', '7', '0'], 'Severity 3 waits.'),
            Z('Bud', 'Minutes allowed by 99.9% a year?', ['525.6', '52.6', '5,256', '725'], '0.1% of a year.'),
            Z('Rb', 'On-call severity 1 minutes with 30-minute rollback?', ['305', '725', '245', '630'], 'Within budget.'),
            Z('Tco', 'Managed event log yearly cost in the lab?', ['162', '240', '132', '168'], '(12 + 1.5) × 12.')],
        'assignment': '<p>Replace the lab\'s incident year with a year of your own incidents (or a realistic sample), compare support models, check severity 1 time against your objective, compute alert precision for your top rules, and compare total cost for one self-managed component against a managed option. Write the resulting support model.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: model comparison 3, error budget 2, alerts 2, total cost and written model 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Resolve time = wait + fix.', 'Page by severity.', 'Error budgets need fast recovery, not just response.', 'Alert on symptoms; track precision.', 'Total cost includes people.'],
        'terms': [('On-call', 'Out-of-hours responder.'), ('Follow-the-sun', 'Handover across time zones.'), ('Error budget', 'Allowed unreliability under an objective.'), ('Alert precision', 'Share of alerts needing action.'), ('TCO', 'Total cost of ownership.')],
        'configs': [('severity definitions', 'support policy', 'Who gets paged'), ('routing rules', 'alerting tool', 'Page or ticket'), ('rotation length', 'on-call', 'Load per person')],
        'practices': ['Blameless reviews for severity 1 and 2.', 'Automate first response.', 'Log operations hours.'],
        'talking': ['Coverage follows the service objective.', 'Every page should need a human, now.', 'The cheapest infrastructure can be the most expensive system.']},
    'references': [
        {'title': 'Google SRE book: being on-call', 'url': 'https://sre.google/sre-book/being-on-call/', 'version': 'online edition', 'note': 'On-call load and practices.'},
        {'title': 'Google SRE book: monitoring distributed systems', 'url': 'https://sre.google/sre-book/monitoring-distributed-systems/', 'version': 'online edition', 'note': 'Symptoms versus causes.'},
        {'title': 'Google SRE workbook: implementing SLOs', 'url': 'https://sre.google/workbook/implementing-slos/', 'version': 'online edition', 'note': 'Error budgets.'},
        {'title': 'PagerDuty incident response documentation', 'url': 'https://response.pagerduty.com/', 'version': 'current', 'note': 'Severities, roles and reviews.'},
        {'title': 'AWS Well-Architected: operational excellence pillar', 'url': 'https://docs.aws.amazon.com/wellarchitected/latest/operational-excellence-pillar/welcome.html', 'version': 'current', 'note': 'Operating workloads.'}],
}
