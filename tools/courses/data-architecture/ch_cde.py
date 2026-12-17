"""Chapter: Critical data elements (Module 13).

Original explanations, examples and diagrams. Tested code: tools/course_code/cde (Python standard library).
All names and figures are illustrative. Harbour Bank is fictional. Technical guidance, not legal advice.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'critical-data-elements',
    'title': 'Critical Data Elements: Choosing the Few That Matter and Holding Them to a Higher Standard',
    'description': 'Score data elements by regulatory use, reach and materiality, pick the critical few, '
                   'set stricter thresholds and rate each report by its weakest element.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Figures are illustrative.',
    'lab_minutes': 35,
    'prerequisites': ['Metadata, catalogues and glossaries (this module).', 'Configurable data quality rules (Module 8).'],
    'objectives': [
        'Explain what makes a data element critical.',
        'Score candidates and select a short list of CDEs.',
        'Set stricter quality thresholds and owners for CDEs.',
        'Rate reports by their weakest element.',
        'Use CDEs to focus governance, lineage and quality effort.',
    ],
    'why': '<p>Harbour Bank has thousands of columns and cannot govern them all equally. Regulators expect the bank to know which data drives its capital, liquidity and large-exposure reports, and to show that this data is controlled. Critical data elements (CDEs) are that short list.</p>'
           '<p>The lab scores 12 candidate elements and selects 4 as CDEs. It then checks 5,000 generated loan records. <code>risk_rating</code> is 99.06% valid: 47 records are unrated or invalid after a source change. That misses the 99.5% CDE threshold, so the capital report is at risk. With one 95% threshold for every element, all five reports pass and nobody notices.</p>',
    'roles': ['Data Governance Lead', 'Data Architect', 'Risk Data Owner', 'Data Steward'],
    'outcomes': ['A CDE scoring method.', 'A CDE inventory with thresholds.', 'A report confidence view.'],
    'concepts': {
        'simple': ul(
            '<strong>A data element</strong> is a single business fact, such as exposure amount or risk rating.',
            '<strong>A critical data element (CDE)</strong> is one whose errors would materially affect regulatory reports, financial results or key decisions.',
            '<strong>CDEs get more</strong>: a named owner, a glossary definition, lineage to source, stricter quality thresholds and monitoring.',
            '<strong>Keep the list short</strong>: dozens per domain, not thousands.'),
        'intermediate': '''
<p><strong>Scoring.</strong> Score each candidate on regulatory use (weighted heavily), use in other reports, number of downstream consumers, and financial materiality. The lab uses 3 × regulatory reports + other reports + consumers / 10 + materiality, with 10 as the cut-off. <code>exposure_amount</code> scores 21.4; <code>free_text_notes</code> scores 0.1.</p>
<p><strong>Scores are a starting point.</strong> <code>collateral_value</code> scores 8.5, just below the cut-off, but it is used directly in capital. Stewards should review borderline elements, and most banks would add it. Record why each element was included or excluded.</p>
<p><strong>The CDE inventory.</strong> For each CDE: definition (glossary term), owner, source systems, lineage, quality rules, thresholds, and the reports that use it. This is the core of the BCBS 239 evidence in a later chapter.</p>''',
        'advanced': '''
<p><strong>Thresholds by criticality.</strong> In the lab, CDEs must be 99.5% valid and other elements 95%. <code>risk_rating</code> at 99.06% passes the general threshold but fails the CDE one. A single threshold for everything either floods teams with alerts on unimportant data or misses the errors that matter.</p>
<p><strong>Weakest-element rating.</strong> A report is only as good as its weakest input. Rate each report by the lowest-quality element it uses, and flag any CDE below threshold. Here, capital (RWA) is at risk because of 47 bad ratings, while large exposures and liquidity are fine.</p>
<p><strong>Dimensions.</strong> The lab checks validity and completeness. Real CDE monitoring adds accuracy (against a trusted source), consistency (across systems), timeliness and uniqueness. Choose the dimensions that would actually break the report.</p>''',
        'architect': '''
<p><strong>CDEs focus everything.</strong> Use the CDE list to decide where to spend: column-level lineage for CDEs first, quality rules at each hop for CDEs, reconciliations between systems for CDEs, and access reviews for CDEs. The rest gets lighter, generic controls.</p>
<p><strong>In the platform.</strong> Tag CDE columns in Unity Catalog (for example <code>cde = true</code>, <code>cde_owner</code>), attach quality expectations in pipelines, and publish CDE quality to a dashboard that report owners sign off before submission.</p>
<p><strong>Review cycle.</strong> Reports change, so the CDE list must too. Review it each year and whenever a regulatory report is added or changed. Retire CDEs that are no longer used.</p>''',
    },
    'diagrams': [
        {'id': 'funnel', 'title': 'From thousands of elements to a few CDEs',
         'caption': 'Score, review, then hold the CDEs to stricter controls.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="fu-t fu-d" class="dg">
<title id="fu-t">CDE selection funnel</title>
<desc id="fu-d">All data elements are scored by regulatory use, reach and materiality, reviewed by stewards, and the critical data elements get owners, lineage, strict thresholds and monitoring.</desc>
<rect class="dg-box" x="20" y="20" width="600" height="40"/><text class="dg-txt" x="40" y="45">all elements: thousands of columns</text>
<rect class="dg-box" x="90" y="75" width="460" height="40"/><text class="dg-txt" x="110" y="100">scored: regulatory x3, reports, consumers, materiality</text>
<rect class="dg-acc" x="180" y="130" width="280" height="50"/><text class="dg-txt" x="200" y="152">CDEs: 4 of 12 in the lab</text><text class="dg-mut" x="200" y="170">owner, lineage, 99.5%, monitoring</text></svg>'''},
        {'id': 'weakest', 'title': 'Capital is only as good as its weakest CDE',
         'caption': 'From the lab: risk_rating fails the CDE threshold; with a single 95% rule nobody would notice.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="wk-t wk-d" class="dg">
<title id="wk-t">Weakest element</title>
<desc id="wk-d">Capital report uses exposure amount 99.86%, risk rating 99.06%, collateral value 99.72% and counterparty id 100%. Risk rating is below the 99.5% CDE threshold, so the report is at risk.</desc>
<rect class="dg-box" x="20" y="20" width="140" height="40"/><text class="dg-txt" x="30" y="45">exposure 99.86%</text>
<rect class="dg-warn" x="170" y="20" width="140" height="40"/><text class="dg-txt" x="180" y="45">rating 99.06%</text>
<rect class="dg-box" x="320" y="20" width="140" height="40"/><text class="dg-txt" x="330" y="45">collateral 99.72%</text>
<rect class="dg-box" x="470" y="20" width="150" height="40"/><text class="dg-txt" x="480" y="45">counterparty 100%</text>
<rect class="dg-warn" x="220" y="110" width="200" height="45"/><text class="dg-txt" x="240" y="137">capital (RWA): at risk</text>
<line class="dg-line" x1="90" y1="60" x2="300" y2="110"/><line class="dg-line" x1="240" y1="60" x2="310" y2="110"/><line class="dg-line" x1="390" y1="60" x2="330" y2="110"/><line class="dg-line" x1="545" y1="60" x2="340" y2="110"/></svg>'''},
    ],
    'lab': {
        'goal': 'Select CDEs for Harbour Bank\'s regulatory reports and rate each report by its weakest element.',
        'setup': '<p>Python 3.10 or later; standard library only. Records are generated with a fixed seed.</p>',
        'steps': [
            '<strong>Run</strong> <code>python cde_lab.py</code>. Would you add <code>collateral_value</code> as a CDE? Why?',
            '<strong>Lower</strong> <code>CDE_SCORE</code> to 7.5. Which elements join, and is the list still short?',
            '<strong>Change</strong> the defect rate for ratings from 1.2% to 0.3%. Does capital pass?',
            '<strong>Add</strong> a consistency check: exposure must not exceed 100 times collateral for mortgages.',
            '<strong>Write</strong> the CDE inventory entry for <code>risk_rating</code>.',
        ],
        'code': [
            tested('cde.py: scoring, quality and report rating', 'cde/cde.py'),
            tested('cde_lab.py', 'cde/cde_lab.py', 'cde/cde_lab'),
            tested('test_cde.py', 'cde/test_cde.py'),
        ],
        'verify': ul('4 of 12 elements selected as CDEs.', 'risk_rating 99.06% valid: fails 99.5%.', 'Capital (RWA) at risk; all other reports ok.', 'With one 95% threshold, every report passes.'),
        'extend': ul('Add timeliness: records must arrive by 06:00 for the daily capital run.', 'Store CDE tags in a Unity Catalog table and read them in the lab.'),
    },
    'scenarios': [
        {'id': 'sc-rating', 'title': 'The unrated loans', 'industry': 'Banking', 'kind': 'Quality', 'context': 'A source system change introduced "NR" ratings.', 'architecture': 'Loan system to risk warehouse.', 'volume': '47 of 5,000 records.',
         'problem': 'Capital calculated with default weights.', 'symptoms': ul('Small rise in RWA.', 'Quality dashboard green at 95%.'), 'impact': 'Misstated capital.',
         'investigation': ol('Checked weakest element per report.'), 'root_cause': 'One threshold for all data.', 'mitigation': 'Ratings corrected at source.',
         'solution': 'CDE threshold of 99.5% and a pre-submission sign-off on CDE quality.',
         'steps': ol('Tag CDEs.', 'Stricter thresholds.', 'Sign-off.'), 'code': snippet('Rule', '''valid = rating in {'1','2','3','4','5','6','7','D'}   # CDE: >= 99.5%''', 'python'),
         'alternatives': ul('Block load on invalid ratings.'), 'tradeoffs': 'More alerts.', 'validation': 'Back-test on past changes.', 'monitoring': 'Daily CDE quality.',
         'interview': '"A single threshold misses the errors that matter."'},
        {'id': 'sc-thousand', 'title': 'A thousand CDEs', 'industry': 'Banking', 'kind': 'Scope', 'context': 'Every column used in any report became a CDE.', 'architecture': 'Governance programme.', 'volume': '1,200 CDEs.',
         'problem': 'Owners overwhelmed.', 'symptoms': ul('Most CDEs undocumented.'), 'impact': 'CDE label meaningless.',
         'investigation': ol('Scored each.'), 'root_cause': 'No selection method.', 'mitigation': 'Re-scored.',
         'solution': 'Score by regulatory use, reach and materiality; keep dozens per domain.',
         'steps': ol('Score.', 'Review.', 'Retire.'), 'code': snippet('Score', '''3 * regulatory + other + consumers / 10 + materiality''', 'text'),
         'alternatives': ul('Tiered criticality.'), 'tradeoffs': 'Some useful elements lose focus.', 'validation': 'Owner capacity.', 'monitoring': 'CDE count.',
         'interview': '"If everything is critical, nothing is."'},
        {'id': 'sc-borderline', 'title': 'The borderline element', 'industry': 'Banking', 'kind': 'Judgement', 'context': 'Collateral value scored 8.5 against a cut-off of 10.', 'architecture': 'Scoring model.', 'volume': '1 element.',
         'problem': 'Excluded by the formula.', 'symptoms': ul('Used directly in capital.'), 'impact': 'Uncontrolled input.',
         'investigation': ol('Steward review.'), 'root_cause': 'Formula without review.', 'mitigation': 'Added with rationale.',
         'solution': 'Scores propose; stewards decide; record the reason.',
         'steps': ol('Score.', 'Review borderline.', 'Record rationale.'), 'code': snippet('Record', '''cde_decision(element, include=True, reason='direct capital input')''', 'text'),
         'alternatives': ul('Mandatory list per report.'), 'tradeoffs': 'Judgement varies.', 'validation': 'Annual review.', 'monitoring': 'Decision log.',
         'interview': '"The formula proposes; people decide."'},
    ],
    'questions': [
        Q(1, 'E', 'definition', 'Conceptual', 'What is a critical data element?', 'Impact.', 'A data element whose errors would materially affect regulatory reports, financial results or key decisions.', 'Foundations.', 'Key fields.', 'Calling every column critical.', 'Material impact.'),
        Q(2, 'E', 'extra', 'Multiple choice', 'Which of these does a CDE get that ordinary elements may not?', 'Controls.', 'A stricter quality threshold with an owner and lineage.', 'Controls.', 'Encryption.', 'Same treatment for all.', 'Stricter controls.', '#concepts',
          options=['A stricter quality threshold, owner and lineage', 'A longer column name', 'A separate database', 'Nothing extra'], answer=0),
        Q(3, 'E', 'short', 'Conceptual', 'Why keep the CDE list short?', 'Focus.', 'Owners and controls are limited; a long list dilutes attention so nothing gets the extra care.', 'Scope.', 'Tiers.', 'Thousands of CDEs.', 'Focus.'),
        Q(4, 'E', 'weakest', 'Conceptual', 'How does the lab rate a report?', 'Minimum.', 'By its weakest element; any CDE below threshold puts the report at risk.', 'Rating.', 'Average.', 'Averaging quality.', 'Weakest element.'),
        Q(5, 'I', 'score', 'Scenario', 'An element is used in 2 regulatory reports and 1 other, has 30 consumers and materiality 3. What is its score, and is it a CDE?', 'Formula.', '3×2 + 1 + 3 + 3 = 13; above 10, so yes.', 'Scoring.', 'Ranking.', 'Ignoring regulatory weight.', '13, CDE.', '#lab'),
        Q(6, 'I', 'threshold', 'Scenario', 'risk_rating is 99.06% valid. Under which rule does capital fail?', 'Thresholds.', 'Under the 99.5% CDE threshold; under a single 95% rule it passes and nobody notices.', 'Controls.', 'Absolute counts.', 'One threshold for everything.', 'CDE threshold.', '#lab'),
        Q(7, 'I', 'borderline', 'Scenario', 'collateral_value scores 8.5 against a cut-off of 10. Include it?', 'Judgement.', 'Probably yes: it is a direct input to capital. The steward includes it and records the reason.', 'Judgement.', 'Lower the cut-off.', 'Trusting the formula blindly.', 'Include with rationale.', '#concepts'),
        Q(8, 'I', 'coding', 'Coding', 'Write a function that rates a report by its weakest element given a quality dict.', 'min.', "def weakest(quality, elements):\n    return min((quality[e], e) for e in elements if e in quality)", 'Rating.', 'Pandas.', 'Averaging.', 'min over elements.', '#lab',
          output="weakest(q, ['exposure_amount', 'risk_rating']) -> (0.9906, 'risk_rating')"),
        Q(9, 'A', 'dimensions', 'Scenario', 'Which quality dimensions would you monitor for exposure_amount?', 'Fit.', 'Validity (non-negative), completeness, accuracy against the ledger, consistency with the loan system, timeliness for the daily run.', 'Quality.', 'Validity only.', 'One dimension.', 'Several dimensions.', '#concepts'),
        Q(10, 'A', 'tags', 'Configuration', 'How do you mark CDEs in Unity Catalog?', 'Tags.', "ALTER TABLE loans ALTER COLUMN risk_rating SET TAGS ('cde' = 'true', 'cde_owner' = 'risk-data-owners');", 'Platform.', 'Comments.', 'A spreadsheet list.', 'Column tags.', '#concepts'),
        Q(11, 'A', 'signoff', 'Scenario', 'How do you make sure CDE quality is checked before a regulatory submission?', 'Gate.', 'A pre-submission dashboard of CDE quality per report, signed off by the report owner; any CDE below threshold needs an approved exception.', 'Controls.', 'Email.', 'Submitting first.', 'Signed gate.', '#concepts'),
        Q(12, 'A', 'review', 'Scenario', 'A new regulatory report is added. What happens to the CDE list?', 'Review.', 'Score its elements, add new CDEs with owners and lineage, and adjust thresholds; retire CDEs no longer used.', 'Lifecycle.', 'Annual only.', 'Static list.', 'Re-score.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Harbour Bank\'s CDE programme.', 'Components.', 'Scoring method and review; CDE inventory in the catalogue (term, owner, sources, lineage, rules, thresholds, reports); tags in Unity Catalog; quality expectations at each hop; daily dashboard; pre-submission sign-off; annual review.', 'Synthesis.', 'Spreadsheet inventory.', 'Inventory without monitoring.', 'Inventory plus controls.', '#concepts'),
        Q(14, 'X', 'focus', 'Open-ended', 'How do CDEs focus the rest of the governance programme?', 'Priority.', 'Column lineage, reconciliations, quality rules, access reviews and glossary coverage are done first and deepest for CDEs; other data gets generic controls.', 'Strategy.', 'Equal effort.', 'Boiling the ocean.', 'CDEs first.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools implement CDE controls on Databricks?', 'Stack.', 'Unity Catalog tags for CDEs; Lakeflow Declarative Pipelines expectations or a quality library for rules; Unity Catalog lineage for CDE paths; a dashboard for sign-off.', 'Tooling.', 'Commercial DQ tool.', 'Manual checks.', 'Tags, expectations, lineage.', '#concepts'),
    ],
    'mistakes': [
        M('Everything is critical', 'Caution.', 'No focus.', 'Score and keep it short.', 'None.'),
        M('One quality threshold for all', 'Simplicity.', 'Misses CDE errors.', 'Stricter CDE thresholds.', 'None.'),
        M('Formula without review', 'Objective.', 'Misses direct inputs.', 'Steward review with rationale.', 'None.'),
        M('Static CDE list', 'Done once.', 'Out of date.', 'Review with report changes.', 'None.')],
    'decision': {'intro': 'How much control does an element need?', 'rows': [
        ('Direct input to a regulatory report', 'CDE: owner, lineage, 99.5%+', 'Material.'),
        ('Used in internal KPIs', 'Standard controls, 95%', 'Important.'),
        ('Rarely used', 'Basic metadata only', 'Low impact.'),
        ('Borderline score', 'Steward decides with rationale', 'Judgement.')]},
    'assessment': {
        'quiz': [
            Z('Count', 'CDEs selected in the lab?', ['4', '12', '8', '1'], 'Score >= 10.'),
            Z('Top', 'Highest-scoring element?', ['exposure_amount', 'risk_rating', 'email', 'branch_code'], '21.4.'),
            Z('Fail', 'Which CDE fails?', ['risk_rating', 'exposure_amount', 'product_code', 'counterparty_id'], '99.06%.'),
            Z('Rep', 'Which report is at risk?', ['capital (RWA)', 'large exposures', 'liquidity coverage', 'board KPIs'], 'Uses risk_rating.'),
            Z('Loose', 'Reports at risk with one 95% threshold?', ['0', '1', '3', '5'], 'Nobody notices.'),
            Z('Bad', 'Invalid ratings in 5,000 records?', ['47', '5', '150', '0'], '0.94%.')],
        'assignment': '<p>For a report you know, list its data elements, score them, select CDEs with reasons, set thresholds, and write the inventory entry and sign-off process.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: scoring 3, selection rationale 2, thresholds and rules 3, process 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['CDEs: material impact.', 'Score, then review.', 'Short list.', 'Stricter thresholds.', 'Rate reports by weakest element.', 'Review when reports change.'],
        'terms': [('CDE', 'Critical data element.'), ('Materiality', 'Size of the impact of an error.'), ('Threshold', 'Minimum acceptable quality.'), ('CDE inventory', 'Record of CDEs and their controls.'), ('Sign-off', 'Owner approval before submission.')],
        'configs': [('REPORTS', 'cde.py', 'Reports and elements'), ('CDE_SCORE', 'cde.py', 'Selection cut-off'), ('THRESHOLD_CDE', 'cde.py', 'CDE quality threshold')],
        'practices': ['Record selection rationale.', 'Tag CDEs in the catalogue.', 'Quality at each hop.', 'Pre-submission sign-off.'],
        'talking': ['If everything is critical, nothing is.', 'A report is only as good as its weakest input.', 'The formula proposes; people decide.']},
    'references': [
        {'title': 'BCBS 239: principles for effective risk data aggregation and risk reporting', 'url': 'https://www.bis.org/publ/bcbs239.htm', 'version': '2013', 'note': 'Context for CDEs.'},
        {'title': 'Databricks: apply tags to Unity Catalog securable objects', 'url': 'https://docs.databricks.com/aws/en/database-objects/tags', 'version': 'current', 'note': 'Tagging CDEs.'},
        {'title': 'Databricks: manage data quality with pipeline expectations', 'url': 'https://docs.databricks.com/aws/en/ldp/expectations', 'version': 'current', 'note': 'Quality rules.'}],
}
