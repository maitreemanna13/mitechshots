"""Chapter: Modernising ETL (Module 12).

Original explanations, examples and diagrams. Tested code: tools/course_code/etl_modern (Python standard library and
SQLite). Spark and Delta equivalents are shown as untested snippets. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'etl-modernisation',
    'title': 'Modernising ETL: From Cursor Loops to Set-Based, Idempotent Pipelines',
    'description': 'Rewriting row-by-row procedures as set-based, idempotent SQL, proving equivalence, '
                   'and choosing what to rewrite, convert or retire.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10, SQLite 3.24+ (upsert). Delta MERGE and Lakeflow equivalents as of 2026-12-16, untested here.',
    'lab_minutes': 40,
    'prerequisites': ['Parallel runs and data reconciliation (this module).', 'Assessing a legacy data platform (this module).'],
    'objectives': [
        'Recognise legacy ETL patterns that do not translate: cursor loops, running totals, append-only reruns.',
        'Rewrite row-by-row logic as set-based SQL.',
        'Make jobs idempotent so a rerun after failure changes nothing.',
        'Prove equivalence between old and new jobs before switching.',
        'Choose between automated conversion, rewrite and retirement per job.',
    ],
    'why': '<p>Calder Mutual\'s nightly balance job is a PL/SQL cursor loop. It sends three statements for every staging row, and the operations team has a rule: never rerun it after a failure, fix the data by hand.</p>'
           '<p>The lab runs the same job both ways on 3,000 and then 1,000 transactions. The cursor loop sends 9,001 and 3,001 statements; the set-based rewrite sends 3 each time. After two days, all 400 policy balances are identical. When day 2 is rerun after a failure, the cursor loop writes 1,000 duplicate ledger rows and corrupts 368 balances: one policy shows 1,586.62 instead of 980.63. The rewrite leaves every balance unchanged.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Migration Lead'],
    'outcomes': ['A set-based rewrite.', 'An idempotency test.', 'An equivalence proof.'],
    'concepts': {
        'simple': ul(
            '<strong>Row by row</strong>: a loop that reads one row and updates one row at a time. Slow on any engine, and very slow on Spark.',
            '<strong>Set-based</strong>: one statement describes the result for all rows (INSERT … SELECT, MERGE).',
            '<strong>Idempotent</strong>: running a job twice gives the same result as running it once.',
            '<strong>Equivalence</strong>: old and new jobs produce the same output from the same input.'),
        'intermediate': '''
<p><strong>Patterns to replace.</strong> Cursor loops become joins and aggregations. Running totals updated in place (<code>balance := balance + amount</code>) become recomputation from a keyed ledger, or window functions. Temporary tables reused between steps become views or staged tables with clear ownership. Sequence-generated keys become deterministic or identity keys; DECODE and NVL become CASE and COALESCE.</p>
<p><strong>Idempotency patterns.</strong> Load facts by a natural or transaction key with insert-if-absent; recompute derived values from facts for the affected keys; overwrite whole partitions for a batch date; and record what each run processed. In the lab, the ledger is keyed by txn_id and balances are recomputed for touched policies.</p>''',
        'advanced': '''
<p><strong>Prove equivalence, then switch.</strong> Run both jobs on the same inputs, including awkward days: late data, refunds, corrections, empty batches. Compare outputs with the reconciliation layers from the previous chapter. The lab compares 400 balances and last dates with a half-cent tolerance.</p>
<p><strong>On Databricks.</strong> The same rewrite is a Delta <code>MERGE</code> keyed on the transaction ID, followed by a recompute of affected aggregates, or a Lakeflow declarative pipeline with a streaming table and a materialised view. Partition overwrite with <code>replaceWhere</code> suits whole-day reloads.</p>
<p><strong>Conversion tools.</strong> Tools convert syntax (PL/SQL to Spark SQL, Informatica mappings to code), but they convert loops into loops. Use them for volume, then refactor the hot paths by hand: the 10% of jobs that use most of the time and cause most incidents.</p>''',
        'architect': '''
<p><strong>Triage every job.</strong> Retire idle ones (the assessment chapter found 28 of 60 scripts idle); convert simple ones automatically; rewrite complex, high-value ones; and rebuild orchestration rather than porting schedulers job by job.</p>
<p><strong>Change the contract carefully.</strong> A set-based rewrite can change ordering, rounding and tie-breaks. Record each difference, decide it with the owner, and test for it.</p>
<p><strong>Design for reruns from day one.</strong> Every modern job should be safe to rerun for any batch date. That single property removes most manual operations runbooks.</p>''',
    },
    'diagrams': [
        {'id': 'stmts', 'title': 'Statements per batch',
         'caption': 'From the lab: 3 statements per row against 3 per batch.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="st-t st-d" class="dg">
<title id="st-t">Statements per batch</title>
<desc id="st-d">For 3,000 rows the cursor loop sends 9,001 statements, the set-based job 3. For 1,000 rows, 3,001 against 3.</desc>
<g class="dg-mut"><text x="10" y="44">cursor loop, 3,000 rows</text><text x="10" y="84">set-based, 3,000 rows</text><text x="10" y="124">cursor loop, 1,000 rows</text><text x="10" y="164">set-based, 1,000 rows</text></g>
<rect class="dg-warn" x="200" y="30" width="400" height="20"/><rect class="dg-acc" x="200" y="70" width="2" height="20"/><rect class="dg-warn" x="200" y="110" width="133" height="20"/><rect class="dg-acc" x="200" y="150" width="2" height="20"/>
<g class="dg-txt"><text x="540" y="25">9,001</text><text x="210" y="86">3</text><text x="340" y="126">3,001</text><text x="210" y="166">3</text></g></svg>'''},
        {'id': 'rerun', 'title': 'What a rerun does',
         'caption': 'Rerunning day 2: append and add, against insert-if-absent and recompute.',
         'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="rr-t rr-d" class="dg">
<title id="rr-t">Rerun behaviour</title>
<desc id="rr-d">The cursor loop appends 1,000 duplicate ledger rows and adds amounts again, corrupting 368 balances. The set-based job ignores existing transaction keys and recomputes balances, leaving 0 wrong.</desc>
<rect class="dg-warn" x="10" y="20" width="300" height="120" rx="6"/><rect class="dg-acc" x="330" y="20" width="300" height="120" rx="6"/>
<g class="dg-txt"><text x="20" y="45">cursor loop</text><text x="340" y="45">set-based, keyed</text></g>
<g class="dg-mut"><text x="20" y="72">ledger: 5,000 rows (1,000 duplicates)</text><text x="20" y="96">balance := balance + amount</text><text x="20" y="120">368 balances wrong</text>
<text x="340" y="72">ledger: 4,000 rows</text><text x="340" y="96">insert if absent, recompute</text><text x="340" y="120">0 balances wrong</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Compare a cursor-loop job with its set-based, idempotent rewrite.',
        'setup': '<p>Python 3.10 or later; standard library only (sqlite3 with upsert support, SQLite 3.24 or later).</p>',
        'steps': [
            '<strong>Run</strong> <code>python etl_lab.py</code>. Where exactly does the legacy job double-count?',
            '<strong>Time</strong> both jobs with 100,000 rows using <code>time.perf_counter</code>. How does the gap grow?',
            '<strong>Make</strong> the cursor loop idempotent without changing its row-by-row shape. What did it take?',
            '<strong>Add</strong> a correction batch that reverses one earlier transaction. Do both jobs agree?',
            '<strong>Rewrite</strong> <code>modern_set</code> as a Delta MERGE (on paper, or on a free Databricks workspace).',
            '<strong>List</strong> three jobs in your estate that are unsafe to rerun.',
        ],
        'code': [
            tested('etl.py: cursor loop and set-based rewrite', 'etl_modern/etl.py'),
            tested('etl_lab.py', 'etl_modern/etl_lab.py', 'etl_modern/etl_lab'),
            tested('test_etl.py', 'etl_modern/test_etl.py'),
            snippet('Delta MERGE equivalent (untested)', '''MERGE INTO ledger t
USING (SELECT txn_id, policy, txn_date,
              CASE kind WHEN 'premium' THEN amount ELSE -amount END AS signed
       FROM stg_txn) s
ON t.txn_id = s.txn_id
WHEN NOT MATCHED THEN INSERT *;

MERGE INTO balance t
USING (SELECT policy, round(sum(signed), 2) AS amount, max(txn_date) AS last_txn
       FROM ledger WHERE policy IN (SELECT policy FROM stg_txn) GROUP BY policy) s
ON t.policy = s.policy
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;''', 'sql'),
        ],
        'verify': ul('9,001 against 3 statements for 3,000 rows.', '0 of 400 balances differ after two clean days.', 'Rerun: legacy 368 wrong, rewrite 0.'),
        'extend': ul('Add a run log table recording batch IDs processed.', 'Partition the ledger by date and overwrite a day atomically.'),
    },
    'scenarios': [
        {'id': 'sc-norerun', 'title': 'The job nobody may rerun', 'industry': 'Insurance', 'kind': 'Idempotency', 'context': 'PL/SQL balance job.', 'architecture': 'Oracle batch.', 'volume': 'Illustrative.',
         'problem': 'Failures fixed by hand.', 'symptoms': ul('Manual runbooks.', 'Occasional double counts.'), 'impact': 'Operational risk.',
         'investigation': ol('Read the procedure.'), 'root_cause': 'Running totals updated in place.', 'mitigation': 'Manual checks.',
         'solution': 'Keyed ledger and recomputed balances; reruns become safe.',
         'steps': ol('Key facts.', 'Recompute derived values.', 'Test reruns.'), 'code': snippet('Test', '''run(job, [day1, day2, day2]) == run(job, [day1, day2])''', 'python'),
         'alternatives': ul('Partition overwrite.'), 'tradeoffs': 'Recompute cost.', 'validation': 'Rerun test.', 'monitoring': 'Duplicate keys.',
         'interview': '"Design every job to be rerun."'},
        {'id': 'sc-converted', 'title': 'Converted, but still slow', 'industry': 'Banking', 'kind': 'Conversion', 'context': 'Tool converted PL/SQL to PySpark.', 'architecture': 'Databricks.', 'volume': 'Millions of rows.',
         'problem': 'Jobs slower than on Oracle.', 'symptoms': ul('collect() and loops in driver.'), 'impact': 'Missed SLAs.',
         'investigation': ol('Profiled jobs.'), 'root_cause': 'Loops converted into loops.', 'mitigation': 'Bigger clusters.',
         'solution': 'Rewrite hot paths set-based; keep tool output for simple jobs.',
         'steps': ol('Rank by runtime.', 'Rewrite top 10%.', 'Prove equivalence.'), 'code': snippet('Smell', '''for row in df.collect():   # row-by-row on the driver: rewrite as a join or MERGE''', 'python'),
         'alternatives': ul('Different tool.'), 'tradeoffs': 'Manual effort.', 'validation': 'Runtime and reconciliation.', 'monitoring': 'Job durations.',
         'interview': '"Tools convert loops into loops."'},
        {'id': 'sc-ties', 'title': 'Same logic, different rows', 'industry': 'Retail', 'kind': 'Equivalence', 'context': 'Deduplication rewritten with window functions.', 'architecture': 'Spark SQL.', 'volume': 'Illustrative.',
         'problem': 'Different rows kept on ties.', 'symptoms': ul('Small reconciliation differences.'), 'impact': 'User distrust.',
         'investigation': ol('Compared tie cases.'), 'root_cause': 'Cursor order implied a tie-break.', 'mitigation': 'Added explicit order.',
         'solution': 'Make tie-breaks explicit and agree them with owners.',
         'steps': ol('Find ties.', 'Agree rule.', 'Test.'), 'code': snippet('Explicit', '''row_number() OVER (PARTITION BY customer_id ORDER BY updated_at DESC, source_rank, record_id)''', 'sql'),
         'alternatives': ul('Keep all with flags.'), 'tradeoffs': 'None.', 'validation': 'Tie tests.', 'monitoring': 'Duplicate checks.',
         'interview': '"Make implicit order explicit."'},
    ],
    'questions': [
        Q(1, 'E', 'set', 'Conceptual', 'What is set-based processing?', 'All rows.', 'One statement describes the result for all rows, instead of looping row by row.', 'Performance.', 'Vectorised code.', 'Loops.', 'One statement for all rows.'),
        Q(2, 'E', 'idem', 'Multiple choice', 'Which job is idempotent?', 'Twice equals once.', 'Insert by key if absent, then recompute balances from the ledger.', 'Safety.', 'Partition overwrite.', 'balance + amount.', 'Keyed insert and recompute.', '#lab',
          options=['Keyed insert and recompute', 'balance := balance + amount', 'Append to ledger', 'Truncate target only on Mondays'], answer=0),
        Q(3, 'E', 'decode', 'Conceptual', 'What do DECODE and NVL become?', 'Standard SQL.', 'CASE and COALESCE.', 'Portability.', 'UDFs.', 'Leaving vendor functions.', 'CASE, COALESCE.'),
        Q(4, 'E', 'loop', 'Conceptual', 'Why are cursor loops worse on Spark than on Oracle?', 'Distribution.', 'Each row is a round trip or a driver operation; Spark is built for parallel set operations.', 'Engine fit.', 'Pandas UDFs.', 'Bigger clusters.', 'Built for sets.'),
        Q(5, 'I', 'sql', 'SQL', 'Recompute balances for policies in today\'s staging.', 'Group by.', "INSERT INTO balance (policy, amount, last_txn)\nSELECT policy, round(sum(signed), 2), max(txn_date) FROM ledger\nWHERE policy IN (SELECT policy FROM stg_txn) GROUP BY policy\nON CONFLICT (policy) DO UPDATE SET amount = excluded.amount, last_txn = excluded.last_txn", 'Idempotent.', 'MERGE.', 'Adding increments.', 'Recompute, upsert.', '#lab',
          output='Running it twice leaves all balances unchanged.'),
        Q(6, 'I', 'rerun', 'Debugging', 'Balances are too high after a rerun. Why?', 'Increments.', 'The job adds amounts to the existing balance and appends ledger rows, so a rerun applies them twice.', 'Diagnosis.', 'Run log.', 'Blaming data.', 'Non-idempotent increments.', '#lab'),
        Q(7, 'I', 'equiv', 'Scenario', 'How do you prove a rewrite is equivalent?', 'Compare.', 'Run both on the same inputs, including awkward days, and reconcile outputs with agreed tolerances.', 'Evidence.', 'Code review only.', 'Trusting tests on clean data.', 'Parallel comparison.', '#concepts'),
        Q(8, 'I', 'partition', 'Configuration', 'How do you make a daily load idempotent on Delta?', 'Overwrite.', 'Overwrite the batch date partition atomically (replaceWhere) or MERGE by key.', 'Pattern.', 'Dynamic partition overwrite.', 'Append.', 'replaceWhere or MERGE.', '#concepts'),
        Q(9, 'A', 'tools', 'Scenario', 'A tool converts 2,000 procedures. What next?', 'Hot paths.', 'Rank by runtime and incidents; rewrite the top 10% set-based; accept tool output for simple jobs after reconciliation.', 'Focus.', 'Rewrite all.', 'Accepting all.', 'Rewrite hot paths.', '#concepts'),
        Q(10, 'A', 'ties', 'Scenario', 'The rewrite keeps different rows on ties. Fix?', 'Order.', 'Make the tie-break explicit (extra ORDER BY columns) and agree it with the owner.', 'Determinism.', 'Keep all.', 'Ignoring.', 'Explicit tie-breaks.', '#concepts'),
        Q(11, 'A', 'orchestration', 'Scenario', 'Port the scheduler job by job?', 'Rebuild.', 'No: rebuild orchestration around data dependencies (from the lineage graph) in the new platform.', 'Design.', 'Lift the scheduler.', 'One-to-one port.', 'Rebuild.', '#concepts'),
        Q(12, 'A', 'running', 'Scenario', 'Replace a running total updated in place.', 'Compute.', 'Window functions over a keyed fact table, or recompute affected keys from the ledger.', 'Pattern.', 'Snapshots.', 'In-place updates.', 'Window or recompute.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Plan Calder Mutual\'s ETL modernisation.', 'Triage.', 'Retire idle jobs; convert simple ones; rewrite complex, high-value jobs set-based and idempotent; rebuild orchestration from lineage; prove equivalence in parallel runs.', 'Plan.', 'Big-bang rewrite.', 'Tool only.', 'Triage, rewrite, prove.', '#lab'),
        Q(14, 'X', 'contract', 'Open-ended', 'What can change in outputs when you rewrite, and how do you handle it?', 'Semantics.', 'Ordering, rounding, tie-breaks and NULL handling; record each difference, decide with owners, and test.', 'Governance.', 'Freeze outputs.', 'Silent changes.', 'Record and decide.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Spark SQL, PySpark or Lakeflow declarative pipelines for rewritten jobs?', 'Fit.', 'SQL for set logic most teams can read; PySpark where logic needs code; declarative pipelines where incremental processing and dependencies should be managed for you.', 'Choice.', 'dbt.', 'One tool for all.', 'By job type.', '#concepts'),
    ],
    'mistakes': [
        M('Converting loops into loops', 'Fast conversion.', 'Slow jobs.', 'Rewrite hot paths.', 'Tiny jobs.'),
        M('In-place running totals', 'Familiar.', 'Unsafe reruns.', 'Recompute from facts.', 'None.'),
        M('Switching without equivalence', 'Confidence.', 'Surprises.', 'Parallel comparison.', 'Retired outputs.'),
        M('Porting schedulers', 'Less design.', 'Fragile chains.', 'Rebuild from lineage.', 'Simple estates.')],
    'decision': {'intro': 'What to do with each job?', 'rows': [
        ('Idle', 'Retire', 'No users.'),
        ('Simple, stable', 'Convert automatically', 'Volume.'),
        ('Complex, high value', 'Rewrite set-based', 'Performance.'),
        ('Unsafe to rerun', 'Make idempotent first', 'Operations.')]},
    'assessment': {
        'quiz': [
            Z('Count', 'Statements for 3,000 rows in the cursor loop?', ['9,001', '3', '3,000', '6,000'], '3 per row plus 1.'),
            Z('Set', 'Statements in the set-based job?', ['3', '1', '3,001', '400'], 'Per batch.'),
            Z('Equal', 'Balances differing after two clean days?', ['0', '368', '400', '1,000'], 'Equivalent.'),
            Z('Wrong', 'Balances wrong after the legacy rerun?', ['368', '0', '1,000', '400'], 'Double counts.'),
            Z('Ledger', 'Legacy ledger rows after rerun?', ['5,000', '4,000', '3,000', '6,000'], 'Duplicates.'),
            Z('Key', 'What makes the rewrite idempotent?', ['Keyed insert and recompute', 'Faster SQL', 'Indexes', 'Transactions alone'], 'Design.')],
        'assignment': '<p>Take one row-by-row or non-idempotent job. Rewrite it set-based and idempotent, prove equivalence on at least three batches including a correction, and show a rerun changes nothing.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: rewrite 3, idempotency 3, equivalence 2, explanation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Loops become sets.', 'Reruns must be safe.', 'Recompute, do not increment.', 'Prove equivalence.', 'Rewrite hot paths, convert the rest.', 'Explicit tie-breaks.'],
        'terms': [('Set-based', 'One statement for all rows.'), ('Idempotent', 'Twice equals once.'), ('Equivalence', 'Same outputs from same inputs.'), ('Upsert', 'Insert or update by key.'), ('Hot path', 'Jobs with most runtime or incidents.')],
        'configs': [('ledger_key', 'etl.py', 'Unique transaction key'), ('ON CONFLICT', 'modern_set', 'Upsert'), ('Counter', 'etl.py', 'Statement counting')],
        'practices': ['Rerun tests in CI.', 'Run logs.', 'Equivalence in parallel runs.', 'Rebuild orchestration.'],
        'talking': ['Design every job to be rerun.', 'Tools convert loops into loops.', 'Make implicit order explicit.']},
    'references': [
        {'title': 'SQLite UPSERT', 'url': 'https://www.sqlite.org/lang_upsert.html', 'version': '3.24+', 'note': 'Lab upsert.'},
        {'title': 'Delta Lake: MERGE INTO', 'url': 'https://docs.delta.io/delta-update/', 'version': 'current', 'note': 'Target pattern.'},
        {'title': 'Databricks: selectively overwrite data with replaceWhere', 'url': 'https://docs.databricks.com/aws/en/delta/selective-overwrite', 'version': 'current', 'note': 'Partition reloads.'}],
}
