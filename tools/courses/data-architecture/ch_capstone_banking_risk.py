"""Chapter: Capstone 1, banking risk analytics and regulatory reporting (Module 20).

Original explanations, examples and diagrams. Tested code: tools/course_code/banking_risk (Python standard library).
Data and formulas are simplified teaching material, not a regulatory calculation.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'capstone-banking-risk',
    'title': 'Capstone 1: Banking Risk Analytics and Regulatory Reporting',
    'description': 'Design a credit-risk reporting platform: quality gates, ledger reconciliation, expected credit loss '
                   'and reproducible submissions.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only; design applies to any lakehouse or warehouse.',
    'lab_minutes': 45,
    'prerequisites': ['Capstone guide.', 'Data quality, modelling and governance modules.'],
    'objectives': [
        'Write the brief, requirements and architecture for a regulatory credit-risk reporting platform.',
        'Build quality gates that quarantine bad rows instead of dropping them silently.',
        'Reconcile the risk data to the general ledger and explain each break.',
        'Calculate a simplified expected credit loss by segment and stage.',
        'Reproduce a submitted report exactly after late corrections, using bitemporal storage.',
    ],
    'why': '<p>Regulatory reporting is where data architecture meets consequences. A bank must report credit risk figures that reconcile to its books, can be explained line by line, and can be reproduced months later when the regulator asks "how did you get this number?". Late corrections are normal; overwriting the data that a submission was based on is not acceptable.</p>'
           '<p>The lab builds the core of this capstone. A risk feed of 1,997 rows has three defects that the quality gate quarantines, and four SME loans are missing entirely. Reconciliation shows breaks of 462k in mortgages (the quarantined rows) and 1.09m in SME (the missing loans). Once fixed, all four segments reconcile and the expected credit loss is 24,712.2k. After submission, a late downgrade of a large corporate loan raises the restated figure by 609.9k, and the bitemporal store still reproduces the submitted 24,712.2k exactly.</p>',
    'roles': ['Data Architect', 'Lead Data Engineer', 'Risk Data Engineer', 'Head of Data'],
    'outcomes': ['A capstone submission with all eleven deliverables.', 'A working reconciliation and ECL pipeline.', 'A reproducibility design for submitted reports.'],
    'concepts': {
        'simple': ul(
            '<strong>Regulatory report</strong>: figures a bank must send to its supervisor on a fixed timetable, such as credit risk and capital.',
            '<strong>General ledger</strong>: the accounting books; risk figures must agree with them.',
            '<strong>Reconciliation</strong>: comparing two sources and explaining every difference beyond a tolerance.',
            '<strong>Expected credit loss (ECL)</strong>: the loss a bank expects on its loans, here probability of default × loss given default × exposure at default.',
            '<strong>Bitemporal data</strong>: each row records both the business date it describes and when the bank learned it, so old views can be rebuilt.'),
        'intermediate': '''
<p><strong>The brief.</strong> A mid-sized bank produces its quarterly credit-risk report from spreadsheets. Figures take 15 working days, do not always agree with the ledger, and cannot be reproduced after corrections. Build a platform that produces the report in three days, reconciles to the ledger within 0.1% per segment, and reproduces any past submission exactly.</p>
<p><strong>Quality gates.</strong> Duplicates, missing ratings and negative balances go to quarantine with reasons, not into the bin. Quarantined rows are corrected at source and reloaded; the report waits for reconciliation, not for perfection.</p>
<p><strong>Reconciliation explains breaks.</strong> The mortgage break was the two quarantined rows; the SME break was four loans missing from the feed. A reconciliation that says only "break" is half done; it must point to the rows.</p>''',
        'advanced': '''
<p><strong>Staging.</strong> Loans are stage 1 when performing, stage 2 after a significant increase in credit risk (here a downgrade of two notches or more since origination), and stage 3 when credit-impaired (rating 7 or 8). Stage 2 uses a lifetime horizon; stage 3 assumes default. The lab's rules are simplified; a real bank's are set by its accounting policy and models.</p>
<p><strong>Reproducibility.</strong> Each version of a row carries <code>as_of</code> (the reporting date it describes) and <code>recorded_at</code> (when it was loaded). The submitted report is "as of 31 December, as known on 10 January". The late downgrade, recorded on 20 January, changes the restated figure but not that view.</p>
<p><strong>Lineage.</strong> Every report cell links to the query, code version and snapshot that produced it. Regulators ask for this; so do auditors.</p>''',
        'architect': '''
<p><strong>Architecture.</strong> Source extracts land unchanged in a raw zone; a validated zone applies schemas and quality gates with quarantine; a conformed zone holds bitemporal exposure history; a reporting zone holds ECL and regulatory templates. Reconciliation runs between conformed and ledger before any report is released.</p>
<p><strong>Controls.</strong> Maker-checker sign-off on adjustments, segregation of duties between those who load data and those who approve reports, access logged, and immutable storage of submitted snapshots.</p>
<p><strong>Key decisions for the ADRs.</strong> Bitemporal tables versus snapshot copies; reconciliation tolerance and who can approve a break; where ECL models run and how their versions are recorded.</p>''',
    },
    'diagrams': [
        {'id': 'flow', 'title': 'Risk reporting flow',
         'caption': 'Quality gates and reconciliation stand between raw data and the report.',
         'svg': '''<svg viewBox="0 0 660 150" role="img" aria-labelledby="br-t br-d" class="dg">
<title id="br-t">Risk reporting architecture</title>
<desc id="br-d">Source extracts land in raw, pass quality gates with quarantine into validated, are stored as bitemporal history, reconciled to the general ledger, then used for ECL and the regulatory report. Quarantined rows go back to source owners.</desc>
<rect class="dg-box" x="10" y="20" width="100" height="50"/><text class="dg-txt" x="20" y="50">raw</text>
<rect class="dg-box" x="130" y="20" width="110" height="50"/><text class="dg-txt" x="140" y="50">quality gate</text>
<rect class="dg-box" x="260" y="20" width="110" height="50"/><text class="dg-txt" x="270" y="50">bitemporal</text>
<rect class="dg-acc" x="390" y="20" width="110" height="50"/><text class="dg-txt" x="400" y="50">reconcile</text>
<rect class="dg-box" x="520" y="20" width="130" height="50"/><text class="dg-txt" x="530" y="50">ECL, report</text>
<rect class="dg-box" x="130" y="95" width="110" height="40"/><text class="dg-mut" x="140" y="120">quarantine</text>
<rect class="dg-box" x="390" y="95" width="110" height="40"/><text class="dg-mut" x="400" y="120">ledger</text>
<line class="dg-line" x1="110" y1="45" x2="130" y2="45"/><line class="dg-line" x1="240" y1="45" x2="260" y2="45"/><line class="dg-line" x1="370" y1="45" x2="390" y2="45"/><line class="dg-line" x1="500" y1="45" x2="520" y2="45"/>
<line class="dg-line" x1="185" y1="70" x2="185" y2="95"/><line class="dg-line" x1="445" y1="95" x2="445" y2="70"/></svg>'''},
        {'id': 'bitemporal', 'title': 'Submitted versus restated',
         'caption': 'Two views of 31 December, from the lab.',
         'svg': '''<svg viewBox="0 0 660 120" role="img" aria-labelledby="bt-t bt-d" class="dg">
<title id="bt-t">Bitemporal views</title>
<desc id="bt-d">Data recorded on 5 January gives the submitted figure of 24,712.2 thousand on 10 January. A downgrade recorded on 20 January gives a restated figure of 25,322.1 thousand. Asking as known on 10 January still returns 24,712.2 thousand.</desc>
<line class="dg-line" x1="20" y1="60" x2="640" y2="60"/>
<rect class="dg-box" x="40" y="20" width="160" height="30"/><text class="dg-mut" x="50" y="40">5 Jan: load</text>
<rect class="dg-acc" x="230" y="20" width="180" height="30"/><text class="dg-txt" x="240" y="40">10 Jan: 24,712.2k</text>
<rect class="dg-box" x="440" y="20" width="190" height="30"/><text class="dg-mut" x="450" y="40">20 Jan: downgrade</text>
<text class="dg-txt" x="40" y="95">as known 10 Jan: 24,712.2k   |   as known 31 Jan: 25,322.1k (+609.9k)</text></svg>'''},
    ],
    'lab': {
        'goal': 'Quarantine bad rows, reconcile to the ledger, calculate ECL by segment and stage, and reproduce a submitted report after a late correction.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>riskreport.py</code> generates 2,000 fictional loans and a ledger, injects four defects into the risk feed, and provides quality checks, reconciliation, staging, a simplified ECL and a bitemporal store.</p>',
        'steps': [
            '<strong>Run</strong> <code>python risk_lab.py</code> and explain each reconciliation break.',
            '<strong>Change</strong> the tolerance to 0.5%. Which breaks would now pass unnoticed?',
            '<strong>Add</strong> a check that each loan\'s limit is not below its balance.',
            '<strong>Record</strong> a second correction and show three views: submitted, after the first and after the second.',
        ],
        'code': [
            tested('riskreport.py: quality, reconciliation, ECL, bitemporal', 'banking_risk/riskreport.py'),
            tested('risk_lab.py', 'banking_risk/risk_lab.py', 'banking_risk/risk_lab'),
            tested('test_riskreport.py', 'banking_risk/test_riskreport.py'),
            snippet('Bitemporal table in SQL (untested)', '''CREATE TABLE exposure_history (
  loan_id      STRING,
  as_of        DATE,       -- reporting date the row describes
  recorded_at  TIMESTAMP,  -- when the bank learned it
  segment STRING, balance DECIMAL(18,2), rating INT, rating_orig INT
);
-- reproduce the submitted view
SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY loan_id ORDER BY recorded_at DESC) AS rn
  FROM exposure_history
  WHERE as_of = DATE '2026-12-31' AND recorded_at <= TIMESTAMP '2027-01-10 23:59:59'
) WHERE rn = 1;''', 'sql', 'untested'),
        ],
        'verify': ul('Three rows quarantined; 1,994 clean.', 'Breaks: mortgage −462,219.84, SME −1,085,079.09.', 'After fixes: 2,000 rows, no breaks; ECL 24,712.2k.', 'Restated 25,322.1k (+609.9k); as known on 10 January: 24,712.2k, matches.'),
        'extend': ul('Add lineage: write the code version and snapshot id next to each report cell.', 'Add a maker-checker approval step for adjustments.'),
    },
    'scenarios': [
        {'id': 'sc-break', 'title': 'The reconciliation break on report day', 'industry': 'Banking', 'kind': 'Reconciliation', 'context': 'Quarter-end risk report due in two days.', 'architecture': 'Risk feed to report.', 'volume': '2,000 loans in the lab; millions in a real bank.',
         'problem': 'SME balances 1.09m below the ledger.', 'symptoms': ul('BREAK on SME.', 'Mortgage break too.'), 'impact': 'Report cannot be signed.',
         'investigation': ol('List quarantined rows.', 'Anti-join ledger loan list with feed.'), 'root_cause': 'Four loans missing from the extract; two rows quarantined.', 'mitigation': 'Hold the report.',
         'solution': 'Reload the missing loans and corrected rows; all segments reconcile.',
         'steps': ol('Quarantine report.', 'Anti-join.', 'Reload.', 'Re-reconcile.'),
         'code': snippet('Find missing loans (untested)', '''SELECT l.loan_id, l.segment, l.balance
FROM ledger_loans l
LEFT JOIN risk_feed r ON r.loan_id = l.loan_id
WHERE r.loan_id IS NULL;''', 'sql', 'untested'),
         'alternatives': ul('Plug the difference with an adjustment.'), 'tradeoffs': 'Time before deadline.', 'validation': 'No breaks.', 'monitoring': 'Daily reconciliation.',
         'interview': '"A break is not done until it points to rows."'},
        {'id': 'sc-late', 'title': 'The late downgrade', 'industry': 'Banking', 'kind': 'Reproducibility', 'context': 'A large corporate loan was downgraded after submission.', 'architecture': 'Bitemporal history.', 'volume': '+609.9k ECL.',
         'problem': 'The regulator later asks how the submitted figure was produced.', 'symptoms': ul('Current data gives a different total.'), 'impact': 'Audit finding risk.',
         'investigation': ol('Query as known on submission date.'), 'root_cause': 'Corrections are normal.', 'mitigation': 'Bitemporal storage.',
         'solution': 'Reproduce 24,712.2k from the 10 January view and explain the 609.9k restatement separately.',
         'steps': ol('Snapshot query.', 'Compare.', 'Explain.'),
         'code': snippet('Restatement note (untested)', '''Submitted 10 Jan: 24,712.2k (reproducible: as_of 2026-12-31, known_at 2027-01-10).
Restated 31 Jan: 25,322.1k.
Difference +609.9k: loan L01869 downgraded 3 -> 6, recorded 2027-01-20.''', 'text', 'untested'),
         'alternatives': ul('Keep copies of every submission.'), 'tradeoffs': 'Storage of versions.', 'validation': 'Reproduced figure matches.', 'monitoring': 'Restatement log.',
         'interview': '"Never overwrite the data a submission was based on."'},
        {'id': 'sc-quarantine', 'title': 'Silent drops in the old process', 'industry': 'Banking', 'kind': 'Data quality', 'context': 'The spreadsheet process deleted bad rows.', 'architecture': 'Legacy.', 'volume': 'Unknown.',
         'problem': 'Nobody knew how many loans were missing.', 'symptoms': ul('Unexplained differences.'), 'impact': 'Understated risk.',
         'investigation': ol('Compare counts with ledger.'), 'root_cause': 'Filters without records.', 'mitigation': 'Quarantine with reasons.',
         'solution': 'Quarantine rows with reasons, send them to source owners, reload when corrected.',
         'steps': ol('Quarantine.', 'Notify.', 'Reload.'),
         'code': snippet('Quarantine table (untested)', '''CREATE TABLE quarantine (
  loan_id STRING, reasons ARRAY<STRING>, loaded_at TIMESTAMP, source_file STRING, resolved BOOLEAN
);''', 'sql', 'untested'),
         'alternatives': ul('Fix in the pipeline.'), 'tradeoffs': 'Process ownership.', 'validation': 'Quarantine count trends to zero.', 'monitoring': 'Daily quarantine report.',
         'interview': '"Bad rows are quarantined with reasons, never silently dropped."'},
    ],
    'questions': [
        Q(1, 'E', 'recon', 'Conceptual', 'Why must risk data reconcile to the general ledger?', 'Consistency.', 'Risk figures must agree with the books; differences indicate missing or wrong data.', 'Foundations.', 'It need not.', 'Trusting one source.', 'Reconcile.'),
        Q(2, 'E', 'ecl', 'Conceptual', 'What is expected credit loss in its simplest form?', 'Three parts.', 'PD × LGD × EAD.', 'Risk.', 'Balance only.', 'Ignoring LGD.', 'Formula.'),
        Q(3, 'E', 'quarantine', 'Multiple choice', 'A row has a missing rating. What should the pipeline do?', 'Quarantine.', 'Quarantine with a reason and send it back to the source owner.', 'Quality.', 'Drop it.', 'Silent drops.', 'Quarantine.', '#lab',
          options=['Quarantine with a reason', 'Drop it silently', 'Default the rating to 1', 'Fail the whole load'], answer=0),
        Q(4, 'E', 'bitemporal', 'Conceptual', 'What are the two dates in a bitemporal table?', 'Two times.', 'The business date the row describes and when it was recorded.', 'History.', 'Created and updated.', 'One date.', 'Two dates.'),
        Q(5, 'I', 'breaks', 'Scenario', 'Explain the two breaks in the lab.', 'Rows.', 'Mortgage: two quarantined rows; SME: four loans missing from the feed.', 'Reconciliation.', 'Rounding.', 'Unexplained breaks.', 'Rows.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Reconcile risk balances to the ledger per segment.', 'Group and compare.', "def reconcile(rows, ledger, tol=0.001):\n    out = {}\n    for s in ledger:\n        risk = round(sum(r['balance'] for r in rows if r['segment'] == s), 2)\n        diff = round(risk - ledger[s], 2)\n        out[s] = (risk, ledger[s], diff, abs(diff) <= tol * ledger[s])\n    return out", 'Reconciliation.', 'Totals only.', 'No tolerance.', 'Function.', '#lab',
          output='   total ECL 24,712.2k'),
        Q(7, 'I', 'stage', 'Conceptual', 'How are stages assigned in the lab?', 'Rules.', 'Stage 3 if rating 7 or 8; stage 2 if downgraded two notches since origination; otherwise stage 1.', 'Risk.', 'By balance.', 'Ignoring origination.', 'Rules.'),
        Q(8, 'I', 'reproduce', 'Scenario', 'The regulator asks how the submitted figure was produced. Respond.', 'Snapshot.', 'Rebuild the as-known-at-submission view, show it matches, explain restatements separately.', 'Reproducibility.', 'Recompute today.', 'Overwriting.', 'Snapshot.', '#lab'),
        Q(9, 'A', 'tolerance', 'Scenario', 'Should the tolerance be 0.1% or 0.5%?', 'Materiality.', 'Set with finance and risk by materiality; 0.5% would hide the mortgage break; approvals for breaks within tolerance.', 'Controls.', 'Zero tolerance.', 'Arbitrary tolerance.', 'Agree.', '#lab'),
        Q(10, 'A', 'controls', 'Configuration', 'Which controls does a regulatory reporting platform need?', 'Controls.', 'Maker-checker on adjustments, segregation of duties, access logs, immutable submissions, lineage.', 'Governance.', 'None.', 'Single person signs.', 'Controls.', '#concepts'),
        Q(11, 'A', 'lineage', 'Scenario', 'How do you link a report cell to its source?', 'Lineage.', 'Store query, code version and snapshot id with each cell; catalog lineage from source to report.', 'Audit.', 'Documentation only.', 'Manual lineage.', 'Lineage.', '#concepts'),
        Q(12, 'A', 'adr', 'Architecture design', 'Write the decision: bitemporal tables or snapshot copies.', 'ADR.', 'Bitemporal: one history, reproducible views, more complex queries. Snapshots: simple, storage-heavy, no partial corrections. Choose bitemporal with immutable submission snapshots for audit.', 'Decisions.', 'Overwrite.', 'No reproducibility.', 'ADR.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the full platform from brief to report.', 'End to end.', 'Raw, validated with quarantine, bitemporal conformed, reconciliation, ECL, templates, controls, lineage, monitoring; three-day close.', 'Synthesis.', 'Spreadsheets.', 'No reconciliation.', 'Design.', '#concepts'),
        Q(14, 'X', 'cost', 'Architecture design', 'Estimate the platform cost and the benefit.', 'Ranges.', 'Ranges for build and run; benefits from 15 to 3 days of close, fewer findings, analyst hours.', 'TCO.', 'Single number.', 'Ignoring risk.', 'Range.', '#scenarios'),
        Q(15, 'X', 'present', 'Open-ended', 'Present the capstone to the CRO in ten minutes.', 'Executive.', 'Answer first: three-day close, reconciled, reproducible; evidence from the lab; ask for decisions on tolerance and ownership.', 'Communication.', 'Technology tour.', 'No ask.', 'Pitch.', '#concepts'),
    ],
    'mistakes': [
        M('Silently dropping bad rows', 'Clean output.', 'Understated risk.', 'Quarantine with reasons.', 'None.'),
        M('Plugging breaks with adjustments', 'Meets deadline.', 'Hidden errors.', 'Explain to rows.', 'Approved, documented.'),
        M('Overwriting history', 'Simple tables.', 'Cannot reproduce.', 'Bitemporal storage.', 'None.'),
        M('Report without reconciliation', 'Faster.', 'Wrong figures.', 'Reconcile first.', 'None.'),
        M('No lineage', 'Effort.', 'Audit pain.', 'Record code and snapshot.', 'None.'),
        M('One person loads and approves', 'Small team.', 'Control failure.', 'Segregation of duties.', 'None.')],
    'decision': {'intro': 'Key design choices for the capstone.', 'rows': [
        ('History', 'Bitemporal tables plus immutable submission snapshots', 'Reproducibility.'),
        ('Bad rows', 'Quarantine with reasons', 'Nothing lost.'),
        ('Tolerance', '0.1% per segment, agreed with finance', 'Materiality.'),
        ('Adjustments', 'Maker-checker with reasons', 'Control.')]},
    'assessment': {
        'quiz': [
            Z('Quarantine', 'How many rows were quarantined?', ['3', '4', '0', '7'], 'Defects.'),
            Z('Break', 'Which segment had the 1.09m break?', ['SME', 'Mortgage', 'Card', 'Corporate'], 'Missing loans.'),
            Z('ECL', 'Total ECL after fixes?', ['24,712.2k', '25,322.1k', '609.9k', '19,000k'], 'Report.'),
            Z('Restated', 'Restatement amount?', ['+609.9k', '+1,085k', '0', '+462k'], 'Downgrade.'),
            Z('Stage', 'Stage 3 starts at rating?', ['7', '5', '8', '6'], 'Impaired.'),
            Z('Reproduce', 'Which view reproduces the submission?', ['As known on 10 January', 'Latest', 'As of 31 January', 'Original load only'], 'Bitemporal.')],
        'assignment': '<p>Submit the full capstone with the eleven deliverables. Use the lab as your pipeline core; add the architecture diagram, three ADRs (history, tolerance, adjustments), a security design for customer data, a cost range, a runbook for report day and a ten-minute CRO presentation.</p>',
        'scoring': '<p>Use the capstone rubric (weights to 100, five gates). Quiz: 4 of 6 to pass.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Quarantine, never drop.', 'Reconcile to rows.', 'ECL = PD × LGD × EAD (simplified).', 'Stage by deterioration.', 'Bitemporal for reproducibility.', 'Controls and lineage.'],
        'terms': [('ECL', 'Expected credit loss.'), ('EAD', 'Exposure at default.'), ('LGD', 'Loss given default.'), ('Bitemporal', 'Business and recorded time.'), ('Maker-checker', 'Two-person control.')],
        'configs': [('RECON_TOLERANCE', 'riskreport.py', '0.1%'), ('PD_BY_RATING', 'riskreport.py', 'Probabilities'), ('LGD_BASE', 'riskreport.py', 'By segment'), ('Bitemporal.snapshot', 'riskreport.py', 'Reproduce views')],
        'practices': ['Reconcile daily, not only at quarter end.', 'Log every restatement.', 'Keep submissions immutable.', 'Record code versions.'],
        'talking': ['Never overwrite what a submission used.', 'A break points to rows.', 'Quarantine with reasons.']},
    'references': [
        {'title': 'BCBS 239: Principles for effective risk data aggregation and risk reporting', 'url': 'https://www.bis.org/publ/bcbs239.htm', 'version': '2013', 'note': 'Risk data principles.'},
        {'title': 'IFRS 9 Financial Instruments', 'url': 'https://www.ifrs.org/issued-standards/list-of-standards/ifrs-9-financial-instruments/', 'version': 'current', 'note': 'Expected credit loss staging.'},
        {'title': 'Martin Fowler: Bitemporal History', 'url': 'https://martinfowler.com/articles/bitemporal-history.html', 'version': '2021', 'note': 'Two time dimensions.'},
        {'title': 'Delta Lake: time travel', 'url': 'https://docs.delta.io/latest/delta-batch.html#query-an-older-snapshot-of-a-table-time-travel', 'version': 'current', 'note': 'Snapshot queries.'}],
}
