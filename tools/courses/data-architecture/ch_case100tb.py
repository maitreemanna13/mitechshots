"""Chapter: Case study, a 100 TB migration to AWS and Databricks (Module 12).

Original explanations, examples and diagrams. Tested code: tools/course_code/case100tb (Python standard library).
All figures are illustrative assumptions. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'hundred-tb-migration-case-study',
    'title': 'Case Study: Moving a 100 TB Platform to AWS and Databricks, from Estate to Payback',
    'description': 'An end-to-end plan for a 100 TB migration: strategies per domain, transfer time, '
                   'dependency-ordered waves, CDC, parallel runs, timeline, cost and payback.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Figures are illustrative; prices and link speeds are assumptions, not quotes.',
    'lab_minutes': 45,
    'prerequisites': ['All earlier chapters of this module.', 'Cloud data architecture on AWS (Module 11).'],
    'objectives': [
        'Turn an estate inventory into strategies, waves and a timeline.',
        'Calculate network transfer time and see where the schedule really goes.',
        'Check that CDC can keep up, including at month-end.',
        'Compare options (faster link, a second team) on time, cost and break-even.',
        'Present the plan with its assumptions and sensitivities.',
    ],
    'why': '<p>Calder Mutual runs a 100 TB on-premises warehouse platform. The data-centre contract has been extended to month 18, which the strategy chapter showed makes refactoring directly the cheaper path. The board wants one plan: what moves where, in what order, how long it takes, and what it costs.</p>'
           '<p>The lab plans six domains: four refactored or replatformed onto AWS and Databricks, marketing repurchased, and 10 TB of cold data retired to archive storage. Moving all 100 TB over a 1 Gbps link throttled in business hours takes 13.6 days, and 10 Gbps cuts that to 1.4. The whole plan only moves from 62.2 to 60.2 weeks, though, because building takes 38 weeks and parallel runs 16; moving bytes takes about 2. A second team finishes in 55.8 weeks but breaks even later (50.5 against 46.3 months from the start). CDC for claims keeps up even at three times the normal month-end change rate.</p>',
    'roles': ['Data Architect', 'Migration Lead', 'Head of Data', 'Finance Partner'],
    'outcomes': ['An end-to-end migration plan.', 'An options comparison.', 'A board-ready summary.'],
    'concepts': {
        'simple': ul(
            '<strong>Start from the estate</strong>: domains, sizes, change rates and dependencies, from the assessment and lineage chapters.',
            '<strong>Strategy per domain</strong>: refactor what must change, replatform what must move, repurchase commodity, archive what is cold.',
            '<strong>Waves in dependency order</strong>: customer, then policy, then claims, then finance.',
            '<strong>Bytes are rarely the bottleneck</strong>: building, testing and parallel runs take most of the time.'),
        'intermediate': '''
<p><strong>Transfer time.</strong> 100 TB is 8 × 10<sup>14</sup> bits. At 1 Gbps with 80% efficiency and 85% of the week usable (half the link in business hours), that is 13.6 days; claims alone is 5.2 days. Transfer runs once per domain during its wave, overlapped with CDC, so it adds days, not months.</p>
<p><strong>CDC capacity.</strong> Each domain\'s backlog built during its backfill is drained at the net rate (apply capacity minus change rate). Claims changes 400 GB a day against 2,000 GB a day of apply capacity; at a month-end peak of 1,200 GB a day the catch-up is 7.8 days. Plan backfills away from month-end, or raise apply capacity.</p>''',
        'advanced': '''
<p><strong>Where the time goes.</strong> One team working domain by domain: 38 weeks of build, 16 weeks of parallel runs and about 2 weeks moving data, then 6 weeks of decommissioning, 62.2 weeks in all. A 10× faster link saves 2 weeks; it is worth it only if it costs less than about 97k over the period (two weeks of delay at 48.5k).</p>
<p><strong>A second team.</strong> Marketing and the archive depend only on customer data (or nothing), so a second team can run them alongside the main sequence: 55.8 weeks. The extra team costs more than the earlier savings, so break-even moves from 46.3 to 50.5 months from the start. With a hard deadline it might still be the right choice; without one, it is not.</p>
<p><strong>Payback.</strong> Legacy costs 120k a month, the new platform 55k. The extra cost of migrating (new platform plus team while legacy still runs) is about 2.08M, so payback takes 32 months after switch-off. Cost alone is a weak case; capability (claims analytics, fraud features, faster month-end) carries the rest.</p>''',
        'architect': '''
<p><strong>The plan on one page.</strong> Estate and strategies; wave order with dates; per-wave backfill, CDC and parallel run; cutover runbooks within windows; security controls per wave; schedule as P50 and P80 (the decommissioning chapter); cost, payback and capability benefits; top risks and responses; the decommission gate.</p>
<p><strong>Assumptions drive everything.</strong> Build weeks per domain, parallel-run length and run costs dominate the result. Show sensitivities for each: what if claims build takes 18 weeks, or parallel runs need 6?</p>
<p><strong>Re-plan as you learn.</strong> The first wave (customer) is also the calibration wave: measure actual build and reconciliation effort, then re-estimate the rest before committing to the claims wave.</p>''',
    },
    'diagrams': [
        {'id': 'timeline', 'title': 'Waves at 1 Gbps with one team',
         'caption': 'From the lab: build and parallel runs dominate; moving data takes about 2 weeks in total.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="tl-t tl-d" class="dg">
<title id="tl-t">Migration timeline</title>
<desc id="tl-d">Customer weeks 0 to 10.2, policy 10.2 to 22.6, claims 22.6 to 39.5, finance 39.5 to 49.8, marketing 49.8 to 54.0, cold archive 54.0 to 56.2, decommissioning to 62.2 weeks.</desc>
<g class="dg-mut"><text x="10" y="32">customer</text><text x="10" y="58">policy</text><text x="10" y="84">claims</text><text x="10" y="110">finance</text><text x="10" y="136">marketing</text><text x="10" y="162">cold archive</text><text x="10" y="188">decommission</text></g>
<rect class="dg-box" x="110" y="20" width="77" height="16"/><rect class="dg-box" x="187" y="46" width="93" height="16"/><rect class="dg-acc" x="280" y="72" width="127" height="16"/><rect class="dg-box" x="407" y="98" width="77" height="16"/><rect class="dg-box" x="484" y="124" width="32" height="16"/><rect class="dg-box" x="516" y="150" width="16" height="16"/><rect class="dg-warn" x="532" y="176" width="45" height="16"/>
<text class="dg-txt" x="582" y="190">62.2 wk</text>
<text class="dg-mut" x="10" y="212">7.5 px per week · 38 weeks build, 16 parallel run, about 2 moving data</text></svg>'''},
        {'id': 'options', 'title': 'Three options compared',
         'caption': 'Faster finish is not always earlier break-even.',
         'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="op-t op-d" class="dg">
<title id="op-t">Options</title>
<desc id="op-d">1 Gbps with one team: 62.2 weeks, break-even 46.3 months. 10 Gbps with one team: 60.2 weeks, 44.9 months. 1 Gbps with two teams: 55.8 weeks, 50.5 months.</desc>
<g class="dg-txt"><text x="10" y="30">option</text><text x="260" y="30">weeks</text><text x="380" y="30">extra cost</text><text x="500" y="30">break-even</text></g>
<g class="dg-mut"><text x="10" y="64">1 Gbps, one team</text><text x="260" y="64">62.2</text><text x="380" y="64">2,080k</text><text x="500" y="64">46.3 months</text>
<text x="10" y="98">10 Gbps, one team</text><text x="260" y="98">60.2</text><text x="380" y="98">2,015k</text><text x="500" y="98">44.9 months</text>
<text x="10" y="132">1 Gbps, two teams</text><text x="260" y="132">55.8</text><text x="380" y="132">2,448k</text><text x="500" y="132">50.5 months</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Build the 100 TB plan from estate to payback and compare options.',
        'setup': '<p>Python 3.10 or later; standard library only. Every figure is an assumption to replace with your own.</p>',
        'steps': [
            '<strong>Run</strong> <code>python plan_lab.py</code>. Which assumption would you challenge first?',
            '<strong>Change</strong> claims build to 18 weeks. How do the timeline and payback move?',
            '<strong>Set</strong> <code>PARALLEL_RUN_WEEKS</code> to 6. Is the 18-month exit still safe?',
            '<strong>Give</strong> finance a hard dependency on marketing as well. What happens with two teams?',
            '<strong>Add</strong> the schedule range from the decommissioning chapter: what are P50 and P80 for this plan?',
            '<strong>Write</strong> the one-page board summary.',
        ],
        'code': [
            tested('plan.py: transfer, CDC, waves, economics', 'case100tb/plan.py'),
            tested('plan_lab.py', 'case100tb/plan_lab.py', 'case100tb/plan_lab'),
            tested('test_plan.py', 'case100tb/test_plan.py'),
        ],
        'verify': ul('100 TB: 13.6 days at 1 Gbps, 1.4 at 10 Gbps.', '62.2, 60.2 and 55.8 weeks for the three options.', 'Payback 32 months after switch-off (one team, 1 Gbps).', 'Claims month-end catch-up 7.8 days.'),
        'extend': ul('Add cost per wave and a monthly cash-flow chart.', 'Model a hard exit at month 12 and compare with the rehost-first path.'),
    },
    'scenarios': [
        {'id': 'sc-link', 'title': 'Buying the fast link', 'industry': 'Insurance', 'kind': 'Options', 'context': 'Proposal for a 10 Gbps connection.', 'architecture': 'On-premises to AWS.', 'volume': '100 TB.',
         'problem': 'Expected to shorten the migration a lot.', 'symptoms': ul('Schedule dominated by build.'), 'impact': 'Two weeks saved.',
         'investigation': ol('Modelled where time goes.'), 'root_cause': 'Bytes are not the bottleneck.', 'mitigation': 'Kept 1 Gbps with throttling.',
         'solution': 'Spend on what dominates: build capacity, test automation and reconciliation.',
         'steps': ol('Model the timeline.', 'Price delay.', 'Compare.'), 'code': snippet('Compare', '''weeks_saved * delay_cost_per_week  vs  extra link cost''', 'text'),
         'alternatives': ul('Temporary link upgrade for claims.'), 'tradeoffs': 'Slower bulk copies.', 'validation': 'Transfer tests.', 'monitoring': 'Throughput.',
         'interview': '"Bytes are rarely the bottleneck."'},
        {'id': 'sc-calibrate', 'title': 'The calibration wave', 'industry': 'Insurance', 'kind': 'Planning', 'context': 'Customer domain first.', 'architecture': 'Databricks.', 'volume': '9 TB.',
         'problem': 'Build took 9 weeks, not 6.', 'symptoms': ul('Reconciliation effort underestimated.'), 'impact': 'Later waves at risk.',
         'investigation': ol('Measured actuals.'), 'root_cause': 'Optimistic estimates.', 'mitigation': 'Re-estimated.',
         'solution': 'Use wave 1 to calibrate; re-plan before the claims wave.',
         'steps': ol('Measure.', 'Re-estimate.', 'Re-commit.'), 'code': snippet('Re-plan', '''DOMAINS[claims].build_weeks *= actual / estimated   # calibrate from wave 1''', 'text'),
         'alternatives': ul('Add contingency.'), 'tradeoffs': 'Later date.', 'validation': 'Forecast accuracy.', 'monitoring': 'P50/P80 drift.',
         'interview': '"The first wave calibrates the rest."'},
        {'id': 'sc-payback', 'title': 'A 32-month payback', 'industry': 'Insurance', 'kind': 'Business case', 'context': 'Board asked for savings.', 'architecture': 'Migration.', 'volume': '100 TB.',
         'problem': 'Cost savings alone looked weak.', 'symptoms': ul('Long payback.'), 'impact': 'Approval at risk.',
         'investigation': ol('Listed capabilities.'), 'root_cause': 'Cost-only case.', 'mitigation': 'Added benefits.',
         'solution': 'Quantify capability: fraud features, faster month-end, new products, lower operational risk.',
         'steps': ol('List benefits.', 'Quantify.', 'Present with cost.'), 'code': snippet('Case', '''payback = extra_cost / monthly_saving   # 2,080 / 65 = 32 months''', 'text'),
         'alternatives': ul('Smaller first scope.'), 'tradeoffs': 'Benefit estimates are uncertain.', 'validation': 'Benefit tracking.', 'monitoring': 'Realised benefits.',
         'interview': '"Capability carries the case; cost supports it."'},
    ],
    'questions': [
        Q(1, 'E', 'order', 'Conceptual', 'In what order do Calder Mutual\'s domains move, and why?', 'Dependencies.', 'Customer, policy, claims, finance; each depends on the one before. Marketing and the archive are independent.', 'Order.', 'Two lanes.', 'Biggest first.', 'Dependency order.'),
        Q(2, 'E', 'bytes', 'Multiple choice', 'What dominates the timeline?', 'Build.', 'Build (38 weeks) and parallel runs (16 weeks), not data transfer (about 2 weeks).', 'Insight.', 'Network.', 'Assuming bytes.', 'Build and parallel runs.', '#lab',
          options=['Build and parallel runs', 'Network transfer', 'Cutover windows', 'Decommissioning'], answer=0),
        Q(3, 'E', 'archive', 'Conceptual', 'What happens to the 10 TB of cold data?', 'Retire.', 'It is retired to archive storage with retention controls, not migrated into the lakehouse.', 'Scope.', 'Leave on legacy.', 'Migrating everything.', 'Archive.'),
        Q(4, 'E', 'transfer', 'Conceptual', 'How long does 100 TB take at 1 Gbps in the lab?', 'Bits.', '13.6 days with 80% efficiency and business-hours throttling.', 'Sizing.', 'Faster links.', 'Ignoring throttling.', '13.6 days.'),
        Q(5, 'I', 'calc', 'Scenario', 'Compute transfer days for 38 TB at 1 Gbps, 80% efficiency, 85% usable.', 'Bits over rate.', '38 × 8e12 / (1e9 × 0.8 × 0.851) / 86,400 ≈ 5.2 days.', 'Arithmetic.', 'Tools.', 'Using bytes as bits.', 'About 5.2 days.', '#lab'),
        Q(6, 'I', 'cdc', 'Scenario', 'Can claims CDC keep up at month-end (1,200 GB/day) with 2,000 GB/day apply?', 'Net rate.', 'Yes: net 800 GB/day; the 5.2-day backlog drains in about 7.8 days. At 2,400 GB/day it would never catch up.', 'Capacity.', 'Scale apply.', 'Ignoring peaks.', 'Yes, slowly.', '#lab'),
        Q(7, 'I', 'link', 'Scenario', 'Is a 10 Gbps link worth it?', 'Delay cost.', 'Only if it costs less than the delay it saves: about 2 weeks × 48.5k ≈ 97k.', 'Value.', 'Temporary upgrade.', 'Faster is always better.', 'Compare with delay cost.', '#lab'),
        Q(8, 'I', 'coding', 'Coding', 'Write the transfer-time function.', 'Bits.', "def transfer_days(tb, gbps, eff=0.8, usable=143/168):\n    return tb * 8e12 / (gbps * 1e9 * eff * usable) / 86400", 'Sizing.', 'Libraries.', 'Forgetting overheads.', 'Bits over effective rate.', '#lab',
          output='transfer_days(100, 1) -> 13.6'),
        Q(9, 'A', 'team', 'Scenario', 'Two teams finish 6.4 weeks sooner. Why might you still not do it?', 'Cost.', 'The extra team costs more than earlier savings: break-even moves from 46.3 to 50.5 months; without a deadline it is not worth it.', 'Trade-off.', 'Deadline-driven.', 'Speed at any cost.', 'Later break-even.', '#lab'),
        Q(10, 'A', 'payback', 'Scenario', 'Payback is 32 months after switch-off. How do you present the case?', 'Capability.', 'Show cost and payback honestly, then quantify capabilities (fraud, month-end speed, new products, risk reduction).', 'Business case.', 'Cut scope.', 'Inflating savings.', 'Cost plus capability.', '#concepts'),
        Q(11, 'A', 'calibrate', 'Scenario', 'Wave 1 took 50% longer than estimated. What now?', 'Re-plan.', 'Scale later estimates by what you learned, re-simulate P50/P80, and re-commit before the claims wave.', 'Control.', 'Add people.', 'Keep the plan.', 'Calibrate and re-plan.', '#concepts'),
        Q(12, 'A', 'deadline', 'Scenario', 'The exit moves back to month 12. What changes?', 'Strategy.', 'Refactoring claims directly no longer fits; revisit rehost-first for claims or a second team, as in the strategy chapter.', 'Sensitivity.', 'Negotiate.', 'Keeping the plan.', 'Revisit strategy.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Present Calder Mutual\'s plan on one page.', 'Complete.', 'Estate and strategies; wave order and dates; per-wave backfill, CDC, parallel run and cutover; security controls; P50/P80; cost, payback and capabilities; top risks; decommission gate; key assumptions and sensitivities.', 'Synthesis.', 'Slide deck.', 'Dates only.', 'One page, all elements.', '#lab'),
        Q(14, 'X', 'assumptions', 'Open-ended', 'Which assumptions matter most, and how do you test them?', 'Sensitivity.', 'Build weeks, parallel-run length and run costs; vary each and show the effect on timeline and payback; calibrate with wave 1.', 'Rigour.', 'Monte Carlo.', 'Single scenario.', 'Sensitivities.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which AWS and Databricks services carry this plan?', 'Stack.', 'Direct Connect or VPN plus DataSync or DMS for transfer and CDC; S3 with KMS; Databricks on AWS with Unity Catalog and Delta; S3 archive storage classes with object lock for cold data.', 'Architecture.', 'Partner tools.', 'One tool for everything.', 'Fit per step.', '#concepts'),
    ],
    'mistakes': [
        M('Planning around bytes', 'Visible.', 'Wrong investments.', 'Model where time goes.', 'Petabyte estates on slow links.'),
        M('Cost-only business case', 'Simple.', 'Weak approval.', 'Add capability.', 'Pure cost-cutting exits.'),
        M('No calibration', 'Confidence.', 'Repeated overruns.', 'Re-plan after wave 1.', 'None.'),
        M('Migrating cold data into the lakehouse', 'Completeness.', 'Cost and effort.', 'Archive.', 'Data still queried.')],
    'decision': {'intro': 'Which lever for which problem?', 'rows': [
        ('Timeline too long', 'More build capacity or fewer parallel-run weeks', 'Dominant time.'),
        ('Backfill too slow', 'Faster or temporary link', 'Only if bytes dominate.'),
        ('Payback too long', 'Quantify capability, cut scope', 'Business case.'),
        ('CDC falls behind', 'Raise apply capacity, avoid peaks', 'Net rate.')]},
    'assessment': {
        'quiz': [
            Z('T1', '100 TB at 1 Gbps in the lab?', ['13.6 days', '1.4 days', '62 days', '5.2 days'], 'Throttled.'),
            Z('Wk', 'Total weeks, 1 Gbps, one team?', ['62.2', '60.2', '55.8', '54'], 'With decommissioning.'),
            Z('Fast', 'Weeks saved by 10 Gbps?', ['About 2', 'About 20', 'None', 'About 10'], 'Bytes are not the bottleneck.'),
            Z('BE', 'Break-even from start with two teams?', ['50.5 months', '46.3 months', '32 months', '12.9 months'], 'Later.'),
            Z('PB', 'Payback after switch-off, one team at 1 Gbps?', ['32 months', '14 months', '65 months', '12 months'], '2,080 / 65.'),
            Z('CDC', 'Claims catch-up at 3x month-end change?', ['7.8 days', '1.3 days', 'Never', '0 days'], 'Net 800 GB/day.')],
        'assignment': '<p>Build the end-to-end plan for an estate you know (or the lab\'s with your own assumptions): strategies, waves, transfer and CDC checks, timeline with P50/P80, cost and payback, capability benefits, top risks and the decommission gate. Present it on one page with sensitivities.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: plan completeness 3, calculations 3, options and sensitivities 2, presentation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Estate to strategies to waves.', 'Bytes are rarely the bottleneck.', 'Check CDC at peaks.', 'Compare options on break-even.', 'Capability carries the case.', 'Calibrate with wave 1.'],
        'terms': [('Usable fraction', 'Share of link time available.'), ('Net apply rate', 'Apply capacity minus change rate.'), ('Lane', 'A team working one domain at a time.'), ('Break-even', 'When cumulative savings repay extra cost.'), ('Calibration wave', 'First wave used to correct estimates.')],
        'configs': [('DOMAINS', 'plan.py', 'Estate and assumptions'), ('APPLY_GB_PER_DAY', 'plan.py', 'CDC capacity'), ('lanes', 'plan.waves', 'Teams in parallel')],
        'practices': ['One-page plan.', 'Sensitivities for key assumptions.', 'Re-plan after wave 1.', 'Track realised benefits.'],
        'talking': ['Bytes are rarely the bottleneck.', 'The first wave calibrates the rest.', 'Capability carries the case; cost supports it.']},
    'references': [
        {'title': 'AWS DataSync', 'url': 'https://docs.aws.amazon.com/datasync/latest/userguide/what-is-datasync.html', 'version': 'current', 'note': 'Network transfer.'},
        {'title': 'AWS Prescriptive Guidance: guide for large migrations', 'url': 'https://docs.aws.amazon.com/prescriptive-guidance/latest/large-migration-guide/', 'version': 'current', 'note': 'Programme structure.'},
        {'title': 'Databricks: migrate to Databricks', 'url': 'https://docs.databricks.com/aws/en/migration/', 'version': 'current', 'note': 'Migration guidance.'}],
}
