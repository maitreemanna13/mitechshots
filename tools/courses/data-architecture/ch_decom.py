"""Chapter: Decommissioning, migration risk and cost estimation (Module 12).

Original explanations, examples and diagrams. Tested code: tools/course_code/decom (Python standard library).
All durations and costs are illustrative. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'decommissioning-risk-cost',
    'title': 'Decommissioning, Migration Risk and Cost Estimation: Ranges, Delay Costs and the Switch-Off Gate',
    'description': 'Estimating migration schedules as ranges with Monte Carlo, pricing delay and risk, '
                   'and switching legacy off safely through a decommission gate.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Figures are illustrative assumptions.',
    'lab_minutes': 35,
    'prerequisites': ['Cutover planning and rollback (this module).', 'Migration strategies and how to choose (this module).'],
    'objectives': [
        'Estimate a migration schedule as a range using three-point estimates and Monte Carlo simulation.',
        'Explain why the sum of most-likely durations is unlikely.',
        'Price delay: what each week of running two platforms costs.',
        'Rank risks by expected cost and plan responses.',
        'Decommission legacy through a gate with evidence.',
    ],
    'why': '<p>Calder Mutual\'s plan added up the most likely duration of each task, 54 weeks, and added 6 weeks of contingency. The board approved 60 weeks and a matching budget, and planned the legacy switch-off for week 61.</p>'
           '<p>The lab simulates 5,000 projects from three-point estimates. Only 4% finish within 54 weeks and 28% within 60. The median is 63.1 weeks and P80 is 67.9. Each week of delay costs about 48.5k, because legacy and the team keep running, so the P80 cost is 4,149k against a planned 3,669k. A risk register priced the same way puts hidden consumers (145k expected) and a forced licence renewal (100k) at the top. The decommission gate shows legacy is not ready to switch off: there is no tested restore, backups are still running and credentials are not revoked.</p>',
    'roles': ['Migration Lead', 'Data Architect', 'Head of Data', 'Finance Partner'],
    'outcomes': ['A schedule range.', 'A priced risk register.', 'A decommission gate.'],
    'concepts': {
        'simple': ul(
            '<strong>Estimate ranges</strong>: for each task, give optimistic, most likely and pessimistic durations.',
            '<strong>Simulate</strong>: draw thousands of possible projects and read off percentiles (P50, P80).',
            '<strong>Delay costs money</strong>: until legacy is switched off, you pay for both platforms and the team.',
            '<strong>Decommission deliberately</strong>: legacy is switched off only after a gate of checks passes.'),
        'intermediate': '''
<p><strong>Why most likely is unlikely.</strong> Task durations are skewed: things can overrun by much more than they can finish early. The mean of each task is above its most likely value, and the means add up. Here the most-likely sum is 54 weeks while the mean is about 63; a plan at 54 has a 4% chance.</p>
<p><strong>Commit at a percentile.</strong> Plan and budget at P80 (here 67.9 weeks), and say so: "80% likely by week 68". Report P50 as the target the team works to, and track both as tasks complete, because uncertainty shrinks as work finishes.</p>''',
        'advanced': '''
<p><strong>The cost of delay.</strong> The weekly cost of delay is what keeps running until switch-off: legacy run cost, licences, support and the migration team (here (120 + 90) / 4.33 ≈ 48.5k a week). Use it to judge spending: an extra engineer costing 5k a week who saves two weeks is worth it.</p>
<p><strong>Priced risk register.</strong> Expected cost = probability × (delay × cost of delay + direct cost). It ranks schedule and money risks on one scale: a 25% chance of a 400k licence renewal ranks above a 20% chance of losing key engineers. Each top risk gets an owner and a response: avoid, reduce, transfer or accept.</p>
<p><strong>Correlation.</strong> The lab treats tasks as independent, which understates risk: a slow first wave usually means slow later waves. Model shared causes (team capacity, data quality) or widen ranges.</p>''',
        'architect': '''
<p><strong>Decommissioning is a project.</strong> It has its own tasks (archive and restore test, retention mapping, licence notice periods, backup and job shutdown, access and network removal) and its own risks. It is often where savings are lost: legacy stays "just in case" for years.</p>
<p><strong>The gate.</strong> Switch off only when query logs show no access for an agreed period, every consumer owner has confirmed, the archive has been restored successfully, retention is covered, contracts are ended, and access paths are removed. Keep the evidence for audit.</p>
<p><strong>Retention without the system.</strong> Data under legal retention moves to an archive format and store (for example Parquet or Delta in an archive storage class with object lock), with a documented way to search and restore it, so the legacy platform need not stay alive.</p>''',
    },
    'diagrams': [
        {'id': 'range', 'title': 'Schedule as a range',
         'caption': 'From the lab: 5,000 simulated projects.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="rg-t rg-d" class="dg">
<title id="rg-t">Schedule percentiles</title>
<desc id="rg-d">Most-likely sum 54 weeks, 4% chance. Plan 60 weeks, 28% chance. P50 63.1, P80 67.9, P90 70.6 weeks.</desc>
<line class="dg-line" x1="40" y1="100" x2="620" y2="100"/>
<g class="dg-warn"><line x1="148" y1="60" x2="148" y2="110"/><line x1="220" y1="60" x2="220" y2="110"/></g>
<g class="dg-acc"><line x1="257" y1="60" x2="257" y2="110"/><line x1="315" y1="60" x2="315" y2="110"/><line x1="347" y1="60" x2="347" y2="110"/></g>
<g class="dg-txt"><text x="120" y="52">54 (4%)</text><text x="196" y="40">60 plan (28%)</text><text x="240" y="130">P50 63.1</text><text x="300" y="150">P80 67.9</text><text x="350" y="52">P90 70.6</text></g>
<text class="dg-mut" x="40" y="165">weeks · 12 px per week from week 45</text></svg>'''},
        {'id': 'gate', 'title': 'The decommission gate',
         'caption': 'Five of eight checks done: not ready to switch off.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="dg-t dg-d" class="dg">
<title id="dg-t">Decommission gate</title>
<desc id="dg-d">Done: no access for 30 days, owners confirmed, retention mapped, licence dates agreed, reverse CDC period ended. Open: archive restore tested, backups and jobs stopped, credentials and network removed.</desc>
<rect class="dg-acc" x="10" y="20" width="300" height="160" rx="6"/><rect class="dg-warn" x="330" y="20" width="300" height="160" rx="6"/>
<g class="dg-txt"><text x="20" y="45">done (5)</text><text x="340" y="45">open (3)</text></g>
<g class="dg-mut"><text x="20" y="72">no access for 30 days</text><text x="20" y="96">owners confirmed</text><text x="20" y="120">retention mapped</text><text x="20" y="144">licence dates agreed</text><text x="20" y="168">reverse CDC period ended</text>
<text x="340" y="72">archive restore tested</text><text x="340" y="96">backups and jobs stopped</text><text x="340" y="120">credentials, firewall, DNS removed</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Simulate the schedule, price delay and risks, and run the decommission gate.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python decom_lab.py</code>. What date and budget would you commit to the board?',
            '<strong>Narrow</strong> wave 2\'s pessimistic estimate from 24 to 16 weeks. How much does P80 move?',
            '<strong>Add</strong> correlation: when wave 1 runs long, scale waves 2 and 3 by the same factor. What happens to P90?',
            '<strong>Price</strong> a response to the top risk (a lineage tool for 60k that halves its probability). Is it worth it?',
            '<strong>Add</strong> a gate check for a signed retention schedule.',
            '<strong>Estimate</strong> the saving per month once legacy is switched off.',
        ],
        'code': [
            tested('decom.py: Monte Carlo, delay cost, risks, gate', 'decom/decom.py'),
            tested('decom_lab.py', 'decom/decom_lab.py', 'decom/decom_lab'),
            tested('test_decom.py', 'decom/test_decom.py'),
        ],
        'verify': ul('P50 63.1, P80 67.9 weeks.', '4% within 54 weeks, 28% within 60.', 'Delay about 48.5k a week.', 'Gate: NOT READY, 3 checks open.'),
        'extend': ul('Plot the distribution as a histogram.', 'Re-run the simulation as tasks complete, replacing estimates with actuals.'),
    },
    'scenarios': [
        {'id': 'sc-plan', 'title': 'The plan that was 28% likely', 'industry': 'Insurance', 'kind': 'Estimation', 'context': 'Most-likely sum plus 10%.', 'architecture': 'Migration programme.', 'volume': 'Illustrative.',
         'problem': 'Overrun and budget top-up.', 'symptoms': ul('Every wave late.'), 'impact': 'Credibility.',
         'investigation': ol('Re-estimated with ranges.'), 'root_cause': 'Point estimates summed.', 'mitigation': 'Re-baselined.',
         'solution': 'Three-point estimates, Monte Carlo, commit at P80.',
         'steps': ol('Collect ranges.', 'Simulate.', 'Commit at P80.'), 'code': snippet('Commit', '''pct(simulate(), 80)   # 67.9 weeks''', 'python'),
         'alternatives': ul('Reference-class forecasting.'), 'tradeoffs': 'Longer headline date.', 'validation': 'Track against P50/P80.', 'monitoring': 'Re-simulate monthly.',
         'interview': '"The sum of most likely is not likely."'},
        {'id': 'sc-zombie', 'title': 'The legacy system that never died', 'industry': 'Banking', 'kind': 'Decommission', 'context': 'Kept "just in case" after cutover.', 'architecture': 'Old warehouse.', 'volume': 'Illustrative.',
         'problem': 'Paid for three more years.', 'symptoms': ul('Occasional ad-hoc queries.'), 'impact': 'Savings lost.',
         'investigation': ol('Checked access logs.'), 'root_cause': 'No gate, no owner for switch-off.', 'mitigation': 'Archived and switched off.',
         'solution': 'A decommission gate with evidence, an owner and a date; retention via archive.',
         'steps': ol('Gate.', 'Archive and restore test.', 'Switch off.'), 'code': snippet('Gate', '''ready, missing = gate_ready()''', 'python'),
         'alternatives': ul('Read-only for a fixed period.'), 'tradeoffs': 'Archive effort.', 'validation': 'Restore test.', 'monitoring': 'Access after switch-off: none possible.',
         'interview': '"Savings start at switch-off."'},
        {'id': 'sc-licence', 'title': 'The licence renewal', 'industry': 'Retail', 'kind': 'Risk', 'context': 'Exit planned one month before renewal.', 'architecture': 'Licensed database.', 'volume': 'Illustrative.',
         'problem': 'Slip forced a full-year renewal.', 'symptoms': ul('Late wave.'), 'impact': 'Unplanned cost.',
         'investigation': ol('Reviewed contract.'), 'root_cause': 'Risk unpriced.', 'mitigation': 'Negotiated short extension.',
         'solution': 'Price risks by expected cost; negotiate extension options early.',
         'steps': ol('Price risks.', 'Plan responses.', 'Negotiate.'), 'code': snippet('Expected', '''p * (delay_weeks * cost_per_week + direct_cost)''', 'text'),
         'alternatives': ul('Earlier exit for that system.'), 'tradeoffs': 'Negotiation cost.', 'validation': 'Contract terms.', 'monitoring': 'Risk register.',
         'interview': '"Price risks on one scale."'},
    ],
    'questions': [
        Q(1, 'E', 'three', 'Conceptual', 'What is a three-point estimate?', 'Range.', 'Optimistic, most likely and pessimistic durations for a task.', 'Uncertainty.', 'PERT.', 'Single numbers.', 'Three values.'),
        Q(2, 'E', 'likely', 'Multiple choice', 'Chance of finishing by the sum of most-likely durations in the lab?', 'Skew.', '4%.', 'Insight.', 'Analytical PERT.', 'Assuming 50%.', '4%.', '#lab',
          options=['4%', '50%', '80%', '28%'], answer=0),
        Q(3, 'E', 'p80', 'Conceptual', 'What does P80 mean?', 'Percentile.', '80% of simulated projects finish by then.', 'Commitment.', 'P90.', 'Average.', '80% by then.'),
        Q(4, 'E', 'gate', 'Conceptual', 'Name four decommission gate checks.', 'Evidence.', 'No access for an agreed period, owners confirmed, archive restore tested, access paths removed.', 'Safety.', 'Licence ends.', 'Switching off on a date.', 'Evidence-based checks.'),
        Q(5, 'I', 'coding', 'Coding', 'Sample a triangular duration from a uniform value.', 'Inverse CDF.', "import math\ndef tri(u, a, m, b):\n    f = (m - a) / (b - a)\n    if u < f:\n        return a + math.sqrt(u * (b - a) * (m - a))\n    return b - math.sqrt((1 - u) * (b - a) * (b - m))", 'Simulation.', 'random.triangular.', 'Uniform between a and b.', 'Inverse CDF.', '#lab',
          output='tri(1/3, 4, 6, 10) -> 6.0'),
        Q(6, 'I', 'delay', 'Scenario', 'Legacy costs 120k a month and the team 90k. Weekly cost of delay?', 'Both run.', '(120 + 90) / 4.33 ≈ 48.5k a week.', 'Pricing.', 'Include licences.', 'Ignoring the team.', 'About 48.5k.', '#lab'),
        Q(7, 'I', 'register', 'Scenario', 'Rank a 25% chance of a 400k cost against a 20% chance of 8 weeks delay at 48.5k a week.', 'Same scale.', '100k against 77.5k: the licence risk ranks higher.', 'Comparison.', 'Qualitative grids.', 'Probability only.', 'Licence first.', '#lab'),
        Q(8, 'I', 'worth', 'Scenario', 'An engineer at 5k a week could save two weeks. Worth it?', 'Delay cost.', 'Yes, if the saving is real: about 97k saved for the engineer\'s cost over the period.', 'Decisions.', 'Overtime.', 'Cost-only view.', 'Usually yes.', '#concepts'),
        Q(9, 'A', 'corr', 'Scenario', 'Why might the simulation understate risk?', 'Correlation.', 'Tasks share causes (team, data quality); independent sampling lets overruns cancel out.', 'Model limits.', 'Correlated draws.', 'Trusting independence.', 'Correlation.', '#concepts'),
        Q(10, 'A', 'commit', 'Scenario', 'What do you tell the board?', 'Range.', '"50% by week 63, 80% by week 68; budget at P80 of about 4.15M", tracked monthly.', 'Communication.', 'Single date with caveats.', 'The most-likely sum.', 'Percentiles.', '#lab'),
        Q(11, 'A', 'retention', 'Scenario', 'Data must be kept seven years. Must legacy stay up?', 'Archive.', 'No: archive to an open format in archive storage with object lock, with a tested search and restore path.', 'Savings.', 'Read-only legacy.', 'Keeping the system.', 'Archive and restore test.', '#concepts'),
        Q(12, 'A', 'zombie', 'Scenario', 'Users still query legacy occasionally. What now?', 'Find them.', 'Identify them from logs, move their use cases, then switch off through the gate.', 'Finish.', 'Read-only period.', 'Keeping it.', 'Move, then switch off.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Calder Mutual\'s estimation and decommissioning approach.', 'Complete.', 'Three-point estimates per task; Monte Carlo with correlation; commit at P80, work to P50; delay cost used for decisions; priced risk register with owners; decommission plan with gate, archive, contracts and access removal.', 'Plan.', 'Fixed date.', 'No decommission plan.', 'Ranges, prices, gate.', '#lab'),
        Q(14, 'X', 'track', 'Open-ended', 'How should the forecast change during the project?', 'Learning.', 'Replace estimates with actuals, re-simulate monthly, and watch P50/P80 converge; act early when they drift.', 'Control.', 'Earned value.', 'Freezing the plan.', 'Re-simulate.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Spreadsheet, scheduling tool or code for the simulation?', 'Fit.', 'Any that supports ranges and repeatable runs; code (as in the lab) is transparent and versionable; tools help with resource levelling.', 'Pragmatic.', 'Risk add-ins.', 'Point estimates in any tool.', 'Repeatable simulation.', '#concepts'),
    ],
    'mistakes': [
        M('Summing most-likely values', 'Simple.', 'Overruns.', 'Simulate.', 'Trivial projects.'),
        M('Ignoring delay cost', 'Not on the budget line.', 'Wrong trade-offs.', 'Price each week.', 'None.'),
        M('Unpriced risks', 'Qualitative habit.', 'Wrong priorities.', 'Expected cost.', 'Tiny risks.'),
        M('No decommission gate', 'Busy with next project.', 'Zombie systems.', 'Gate with owner.', 'None.')],
    'decision': {'intro': 'What to commit and when to switch off?', 'rows': [
        ('Board commitment', 'P80 date and cost', 'Credibility.'),
        ('Team target', 'P50', 'Focus.'),
        ('Spending to save time', 'Compare with delay cost', 'Value.'),
        ('Switch-off', 'Only when the gate passes', 'Safety.')]},
    'assessment': {
        'quiz': [
            Z('P50', 'P50 in the lab?', ['63.1 weeks', '54 weeks', '60 weeks', '70.6 weeks'], 'Median.'),
            Z('60', 'Chance of finishing within 60 weeks?', ['28%', '4%', '50%', '80%'], 'Plan.'),
            Z('Week', 'Weekly cost of delay?', ['About 48.5k', '265k', '12k', '120k'], 'Legacy and team.'),
            Z('Top', 'Top risk by expected cost?', ['Hidden consumers found late', 'Licence renewal', 'Key engineers leave', 'Regulator'], '145k.'),
            Z('Gate', 'Gate result?', ['Not ready: 3 checks open', 'Ready', 'Not ready: 1 check', 'No gate'], 'Evidence missing.'),
            Z('Mean', 'Why is the mean above the most-likely sum?', ['Durations are skewed towards overrun', 'Rounding', 'Too few simulations', 'It is not'], 'Skew.')],
        'assignment': '<p>For your migration, collect three-point estimates for at least six tasks, simulate the schedule, state P50 and P80, compute the weekly cost of delay, price five risks with responses, and write the decommission gate for the main legacy system.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: estimates and simulation 3, delay cost 2, risk register 3, gate 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Three-point estimates.', 'Most likely is not likely.', 'Commit at P80.', 'Price delay weekly.', 'Expected cost for risks.', 'Switch off through a gate.'],
        'terms': [('Monte Carlo', 'Repeated random simulation.'), ('Triangular distribution', 'Min, mode, max range.'), ('P80', '80th percentile outcome.'), ('Cost of delay', 'Cost per week until switch-off.'), ('Decommission gate', 'Checks before switch-off.')],
        'configs': [('TASKS', 'decom.py', 'Estimates'), ('RISKS', 'decom.py', 'Risk register'), ('GATE', 'decom.py', 'Switch-off checks')],
        'practices': ['Re-simulate monthly.', 'Owners for top risks.', 'Archive with restore test.', 'Evidence for audit.'],
        'talking': ['The sum of most likely is not likely.', 'Savings start at switch-off.', 'Price risks on one scale.']},
    'references': [
        {'title': 'Flyvbjerg, B. (2006) From Nobel Prize to project management: getting risks right', 'url': 'https://doi.org/10.1177/875697280603700302', 'version': 'Project Management Journal 37(3)', 'note': 'Reference-class forecasting.'},
        {'title': 'Reinertsen, D. (2009) The Principles of Product Development Flow', 'url': 'https://openlibrary.org/isbn/9781935401001', 'version': 'Celeritas, ISBN 978-1935401001', 'note': 'Cost of delay.'},
        {'title': 'Amazon S3 Object Lock', 'url': 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html', 'version': 'current', 'note': 'Archive retention.'}],
}
