"""Chapter: audit tables and reconciliation frameworks (Module 8).

Original explanations, examples and diagrams. Tested code: tools/course_code/recon. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'audit-reconciliation',
    'title': 'Audit Tables and Reconciliation Frameworks',
    'description': 'Record what every load did, then prove the copy matches the source with balances, totals and row '
                   'fingerprints, and drill down to the exact keys that differ.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). The SQL patterns apply to any warehouse.',
    'lab_minutes': 40,
    'prerequisites': ['Full and incremental loads and Configurable data quality rules (this module).'],
    'objectives': [
        'Design an audit table that records what each load read, wrote and rejected.',
        'Check the balance read = written + rejected and explain what it cannot see.',
        'Reconcile counts and sums per business day between source and target.',
        'Use order-independent row fingerprints to catch changes totals miss.',
        'Drill down from a failed check to the keys that differ.',
    ],
    'why': '<p>Every Calder Mutual load reported success. Finance still found the premium figures did not match the payment system, and nobody could say which day had gone wrong. The framework knew it had run, but not what it had done or whether the result matched the source.</p>'
           '<p>The lab loads five days of payments with four planted faults: a dropped row, a lost digit, a row loaded twice and two amounts swapped. The loader\'s own balance catches two days. Counts catch two, sums three. A fingerprint of the rows catches all four, and a key-level drill-down names the exact payment in each case.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Finance Data Analyst'],
    'outcomes': ['An audit table design.', 'A three-level reconciliation.', 'A drill-down for investigations.'],
    'concepts': {
        'simple': ul(
            '<strong>Audit table</strong>: one row per load run saying what it did: rows read, written, rejected, times and status.',
            '<strong>Balance</strong>: the check that rows read equal rows written plus rows rejected.',
            '<strong>Reconciliation</strong>: comparing source and target to prove they agree.',
            '<strong>Control totals</strong>: counts and sums compared per business day or batch.',
            '<strong>Fingerprint</strong>: a value computed from all rows that changes if any row changes.'),
        'intermediate': '''
<p><strong>What an audit row holds.</strong> Run id, dataset, metadata version, business date, start and end times, rows read, written, rejected and quarantined, watermark before and after, status and error message. It is written by the framework, not by each pipeline, so every dataset gets the same audit for free.</p>
<p><strong>The balance checks the loader against itself.</strong> If 5 rows were read and only 4 written with none rejected, a row vanished inside the loader (day 2). If 6 were written from 5 read, something was written twice (day 4). The balance needs nothing but the audit row, so it is cheap to check on every run.</p>
<p><strong>What the balance cannot see.</strong> A loader that reads 3 and writes 3 can still write wrong values (day 3, a lost digit) or the right values against the wrong keys (day 5). And if the loader read the wrong data in the first place, its balance is perfect. Comparing with the source is the only proof.</p>''',
        'advanced': '''
<p><strong>Totals per business day.</strong> Count and sum of amount, grouped by business date, computed separately on source and target. Group by the date the business uses, not the load date, so late arrivals do not create false differences. Sums catch the lost digit; counts do not.</p>
<p><strong>Totals can balance by accident.</strong> On day 5 two amounts were swapped between payments: count and sum are identical, yet two customers have the wrong balance. A fingerprint built from key and value of every row catches it. The lab hashes each <code>key|amount</code>, takes the first 8 bytes as a number and adds them up modulo 2<sup>64</sup>. Addition does not depend on order, so source and target can compute it separately, in any order, even in different databases.</p>
<p><strong>Drill down only where needed.</strong> Comparing every key every day is expensive across systems. Compare totals and fingerprints per day first; for the days that differ, fetch keys and values and compare them. In the lab, four lines name every fault: Y203 missing, Y301 at 1200 instead of 12000, Y402 twice, Y501 and Y502 swapped.</p>''',
        'architect': '''
<p><strong>Reconciliation is metadata too.</strong> For each dataset: the business date column, the measures to sum, the key, the fingerprint columns, the tolerance (zero for money, perhaps a small one for floating point), and the schedule. The framework runs it after every load and stores the results next to the audit rows.</p>
<p><strong>Compute on each side, compare in the middle.</strong> Source and target systems each compute counts, sums and fingerprints per day and return a few numbers. Only differing days move detailed rows. This keeps reconciliation affordable even across networks and different database engines. Check that both sides hash the same text: formatting of decimals and dates must be agreed.</p>
<p><strong>Audit trails for auditors.</strong> Regulated firms must show who loaded what and when, and that data was not altered. Keep audit and reconciliation results append-only, retain them as long as the data they describe, and link each run to the metadata version and code version used.</p>
<p><strong>Where to reconcile.</strong> At each hop where data can be lost: source to raw, raw to curated, curated to reports. A report figure that matches curated data which does not match source proves nothing. End-to-end reconciliation against the system of record is the check finance cares about.</p>''',
    },
    'diagrams': [
        {'id': 'levels', 'title': 'Three levels, increasing cost and power',
         'caption': 'From the lab: days caught out of four faulty days.',
         'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="rc-t rc-d" class="dg">
<title id="rc-t">Levels of reconciliation</title>
<desc id="rc-d">The loader balance needs only the audit row and catches 2 of 4 faulty days. Counts and sums per day compare with the source and catch 3. Fingerprints of key and value catch all 4. A key-level drill-down then names each difference.</desc>
<rect class="dg-box" x="10" y="40" width="140" height="90" rx="6"/><rect class="dg-box" x="170" y="40" width="140" height="90" rx="6"/><rect class="dg-acc" x="330" y="40" width="140" height="90" rx="6"/><rect class="dg-box" x="490" y="40" width="140" height="90" rx="6"/>
<g class="dg-line"><line x1="150" y1="85" x2="170" y2="85"/><line x1="310" y1="85" x2="330" y2="85"/><line x1="470" y1="85" x2="490" y2="85"/></g>
<g class="dg-txt"><text x="22" y="64">loader balance</text><text x="182" y="64">count and sum</text><text x="342" y="64">fingerprint</text><text x="502" y="64">drill-down</text></g>
<g class="dg-mut"><text x="22" y="88">audit row only</text><text x="22" y="112">caught 2 of 4</text><text x="182" y="88">per business day</text><text x="182" y="112">caught 3 of 4</text><text x="342" y="88">key and value</text><text x="342" y="112">caught 4 of 4</text><text x="502" y="88">differing days</text><text x="502" y="112">names the keys</text></g>
<g class="dg-mut"><text x="10" y="160">cheap</text><text x="560" y="160">expensive</text></g></svg>'''},
        {'id': 'faults', 'title': 'Four faults and what saw them',
         'caption': 'From the lab. Day 5 balances on every total.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="rf-t rf-d" class="dg">
<title id="rf-t">Faults against checks</title>
<desc id="rf-d">Day 2, row dropped: balance, count, sum and fingerprint all differ. Day 3, lost digit: only sum and fingerprint differ. Day 4, row loaded twice: all differ. Day 5, amounts swapped: only the fingerprint differs.</desc>
<g class="dg-txt"><text x="10" y="26">day and fault</text><text x="300" y="26">balance</text><text x="385" y="26">count</text><text x="460" y="26">sum</text><text x="525" y="26">fingerprint</text></g>
<g class="dg-mut"><text x="10" y="60">d2: row dropped</text><text x="10" y="100">d3: digit lost</text><text x="10" y="140">d4: row loaded twice</text><text x="10" y="180">d5: amounts swapped</text></g>
<rect class="dg-warn" x="300" y="44" width="56" height="24" rx="3"/><rect class="dg-warn" x="380" y="44" width="56" height="24" rx="3"/><rect class="dg-warn" x="455" y="44" width="56" height="24" rx="3"/><rect class="dg-warn" x="535" y="44" width="56" height="24" rx="3"/>
<rect class="dg-box" x="300" y="84" width="56" height="24" rx="3"/><rect class="dg-box" x="380" y="84" width="56" height="24" rx="3"/><rect class="dg-warn" x="455" y="84" width="56" height="24" rx="3"/><rect class="dg-warn" x="535" y="84" width="56" height="24" rx="3"/>
<rect class="dg-warn" x="300" y="124" width="56" height="24" rx="3"/><rect class="dg-warn" x="380" y="124" width="56" height="24" rx="3"/><rect class="dg-warn" x="455" y="124" width="56" height="24" rx="3"/><rect class="dg-warn" x="535" y="124" width="56" height="24" rx="3"/>
<rect class="dg-box" x="300" y="164" width="56" height="24" rx="3"/><rect class="dg-box" x="380" y="164" width="56" height="24" rx="3"/><rect class="dg-box" x="455" y="164" width="56" height="24" rx="3"/><rect class="dg-warn" x="535" y="164" width="56" height="24" rx="3"/>
<g class="dg-txt"><text x="312" y="61">diff</text><text x="392" y="61">diff</text><text x="467" y="61">diff</text><text x="547" y="61">diff</text><text x="316" y="101">ok</text><text x="396" y="101">ok</text><text x="467" y="101">diff</text><text x="547" y="101">diff</text><text x="312" y="141">diff</text><text x="392" y="141">diff</text><text x="467" y="141">diff</text><text x="547" y="141">diff</text><text x="316" y="181">ok</text><text x="396" y="181">ok</text><text x="471" y="181">ok</text><text x="547" y="181">diff</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Find four planted load faults with three levels of reconciliation and name each one by key.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>data.py</code>: the source, the faults and the loader\'s audit numbers.',
            '<strong>Run</strong> <code>python recon_lab.py</code>. Which check first catches each faulty day?',
            '<strong>Explain day 5</strong>: why do count and sum agree?',
            '<strong>Add a fault</strong>: a payment moved from d3 to d4. Which checks see it, and on which days?',
            '<strong>Change the fingerprint</strong> to hash only the key. Which day is no longer caught?',
            '<strong>Write the SQL</strong> that computes count and sum per business day on both sides.',
        ],
        'code': [
            tested('recon.py: balance, totals, fingerprint, drill-down', 'recon/recon.py'),
            tested('data.py: source, faults, audit', 'recon/data.py'),
            tested('recon_lab.py', 'recon/recon_lab.py', 'recon/recon_lab'),
            tested('test_recon.py', 'recon/test_recon.py'),
        ],
        'verify': ul('Balance catches d2 and d4.', 'Sum catches d2, d3, d4; count only d2 and d4.', 'Fingerprint catches all four; drill-down names Y203, Y301, Y402, Y501 and Y502.'),
        'extend': ul('Store results in a reconciliation table with run id and metadata version.', 'Compute the fingerprint in SQL on a database that offers a hash function.'),
    },
    'scenarios': [
        {'id': 'sc-success', 'title': 'Every run succeeded; the totals did not match', 'industry': 'Insurance', 'kind': 'Reconciliation', 'context': 'Loads reported success but no counts.', 'architecture': 'Framework with a status-only run log.', 'volume': 'Illustrative.',
         'problem': 'Finance found premium totals below the payment system\'s.', 'symptoms': ul('No record of rows read or written.', 'No way to tell which day was wrong.'), 'impact': 'Weeks of manual comparison.',
         'investigation': ol('Compared monthly totals.', 'Narrowed by day manually.'), 'root_cause': 'Audit recorded status only; nothing compared with the source.', 'mitigation': 'Manual comparison per day.',
         'solution': 'The audit table records read, written and rejected counts per run; a reconciliation compares counts, sums and fingerprints per business day after each load and drills down where they differ.',
         'steps': ol('Extend the audit table.', 'Add balance checks.', 'Reconcile per day.', 'Drill down automatically.'), 'code': snippet('Totals per business day', '''SELECT business_date, count(*) AS row_count, sum(amount_pence) AS total_pence
FROM payments
WHERE business_date BETWEEN :from_date AND :to_date
GROUP BY business_date
ORDER BY business_date;'''),
         'alternatives': ul('A reconciliation tool from a vendor.'), 'tradeoffs': 'An extra query per load.', 'validation': 'Plant a fault and see it caught.', 'monitoring': 'Days with differences.',
         'interview': '"Success meant the job ended, not that the data was right."'},
        {'id': 'sc-swap', 'title': 'Totals that balanced by accident', 'industry': 'Banking', 'kind': 'Fingerprint', 'context': 'Counts and sums matched every day.', 'architecture': 'Daily control totals.', 'volume': 'Illustrative.',
         'problem': 'Customers complained of wrong balances.', 'symptoms': ul('Two accounts with each other\'s amounts.'), 'impact': 'Complaints and corrections.',
         'investigation': ol('Found a join on a non-unique key that swapped values.'), 'root_cause': 'Totals cannot see values moved between keys.', 'mitigation': 'Corrected the join.',
         'solution': 'A fingerprint of key and value per business day was added to the reconciliation.',
         'steps': ol('Agree formatting of key and value.', 'Compute fingerprints on each side.', 'Drill down on difference.'), 'code': tested('Fingerprint', 'recon/recon.py'),
         'alternatives': ul('Full key comparison nightly.'), 'tradeoffs': 'More computation on each side.', 'validation': 'Swap test caught.', 'monitoring': 'Fingerprint differences.',
         'interview': '"The sum was right and two customers were wrong."'},
        {'id': 'sc-hop', 'title': 'The report matched the warehouse, not the bank', 'industry': 'Insurance', 'kind': 'End to end', 'context': 'Reconciliation ran from curated tables to reports.', 'architecture': 'Three layers.', 'volume': 'Illustrative.',
         'problem': 'Reports and warehouse agreed; both disagreed with the system of record.', 'symptoms': ul('Raw layer already short.'), 'impact': 'False confidence.',
         'investigation': ol('Reconciled each hop.'), 'root_cause': 'No check between source and raw.', 'mitigation': 'Reloaded the raw layer.',
         'solution': 'Reconciliation at each hop, and an end-to-end check against the system of record for finance measures.',
         'steps': ol('List hops.', 'Reconcile each.', 'End-to-end for key measures.'), 'code': tested('Per-day checks', 'recon/recon_lab.py'),
         'alternatives': ul('Control totals sent by the source.'), 'tradeoffs': 'Access to source systems.', 'validation': 'Plant a fault at each hop.', 'monitoring': 'Differences by hop.',
         'interview': '"Matching the wrong thing proves nothing."'},
    ],
    'questions': [
        Q(1, 'E', 'audit', 'Conceptual', 'What should an audit table record for each load run?', 'What happened.', 'Run id, dataset, metadata and code version, business date, start and end, rows read, written, rejected and quarantined, watermark before and after, status and error.', 'Evidence of what was done.', 'Lineage events per run.', 'Status only.', 'Record what, not just whether.'),
        Q(2, 'E', 'balance', 'Multiple choice', 'A load read 5 rows, wrote 4 and rejected 0. What does that show?', 'Arithmetic.', 'A row was lost inside the loader: read should equal written plus rejected.', 'The balance fails.', 'None.', 'Ignoring it because the run succeeded.', 'Read = written + rejected.', '#lab',
          options=['A row was lost inside the loader', 'Everything is fine', 'The source has a duplicate', 'The watermark is wrong'], answer=0),
        Q(3, 'E', 'recon', 'Conceptual', 'Why is the loader\'s balance not enough?', 'Self-check.', 'It compares the loader with itself. Wrong values, swapped values or reading the wrong data all balance. Only comparing with the source proves the copy is right.', 'Independent evidence is needed.', 'Control totals from the source.', 'Trusting self-reported numbers.', 'Compare with the source.'),
        Q(4, 'E', 'business-date', 'Conceptual', 'Why reconcile by business date rather than load date?', 'Late arrivals.', 'The source groups by business date. Late rows loaded on another day would create false differences by load date and hide real ones.', 'Compare like with like.', 'Both, for different purposes.', 'Grouping by load time.', 'Group the way the business does.'),
        Q(5, 'I', 'sql', 'SQL', 'Write a query comparing daily counts and sums between src_payments and tgt_payments (business_date, amount_pence), returning only days that differ.', 'Aggregate then join.', 'WITH s AS (SELECT business_date, count(*) c, sum(amount_pence) t FROM src_payments GROUP BY business_date),\n     g AS (SELECT business_date, count(*) c, sum(amount_pence) t FROM tgt_payments GROUP BY business_date)\nSELECT s.business_date, s.c, g.c, s.t, g.t\nFROM s LEFT JOIN g ON g.business_date = s.business_date\nWHERE g.c IS NULL OR s.c <> g.c OR s.t <> g.t;', 'Aggregate first, compare few rows.', 'FULL OUTER JOIN to catch extra days.', 'Joining row-level tables across systems.', 'Totals per day, then compare.', '#lab',
          output='With the lab data: d2 (5 vs 4 rows), d3 (19400 vs 8600) and d4 (5 vs 6 rows). d5 does not appear.'),
        Q(6, 'I', 'coding', 'Coding', 'Write an order-independent fingerprint of (key, amount) rows using SHA-256, summing the first 8 bytes of each hash modulo 2**64.', 'Sum of hashes.', "import hashlib\n\ndef fingerprint(rows):\n    total = 0\n    for key, amount in rows:\n        h = hashlib.sha256(f'{key}|{amount}'.encode()).digest()\n        total += int.from_bytes(h[:8], 'big')\n    return total % 2 ** 64", 'Addition ignores order.', 'XOR of hashes (but duplicates cancel).', 'Hashing the concatenated file, which depends on order.', 'Order-free fingerprint.', '#lab',
          output="fingerprint([('Y501', 15000), ('Y502', 2500)]) differs from fingerprint([('Y501', 2500), ('Y502', 15000)]); reversing the rows gives the same value."),
        Q(7, 'I', 'xor', 'Debugging', 'A colleague uses XOR instead of a sum to combine row hashes, and a duplicated row went unnoticed. Why?', 'Self-cancel.', 'XOR of a value with itself is zero, so a row present twice cancels out and the fingerprint equals the one without it. Summing counts it twice.', 'Duplicates must change the result.', 'Count alongside the fingerprint.', 'Using XOR for multisets.', 'Sum, not XOR.', '#lab'),
        Q(8, 'I', 'drill', 'Scenario', 'Why not compare every key every day instead of totals?', 'Cost.', 'Moving every key and value across systems daily is expensive. Totals and fingerprints reduce each day to a few numbers; detailed comparison only for days that differ.', 'Cheap first, detailed when needed.', 'Full comparison weekly.', 'Comparing everything always.', 'Narrow before you drill.', '#lab'),
        Q(9, 'A', 'format', 'Scenario', 'Source and target fingerprints differ every day although data looks identical. What do you check?', 'Text formatting.', 'That both sides hash the same text: decimal places, number formatting, date formats, trailing spaces, case and character encoding. Agree a canonical format in metadata.', 'Hashes are exact.', 'Compare numeric totals first.', 'Assuming formatting is identical.', 'Canonical text before hashing.', '#concepts'),
        Q(10, 'A', 'metadata', 'Architecture design', 'Which reconciliation settings belong in dataset metadata?', 'Per dataset.', 'Business date column, key, measures to sum, fingerprint columns and format, tolerance, schedule, and the hop (source to raw, raw to curated).', 'One engine, many datasets.', 'Per-dataset scripts.', 'Hard-coding measures in code.', 'Reconciliation is metadata.', '#concepts'),
        Q(11, 'A', 'tolerance', 'Scenario', 'When is a non-zero tolerance acceptable in reconciliation?', 'Floating point.', 'For floating-point measures where rounding differs by engine, or for streaming windows still receiving late data. Never for money stored as exact units; store pence or decimals instead.', 'Exact for money.', 'Compare in integer units.', 'Tolerating money differences.', 'Exact money, documented tolerances.', '#concepts'),
        Q(12, 'A', 'auditors', 'Scenario', 'An auditor asks you to prove that last March\'s report used complete data. What do you show?', 'Records.', 'The audit rows for each load feeding the report with counts and balances, reconciliation results per business day against the system of record, and the metadata and code versions used, all from append-only storage.', 'Evidence, retained.', 'Lineage graph to the report.', 'Re-running checks today on changed data.', 'Keep evidence as long as the data.', '#concepts'),
        Q(13, 'X', 'hops', 'Architecture design', 'Design reconciliation for a source, raw, curated and reporting chain.', 'Each hop plus end to end.', 'Balance per load, totals and fingerprints for source to raw and raw to curated, measure totals for curated to report, and an end-to-end check of key measures against the system of record. Store results with run ids and alert on differences.', 'Find where loss happens.', 'End to end only.', 'Checking only the last hop.', 'Every hop and the whole chain.', '#concepts'),
        Q(14, 'X', 'streaming', 'Open-ended', 'How would you reconcile a streaming pipeline?', 'Windows.', 'Reconcile closed windows (for example hourly) once late data has settled, using counts, sums and fingerprints per window and partition offsets. Compare with the source topic\'s offsets for completeness.', 'Wait for windows to close.', 'Batch reconciliation of the sink.', 'Reconciling open windows.', 'Reconcile settled windows.', '#concepts'),
        Q(15, 'X', 'fix', 'Scenario', 'Reconciliation found a missing day last month. What do you do?', 'Repair and prove.', 'Drill down to the keys, reload the range idempotently, rerun reconciliation for that day, record the incident and its cause in the audit trail, and notify consumers of affected reports.', 'Fix, prove, communicate.', 'Full reload.', 'Patching totals by hand.', 'Reload, reconcile, record.', '#concepts'),
    ],
    'mistakes': [
        M('Status-only audit', 'Success is all we check.', 'Cannot tell what a run did.', 'Counts, versions, watermarks per run.', 'None.'),
        M('Trusting the loader\'s balance', 'Numbers balance.', 'Wrong values go unnoticed.', 'Compare with the source.', 'Quick daily check.'),
        M('Counts only', 'Cheap.', 'Changed values missed.', 'Sums and fingerprints.', 'Very large, low-risk tables.'),
        M('XOR fingerprints', 'Simple.', 'Duplicates cancel.', 'Sum of hashes plus counts.', 'Sets without duplicates.')],
    'decision': {'intro': 'Which reconciliation level?', 'rows': [
        ('Every run', 'Loader balance', 'Free from the audit row.'),
        ('Every load', 'Counts and sums per business day', 'Cheap and catches most faults.'),
        ('Money and customer data', 'Add fingerprints', 'Totals can balance by accident.'),
        ('A day differs', 'Key drill-down', 'Names the faulty rows.'),
        ('Finance reporting', 'End to end against the system of record', 'The check that matters.')]},
    'assessment': {
        'quiz': [
            Z('Balance', 'Which days did the loader balance catch?', ['d2 and d4', 'd3 and d5', 'All four', 'None'], 'Lost and doubled rows.'),
            Z('Swap', 'Which check alone caught day 5?', ['Fingerprint', 'Count', 'Sum', 'Balance'], 'Swapped values.'),
            Z('Digit', 'Which checks caught the lost digit?', ['Sum and fingerprint', 'Count and balance', 'Count only', 'None'], 'Value changed, count did not.'),
            Z('Order', 'Why does the lab fingerprint not depend on order?', ['It adds per-row hashes', 'It sorts by date', 'It uses XOR', 'It hashes the file'], 'Addition is order-free.'),
            Z('Drill', 'What did the drill-down report for day 4?', ['Y402 appears 2 times', 'Y203 missing', 'Y301 amount changed', 'Nothing'], 'Loaded twice.'),
            Z('Group', 'Reconcile totals by which date?', ['Business date', 'Load date', 'File date', 'Today'], 'Like with like.')],
        'assignment': '<p>For a dataset you know, design the audit row and the reconciliation metadata. Implement counts, sums and fingerprints per business day on two copies, plant four different faults, and show which check catches each and the drill-down output.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: audit design 2, reconciliation metadata 2, working checks 3, fault analysis 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Audit: what each run read, wrote, rejected.', 'Balance: read = written + rejected.', 'Counts and sums per business day.', 'Fingerprints catch values moved between keys.', 'Drill down only where totals differ.'],
        'terms': [('Audit table', 'One row per run.'), ('Balance', 'Loader self-check.'), ('Control totals', 'Counts and sums.'), ('Fingerprint', 'Order-free hash of rows.'), ('Drill-down', 'Key comparison for differing days.')],
        'configs': [('business_date', 'per dataset', 'Grouping column'), ('tolerance', 'zero for money', 'Documented'), ('fingerprint_cols', 'key and values', 'Canonical format')],
        'practices': ['Keep audit append-only.', 'Reconcile every hop and end to end.', 'Store money as exact units.'],
        'talking': ['Success meant the job ended, not that the data was right.', 'The sum was right and two customers were wrong.', 'Matching the wrong thing proves nothing.']},
    'references': [
        {'title': 'PostgreSQL: aggregate functions', 'url': 'https://www.postgresql.org/docs/current/functions-aggregate.html', 'version': 'current', 'note': 'count, sum and grouping used for control totals.'},
        {'title': 'Python hashlib', 'url': 'https://docs.python.org/3/library/hashlib.html', 'version': '3.x', 'note': 'SHA-256 used for fingerprints.'},
        {'title': 'OpenLineage', 'url': 'https://openlineage.io/', 'version': 'current', 'note': 'A standard for recording runs, inputs and outputs.'}],
}
