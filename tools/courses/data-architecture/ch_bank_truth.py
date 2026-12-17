"""Chapter: Case study, one version of the truth for a global bank (Module 13).

Original explanations, examples and diagrams. Tested code: tools/course_code/bank_truth (Python standard library).
All people and figures are generated. Harbour Bank is fictional. Technical guidance, not legal advice.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'bank-metadata-lineage-case-study',
    'title': 'Case Study: One Version of the Truth for a Global Bank',
    'description': 'Turn three conflicting "active customer" numbers into one: a reconciliation bridge, the '
                   'governance controls behind it, and a dependency-ordered roadmap.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Generated data with a fixed seed.',
    'lab_minutes': 45,
    'prerequisites': ['All earlier chapters of this module.'],
    'objectives': [
        'Explain why units report different numbers for the same idea.',
        'Build a reconciliation bridge from reported to agreed figures.',
        'Connect each bridge step to a governance control.',
        'Order the programme by dependency and measure outcomes.',
        'Present the result to a board.',
    ],
    'why': '<p>Harbour Bank\'s board pack adds three units\' active-customer counts and reports 2,447 (scaled down for the lab). Retail counts customers with a transaction in the last 90 days, from a snapshot nine days old. Corporate counts any open account. Wealth counts transactions in the last 180 days. 617 people are customers of more than one unit, and there is no central metadata and no lineage. Everything in this module now comes together.</p>'
           '<p>The lab rebuilds the three numbers from shared data, then bridges them to one agreed definition: an open account and a transaction in the last 90 days, each person counted once. Fresh data adds 16. Aligning the definitions removes 184 in retail, 151 in corporate and 81 in wealth. Counting each person once removes 207 more. The agreed figure is 1,840, which is 24.8% below the board pack. A dependency-ordered roadmap reaches one number in the board pack by the fifth quarter.</p>',
    'roles': ['Chief Data Officer', 'Data Architect', 'Head of Finance Reporting', 'Data Governance Lead'],
    'outcomes': ['A reconciliation bridge.', 'A control for each bridge step.', 'A roadmap with outcome measures.'],
    'concepts': {
        'simple': ul(
            '<strong>Three numbers, three causes</strong>: different definitions, stale data and double counting across units.',
            '<strong>A bridge</strong> explains, step by step, how one figure becomes another, so nobody has to argue about which is "right".',
            '<strong>Each step has a fix</strong>: a glossary decision, a freshness SLA, a master customer crosswalk.',
            '<strong>Order matters</strong>: the definition and the crosswalk come before one shared metric.'),
        'intermediate': '''
<p><strong>Why sums mislead.</strong> Adding unit numbers double-counts people who bank with several units: 207 in the lab. It also mixes definitions: corporate\'s "any open account" includes dormant customers, and wealth\'s 180-day window is twice as long as retail\'s.</p>
<p><strong>Stale inputs.</strong> Retail\'s snapshot is nine days old, so customers who were inactive then and active since are missing: +16. This is small next to the other steps, but it is the kind of error that changes from month to month, and it is fixed by the freshness SLA and alerts from the metadata chapter.</p>
<p><strong>The agreed definition.</strong> The council (operating-model chapter) agrees one term in the glossary: an open account and a transaction in the last 90 days, counted per person. Units may keep their own measures under different names, such as "corporate open relationships", but the board sees one active-customer number.</p>''',
        'advanced': '''
<p><strong>Bridge steps map to controls.</strong> Current data maps to the freshness SLA on CDE inputs. Agreed definition maps to the glossary term, the CDE inventory and one implementation in the semantic layer. Count each person once maps to the customer MDM crosswalk with measured false-merge and missed-match rates. The lab assumes a perfect crosswalk; in practice, report the bridge with the matching error rate from the MDM chapter.</p>
<p><strong>The bridge as a permanent control.</strong> Keep producing the bridge in every board pack for at least a year. It explains movements, catches regressions (a unit reverting to its own definition shows up as a new step) and builds trust while old reports are retired.</p>
<p><strong>Lineage as evidence.</strong> Column lineage from source accounts to the board figure shows which definition and which crosswalk version produced it. That is the BCBS 239 evidence, and it is what lets you answer "why did the number change?" in minutes rather than weeks.</p>''',
        'architect': '''
<p><strong>Roadmap by dependency.</strong> Quarter 1: council agrees the definition, freshness SLAs and alerts, and the MDM crosswalk starts (these three do not depend on each other). Quarter 2: active_customer becomes a CDE with an owner and threshold. Quarter 3: one implementation in the semantic layer, which needs the definition and the crosswalk. Quarter 4: column lineage and the reconciliation bridge in every pack. Quarter 5: retire unit-level definitions.</p>
<p><strong>Measure outcomes, not activity.</strong> Each item has a measure: an approved term, an owner and threshold, no stale inputs, a duplicate rate, one SQL definition, an end-to-end trace, every difference explained, one number. Report these to the board each quarter next to the bridge.</p>
<p><strong>The pattern repeats.</strong> Active customers is the first metric, not the only one. Capital, liquidity and large exposures follow the same steps: definition, CDEs, freshness, mastering, one implementation, lineage, bridge, retirement. The first metric builds the platform; the rest reuse it.</p>''',
    },
    'diagrams': [
        {'id': 'bridge', 'title': 'From 2,447 to 1,840',
         'caption': 'From the lab: each step of the bridge has a cause and a control.',
         'svg': '''<svg viewBox="0 0 640 240" role="img" aria-labelledby="br-t br-d" class="dg">
<title id="br-t">Reconciliation bridge</title>
<desc id="br-d">Board pack 2,447; current data plus 16; agreed definition minus 184 retail, minus 151 corporate, minus 81 wealth; count each person once minus 207; agreed number 1,840.</desc>
<rect class="dg-box" x="20" y="40" width="70" height="160"/><text class="dg-txt" x="22" y="30">2,447</text>
<rect class="dg-acc" x="100" y="39" width="70" height="2"/><text class="dg-txt" x="110" y="30">+16</text>
<rect class="dg-warn" x="180" y="39" width="70" height="12"/><text class="dg-txt" x="190" y="30">-184</text>
<rect class="dg-warn" x="260" y="51" width="70" height="10"/><text class="dg-txt" x="270" y="30">-151</text>
<rect class="dg-warn" x="340" y="61" width="70" height="5"/><text class="dg-txt" x="350" y="30">-81</text>
<rect class="dg-warn" x="420" y="66" width="70" height="14"/><text class="dg-txt" x="430" y="30">-207</text>
<rect class="dg-acc" x="520" y="80" width="90" height="120"/><text class="dg-txt" x="530" y="72">1,840</text>
<g class="dg-mut"><text x="20" y="220">board</text><text x="100" y="220">fresh</text><text x="180" y="220">retail</text><text x="260" y="220">corporate</text><text x="340" y="220">wealth</text><text x="420" y="220">once each</text><text x="520" y="220">agreed</text></g></svg>'''},
        {'id': 'roadmap', 'title': 'Roadmap in dependency order',
         'caption': 'Three independent starts in Q1; one number by Q5.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="rm-t rm-d" class="dg">
<title id="rm-t">Roadmap</title>
<desc id="rm-d">Q1: definition, freshness SLA, MDM crosswalk. Q2: CDE with owner. Q3: one semantic-layer metric. Q4: lineage and reconciliation bridge. Q5: retire unit definitions.</desc>
<g class="dg-txt"><text x="20" y="25">Q1</text><text x="150" y="25">Q2</text><text x="280" y="25">Q3</text><text x="410" y="25">Q4</text><text x="540" y="25">Q5</text></g>
<rect class="dg-box" x="20" y="40" width="115" height="35"/><text class="dg-mut" x="26" y="62">definition</text>
<rect class="dg-box" x="20" y="85" width="115" height="35"/><text class="dg-mut" x="26" y="107">freshness SLA</text>
<rect class="dg-box" x="20" y="130" width="115" height="35"/><text class="dg-mut" x="26" y="152">MDM crosswalk</text>
<rect class="dg-box" x="150" y="40" width="115" height="35"/><text class="dg-mut" x="156" y="62">CDE + owner</text>
<rect class="dg-acc" x="280" y="85" width="115" height="35"/><text class="dg-mut" x="286" y="107">one metric</text>
<rect class="dg-box" x="410" y="40" width="115" height="35"/><text class="dg-mut" x="416" y="62">lineage</text>
<rect class="dg-box" x="410" y="130" width="115" height="35"/><text class="dg-mut" x="416" y="152">bridge in pack</text>
<rect class="dg-acc" x="540" y="85" width="90" height="35"/><text class="dg-mut" x="546" y="107">one number</text>
<line class="dg-line" x1="135" y1="57" x2="150" y2="57"/><line class="dg-line" x1="265" y1="57" x2="280" y2="100"/><line class="dg-line" x1="135" y1="147" x2="280" y2="105"/><line class="dg-line" x1="395" y1="100" x2="410" y2="57"/><line class="dg-line" x1="395" y1="105" x2="410" y2="147"/><line class="dg-line" x1="135" y1="102" x2="410" y2="150"/><line class="dg-line" x1="525" y1="57" x2="540" y2="100"/><line class="dg-line" x1="525" y1="147" x2="540" y2="105"/></svg>'''},
    ],
    'lab': {
        'goal': 'Rebuild three unit numbers, bridge them to one agreed figure, and plan the programme in dependency order.',
        'setup': '<p>Python 3.10 or later; standard library only. Data is generated with a fixed seed.</p>',
        'steps': [
            '<strong>Run</strong> <code>python truth_lab.py</code>. Which bridge step would surprise the board most?',
            '<strong>Set</strong> the retail snapshot lag to 30 days. How large does the staleness step become?',
            '<strong>Change</strong> the agreed window to 180 days. Which steps move, and is the choice a technical one?',
            '<strong>Add</strong> a 2% false-merge rate to the crosswalk step. How would you show it in the bridge?',
            '<strong>Write</strong> the one-page board note: the number, the bridge, the controls and the roadmap.',
        ],
        'code': [
            tested('truth.py: units, bridge and roadmap', 'bank_truth/truth.py'),
            tested('truth_lab.py', 'bank_truth/truth_lab.py', 'bank_truth/truth_lab'),
            tested('test_truth.py', 'bank_truth/test_truth.py'),
        ],
        'verify': ul('Units report 1,761, 399 and 287: 2,447 in total.', 'Bridge: +16, -184, -151, -81, -207.', 'Agreed number 1,840 (-24.8%).', 'One number by Q5.'),
        'extend': ul('Implement the agreed metric once as a SQL view and compute it in SQLite.', 'Repeat the exercise for a second metric, such as total exposure.'),
    },
    'scenarios': [
        {'id': 'sc-board', 'title': 'The board pack that fell by a quarter', 'industry': 'Banking', 'kind': 'Communication', 'context': 'Agreed number is 24.8% lower.', 'architecture': 'Board reporting.', 'volume': 'One KPI.',
         'problem': 'Fear the drop looks like customer loss.', 'symptoms': ul('Executives resisted the change.'), 'impact': 'Programme at risk.',
         'investigation': ol('Built the bridge.'), 'root_cause': 'Old number overstated by definition and double counting.', 'mitigation': 'Bridge shown with restated history.',
         'solution': 'Restate prior periods on the new definition and show the bridge for one year.',
         'steps': ol('Restate.', 'Bridge.', 'Explain.'), 'code': snippet('Bridge', '''board -> fresh -> definition per unit -> once per person -> agreed''', 'text'),
         'alternatives': ul('Show both for a transition period.'), 'tradeoffs': 'Short-term discomfort.', 'validation': 'Board sign-off.', 'monitoring': 'Bridge steps each month.',
         'interview': '"A bridge turns an argument into an explanation."'},
        {'id': 'sc-regress', 'title': 'The unit that reverted', 'industry': 'Banking', 'kind': 'Control', 'context': 'Corporate used its own definition again.', 'architecture': 'Semantic layer plus unit reports.', 'volume': 'One unit.',
         'problem': 'Numbers diverged again.', 'symptoms': ul('New bridge step appeared.'), 'impact': 'Confusion.',
         'investigation': ol('Lineage of the unit report.'), 'root_cause': 'Old report not retired.', 'mitigation': 'Redirected to the shared metric.',
         'solution': 'Retire unit-level definitions; keep the bridge to detect regressions.',
         'steps': ol('Detect.', 'Trace.', 'Retire.'), 'code': snippet('Detect', '''bridge step 'apply agreed definition in corporate' != 0 -> investigate''', 'text'),
         'alternatives': ul('Rename the unit measure.'), 'tradeoffs': 'Unit autonomy.', 'validation': 'Zero definition steps.', 'monitoring': 'Bridge.',
         'interview': '"Keep the bridge until nothing moves through it."'},
        {'id': 'sc-order', 'title': 'Starting with the dashboard', 'industry': 'Banking', 'kind': 'Roadmap', 'context': 'Team built a new KPI dashboard first.', 'architecture': 'BI.', 'volume': 'One metric.',
         'problem': 'Dashboard showed a fourth number.', 'symptoms': ul('No agreed definition, no crosswalk.'), 'impact': 'More confusion.',
         'investigation': ol('Checked dependencies.'), 'root_cause': 'Wrong order.', 'mitigation': 'Paused dashboard.',
         'solution': 'Definition, freshness and crosswalk first; one metric next; dashboards last.',
         'steps': ol('Order by dependency.', 'Measure outcomes.', 'Then visualise.'), 'code': snippet('Order', '''q[item] = 1 + max(q[dep] for dep in deps)''', 'python'),
         'alternatives': ul('Prototype with caveats.'), 'tradeoffs': 'Slower visible progress.', 'validation': 'One number.', 'monitoring': 'Roadmap measures.',
         'interview': '"A new dashboard on old definitions is a fourth number."'},
    ],
    'questions': [
        Q(1, 'E', 'causes', 'Conceptual', 'Why do Harbour Bank\'s units report different active-customer numbers?', 'Three causes.', 'Different definitions, a stale snapshot in retail, and people counted in several units.', 'Diagnosis.', 'Bad code.', 'Blaming one unit.', 'Definition, freshness, duplicates.'),
        Q(2, 'E', 'bridge', 'Multiple choice', 'What does a reconciliation bridge do?', 'Explain.', 'Explains step by step how one figure becomes another.', 'Reporting.', 'Picks a winner.', 'Arguing about which number is right.', 'Explains differences.', '#concepts',
          options=['Explains step by step how one figure becomes another', 'Averages the numbers', 'Picks the largest number', 'Deletes old reports'], answer=0),
        Q(3, 'E', 'agreed', 'Conceptual', 'What is the agreed definition in the lab?', 'Glossary.', 'An open account and a transaction in the last 90 days, each person counted once.', 'Definitions.', '180 days.', 'Unit definitions.', 'Open plus 90 days, per person.'),
        Q(4, 'E', 'sum', 'Conceptual', 'Why is summing unit numbers wrong?', 'Duplicates.', 'People who are customers of several units are counted more than once (207 in the lab).', 'Aggregation.', 'Weighted sum.', 'Adding across units.', 'Double counting.'),
        Q(5, 'I', 'controls', 'Scenario', 'Name the control behind each bridge step.', 'Mapping.', 'Fresh data: freshness SLA and alerts. Definition: glossary term, CDE, one semantic-layer implementation. Once per person: MDM crosswalk with measured error rates.', 'Governance.', 'Manual adjustments.', 'Fixing numbers by hand.', 'A control per step.', '#concepts'),
        Q(6, 'I', 'drop', 'Scenario', 'The agreed number is 24.8% lower. How do you present it?', 'Restate.', 'Restate prior periods on the new definition so trends are comparable, and show the bridge so the drop is explained, not mistaken for customer loss.', 'Communication.', 'Phase in.', 'Hiding the change.', 'Restate and bridge.', '#lab'),
        Q(7, 'I', 'order', 'Scenario', 'Why not build the semantic-layer metric in Q1?', 'Dependencies.', 'It needs the agreed definition and the crosswalk; built earlier, it would encode a fourth definition.', 'Planning.', 'Prototype.', 'Building before agreeing.', 'Dependencies first.', '#lab'),
        Q(8, 'I', 'sql', 'SQL', 'Write the agreed metric as SQL over accounts(unit, person_id, is_open, last_txn).', 'Distinct people.', "SELECT COUNT(DISTINCT person_id) AS active_customers\nFROM accounts\nWHERE is_open AND last_txn >= current_date - INTERVAL 90 DAYS;", 'Semantic layer.', 'Per unit then sum.', 'Counting unit keys.', 'Distinct persons.', '#lab',
          output='active_customers\n1840'),
        Q(9, 'A', 'mdm', 'Scenario', 'The crosswalk has a 2% false-merge rate. How does that affect the bridge?', 'Error.', 'False merges undercount people; report the crosswalk step with its measured error range and improve thresholds (MDM chapter).', 'Quality.', 'Ignore.', 'Assuming a perfect crosswalk.', 'Show the error range.', '#concepts'),
        Q(10, 'A', 'permanent', 'Scenario', 'How long should the bridge appear in board packs?', 'Regression.', 'At least a year and until every definition step is zero for several periods; it also detects units reverting.', 'Control.', 'One quarter.', 'Dropping it after launch.', 'Until nothing moves through it.', '#concepts'),
        Q(11, 'A', 'evidence', 'Scenario', 'A regulator asks how the active-customer figure is produced. What do you show?', 'Evidence.', 'The glossary definition and owner, the CDE entry, column lineage to sources, freshness and quality results, crosswalk error rates, and the bridge.', 'Assurance.', 'SQL only.', 'A diagram without controls.', 'Definition, lineage, controls.', '#concepts'),
        Q(12, 'A', 'units', 'Scenario', 'Corporate needs its "open relationships" measure. Allowed?', 'Naming.', 'Yes, under a different, clearly defined name in the glossary; it must not be called active customers.', 'Glossary.', 'Ban it.', 'Same name, different meaning.', 'Different name.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Harbour Bank\'s end state for this metric.', 'Synthesis.', 'Hybrid governance with council-owned term; CDE with owner and threshold; freshness SLAs; customer MDM crosswalk; one semantic-layer implementation; column lineage to the board pack; bridge in each pack; unit definitions retired or renamed; ABAC on customer data; retention and erasure respected in the crosswalk.', 'Synthesis.', 'Central warehouse only.', 'Technology without decisions.', 'All module controls together.', '#lab'),
        Q(14, 'X', 'next', 'Open-ended', 'How do you scale from one metric to fifty?', 'Reuse.', 'Reuse the pattern and platform: definition by council, CDEs, freshness, mastering, one implementation, lineage, bridge, retirement; prioritise by regulatory and board impact; measure outcomes per metric.', 'Strategy.', 'All at once.', 'Rebuilding per metric.', 'Repeat the pattern.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which components implement this on Databricks and AWS?', 'Stack.', 'Unity Catalog (glossary tags, CDE tags, lineage, access); a metric layer such as Unity Catalog metric views or a semantic layer tool; Delta tables for crosswalk and golden records; pipeline expectations and freshness alerts; dashboards with the bridge.', 'Tooling.', 'BI-only metrics.', 'Defining metrics in each dashboard.', 'Catalogue plus metric layer.', '#concepts'),
    ],
    'mistakes': [
        M('Summing unit numbers', 'Easy.', 'Double counting.', 'Count distinct people.', 'Units with no shared customers.'),
        M('Picking a winner', 'Quick decision.', 'Unexplained change.', 'Agree a definition and bridge.', 'None.'),
        M('Dashboards first', 'Visible progress.', 'A fourth number.', 'Dependencies first.', 'Clearly labelled prototypes.'),
        M('Dropping the bridge early', 'Done.', 'Regressions unseen.', 'Keep it until nothing moves.', 'None.')],
    'decision': {'intro': 'Which fix for which bridge step?', 'rows': [
        ('Stale inputs', 'Freshness SLA and alerts', 'Metadata chapter.'),
        ('Different definitions', 'Council term, CDE, one implementation', 'Operating model, CDE chapters.'),
        ('Double counting', 'MDM crosswalk', 'MDM chapter.'),
        ('Unexplained changes', 'Lineage and bridge', 'Lineage chapter.')]},
    'assessment': {
        'quiz': [
            Z('Board', 'Board pack total?', ['2,447', '1,840', '1,761', '3,000'], 'Sum of units.'),
            Z('Final', 'Agreed number?', ['1,840', '2,447', '2,047', '2,463'], 'Each person once.'),
            Z('Dup', 'Removed by counting each person once?', ['207', '16', '184', '617'], 'Crosswalk.'),
            Z('Fresh', 'Effect of current data?', ['+16', '-16', '+207', '0'], 'Retail snapshot.'),
            Z('Pct', 'Change against the board pack?', ['-24.8%', '+24.8%', '-8.2%', '0%'], '-607.'),
            Z('Q', 'One number by which quarter?', ['Q5', 'Q1', 'Q3', 'Q8'], 'Dependency order.')],
        'assignment': '<p>Choose a metric reported differently by several teams. Collect each definition, build the bridge to an agreed definition, name the control for each step, and write a dependency-ordered roadmap with outcome measures and a one-page board note.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: definitions 2, bridge 3, controls 2, roadmap and board note 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Three causes: definition, freshness, duplicates.', 'Bridge, do not argue.', 'Control per step.', 'Order by dependency.', 'Restate history.', 'Keep the bridge until nothing moves.'],
        'terms': [('Reconciliation bridge', 'Step-by-step explanation between figures.'), ('Agreed definition', 'Council-approved glossary term.'), ('Crosswalk', 'Map from unit keys to master person.'), ('Restatement', 'Recomputing history on a new definition.'), ('Regression', 'Return of an old definition.')],
        'configs': [('DEFINITIONS', 'truth.py', 'Unit rules'), ('AGREED', 'truth.py', 'Agreed rule'), ('ROADMAP', 'truth.py', 'Work and dependencies')],
        'practices': ['Restate prior periods.', 'Show error ranges.', 'Measure outcomes.', 'Retire old definitions.'],
        'talking': ['A bridge turns an argument into an explanation.', 'A new dashboard on old definitions is a fourth number.', 'The first metric builds the platform; the rest reuse it.']},
    'references': [
        {'title': 'BCBS 239: principles for effective risk data aggregation and risk reporting', 'url': 'https://www.bis.org/publ/bcbs239.htm', 'version': '2013', 'note': 'Accuracy, completeness, adaptability.'},
        {'title': 'Databricks: Unity Catalog metric views', 'url': 'https://docs.databricks.com/aws/en/uc-semantics/metric-views', 'version': 'current', 'note': 'One metric definition.'},
        {'title': 'DAMA International: DAMA-DMBOK', 'url': 'https://www.dama.org/cpages/body-of-knowledge', 'version': '2nd edition', 'note': 'Governance framework.'}],
}
