"""Chapter: Executor and driver failures, corrupt records and missing files (Module 2, Advanced Apache Spark and
PySpark).

Written from the Apache Spark 3.5 documentation and general practice; explanations, code, examples and diagrams
are original. Lab code: tools/course_code/spark_failures, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'failures-corrupt-missing-files',
    'title': 'Executor and Driver Failures, Corrupt Records and Missing Files',
    'description': 'Handle what goes wrong in production Spark: malformed records, missing and corrupt files, '
                   'failing tasks and lost executors, with each setting tested.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Spark 3.5. Lab tested with PySpark 3.5.0, Python 3.10 and Java 8 in local mode.',
    'lab_minutes': 45,
    'prerequisites': [
        'Execution lifecycle: jobs, stages, tasks (earlier chapter).',
    ],
    'objectives': [
        'Choose a read mode for malformed records and quarantine bad lines.',
        'Explain how column pruning changes what DROPMALFORMED drops.',
        'Decide when ignoreMissingFiles and ignoreCorruptFiles are acceptable.',
        'Describe how Spark retries tasks, stages and executors, and what it cannot recover.',
        'Design pipelines that fail loudly or degrade deliberately.',
    ],
    'why': '<p>Production input is never perfect: a producer writes a truncated line, a file is replaced while a job '
           'reads its folder, an upload leaves a corrupt object, an executor\'s node disappears. Spark has settings '
           'for each case, and most of them trade correctness for availability: skipping a file makes the job '
           'succeed with less data.</p>'
           '<p>This chapter reproduces each failure, shows the default behaviour and the setting that changes it, '
           'and argues for which to use. The guiding rule: never let data disappear silently.</p>',
    'roles': ['Senior Data Engineer', 'Data Platform Engineer', 'Data Quality Engineer'],
    'outcomes': [
        'Measured behaviour of three read modes, two file-skipping settings and task retries.',
        'A quarantine pattern for malformed records.',
        'A failure-handling policy.',
    ],
    'concepts': {
        'simple': '''
<p><strong>Read modes</strong> for JSON and CSV decide what happens to a malformed record:</p>
<ul>
<li><code>PERMISSIVE</code> (default): keep the row, set unparseable fields to null, and put the raw text in a corrupt
record column (named <code>_corrupt_record</code> by default) if the schema includes it.</li>
<li><code>DROPMALFORMED</code>: drop malformed rows.</li>
<li><code>FAILFAST</code>: fail the job on the first malformed record.</li>
</ul>
<p><strong>File problems:</strong> <code>spark.sql.files.ignoreMissingFiles</code> skips files that disappear between
listing and reading; <code>spark.sql.files.ignoreCorruptFiles</code> skips files that cannot be read. Both are off by
default, so the job fails.</p>
<p><strong>Retries:</strong> a failed task is retried, up to <code>spark.task.maxFailures</code> attempts (4 by
default on a cluster) before the job fails.</p>''',
        'intermediate': '''
<p><strong>Measured in the lab</strong> (4 good JSON lines, 1 truncated, 1 with text where a number is expected):</p>
<ul>
<li>PERMISSIVE: 6 rows; 4 good, 2 with the raw line in <code>_corrupt_record</code>, ready to quarantine.</li>
<li>DROPMALFORMED: <code>count()</code> returns 5, but collecting the rows returns 4. <code>count()</code> needs no
columns, so Spark does not parse the fields and only the line that is not JSON at all is dropped. The result of
DROPMALFORMED depends on which columns the query reads.</li>
<li>FAILFAST: the job fails with "Malformed records are detected in record parsing".</li>
<li>A Parquet file deleted after the DataFrame was created: the job fails with FileNotFoundException;
with ignoreMissingFiles, it returns 300 of 400 rows, silently.</li>
<li>A corrupt file among 4 good ones: the job fails ("is not a Parquet file"); with ignoreCorruptFiles, 400 rows.</li>
<li>A task that fails on its first attempt: with 2 attempts allowed the job succeeds (1 failed attempt recorded);
with 1 it fails.</li>
</ul>''',
        'advanced': '''
<p><strong>Recovery layers:</strong></p>
<ul>
<li><strong>Task:</strong> retried on any executor up to maxFailures. Good for transient errors; deterministic errors
(bad data in a UDF) fail every attempt and only waste time.</li>
<li><strong>Stage:</strong> if shuffle output is lost (an executor died), Spark reruns the map tasks that produced it
(<code>FetchFailed</code>), up to <code>spark.stage.maxConsecutiveAttempts</code>.</li>
<li><strong>Executor:</strong> lost executors are replaced by the cluster manager; repeated failures on one node can
exclude it (<code>spark.excludeOnFailure.enabled</code>). An external shuffle service or decommissioning keeps
shuffle files available when executors go.</li>
<li><strong>Driver:</strong> a driver failure ends the application. Recovery is the orchestrator\'s job: rerun, and
design outputs so reruns are safe.</li>
</ul>
<p><strong>Retries and side effects.</strong> Retried and speculative tasks run code again. Writes through Spark\'s
committers are safe; side effects inside tasks (calling APIs, writing to external systems from a UDF or
<code>foreachPartition</code>) can happen more than once and must be idempotent.</p>
<p><strong>Missing versus late files.</strong> Files disappearing mid-read usually means someone overwrote a folder
another job was reading. Table formats with snapshot isolation (Delta Lake, Iceberg, Hudi) prevent this: readers
see a consistent version while writers commit new files.</p>''',
        'architect': '''
<p><strong>Failure-handling policy:</strong></p>
<ul>
<li>Use PERMISSIVE with an explicit schema and a corrupt record column; write bad rows to a quarantine table with
the source file and load time; count them; fail the run if the bad-row share exceeds a threshold.</li>
<li>Avoid DROPMALFORMED in pipelines: its result depends on the query, and dropped rows leave no trace.</li>
<li>Use FAILFAST where any malformed record means an upstream contract is broken.</li>
<li>Leave ignoreMissingFiles and ignoreCorruptFiles off for curated data. If you must enable them (for example on a
raw landing zone with known bad uploads), compare row counts with the source manifest and alert on gaps.</li>
<li>Make every write idempotent (overwrite a partition, or merge by key) so orchestrator reruns are safe.</li>
</ul>
<p>Reliability is not "the job succeeded"; it is "the job produced the right data, or told us it could not".</p>''',
    },
    'diagrams': [
        {
            'id': 'read-modes',
            'title': 'Read modes on the same file',
            'caption': 'From the lab: 4 good lines and 2 malformed. DROPMALFORMED\'s count depends on the columns '
                       'parsed.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="rm-t rm-d" class="dg">
<title id="rm-t">Read modes</title>
<desc id="rm-d">PERMISSIVE: 6 rows, 2 with corrupt record text for quarantine. DROPMALFORMED: count returns 5, collected rows 4. FAILFAST: the job fails.</desc>
<rect class="dg-box" x="20" y="70" width="130" height="60" rx="4"/><text class="dg-txt" x="30" y="94">orders.json</text><text class="dg-mut" x="30" y="114">4 good, 2 bad</text>
<rect class="dg-acc" x="230" y="20" width="390" height="44" rx="4"/><text class="dg-txt" x="240" y="40">PERMISSIVE: 6 rows</text><text class="dg-mut" x="240" y="56">2 with _corrupt_record: quarantine them</text>
<rect class="dg-warn" x="230" y="78" width="390" height="44" rx="4"/><text class="dg-txt" x="240" y="98">DROPMALFORMED: count() 5, rows collected 4</text><text class="dg-mut" x="240" y="114">result depends on columns read; drops leave no trace</text>
<rect class="dg-box" x="230" y="136" width="390" height="44" rx="4"/><text class="dg-txt" x="240" y="156">FAILFAST: job fails</text><text class="dg-mut" x="240" y="172">for broken upstream contracts</text>
<g class="dg-line"><line x1="150" y1="100" x2="230" y2="42"/><line x1="150" y1="100" x2="230" y2="100"/><line x1="150" y1="100" x2="230" y2="158"/></g>
</svg>''',
        },
        {
            'id': 'recovery-layers',
            'title': 'Recovery layers',
            'caption': 'Spark recovers tasks, stages and executors; the driver needs the orchestrator.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="rl-t rl-d" class="dg">
<title id="rl-t">Spark recovery layers</title>
<desc id="rl-d">Task failure: retry up to maxFailures. Lost shuffle output: rerun the map stage. Lost executor: replaced by the cluster manager, nodes excluded after repeated failures. Driver failure: application ends, orchestrator reruns with idempotent writes.</desc>
<g class="dg-acc"><rect x="20" y="20" width="600" height="34" rx="4"/><rect x="20" y="62" width="600" height="34" rx="4"/><rect x="20" y="104" width="600" height="34" rx="4"/></g>
<rect class="dg-warn" x="20" y="146" width="600" height="34" rx="4"/>
<g class="dg-txt"><text x="30" y="42">task fails</text><text x="30" y="84">shuffle output lost</text><text x="30" y="126">executor lost</text><text x="30" y="168">driver fails</text></g>
<g class="dg-mut"><text x="220" y="42">retry up to spark.task.maxFailures</text><text x="220" y="84">FetchFailed: rerun the map tasks</text><text x="220" y="126">replace; exclude repeatedly failing nodes</text><text x="220" y="168">application ends: orchestrator reruns, idempotent writes</text></g>
</svg>''',
        },
        {
            'id': 'quarantine',
            'title': 'A quarantine pattern',
            'caption': 'Bad records are kept, counted and checked against a threshold, never silently dropped.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="q-t q-d" class="dg">
<title id="q-t">Quarantine flow</title>
<desc id="q-d">Read in PERMISSIVE mode with a corrupt record column. Good rows go to the curated table. Bad rows go to a quarantine table with source file and load time. If the bad share exceeds a threshold, fail the run.</desc>
<rect class="dg-box" x="20" y="60" width="150" height="50" rx="4"/><text class="dg-txt" x="30" y="82">PERMISSIVE read</text><text class="dg-mut" x="30" y="100">+ _corrupt_record</text>
<rect class="dg-acc" x="240" y="20" width="160" height="44" rx="4"/><text class="dg-txt" x="250" y="46">curated table</text>
<rect class="dg-warn" x="240" y="104" width="160" height="44" rx="4"/><text class="dg-txt" x="250" y="124">quarantine table</text><text class="dg-mut" x="250" y="140">file, load time</text>
<rect class="dg-box" x="460" y="104" width="160" height="44" rx="4"/><text class="dg-txt" x="470" y="124">bad share above</text><text class="dg-txt" x="470" y="140">threshold: fail</text>
<g class="dg-line"><line x1="170" y1="85" x2="240" y2="42"/><line x1="170" y1="85" x2="240" y2="126"/><line x1="400" y1="126" x2="460" y2="126"/></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Reproduce malformed records, missing files, corrupt files and failing tasks, and compare default '
                'behaviour with the setting that handles each.',
        'setup': '<p>Python 3.9 or later, <code>pip install pyspark==3.5.0</code>, Java 8, 11 or 17. Local mode, about '
                 'a minute. The retry experiment starts Spark with <code>local[4,2]</code> and <code>local[4,1]</code>: '
                 'the second number is the task failure limit in local mode.</p>',
        'steps': [
            '<strong>Read <code>read_modes</code>.</strong> Predict the rows for each mode.',
            '<strong>Read <code>missing_files</code> and <code>corrupt_files</code>.</strong> Note when files are '
            'listed and when they are read.',
            '<strong>Read <code>flaky</code>.</strong> It fails only on the first attempt of one partition.',
            '<strong>Run it.</strong> <code>python failures_lab.py</code>.',
            '<strong>Explain</strong> the DROPMALFORMED count of 5 and the 300-row result. Then run the tests.',
        ],
        'code': [
            {'title': 'failures_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_failures/failures_lab.py', 'output': 'spark_failures/failures_lab'},
            {'title': 'spark_metrics.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_failures/spark_metrics.py'},
            {'title': 'test_failures_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_failures/test_failures_lab.py'},
        ],
        'verify': '''<ul>
<li>PERMISSIVE 6 rows (2 quarantined); DROPMALFORMED count 5, collected 4; FAILFAST fails.</li>
<li>Missing file: fails by default; 300 rows with ignoreMissingFiles.</li>
<li>Corrupt file: fails by default; 400 rows with ignoreCorruptFiles.</li>
<li>Retries: succeeds with 2 attempts, fails with 1; 1 failed attempt each time.</li>
</ul>''',
        'extend': '''<ul>
<li>Write the quarantined rows to a Parquet table with <code>input_file_name()</code> and a load timestamp.</li>
<li>Make <code>flaky</code> fail on every attempt. How many attempts does <code>local[4,4]</code> make?</li>
<li>Repeat the read modes for CSV with <code>columnNameOfCorruptRecord</code>.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-silent-drop',
            'title': 'Revenue short by 3% for a month',
            'industry': 'E-commerce',
            'kind': 'Data incident',
            'context': 'An ingestion job read order events with DROPMALFORMED.',
            'architecture': 'JSON events to a curated Parquet table.',
            'volume': 'Illustrative.',
            'problem': 'A producer change made a numeric field a string for some orders; those rows vanished.',
            'symptoms': '<ul><li>Finance totals below the payment system.</li><li>No job failures.</li></ul>',
            'impact': 'Under-reported revenue for weeks.',
            'investigation': '<ol><li>Reconcile counts with the source.</li><li>Find the read mode.</li></ol>',
            'root_cause': 'DROPMALFORMED dropped rows without record.',
            'mitigation': 'Reprocess the period in PERMISSIVE mode.',
            'solution': 'PERMISSIVE with a corrupt record column, a quarantine table, a bad-share threshold and source '
                        'count reconciliation.',
            'steps': '<ol><li>Switch mode.</li><li>Add quarantine.</li><li>Reconcile daily.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Quarantine with a threshold',
                     'src': '''raw = (spark.read.schema(schema_with_corrupt).option("mode", "PERMISSIVE")
              .json(path).withColumn("source_file", F.input_file_name()).cache())
bad = raw.filter(F.col("_corrupt_record").isNotNull())
good = raw.filter(F.col("_corrupt_record").isNull()).drop("_corrupt_record")
bad_share = bad.count() / max(1, raw.count())
bad.write.mode("append").parquet(quarantine_path)
if bad_share > 0.001:
    raise ValueError(f"bad record share {bad_share:.4%} above threshold")
good.write.mode("overwrite").parquet(curated_path)'''},
            'alternatives': '<ul><li>Schema registry contracts upstream.</li></ul>',
            'tradeoffs': 'Runs can fail on upstream errors.',
            'validation': 'Counts reconcile with the source.',
            'monitoring': 'Bad-record share per run.',
            'interview': '"DROPMALFORMED hid a schema change. We quarantine, count and fail above a threshold."',
        },
        {
            'id': 'sc-overwrite-race',
            'title': 'FileNotFoundException at random',
            'industry': 'Logistics',
            'kind': 'Production incident',
            'context': 'A reporting job read a folder that another job overwrote hourly.',
            'architecture': 'Plain Parquet folders with mode("overwrite").',
            'volume': 'Illustrative.',
            'problem': 'Occasional failures with FileNotFoundException.',
            'symptoms': '<ul><li>Failures matched the writer\'s schedule.</li></ul>',
            'impact': 'Failed reports.',
            'investigation': '<ol><li>Correlate with the writer.</li></ol>',
            'root_cause': 'The writer deleted files the reader had listed.',
            'mitigation': 'Someone enabled ignoreMissingFiles, which turned failures into partial reports.',
            'solution': 'Move to a table format with snapshot isolation, or write to a new folder and switch a pointer.',
            'steps': '<ol><li>Remove ignoreMissingFiles.</li><li>Adopt snapshot reads.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Readers see a consistent snapshot',
                     'src': '''# writer (Delta Lake): replaces data atomically
df.write.format("delta").mode("overwrite").save("s3://lake/shipments")
# reader: always a complete version
spark.read.format("delta").load("s3://lake/shipments")'''},
            'alternatives': '<ul><li>Scheduling so jobs do not overlap.</li></ul>',
            'tradeoffs': 'Adopting a table format.',
            'validation': 'No failures; complete counts.',
            'monitoring': 'Read failures and row counts.',
            'interview': '"The fix for a read-write race is isolation, not ignoring missing files."',
        },
        {
            'id': 'sc-retry-side-effects',
            'title': 'Duplicate emails after task retries',
            'industry': 'Marketing',
            'kind': 'Production incident',
            'context': 'A foreachPartition sent emails for each row.',
            'architecture': 'Spark job calling an email API.',
            'volume': 'Illustrative.',
            'problem': 'Some customers got the same email twice.',
            'symptoms': '<ul><li>Failed task attempts in the stage on the same days.</li></ul>',
            'impact': 'Customer complaints.',
            'investigation': '<ol><li>Match duplicates to retried partitions.</li></ol>',
            'root_cause': 'Retried tasks re-sent emails already sent by the failed attempt.',
            'mitigation': 'Disable speculation.',
            'solution': 'Write intended sends to a table with a unique key; a separate idempotent sender uses that '
                        'key as an idempotency key.',
            'steps': '<ol><li>Separate planning from sending.</li><li>Use idempotency keys.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Plan sends, then send idempotently',
                     'src': '''sends = targets.select("customer_id", "campaign_id",
                       F.sha2(F.concat_ws("|", "customer_id", "campaign_id"), 256).alias("send_key"))
sends.write.mode("overwrite").parquet(planned_sends_path)   # the sender uses send_key with the API'''},
            'alternatives': '<ul><li>An outbox table.</li></ul>',
            'tradeoffs': 'More moving parts.',
            'validation': 'No duplicate send keys.',
            'monitoring': 'Duplicate rate.',
            'interview': '"Retries re-run code; side effects need idempotency keys."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['modes'], 'format': 'Conceptual',
         'q': 'Name the three read modes and what each does with malformed records.',
         'hint': 'Keep, drop, fail.',
         'solution': 'PERMISSIVE keeps rows with nulls and the raw text in a corrupt record column; DROPMALFORMED drops '
                     'them; FAILFAST fails the job.',
         'why': 'Different guarantees.', 'alternatives': 'badRecordsPath on some platforms.',
         'mistakes': 'Using DROPMALFORMED in pipelines.', 'interview': 'Keep, drop, fail.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['files'], 'format': 'Multiple choice',
         'q': 'Default of spark.sql.files.ignoreCorruptFiles:', 'options': ['true', 'false', 'auto', 'warn'],
         'answer': 1, 'hint': 'Safe default.', 'solution': 'false.', 'why': 'Fail rather than lose data.',
         'alternatives': 'Enable only with reconciliation.', 'mistakes': 'Enabling globally.',
         'interview': 'Off by default.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['retries'], 'format': 'Conceptual',
         'q': 'What happens when a task fails?',
         'hint': 'maxFailures.',
         'solution': 'Spark retries it, up to spark.task.maxFailures attempts; then the stage and job fail.',
         'why': 'Transient errors.', 'alternatives': 'Speculation for slow tasks.',
         'mistakes': 'Relying on retries for data bugs.', 'interview': 'Retry up to maxFailures.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['corrupt-record'], 'format': 'PySpark',
         'q': 'Read JSON keeping malformed lines for inspection.',
         'hint': 'Schema with a string column.',
         'solution': 'spark.read.schema("..., _corrupt_record STRING").option("mode", "PERMISSIVE").json(path), then '
                     'cache before filtering on _corrupt_record.',
         'output': 'The lab: 6 rows, 2 with _corrupt_record.',
         'why': 'Quarantine.', 'alternatives': 'columnNameOfCorruptRecord.', 'mistakes': 'No schema.',
         'interview': 'PERMISSIVE with a corrupt record column.', 'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['pruning'], 'format': 'Debugging',
         'q': 'Why did DROPMALFORMED give count() 5 but 4 collected rows?',
         'hint': 'Columns parsed.',
         'solution': 'count() needs no columns, so fields are not parsed; only the line that is not valid JSON is '
                     'dropped. Collecting parses all fields, so the wrong-type line is dropped too.',
         'why': 'Column pruning in the JSON reader.', 'alternatives': 'PERMISSIVE.',
         'mistakes': 'Trusting counts under DROPMALFORMED.', 'interview': 'Results depend on columns read.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['missing'], 'format': 'Debugging',
         'q': 'A job fails with FileNotFoundException on a file it listed. Cause and fix?',
         'hint': 'Concurrent writer.',
         'solution': 'Another process deleted or replaced files after listing. Use snapshot isolation (table '
                     'formats) or non-overlapping writes; avoid ignoreMissingFiles.',
         'why': 'Readers need consistency.', 'alternatives': 'refreshTable for cached listings.',
         'mistakes': 'Ignoring missing files.', 'interview': 'Isolation, not ignoring.', 'related': ['#scenarios']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['retries'], 'format': 'Scenario',
         'q': 'A UDF throws on one bad value. Do retries help?',
         'hint': 'Deterministic.',
         'solution': 'No: the same input fails every attempt; retries waste time. Handle the value or quarantine it.',
         'why': 'Retries fix transient faults only.', 'alternatives': 'try/except returning null plus a flag.',
         'mistakes': 'Raising maxFailures.', 'interview': 'Deterministic errors are not retried away.',
         'related': ['#concepts']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['fetch'], 'format': 'Conceptual',
         'q': 'What is a FetchFailed error?',
         'hint': 'Shuffle files.',
         'solution': 'A reduce task could not fetch shuffle output, usually because the executor holding it was lost; '
                     'Spark reruns the map tasks that produced it.',
         'why': 'Shuffle data lives on executors.', 'alternatives': 'External shuffle service.',
         'mistakes': 'Treating it as a data error.', 'interview': 'Lost shuffle output, rerun maps.',
         'related': ['#concepts']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['idempotency'], 'format': 'Architecture design',
         'q': 'How do you make a Spark write safe to rerun?',
         'hint': 'Overwrite or merge.',
         'solution': 'Overwrite a defined partition (dynamic partition overwrite) or merge by business key; never '
                     'append blindly; record run ids.',
         'why': 'Orchestrators rerun failed jobs.', 'alternatives': 'Table-format transactions.',
         'mistakes': 'Append mode on reruns.', 'interview': 'Overwrite partitions or merge.',
         'related': ['#scenarios']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['side-effects'], 'format': 'Debugging',
         'q': 'Why can an API call in foreachPartition happen twice?',
         'hint': 'Retries and speculation.',
         'solution': 'Failed or speculative task attempts rerun the partition; calls already made are repeated.',
         'why': 'At-least-once execution.', 'alternatives': 'Outbox tables.', 'mistakes': 'Non-idempotent calls.',
         'interview': 'Tasks can run more than once.', 'related': ['#scenarios']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['exclusion'], 'format': 'Configuration',
         'q': 'How does Spark handle a node that keeps failing tasks?',
         'hint': 'Exclusion.',
         'solution': 'With spark.excludeOnFailure.enabled, executors or nodes with repeated failures are excluded '
                     'from scheduling for a time.',
         'why': 'Avoid bad hardware.', 'alternatives': 'Cluster-manager health checks.',
         'mistakes': 'Retrying on the same bad node.', 'interview': 'Exclude on failure.', 'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['corrupt'], 'format': 'Technology selection',
         'q': 'When is ignoreCorruptFiles acceptable?',
         'hint': 'Reconciliation.',
         'solution': 'On raw landing zones with known bad uploads, if skipped files are detected (row counts against '
                     'a manifest, file lists) and reported; not for curated data.',
         'why': 'Skips are silent.', 'alternatives': 'Validate files on arrival.',
         'mistakes': 'Global enablement.', 'interview': 'Only with detection.', 'related': ['#concepts']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['policy'], 'format': 'Architecture design',
         'q': 'Write a failure-handling policy for ingestion pipelines.',
         'hint': 'Modes, files, retries, writes, alerts.',
         'solution': 'PERMISSIVE with quarantine and thresholds; FAILFAST for strict contracts; file-skip settings '
                     'off for curated data; idempotent writes; retries for transient faults only; alerts on bad-record '
                     'share and count gaps.',
         'why': 'Correctness first.', 'alternatives': 'Data contracts upstream.', 'mistakes': 'Succeed at any cost.',
         'interview': 'Never drop data silently.', 'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['driver'], 'format': 'Open-ended',
         'q': 'The driver fails halfway through a multi-step job. How should the pipeline recover?',
         'hint': 'Checkpoints of outputs.',
         'solution': 'The orchestrator reruns; each step writes idempotently and records completion, so completed '
                     'steps are skipped or safely redone.',
         'why': 'Driver failure ends the application.', 'alternatives': 'Smaller jobs per step.',
         'mistakes': 'One giant job with appends.', 'interview': 'Idempotent steps, orchestrator reruns.',
         'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['testing'], 'format': 'Open-ended',
         'q': 'How do you test failure handling?',
         'hint': 'The lab.',
         'solution': 'Inject malformed records, missing and corrupt files and failing tasks in tests, as the lab does; '
                     'assert counts, quarantine contents and failures; run them in CI.',
         'why': 'Untested handling fails when needed.', 'alternatives': 'Chaos testing in staging.',
         'mistakes': 'Testing only happy paths.', 'interview': 'Inject failures in tests.', 'related': ['#lab']},
    ],
    'mistakes': [
        {'title': 'DROPMALFORMED in pipelines', 'why': 'Silent, query-dependent loss.',
         'detect': 'Counts below source.', 'instead': 'PERMISSIVE with quarantine.', 'caveat': 'Exploration.'},
        {'title': 'Ignoring missing files to fix races', 'why': 'Partial results.', 'detect': 'Count gaps.',
         'instead': 'Snapshot isolation.', 'caveat': 'None.'},
        {'title': 'Retrying deterministic errors', 'why': 'Wasted time.', 'detect': 'Same error every attempt.',
         'instead': 'Fix or quarantine data.', 'caveat': 'None.'},
        {'title': 'Side effects in tasks', 'why': 'Repeated on retry.', 'detect': 'Duplicates.',
         'instead': 'Idempotency keys.', 'caveat': 'Spark-managed writes are safe.'},
    ],
    'decision': {
        'intro': 'Handle each failure deliberately.',
        'rows': [
            ('Malformed records', 'PERMISSIVE + quarantine + threshold', 'Nothing lost silently.'),
            ('Strict upstream contract', 'FAILFAST', 'Stop on contract breach.'),
            ('Files replaced while reading', 'Table format snapshots', 'Consistent reads.'),
            ('Known bad raw uploads', 'ignoreCorruptFiles + reconciliation', 'Availability with detection.'),
            ('Transient task errors', 'Default retries', 'Recover automatically.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'PERMISSIVE rows in the lab:', 'options': ['4', '5', '6', '0'], 'answer': 2,
             'explain': 'All lines kept.', 'topic': 'Modes'},
            {'q': 'DROPMALFORMED count() in the lab:', 'options': ['4', '5', '6', 'Error'], 'answer': 1,
             'explain': 'Fields not parsed.', 'topic': 'Pruning'},
            {'q': 'Rows with ignoreMissingFiles after deleting one of 4 files:', 'options': ['400', '300', '100',
                                                                                             'Error'], 'answer': 1,
             'explain': 'Silently partial.', 'topic': 'Missing'},
            {'q': 'local[4,1] with a first-attempt failure:', 'options': ['Succeeds', 'Fails', 'Hangs', 'Skips'],
             'answer': 1, 'explain': 'No retries.', 'topic': 'Retries'},
            {'q': 'Driver failure recovery is done by:', 'options': ['Spark', 'The orchestrator', 'AQE', 'YARN only'],
             'answer': 1, 'explain': 'App ends.', 'topic': 'Driver'},
            {'q': 'Side effects in tasks must be:', 'options': ['Fast', 'Idempotent', 'Cached', 'Broadcast'],
             'answer': 1, 'explain': 'Retries.', 'topic': 'Retries'},
        ],
        'assignment': '<p>Add quarantine handling to one ingestion step: PERMISSIVE read, quarantine table with source '
                      'file, bad-share threshold, and tests that inject malformed lines, a missing file and a corrupt '
                      'file.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: quarantine 4, threshold 2, tests 4. Pass: 4 of 6 and 7 of '
                   '10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['PERMISSIVE + corrupt record column for pipelines.', 'DROPMALFORMED depends on columns read.',
                  'File-skip settings hide data loss.', 'Retries fix transient faults.', 'Writes must be idempotent.'],
        'terms': [('_corrupt_record', 'Raw text of malformed rows.'), ('FetchFailed', 'Lost shuffle output.'),
                  ('maxFailures', 'Task attempts before failing.'), ('Quarantine', 'Store bad rows for review.'),
                  ('Idempotent', 'Safe to repeat.')],
        'configs': [('mode (JSON/CSV option)', 'PERMISSIVE (default)', 'Malformed handling'),
                    ('spark.sql.files.ignoreMissingFiles', 'false (default)', 'Skip missing files'),
                    ('spark.sql.files.ignoreCorruptFiles', 'false (default)', 'Skip unreadable files'),
                    ('spark.task.maxFailures', '4 (default)', 'Task attempts'),
                    ('spark.excludeOnFailure.enabled', 'false (default)', 'Exclude failing nodes')],
        'practices': ['Quarantine and count.', 'Reconcile with sources.', 'Idempotent writes.', 'Test failures.'],
        'talking': ['Never drop data silently.', 'Isolation beats ignoring.', 'Retries repeat side effects.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: JSON Files (data source options)',
         'url': 'https://spark.apache.org/docs/3.5.0/sql-data-sources-json.html', 'version': 'Spark 3.5.0',
         'note': 'mode, columnNameOfCorruptRecord.'},
        {'title': 'Apache Spark 3.5: Generic File Source Options',
         'url': 'https://spark.apache.org/docs/3.5.0/sql-data-sources-generic-options.html',
         'version': 'Spark 3.5.0', 'note': 'ignoreCorruptFiles, ignoreMissingFiles.'},
        {'title': 'Apache Spark 3.5: Configuration (scheduling)',
         'url': 'https://spark.apache.org/docs/3.5.0/configuration.html', 'version': 'Spark 3.5.0',
         'note': 'task.maxFailures, excludeOnFailure, speculation.'},
    ],
}
