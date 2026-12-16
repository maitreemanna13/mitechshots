"""Chapter: Case study: a 10 TB-a-day regulated platform (Module 10).

Original explanations, examples and diagrams. Tested code: tools/course_code/tentb_case. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'ten-tb-platform-case-study',
    'title': 'Case Study: A 10 TB-a-Day Regulated Platform',
    'description': 'The module end to end: eleven requirements traced through draft, revised and final designs, with '
                   'every gap found by a tested review and cost kept on budget.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Values come from this module\'s labs or are labelled assumptions; costs are placeholder units.',
    'lab_minutes': 60,
    'prerequisites': ['All earlier chapters of this module.'],
    'objectives': [
        'Turn business and regulatory needs into measurable requirements with targets.',
        'Trace each requirement to the component that meets it, with a number.',
        'Find and close gaps: availability, disaster recovery, jurisdiction, erasure, audit.',
        'Trade cost against requirements and record where the money goes.',
        'Present a design review that a board, an auditor and an engineer can each check.',
    ],
    'why': '<p>Calder Mutual is building one platform for claims, policies and telematics: 10 TB a day, fraud scoring within a minute, gold tables within 15 minutes, a claims API customers use, and regulators who require seven-year retention, data kept in the home jurisdiction, erasure on request and audited access. The first design looked complete on a diagram.</p>'
           '<p>The lab writes the eleven requirements and three designs as data, and a review traces each requirement to the component that claims it. The draft passes 5, fails 5 and leaves 1 with no owner: the API misses 99.9% (725 outage minutes against 525.6), disaster recovery restores in 840 minutes to a region abroad, fraud scoring stops with its region, nothing erases backups, and audit covers 80% of stores. The revised design passes everything except cost (1,040 against 1,000 units). Merging new rows instead of reprocessing partitions saves 40, and the final design passes all eleven at exactly 1,000.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Data Engineer', 'Risk and Compliance'],
    'outcomes': ['A traceable design review.', 'A worked regulated design.', 'A cost breakdown tied to requirements.'],
    'concepts': {
        'simple': ul(
            '<strong>Requirement</strong>: a need stated with a measure and a target, such as "gold fresh within 15 minutes".',
            '<strong>Traceability</strong>: being able to point from each requirement to the part of the design that meets it.',
            '<strong>Gap</strong>: a requirement no component meets, or that nothing claims at all.',
            '<strong>Design review</strong>: checking a design against its requirements before building.',
            '<strong>Regulated platform</strong>: one that must prove compliance to auditors, not just be compliant.'),
        'intermediate': '''
<p><strong>Requirements as data.</strong> Each requirement has an id, text, a measure, a comparison and a target: "R5: gold RTO minutes ≤ 120". Each component lists the measures it provides: "pilot light in region C: gold RTO 90". The review joins them. A requirement nobody claims is reported as missing, never as passed; in the draft, erasure (R8) had no owner at all.</p>
<p><strong>The draft\'s failures came from earlier chapters.</strong> API availability: 90-minute manual fixes give 725 outage minutes, over a 525.6-minute budget (support models). Disaster recovery: backup and restore takes 840 minutes (multi-region DR). Fraud scoring in one region stops with it. The secondary region was abroad, breaking residency. Audit covered only the lakehouse, not the serving store and event log.</p>
<p><strong>The revisions.</strong> Automated rollback (305 minutes). Pilot light for gold in region C inside the home jurisdiction (RTO 90). Active-active fraud scoring in regions A and C (RTO 5). Per-customer encryption keys so deleting a key makes that customer\'s data in backups unreadable (erasure in 7 days). Access logging on every store.</p>''',
        'advanced': '''
<p><strong>Cost is a requirement too.</strong> The revisions cost 175 more a month, mostly active-active fraud scoring (220 against 110), taking the design to 1,040 against a budget of 1,000. Rather than drop a requirement, the team used the 5 to 10 TB chapter\'s finding: merge new rows into gold instead of reprocessing touched partitions, saving 40. The final design meets all eleven at exactly 1,000, with no headroom, which the review must say plainly.</p>
<p><strong>Where the money goes.</strong> Fraud scoring 22%, lakehouse storage 19%, event log 14%, support 12%, gold processing 12%, API 10%, DR 6%, audit 4%, erasure 2%. Each line traces to requirements: if the business relaxes fraud scoring to survive a region loss within an hour instead of ten minutes, a warm standby could replace active-active, and the review shows the saving.</p>
<p><strong>Erasure and retention together.</strong> Claims must be kept seven years while personal data must be erasable on request. Separate what must be retained (the claim record, with legal basis) from what must be erased (marketing and unnecessary personal fields), and use per-customer keys for data that cannot be rewritten in backups. Whether key deletion counts as erasure is a legal question: get your regulator\'s and lawyers\' view in writing.</p>''',
        'architect': '''
<p><strong>One page per reader.</strong> The board reads the requirement table and the cost line. The auditor reads residency, erasure, retention and audit rows with their evidence. Engineers read components and numbers. The same traced data produces all three.</p>
<p><strong>Evidence, not claims.</strong> Every PASS should link to evidence: a lab or benchmark for throughput, a drill for RTO, a configuration for residency, a test for erasure. A number nobody measured is an assumption and should be labelled as one.</p>
<p><strong>Keep the review running.</strong> Requirements, designs and measured values change. Rerun the review when any of them changes and in every quarterly review; a design that passed at launch can fail a year later as volumes grow.</p>
<p><strong>Record the decisions.</strong> Each revision is an architecture decision: context, options, numbers, choice, consequences. The case study\'s five revisions and one saving become six short decision records.</p>''',
    },
    'diagrams': [
        {'id': 'review', 'title': 'Three versions of the design',
         'caption': 'From the lab. Requirements passed, failed and missing, and monthly cost against a 1,000-unit budget.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="cr-t cr-d" class="dg">
<title id="cr-t">Design review results</title>
<desc id="cr-d">Draft: 5 pass, 5 fail, 1 missing, cost 865. Revised: 10 pass, 1 fail on cost, cost 1,040. Final: 11 pass, cost 1,000.</desc>
<g class="dg-mut"><text x="10" y="40">draft</text><text x="10" y="100">revised</text><text x="10" y="160">final</text></g>
<rect class="dg-acc" x="90" y="24" width="200" height="24" rx="3"/><rect class="dg-warn" x="290" y="24" width="200" height="24" rx="3"/><rect class="dg-box" x="490" y="24" width="40" height="24" rx="3"/>
<rect class="dg-acc" x="90" y="84" width="400" height="24" rx="3"/><rect class="dg-warn" x="490" y="84" width="40" height="24" rx="3"/>
<rect class="dg-acc" x="90" y="144" width="440" height="24" rx="3"/>
<g class="dg-txt"><text x="100" y="41">5 pass</text><text x="300" y="41">5 fail</text><text x="494" y="41">1 ?</text><text x="100" y="101">10 pass</text><text x="494" y="101">cost</text><text x="100" y="161">11 pass</text></g>
<g class="dg-mut"><text x="545" y="41">865</text><text x="545" y="101">1,040</text><text x="545" y="161">1,000</text><text x="545" y="16">units/month</text></g></svg>'''},
        {'id': 'final', 'title': 'The final design',
         'caption': 'Components of the final design with the requirements each meets.',
         'svg': '''<svg viewBox="0 0 640 240" role="img" aria-labelledby="fd-t fd-d" class="dg">
<title id="fd-t">Final platform design</title>
<desc id="fd-d">Sources feed an event log with 53 partitions and tiered storage (R1). Fraud scoring runs active-active in regions A and C (R2, R6). Serverless SQL merges new rows into gold every 15 minutes (R3). The lakehouse keeps claims seven years with lifecycle tiers (R9). The claims API uses automated rollback (R4). Gold has a pilot light in region C in the home jurisdiction (R5, R7). Per-customer keys support erasure (R8). Access logs cover every store (R10). Total cost 1,000 units (R11).</desc>
<rect class="dg-box" x="10" y="100" width="90" height="40" rx="6"/><rect class="dg-acc" x="130" y="100" width="130" height="40" rx="6"/>
<rect class="dg-box" x="300" y="20" width="150" height="40" rx="6"/><rect class="dg-box" x="300" y="100" width="150" height="40" rx="6"/><rect class="dg-box" x="300" y="180" width="150" height="40" rx="6"/>
<rect class="dg-box" x="490" y="100" width="140" height="40" rx="6"/><rect class="dg-warn" x="490" y="180" width="140" height="40" rx="6"/>
<g class="dg-line"><line x1="100" y1="120" x2="130" y2="120"/><line x1="260" y1="120" x2="300" y2="40"/><line x1="260" y1="120" x2="300" y2="120"/><line x1="450" y1="120" x2="490" y2="120"/><line x1="375" y1="140" x2="375" y2="180"/><line x1="450" y1="200" x2="490" y2="200"/></g>
<g class="dg-txt"><text x="22" y="124">sources</text><text x="140" y="118">event log</text><text x="310" y="38">fraud: A + C</text><text x="310" y="118">gold merges</text><text x="310" y="198">lakehouse</text><text x="500" y="118">claims API</text><text x="500" y="198">pilot light C</text></g>
<g class="dg-mut"><text x="140" y="134">53 partitions · R1</text><text x="310" y="54">R2, R6</text><text x="310" y="134">15 min · R3</text><text x="310" y="214">7 years · R9</text><text x="500" y="134">rollback · R4</text><text x="500" y="214">R5, R7</text>
<text x="10" y="30">every store: keys (R8),</text><text x="10" y="46">access logs (R10)</text><text x="10" y="62">cost 1,000 (R11)</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Review a 10 TB-a-day regulated platform design against eleven requirements, close the gaps, and keep it on budget.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Values come from this module\'s labs or are assumptions; costs are placeholder units.</p>',
        'steps': [
            '<strong>Read</strong> <code>platform_data.py</code>. For each requirement, which earlier chapter produced its target or value?',
            '<strong>Run</strong> <code>python case_lab.py</code>. Explain each draft failure in one sentence.',
            '<strong>Relax</strong> R6 to 60 minutes and replace active-active fraud scoring with a warm standby costing 160. What headroom does that give?',
            '<strong>Add</strong> a requirement: serving data for the claims API must be refreshed within 5 minutes. Which component claims it? Is anything missing?',
            '<strong>Add</strong> an evidence field to each component value (lab, drill, configuration, assumption) and print requirements that rest only on assumptions.',
            '<strong>Write</strong> the review pack: requirement table, design, cost breakdown, open risks (zero cost headroom, legal view on key deletion), and six decision records.',
        ],
        'code': [
            tested('platform_data.py: requirements and designs', 'tentb_case/platform_data.py'),
            tested('review.py: traceability and cost', 'tentb_case/review.py'),
            tested('case_lab.py', 'tentb_case/case_lab.py', 'tentb_case/case_lab'),
            tested('test_case10.py', 'tentb_case/test_case10.py'),
        ],
        'verify': ul('Draft: 5 pass, 5 fail, 1 missing (R8); cost 865.', 'Revised: only R11 fails; cost 1,040.', 'Final: 11 pass; cost 1,000.', 'Largest cost: active-active fraud scoring, 22%.'),
        'extend': ul('Generate the review as an HTML page for the board.', 'Read requirements from a YAML file kept with the architecture repository.'),
    },
    'scenarios': [
        {'id': 'sc-abroad', 'title': 'Disaster recovery in the wrong country', 'industry': 'Insurance', 'kind': 'Residency', 'context': 'The cheapest secondary region was in another jurisdiction.', 'architecture': 'Backup and restore to region B.', 'volume': '10 TB/day.',
         'problem': 'An audit found personal data replicated abroad.', 'symptoms': ul('Backups listed in a non-approved region.'), 'impact': 'Regulatory finding and remediation plan.',
         'investigation': ol('Mapped every copy of personal data to its region.'), 'root_cause': 'Region chosen on price; residency not a traced requirement.', 'mitigation': 'Deleted foreign copies; paused DR.',
         'solution': 'Residency became requirement R7; DR moved to region C in the home jurisdiction; the review checks it on every change.',
         'steps': ol('Trace residency.', 'Choose compliant regions.', 'Recheck on change.'), 'code': snippet('Residency check', '''assert all(region in APPROVED_REGIONS for region in copies_of_personal_data())''', 'python'),
         'alternatives': ul('Replicate only non-personal data abroad.'), 'tradeoffs': 'Fewer region choices, higher cost.', 'validation': 'Inventory of copies by region.', 'monitoring': 'Alerts on new buckets or replicas outside approved regions.',
         'interview': '"A requirement nobody traced is a requirement nobody met."'},
        {'id': 'sc-erase', 'title': 'Erased everywhere except the backups', 'industry': 'Banking', 'kind': 'Erasure', 'context': 'Erasure requests deleted rows in gold and silver.', 'architecture': 'Lakehouse with snapshots and backups.', 'volume': 'Illustrative.',
         'problem': 'Old table versions and backups still held erased customers.', 'symptoms': ul('Time travel returned erased rows.'), 'impact': 'Incomplete erasure.',
         'investigation': ol('Listed every store, version and backup holding the customer.'), 'root_cause': 'Erasure designed for current tables only.', 'mitigation': 'Vacuumed old versions.',
         'solution': 'Per-customer keys for personal fields; erasure deletes the key and rows; old versions are vacuumed within the erasure window.',
         'steps': ol('List every copy.', 'Encrypt per customer.', 'Delete key and rows; vacuum.'), 'code': snippet('Erasure steps (illustrative)', '''DELETE FROM silver.customers WHERE customer_id = :id;
DELETE FROM gold.customer_summary WHERE customer_id = :id;
-- then delete the customer's key in the key store, and vacuum old table versions within the window''', 'sql'),
         'alternatives': ul('Keep personal data out of backups.'), 'tradeoffs': 'Key management per customer.', 'validation': 'Erasure test reading old versions and backups.', 'monitoring': 'Open erasure requests by age.',
         'interview': '"Erasure covers every copy, including the ones you forgot."'},
        {'id': 'sc-budget', 'title': 'Forty units over', 'industry': 'Insurance', 'kind': 'Cost trade-off', 'context': 'The revised design met every requirement except cost.', 'architecture': 'Revised design.', 'volume': '10 TB/day.',
         'problem': 'Finance would not approve 1,040 units a month.', 'symptoms': ul('Cost line failing review.'), 'impact': 'Approval delayed.',
         'investigation': ol('Broke cost down by component and requirement.'), 'root_cause': 'Gold processing reprocessed touched partitions daily.', 'mitigation': 'None needed.',
         'solution': 'New-row merges into gold saved 40 units without relaxing any requirement; zero headroom recorded as a risk.',
         'steps': ol('Break down cost.', 'Look for design savings first.', 'Only then negotiate requirements.'), 'code': snippet('Cost breakdown', '''for name, c in sorted(design.items(), key=lambda kv: -kv[1]['cost']):
    print(c['cost'], name)''', 'python'),
         'alternatives': ul('Relax fraud recovery to a warm standby.'), 'tradeoffs': 'Merge logic must handle reruns.', 'validation': 'Review passes all eleven.', 'monitoring': 'Monthly cost against budget.',
         'interview': '"Look for design savings before asking the business to want less."'},
    ],
    'questions': [
        Q(1, 'E', 'measure', 'Conceptual', 'What makes a requirement reviewable?', 'Measure and target.', 'A stated measure, a comparison and a target, such as gold RTO ≤ 120 minutes.', 'Checkable designs.', 'Prose requirements.', 'Vague goals.', 'Measure, target.'),
        Q(2, 'E', 'missing', 'Multiple choice', 'How should the review treat a requirement no component claims?', 'Not a pass.', 'As missing: a gap to be owned, never as passed.', 'Silence is not compliance.', 'Assume met.', 'Counting it as passed.', 'Missing, not passed.', '#lab',
          options=['Report it as missing', 'Count it as passed', 'Ignore it', 'Count it as failed silently'], answer=0),
        Q(3, 'E', 'draft', 'Conceptual', 'Why did the draft fail R4?', 'Fix time.', 'Manual 90-minute fixes gave 725 outage minutes a year, over the 525.6 allowed by 99.9%.', 'Recovery speed.', 'More on-call staff.', 'Adding people only.', 'Fix time.', '#lab'),
        Q(4, 'E', 'residency', 'Conceptual', 'Why did backup and restore to region B fail two requirements?', 'Time and place.', 'It takes 840 minutes (R5 needs 120) and region B is outside the home jurisdiction (R7).', 'DR must be fast and lawful.', 'Pilot light at home.', 'Choosing regions on price.', 'Slow and abroad.', '#lab'),
        Q(5, 'I', 'sql', 'SQL', 'requirements(id, measure, op, target) and provides(component, measure, value). List requirements with no provider.', 'Anti-join.', 'SELECT r.id, r.measure\nFROM requirements r\nLEFT JOIN provides p ON p.measure = r.measure\nWHERE p.measure IS NULL;', 'Find gaps.', 'Review script.', 'Inner joins hiding gaps.', 'Left join, nulls.', '#lab',
          output="In the draft: R8 (erasure days incl. backups)."),
        Q(6, 'I', 'coding', 'Coding', 'Write check(value, op, target) for ops >=, <= and ==.', 'Map ops.', "import operator\n\nOPS = {'>=': operator.ge, '<=': operator.le, '==': operator.eq}\n\ndef check(value, op, target):\n    return OPS[op](value, target)", 'The review\'s core.', 'Tolerances for floats.', 'Eval on strings.', 'Operator map.', '#lab',
          output="check(90, '<=', 120) is True; check(725, '<=', 525.6) is False."),
        Q(7, 'I', 'erase', 'Scenario', 'How can data in backups be erased?', 'Keys.', 'Encrypt personal data with per-customer keys; deleting the key makes every copy unreadable, including backups; delete current rows and vacuum old versions too. Confirm the legal view.', 'Every copy.', 'Exclude personal data from backups.', 'Deleting current rows only.', 'Delete the key.', '#concepts'),
        Q(8, 'I', 'retain', 'Scenario', 'How do seven-year retention and erasure coexist?', 'Separate data.', 'Keep what law requires (the claim record with legal basis) and erase what is not required (marketing and unnecessary personal fields); document the basis for each.', 'Both duties.', 'Pseudonymisation.', 'Keeping everything or erasing everything.', 'Separate by legal basis.', '#concepts'),
        Q(9, 'A', 'cost', 'Architecture design', 'The revised design is over budget. What do you do first?', 'Design savings.', 'Break cost down by component and look for design savings that keep requirements (new-row merges saved 40); only then negotiate requirements with the business, showing the trade.', 'Keep commitments.', 'Relax requirements.', 'Cutting without analysis.', 'Savings before cuts.', '#scenarios'),
        Q(10, 'A', 'headroom', 'Scenario', 'The final design costs exactly the budget. What should the review say?', 'Risk.', 'That there is no cost headroom: growth or price changes will exceed budget; list monitoring and the next savings or requirement trades.', 'Honest reviews.', 'Ask for a larger budget.', 'Calling it comfortable.', 'Zero headroom is a risk.', '#concepts'),
        Q(11, 'A', 'evidence', 'Scenario', 'What evidence should back each PASS?', 'Measured.', 'A lab, benchmark, drill, configuration or test; values without evidence are labelled assumptions.', 'Auditable.', 'Vendor claims.', 'Unmeasured numbers presented as facts.', 'Evidence per row.', '#concepts'),
        Q(12, 'A', 'trade', 'Architecture design', 'How would relaxing R6 to 60 minutes change the design?', 'Cheaper recovery.', 'Active-active fraud scoring could become a warm standby, saving cost and creating headroom; the review shows the saving and the new risk.', 'Requirements drive cost.', 'Keep active-active.', 'Changing design without changing the requirement.', 'Trace the trade.', '#lab'),
        Q(13, 'X', 'readers', 'Open-ended', 'How do you present the review to a board, an auditor and engineers?', 'Views.', 'The same traced data: a requirement and cost summary for the board; residency, erasure, retention and audit rows with evidence for the auditor; components and numbers for engineers.', 'One truth, many views.', 'Separate documents.', 'One long document for all.', 'Views of the same data.', '#concepts'),
        Q(14, 'X', 'living', 'Open-ended', 'Why rerun the review after launch?', 'Change.', 'Volumes, prices, requirements and measured values change; a design that passed can fail as it grows. Rerun on every change and quarterly.', 'Continuous compliance.', 'Annual audit only.', 'One-off reviews.', 'Review as code.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Summarise the final design and its open risks.', 'Whole module.', 'Event log with 53 partitions and tiered storage; active-active fraud scoring in A and C; serverless SQL merging new rows into gold every 15 minutes; lakehouse with lifecycle and 7-year claims retention; claims API with automated rollback; pilot light for gold in region C at home; per-customer keys for erasure; access logs on every store; support on-call for severity 1 and 2. Risks: zero cost headroom, legal view on key deletion, assumptions not yet measured.', 'Complete answer.', 'Diagram without numbers.', 'Hiding risks.', 'Design, numbers, risks.', '#lab'),
    ],
    'mistakes': [
        M('Requirements as prose only', 'Easier to write.', 'Nothing to check.', 'Measure, comparison, target.', 'Early discovery.'),
        M('Treating unclaimed requirements as met', 'Nobody objected.', 'Gaps found by auditors.', 'Report missing explicitly.', 'None.'),
        M('Choosing regions on price', 'Cheapest.', 'Residency breaches.', 'Trace residency.', 'Non-personal data.'),
        M('Erasing current tables only', 'Visible data.', 'Copies remain.', 'Every copy, keys, vacuum.', 'Data never copied.')],
    'decision': {'intro': 'From draft to final', 'rows': [
        ('API over its outage budget', 'Automated rollback', '725 to 305 minutes.'),
        ('Slow DR in a foreign region', 'Pilot light in home region C', '840 to 90 minutes; residency met.'),
        ('Fraud stops with its region', 'Active-active in A and C', 'RTO 90 to 5 minutes.'),
        ('No erasure for backups', 'Per-customer keys', 'Erasure in 7 days.'),
        ('Over budget by 40', 'New-row merges into gold', '1,040 to 1,000.')]},
    'assessment': {
        'quiz': [
            Z('Dr', 'Draft review result?', ['5 pass, 5 fail, 1 missing', '10 pass, 1 fail', '11 pass', '0 pass'], 'From the lab.'),
            Z('Miss', 'Which requirement had no owner in the draft?', ['R8 erasure', 'R1 ingest', 'R9 retention', 'R11 cost'], 'Nothing erased backups.'),
            Z('Rev', 'What failed in the revised design?', ['Cost', 'Residency', 'Fraud RTO', 'Ingest'], '1,040 against 1,000.'),
            Z('Save', 'Which change saved 40 units?', ['New-row merges into gold', 'Dropping audit', 'Fewer partitions', 'Removing DR'], 'Incremental processing.'),
            Z('Big', 'Largest cost line in the final design?', ['Active-active fraud scoring', 'Lakehouse storage', 'Event log', 'Erasure'], '22%.'),
            Z('Risk', 'Which risk must the final review state?', ['Zero cost headroom', 'Missing ingest capacity', 'Residency breach', 'No audit'], 'Exactly at budget.')],
        'assignment': '<p>For a platform you know, write at least eight requirements with measures and targets, model the current design as components with values and evidence, run the review, close the gaps with costed revisions, and produce the review pack: requirement table, design, cost breakdown, risks and decision records.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: requirements 2, traced review 3, revisions with cost 3, review pack 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Requirements need measures and targets.', 'Trace each to a component and a number.', 'Missing is not passed.', 'Look for design savings before cutting requirements.', 'Rerun the review on every change.'],
        'terms': [('Traceability', 'Linking requirements to design elements.'), ('Gap', 'A requirement not met or not claimed.'), ('Crypto-shredding', 'Erasing by deleting encryption keys.'), ('Residency', 'Where data may be stored.'), ('Review pack', 'Documents a design review needs.')],
        'configs': [('requirement table', 'architecture repository', 'Measures and targets'), ('evidence field', 'review data', 'Lab, drill, configuration or assumption'), ('approved regions', 'policy', 'Residency check')],
        'practices': ['Keep requirements and design as data.', 'Link evidence to each value.', 'Record decisions for each revision.'],
        'talking': ['A requirement nobody traced is a requirement nobody met.', 'Erasure covers every copy.', 'Look for design savings before asking the business to want less.']},
    'references': [
        {'title': 'ISO/IEC/IEEE 42010: architecture description', 'url': 'https://www.iso.org/standard/74393.html', 'version': '2022', 'note': 'Concerns, viewpoints and traceability.'},
        {'title': 'GDPR Article 17: right to erasure', 'url': 'https://gdpr-info.eu/art-17-gdpr/', 'version': 'current', 'note': 'Erasure duties and exceptions.'},
        {'title': 'AWS Well-Architected Framework', 'url': 'https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html', 'version': 'current', 'note': 'Design review pillars.'},
        {'title': 'Architecture decision records', 'url': 'https://adr.github.io/', 'version': 'current', 'note': 'Recording decisions.'},
        {'title': 'Google SRE workbook: implementing SLOs', 'url': 'https://sre.google/workbook/implementing-slos/', 'version': 'online edition', 'note': 'Objectives and error budgets.'}],
}
