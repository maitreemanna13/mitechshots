"""Chapter: Source-to-target reconciliation (Module 14).

Original explanations, examples and diagrams. Tested code: tools/course_code/s2t_recon (Python standard library).
All data is generated. Larkspur Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'reconciliation-patterns',
    'title': 'Source-to-Target Reconciliation: Find Where the Difference Enters, Then Why',
    'description': 'Reconcile counts and totals at every hop, compare keys to classify breaks, set tolerances, '
                   'and let timing breaks clear while real breaks age.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library, decimal). Data generated with a fixed seed.',
    'lab_minutes': 40,
    'prerequisites': ['Audit tables and reconciliation frameworks (Module 8).', 'Data quality dimensions and profiling (this module).'],
    'objectives': [
        'Reconcile counts and control totals at every hop of a pipeline.',
        'Localise a difference to the hop that introduced it.',
        'Compare keys to classify breaks: missing, extra, value and timing.',
        'Set tolerances for rounding without hiding real breaks.',
        'Age breaks across days and give each an owner.',
    ],
    'why': '<p>Larkspur Bank\'s daily report is 12,000 GBP below the source system, and every job succeeded. A single source-to-report comparison says "wrong" but not where or why. Reconciliation at each hop, followed by a key-level comparison, answers both.</p>'
           '<p>The lab follows 6,000 transactions through four hops. The extract is short by 53 rows booked after the 23:50 cut-off, landing loses 261 rows when the 14:00 file never arrives, and silver drops 15 refunds through a faulty cleaning rule. Silver\'s total goes <em>up</em> even though it lost rows, because the dropped refunds were negative. Rounding each conversion to pence moves the total by 0.09 GBP, which is within tolerance. On day 2 the 53 timing breaks clear by themselves. The other 276 stay open until someone acts.</p>',
    'roles': ['Data Engineer', 'Reconciliation Analyst', 'Data Architect', 'Finance Controller'],
    'outcomes': ['A hop-by-hop reconciliation design.', 'A break taxonomy with owners.', 'A tolerance policy.'],
    'concepts': {
        'simple': ul(
            '<strong>Source-to-target reconciliation</strong> proves that what arrived matches what was sent.',
            '<strong>Control totals</strong>: counts and sums (by currency, by day) compared between two points.',
            '<strong>Key-level comparison</strong>: which exact records are missing, extra or different.',
            '<strong>A break</strong> is a difference that has to be explained; some clear by themselves, others need action.'),
        'intermediate': '''
<p><strong>Every hop, not just the ends.</strong> Comparing only source and report tells you the size of the problem. Comparing each hop with the one before tells you where it entered: extract (53 rows, all after the cut-off), landing (261, one hourly file) and silver (15, refunds). The fix is different for each one, and so is the owner.</p>
<p><strong>Counts and sums together.</strong> Counts alone hide value errors. Sums alone can hide offsetting errors, and they can move the "wrong" way: silver lost rows but its total rose, because the dropped rows were refunds. Reconcile both, grouped by currency so that conversion does not mask differences.</p>
<p><strong>Key-level comparison.</strong> An anti-join of source keys against target keys lists missing records, and the reverse lists extras. A join with a tolerance on amounts finds value breaks. That turns a total difference into a work list.</p>''',
        'advanced': '''
<p><strong>Classify breaks.</strong> <em>Timing</em>: booked after the cut-off and expected in the next extract, so it should clear. <em>Missing</em>: lost in transit (a file that never landed). <em>Filtered</em>: removed by a rule, which may or may not be intended. <em>Value</em>: present with a different amount beyond tolerance. <em>Extra</em>: in the target but not the source (duplicates, test data). The class decides the owner and the expected action.</p>
<p><strong>Tolerances.</strong> Converting and rounding each row to pence changes the total by 0.09 GBP across 5,671 rows. Set tolerances per transaction for rounding (0.01) and per total as a function of row count, and never use a tolerance large enough to absorb a missing file. A tolerance is a statement about expected error, not a way to make the report green.</p>
<p><strong>Ageing.</strong> Run the key-level comparison every day against all open breaks. Timing breaks should clear the next day; if they don't, they become missing breaks. The lab clears 53 on day 2 and leaves 276 open. Age open breaks and escalate them by value and age.</p>''',
        'architect': '''
<p><strong>Design for reconciliation.</strong> Producers send a manifest per batch (file list, row counts, control totals by currency). Each hop records its own counts and totals into an audit table keyed by batch and hop (Module 8). Reconciliation is then a query, not a project.</p>
<p><strong>Independent sources.</strong> Reconcile against something the pipeline did not produce: the source system\'s own totals, the general ledger, or the payment scheme\'s settlement file. Reconciling a table with a copy of itself proves nothing.</p>
<p><strong>Gate the report.</strong> For regulatory outputs, publish only when breaks are explained: timing breaks within expected volume, no unexplained missing or value breaks above threshold. Show the open breaks next to the figure so readers know what is not yet included.</p>''',
    },
    'diagrams': [
        {'id': 'hops', 'title': 'Where the 12,000 GBP went',
         'caption': 'From the lab: each hop loses rows for a different reason, owned by a different team.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="hp-t hp-d" class="dg">
<title id="hp-t">Hop reconciliation</title>
<desc id="hp-d">Source 6,000 rows; extract minus 53 rows booked after cut-off (timing); landing minus 261 rows from the missing 14:00 file; silver minus 15 refunds dropped by a cleaning rule; report adds 0.09 GBP rounding.</desc>
<rect class="dg-box" x="10" y="60" width="100" height="45"/><text class="dg-txt" x="20" y="87">source</text>
<rect class="dg-box" x="140" y="60" width="100" height="45"/><text class="dg-txt" x="150" y="87">extract</text>
<rect class="dg-warn" x="270" y="60" width="100" height="45"/><text class="dg-txt" x="280" y="87">landing</text>
<rect class="dg-warn" x="400" y="60" width="100" height="45"/><text class="dg-txt" x="410" y="87">silver</text>
<rect class="dg-box" x="530" y="60" width="100" height="45"/><text class="dg-txt" x="540" y="87">report</text>
<line class="dg-line" x1="110" y1="82" x2="140" y2="82"/><line class="dg-line" x1="240" y1="82" x2="270" y2="82"/><line class="dg-line" x1="370" y1="82" x2="400" y2="82"/><line class="dg-line" x1="500" y1="82" x2="530" y2="82"/>
<g class="dg-mut"><text x="140" y="130">-53 timing</text><text x="140" y="148">clears day 2</text><text x="270" y="130">-261 lost file</text><text x="270" y="148">14:00 hour</text>
<text x="400" y="130">-15 refunds</text><text x="400" y="148">total goes up</text><text x="530" y="130">+0.09 rounding</text><text x="530" y="148">within tolerance</text></g></svg>'''},
        {'id': 'classes', 'title': 'Break classes and actions',
         'caption': 'Each class has an expected behaviour and an owner.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="bc-t bc-d" class="dg">
<title id="bc-t">Break classes</title>
<desc id="bc-d">Timing breaks clear next day automatically; missing breaks need a re-send by the source or platform; filtered breaks need a rule owner decision; value breaks need investigation; extras need de-duplication.</desc>
<g class="dg-txt"><text x="20" y="30">class</text><text x="200" y="30">expected</text><text x="420" y="30">owner</text></g>
<g class="dg-mut"><text x="20" y="60">timing (53)</text><text x="200" y="60">clears next day</text><text x="420" y="60">none unless it ages</text>
<text x="20" y="90">missing (261)</text><text x="200" y="90">re-send or re-land</text><text x="420" y="90">platform team</text>
<text x="20" y="120">filtered (15)</text><text x="200" y="120">decide: intended?</text><text x="420" y="120">rule owner</text>
<text x="20" y="150">value, extra</text><text x="200" y="150">investigate</text><text x="420" y="150">data owner</text></g>
<line class="dg-line" x1="20" y1="40" x2="620" y2="40"/></svg>'''},
    ],
    'lab': {
        'goal': 'Reconcile 6,000 transactions at every hop, classify breaks, and watch timing breaks clear on day 2.',
        'setup': '<p>Python 3.10 or later; standard library only (decimal for money).</p>',
        'steps': [
            '<strong>Run</strong> <code>python recon_lab.py</code>. Which hop would you fix first, and who owns it?',
            '<strong>Explain</strong> why silver\'s total is higher than landing\'s.',
            '<strong>Set</strong> <code>LOST_HOUR</code> to 23. How does the classification change, and why is that dangerous?',
            '<strong>Change</strong> the report to round the converted total instead of each row. What happens to the rounding difference?',
            '<strong>Add</strong> a manifest from the source (rows and totals per hourly file) and reconcile landing against it.',
        ],
        'code': [
            tested('recon.py: hops, totals, breaks', 's2t_recon/recon.py'),
            tested('recon_lab.py', 's2t_recon/recon_lab.py', 's2t_recon/recon_lab'),
            tested('test_recon.py', 's2t_recon/test_recon.py'),
        ],
        'verify': ul('Lost at extract 53, landing 261, silver 15.', 'Report total 12,000.45 GBP below source; rounding 0.0876 GBP.', 'Day 2: 53 cleared, 276 still open.'),
        'extend': ul('Write the hop reconciliation as SQL over an audit table.', 'Reconcile against a general-ledger total instead of the source extract.'),
    },
    'scenarios': [
        {'id': 'sc-file', 'title': 'The 14:00 file', 'industry': 'Banking', 'kind': 'Missing data', 'context': 'Hourly SFTP files from the card processor.', 'architecture': 'Landing zone to lakehouse.', 'volume': '261 transactions.',
         'problem': 'Report 10,000 GBP short.', 'symptoms': ul('All jobs succeeded.', 'Landing count below extract.'), 'impact': 'Regulatory total understated.',
         'investigation': ol('Hop reconciliation.', 'Grouped missing keys by hour.'), 'root_cause': 'Transfer failed silently.', 'mitigation': 'File re-sent.',
         'solution': 'Manifest per batch; landing reconciles against it before downstream jobs start.',
         'steps': ol('Request manifest.', 'Check files and totals.', 'Block on gaps.'), 'code': snippet('Group', '''SELECT hour(booked) AS h, COUNT(*) FROM missing_keys GROUP BY h''', 'sql'),
         'alternatives': ul('Sequence numbers in file names.'), 'tradeoffs': 'Producer change.', 'validation': 'Manifest match.', 'monitoring': 'Missing files.',
         'interview': '"Reconcile every hop to find where, then keys to find why."'},
        {'id': 'sc-refund', 'title': 'The total that went up', 'industry': 'Banking', 'kind': 'Filtering', 'context': 'A rule to drop test payments.', 'architecture': 'Silver cleaning.', 'volume': '15 refunds a day.',
         'problem': 'Refunds disappeared.', 'symptoms': ul('Count down, total up.'), 'impact': 'Overstated net payments.',
         'investigation': ol('Key-level comparison.'), 'root_cause': 'Over-broad filter.', 'mitigation': 'Rule narrowed.',
         'solution': 'Log filtered rows with the rule that removed them; reconcile them as a separate class.',
         'steps': ol('Log rule hits.', 'Review.', 'Fix rule.'), 'code': snippet('Rule', '''-- wrong: type = 'REFUND' AND channel IS NULL
-- right: is_test_payment = true''', 'sql'),
         'alternatives': ul('Quarantine instead of drop.'), 'tradeoffs': 'More rows to review.', 'validation': 'Filtered class empty or expected.', 'monitoring': 'Rows filtered per rule.',
         'interview': '"Sums can move the wrong way; reconcile counts and totals."'},
        {'id': 'sc-tolerance', 'title': 'The tolerance that hid a file', 'industry': 'Banking', 'kind': 'Tolerance', 'context': 'Total tolerance set at 5%.', 'architecture': 'Report gate.', 'volume': '4% missing.',
         'problem': 'Missing file passed the gate.', 'symptoms': ul('Gate always green.'), 'impact': 'Understated report for weeks.',
         'investigation': ol('Reviewed tolerance basis.'), 'root_cause': 'Tolerance set to stop alerts.', 'mitigation': 'Reset.',
         'solution': 'Tolerances from expected error: 0.01 per row for rounding, and zero for missing keys.',
         'steps': ol('Derive tolerance.', 'Separate classes.', 'Review quarterly.'), 'code': snippet('Rule', '''abs(diff) <= 0.01 * rows   and   missing_keys == 0''', 'text'),
         'alternatives': ul('Relative tolerance per currency.'), 'tradeoffs': 'More alerts.', 'validation': 'Inject a missing file.', 'monitoring': 'Gate results.',
         'interview': '"A tolerance states expected error; it is not a mute button."'},
    ],
    'questions': [
        Q(1, 'E', 'what', 'Conceptual', 'What does source-to-target reconciliation prove?', 'Match.', 'That what arrived at the target matches what the source sent, in records and values.', 'Foundations.', 'Quality rules.', 'Comparing a table with its own copy.', 'Arrived equals sent.'),
        Q(2, 'E', 'hops', 'Multiple choice', 'Why reconcile at every hop?', 'Location.', 'To find which hop introduced a difference, and so who must fix it.', 'Design.', 'Speed.', 'Only checking the ends.', 'Localise.', '#concepts',
          options=['To find which hop introduced a difference', 'To make jobs run faster', 'To avoid key-level checks', 'To reduce storage'], answer=0),
        Q(3, 'E', 'timing', 'Conceptual', 'What is a timing break?', 'Cut-off.', 'A record booked after the cut-off that is expected in the next extract; it should clear by itself.', 'Classes.', 'Late file.', 'Treating timing as missing.', 'Expected to clear.'),
        Q(4, 'E', 'both', 'Conceptual', 'Why reconcile both counts and sums?', 'Complement.', 'Counts miss value errors; sums can hide offsetting errors or move the wrong way.', 'Design.', 'Hashes.', 'One measure only.', 'Each misses what the other sees.'),
        Q(5, 'I', 'up', 'Scenario', 'Silver has fewer rows than landing but a higher total. How?', 'Signs.', 'The dropped rows were refunds (negative amounts), so removing them raises the total.', 'Analysis.', 'Duplicates.', 'Assuming totals fall with rows.', 'Refunds dropped.', '#lab'),
        Q(6, 'I', 'tolerance', 'Scenario', 'Rounding moves the total by 0.09 GBP over 5,671 rows. What tolerance do you set?', 'Expected error.', 'Up to 0.01 per row (about 57 GBP at most here) for value differences, and zero for missing keys; never a percentage that could hide a missing file.', 'Policy.', 'Percentage of total.', 'Tolerance as mute button.', 'Per-row rounding only.', '#lab'),
        Q(7, 'I', 'ageing', 'Scenario', 'A timing break is still open on day 3. What is it now?', 'Reclassify.', 'A missing break: it should have cleared. Escalate to the owner with its value and age.', 'Operations.', 'Wait longer.', 'Leaving timing breaks forever.', 'Missing.', '#concepts'),
        Q(8, 'I', 'sql', 'SQL', 'Write an anti-join listing source transactions missing from the report.', 'Anti-join.', "SELECT s.txn_id, s.booked, s.amount, s.currency\nFROM source s\nLEFT JOIN report r ON r.txn_id = s.txn_id\nWHERE r.txn_id IS NULL;", 'Keys.', 'NOT EXISTS.', 'Comparing totals only.', 'Left join, null target.', '#lab',
          output='329 rows: 261 from the 14:00 hour, 53 after 23:50, 15 refunds'),
        Q(9, 'A', 'manifest', 'Scenario', 'How would a manifest have caught the lost 14:00 file at once?', 'Producer totals.', 'The manifest lists every file with rows and totals; landing reconciles against it and blocks downstream jobs when a file is missing.', 'Design.', 'Sequence numbers.', 'Inferring completeness.', 'Reconcile against manifest.', '#concepts'),
        Q(10, 'A', 'independent', 'Scenario', 'Why reconcile against the general ledger rather than the extract?', 'Independence.', 'The extract is produced by the same process; the ledger is independent and catches extraction faults such as the cut-off.', 'Assurance.', 'Source totals.', 'Self-reconciliation.', 'Independent source.', '#concepts'),
        Q(11, 'A', 'coding', 'Coding', 'Write a function that classifies a missing transaction as timing, lost file or missing.', 'Rules.', "def classify(r, cutoff_min, lost_hour):\n    m = r['booked'].hour * 60 + r['booked'].minute\n    if m >= cutoff_min:\n        return 'timing'\n    if r['booked'].hour == lost_hour:\n        return 'lost file'\n    return 'missing'", 'Breaks.', 'Lookup table.', 'One class for all.', 'Ordered rules.', '#lab',
          output="classify(row booked 23:55, 1430, 14) -> 'timing'"),
        Q(12, 'A', 'gate', 'Scenario', 'When should the regulatory report publish?', 'Explained.', 'When timing breaks are within expected volume and no unexplained missing, filtered or value breaks exceed thresholds; show open breaks beside the figure.', 'Control.', 'Always on time.', 'Publishing with unexplained breaks.', 'Breaks explained.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Larkspur Bank\'s reconciliation architecture.', 'Components.', 'Producer manifests; audit table of counts and totals per batch and hop; key-level comparison daily; break classes with owners; ageing and escalation; independent comparison with the general ledger; report gate; open breaks shown with the figure.', 'Synthesis.', 'End-to-end only.', 'Manual spreadsheets.', 'Every hop, every day.', '#concepts'),
        Q(14, 'X', 'scale', 'Open-ended', 'Key-level comparison of 500 million rows a day is expensive. Options?', 'Scale.', 'Reconcile totals per partition first and compare keys only where totals differ; hash rows per partition; compare by bucket; keep comparisons incremental.', 'Performance.', 'Sampling.', 'Full joins every day.', 'Drill down from totals.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools support reconciliation on Databricks and AWS?', 'Stack.', 'Delta audit tables and SQL anti-joins; Lakeflow expectations for row counts; AWS Glue Data Quality ReferentialIntegrity and DatasetMatch rules; dedicated reconciliation products for finance.', 'Tooling.', 'Spreadsheets.', 'Tool before design.', 'SQL first.', '#concepts'),
    ],
    'mistakes': [
        M('Reconciling only the ends', 'Fewer checks.', 'No idea where it broke.', 'Every hop.', 'Single-hop pipelines.'),
        M('Totals without keys', 'Cheap.', 'No work list.', 'Key-level comparison.', 'Very large data: drill down.'),
        M('Tolerance as mute button', 'Fewer alerts.', 'Missing files pass.', 'Tolerance from expected error.', 'None.'),
        M('Self-reconciliation', 'Easy.', 'Proves nothing.', 'Independent source.', 'Technical hop checks.')],
    'decision': {'intro': 'Which reconciliation where?', 'rows': [
        ('File transfer', 'Manifest: files, rows, totals', 'Completeness.'),
        ('Between layers', 'Counts and totals by currency', 'Localise.'),
        ('Report', 'Key-level against source and ledger', 'Explain.'),
        ('Very large tables', 'Partition totals, then keys', 'Cost.')]},
    'assessment': {
        'quiz': [
            Z('Gap', 'Report against source?', ['-12,000.45 GBP', '+12,000.45 GBP', '0.09 GBP', '-892.01 GBP'], 'Day 1.'),
            Z('File', 'Rows lost at landing?', ['261', '53', '15', '329'], 'The 14:00 file.'),
            Z('Time', 'Timing breaks on day 1?', ['53', '261', '0', '15'], 'After 23:50.'),
            Z('Round', 'Rounding effect?', ['0.0876 GBP', '12,000 GBP', '0', '57 GBP'], 'Within tolerance.'),
            Z('Clear', 'Breaks cleared on day 2?', ['53', '276', '329', '0'], 'All timing.'),
            Z('Up', 'Why does silver\'s total rise?', ['Refunds were dropped', 'Duplicates added', 'FX conversion', 'Rounding'], 'Negative amounts.')],
        'assignment': '<p>For a pipeline you know, list its hops, define the counts and totals recorded at each, write the key-level comparison, define break classes with owners and tolerances, and describe the report gate.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: hop design 3, key comparison 2, classes and tolerances 3, gate 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Every hop.', 'Counts and sums by currency.', 'Keys give the work list.', 'Classify: timing, missing, filtered, value, extra.', 'Tolerance from expected error.', 'Age and escalate.'],
        'terms': [('Control total', 'Independent sum to compare.'), ('Break', 'Unexplained difference.'), ('Cut-off', 'Time after which records go to the next run.'), ('Manifest', 'Producer\'s list of files and totals.'), ('Anti-join', 'Rows in one set not in another.')],
        'configs': [('CUTOFF_MIN', 'recon.py', 'Extract cut-off'), ('LOST_HOUR', 'recon.py', 'Missing file'), ('TOLERANCE', 'recon.py', 'Per-row rounding')],
        'practices': ['Manifests from producers.', 'Audit table per hop.', 'Independent sources.', 'Open breaks shown with figures.'],
        'talking': ['Reconcile every hop to find where, then keys to find why.', 'Sums can move the wrong way.', 'A tolerance is not a mute button.']},
    'references': [
        {'title': 'AWS Glue Data Quality: DQDL rule types', 'url': 'https://docs.aws.amazon.com/glue/latest/dg/dqdl.html', 'version': 'current', 'note': 'DatasetMatch and ReferentialIntegrity.'},
        {'title': 'Python: decimal module', 'url': 'https://docs.python.org/3/library/decimal.html', 'version': '3.x', 'note': 'Money arithmetic.'},
        {'title': 'BCBS 239: principles for effective risk data aggregation and risk reporting', 'url': 'https://www.bis.org/publications/201301-guidelines-principles-effective-risk-data-aggregation-and-risk-reporting', 'version': '2013', 'note': 'Reconciliation with accounting data.'}],
}
