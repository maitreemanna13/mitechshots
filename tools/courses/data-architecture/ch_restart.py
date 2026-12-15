"""Chapter: restartability, idempotency and dependency management (Module 8).

Original explanations, examples and diagrams. Tested code: tools/course_code/restart. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'restartability-idempotency',
    'title': 'Restartability, Idempotency and Dependency Management',
    'description': 'Order steps from dependency metadata, restart from checkpoints after a failure, and write partitions so '
                   'that any retry or rerun gives the same result.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 with SQLite (standard library). The patterns apply to Airflow, Dagster and warehouse loads.',
    'lab_minutes': 45,
    'prerequisites': ['Full and incremental loads, Audit tables and reconciliation (this module).'],
    'objectives': [
        'Derive a run order and parallel levels from dependency metadata, and refuse cycles.',
        'Record checkpoints per run and step so a restart repeats only unfinished work.',
        'Make writes idempotent: the same input written twice gives the same table.',
        'Explain why a partial write plus a retry duplicates rows with appends.',
        'Choose a run key (business date) that makes reruns safe and targeted.',
    ],
    'why': '<p>At 3 a.m. Calder Mutual\'s claims fact load failed because the warehouse was briefly unavailable. The on-call engineer reran the whole night\'s batch. That repeated seven finished steps, and the claims table, which had been half written before the failure, ended up with duplicate rows. The morning report was late and wrong.</p>'
           '<p>A framework that runs hundreds of datasets will see failures every night. It needs three properties: it knows the order from metadata, it remembers what finished, and every write can be repeated safely. In the lab, eight steps are ordered into five levels. A failure is restarted with two executions instead of eight. A write that failed half way leaves 6 rows with appends but the correct 4 with partition replacement, and a second full rerun leaves 10 against 4.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Platform Engineer'],
    'outcomes': ['A dependency model with cycle checks.', 'A checkpoint table design.', 'An idempotent write pattern.'],
    'concepts': {
        'simple': ul(
            '<strong>Dependency</strong>: step B needs step A\'s output, so A must finish first.',
            '<strong>Restartability</strong>: after a failure, continuing from where it stopped instead of starting again.',
            '<strong>Checkpoint</strong>: a saved record that a step finished for a given run.',
            '<strong>Idempotent</strong>: doing something twice has the same effect as doing it once.',
            '<strong>Run key</strong>: what identifies a run, usually the business date being processed.'),
        'intermediate': '''
<p><strong>Order from metadata.</strong> Each step lists the steps it depends on. Repeatedly taking every step whose dependencies are finished gives levels: steps within one level can run in parallel. In the lab, three extracts form level 0, the report is alone in level 4. If at some point no step is ready but some remain, there is a cycle, and the framework refuses to run. The lab\'s message lists every step it could not order: the cycle and everything after it.</p>
<p><strong>Checkpoints per run key and step.</strong> When a step finishes, record (business date, step, done). A restart for the same business date skips finished steps, reruns the failed one and continues downstream. Steps whose dependencies did not finish are marked blocked, not failed: they never started. The lab\'s restart executes claims_fact and report only.</p>
<p><strong>Why the run key matters.</strong> Keying checkpoints by business date, not by start time, means "rerun 14 December" is a precise instruction. It also lets two dates run independently, and a backfill of a past month reuse the same machinery.</p>''',
        'advanced': '''
<p><strong>Partial writes are the real danger.</strong> A step that inserts rows one by one and fails after two has already committed those two. The retry inserts all four, giving six. Rerunning a finished day gives ten. Appending is not idempotent.</p>
<p><strong>Replace the partition in one transaction.</strong> Delete the business date\'s rows and insert the new ones inside one transaction. A failure rolls back to the previous state; success leaves exactly the new rows. Any number of retries or reruns gives 4 rows. In engines without multi-statement transactions, write to a staging location and swap it in atomically (partition overwrite, table swap, or a lakehouse table\'s replace-where operation).</p>
<p><strong>Other idempotent patterns.</strong> MERGE or upsert by key for incremental loads (the watermark chapter); deterministic output file names so a rerun overwrites rather than adds; and idempotency keys for API calls that create things, so a retried request is recognised. Side effects outside the data, such as e-mails or messages to other systems, need their own records of what was already sent.</p>''',
        'architect': '''
<p><strong>Restart policy is metadata.</strong> Per step: retries and delay for transient errors, whether it is safe to rerun (it should always be), timeout, and whether downstream steps may proceed on partial success. The next chapter treats retries and error classes in detail.</p>
<p><strong>Dependencies across datasets and schedules.</strong> Inside one run, step dependencies are enough. Across runs, a dataset may depend on another dataset\'s load for the same business date, perhaps scheduled by another team. Record those as dataset dependencies in the repository, and have the orchestrator wait for the upstream checkpoint, not for a clock time.</p>
<p><strong>Reruns must not move state backwards.</strong> Rerunning an old date with an incremental watermark must not reset today\'s watermark. Keep watermarks per dataset, and make backfills explicit runs with their own range, as shown in the watermark chapter.</p>
<p><strong>Prove it with tests.</strong> For each write pattern, a test runs the step, fails it half way, retries, reruns, and asserts the table equals a single clean run. The lab\'s test does exactly that. Put this test in the framework\'s suite so a new writer cannot be added without it.</p>''',
    },
    'diagrams': [
        {'id': 'levels', 'title': 'Eight steps in five levels',
         'caption': 'From the lab. Attempt 1 fails at claims_fact; report is blocked. Attempt 2 runs those two only.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="rs8-t rs8-d" class="dg">
<title id="rs8-t">Dependency levels and restart</title>
<desc id="rs8-d">Level 0: extract_policies, extract_claims, extract_payments. Level 1: stage_policies. Level 2: stage_claims and payments_fact. Level 3: claims_fact, which failed. Level 4: report, blocked. On restart only claims_fact and report run.</desc>
<rect class="dg-box" x="10" y="20" width="120" height="30" rx="4"/><rect class="dg-box" x="10" y="70" width="120" height="30" rx="4"/><rect class="dg-box" x="10" y="120" width="120" height="30" rx="4"/>
<rect class="dg-box" x="150" y="20" width="120" height="30" rx="4"/>
<rect class="dg-box" x="290" y="70" width="120" height="30" rx="4"/><rect class="dg-box" x="290" y="120" width="120" height="30" rx="4"/>
<rect class="dg-warn" x="430" y="70" width="100" height="30" rx="4"/>
<rect class="dg-acc" x="545" y="95" width="85" height="30" rx="4"/>
<g class="dg-line"><line x1="130" y1="35" x2="150" y2="35"/><line x1="270" y1="35" x2="290" y2="85"/><line x1="270" y1="35" x2="290" y2="135"/><line x1="130" y1="85" x2="290" y2="85"/><line x1="130" y1="135" x2="290" y2="135"/><line x1="410" y1="85" x2="430" y2="85"/><line x1="530" y1="85" x2="545" y2="105"/><line x1="410" y1="135" x2="545" y2="115"/></g>
<g class="dg-mut"><text x="18" y="40">extract_policies</text><text x="18" y="90">extract_claims</text><text x="18" y="140">extract_payments</text><text x="158" y="40">stage_policies</text><text x="298" y="90">stage_claims</text><text x="298" y="140">payments_fact</text><text x="438" y="90">claims_fact</text><text x="553" y="115">report</text></g>
<g class="dg-txt"><text x="10" y="185">attempt 1: 7 executed, claims_fact failed, report blocked</text><text x="10" y="210">attempt 2: claims_fact, report (2 executed, not 8)</text></g></svg>'''},
        {'id': 'writes', 'title': 'Append versus replace partition',
         'caption': 'From the lab. Expected rows for the day: 4.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="rw-t rw-d" class="dg">
<title id="rw-t">Idempotent and non-idempotent writes</title>
<desc id="rw-d">Append: fails after 2 rows, retry gives 6 rows, a second rerun gives 10. Replace partition in one transaction: failure rolls back, retry gives 4, rerun gives 4.</desc>
<rect class="dg-warn" x="10" y="20" width="300" height="130" rx="6"/><rect class="dg-acc" x="330" y="20" width="300" height="130" rx="6"/>
<g class="dg-txt"><text x="22" y="44">append, row by row</text><text x="342" y="44">replace partition, one transaction</text></g>
<g class="dg-mut"><text x="22" y="72">fails after 2 rows: 2 kept</text><text x="22" y="96">retry: 6 rows</text><text x="22" y="120">second rerun: 10 rows</text>
<text x="342" y="72">fails after 2 rows: rolled back</text><text x="342" y="96">retry: 4 rows</text><text x="342" y="120">second rerun: 4 rows</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Order steps from metadata, restart after a failure from checkpoints, and compare two write patterns under retries.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>deps.py</code> and draw the dependencies before running.',
            '<strong>Run</strong> <code>python restart_lab.py</code> and compare your levels with part 1.',
            '<strong>Fail stage_policies instead.</strong> How many steps are blocked, and how many run on restart?',
            '<strong>Explain</strong> why the append writer has 6 rows after one retry.',
            '<strong>Replace the delete-insert</strong> with an upsert by claim_id. Is it still idempotent? What about a claim removed from the source?',
            '<strong>Use</strong> Python\'s <code>graphlib.TopologicalSorter</code> instead of the hand-written levels and compare.',
        ],
        'code': [
            tested('deps.py: levels, cycles, checkpointed run', 'restart/deps.py'),
            tested('writes.py: two write patterns', 'restart/writes.py'),
            tested('restart_lab.py', 'restart/restart_lab.py', 'restart/restart_lab'),
            tested('test_restart.py', 'restart/test_restart.py'),
        ],
        'verify': ul('Five levels, report last.', 'Attempt 1 executes 7, attempt 2 executes 2.', 'Append: 6 then 10 rows; replace partition: 4 and 4.'),
        'extend': ul('Store checkpoints in a SQLite table keyed by business date and step.', 'Run each level\'s steps in parallel threads.'),
    },
    'scenarios': [
        {'id': 'sc-rerun-all', 'title': 'The rerun that duplicated a night', 'industry': 'Insurance', 'kind': 'Idempotency', 'context': 'A failed night was rerun from the start.', 'architecture': 'Append-only loads, no checkpoints.', 'volume': 'Illustrative.',
         'problem': 'Duplicate claims and a late report.', 'symptoms': ul('Some tables had doubled rows for one date.', 'Finished steps ran twice.'), 'impact': 'Wrong morning figures.',
         'investigation': ol('Found rows inserted before the failure.', 'Found no record of finished steps.'), 'root_cause': 'Appending writers and no checkpoints.', 'mitigation': 'Deleted duplicates by load id.',
         'solution': 'Checkpoints per business date and step; every writer replaces its partition in one transaction; the restart command takes a business date.',
         'steps': ol('Add checkpoints.', 'Convert writers.', 'Test fail-retry-rerun.'), 'code': tested('Replace partition', 'restart/writes.py'),
         'alternatives': ul('Upsert by key.'), 'tradeoffs': 'Delete cost on large partitions.', 'validation': 'Rerun twice, same counts.', 'monitoring': 'Rows per partition per run.',
         'interview': '"Every step must be safe to run twice."'},
        {'id': 'sc-cross', 'title': 'Waiting on a clock, not a dataset', 'industry': 'Retail', 'kind': 'Dependencies', 'context': 'Sales aggregation started at 06:00, assuming stores loaded by then.', 'architecture': 'Two teams, two schedulers.', 'volume': 'Illustrative.',
         'problem': 'On late days the aggregation used partial store data.', 'symptoms': ul('Low totals on some mornings.'), 'impact': 'Wrong stock decisions.',
         'investigation': ol('Compared store load end times with aggregation start.'), 'root_cause': 'Time-based dependency.', 'mitigation': 'Manual reruns.',
         'solution': 'A dataset dependency in metadata: aggregation for date D waits for the store load checkpoint for D, with a deadline that raises an alert.',
         'steps': ol('Record dataset dependency.', 'Wait on checkpoint.', 'Alert at deadline.'), 'code': snippet('Wait on an upstream checkpoint', '''SELECT status
FROM checkpoint
WHERE dataset = 'store_sales' AND business_date = :business_date AND step = 'publish';
-- proceed only when status = 'done'; alert if not done by the agreed deadline'''),
         'alternatives': ul('Dataset-aware scheduling in the orchestrator.'), 'tradeoffs': 'Later start on slow days.', 'validation': 'Delay upstream in a test.', 'monitoring': 'Wait time per dependency.',
         'interview': '"Depend on data being ready, not on the time."'},
        {'id': 'sc-email', 'title': 'Customers e-mailed twice', 'industry': 'Banking', 'kind': 'Side effects', 'context': 'A pipeline step sent statements after loading.', 'architecture': 'Load then notify.', 'volume': 'Illustrative.',
         'problem': 'A retry sent every statement again.', 'symptoms': ul('Duplicate e-mails.'), 'impact': 'Complaints.',
         'investigation': ol('Found no record of messages sent.'), 'root_cause': 'Side effect without an idempotency record.', 'mitigation': 'Apology.',
         'solution': 'Each message has a key (customer, statement date). A sent table records keys; the step skips keys already sent.',
         'steps': ol('Define message keys.', 'Record before or with sending.', 'Skip known keys.'), 'code': snippet('Idempotency record for messages', '''INSERT INTO sent_message (message_key, sent_at)
VALUES (:message_key, CURRENT_TIMESTAMP)
ON CONFLICT (message_key) DO NOTHING;
-- send only if the insert added a row'''),
         'alternatives': ul('Provider-side idempotency keys.'), 'tradeoffs': 'An extra table.', 'validation': 'Retry test sends once.', 'monitoring': 'Duplicate keys refused.',
         'interview': '"Data can be replaced; an e-mail cannot be unsent."'},
    ],
    'questions': [
        Q(1, 'E', 'idem', 'Conceptual', 'What does idempotent mean for a data load?', 'Twice equals once.', 'Running the load again with the same input leaves the target exactly as one run would.', 'Retries and reruns become safe.', 'Exactly-once delivery.', 'Assuming retries are rare.', 'Twice is the same as once.'),
        Q(2, 'E', 'checkpoint', 'Multiple choice', 'What does a checkpoint record in a restartable framework?', 'Finished.', 'That a given step finished for a given run key, such as a business date.', 'Restarts skip it.', 'None.', 'Recording only failures.', 'Done per step per date.', '#concepts',
          options=['That a step finished for a given run key', 'The data itself', 'The server\'s memory', 'A copy of the code'], answer=0),
        Q(3, 'E', 'append', 'Conceptual', 'Why is a plain append not idempotent?', 'Adds again.', 'Each run adds rows; a second run adds them again, and a partial failure leaves some rows that a retry adds a second time.', 'Duplicates.', 'Upsert or replace.', 'Hoping runs never repeat.', 'Append adds every time.'),
        Q(4, 'E', 'levels', 'Conceptual', 'What does a dependency level tell an orchestrator?', 'Parallel.', 'Steps in the same level have all dependencies satisfied by earlier levels, so they can run in parallel.', 'Order and concurrency.', 'Start each step as soon as its own dependencies finish.', 'Running everything in sequence.', 'Same level, run together.'),
        Q(5, 'I', 'sql', 'SQL', 'Write SQL that replaces one business date in claims_fact with rows from claims_stage, atomically.', 'Transaction.', "BEGIN;\nDELETE FROM claims_fact WHERE business_date = :d;\nINSERT INTO claims_fact (business_date, claim_id, amount)\nSELECT business_date, claim_id, amount FROM claims_stage WHERE business_date = :d;\nCOMMIT;", 'Rerun-safe.', 'Partition overwrite or replace-where.', 'Deleting and inserting in separate transactions.', 'One transaction per partition.', '#lab',
          output='Running it once, twice or after a failed attempt leaves exactly the staged rows for :d.'),
        Q(6, 'I', 'coding', 'Coding', 'Write a function returning dependency levels for a dict step -> list of dependencies, raising ValueError on a cycle.', 'Kahn by levels.', "def levels(steps):\n    waiting = {s: set(d) for s, d in steps.items()}\n    out, done = [], set()\n    while waiting:\n        ready = sorted(s for s, d in waiting.items() if d <= done)\n        if not ready:\n            raise ValueError(f'cycle among {sorted(waiting)}')\n        out.append(ready)\n        done.update(ready)\n        for s in ready:\n            del waiting[s]\n    return out", 'No ready step means a cycle.', 'graphlib.TopologicalSorter.', 'Recursion without cycle checks.', 'Ready, done, repeat.', '#lab',
          output="levels({'a': [], 'b': ['a'], 'c': ['a'], 'd': ['b', 'c']}) returns [['a'], ['b', 'c'], ['d']]; adding 'a': ['d'] raises ValueError."),
        Q(7, 'I', 'blocked', 'Debugging', 'After a failure the report step shows "blocked", not "failed". Why does that difference matter?', 'Never started.', 'Blocked steps never ran because a dependency did not finish; they have no error to investigate. Failed steps did run and need diagnosis. Alerting and restart treat them differently.', 'Accurate status speeds diagnosis.', 'Mark as skipped.', 'Reporting every downstream step as failed.', 'Blocked is not broken.', '#lab'),
        Q(8, 'I', 'run-key', 'Scenario', 'Why key checkpoints by business date rather than run start time?', 'Precise reruns.', 'So "rerun 14 December" is unambiguous, restarts resume the same date, two dates run independently, and backfills reuse the machinery.', 'The data defines the run.', 'Key by date and dataset.', 'Keying by wall-clock start.', 'Business date is the run key.', '#concepts'),
        Q(9, 'A', 'no-txn', 'Technology selection', 'Your target engine has no multi-statement transactions. How do you make partition writes idempotent?', 'Swap.', 'Write to a staging location, then atomically replace the partition (partition overwrite, table or directory swap, or a lakehouse replace-where). Readers see old or new, never half.', 'Atomic switch at the end.', 'Upsert by key where supported.', 'Deleting first, then writing in pieces.', 'Stage, then swap.', '#concepts'),
        Q(10, 'A', 'upsert-delete', 'Scenario', 'An upsert by key is idempotent, but a claim removed at source stays in the target. Is replace-partition better?', 'Deletes.', 'For partitioned data from a full daily extract, yes: replacing the partition also removes rows no longer present. Upserts need a separate delete detection, as in the watermark chapter.', 'Each pattern has a scope.', 'Soft deletes from the source.', 'Assuming upserts handle deletes.', 'Replace handles deletes in its partition.', '#lab'),
        Q(11, 'A', 'cross', 'Architecture design', 'How should a dataset owned by one team wait for another team\'s dataset?', 'Checkpoint, not clock.', 'Record the dataset dependency in metadata; the orchestrator waits for the upstream checkpoint for the same business date, with a deadline and alert. Avoid fixed start times.', 'Depend on readiness.', 'Dataset-triggered scheduling.', 'Clock-based assumptions.', 'Wait on data, alert on deadline.', '#concepts'),
        Q(12, 'A', 'backfill', 'Scenario', 'You must reprocess last month for a corrected mapping without disturbing tonight\'s loads. How?', 'Explicit range.', 'Run the same steps for each business date of last month with idempotent writes, as separate runs keyed by date, limited in parallelism. Do not move current watermarks; record the backfill and mapping version in the audit table.', 'Reuse, do not reinvent.', 'A parallel environment and swap.', 'Resetting watermarks to last month.', 'Backfill by date, keep state.', '#concepts'),
        Q(13, 'X', 'side-effects', 'Architecture design', 'How do you make a pipeline with external side effects (e-mails, API calls) restartable?', 'Records and keys.', 'Give each side effect a deterministic key, record it in a table (or use the provider\'s idempotency keys), check before sending, and place side effects after data is committed. Test retries.', 'Data can be replaced; messages cannot.', 'An outbox table processed separately.', 'Sending inside a retryable step without records.', 'Key every side effect.', '#concepts'),
        Q(14, 'X', 'test', 'Open-ended', 'What test would you require for every new writer in the framework?', 'Fail, retry, rerun.', 'Run once; fail half way and retry; rerun a finished run; assert the target equals one clean run each time. Also run two dates and check they do not affect each other.', 'Idempotency proven, not assumed.', 'Property-based tests with random failure points.', 'Testing only the happy path.', 'Prove twice equals once.', '#lab'),
        Q(15, 'X', 'partial', 'Scenario', 'Downstream steps could run on partial success (some regions loaded). When would you allow that?', 'Consumer needs.', 'When consumers accept partial data and it is clearly marked (region completeness flags), for example operational dashboards. Not for finance or regulatory outputs. Record the rule per dependency in metadata.', 'Explicit, not accidental.', 'Separate runs per region.', 'Silently proceeding.', 'Partial only when declared.', '#concepts'),
    ],
    'mistakes': [
        M('Rerunning everything', 'Simple.', 'Wasted work and duplicates.', 'Checkpoints per date and step.', 'Very small pipelines with idempotent writes.'),
        M('Appending in steps', 'Fast to write.', 'Duplicates after retries.', 'Replace partition or upsert.', 'Event logs with dedup downstream.'),
        M('Clock-time dependencies', 'Easy to schedule.', 'Partial inputs on slow days.', 'Wait for upstream checkpoints.', 'None.'),
        M('Unrecorded side effects', 'Messages feel separate.', 'Duplicate e-mails or calls.', 'Idempotency keys and records.', 'None.')],
    'decision': {'intro': 'Which write pattern?', 'rows': [
        ('Daily partition from a full extract', 'Replace partition in one transaction', 'Handles retries and deletes.'),
        ('Incremental changes by key', 'Upsert', 'Repeats harmless; deletes handled separately.'),
        ('No transactions', 'Stage then swap', 'Readers never see half.'),
        ('External messages', 'Idempotency keys', 'Cannot be undone.'),
        ('Append-only events', 'Deterministic ids, dedup', 'Retries add copies otherwise.')]},
    'assessment': {
        'quiz': [
            Z('Levels', 'How many dependency levels did the lab find?', ['5', '8', '3', '4'], 'Report is level 4, counting from 0.'),
            Z('Restart', 'How many steps ran on restart?', ['2', '8', '1', '7'], 'claims_fact and report.'),
            Z('Append', 'How many rows did append have after one retry?', ['6', '4', '8', '2'], '2 partial plus 4.'),
            Z('Replace', 'After a second full rerun, replace partition held how many rows?', ['4', '8', '10', '0'], 'Idempotent.'),
            Z('Blocked', 'Which status did report get after attempt 1?', ['blocked', 'failed', 'done', 'skipped'], 'It never started.'),
            Z('Cycle', 'What happens when a cycle is added?', ['The framework refuses to run', 'It runs in random order', 'It loops forever', 'It drops a step'], 'No step is ready.')],
        'assignment': '<p>Model the steps of a nightly process you know with dependencies, compute levels, and implement checkpointed runs. Inject failures at two different steps and show what restarts. Convert one writer to an idempotent pattern and prove it with a fail-retry-rerun test.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: dependency model 2, checkpointed restart 3, idempotent writer with test 3, explanation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Levels from dependencies; no ready step means a cycle.', 'Checkpoint per business date and step.', 'Blocked is not failed.', 'Replace partition in one transaction.', 'Side effects need idempotency keys.'],
        'terms': [('Idempotent', 'Twice equals once.'), ('Checkpoint', 'Step finished for a run key.'), ('Run key', 'Usually the business date.'), ('Dependency level', 'Steps that can run together.'), ('Backfill', 'Reprocessing past dates.')],
        'configs': [('depends_on', 'list of steps or datasets', 'In metadata'), ('write_mode', 'replace_partition or upsert', 'Never plain append'), ('run_key', 'business_date', 'For checkpoints')],
        'practices': ['Test fail, retry and rerun for every writer.', 'Wait on checkpoints, not clocks.', 'Record backfills in the audit table.'],
        'talking': ['Every step must be safe to run twice.', 'Depend on data being ready, not on the time.', 'Data can be replaced; an e-mail cannot be unsent.']},
    'references': [
        {'title': 'SQLite: transactions', 'url': 'https://www.sqlite.org/lang_transaction.html', 'version': 'current', 'note': 'BEGIN, COMMIT and ROLLBACK as used in the lab.'},
        {'title': 'Python graphlib: TopologicalSorter', 'url': 'https://docs.python.org/3/library/graphlib.html', 'version': '3.9+', 'note': 'Standard library topological sorting with cycle detection.'},
        {'title': 'Apache Airflow: tasks', 'url': 'https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/tasks.html', 'version': 'stable', 'note': 'Task states, retries and dependencies in a widely used orchestrator.'}],
}
