"""Chapter: Risk registers, maturity assessments and technical debt (Module 19).

Original explanations, examples and diagrams. Tested code: tools/course_code/risk_debt (Python standard library).
Risks, capabilities, debt items and costs are fictional and illustrative.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'risk-maturity-debt',
    'title': 'Risk Registers, Maturity Assessments and Technical Debt',
    'description': 'Score and fund risk mitigations, assess data maturity on evidence, and pay down technical debt in '
                   'the cheapest order.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Scales and thresholds follow common practice; align with your enterprise risk framework.',
    'lab_minutes': 35,
    'prerequisites': ['FinOps and cost reduction (previous chapter).', 'Data governance basics (Module 9).'],
    'objectives': [
        'Write a risk register with likelihood, impact, owner and mitigations, and band risks consistently.',
        'Fund mitigations within a budget by risk reduction per unit cost, and respect hard deadlines.',
        'Run a maturity assessment on evidence, not self-assessment, and prioritise gaps by importance.',
        'Measure technical debt as interest (time lost per month) and principal (time to fix).',
        'Pay down debt in the order that loses the least time, and route debt that is really risk to the register.',
    ],
    'why': '<p>Architects inherit platforms with known weaknesses: a pipeline only one person understands, an untested restore, a spreadsheet inside a regulatory report, copies of the same transform in twenty places. Without a shared way to describe and prioritise them, the loudest complaint wins and the dangerous ones wait.</p>'
           '<p>The lab scores eight risks on a data platform: five are high (score 15 or more), total score 98. Funding mitigations by reduction per thousand clears two high risks for 45k, all but one for 150k and all of them for 225k. A maturity assessment finds self-assessed levels one higher than the evidence in five of seven capabilities; data quality and governance are the top gaps. For technical debt, 60 hours a month spent in order of interest per hour of principal loses 829 hours over a year, against 1,475 for biggest-first, 1,578 for loudest-complaint-first and 1,980 for doing nothing.</p>',
    'roles': ['Data Architect', 'Head of Data', 'Data Platform Lead', 'Risk and Compliance Partner'],
    'outcomes': ['A scored risk register and mitigation plan.', 'An evidence-based maturity view.', 'A debt payment order.'],
    'concepts': {
        'simple': ul(
            '<strong>Risk</strong>: something that might happen and would hurt; scored by likelihood (1 to 5) × impact (1 to 5).',
            '<strong>Residual risk</strong>: the score after a mitigation.',
            '<strong>Maturity level</strong>: how well a capability is done, from 1 (ad hoc) to 5 (optimised and automated).',
            '<strong>Technical debt</strong>: shortcuts and decay that slow work down; the slowdown is the interest, the fix is the principal.',
            '<strong>Owner</strong>: the named person accountable for a risk or a debt item.'),
        'intermediate': '''
<p><strong>A useful register.</strong> Each risk has a clear description (cause and consequence), likelihood, impact, score, band (high 15+, medium 8 to 14, low under 8), an owner who can act, mitigations with cost and expected residual score, and a review date. Eight good risks beat eighty vague ones.</p>
<p><strong>Funding mitigations.</strong> Rank mitigations by score reduction per unit cost and fund down the list. In the lab, query limits (10k) and pairing on the CDC pipeline (15k) came first. Then check deadlines: the orchestrator falls out of support in six months, so its upgrade may need funding earlier than the ratio suggests.</p>
<p><strong>Maturity on evidence.</strong> Teams rate themselves about one level higher than the evidence supports. Define what each level requires ("3: defined standard used by most teams, measured"), ask for evidence, and score that. Prioritise by gap to target × importance.</p>''',
        'advanced': '''
<p><strong>Debt as interest and principal.</strong> For each item estimate hours lost per month (interest) and hours to fix (principal). Paying the highest interest per hour of principal first (manual backfills: 30 hours a month for 60 to fix) frees time soonest, which compounds. Biggest-first spent five months on the orchestrator sprawl while smaller, costly items kept charging interest.</p>
<p><strong>Debt that is risk.</strong> Some debt costs little time but could cause an incident: hard-coded credentials, an untested restore. Their interest is low, so a time-based order puts them last. Move them to the risk register, where impact decides.</p>
<p><strong>Capacity.</strong> A standing share of capacity for debt (15 to 20%) beats occasional "debt sprints". Publish the order and the hours recovered so the business sees the return.</p>''',
        'architect': '''
<p><strong>One view for leaders.</strong> Bring the three together quarterly: high risks and their mitigations, maturity gaps against target, debt interest trend. Tie each to the roadmap; the next chapter turns these into multi-year plans.</p>
<p><strong>Honest scoring.</strong> Scores are judgements. Calibrate them in a group, record the reasoning, and revisit after incidents: an incident is evidence that likelihood was higher than scored.</p>
<p><strong>Enterprise alignment.</strong> Use the organisation\'s risk scales and appetite statements so data risks can be compared with others and escalated through the same route.</p>''',
    },
    'diagrams': [
        {'id': 'heat', 'title': 'Risk heat map before mitigation',
         'caption': 'Likelihood across, impact up.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="rh-t rh-d" class="dg">
<title id="rh-t">Risk heat map</title>
<desc id="rh-d">Eight risks placed by likelihood and impact. High: R1 and R5 at likelihood 4 impact 4; R2 and R3 at likelihood 3 impact 5; R4 at likelihood 5 impact 3. Medium: R6 at 3 and 3; R7 at 2 and 4. Low: R8 at 2 and 2.</desc>
<rect class="dg-box" x="80" y="10" width="400" height="200"/>
<rect class="dg-acc" x="320" y="10" width="160" height="120"/>
<text class="dg-txt" x="250" y="40">R2 R3</text><text class="dg-txt" x="330" y="80">R1 R5</text><text class="dg-txt" x="410" y="120">R4</text>
<text class="dg-txt" x="250" y="120">R6</text><text class="dg-txt" x="170" y="80">R7</text><text class="dg-txt" x="170" y="160">R8</text>
<text class="dg-mut" x="490" y="215">likelihood</text><text class="dg-mut" x="10" y="20">impact</text><text class="dg-mut" x="490" y="60">high zone</text></svg>'''},
        {'id': 'debt', 'title': 'Hours lost to debt in a year',
         'caption': '60 hours a month of debt work.',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="dd-t dd-d" class="dg">
<title id="dd-t">Debt payment orders</title>
<desc id="dd-d">Hours lost to interest over twelve months: no debt work 1,980; loudest complaint first 1,578; biggest first 1,475; interest per hour first 829.</desc>
<text class="dg-txt" x="10" y="28">no debt work</text><rect class="dg-box" x="220" y="16" width="380" height="16"/><text class="dg-mut" x="560" y="46">1,980</text>
<text class="dg-txt" x="10" y="62">loudest first</text><rect class="dg-box" x="220" y="50" width="303" height="16"/><text class="dg-mut" x="530" y="62">1,578</text>
<text class="dg-txt" x="10" y="96">biggest first</text><rect class="dg-box" x="220" y="84" width="283" height="16"/><text class="dg-mut" x="510" y="96">1,475</text>
<text class="dg-txt" x="10" y="130">interest per hour</text><rect class="dg-acc" x="220" y="118" width="159" height="16"/><text class="dg-mut" x="386" y="130">829</text></svg>'''},
    ],
    'lab': {
        'goal': 'Score a risk register and fund mitigations under budgets, compare self-assessed and evidence-based maturity, and simulate four orders for paying down technical debt.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>riskdebt.py</code> holds eight risks with owners, eight mitigations with cost and residual likelihood and impact, seven capabilities with self-assessed, evidence-based and target levels and importance, and eight debt items with monthly interest and principal in hours.</p>',
        'steps': [
            '<strong>Run</strong> <code>python riskdebt_lab.py</code>. With 100k, which high risks remain, and would you change the order because of a deadline?',
            '<strong>Add</strong> a risk from your own platform with a mitigation and re-run the budget table.',
            '<strong>Change</strong> debt capacity to 30 hours a month. How do the orders compare now?',
            '<strong>Move</strong> hard-coded credentials to the risk register with likelihood and impact, and fund it.',
        ],
        'code': [
            tested('riskdebt.py: register, maturity and debt', 'risk_debt/riskdebt.py'),
            tested('riskdebt_lab.py', 'risk_debt/riskdebt_lab.py', 'risk_debt/riskdebt_lab'),
            tested('test_riskdebt.py', 'risk_debt/test_riskdebt.py'),
            snippet('Risk register entry (untested)', '''id: R2
risk: No tested restore of the lakehouse catalogue; a failed restore would stop all reporting for days
likelihood: 3   impact: 5   score: 15 (high)
owner: platform lead
mitigation: quarterly automated restore test (20k); residual 1 x 5 = 5
review: 2027-03-31
evidence: last restore attempt 2025-06, failed on permissions''', 'yaml', 'untested'),
        ],
        'verify': ul('Five high risks; total score 98.', 'Budget 50k: R6 R1 R2, score 74; 225k: all funded, score 34, no high risks.',
                     'Self-assessment above evidence in five of seven capabilities; top gaps data quality and governance (priority 6).', 'Debt: interest-per-hour order loses 829 hours versus 1,980 with no debt work.'),
        'extend': ul('Add deadlines to mitigations and fund by deadline, then ratio.', 'Track interest monthly and re-estimate after fixes.', 'Add a second assessor and measure agreement.'),
    },
    'scenarios': [
        {'id': 'sc-restore', 'title': 'The restore nobody had tested', 'industry': 'Banking', 'kind': 'Risk', 'context': 'A catalogue corruption needed a restore.', 'architecture': 'Lakehouse with a metastore.', 'volume': 'All reporting.',
         'problem': 'The restore failed; reporting stopped for three days.', 'symptoms': ul('Backup existed but permissions were missing.', 'Runbook out of date.'), 'impact': 'Regulatory reporting delayed.',
         'investigation': ol('Was the risk on the register?', 'When was the last test?'), 'root_cause': 'Risk recorded as low likelihood with no mitigation funded.', 'mitigation': 'Manual rebuild.',
         'solution': 'Re-score after the incident, fund a quarterly automated restore test, track evidence of each test.',
         'steps': ol('Re-score.', 'Fund.', 'Automate test.', 'Evidence.'),
         'code': snippet('Restore test job outline (untested)', '''schedule: quarterly
steps:
  - restore catalogue snapshot to an isolated workspace
  - run 20 reference queries and compare row counts
  - record duration and result in the risk evidence table''', 'yaml', 'untested'),
         'alternatives': ul('Replicated catalogue.'), 'tradeoffs': '20k a year.', 'validation': 'Quarterly passes.', 'monitoring': 'Restore duration.',
         'interview': '"An incident is evidence that the likelihood was wrong."'},
        {'id': 'sc-mature', 'title': 'Level 4 on paper', 'industry': 'Insurance', 'kind': 'Maturity', 'context': 'Teams self-assessed data quality at level 4.', 'architecture': 'Warehouse with BI.', 'volume': '40 teams.',
         'problem': 'An audit found no quality metrics in most teams.', 'symptoms': ul('No evidence for claims.', 'Different meanings of "managed".'), 'impact': 'Audit finding.',
         'investigation': ol('Ask for evidence per level.'), 'root_cause': 'Self-assessment without level definitions or evidence.', 'mitigation': 'Re-assess.',
         'solution': 'Level definitions with required evidence, assessor-led scoring, gap × importance prioritisation, re-assessment yearly.',
         'steps': ol('Define levels.', 'Collect evidence.', 'Score.', 'Prioritise.'),
         'code': snippet('Evidence checklist for data quality level 3 (untested)', '''- standard set of checks defined and published
- checks run on at least 80% of critical tables
- results visible on a dashboard with owners
- incidents linked to failed checks''', 'markdown', 'untested'),
         'alternatives': ul('External assessment.'), 'tradeoffs': 'Lower, honest scores.', 'validation': 'Audit closed.', 'monitoring': 'Evidence refresh.',
         'interview': '"Score the evidence, not the confidence."'},
        {'id': 'sc-debt', 'title': 'Five months on the big rewrite', 'industry': 'Logistics', 'kind': 'Technical debt', 'context': 'A team spent its debt time rewriting a sprawling orchestrator setup.', 'architecture': 'Batch platform.', 'volume': '60 hours a month of debt work.',
         'problem': 'Daily pain from manual backfills and missing tests continued.', 'symptoms': ul('Engineers still doing manual backfills weekly.', 'Finance mart incidents.'), 'impact': 'Hundreds of hours lost.',
         'investigation': ol('Interest and principal per item.'), 'root_cause': 'Biggest, most visible item first.', 'mitigation': 'Pause the rewrite.',
         'solution': 'Order by interest per hour of principal, route risk-type debt to the register, publish hours recovered.',
         'steps': ol('Estimate.', 'Order.', 'Publish.', 'Re-estimate monthly.'),
         'code': snippet('Debt backlog fields (untested)', '''item, interest_hours_per_month, principal_hours, ratio, risk_item, owner
manual backfills via notebooks, 30, 60, 0.50, no, platform
no tests on finance marts, 35, 80, 0.44, no, finance data''', 'text', 'untested'),
         'alternatives': ul('Dedicated debt team.'), 'tradeoffs': 'Rewrite later.', 'validation': '829 versus 1,475 hours lost in the model.', 'monitoring': 'Interest trend.',
         'interview': '"Pay the highest interest per hour first; it frees time that compounds."'},
    ],
    'questions': [
        Q(1, 'E', 'score', 'Conceptual', 'How is a risk score calculated in a simple register?', 'Product.', 'Likelihood (1-5) × impact (1-5).', 'Foundations.', 'Sum.', 'Impact only.', 'Product.'),
        Q(2, 'E', 'owner', 'Conceptual', 'What makes a good risk owner?', 'Action.', 'A named person able to fund or act on mitigations.', 'Register.', 'A team name.', 'Owner without authority.', 'Named.'),
        Q(3, 'E', 'debt', 'Multiple choice', 'What is the "interest" of technical debt?', 'Ongoing cost.', 'Time lost each month because the debt exists.', 'Debt.', 'Time to fix it.', 'Confusing with principal.', 'Monthly loss.', '#concepts',
          options=['Time lost each month because the debt exists', 'Time to fix it', 'Number of tickets', 'Lines of code'], answer=0),
        Q(4, 'E', 'level', 'Conceptual', 'What does maturity level 3 usually mean?', 'Defined.', 'A defined standard used by most teams and measured.', 'Maturity.', 'Perfect.', 'Vague levels.', 'Definition.'),
        Q(5, 'I', 'fund', 'Scenario', 'With 50k, which mitigations come first, and why?', 'Ratio.', 'Query limits, CDC pairing and restore tests: highest score reduction per thousand.', 'Lab.', 'The most expensive.', 'Funding by loudness.', 'Ratio.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Simulate one month of debt payment: interest, then pay principal in order.', 'Monthly.', 'def month(remaining, debt, order, capacity):\n    lost = sum(debt[k][0] for k, p in remaining.items() if p > 0)\n    for k in order:\n        pay = min(capacity, remaining[k])\n        remaining[k] -= pay\n        capacity -= pay\n    return lost', 'Debt.', 'Ignore interest.', 'Paying beyond capacity.', 'Simulate.', '#lab',
          output='   interest per hour first      829 hours lost   7 of 8 items fixed'),
        Q(7, 'I', 'self', 'Scenario', 'Teams rate themselves level 4. How do you check?', 'Evidence.', 'Define evidence per level and score what can be shown; expect about one level lower.', 'Maturity.', 'Trust them.', 'Self-assessment only.', 'Evidence.', '#lab'),
        Q(8, 'I', 'deadline', 'Conceptual', 'When should a mitigation be funded out of ratio order?', 'Deadline.', 'When a hard date makes the risk certain (end of support, regulation), or when it is a prerequisite for others.', 'Planning.', 'Never.', 'Ratio only.', 'Deadlines.'),
        Q(9, 'A', 'route', 'Architecture design', 'Hard-coded credentials cost little time but are dangerous. Where do they go?', 'Risk.', 'To the risk register, where impact sets priority, not to the time-based debt order.', 'Classification.', 'Debt backlog only.', 'Ignoring low-interest risks.', 'Register.', '#concepts'),
        Q(10, 'A', 'capacity', 'Technology selection', 'Debt sprints or a standing share of capacity?', 'Steady.', 'A standing 15-20% with a published order; sprints for specific large items.', 'Capacity.', 'Only sprints.', 'Debt never scheduled.', 'Standing share.', '#concepts'),
        Q(11, 'A', 'calibrate', 'Configuration', 'How do you make risk scores consistent across teams?', 'Calibration.', 'Shared scales with examples, group calibration, recorded reasoning, re-scoring after incidents.', 'Governance.', 'Each team its own scale.', 'Uncalibrated scores.', 'Calibrate.', '#concepts'),
        Q(12, 'A', 'report', 'Scenario', 'What do you show leaders each quarter?', 'One view.', 'High risks with mitigation status, maturity gaps against target, debt interest trend, and links to the roadmap.', 'Reporting.', 'Full register.', 'Too much detail.', 'Summary.', '#concepts'),
        Q(13, 'X', 'programme', 'Architecture design', 'Set up risk, maturity and debt management for a data organisation.', 'System.', 'Shared scales aligned to enterprise risk, register with owners, evidence-based maturity yearly, debt backlog with interest and principal, standing capacity, quarterly leadership view.', 'Synthesis.', 'Spreadsheets nobody reads.', 'No owners.', 'System.', '#concepts'),
        Q(14, 'X', 'appetite', 'Scenario', 'The business will not fund mitigation of a high risk. What do you do?', 'Accept formally.', 'Explain impact in business terms; if still declined, record formal acceptance by an accountable executive with a review date.', 'Governance.', 'Ignore it.', 'Silent acceptance.', 'Formal acceptance.', '#concepts'),
        Q(15, 'X', 'value', 'Open-ended', 'How do you show the value of debt and risk work to the business?', 'Outcomes.', 'Hours recovered, incidents avoided or shortened, audit findings closed, maturity gains linked to outcomes like faster reporting.', 'Communication.', 'Number of tickets.', 'Activity metrics.', 'Outcomes.', '#concepts'),
    ],
    'mistakes': [
        M('Vague risks', 'Quick to write.', 'Nobody acts.', 'Cause, consequence, owner.', 'None.'),
        M('Self-assessed maturity', 'Easy.', 'Inflated levels.', 'Evidence per level.', 'First rough pass.'),
        M('Biggest debt first', 'Visible win.', 'Interest keeps charging.', 'Interest per hour.', 'Deadlines.'),
        M('Treating risky debt as debt', 'One backlog.', 'Dangerous items wait.', 'Route to register.', 'None.'),
        M('Ignoring deadlines', 'Ratio is clean.', 'End-of-support crisis.', 'Deadline first.', 'None.'),
        M('Never re-scoring', 'Stable list.', 'Stale register.', 'Re-score after incidents.', 'None.')],
    'decision': {'intro': 'Which tool for which question?', 'rows': [
        ('What could hurt us?', 'Risk register with owners', 'Fund by reduction per cost, respect deadlines.'),
        ('How good are we?', 'Evidence-based maturity', 'Gap × importance.'),
        ('What slows us down?', 'Debt with interest and principal', 'Interest per hour first.'),
        ('Low-time but dangerous debt', 'Move to the risk register', 'Impact decides.'),
        ('Risk not funded', 'Formal acceptance', 'Accountable executive, review date.')]},
    'assessment': {
        'quiz': [
            Z('High', 'High risks before mitigation?', ['5', '3', '8', '0'], 'Score 15+.'),
            Z('Total', 'Total score before mitigation?', ['98', '74', '34', '62'], 'Sum.'),
            Z('Fund', 'Budget that clears all high risks?', ['225k', '50k', '100k', '150k'], 'All funded.'),
            Z('Gap', 'Top maturity gaps?', ['Data quality and governance', 'Literacy', 'Operations', 'Architecture'], 'Priority 6.'),
            Z('Debt', 'Hours lost with interest-per-hour order?', ['829', '1,475', '1,578', '1,980'], 'Best order.'),
            Z('Self', 'Capabilities where self-assessment exceeded evidence?', ['5 of 7', '7 of 7', '2 of 7', '0'], 'About one level.')],
        'assignment': '<p>For your platform, write a register of at least six risks with owners and mitigations, run the budget table, assess four capabilities with evidence, and list five debt items with interest and principal. Recommend what to fund this quarter.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: register 3, maturity 2, debt 3, recommendation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Score = likelihood × impact.', 'Owners who can act.', 'Fund by reduction per cost; deadlines first.', 'Maturity on evidence.', 'Debt: interest per hour first.', 'Risky debt goes to the register.'],
        'terms': [('Residual risk', 'Score after mitigation.'), ('Risk appetite', 'Risk the organisation accepts.'), ('Maturity level', '1 ad hoc to 5 optimised.'), ('Interest', 'Monthly time lost.'), ('Principal', 'Time to fix.')],
        'configs': [('RISKS', 'riskdebt.py', 'Register'), ('MITIGATIONS', 'riskdebt.py', 'Cost and residual'), ('MATURITY', 'riskdebt.py', 'Self, evidence, target'), ('DEBT', 'riskdebt.py', 'Interest and principal')],
        'practices': ['Quarterly leadership view.', 'Re-score after incidents.', 'Standing debt capacity.', 'Formal risk acceptance.'],
        'talking': ['Score the evidence, not the confidence.', 'Pay the highest interest first.', 'An incident updates the likelihood.']},
    'references': [
        {'title': 'ISO 31000 Risk management (overview)', 'url': 'https://www.iso.org/iso-31000-risk-management.html', 'version': '2018', 'note': 'Risk management principles.'},
        {'title': 'DAMA DMBOK', 'url': 'https://www.dama.org/cpages/body-of-knowledge', 'version': '2nd edition', 'note': 'Data management capabilities.'},
        {'title': 'EDM Council: DCAM', 'url': 'https://edmcouncil.org/frameworks/dcam/', 'version': 'current', 'note': 'Data management capability assessment.'},
        {'title': 'Martin Fowler: Technical Debt Quadrant', 'url': 'https://martinfowler.com/bliki/TechnicalDebtQuadrant.html', 'version': '2009', 'note': 'Kinds of technical debt.'}],
}
