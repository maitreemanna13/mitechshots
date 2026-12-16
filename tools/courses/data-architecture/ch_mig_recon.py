"""Chapter: Parallel runs and data reconciliation (Module 12).

Original explanations, examples and diagrams. Tested code: tools/course_code/mig_recon (Python standard library and
SQLite). Calder Mutual is fictional; defects are planted on purpose.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'parallel-runs-reconciliation',
    'title': 'Parallel Runs and Data Reconciliation: Counts, Aggregates, Row Hashes and Exit Criteria',
    'description': 'Running legacy and new platforms side by side and reconciling layer by layer, '
                   'from counts to bucketed row hashes, with tolerances and exit criteria.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10, SQLite 3 (standard library). The same queries run on Spark SQL with xxhash64 or sha2.',
    'lab_minutes': 40,
    'prerequisites': ['Schema and data type conversion (this module).', 'Backfill, incremental loads and CDC (this module).'],
    'objectives': [
        'Design a parallel run with a fixed comparison scope and duration.',
        'Reconcile in layers: counts, aggregates, row hashes, then row drill-down.',
        'Explain why counts and sums miss compensating errors.',
        'Agree tolerances in advance and separate accepted from blocking differences.',
        'Define exit criteria that decide when to cut over.',
    ],
    'why': '<p>Calder Mutual\'s migration team compared row counts and totals each morning and declared success. A month after cutover, finance found two claims whose amounts were swapped by 100 between them. The day\'s totals had matched exactly.</p>'
           '<p>The lab runs ten days in parallel, 20,000 legacy rows against 19,998 new ones, with planted defects. Counts and aggregates flag two days. Bucketed row hashes flag three, including the compensating +100 and −100 pair that leaves every total unchanged. Drill-down compares only the differing buckets (128 to 501 rows on the failing days, out of about 4,000), and finds 3 missing rows, 1 duplicate, 2 wrong statuses and 2 wrong amounts. Five one-cent differences fall within the agreed tolerance. With only two clean days at the end, the exit criterion of five consecutive clean days says to keep running in parallel.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Migration Lead', 'Business Owner'],
    'outcomes': ['A layered reconciliation.', 'Agreed tolerances.', 'Exit criteria.'],
    'concepts': {
        'simple': ul(
            '<strong>Parallel run</strong>: both platforms process the same inputs for a period, and outputs are compared.',
            '<strong>Reconciliation</strong>: proving the outputs agree, or explaining every difference.',
            '<strong>Layers</strong>: counts (cheap), aggregates, row hashes (complete), then row-by-row drill-down (only where needed).',
            '<strong>Exit criteria</strong>: agreed in advance, for example five consecutive clean business days including a month-end.'),
        'intermediate': '''
<p><strong>Why layers.</strong> Counts catch missing and duplicated rows. Aggregates (sums, distinct keys, per-category counts) catch many value errors. Neither catches errors that cancel out, such as amounts swapped between two rows, or a status changed from one value to another while counts per status stay balanced. Row hashes catch everything that changes a normalised row.</p>
<p><strong>Bucketed hashes.</strong> Hash each normalised row, group by a bucket of the key (key modulo 64) and sum the hashes per bucket. Compare 64 numbers per day instead of thousands of rows; drill into differing buckets only. In Spark, <code>xxhash64</code> or <code>sha2</code> over concatenated columns does the same at scale.</p>''',
        'advanced': '''
<p><strong>Normalise before hashing.</strong> Engines format values differently: decimals, trailing spaces, time zones, NULL versus empty string. Hash a canonical form (amounts to two decimals, trimmed strings, UTC timestamps, an explicit NULL token), using the type mapping decisions from the conversion step.</p>
<p><strong>Tolerances are agreed, not discovered.</strong> Rounding order differs between engines; one-cent differences may be acceptable for some outputs and not for others. Record each tolerance with an owner, and report accepted differences separately so they stay visible.</p>
<p><strong>Comparing at scale.</strong> Reconcile where the data is: compute counts, aggregates and bucket hashes on each platform and move only the summaries. For a 100 TB estate, prioritise outputs people use (reports, extracts, regulatory feeds) over every intermediate table.</p>''',
        'architect': '''
<p><strong>Plan the parallel run as a product.</strong> Fixed scope (which outputs), duration (business cycles that matter: month-end, quarter-end), daily automation, a triage process with owners, and a dashboard of open differences. Parallel runs cost money: two platforms, two operations teams. Set the exit criteria before starting so the run ends.</p>
<p><strong>Legacy is not always right.</strong> Some differences will be legacy bugs. Decide per difference whether to replicate, fix and document, or accept; never silently "fix" on the new side, because users will see numbers change.</p>
<p><strong>Keep reconciling after cutover.</strong> Run the same checks against the source of truth (or downstream controls) for a period after cutover, and keep them as data quality tests.</p>''',
    },
    'diagrams': [
        {'id': 'layers', 'title': 'What each layer catches',
         'caption': 'From the lab: counts and aggregates flag 2 days; row hashes flag 3.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="ly-t ly-d" class="dg">
<title id="ly-t">Reconciliation layers</title>
<desc id="ly-d">Counts catch missing and duplicate rows. Aggregates catch most value errors. Row hashes catch compensating errors and status changes. Drill-down explains each difference and applies tolerances.</desc>
<rect class="dg-box" x="10" y="20" width="620" height="34" rx="4"/><rect class="dg-box" x="40" y="62" width="560" height="34" rx="4"/><rect class="dg-acc" x="70" y="104" width="500" height="34" rx="4"/><rect class="dg-warn" x="100" y="146" width="440" height="34" rx="4"/>
<g class="dg-txt"><text x="20" y="42">counts: missing and duplicated rows (2 days)</text><text x="50" y="84">aggregates: totals and distinct keys (2 days)</text>
<text x="80" y="126">bucketed row hashes: everything that changes a row (3 days)</text><text x="110" y="168">drill-down: 13 findings, 5 within tolerance</text></g></svg>'''},
        {'id': 'days', 'title': 'Ten days of parallel running',
         'caption': 'Exit needs five consecutive clean days; the run ends with two.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="dy-t dy-d" class="dg">
<title id="dy-t">Parallel run days</title>
<desc id="dy-d">Days 2 to 4 November clean, 5 fail, 6 clean, 7 fail, 8 clean, 9 fail, 10 and 11 clean. Streak of two clean days; five are needed.</desc>
<g><rect class="dg-box" x="10" y="30" width="56" height="40"/><rect class="dg-box" x="72" y="30" width="56" height="40"/><rect class="dg-box" x="134" y="30" width="56" height="40"/><rect class="dg-warn" x="196" y="30" width="56" height="40"/><rect class="dg-box" x="258" y="30" width="56" height="40"/><rect class="dg-warn" x="320" y="30" width="56" height="40"/><rect class="dg-box" x="382" y="30" width="56" height="40"/><rect class="dg-warn" x="444" y="30" width="56" height="40"/><rect class="dg-acc" x="506" y="30" width="56" height="40"/><rect class="dg-acc" x="568" y="30" width="56" height="40"/></g>
<g class="dg-txt"><text x="26" y="55">2</text><text x="88" y="55">3</text><text x="150" y="55">4</text><text x="212" y="55">5</text><text x="274" y="55">6</text><text x="336" y="55">7</text><text x="398" y="55">8</text><text x="460" y="55">9</text><text x="518" y="55">10</text><text x="580" y="55">11</text></g>
<text class="dg-mut" x="10" y="100">November 2026 · streak 2 of 5 · keep running in parallel</text></svg>'''},
    ],
    'lab': {
        'goal': 'Reconcile ten days of parallel output layer by layer and apply exit criteria.',
        'setup': '<p>Python 3.10 or later; standard library only (sqlite3, hashlib).</p>',
        'steps': [
            '<strong>Run</strong> <code>python recon_lab.py</code>. For each finding, decide: fix new, accept, or legacy bug.',
            '<strong>Add</strong> a per-status count to <code>aggregates</code>. Which day does it now flag that it did not before?',
            '<strong>Change</strong> <code>BUCKETS</code> to 8 and to 1024. How do rows examined change?',
            '<strong>Plant</strong> a trailing space in a policy number. Does the hash layer flag it? Should it?',
            '<strong>Tighten</strong> the tolerance to zero. What is the verdict for 7 November?',
            '<strong>Write</strong> exit criteria for your own migration, including a month-end.',
        ],
        'code': [
            tested('recon.py: layers, bucket hashes, drill-down, exit', 'mig_recon/recon.py'),
            tested('recon_lab.py', 'mig_recon/recon_lab.py', 'mig_recon/recon_lab'),
            tested('test_recon.py', 'mig_recon/test_recon.py'),
        ],
        'verify': ul('Counts and aggregates flag 5 and 7 November; hashes also flag 9 November.', '13 findings, 5 accepted.', 'Clean streak 2; keep running.'),
        'extend': ul('Port the bucket hash to Spark SQL with xxhash64.', 'Add a NULL token to row normalisation and test it.'),
    },
    'scenarios': [
        {'id': 'sc-swap', 'title': 'Totals matched; claims did not', 'industry': 'Insurance', 'kind': 'Reconciliation', 'context': 'Counts and sums compared daily.', 'architecture': 'Parallel run.', 'volume': 'Illustrative.',
         'problem': 'Two amounts swapped by 100.', 'symptoms': ul('Customer complaints after cutover.'), 'impact': 'Wrong payments.',
         'investigation': ol('Row-level comparison.'), 'root_cause': 'No row-level layer.', 'mitigation': 'Corrected rows.',
         'solution': 'Add bucketed row hashes and drill-down.',
         'steps': ol('Normalise.', 'Hash.', 'Drill.'), 'code': snippet('Spark', '''SELECT claim_id % 64 AS b,
       sum(CAST(xxhash64(claim_id, day, trim(policy), trim(status), format_string('%.2f', amount)) AS DECIMAL(38,0))) AS h
FROM claims WHERE day = '2026-11-09' GROUP BY 1''', 'sql'),
         'alternatives': ul('Full row compare for small tables.'), 'tradeoffs': 'Compute.', 'validation': 'Planted defects caught.', 'monitoring': 'Open differences.',
         'interview': '"Totals can match while rows differ."'},
        {'id': 'sc-endless', 'title': 'The parallel run that never ended', 'industry': 'Banking', 'kind': 'Exit criteria', 'context': 'No exit criteria agreed.', 'architecture': 'Two platforms.', 'volume': 'Illustrative.',
         'problem': 'Six months of dual running.', 'symptoms': ul('New differences found each week.'), 'impact': 'Double cost.',
         'investigation': ol('Reviewed findings.'), 'root_cause': 'No scope, tolerance or exit rules.', 'mitigation': 'Agreed criteria.',
         'solution': 'Fixed scope, tolerances, triage owners and N clean days including month-end.',
         'steps': ol('Agree scope.', 'Agree tolerances.', 'Agree exit.'), 'code': snippet('Rule', '''exit when last 5 business days clean, including one month-end''', 'text'),
         'alternatives': ul('Risk-based exit.'), 'tradeoffs': 'Risk acceptance.', 'validation': 'Sign-off.', 'monitoring': 'Streak.',
         'interview': '"Set the exit before starting."'},
        {'id': 'sc-legacy', 'title': 'The legacy bug', 'industry': 'Retail', 'kind': 'Triage', 'context': 'New platform "wrong" on returns.', 'architecture': 'Parallel run.', 'volume': 'Illustrative.',
         'problem': 'Legacy double-counted returns.', 'symptoms': ul('Persistent difference.'), 'impact': 'Debate.',
         'investigation': ol('Traced logic.'), 'root_cause': 'Legacy defect.', 'mitigation': 'Documented.',
         'solution': 'Decide per difference: replicate, fix and document, or accept; tell users before numbers change.',
         'steps': ol('Trace.', 'Decide.', 'Communicate.'), 'code': snippet('Register', '''difference, cause, decision, owner, communicated''', 'text'),
         'alternatives': ul('Replicate bug temporarily.'), 'tradeoffs': 'Numbers change.', 'validation': 'Owner sign-off.', 'monitoring': 'Register.',
         'interview': '"Legacy is not always right."'},
    ],
    'questions': [
        Q(1, 'E', 'layers', 'Conceptual', 'List the reconciliation layers in order.', 'Cheap first.', 'Counts, aggregates, row hashes, row drill-down.', 'Efficiency.', 'Full compare.', 'Counts only.', 'Four layers.'),
        Q(2, 'E', 'swap', 'Multiple choice', 'Which layer catches amounts swapped between two rows?', 'Cancels.', 'Row hashes.', 'Completeness.', 'Drill-down.', 'Sums.', 'Row hashes.', '#lab',
          options=['Row hashes', 'Counts', 'Sums', 'Distinct keys'], answer=0),
        Q(3, 'E', 'exit', 'Conceptual', 'Give an example exit criterion.', 'Streak.', 'Five consecutive clean business days including a month-end.', 'Ending.', 'Risk sign-off.', 'None.', 'N clean days.'),
        Q(4, 'E', 'tol', 'Conceptual', 'What is a tolerance?', 'Agreed.', 'An agreed acceptable difference, such as one cent from rounding, with an owner.', 'Rules.', 'Zero tolerance.', 'Inventing them later.', 'Agreed difference.'),
        Q(5, 'I', 'sql', 'SQL', 'Write per-day counts and totals for comparison.', 'Group by.', "SELECT day, count(*) AS n, count(DISTINCT claim_id) AS keys, round(sum(amount), 2) AS total FROM claims GROUP BY day", 'Layer 2.', 'Per-status counts.', 'Totals only.', 'Group by day.', '#lab',
          output='One row per day, for example 2026-11-05 | 1997 | 1997 | ...'),
        Q(6, 'I', 'norm', 'Scenario', 'Hashes differ on every row though values look equal. Why?', 'Format.', 'Values were not normalised: decimals, trailing spaces, time zones or NULL handling differ between engines.', 'Canonical form.', 'Column-wise compare.', 'Raw hashing.', 'Normalise first.', '#concepts'),
        Q(7, 'I', 'bucket', 'Scenario', 'Why bucket row hashes?', 'Volume.', 'Compare a few numbers per day, then drill only into differing buckets, moving little data.', 'Efficiency.', 'Full joins.', 'Row-by-row everything.', 'Compare summaries.', '#lab'),
        Q(8, 'I', 'dup', 'Scenario', 'A key appears twice in the new output. Which layers flag it?', 'Count.', 'Counts (more rows), aggregates (distinct keys less than rows) and hashes; drill-down names it.', 'Coverage.', 'Unique constraints.', 'Ignoring.', 'All layers.', '#lab'),
        Q(9, 'A', 'scope', 'Scenario', 'A 100 TB estate: what do you reconcile in the parallel run?', 'Priorities.', 'Outputs people use (reports, extracts, regulatory feeds) fully; intermediate tables by counts and aggregates or sampling.', 'Focus.', 'Everything.', 'Only counts.', 'Used outputs first.', '#concepts'),
        Q(10, 'A', 'legacy', 'Scenario', 'A difference is a legacy bug. What do you do?', 'Decide.', 'Record it, decide (replicate, fix and document, or accept) with the owner, and tell users before numbers change.', 'Triage.', 'Replicate.', 'Silently fixing.', 'Decide and communicate.', '#concepts'),
        Q(11, 'A', 'where', 'Scenario', 'Where should reconciliation compute run?', 'Data gravity.', 'On each platform; move only counts, aggregates and bucket hashes.', 'Efficiency.', 'Copy everything to one place.', 'Moving full tables.', 'Compute locally.', '#concepts'),
        Q(12, 'A', 'after', 'Scenario', 'What happens to reconciliation after cutover?', 'Keep.', 'Keep checks for a period against controls, and convert them into data quality tests.', 'Continuity.', 'Delete them.', 'Stopping at cutover.', 'Keep as tests.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Calder Mutual\'s parallel run.', 'Complete.', 'Scope of used outputs, 4–6 weeks including month-end, daily automated layers with bucket hashes, normalisation from the type mapping, tolerances with owners, triage register, dashboard, exit at 5 clean days including month-end.', 'Plan.', 'Manual checks.', 'No exit.', 'Automated, scoped, with exit.', '#lab'),
        Q(14, 'X', 'cost', 'Open-ended', 'How do you balance parallel-run length against cost?', 'Risk.', 'Cover the business cycles that matter, then exit; costs of two platforms rise daily, while the risk of missing a cycle is the main reason to extend.', 'Trade-off.', 'Fixed length.', 'Indefinite runs.', 'Cycles, then exit.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Build reconciliation or use a tool?', 'Options.', 'Use tools (data-diff libraries, platform validation tools, AWS DMS validation for replication) where they fit; keep normalisation and tolerances as your own contract.', 'Pragmatic.', 'Spreadsheets.', 'Tool without rules.', 'Tool plus contract.', '#concepts'),
    ],
    'mistakes': [
        M('Counts and totals only', 'Fast.', 'Missed row errors.', 'Row hashes.', 'Append-only logs.'),
        M('No exit criteria', 'Flexible.', 'Endless dual running.', 'Agree upfront.', 'None.'),
        M('Hashing raw values', 'Simple.', 'Everything differs.', 'Normalise.', 'Identical engines.'),
        M('Assuming legacy is right', 'It is the baseline.', 'Bugs copied.', 'Triage.', 'Regulatory replication.')],
    'decision': {'intro': 'Which layer for which output?', 'rows': [
        ('Regulatory or financial output', 'All layers, zero or tiny tolerance', 'Exactness.'),
        ('Report used daily', 'Counts, aggregates, hashes', 'Confidence.'),
        ('Intermediate table', 'Counts and aggregates', 'Cost.'),
        ('Huge archive', 'Counts and sampled hashes', 'Scale.')]},
    'assessment': {
        'quiz': [
            Z('Days', 'How many days did row hashes flag?', ['3', '2', '10', '1'], 'Including 9 November.'),
            Z('Missed', 'What did counts and aggregates miss?', ['Compensating amount errors', 'Missing rows', 'Duplicates', 'Nothing'], 'Totals unchanged.'),
            Z('Accepted', 'How many differences were within tolerance?', ['5', '2', '13', '0'], 'One cent.'),
            Z('Streak', 'Clean streak at the end?', ['2', '5', '0', '10'], 'Days 10 and 11.'),
            Z('Decision', 'Exit decision?', ['Keep running in parallel', 'Cut over', 'Roll back', 'Abort'], 'Needs 5.'),
            Z('Bucket', 'Why bucket hashes?', ['To compare summaries and drill only where needed', 'To encrypt', 'To sort', 'To compress'], 'Efficiency.')],
        'assignment': '<p>Design the parallel run for one important output: scope, duration and business cycles, layers and normalisation, tolerances with owners, triage process and exit criteria. Implement counts and bucket hashes in SQL on both platforms.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: layers 3, normalisation and tolerances 3, exit and triage 2, SQL 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Layers: counts, aggregates, hashes, drill.', 'Sums miss compensating errors.', 'Normalise before hashing.', 'Tolerances agreed upfront.', 'Exit criteria before starting.', 'Legacy is not always right.'],
        'terms': [('Parallel run', 'Both platforms on the same inputs.'), ('Row hash', 'Hash of a normalised row.'), ('Bucket', 'Group of keys compared as one sum.'), ('Tolerance', 'Accepted difference.'), ('Exit criteria', 'When to stop parallel running.')],
        'configs': [('BUCKETS', 'recon.py', 'Buckets per day'), ('TOLERANCE', 'recon.py', 'Accepted amount difference'), ('needed', 'exit_ready', 'Clean days required')],
        'practices': ['Automate daily.', 'Triage register.', 'Dashboard of differences.', 'Keep checks after cutover.'],
        'talking': ['Totals can match while rows differ.', 'Set the exit before starting.', 'Legacy is not always right.']},
    'references': [
        {'title': 'Spark SQL built-in functions: xxhash64, sha2', 'url': 'https://spark.apache.org/docs/latest/api/sql/index.html', 'version': '3.5', 'note': 'Hashing at scale.'},
        {'title': 'AWS DMS data validation', 'url': 'https://docs.aws.amazon.com/dms/latest/userguide/CHAP_Validating.html', 'version': 'current', 'note': 'Replication validation.'},
        {'title': 'Python hashlib', 'url': 'https://docs.python.org/3/library/hashlib.html', 'version': '3.10+', 'note': 'Lab hashing.'}],
}
