"""Chapter: FinOps and a 30% cost-reduction mandate (Module 19).

Original explanations, examples and diagrams. Tested code: tools/course_code/finops (Python standard library).
Costs, prices and discounts are illustrative; use your provider's billing export and price list.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'finops-cost-reduction',
    'title': 'FinOps and a 30% Cost-Reduction Mandate',
    'description': 'Meet a 30% data platform cost cut with sequenced levers, waves and allocation, without double '
                   'counting savings.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Discounts and storage prices are illustrative.',
    'lab_minutes': 40,
    'prerequisites': ['Estimation, TCO and ROI (previous chapter).', 'Cloud data platform cost basics (Module 14).'],
    'objectives': [
        'Allocate platform cost to teams and measure untagged spend.',
        'Find savings levers: idle compute, schedules, tiering, deletion, rightsizing, duplicates, query tuning, commitments.',
        'Apply levers in sequence so that savings are measured on what is left, not added naively.',
        'Plan the programme in waves from quick wins to engineering changes, with risk and effort.',
        'Order commitments after rightsizing, and keep savings from drifting back.',
    ],
    'why': '<p>Sooner or later every data platform gets a cost-reduction mandate: "cut 30% this year". Teams that respond with a list of ideas and a naive sum of their savings promise more than they deliver, because levers overlap. Teams that commit to discounts before rightsizing lock in waste. FinOps gives a method: allocate, find levers, sequence them, measure, and keep the savings.</p>'
           '<p>The lab works on a platform costing 285,533 a month: half compute, 38% warehouse queries, 12% storage, with 17% of compute untagged. Eight levers add up to 39.6% if each is measured alone. Applied in sequence over three waves, they deliver 34.4%, or 1.18 million a year, and the 30% target is reached in wave 3 by tuning the top 20 queries. Committing to a one-year discount before rightsizing would waste 32,822 a year on unused commitment.</p>',
    'roles': ['FinOps Practitioner', 'Data Architect', 'Data Platform Lead', 'Head of Data'],
    'outcomes': ['A sequenced savings plan.', 'A wave schedule.', 'Allocation and guardrails.'],
    'concepts': {
        'simple': ul(
            '<strong>FinOps</strong>: shared practice of engineering, finance and business for managing cloud spend: inform, optimise, operate.',
            '<strong>Allocation</strong> (showback or chargeback): assigning cost to the team or product that caused it, usually through tags.',
            '<strong>Lever</strong>: a specific change that reduces cost, such as auto-terminating idle clusters.',
            '<strong>Commitment discount</strong>: a lower price in exchange for committing to a level of usage for a period.',
            '<strong>Unit cost</strong>: cost per business unit (per report, per pipeline run, per query).'),
        'intermediate': '''
<p><strong>Inform first.</strong> Before cutting, know where money goes: by service, team, environment and workload. Untagged spend (17% of compute here) cannot be shown back to anyone; fixing tags is a lever for accountability even though it saves nothing directly.</p>
<p><strong>Eight common levers.</strong> Auto-terminate idle compute; office-hours schedules for non-production; delete tables nobody reads and nobody owns; move tables unread for 90 days to a cold tier; rightsize clusters with low CPU; merge duplicate ingestion of the same source; tune the most expensive queries; buy commitment discounts on steady production use.</p>
<p><strong>Do not add savings.</strong> Each lever acts on what the previous ones left. Scheduling non-production after removing idle time saves less than its standalone estimate; deleting tables first leaves less to tier. In the lab the naive sum was 39.6% and the real total 34.4%. Promise the sequenced number.</p>''',
        'advanced': '''
<p><strong>Waves.</strong> Wave 1 (30 days): low-risk, low-effort levers that need no code changes: idle termination, schedules, tiering (19.0%). Wave 2: rightsize, then commit (28.2% cumulative). Wave 3: engineering changes with more effort: query tuning, merging duplicates, deletions after owner confirmation (34.4%). Early waves build credibility and fund the later ones.</p>
<p><strong>Commit last.</strong> A commitment discount fixes a spend floor. Rightsizing afterwards cannot go below it, so the reduction is lost. Rightsize, observe for a few weeks, then commit to about 80% of the new steady level.</p>
<p><strong>Risk per lever.</strong> Deletion and rightsizing can break things: confirm with owners, keep a soft-delete period, watch run times and failures after each change. Query tuning needs regression tests on results.</p>''',
        'architect': '''
<p><strong>Make it stick.</strong> Savings drift back as new workloads arrive. Put guardrails in the platform: mandatory tags at creation, default auto-termination, lifecycle policies on storage, budgets and anomaly alerts per team, and a monthly cost review with unit costs.</p>
<p><strong>Architecture levers.</strong> The biggest long-term savings are design choices: incremental processing instead of full reloads, shared ingestion of each source, right storage formats and partitioning, and separating interactive from batch compute. Bring cost into design reviews.</p>
<p><strong>Mandate communication.</strong> Report the sequenced forecast, savings realised per wave, the run rate against the target, and any lever that failed. A 34% plan that reaches 31% is a success; a 40% promise that reaches 31% is a failure.</p>''',
    },
    'diagrams': [
        {'id': 'waves', 'title': 'Cumulative saving by wave',
         'caption': 'Sequenced; target 30%.',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="fw-t fw-d" class="dg">
<title id="fw-t">Savings by wave</title>
<desc id="fw-d">Cumulative saving after wave 1 quick wins 19.0%; after wave 2 rightsizing and commitment 28.2%; after wave 3 engineering changes 34.4%. The 30% target is crossed in wave 3. The naive sum of all levers was 39.6%.</desc>
<line class="dg-line" x1="476" y1="8" x2="476" y2="112"/><text class="dg-mut" x="440" y="130">target 30%</text>
<text class="dg-txt" x="10" y="28">wave 1</text><rect class="dg-box" x="140" y="16" width="213" height="16"/><text class="dg-mut" x="360" y="28">19.0%</text>
<text class="dg-txt" x="10" y="58">wave 2</text><rect class="dg-box" x="140" y="46" width="316" height="16"/><text class="dg-mut" x="462" y="58">28.2%</text>
<text class="dg-txt" x="10" y="88">wave 3</text><rect class="dg-acc" x="140" y="76" width="385" height="16"/><text class="dg-mut" x="532" y="88">34.4%</text>
<text class="dg-mut" x="140" y="110">naive sum would claim 39.6%</text></svg>'''},
        {'id': 'loop', 'title': 'FinOps loop',
         'caption': 'Inform, optimise, operate.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="fl-t fl-d" class="dg">
<title id="fl-t">FinOps loop</title>
<desc id="fl-d">Inform: allocation, tags and unit costs. Optimise: sequenced levers in waves. Operate: guardrails, budgets, anomaly alerts and monthly reviews, feeding back to inform.</desc>
<rect class="dg-box" x="10" y="30" width="190" height="60"/><text class="dg-txt" x="20" y="55">inform</text><text class="dg-mut" x="20" y="75">allocation, unit cost</text>
<rect class="dg-acc" x="225" y="30" width="190" height="60"/><text class="dg-txt" x="235" y="55">optimise</text><text class="dg-mut" x="235" y="75">sequenced levers</text>
<rect class="dg-box" x="440" y="30" width="190" height="60"/><text class="dg-txt" x="450" y="55">operate</text><text class="dg-mut" x="450" y="75">guardrails, reviews</text>
<line class="dg-line" x1="200" y1="60" x2="225" y2="60"/><line class="dg-line" x1="415" y1="60" x2="440" y2="60"/><line class="dg-line" x1="535" y1="90" x2="535" y2="110"/><line class="dg-line" x1="535" y1="110" x2="105" y2="110"/><line class="dg-line" x1="105" y1="110" x2="105" y2="90"/></svg>'''},
    ],
    'lab': {
        'goal': 'Allocate a month of platform cost, measure eight levers alone and in sequence, plan three waves to reach 30%, and show why commitments come after rightsizing.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>finops.py</code> generates a seeded month: 40 compute workloads (team, environment, cost, CPU, idle share, always-on, tags, source), 400 warehouse queries with a long tail, and 300 tables with size and days since last read. Each lever is a function that changes a copy of the month; <code>sequential</code> applies them in order and measures each saving on what is left.</p>',
        'steps': [
            '<strong>Run</strong> <code>python finops_lab.py</code>. Which number would you promise the CFO, and when?',
            '<strong>Move</strong> query tuning into wave 1. Does 30% arrive earlier? What is the risk?',
            '<strong>Change</strong> the commitment to cover 100% of steady use and re-run step 4.',
            '<strong>Add</strong> a lever: compress and compact small files (10% saving on storage reads) and place it in a wave.',
        ],
        'code': [
            tested('finops.py: month, allocation, levers and sequencing', 'finops/finops.py'),
            tested('finops_lab.py', 'finops/finops_lab.py', 'finops/finops_lab'),
            tested('test_finops.py', 'finops/test_finops.py'),
            snippet('Cost by team and untagged share from a billing export (untested)', '''SELECT COALESCE(tags['team'], 'untagged') AS team,
       SUM(cost) AS monthly_cost,
       SUM(cost) / SUM(SUM(cost)) OVER () AS share
FROM billing_export
WHERE usage_month = DATE '2026-11-01' AND service IN ('compute', 'warehouse')
GROUP BY 1 ORDER BY 2 DESC''', 'sql', 'untested'),
        ],
        'verify': ul('Monthly cost 285,533; untagged compute 17%.', 'Naive sum of levers 39.6%.',
                     'Sequenced: wave 1 19.0%, wave 2 28.2%, wave 3 34.4% (1,179,402 a year); 30% reached with query tuning.', 'Commit before rightsizing costs 32,822 a year more.'),
        'extend': ul('Add unit cost per report and track it after each wave.', 'Add an anomaly detector for daily cost per team.', 'Model a soft-delete period for table deletion.'),
    },
    'scenarios': [
        {'id': 'sc-promise', 'title': 'Promised 40%, delivered 31%', 'industry': 'Retail', 'kind': 'Forecasting', 'context': 'A cost programme added the savings of each idea.', 'architecture': 'Cloud lakehouse.', 'volume': '3.4m a year.',
         'problem': 'The programme missed its promise and was seen as a failure.', 'symptoms': ul('Savings below estimates for later levers.', 'Overlapping ideas.'), 'impact': 'Loss of credibility.',
         'investigation': ol('Re-measure levers in order.', 'Compare with promise.'), 'root_cause': 'Naive sum of overlapping savings.', 'mitigation': 'Re-baseline publicly.',
         'solution': 'Sequenced forecast, waves with realised savings, run rate against target, promise the sequenced figure with a margin.',
         'steps': ol('Sequence.', 'Waves.', 'Track realised.', 'Report run rate.'),
         'code': snippet('Wave report (untested)', '''Cost programme, end of wave 2
Run rate: 205k/month (-28.2% vs baseline 285k); target -30% by day 120
Realised this wave: rightsizing 11.6k, commitment 14.8k
Next: query tuning (13.5k forecast), duplicate ingestion (3.7k), deletions (0.5k)''', 'text', 'untested'),
         'alternatives': ul('Lower the target.'), 'tradeoffs': 'Smaller headline promise.', 'validation': 'Forecast within 2 points of actual.', 'monitoring': 'Monthly run rate.',
         'interview': '"Savings do not add; I measure each lever on what is left."'},
        {'id': 'sc-commit', 'title': 'The commitment that locked in waste', 'industry': 'Media', 'kind': 'Commitments', 'context': 'A one-year commitment was bought in week one of the programme.', 'architecture': 'Cloud compute clusters.', 'volume': 'Large prod estate.',
         'problem': 'Rightsizing later saved little.', 'symptoms': ul('Commitment utilisation fell.', 'Paying for unused commitment.'), 'impact': 'Tens of thousands a year wasted.',
         'investigation': ol('Commitment utilisation report.'), 'root_cause': 'Commitment sized on pre-optimisation usage.', 'mitigation': 'Shift workloads into the committed capacity.',
         'solution': 'Rightsize and remove idle first, observe the new baseline, commit to about 80% of it, review quarterly.',
         'steps': ol('Optimise.', 'Observe 4 weeks.', 'Commit 80%.', 'Review.'),
         'code': snippet('Commitment sizing (untested)', '''baseline = percentile(hourly_prod_compute_last_28_days, 10)   # steady floor after rightsizing
commit = 0.8 * baseline''', 'python', 'untested'),
         'alternatives': ul('Shorter commitments.'), 'tradeoffs': 'Discount starts later.', 'validation': 'Utilisation above 95%.', 'monitoring': 'Commitment utilisation.',
         'interview': '"Commit to what is left after optimising, not before."'},
        {'id': 'sc-drift', 'title': 'Savings that came back', 'industry': 'Banking', 'kind': 'Guardrails', 'context': 'A year after a cost programme, spend was back to the old level.', 'architecture': 'Shared data platform.', 'volume': 'Many new teams.',
         'problem': 'New workloads ignored the practices.', 'symptoms': ul('Always-on dev clusters again.', 'Untagged spend rising.'), 'impact': 'Savings lost.',
         'investigation': ol('Which levers drifted?'), 'root_cause': 'One-off programme without guardrails.', 'mitigation': 'Repeat wave 1.',
         'solution': 'Platform guardrails: tag policies at creation, default auto-termination, storage lifecycle rules, team budgets and anomaly alerts, monthly unit-cost review.',
         'steps': ol('Policies.', 'Defaults.', 'Budgets and alerts.', 'Reviews.'),
         'code': snippet('Cluster policy defaults (untested)', '''cluster_policy:
  required_tags: [team, product, environment]
  autotermination_minutes: {default: 20, max: 60}
  non_prod_schedule: "Mon-Fri 07:00-19:00"''', 'yaml', 'untested'),
         'alternatives': ul('Periodic clean-ups.'), 'tradeoffs': 'Some friction for teams.', 'validation': 'Cost per unit flat or falling.', 'monitoring': 'Untagged share and anomalies.',
         'interview': '"A cost programme ends; guardrails do not."'},
    ],
    'questions': [
        Q(1, 'E', 'phases', 'Conceptual', 'Name the three FinOps phases.', 'Loop.', 'Inform, optimise, operate.', 'Foundations.', 'Cut, cut, cut.', 'Optimising blind.', 'Loop.'),
        Q(2, 'E', 'tags', 'Conceptual', 'Why does untagged spend matter if tagging saves nothing?', 'Accountability.', 'It cannot be shown back to a team, so nobody owns reducing it.', 'Allocation.', 'It does not matter.', 'Ignoring allocation.', 'Ownership.'),
        Q(3, 'E', 'quick', 'Multiple choice', 'Which lever is a typical low-risk quick win?', 'Effort.', 'Office-hours schedules for non-production compute.', 'Levers.', 'Merging duplicate ingestion.', 'Starting with risky changes.', 'Quick wins.', '#lab',
          options=['Office-hours schedules for non-production', 'Merging duplicate ingestion', 'Deleting tables', 'Rewriting pipelines'], answer=0),
        Q(4, 'E', 'unit', 'Conceptual', 'What is a unit cost, and why track it?', 'Per unit.', 'Cost per business unit (report, run, query); it separates efficiency from growth.', 'Metrics.', 'Total cost only.', 'Penalising growth.', 'Unit cost.'),
        Q(5, 'I', 'naive', 'Scenario', 'Why did the naive sum (39.6%) exceed the sequenced total (34.4%)?', 'Overlap.', 'Levers act on the same spend; each later lever saves on a smaller base.', 'Lab.', 'Rounding.', 'Adding savings.', 'Sequence.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Apply levers in sequence and record each saving.', 'Sequence.', 'def sequential(month, levers, total):\n    steps, prev = [], total(month)\n    for name, fn in levers:\n        fn(month)\n        now = total(month)\n        steps.append((name, prev - now))\n        prev = now\n    return steps', 'Measurement.', 'Sum standalone savings.', 'Mutating the original.', 'Measure on what is left.', '#lab',
          output='   total 34.4% (1,179,402 a year) versus a naive 39.6%'),
        Q(7, 'I', 'commit', 'Scenario', 'When should you buy a commitment discount?', 'After.', 'After rightsizing and removing idle, once the new baseline is stable; commit to about 80% of it.', 'Commitments.', 'First thing.', 'Locking in waste.', 'Commit last.', '#lab'),
        Q(8, 'I', 'delete', 'Conceptual', 'How do you delete unused tables safely?', 'Owners.', 'Find unread and unowned tables, notify, soft-delete with a recovery period, then delete.', 'Risk.', 'Delete immediately.', 'Breaking hidden consumers.', 'Soft delete.'),
        Q(9, 'A', 'waves', 'Architecture design', 'Plan a 120-day programme to cut 30%.', 'Waves.', 'Wave 1 no-code quick wins, wave 2 rightsizing then commitments, wave 3 engineering changes; sequenced forecast and monthly run-rate reporting.', 'Planning.', 'All at once.', 'Promising naive sums.', 'Waves.', '#lab'),
        Q(10, 'A', 'guard', 'Configuration', 'Which guardrails keep savings from drifting back?', 'Platform.', 'Required tags at creation, default auto-termination, storage lifecycle, budgets and anomaly alerts per team, monthly unit-cost reviews.', 'Operate.', 'Annual clean-ups.', 'One-off programmes.', 'Guardrails.', '#scenarios'),
        Q(11, 'A', 'design', 'Technology selection', 'Which architecture choices reduce cost long term?', 'Design.', 'Incremental processing, shared ingestion per source, good formats and partitioning, separating interactive and batch compute, cost in design reviews.', 'Architecture.', 'Cheaper vendor only.', 'Ignoring design.', 'Design levers.', '#concepts'),
        Q(12, 'A', 'risk', 'Scenario', 'Rightsizing slowed a critical job. What now?', 'Measure.', 'Roll back for that job, add run-time checks to the rightsizing rule, rightsize in steps with observation.', 'Risk.', 'Ignore it.', 'Big-bang changes.', 'Step and watch.', '#concepts'),
        Q(13, 'X', 'org', 'Architecture design', 'Set up FinOps for a data organisation with 12 teams.', 'Operating model.', 'Allocation by tags and products, showback reports, team budgets, central levers and guardrails, unit costs per product, monthly review with finance, cost in design reviews.', 'Synthesis.', 'Central team cuts alone.', 'No ownership.', 'Model.', '#concepts'),
        Q(14, 'X', 'growth', 'Scenario', 'Costs fell 30% but volume doubled next year and spend rose. How do you report?', 'Units.', 'Report unit costs (down) alongside total spend (up with growth), with the counterfactual cost without the programme.', 'Communication.', 'Hide the total.', 'Total only.', 'Unit costs.', '#concepts'),
        Q(15, 'X', 'tradeoff', 'Open-ended', 'When should you not cut a cost?', 'Value.', 'When it buys reliability, compliance or speed the business values more, e.g. replicas for recovery or fresher data for trading; show the trade-off explicitly.', 'Judgement.', 'Always cut.', 'Cutting resilience.', 'Value.', '#concepts'),
    ],
    'mistakes': [
        M('Adding savings of overlapping levers', 'Big promise.', 'Missed target.', 'Sequence levers.', 'Truly independent levers.'),
        M('Committing before optimising', 'Early discount.', 'Locked-in waste.', 'Commit last, 80% of new baseline.', 'Very stable workloads.'),
        M('Deleting without owners', 'Fast savings.', 'Broken consumers.', 'Notify and soft-delete.', 'Clearly temporary data.'),
        M('One-off programme', 'Feels done.', 'Savings drift back.', 'Guardrails and reviews.', 'None.'),
        M('Ignoring untagged spend', 'Not a saving.', 'No ownership.', 'Tag policies.', 'None.'),
        M('Total cost as the only metric', 'Simple.', 'Growth hides efficiency.', 'Unit costs.', 'Flat volume.')],
    'decision': {'intro': 'Which lever when?', 'rows': [
        ('Idle or always-on non-prod', 'Auto-termination and schedules', 'Low risk, wave 1.'),
        ('Cold data in hot storage', 'Lifecycle tiering', 'Low risk, wave 1.'),
        ('Low CPU clusters', 'Rightsize in steps', 'Medium risk, wave 2.'),
        ('Steady prod usage after optimising', 'Commitment on ~80%', 'Discount without waste.'),
        ('Expensive queries, duplicate pipelines', 'Tuning and consolidation', 'Engineering effort, wave 3.')]},
    'assessment': {
        'quiz': [
            Z('Base', 'Monthly cost at the start?', ['285,533', '187,249', '109,284', '1,179,402'], 'Baseline.'),
            Z('Naive', 'Naive sum of all levers?', ['39.6%', '34.4%', '30%', '19.0%'], 'Overstated.'),
            Z('Seq', 'Sequenced total?', ['34.4%', '39.6%', '28.2%', '50%'], 'Measured on what is left.'),
            Z('W1', 'Saving after wave 1?', ['19.0%', '4.6%', '28.2%', '34.4%'], 'Quick wins.'),
            Z('Order', 'Extra yearly cost of committing before rightsizing?', ['32,822', '0', '1,179,402', '13,607'], 'Unused commitment.'),
            Z('Tag', 'Untagged share of compute at the start?', ['17%', '21%', '5%', '50%'], 'No owner.')],
        'assignment': '<p>From a billing export (or the lab month), build allocation by team, list at least six levers with effort and risk, apply them in sequence, plan waves to a 30% target, and write the guardrails that keep the savings.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: allocation 2, sequenced levers 3, wave plan 3, guardrails 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Inform, optimise, operate.', 'Tag for ownership.', 'Sequence levers; do not add.', 'Quick wins first.', 'Commit after rightsizing.', 'Guardrails keep savings.'],
        'terms': [('Showback', 'Reporting cost to teams.'), ('Chargeback', 'Billing cost to teams.'), ('Commitment discount', 'Lower price for committed use.'), ('Rightsizing', 'Matching capacity to use.'), ('Unit cost', 'Cost per business unit.')],
        'configs': [('LEVERS', 'finops.py', 'Lever, effort, risk'), ('WAVES', 'finops.py', 'Programme order'), ('COMMIT_DISCOUNT', 'finops.py', 'Discount rate'), ('HOT, COLD', 'finops.py', 'Storage prices')],
        'practices': ['Required tags at creation.', 'Default auto-termination.', 'Budgets and anomaly alerts.', 'Monthly unit-cost review.'],
        'talking': ['Savings do not add.', 'Commit to what is left.', 'A programme ends; guardrails do not.']},
    'references': [
        {'title': 'FinOps Foundation: FinOps Framework', 'url': 'https://www.finops.org/framework/', 'version': 'current', 'note': 'Phases, capabilities and personas.'},
        {'title': 'FinOps Foundation: FOCUS specification', 'url': 'https://focus.finops.org/', 'version': '1.x', 'note': 'Common billing data format.'},
        {'title': 'AWS Well-Architected: Cost Optimization Pillar', 'url': 'https://docs.aws.amazon.com/wellarchitected/latest/cost-optimization-pillar/welcome.html', 'version': 'current', 'note': 'Cost design principles.'},
        {'title': 'Google Cloud: Cost optimization framework', 'url': 'https://cloud.google.com/architecture/framework/cost-optimization', 'version': 'current', 'note': 'Cost practices.'}],
}
