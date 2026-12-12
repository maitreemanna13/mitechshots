"""Chapter: Spark Structured Streaming (Module 3, Real-Time Data Engineering and CDC).

Written from the Apache Spark 3.5 Structured Streaming programming guide; explanations, code, examples and diagrams
are original. Lab code: tools/course_code/spark_streaming, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'structured-streaming',
    'title': 'Spark Structured Streaming',
    'description': 'Structured Streaming from the inside: micro-batches, triggers, output modes, checkpoints, '
                   'restart after a crash and idempotent foreachBatch sinks.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-11',
    'reviewed': '2026-12-11',
    'versions': 'Apache Spark 3.5 (PySpark 3.5.0, Java 8). The lab uses the file and rate-micro-batch sources, so it '
                'runs without Kafka; the Kafka source is shown as illustrative configuration.',
    'lab_minutes': 50,
    'prerequisites': [
        'Spark execution and shuffles (Module 2).',
        'Consumer groups and delivery semantics, and CDC with Debezium (earlier in this module).',
    ],
    'objectives': [
        'Explain the micro-batch model: the unbounded table, incremental execution and triggers.',
        'Choose between append, update and complete output modes.',
        'Describe what a checkpoint stores and how a query restarts after a failure.',
        'Make a foreachBatch sink idempotent using the batch ID.',
        'Control batch size with source options and run streaming jobs as scheduled incremental jobs.',
    ],
    'why': '<p>Structured Streaming lets you write a streaming job as a DataFrame query. That is also its trap: the '
           'query looks like batch code, but it runs forever, restarts from a checkpoint, and may run the same batch '
           'twice. Engineers who understand the checkpoint and the batch lifecycle build sinks that survive restarts; '
           'others find duplicates after the first deployment.</p>'
           '<p>In the lab you crash a query in the middle of a batch, restart it, and watch Spark re-run exactly the '
           'unfinished batch. One sink duplicates it; the other ignores it.</p>',
    'roles': ['Data Engineer', 'Streaming Engineer', 'Lead Data Engineer'],
    'outcomes': [
        'A tested streaming job with a crash-and-restart test.',
        'An idempotent foreachBatch pattern you can reuse.',
        'A checklist for checkpoints, triggers and output modes.',
    ],
    'concepts': {
        'simple': '''
<p>Structured Streaming treats a stream as a table that keeps growing. You write a normal DataFrame query over it, and
Spark runs that query <strong>incrementally</strong>: each <strong>micro-batch</strong> processes only the new rows
and updates the result.</p>
<ul>
<li><strong>Source</strong>: where new data comes from (Kafka, files arriving in a folder, Delta tables, test sources
such as rate).</li>
<li><strong>Sink</strong>: where results go (Kafka, files, Delta tables, <code>foreachBatch</code> for anything
else).</li>
<li><strong>Trigger</strong>: when to run a batch: as soon as the previous one finishes (the default), on a fixed
interval, or <code>availableNow</code> (process everything available now, in batches, then stop).</li>
<li><strong>Checkpoint</strong>: a folder where Spark records progress, so a restarted query continues where it
stopped.</li>
</ul>''',
        'intermediate': '''
<p><strong>Batch size.</strong> Sources limit how much each batch takes: <code>maxFilesPerTrigger</code> for files,
<code>maxOffsetsPerTrigger</code> for Kafka. In the lab, three files with one file per trigger give three batches of
4 rows each.</p>
<p><strong>Output modes</strong> say which rows of the result reach the sink after each batch:</p>
<ul>
<li><strong>complete</strong>: the whole result table every time (only for aggregations; fine for small results).</li>
<li><strong>update</strong>: only rows that changed in this batch.</li>
<li><strong>append</strong>: only rows that will never change again. For an aggregation that needs a watermark, so
Spark knows when a group is final; without one, Spark refuses the query, as the lab shows with an
<code>AnalysisException</code>. Watermarks are the subject of a later chapter.</li>
</ul>
<p><strong>Kafka as a source</strong> gives columns <code>key</code>, <code>value</code> (binary), <code>topic</code>,
<code>partition</code>, <code>offset</code> and <code>timestamp</code>. Spark tracks Kafka offsets in its own
checkpoint, not in consumer group commits, so lag tools that read group offsets do not see a Structured Streaming
query unless you monitor its progress instead.</p>
<p><strong>availableNow</strong> turns a streaming query into an incremental batch job: schedule it hourly, it
processes what arrived since the last run, then stops. It respects batch-size limits and keeps exactly the same
checkpoint semantics.</p>''',
        'advanced': '''
<p><strong>The batch lifecycle and the checkpoint.</strong> For each batch Spark (1) decides the input range and
writes it to the checkpoint's <code>offsets</code> log, (2) runs the batch and writes to the sink, (3) writes a
<code>commits</code> entry. On restart it reads both logs: if the last batch has offsets but no commit, it runs that
batch again, with the same batch ID and the same input range.</p>
<p>The lab shows exactly this. Run 1 crashes after the sink wrote batch 1: the checkpoint has offsets for batches 0
and 1 but a commit only for 0. Run 2 re-runs batch 1, then batch 2. Run 3, after two new files arrive, runs batches 3
and 4 only.</p>
<p><strong>Sinks decide the guarantee.</strong> Sources are replayable and the checkpoint is exact, so the end-to-end
guarantee depends on whether the sink tolerates a repeated batch:</p>
<ul>
<li>The built-in file sink records committed files in a <code>_spark_metadata</code> log, so readers of the folder see
each batch once. Delta Lake's sink records the query ID and batch ID in its transaction log for the same effect.</li>
<li><code>foreachBatch</code> is at least once. Make it idempotent: record the batch ID in the same transaction as the
data and skip batch IDs already written, or write with a MERGE on a business key. The lab's naive sink ends with 24
rows and 4 duplicates; the idempotent sink has 20 rows and none.</li>
<li>The Kafka sink is at least once; downstream consumers deduplicate by key or event ID.</li>
</ul>
<p><strong>Do not change the query freely.</strong> A checkpoint is tied to the query's shape. Adding a filter or a
column is usually fine; changing aggregation keys, stateful operators or the source can make the checkpoint unusable.
The programming guide lists which changes are allowed.</p>''',
        'architect': '''
<p><strong>Streaming or scheduled incremental?</strong> A continuously running query gives seconds of latency and
holds a cluster all the time. <code>availableNow</code> on a schedule gives minutes of latency at a fraction of the
cost, with the same code and checkpoint. Many "real-time" requirements are met by a 5- or 15-minute schedule.</p>
<p><strong>Checkpoints are production state.</strong> Store them on durable storage, one per query, never shared.
Back them up with the output they describe; restoring a sink without its checkpoint (or the reverse) causes gaps or
duplicates. Deleting a checkpoint to "fix" a query restarts it from the source's starting position.</p>
<p><strong>Observability.</strong> Each batch reports progress (<code>numInputRows</code>, input and processing rates,
batch duration, state size, watermark). Alert when processing rate stays below input rate, when batch duration
exceeds the trigger interval, and when the query stops. A <code>StreamingQueryListener</code> can push progress to
your metrics system.</p>
<p><strong>Rate sources for tests.</strong> <code>rate-micro-batch</code> produces a fixed number of rows per batch
with timestamps you set, which makes streaming tests deterministic; the lab shows rows 0 to 8 in three batches one
second apart. The plain <code>rate</code> source depends on wall-clock time.</p>''',
    },
    'diagrams': [
        {
            'id': 'unbounded-table',
            'title': 'A stream as a growing table',
            'caption': 'Each trigger adds new rows; the query runs on just those rows and updates the result.',
            'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="ut-t ut-d" class="dg">
<title id="ut-t">Incremental execution</title>
<desc id="ut-d">Input files arrive over time. Batch 0 reads file 0, batch 1 reads file 1, batch 2 reads file 2. Each batch updates the result table: totals per merchant. The checkpoint records offsets and commits for each batch.</desc>
<g class="dg-box"><rect x="10" y="30" width="110" height="36" rx="3"/><rect x="10" y="76" width="110" height="36" rx="3"/><rect x="10" y="122" width="110" height="36" rx="3"/></g>
<g class="dg-mut"><text x="20" y="53">payments-00</text><text x="20" y="99">payments-01</text><text x="20" y="145">payments-02</text></g>
<g class="dg-acc"><rect x="170" y="30" width="130" height="36" rx="3"/><rect x="170" y="76" width="130" height="36" rx="3"/><rect x="170" y="122" width="130" height="36" rx="3"/></g>
<g class="dg-txt"><text x="180" y="53">batch 0: 4 rows</text><text x="180" y="99">batch 1: 4 rows</text><text x="180" y="145">batch 2: 4 rows</text></g>
<g class="dg-line"><line x1="120" y1="48" x2="170" y2="48"/><line x1="120" y1="94" x2="170" y2="94"/><line x1="120" y1="140" x2="170" y2="140"/>
<line x1="300" y1="48" x2="340" y2="90"/><line x1="300" y1="94" x2="340" y2="94"/><line x1="300" y1="140" x2="340" y2="100"/></g>
<rect class="dg-box" x="340" y="60" width="140" height="70" rx="4"/>
<text class="dg-txt" x="352" y="82">result table</text><text class="dg-mut" x="352" y="102">m0: 6, amount 66</text><text class="dg-mut" x="352" y="120">m1: 6, amount 72</text>
<rect class="dg-warn" x="500" y="60" width="130" height="70" rx="4"/>
<text class="dg-txt" x="512" y="82">checkpoint</text><text class="dg-mut" x="512" y="102">offsets/0, 1, 2</text><text class="dg-mut" x="512" y="120">commits/0, 1, 2</text>
</svg>''',
        },
        {
            'id': 'restart',
            'title': 'Crash and restart',
            'caption': 'From the lab: a batch with offsets but no commit is run again with the same batch ID.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="rs-t rs-d" class="dg">
<title id="rs-t">Restart from checkpoint</title>
<desc id="rs-d">Run 1: batch 0 completes and commits; batch 1 writes to the sink, then the query crashes before the commit. Run 2: Spark sees offsets for batch 1 without a commit, runs batch 1 again, then batch 2. A naive sink now holds batch 1 twice; an idempotent sink skips the repeated batch ID.</desc>
<text class="dg-txt" x="10" y="40">run 1</text>
<rect class="dg-acc" x="80" y="24" width="120" height="28" rx="3"/><rect class="dg-warn" x="210" y="24" width="190" height="28" rx="3"/>
<g class="dg-mut"><text x="90" y="43">batch 0 + commit</text><text x="220" y="43">batch 1 written, crash</text></g>
<text class="dg-txt" x="10" y="100">run 2</text>
<rect class="dg-warn" x="210" y="84" width="190" height="28" rx="3"/><rect class="dg-acc" x="410" y="84" width="120" height="28" rx="3"/>
<g class="dg-mut"><text x="220" y="103">batch 1 again (same ID)</text><text x="420" y="103">batch 2 + commit</text></g>
<g class="dg-txt"><text x="10" y="160">naive sink: 24 rows, 4 duplicates</text><text x="330" y="160">idempotent sink: 20 rows, 0 duplicates</text></g>
</svg>''',
        },
        {
            'id': 'output-modes',
            'title': 'Output modes',
            'caption': 'What reaches the sink after each batch for an aggregation.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="om-t om-d" class="dg">
<title id="om-t">Complete, update and append</title>
<desc id="om-d">Complete writes the whole result table after every batch. Update writes only rows that changed in the batch. Append writes rows only once they are final, which for aggregations requires a watermark.</desc>
<g class="dg-box"><rect x="10" y="20" width="200" height="120" rx="4"/><rect x="220" y="20" width="200" height="120" rx="4"/></g>
<rect class="dg-acc" x="430" y="20" width="200" height="120" rx="4"/>
<g class="dg-txt"><text x="22" y="44">complete</text><text x="232" y="44">update</text><text x="442" y="44">append</text></g>
<g class="dg-mut"><text x="22" y="70">whole result</text><text x="22" y="90">every batch</text><text x="22" y="110">aggregations only</text>
<text x="232" y="70">changed rows only</text><text x="232" y="90">sink must upsert</text>
<text x="442" y="70">final rows only</text><text x="442" y="90">aggregations need</text><text x="442" y="110">a watermark</text></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Run file-source micro-batches, see output mode rules, crash a foreachBatch query and restart it from '
                'its checkpoint, and compare a naive and an idempotent sink.',
        'setup': '<p>PySpark 3.5 and Java 8 or later. No Kafka needed. The lab writes input files and checkpoints to '
                 'a temporary folder and deletes it at the end. Expect a few minutes on a laptop: each micro-batch '
                 'has fixed overhead.</p>',
        'steps': [
            '<strong>Read <code>Targets.write</code>:</strong> the naive table appends; the idempotent table checks '
            'the batch ID inside one transaction.',
            '<strong>Run</strong> <code>python stream_lab.py</code>.',
            '<strong>Section 3:</strong> match the checkpoint listing (offsets 0 and 1, commit 0) with the batches run '
            'by the restart.',
            '<strong>Explain</strong> why the naive sink has exactly 4 duplicates.',
            '<strong>Run the tests</strong>: <code>python -m unittest test_stream_lab.py</code>.',
        ],
        'code': [
            {'title': 'stream_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'spark_streaming/stream_lab.py',
             'output': 'spark_streaming/stream_lab'},
            {'title': 'test_stream_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'spark_streaming/test_stream_lab.py'},
        ],
        'verify': '''<ul>
<li>Section 1: three batches of 4 rows; m0 6 payments (66), m1 6 payments (72).</li>
<li>Append mode with an aggregation and no watermark raises an AnalysisException.</li>
<li>Run 1 runs batches 0 and 1 and fails; the checkpoint has offsets for 0 and 1 and a commit for 0.</li>
<li>Run 2 runs batches 1 and 2; run 3 runs 3 and 4.</li>
<li>Naive sink 24 rows with 4 duplicates; idempotent sink 20 rows, none.</li>
</ul>''',
        'extend': '''<ul>
<li>Replace the batch-ID check with a MERGE on <code>payment_id</code> and show it also survives a deleted
checkpoint.</li>
<li>Write to the file sink and read the folder back after a crash.</li>
<li>Add a <code>StreamingQueryListener</code> that prints each batch's progress.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-foreachbatch-dupes',
            'title': 'Duplicates in the warehouse after every deployment',
            'industry': 'Payments',
            'kind': 'Incident',
            'context': 'A streaming job wrote each micro-batch to a warehouse table with foreachBatch and plain '
                       'inserts.',
            'architecture': 'Kafka source, foreachBatch JDBC append, checkpoint on object storage.',
            'volume': 'Illustrative: thousands of rows per batch.',
            'problem': 'Each restart left one batch of duplicates.',
            'symptoms': '<ul><li>Duplicate payment IDs with the same batch timing.</li></ul>',
            'impact': 'Overstated revenue in dashboards.',
            'investigation': '<ol><li>Compare duplicate times with restarts.</li><li>Inspect offsets and commits in '
                             'the checkpoint.</li></ol>',
            'root_cause': 'The batch in flight at shutdown was rerun after restart; the sink was not idempotent.',
            'mitigation': 'Deduplicate the table by payment ID.',
            'solution': 'Write through a staging table and MERGE on payment ID, or record batch IDs in the same '
                        'transaction.',
            'steps': '<ol><li>Change the sink.</li><li>Add a restart test.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Idempotent foreachBatch with MERGE',
                     'src': '''def upsert(batch_df, batch_id):
    batch_df.createOrReplaceTempView("updates")
    batch_df.sparkSession.sql("""
        MERGE INTO payments t USING updates s ON t.payment_id = s.payment_id
        WHEN NOT MATCHED THEN INSERT *""")

query = stream.writeStream.foreachBatch(upsert).option("checkpointLocation", ckpt).start()'''},
            'alternatives': '<ul><li>Delta sink with built-in idempotency.</li></ul>',
            'tradeoffs': 'MERGE costs more than append.',
            'validation': 'Kill the job mid-batch in staging; counts match.',
            'monitoring': 'Duplicate key checks.',
            'interview': '"foreachBatch is at least once; we made the write idempotent by key."',
        },
        {
            'id': 'sc-always-on',
            'title': 'A 24/7 cluster for hourly reports',
            'industry': 'Retail',
            'kind': 'Cost review',
            'context': 'A streaming query ran continuously to feed reports read once an hour.',
            'architecture': 'Default trigger, dedicated cluster.',
            'volume': 'Illustrative.',
            'problem': 'Cost far above the need.',
            'symptoms': '<ul><li>Cluster mostly idle between small batches.</li></ul>',
            'impact': 'Avoidable spend.',
            'investigation': '<ol><li>Compare required freshness with actual latency.</li></ol>',
            'root_cause': 'Latency over-provisioned.',
            'mitigation': 'Longer trigger interval.',
            'solution': 'Run the same query with trigger(availableNow=True) every 15 minutes on a job cluster.',
            'steps': '<ol><li>Change the trigger.</li><li>Schedule.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Incremental batch',
                     'src': '''(stream.writeStream.format("delta")
    .option("checkpointLocation", ckpt)
    .trigger(availableNow=True)
    .toTable("silver.orders"))'''},
            'alternatives': '<ul><li>Plain batch with watermark columns.</li></ul>',
            'tradeoffs': 'Minutes of latency.',
            'validation': 'Freshness SLA met.',
            'monitoring': 'Run duration and data age.',
            'interview': '"Same streaming code, scheduled with availableNow."',
        },
        {
            'id': 'sc-checkpoint-change',
            'title': 'A query change that broke the checkpoint',
            'industry': 'Logistics',
            'kind': 'Incident',
            'context': 'A developer changed the grouping keys of a streaming aggregation and redeployed.',
            'architecture': 'Stateful aggregation with checkpoint.',
            'volume': 'Illustrative.',
            'problem': 'The query failed to start, or produced inconsistent state.',
            'symptoms': '<ul><li>State schema errors on restart.</li></ul>',
            'impact': 'Pipeline down.',
            'investigation': '<ol><li>Compare the change with allowed query changes.</li></ol>',
            'root_cause': 'Stateful operator changes are not compatible with existing state.',
            'mitigation': 'Roll back the code.',
            'solution': 'Deploy incompatible changes as a new query with a new checkpoint and a planned start '
                        'position, then switch consumers.',
            'steps': '<ol><li>New checkpoint.</li><li>Backfill.</li><li>Switch.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'Deployment rule',
                     'src': '''Changing grouping keys, join keys or state schema -> new query name, new checkpoint,
explicit starting offsets, parallel run, then cut-over.'''},
            'alternatives': '<ul><li>State reader to migrate state (advanced).</li></ul>',
            'tradeoffs': 'Backfill time.',
            'validation': 'Parallel run comparison.',
            'monitoring': 'Restart failures.',
            'interview': '"Checkpoints are tied to query shape; incompatible changes get a new checkpoint."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['model'], 'format': 'Conceptual',
         'q': 'What does Spark process in each micro-batch?',
         'hint': 'New rows.', 'solution': 'Only the data that arrived since the previous batch, updating the result.',
         'why': 'Incremental execution.', 'alternatives': 'Continuous processing (experimental).',
         'mistakes': 'Thinking it reprocesses everything.', 'interview': 'New input only.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['checkpoint'], 'format': 'Conceptual',
         'q': 'What is the checkpoint location for?',
         'hint': 'Restart.', 'solution': 'It stores progress (offsets, commits) and state so a restarted query '
                                         'continues where it stopped.',
         'why': 'Fault tolerance.', 'alternatives': 'None.', 'mistakes': 'Sharing between queries.',
         'interview': 'Progress and state.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['trigger'], 'format': 'Multiple choice',
         'q': 'Which trigger processes all available data and then stops?',
         'options': ['processingTime', 'availableNow', 'continuous', 'default'], 'answer': 1,
         'hint': 'Name.', 'solution': 'availableNow.', 'why': 'Incremental batch jobs.',
         'alternatives': 'once (deprecated).', 'mistakes': 'Using once, which ignores batch limits.',
         'interview': 'availableNow.', 'related': ['#concepts']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['modes'], 'format': 'Conceptual',
         'q': 'What does complete output mode write?',
         'hint': 'Whole.', 'solution': 'The whole result table after every batch.',
         'why': 'Simple for small aggregates.', 'alternatives': 'update.', 'mistakes': 'Using it for large results.',
         'interview': 'Entire result each time.', 'related': ['#diagrams']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['restart'], 'format': 'Scenario',
         'q': 'The checkpoint has offsets for batches 0 to 7 and commits for 0 to 6. What happens on restart?',
         'hint': 'Missing commit.', 'solution': 'Batch 7 is run again with the same batch ID and the same input '
                                                'range, then the query continues with batch 8.',
         'why': 'The sink may or may not have written batch 7.', 'alternatives': 'None.',
         'mistakes': 'Assuming batch 7 is skipped.', 'interview': 'Re-run the uncommitted batch.',
         'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['modes'], 'format': 'Debugging',
         'q': 'An aggregation in append mode fails to start. Why?',
         'hint': 'Final rows.', 'solution': 'Append needs to know when a group is final, which for aggregations '
                                            'requires a watermark on an event-time column.',
         'why': 'Append emits each row once.', 'alternatives': 'update or complete.',
         'mistakes': 'Removing the aggregation.', 'interview': 'Append + aggregation needs a watermark.',
         'related': ['real-time-cdc/event-time-windows-watermarks']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['kafka'], 'format': 'Configuration',
         'q': 'How do you limit each batch to 100,000 Kafka records?',
         'hint': 'Source option.', 'solution': 'option("maxOffsetsPerTrigger", 100000) on the Kafka source.',
         'why': 'Bounded batches after backlogs.', 'alternatives': 'minOffsetsPerTrigger to wait for more.',
         'mistakes': 'Setting it on the sink.', 'interview': 'maxOffsetsPerTrigger.', 'related': ['#concepts']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['kafka'], 'format': 'Conceptual',
         'q': 'Why does kafka-consumer-groups show no lag for a Structured Streaming query?',
         'hint': 'Where offsets live.', 'solution': 'Spark stores Kafka offsets in its checkpoint, not in consumer '
                                                    'group commits; monitor query progress instead.',
         'why': 'Exactly-once replay from the checkpoint.', 'alternatives': 'Listeners that publish offsets.',
         'mistakes': 'Relying on group lag.', 'interview': 'Offsets are in the checkpoint.',
         'related': ['real-time-cdc/consumer-groups-delivery']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['sinks'], 'format': 'PySpark',
         'q': 'Write a foreachBatch function that skips batch IDs already written to a target.',
         'hint': 'Same transaction.',
         'solution': 'def write(df, batch_id): with conn: if not conn.execute("SELECT 1 FROM batches WHERE id=?", '
                     '(batch_id,)).fetchone(): conn.executemany("INSERT INTO t VALUES (?,?)", rows(df)); '
                     'conn.execute("INSERT INTO batches VALUES (?)", (batch_id,))',
         'output': 'After a crash and restart, the target holds each row once (lab: 20 rows, 0 duplicates).',
         'why': 'The rerun batch has the same ID.', 'alternatives': 'MERGE by business key.',
         'mistakes': 'Recording the batch ID in a separate transaction.', 'interview': 'Batch ID with the data.',
         'related': ['#lab']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['idempotency'], 'format': 'Conceptual',
         'q': 'When does batch-ID deduplication fail, and what is more robust?',
         'hint': 'New checkpoint.', 'solution': 'If the checkpoint is deleted or the query is redeployed with a new '
                                                'checkpoint, batch IDs restart at 0 and old IDs collide or new data '
                                                'is skipped. A MERGE on a business key is robust to that.',
         'why': 'Batch IDs are per checkpoint.', 'alternatives': 'Store query ID with batch ID.',
         'mistakes': 'Batch IDs alone across redeployments.', 'interview': 'Key-based idempotency is sturdier.',
         'related': ['#concepts']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['file-sink'], 'format': 'Conceptual',
         'q': 'How does the file sink avoid duplicate files after a restart?',
         'hint': 'Metadata log.', 'solution': 'It records each batch\'s committed files in a _spark_metadata log; '
                                              'Spark readers of the folder use the log and ignore uncommitted files.',
         'why': 'Exactly once for Spark readers.', 'alternatives': 'Delta or Iceberg sinks.',
         'mistakes': 'Reading the folder with non-Spark tools, which see all files.',
         'interview': '_spark_metadata.', 'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['changes'], 'format': 'Scenario',
         'q': 'You need to add a new grouping key to a running stateful query. How do you deploy it?',
         'hint': 'Checkpoint compatibility.', 'solution': 'As a new query with a new checkpoint and chosen starting '
                                                          'offsets, run in parallel, compare, then switch.',
         'why': 'State is tied to the old keys.', 'alternatives': 'State migration with state reader tools.',
         'mistakes': 'Restarting on the old checkpoint.', 'interview': 'New checkpoint for incompatible changes.',
         'related': ['#scenarios']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Design a bronze-to-silver streaming pipeline that survives restarts without duplicates.',
         'hint': 'Source, checkpoint, sink.', 'solution': 'Replayable source (Kafka or a Delta bronze table), one '
                                                          'checkpoint per query on durable storage, idempotent sink '
                                                          '(Delta sink or MERGE by key in foreachBatch), bounded '
                                                          'batches, progress monitoring, and a tested restart '
                                                          'procedure.',
         'why': 'End-to-end guarantee needs all three.', 'alternatives': 'Kafka transactions for Kafka sinks.',
         'mistakes': 'Non-idempotent sinks.', 'interview': 'Replayable source, exact checkpoint, idempotent sink.',
         'related': ['real-time-cdc/exactly-once-idempotency']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['choice'], 'format': 'Technology selection',
         'q': 'Continuous query or scheduled availableNow for a 10-minute freshness target?',
         'hint': 'Cost and latency.', 'solution': 'Scheduled availableNow every 5 minutes usually meets it at lower '
                                                  'cost; continuous queries suit second-level latency or stateful '
                                                  'logic that must react immediately.',
         'why': 'Same code, different cost.', 'alternatives': 'Plain batch.', 'mistakes': 'Always-on by default.',
         'interview': 'Match the trigger to freshness.', 'related': ['#scenarios']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['ops'], 'format': 'Open-ended',
         'q': 'What would you monitor for a production Structured Streaming job?',
         'hint': 'Progress.', 'solution': 'Query status, batch duration against trigger interval, input versus '
                                          'processing rate, source lag (Kafka offsets behind latest), state size, '
                                          'watermark delay, sink errors and restart count.',
         'why': 'Falling behind is gradual.', 'alternatives': 'Platform dashboards.',
         'mistakes': 'Only checking that the job runs.', 'interview': 'Processing rate keeps up with input.',
         'related': ['real-time-cdc/streaming-joins-monitoring']},
    ],
    'mistakes': [
        {'title': 'Non-idempotent foreachBatch', 'why': 'Reruns duplicate data.', 'detect': 'Duplicates after '
                                                                                            'restarts.',
         'instead': 'Batch-ID or key-based idempotency.', 'caveat': 'Append-only logs may accept duplicates.'},
        {'title': 'Sharing or deleting checkpoints', 'why': 'Lost progress or corrupt state.',
         'detect': 'Reprocessing from the start.', 'instead': 'One durable checkpoint per query.',
         'caveat': 'Planned resets need a start position.'},
        {'title': 'Unbounded batches after an outage', 'why': 'One huge batch, memory pressure.',
         'detect': 'First batch after restart takes very long.', 'instead': 'maxOffsetsPerTrigger or '
                                                                             'maxFilesPerTrigger.',
         'caveat': 'Too small slows catch-up.'},
        {'title': 'Always-on for low-freshness needs', 'why': 'Idle cost.', 'detect': 'Idle clusters.',
         'instead': 'availableNow on a schedule.', 'caveat': 'Startup time per run.'},
    ],
    'decision': {
        'intro': 'Structured Streaming choices.',
        'rows': [
            ('Freshness of seconds', 'Continuous query, default or short trigger', 'Low latency.'),
            ('Freshness of minutes', 'availableNow on a schedule', 'Lower cost.'),
            ('Writing to Delta', 'Delta sink', 'Built-in idempotency.'),
            ('Writing elsewhere', 'foreachBatch with MERGE or batch-ID check', 'Idempotent.'),
            ('Large backlogs', 'maxOffsetsPerTrigger / maxFilesPerTrigger', 'Bounded batches.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'A batch with offsets but no commit is:', 'options': ['Run again on restart', 'Skipped',
                                                                       'Deleted', 'Merged'],
             'answer': 0, 'explain': 'Same ID, same input.', 'topic': 'Checkpoint'},
            {'q': 'foreachBatch delivery is:', 'options': ['At least once', 'At most once', 'Exactly once',
                                                           'Undefined'],
             'answer': 0, 'explain': 'Batches can rerun.', 'topic': 'Sinks'},
            {'q': 'maxFilesPerTrigger controls:', 'options': ['Files per batch', 'Output files', 'Partitions',
                                                              'Retries'],
             'answer': 0, 'explain': 'Source rate limit.', 'topic': 'Sources'},
            {'q': 'update output mode writes:', 'options': ['Changed rows', 'All rows', 'Final rows', 'Nothing'],
             'answer': 0, 'explain': 'Changed in this batch.', 'topic': 'Modes'},
            {'q': 'Spark stores Kafka offsets for a query in:', 'options': ['Its checkpoint', 'Consumer groups',
                                                                           'ZooKeeper', 'The sink'],
             'answer': 0, 'explain': 'Offsets log.', 'topic': 'Kafka'},
            {'q': 'rate-micro-batch is useful because:', 'options': ['Rows and timestamps per batch are fixed',
                                                                     'It reads Kafka', 'It is fastest',
                                                                     'It stores state'],
             'answer': 0, 'explain': 'Deterministic tests.', 'topic': 'Testing'},
        ],
        'assignment': '<p>Change the lab\'s idempotent sink to a MERGE on payment ID, delete the checkpoint between '
                      'two runs, and show the target still has no duplicates. Write a one-page restart runbook for '
                      'your own streaming job.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: code 4, test 2, runbook 4. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Stream = growing table; micro-batches process new rows.', 'Checkpoint: offsets, commits, state.',
                  'Uncommitted batch reruns with the same ID.', 'complete / update / append.',
                  'Append + aggregation needs a watermark.', 'foreachBatch is at least once.',
                  'availableNow = incremental batch.'],
        'terms': [('Micro-batch', 'One incremental execution of the query.'),
                  ('Trigger', 'When the next batch runs.'), ('Offsets log', 'Planned input range per batch.'),
                  ('Commits log', 'Batches that finished.'), ('foreachBatch', 'Custom sink per micro-batch.')],
        'configs': [('checkpointLocation', 'required for production', 'Progress and state'),
                    ('maxFilesPerTrigger', 'unlimited', 'Files per batch'),
                    ('maxOffsetsPerTrigger', 'unlimited', 'Kafka records per batch'),
                    ('trigger(availableNow=True)', 'off', 'Process all and stop'),
                    ('spark.sql.streaming.minBatchesToRetain', '100 (default)', 'Checkpoint history kept')],
        'practices': ['Idempotent sinks.', 'One checkpoint per query.', 'Bounded batches.', 'Monitor progress.'],
        'talking': ['Source + checkpoint + sink decide the guarantee.', 'availableNow is streaming on a schedule.',
                    'Checkpoints are tied to query shape.'],
    },
    'references': [
        {'title': 'Apache Spark 3.5: Structured Streaming programming guide',
         'url': 'https://spark.apache.org/docs/3.5.0/structured-streaming-programming-guide.html',
         'version': 'Spark 3.5.0', 'note': 'Model, output modes, triggers, sinks, fault tolerance, allowed query '
                                           'changes.'},
        {'title': 'Apache Spark 3.5: Structured Streaming + Kafka integration guide',
         'url': 'https://spark.apache.org/docs/3.5.0/structured-streaming-kafka-integration.html',
         'version': 'Spark 3.5.0', 'note': 'Kafka source columns and options, offset tracking.'},
        {'title': 'PySpark 3.5: DataStreamWriter.foreachBatch',
         'url': 'https://spark.apache.org/docs/3.5.0/api/python/reference/pyspark.ss/api/'
                'pyspark.sql.streaming.DataStreamWriter.foreachBatch.html',
         'version': 'Spark 3.5.0', 'note': 'foreachBatch semantics.'},
        {'title': 'Delta Lake documentation: Table streaming reads and writes',
         'url': 'https://docs.delta.io/latest/delta-streaming.html', 'version': 'current',
         'note': 'Idempotent streaming writes to Delta.'},
    ],
}
