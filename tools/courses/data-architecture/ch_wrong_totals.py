"""Chapter: Case study: a successful run with wrong totals (Module 14).

Original explanations, examples and diagrams. Tested code: tools/course_code/wrong_totals (Python standard library).
All data is generated. Larkspur Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'regulatory-report-incident-case-study',
    'title': 'Case Study: A Successful Run With Wrong Totals',
    'description': 'A green regulatory report run disagrees with the general ledger. Reconcile, localise three '
                   'faults, attribute every pound, then add the controls that hold it.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library, decimal, hashlib).',
    'lab_minutes': 50,
    'prerequisites': ['All earlier chapters of this module, especially Source-to-target reconciliation, '
                      'Finding missing files and duplicate records, and Incident management and root cause analysis.'],
    'objectives': [
        'Reconcile a report against an independent source, by currency in native amounts.',
        'Localise faults with the manifest, content hashes and the FX date used.',
        'Attribute the whole difference to causes, so nothing is left unexplained.',
        'Explain how offsetting faults hide in totals and row counts.',
        'Design the controls that would have held the report, and show them working.',
    ],
    'why': '<p>At 02:00 on 16 December 2026, Larkspur Bank\'s regulatory report job finishes with status SUCCESS. It loaded 6,108 transactions, against 6,111 in the general ledger, so a row-count check would call that close enough. The report says 246,465.25 GBP and the ledger says 249,278.49 GBP.</p>'
           '<p>The difference of -2,813.24 GBP looks like one small problem. It is three. The 09:00 file was loaded twice (+8,062.79), the 14:00 file had not arrived (-11,037.18), and the job silently used the previous day\'s FX rates (+161.05). The two large faults offset each other in both rows and money. This chapter works the case end to end with the methods of this module, then reruns with four controls. At 02:00 the report is held with two clear reasons. At 03:00 it publishes within 0.10 GBP of the ledger.</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Regulatory Reporting Lead', 'Data Reliability Engineer'],
    'outcomes': ['A complete investigation write-up.', 'A control set for regulatory outputs.', 'An attribution method.'],
    'concepts': {
        'simple': ul(
            '<strong>A green run is not a correct run.</strong> Job status says the code finished, not that the numbers are right.',
            '<strong>An independent source</strong> (the general ledger) is what proves a report right or wrong.',
            '<strong>Offsetting faults</strong>: a duplicate and a missing file can cancel in counts and partly in money.',
            '<strong>Controls</strong> turn each lesson into a gate that runs every time.'),
        'intermediate': '''
<p><strong>Step 1: reconcile by currency in native amounts.</strong> Converting first mixes FX into every difference. In native amounts, GBP is -1,577.61, EUR -1,632.90 and USD -12.78. Every currency is affected, which points to whole files rather than one currency\'s rates.</p>
<p><strong>Step 2: localise.</strong> Compare landed files with the manifest. cards_20261216_14.csv is missing. cards_20261216_09_resend.csv is not in the manifest and has the same SHA-256 as the 09:00 file. Then check the reference data used: the job loaded FX rates for 15 December, because the 16 December file landed at 02:10 and the code took "the latest available" without checking its date.</p>
<p><strong>Step 3: attribute.</strong> Apply one fix at a time and measure each change. Removing the duplicate gives +8,062.79, adding the missing file gives -11,037.18, using the right FX date gives +161.05, and per-row rounding leaves +0.10. Together they equal the -2,813.24 difference exactly. An investigation is finished when nothing is left unexplained.</p>''',
        'advanced': '''
<p><strong>Why the usual checks passed.</strong> Rows were 3 short of 6,111 (0.05%), which is inside any sensible count tolerance. The money difference was 1.1%, plausible as late bookings. Each fault on its own would have been obvious: +8,062.79 or -11,037.18. Together they looked like noise. This is why chapter 3 reconciles at the key level, and chapter 6 checks files against a manifest rather than relying on totals.</p>
<p><strong>The silent fallback.</strong> "Use the latest FX file" is a design decision that turns late reference data into wrong numbers without an error. Reference data needs the same freshness contract as transactions (chapter 4): the rate date must equal the business date, or the run stops.</p>
<p><strong>Controls that would have held it.</strong> (1) A manifest gate: all 24 files present with matching hashes. (2) A content-hash registry: the re-send is skipped. (3) FX freshness: rates dated 16 December. (4) A reconciliation gate: within 1.00 GBP of the GL. At 02:00 gates 1 and 3 hold the report with reasons; at 03:00 all pass and the report publishes at +0.10 GBP.</p>''',
        'architect': '''
<p><strong>Where the module\'s chapters fit.</strong> Profiling and rules (chapters 1 and 2) catch bad values. Reconciliation (3) proves totals. Contracts and freshness (4) cover reference data. Observability (5) makes the run explainable. File checks (6) catch missing and doubled input. Audit (7) records the evidence. The incident process (8) runs the response. Recovery (9) backfills safely. Scorecards (10) show the trend. No single control would have caught this case, but each of three controls would have stopped it.</p>
<p><strong>Hold beats wrong.</strong> For regulatory outputs, a held report with reasons is better than an on-time wrong one. Agree with the reporting team how late is acceptable, and design the schedule (wait windows, re-checks every 15 minutes) around it.</p>
<p><strong>After the incident.</strong> Resubmit with the reconciled figure. Record the incident, its attribution and the new controls in the audit log. Add the scenario (duplicate plus missing plus stale FX) to the test suite, so a regression is caught in CI rather than by the regulator.</p>''',
    },
    'diagrams': [
        {'id': 'attr', 'title': 'Where the -2,813.24 GBP came from',
         'caption': 'From the lab: two large faults offset; every pound is attributed.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="at-t at-d" class="dg">
<title id="at-t">Attribution of the difference</title>
<desc id="at-d">Duplicate 09:00 file +8,062.79 GBP; missing 14:00 file -11,037.18 GBP; stale FX rates +161.05 GBP; rounding +0.10 GBP; total -2,813.24 GBP.</desc>
<line class="dg-line" x1="320" y1="20" x2="320" y2="180"/>
<rect class="dg-warn" x="320" y="30" width="145" height="28"/><text class="dg-txt" x="475" y="49">duplicate +8,062.79</text>
<rect class="dg-warn" x="120" y="68" width="200" height="28"/><text class="dg-txt" x="10" y="87">missing -11,037.18</text>
<rect class="dg-box" x="320" y="106" width="6" height="28"/><text class="dg-txt" x="335" y="125">stale FX +161.05</text>
<rect class="dg-box" x="320" y="144" width="2" height="28"/><text class="dg-txt" x="335" y="163">rounding +0.10</text>
<text class="dg-mut" x="20" y="200">net -2,813.24 GBP; rows 6,108 vs 6,111 (only 3 short)</text></svg>'''},
        {'id': 'gates', 'title': 'Four gates, two runs',
         'caption': 'At 02:00 the controlled run holds with reasons; at 03:00 it publishes.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="gt-t gt-d" class="dg">
<title id="gt-t">Control gates</title>
<desc id="gt-d">Manifest gate: fails at 02:00 (14:00 file missing), passes at 03:00. Hash registry: skips the re-send both times. FX freshness: fails at 02:00, passes at 03:00. Reconciliation: passes at 03:00 with +0.10 GBP.</desc>
<g class="dg-txt"><text x="20" y="30">gate</text><text x="300" y="30">02:00</text><text x="460" y="30">03:00</text></g>
<line class="dg-line" x1="20" y1="40" x2="620" y2="40"/>
<g class="dg-mut"><text x="20" y="65">manifest (24 files, hashes)</text><text x="300" y="65">HOLD: 14:00 missing</text><text x="460" y="65">pass</text>
<text x="20" y="92">content-hash registry</text><text x="300" y="92">re-send skipped</text><text x="460" y="92">re-send skipped</text>
<text x="20" y="119">FX freshness</text><text x="300" y="119">HOLD: 15 Dec rates</text><text x="460" y="119">pass</text>
<text x="20" y="146">reconciliation vs GL</text><text x="300" y="146">not reached</text><text x="460" y="146">+0.10 GBP, PUBLISHED</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Investigate a green run with wrong totals, attribute the full difference, and rerun with controls.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python case_lab.py</code>. Before reading step 3, guess how many faults explain -2,813.24 GBP.',
            '<strong>Explain</strong> why the row count (6,108 against 6,111) gave false comfort.',
            '<strong>Change</strong> the order of fixes in <code>attribute</code>. Do the amounts per cause change? Why only slightly?',
            '<strong>Remove</strong> the FX freshness gate and rerun at 02:15 with the 14:00 file present. What does the reconciliation gate say?',
            '<strong>Write</strong> the incident summary: impact, timeline, attribution, controls added, resubmission.',
        ],
        'code': [
            tested('case.py: data, v1 and v2 jobs, attribution', 'wrong_totals/case.py'),
            tested('case_lab.py', 'wrong_totals/case_lab.py', 'wrong_totals/case_lab'),
            tested('test_case.py', 'wrong_totals/test_case.py'),
        ],
        'verify': ul('v1: SUCCESS, 246,465.25 against GL 249,278.49 GBP.', 'Attribution: +8,062.79, -11,037.18, +161.05, +0.10 = -2,813.24.', 'v2: HELD at 02:00 with two reasons; PUBLISHED at 03:00 at +0.10 GBP.'),
        'extend': ul('Add a late-booking fault and extend the attribution.', 'Record every gate result as audit events (chapter 7).'),
    },
    'scenarios': [
        {'id': 'sc-case', 'title': 'Larkspur Bank, 16 December', 'industry': 'Banking', 'kind': 'Case study', 'context': 'Daily regulatory transaction report.', 'architecture': 'Hourly files to lakehouse to report.', 'volume': '6,111 transactions.',
         'problem': 'Green run, wrong totals.', 'symptoms': ul('Report 2,813.24 GBP below GL.', 'Rows 3 short.'), 'impact': 'Wrong submission risk.',
         'investigation': ol('Reconcile by currency.', 'Manifest and hashes.', 'FX date.', 'Attribute.'), 'root_cause': 'No manifest gate, name-based ingest, silent FX fallback.', 'mitigation': 'Report held and rerun at 03:00.',
         'solution': 'Manifest gate, hash registry, FX freshness check, reconciliation gate.',
         'steps': ol('Add gates.', 'Wait window.', 'Audit results.', 'Regression test.'),
         'code': snippet('Gate order', '''manifest_complete() and fx_rate_date == business_date
-> load (skip known hashes) -> reconcile against GL within 1.00 GBP -> publish''', 'text'),
         'alternatives': ul('Manual sign-off only.'), 'tradeoffs': 'Later publication some days.', 'validation': 'Replay the day.', 'monitoring': 'Held runs and reasons.',
         'interview': '"Two big faults can look like one small one."'},
        {'id': 'sc-fx', 'title': 'The silent fallback', 'industry': 'Banking', 'kind': 'Reference data', 'context': 'FX file sometimes late.', 'architecture': 'Latest-file lookup.', 'volume': 'All non-GBP rows.',
         'problem': 'Wrong rates used.', 'symptoms': ul('Small value differences.'), 'impact': 'Misstated totals.',
         'investigation': ol('Rate date in output.'), 'root_cause': '"Latest available" logic.', 'mitigation': 'Rerun.',
         'solution': 'Rate date must equal business date; otherwise stop.',
         'steps': ol('Contract for reference data.', 'Check date.'), 'code': snippet('Check', '''if fx_rate_date != business_date: hold("FX rates not yet available")''', 'python', 'illustrative'),
         'alternatives': ul('Provisional report flagged as such.'), 'tradeoffs': 'Delay.', 'validation': 'Late-FX test.', 'monitoring': 'Rate date per run.',
         'interview': '"A fallback without an alert is a hidden failure."'},
        {'id': 'sc-review', 'title': 'The review that changed the schedule', 'industry': 'Banking', 'kind': 'Process', 'context': 'Post-incident review.', 'architecture': 'Report schedule.', 'volume': 'Daily.',
         'problem': '02:00 schedule ignored late inputs.', 'symptoms': ul('Inputs often after 02:00.'), 'impact': 'Pressure to publish incomplete data.',
         'investigation': ol('Arrival history.'), 'root_cause': 'Schedule fixed by clock, not by readiness.', 'mitigation': 'Wait window.',
         'solution': 'Trigger on readiness (manifest, FX) with a deadline and escalation.',
         'steps': ol('Readiness sensors.', 'Deadline.', 'Escalation.'), 'code': snippet('Readiness', '''every 15 min from 02:00 until 05:00: if all gates pass: publish
at 05:00 if still held: page reporting lead with reasons''', 'text'),
         'alternatives': ul('Later fixed time.'), 'tradeoffs': 'Variable publish time.', 'validation': 'Back-test arrivals.', 'monitoring': 'Publish time.',
         'interview': '"Schedule by readiness, not by clock."'},
    ],
    'questions': [
        Q(1, 'E', 'green', 'Conceptual', 'Why is a successful run not proof of correct data?', 'Status.', 'Job status says code finished; only reconciliation against an independent source proves the numbers.', 'Foundations.', 'Status is enough.', 'Trusting green.', 'Reconcile.'),
        Q(2, 'E', 'native', 'Multiple choice', 'Why reconcile in native currency first?', 'Isolate.', 'So FX conversion does not mix into every difference.', 'Method.', 'GBP first.', 'Converting first.', 'Native.', '#concepts',
          options=['So FX does not hide or mix into differences', 'Because GBP is unreliable', 'To reduce rows', 'For speed'], answer=0),
        Q(3, 'E', 'count', 'Conceptual', 'Rows were 6,108 against 6,111. Why was that misleading?', 'Offset.', 'A duplicate file and a missing file nearly cancelled in counts.', 'Analysis.', 'Count is fine.', 'Count-only checks.', 'Offsetting.'),
        Q(4, 'E', 'gl', 'Conceptual', 'Why reconcile against the general ledger?', 'Independent.', 'It is recorded independently of the data platform, so it can prove the platform wrong.', 'Method.', 'Against bronze.', 'Self-reconciliation.', 'Independence.'),
        Q(5, 'I', 'attr', 'Scenario', 'How do you know the investigation is complete?', 'Attribution.', 'When the sum of attributed causes equals the difference and the residual is within tolerance (+0.10 GBP rounding).', 'Method.', 'When one cause found.', 'Stopping early.', 'Nothing unexplained.', '#lab'),
        Q(6, 'I', 'fx', 'Scenario', 'What was wrong with "use the latest FX file"?', 'Freshness.', 'It silently used 15 December rates when 16 December was late; the rate date must equal the business date.', 'Reference data.', 'Nothing.', 'Silent fallback.', 'Date check.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write the manifest gate.', 'Check.', "def manifest_gate(landed, manifest):\n    missing = [m['file'] for m in manifest if m['file'] not in landed]\n    bad = [m['file'] for m in manifest if m['file'] in landed and sha(landed[m['file']]) != m['sha256']]\n    return missing, bad", 'Controls.', 'Count files.', 'Name-only checks.', 'Names and hashes.', '#lab',
          output="(['cards_20261216_14.csv'], [])"),
        Q(8, 'I', 'sql', 'SQL', 'Reconcile report and GL by currency.', 'Join.', "SELECT g.currency, r.native_total, g.native_total,\n       r.native_total - g.native_total AS diff\nFROM gl_daily g LEFT JOIN report_daily r\n  ON r.currency = g.currency AND r.business_date = g.business_date\nWHERE g.business_date = DATE '2026-12-16';", 'Reconciliation.', 'GBP only.', 'Converted totals.', 'By currency.', '#lab',
          output='GBP -1,577.61 | EUR -1,632.90 | USD -12.78'),
        Q(9, 'A', 'which', 'Scenario', 'Which single control would have stopped the 02:00 report?', 'Any of three.', 'The manifest gate, the FX freshness check or the reconciliation gate each would; the hash registry alone would not.', 'Controls.', 'Only one.', 'Relying on one control.', 'Defence in depth.', '#lab'),
        Q(10, 'A', 'hold', 'Scenario', 'The reporting lead asks to publish at 02:00 anyway. What do you say?', 'Hold.', 'Show the reasons and expected readiness; for regulatory output, a held report beats a wrong one; agree a deadline and escalation.', 'Communication.', 'Publish.', 'Publishing known-wrong data.', 'Hold with reasons.', '#concepts'),
        Q(11, 'A', 'order', 'Scenario', 'Does the order of fixes change the attribution?', 'Interaction.', 'Slightly: FX applies to whatever rows are present, so the FX amount depends on whether the duplicate and missing rows are included. State the order used.', 'Method.', 'Never.', 'Ignoring interactions.', 'State the order.', '#lab'),
        Q(12, 'A', 'regress', 'Scenario', 'How do you stop this recurring?', 'Prevent.', 'Gates in the job, audit of gate results, the scenario as a regression test in CI, and readiness-based scheduling.', 'Prevention.', 'Training only.', 'One-off fix.', 'Gates and tests.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design the control set for all of Larkspur Bank\'s regulatory outputs.', 'Components.', 'Contracts with manifests and reference-data freshness; landing checks and hash registry; key-level dedupe; rules and profiling; hop reconciliation and GL gate; readiness scheduling with deadlines; audit of every gate; incident process; scorecards; regression scenarios.', 'Synthesis.', 'One check.', 'Clock-driven publishing.', 'Defence in depth.', '#concepts'),
        Q(14, 'X', 'tradeoff', 'Open-ended', 'Strong gates delay reports. How do you balance timeliness and correctness?', 'Trade-off.', 'Agree tolerances and deadlines with consumers; publish provisional figures clearly labelled when allowed; measure held time; fix upstream lateness rather than loosen gates.', 'Judgement.', 'Always on time.', 'Loosening gates.', 'Agreed trade-off.', '#concepts'),
        Q(15, 'X', 'interview', 'Open-ended', 'Tell this case as an interview story in under a minute.', 'STAR.', 'Situation: green run, report 2,813 GBP below ledger. Task: explain and fix before resubmission. Action: reconciled by currency, found missing and duplicate files and stale FX, attributed every pound. Result: four gates; next run held with reasons, then published within 0.10 GBP.', 'Communication.', 'Technical detail only.', 'No result.', 'STAR.', '#concepts'),
    ],
    'mistakes': [
        M('Trusting job status', 'Easy.', 'Wrong reports.', 'Reconcile with GL.', 'None.'),
        M('Stopping at the first cause', 'Relief.', 'Other faults remain.', 'Attribute everything.', 'Single fault proven.'),
        M('Silent fallbacks', 'Report on time.', 'Hidden errors.', 'Fail or flag.', 'Labelled provisional output.'),
        M('Clock-driven publishing', 'Predictable.', 'Incomplete inputs.', 'Readiness with deadline.', 'Inputs always early.')],
    'decision': {'intro': 'Which control for which fault?', 'rows': [
        ('Missing file', 'Manifest gate', 'Hold until complete.'),
        ('Re-sent file', 'Content-hash registry', 'Skip.'),
        ('Late reference data', 'Freshness check on rate date', 'Hold.'),
        ('Anything else', 'Reconciliation against GL', 'Hold with difference.')]},
    'assessment': {
        'quiz': [
            Z('Diff', 'Report minus GL?', ['-2,813.24 GBP', '+8,062.79 GBP', '-11,037.18 GBP', '0'], 'Net.'),
            Z('Dup', 'Effect of the duplicate file?', ['+8,062.79', '-11,037.18', '+161.05', '+0.10'], 'Loaded twice.'),
            Z('Miss', 'Effect of the missing file?', ['-11,037.18', '+8,062.79', '-2,813.24', '-1,577.61'], '14:00.'),
            Z('FX', 'Stale FX effect?', ['+161.05', '+0.10', '-12.78', '0'], '15 Dec rates.'),
            Z('Rows', 'Rows loaded by v1?', ['6,108', '6,111', '5,840', '6,378'], 'Almost right.'),
            Z('Pub', 'Controlled run publishes at?', ['03:00', '02:00', '02:10', 'never'], 'All gates pass.')],
        'assignment': '<p>Write the incident report for this case: summary, impact, timeline, reconciliation tables, attribution, root causes, controls added (with evidence they work), resubmission and follow-up actions with owners.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: reconciliation and attribution 4, root causes 2, controls with evidence 3, actions 1. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Green is not correct.', 'Native currency first.', 'Manifest, hashes, rate date.', 'Attribute every pound.', 'Offsetting faults hide.', 'Hold beats wrong.'],
        'terms': [('General ledger', 'Independent accounting record.'), ('Attribution', 'Splitting a difference into causes.'), ('Silent fallback', 'Substitute behaviour without alert.'), ('Readiness', 'All inputs and gates satisfied.'), ('Residual', 'Unexplained remainder.')],
        'configs': [('TOLERANCE_GBP', 'case.py', '1.00'), ('FX', 'case.py', 'Rates by date'), ('run_v2', 'case.py', 'Four gates')],
        'practices': ['Gates for regulatory outputs.', 'Readiness scheduling.', 'Audit gate results.', 'Regression scenarios.'],
        'talking': ['Two big faults can look like one small one.', 'A fallback without an alert is a hidden failure.', 'Schedule by readiness, not by clock.']},
    'references': [
        {'title': 'BCBS 239: principles for effective risk data aggregation and risk reporting', 'url': 'https://www.bis.org/publications/201301-guidelines-principles-effective-risk-data-aggregation-and-risk-reporting', 'version': '2013', 'note': 'Accuracy and reconciliation.'},
        {'title': 'Google SRE book: postmortem culture', 'url': 'https://sre.google/sre-book/postmortem-culture/', 'version': '2016', 'note': 'Reviews.'},
        {'title': 'Amazon S3: checking object integrity', 'url': 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/checking-object-integrity.html', 'version': 'current', 'note': 'Checksums.'}],
}
