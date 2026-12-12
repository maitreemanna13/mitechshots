"""Chapter: Auto Loader and Photon (Module 4, Modern Data Lakehouse and Databricks).

Written from the Databricks documentation on Auto Loader (schema inference and evolution, file detection modes) and
Photon; explanations, code, examples and diagrams are original. Databricks is not used by this course's tests: the
lab is a tested model of Auto Loader's documented schema behaviour in tools/course_code/autoloader_model, and
Databricks code is marked illustrative.
"""

CHAPTER = {
    'slug': 'auto-loader-photon',
    'title': 'Auto Loader and Photon',
    'description': 'How Auto Loader discovers files, infers and evolves schemas and rescues bad data, and what Photon '
                   'changes about query execution and cost.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-12',
    'reviewed': '2026-12-11',
    'versions': 'Databricks documentation as of December 2026. Model tested with Python 3.10.',
    'lab_minutes': 40,
    'prerequisites': ['Spark Structured Streaming (Module 3) and Schema Evolution and Change Data Feed (this '
                      'module).'],
    'objectives': [
        'Explain how Auto Loader tracks files and why it reads each file once.',
        'Compare directory listing and file notification modes.',
        'Predict the result of each schema evolution mode on new columns and bad values.',
        'Use the rescued data column to keep bad records without losing them.',
        'Explain what Photon accelerates, when it falls back, and how to judge its cost.',
    ],
    'why': '<p>Landing files is where most lakehouse pipelines start, and where most silent data loss happens: a new '
           'column ignored, a value of the wrong type turned into NULL, a file read twice after a restart. Auto '
           'Loader handles these with documented rules that are easy to get wrong if you assume its defaults.</p>'
           '<p>The lab models those rules on three files (a clean one, one with a bad value and one with a new '
           'column) under every schema evolution mode, so you can predict what a real stream will do before you '
           'deploy it.</p>',
    'roles': ['Data Engineer', 'Analytics Engineer'],
    'outcomes': ['A tested model of Auto Loader schema handling.', 'A configuration checklist for ingestion.',
                 'A method for evaluating Photon on your workloads.'],
    'concepts': {
        'simple': '''
<ul>
<li><strong>Auto Loader</strong> is the <code>cloudFiles</code> streaming source: it picks up new files in cloud
storage and records each file it has processed in the stream's checkpoint, so a restart does not read files again.</li>
<li><strong>File detection</strong>: <em>directory listing</em> (the default) lists the folder; <em>file
notification</em> uses cloud events, which Databricks recommends for most workloads, now through file events on the
external location.</li>
<li><strong>Schema inference</strong>: without a schema, Auto Loader samples files and stores the schema in the
schema location. For JSON and CSV every column is inferred as a string unless
<code>cloudFiles.inferColumnTypes</code> is true.</li>
<li><strong>Photon</strong>: Databricks' vectorised query engine, compatible with Spark APIs, that runs supported
operations faster and falls back to Spark for the rest.</li>
</ul>''',
        'intermediate': '''
<p><strong>Schema evolution modes</strong> (<code>cloudFiles.schemaEvolutionMode</code>):</p>
<ul>
<li><code>addNewColumns</code>, the default when no schema is given: a new column is added to the schema, then the
stream stops with <code>UnknownFieldException</code>; when restarted (for example by job retries) it continues with
the new column.</li>
<li><code>rescue</code>: the schema never changes and the stream never stops; unknown columns go to
<code>_rescued_data</code>.</li>
<li><code>failOnNewColumns</code>: the stream stops until someone changes the schema or removes the file.</li>
<li><code>none</code>, the default when you provide a schema: new columns are ignored and nothing is rescued unless
a rescued data column is configured.</li>
</ul>
<p><strong>The rescued data column</strong> holds, as JSON with the source file path, values that did not fit:
unknown columns (in rescue mode), type mismatches and case mismatches. In the lab, with type inference on, the value
<code>"n/a"</code> in a double column becomes NULL with
<code>{"amount": "n/a", "_file_path": "orders/2026-03-02.json"}</code> rescued.</p>
<p><strong>The surprise in the defaults</strong>: with no schema and no <code>inferColumnTypes</code>, every column is
a string, so <code>"n/a"</code> is a perfectly valid amount and nothing is rescued. Type problems then appear later,
in silver.</p>''',
        'advanced': '''
<p><strong>Choosing a mode.</strong> Bronze layers usually want every record kept and the pipeline running:
<code>addNewColumns</code> with job retries, or <code>rescue</code> with an alert on non-null
<code>_rescued_data</code>. Contracts with strict producers may prefer <code>failOnNewColumns</code>, so a schema
change is a reviewed event. <code>none</code> without a rescued data column loses data silently and should be a
deliberate choice.</p>
<p><strong>Schema hints</strong> (<code>cloudFiles.schemaHints</code>) fix the type of known columns while inference
handles the rest, which avoids the all-strings default for important fields.</p>
<p><strong>Photon in practice.</strong> Photon helps scans, filters, joins and aggregations on columnar data,
especially with Delta and Parquet. It does not speed up Python UDFs or code that is not SQL or DataFrame operations,
and unsupported operations run in Spark. Photon compute is billed at its own rate, so judge it per workload: run the
same job with and without Photon, compare run time and billed DBUs, and keep it where the cost per run falls. The
query profile shows which operators ran in Photon.</p>''',
        'architect': '''
<p><strong>Ingestion standard.</strong> One Auto Loader stream per source folder, writing to a bronze Delta table,
with: an explicit schema location; type inference or hints for key columns; a rescued data column; schema evolution
mode chosen per source contract; <code>trigger(availableNow=True)</code> on a schedule unless latency needs a
continuous stream; and file events for large or busy folders.</p>
<p><strong>Monitor the edges.</strong> Count rows with non-null <code>_rescued_data</code> per load and alert on
changes; record schema changes from the schema location; and watch backlog (files and bytes waiting), which the
stream's progress metrics report.</p>
<p><strong>Engines as a cost decision.</strong> Treat Photon like any other compute option: measured cost per unit of
work decides. Many SQL-heavy pipelines benefit; Python-UDF-heavy ones may not.</p>''',
    },
    'diagrams': [
        {
            'id': 'autoloader-flow',
            'title': 'Auto Loader from landing folder to bronze',
            'caption': 'Files are discovered, read once, matched to the schema, and bad values kept in '
                       '_rescued_data.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="al-t al-d" class="dg">
<title id="al-t">Auto Loader flow</title>
<desc id="al-d">New files in a landing folder are discovered by directory listing or file events. Auto Loader checks the checkpoint so each file is read once, applies the schema from the schema location, sends unmatched values to the rescued data column, and writes to a bronze Delta table.</desc>
<g class="dg-box"><rect x="10" y="50" width="110" height="60" rx="4"/><rect x="510" y="50" width="120" height="60" rx="4"/></g>
<g class="dg-txt"><text x="20" y="76">landing</text><text x="520" y="76">bronze Delta</text></g>
<g class="dg-mut"><text x="20" y="96">new files</text><text x="520" y="96">+ _rescued_data</text></g>
<rect class="dg-acc" x="160" y="30" width="310" height="100" rx="4"/>
<g class="dg-txt"><text x="172" y="54">Auto Loader (cloudFiles)</text></g>
<g class="dg-mut"><text x="172" y="76">discover: listing or file events</text><text x="172" y="96">checkpoint: each file once</text><text x="172" y="116">schema location + evolution mode</text></g>
<g class="dg-line"><line x1="120" y1="80" x2="160" y2="80"/><line x1="470" y1="80" x2="510" y2="80"/></g>
</svg>''',
        },
        {
            'id': 'modes',
            'title': 'Schema evolution modes on a new column',
            'caption': 'From the lab: what happens when a file brings a new column "channel".',
            'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="md-t md-d" class="dg">
<title id="md-t">Schema evolution modes</title>
<desc id="md-d">addNewColumns: schema gains the column, the stream stops once, and continues after a restart. rescue: schema unchanged, the value goes to the rescued data column, no stop. failOnNewColumns: stream stops and the file stays unprocessed. none: the column is ignored and lost.</desc>
<g class="dg-acc"><rect x="10" y="15" width="620" height="36" rx="3"/><rect x="10" y="57" width="620" height="36" rx="3"/></g>
<g class="dg-warn"><rect x="10" y="99" width="620" height="36" rx="3"/><rect x="10" y="141" width="620" height="36" rx="3"/></g>
<g class="dg-txt"><text x="20" y="38">addNewColumns: column added, one stop, continues after restart</text>
<text x="20" y="80">rescue: schema unchanged, value kept in _rescued_data, no stop</text>
<text x="20" y="122">failOnNewColumns: stops; file left unprocessed until someone acts</text>
<text x="20" y="164">none (schema given): column ignored, value lost</text></g>
</svg>''',
        },
        {
            'id': 'photon',
            'title': 'Photon and Spark in one query',
            'caption': 'Supported operators run in Photon; the rest fall back to Spark. Judge Photon by cost per run.',
            'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="ph-t ph-d" class="dg">
<title id="ph-t">Photon fallback</title>
<desc id="ph-d">A query plan: scan, filter, join and aggregate run in Photon. A Python UDF step runs in Spark. Results combine into one output.</desc>
<g class="dg-acc"><rect x="10" y="50" width="100" height="44" rx="4"/><rect x="125" y="50" width="100" height="44" rx="4"/><rect x="240" y="50" width="100" height="44" rx="4"/><rect x="355" y="50" width="100" height="44" rx="4"/></g>
<rect class="dg-warn" x="470" y="50" width="160" height="44" rx="4"/>
<g class="dg-txt"><text x="22" y="76">scan</text><text x="137" y="76">filter</text><text x="252" y="76">join</text><text x="367" y="76">aggregate</text><text x="482" y="76">Python UDF</text></g>
<g class="dg-mut"><text x="10" y="120">Photon</text><text x="482" y="120">Spark (fallback)</text></g>
<g class="dg-line"><line x1="110" y1="72" x2="125" y2="72"/><line x1="225" y1="72" x2="240" y2="72"/><line x1="340" y1="72" x2="355" y2="72"/><line x1="455" y1="72" x2="470" y2="72"/></g>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Predict and check what each Auto Loader schema mode does with a bad value and a new column.',
        'setup': '<p>Python 3.10 or later. No Databricks account needed. '
                 'Part 2 also needs Java 8, 11 or 17, PySpark 3.5 and <code>pip install delta-spark==3.2.0</code>.</p>',
        'steps': [
            '<strong>Read</strong> <code>FILES</code> in <code>autoloader_lab.py</code>.',
            '<strong>Predict</strong>, for each mode, the final schema, the number of stops and where "n/a" and '
            '"channel" end up.',
            '<strong>Run</strong> <code>python autoloader_lab.py</code> and compare.',
            '<strong>Explain</strong> why the default (no inferColumnTypes) rescues nothing.',
            '<strong>Run</strong> <code>python -m unittest test_autoloader.py</code>.',
            '<strong>Part 2, build the ingestion pipeline</strong>: run <code>python ingest_lab.py</code>. It loads files with a checkpointed Spark file stream, quarantines bad lines with a reason and reports fields that silver does not know. Match each result to the Auto Loader option that does the same job.',
        ],
        'code': [
            {'title': 'autoloader.py', 'lang': 'python', 'status': 'tested',
             'file': 'autoloader_model/autoloader.py'},
            {'title': 'autoloader_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'autoloader_model/autoloader_lab.py', 'output': 'autoloader_model/autoloader_lab'},
            {'title': 'test_autoloader.py', 'lang': 'python', 'status': 'tested',
             'file': 'autoloader_model/test_autoloader.py'},
            {'title': 'Part 2, orders.py: landing files with real-feed problems', 'lang': 'python', 'status': 'tested',
             'file': 'lakehouse_pipeline/orders.py'},
            {'title': 'Part 2, pipeline.py: file stream to bronze, silver and quarantine', 'lang': 'python', 'status': 'tested',
             'file': 'lakehouse_pipeline/pipeline.py'},
            {'title': 'Part 2, ingest_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'lakehouse_pipeline/ingest_lab.py',
             'output': 'lakehouse_pipeline/ingest_lab'},
            {'title': 'The same stream on Databricks', 'lang': 'python', 'status': 'illustrative',
             'src': '''(spark.readStream.format("cloudFiles")
    .option("cloudFiles.format", "json")
    .option("cloudFiles.schemaLocation", "/Volumes/main/raw/_schemas/orders")
    .option("cloudFiles.inferColumnTypes", "true")
    .option("cloudFiles.schemaEvolutionMode", "addNewColumns")
    .load("/Volumes/main/raw/landing/orders")
  .writeStream
    .option("checkpointLocation", "/Volumes/main/raw/_checkpoints/orders")
    .trigger(availableNow=True)
    .toTable("main.bronze.orders"))'''},
        ],
        'verify': '''<ul>
<li>Default: all four columns strings, one stop, nothing rescued.</li>
<li>With inferColumnTypes: amount double, "n/a" rescued with its file path, channel added after one stop.</li>
<li>rescue: no stop, channel in _rescued_data. failOnNewColumns: the third file left unprocessed. none: channel
lost.</li>
<li>Running the same files again adds no rows.</li>
<li>Part 2: 6 lines, then 0 on the second run, then 3; two lines quarantined; the new field channel is reported; bronze reconciles with silver.</li>
</ul>''',
        'extend': '''<ul>
<li>Add schema hints to the model and fix <code>amount</code> as double without full inference.</li>
<li>Add a check that alerts when more than 1% of a load has non-null _rescued_data.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-silent-strings',
            'title': 'Amounts that were never numbers',
            'industry': 'E-commerce', 'kind': 'Data quality',
            'context': 'An Auto Loader stream ingested order JSON with no schema.',
            'architecture': 'Auto Loader defaults into bronze; casts in silver.',
            'volume': 'Illustrative.',
            'problem': 'Silver showed NULL amounts for some orders.',
            'symptoms': '<ul><li>Bronze amount column typed string.</li><li>_rescued_data always NULL.</li></ul>',
            'impact': 'Revenue under-reported.',
            'investigation': '<ol><li>Checked inferred schema.</li><li>Found values like "n/a".</li></ol>',
            'root_cause': 'JSON columns infer as strings by default, so bad values passed bronze unchecked and '
                          'became NULL on cast.',
            'mitigation': 'try_cast with a quarantine table.',
            'solution': 'inferColumnTypes or schema hints for amount, so bad values land in _rescued_data at bronze '
                        'with their file path.',
            'steps': '<ol><li>Hints.</li><li>Alert on rescued rows.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Schema hint',
                     'src': '.option("cloudFiles.schemaHints", "amount DOUBLE, order_ts TIMESTAMP")'},
            'alternatives': '<ul><li>Explicit schema with rescuedDataColumn.</li></ul>',
            'tradeoffs': 'Schema decisions earlier.',
            'validation': 'Rescued counts match known bad files.',
            'monitoring': 'Rescued rows per load.',
            'interview': '"Know the defaults: JSON infers strings, so type problems hide until silver."',
        },
        {
            'id': 'sc-stops',
            'title': 'A stream that stopped every Monday',
            'industry': 'Media', 'kind': 'Operations',
            'context': 'A producer added fields most weeks.',
            'architecture': 'Auto Loader with addNewColumns, run manually.',
            'volume': 'Illustrative.',
            'problem': 'The stream stopped and stayed stopped until someone restarted it.',
            'symptoms': '<ul><li>UnknownFieldException after each producer release.</li></ul>',
            'impact': 'Stale bronze data.',
            'investigation': '<ol><li>Read the mode documentation.</li></ol>',
            'root_cause': 'addNewColumns stops the stream by design after adding columns; nothing restarted it.',
            'mitigation': 'Manual restarts.',
            'solution': 'Run the stream as a job with retries so the restart is automatic.',
            'steps': '<ol><li>Job with retries.</li><li>Alert on schema changes.</li></ol>',
            'code': {'lang': 'text', 'status': 'illustrative', 'title': 'The lab\'s trace',
                     'src': 'addNewColumns: stops 1; files left unprocessed: [] (after restart)'},
            'alternatives': '<ul><li>rescue mode.</li></ul>',
            'tradeoffs': 'Automatic schema growth.',
            'validation': 'No manual restarts for a quarter.',
            'monitoring': 'Schema changes per week.',
            'interview': '"addNewColumns stops on purpose; let job retries restart it."',
        },
        {
            'id': 'sc-photon-eval',
            'title': 'Deciding where Photon pays',
            'industry': 'Insurance', 'kind': 'Cost design',
            'context': 'A platform team considered enabling Photon on all job clusters.',
            'architecture': 'Mixed SQL and Python UDF pipelines.',
            'volume': 'Illustrative.',
            'problem': 'Photon\'s own rate might raise cost for some jobs.',
            'symptoms': '<ul><li>Not applicable.</li></ul>',
            'impact': 'Not applicable.',
            'investigation': '<ol><li>Ran each job with and without Photon.</li></ol>',
            'root_cause': 'Not applicable.',
            'mitigation': 'Not applicable.',
            'solution': 'Enabled Photon where measured cost per run fell; left UDF-heavy jobs on standard runtime.',
            'steps': '<ol><li>A/B runs.</li><li>Billed DBUs per run.</li><li>Decide per job.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Cost per run from billing',
                     'src': '''SELECT usage_metadata.job_id, usage_metadata.job_run_id, sum(usage_quantity) AS dbus
FROM system.billing.usage
WHERE usage_metadata.job_id IN ('<job a>', '<job b>')
GROUP BY ALL;'''},
            'alternatives': '<ul><li>Enable everywhere.</li></ul>',
            'tradeoffs': 'Evaluation effort.',
            'validation': 'Cost per run tracked monthly.',
            'monitoring': 'DBUs per run.',
            'interview': '"Photon is a cost decision: measure cost per run with and without it."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['autoloader'], 'format': 'Conceptual',
         'q': 'How does Auto Loader avoid reading a file twice after a restart?',
         'hint': 'Checkpoint.', 'solution': 'It records processed files in the stream checkpoint.',
         'why': 'Exactly-once file ingestion.', 'alternatives': 'Manual file tracking.',
         'mistakes': 'Deleting checkpoints.', 'interview': 'Checkpoint tracks files.', 'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['inference'], 'format': 'Multiple choice',
         'q': 'Without inferColumnTypes, Auto Loader infers JSON columns as:',
         'options': ['Their natural types', 'Strings', 'Binary', 'Variant'], 'answer': 1,
         'hint': 'Documentation.', 'solution': 'Strings.', 'why': 'Safe default.',
         'alternatives': 'Schema hints.', 'mistakes': 'Assuming numbers.', 'interview': 'Strings by default.',
         'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['rescue'], 'format': 'Conceptual',
         'q': 'What does _rescued_data contain?',
         'hint': 'JSON.', 'solution': 'Values that did not match the schema (unknown columns in rescue mode, type '
                                      'and case mismatches) as JSON, with the source file path.',
         'why': 'No silent loss.', 'alternatives': 'Quarantine tables.', 'mistakes': 'Never checking it.',
         'interview': 'Keep bad data visible.', 'related': ['#concepts']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['photon'], 'format': 'Conceptual',
         'q': 'What is Photon?',
         'hint': 'Engine.', 'solution': 'Databricks\' vectorised query engine, compatible with Spark APIs, that runs '
                                        'supported operations and falls back to Spark for others.',
         'why': 'Faster SQL and DataFrame work.', 'alternatives': 'Standard runtime.',
         'mistakes': 'Expecting UDF speed-ups.', 'interview': 'Vectorised, with fallback.',
         'related': ['#concepts']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['coding'], 'format': 'Coding',
         'q': 'Using autoloader.py in rescue mode with type inference, what row is written for file b.json?',
         'hint': 'Schema from a.json.',
         'solution': "from autoloader import Stream, run\n"
                     "s = Stream(mode='rescue', infer_types=True)\n"
                     "run([('a.json', [{'id': 1, 'v': 2.5}]), ('b.json', [{'id': 2, 'v': 3.0, 'tag': 'x'}])], s)\n"
                     "print(s.rows[1])",
         'output': "{'id': 2, 'v': 3.0, '_rescued_data': '{\"tag\": \"x\", \"_file_path\": \"b.json\"}'}",
         'why': 'rescue never changes the schema.', 'alternatives': 'addNewColumns.',
         'mistakes': 'Expecting a tag column.', 'interview': 'Rescue keeps it in JSON.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['modes'], 'format': 'Scenario',
         'q': 'A stream using addNewColumns stops with UnknownFieldException. Is it broken?',
         'hint': 'By design.', 'solution': 'No. It added the new column to the schema and stopped; restarting '
                                           'continues with the new schema. Run it as a job with retries.',
         'why': 'Documented behaviour.', 'alternatives': 'rescue mode.', 'mistakes': 'Deleting the schema '
                                                                                     'location.',
         'interview': 'Restart is expected.', 'related': ['#scenarios']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['modes'], 'format': 'Conceptual',
         'q': 'Which mode can lose data silently?',
         'hint': 'Ignored columns.', 'solution': 'none without a rescued data column: new columns are ignored.',
         'why': 'Nothing records them.', 'alternatives': 'Add rescuedDataColumn.',
         'mistakes': 'Providing a schema and assuming evolution.', 'interview': 'Know the none default.',
         'related': ['#lab']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['detection'], 'format': 'Technology selection',
         'q': 'Directory listing or file notification for a folder receiving many files per minute?',
         'hint': 'Listing cost.', 'solution': 'File notification (file events), which Databricks recommends for most '
                                              'workloads; listing a large busy folder repeatedly is slow and '
                                              'costly.',
         'why': 'Scales with events, not folder size.', 'alternatives': 'Listing for small folders.',
         'mistakes': 'Listing huge folders.', 'interview': 'Events for scale.', 'related': ['#concepts']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Choose a schema evolution mode for a partner feed governed by a contract.',
         'hint': 'Reviewed changes.', 'solution': 'failOnNewColumns, so any change stops ingestion for review, with '
                                                  'alerts; or rescue if availability matters more, with alerts on '
                                                  'rescued rows.',
         'why': 'Contracts mean changes are events.', 'alternatives': 'addNewColumns.',
         'mistakes': 'Silent acceptance.', 'interview': 'Mode follows the contract.', 'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['hints'], 'format': 'Configuration',
         'q': 'How do you fix the type of two columns while inferring the rest?',
         'hint': 'Hints.', 'solution': 'cloudFiles.schemaHints, for example "amount DOUBLE, order_ts TIMESTAMP".',
         'why': 'Key columns typed early.', 'alternatives': 'Full schema.', 'mistakes': 'All strings.',
         'interview': 'Hints for key fields.', 'related': ['#scenarios']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['photon'], 'format': 'Scenario',
         'q': 'Photon made a job slower per DBU. Why might that be?',
         'hint': 'Fallback and rate.', 'solution': 'Much of the job runs outside Photon (Python UDFs, unsupported '
                                                   'operators), so it pays Photon\'s rate without the speed-up.',
         'why': 'Fallback.', 'alternatives': 'Rewrite UDFs as SQL functions.', 'mistakes': 'Enabling everywhere.',
         'interview': 'Check the query profile.', 'related': ['#scenarios']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['monitoring'], 'format': 'Configuration',
         'q': 'What three things do you monitor on an Auto Loader stream?',
         'hint': 'Edges.', 'solution': 'Rows with non-null _rescued_data per load, schema changes in the schema '
                                       'location, and backlog of files and bytes waiting.',
         'why': 'They show quality, change and lag.', 'alternatives': 'Row counts only.',
         'mistakes': 'No monitoring.', 'interview': 'Quality, change, lag.', 'related': ['#concepts']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['standard'], 'format': 'Architecture design',
         'q': 'Write the ingestion standard for 300 source folders.',
         'hint': 'Architect concepts.', 'solution': 'Per-source stream to bronze with schema location, hints for key '
                                                    'columns, rescued column, mode per contract, availableNow on a '
                                                    'schedule unless latency needs continuous, file events for busy '
                                                    'folders, and shared monitoring.',
         'why': 'Consistency at scale.', 'alternatives': 'Per-team choices.', 'mistakes': 'Copy-pasted defaults.',
         'interview': 'Standardise the edges.', 'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['recovery'], 'format': 'Scenario',
         'q': 'Someone deleted an Auto Loader checkpoint. What happens and what do you do?',
         'hint': 'File tracking.', 'solution': 'The stream no longer knows which files it processed and will read '
                                               'all of them again; bronze gets duplicates. Restore the checkpoint if '
                                               'possible; otherwise deduplicate by file path and record keys, or '
                                               'start from a cut-off with a file modification filter.',
         'why': 'The checkpoint is state.', 'alternatives': 'Idempotent MERGE into bronze.',
         'mistakes': 'Treating checkpoints as disposable.', 'interview': 'Protect checkpoints.',
         'related': ['real-time-cdc/state-checkpoints-savepoints']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['cost'], 'format': 'Open-ended',
         'q': 'How do you present a Photon decision to a budget owner?',
         'hint': 'Per run.', 'solution': 'Cost and duration per run with and without Photon for each job, the jobs '
                                         'where it pays, the expected monthly change, and a review date.',
         'why': 'Evidence per workload.', 'alternatives': 'Vendor benchmarks (not your workload).',
         'mistakes': 'Generic claims.', 'interview': 'Measure your jobs.',
         'related': ['lakehouse-databricks/lakehouse-security-cost']},
    ],
    'mistakes': [
        {'title': 'Assuming typed inference', 'why': 'JSON and CSV infer strings by default.',
         'detect': 'String columns in bronze.', 'instead': 'inferColumnTypes or schema hints.', 'caveat': 'None.'},
        {'title': 'Manual restarts after schema changes', 'why': 'addNewColumns stops by design.',
         'detect': 'Stale streams.', 'instead': 'Job retries.', 'caveat': 'None.'},
        {'title': 'Schema given, no rescued column', 'why': 'New columns lost.', 'detect': 'Fields missing from '
                                                                                            'bronze.',
         'instead': 'rescuedDataColumn.', 'caveat': 'None.'},
        {'title': 'Photon everywhere without measuring', 'why': 'Own rate, fallbacks.',
         'detect': 'Cost per run up.', 'instead': 'A/B per job.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Ingestion and engine choices.',
        'rows': [
            ('Keep every record, keep running', 'addNewColumns with job retries, or rescue', 'Schema grows or '
                                                                                             'rescued.'),
            ('Contract-governed source', 'failOnNewColumns', 'Changes reviewed.'),
            ('Large busy folder', 'File events', 'No repeated listing.'),
            ('Key column types', 'Schema hints', 'Typed early.'),
            ('Photon', 'Enable where cost per run falls', 'Measured.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'The default mode with no schema is:', 'options': ['addNewColumns', 'rescue', 'none',
                                                                      'failOnNewColumns'],
             'answer': 0, 'explain': 'Documented default.', 'topic': 'Modes'},
            {'q': 'The default mode with a given schema is:', 'options': ['none', 'addNewColumns', 'rescue',
                                                                           'failOnNewColumns'],
             'answer': 0, 'explain': 'Documented default.', 'topic': 'Modes'},
            {'q': 'In rescue mode, a new column:', 'options': ['Goes to _rescued_data', 'Is added', 'Stops the stream',
                                                               'Is dropped'],
             'answer': 0, 'explain': 'Schema fixed.', 'topic': 'Rescue'},
            {'q': 'Auto Loader\'s default file detection is:', 'options': ['Directory listing', 'File events',
                                                                          'Kafka', 'Polling the database'],
             'answer': 0, 'explain': 'Documented default.', 'topic': 'Detection'},
            {'q': 'Photon falls back to Spark for:', 'options': ['Unsupported operations such as Python UDFs',
                                                                 'All joins', 'Scans', 'Nothing'],
             'answer': 0, 'explain': 'Fallback.', 'topic': 'Photon'},
            {'q': 'addNewColumns after a new column:', 'options': ['Updates the schema and stops',
                                                                    'Ignores it', 'Rescues it', 'Crashes forever'],
             'answer': 0, 'explain': 'Restart continues.', 'topic': 'Modes'},
        ],
        'assignment': '<p>Write the Auto Loader configuration for three sources with different contracts, justify '
                      'each mode, and extend the model with schema hints and a rescued-rows alert.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: configurations 4, model 3, alert 3. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Checkpoint records files: each read once.', 'JSON/CSV infer strings by default.',
                  'addNewColumns: add, stop, restart.', 'rescue: never stops, never changes schema.',
                  'none: default with a schema; can lose columns.', 'Photon: vectorised, falls back, own rate.'],
        'terms': [('cloudFiles', 'Auto Loader source.'), ('Schema location', 'Where the inferred schema lives.'),
                  ('_rescued_data', 'Values that did not fit, with file path.'),
                  ('File events', 'Notification-based discovery.'), ('Schema hints', 'Fixed types for some '
                                                                                      'columns.'),
                  ('Photon', 'Vectorised engine.')],
        'configs': [('cloudFiles.schemaEvolutionMode', 'addNewColumns / none', 'Evolution behaviour'),
                    ('cloudFiles.inferColumnTypes', 'false', 'Typed inference'),
                    ('cloudFiles.schemaHints', '-', 'Fix key column types'),
                    ('cloudFiles.schemaLocation', '-', 'Inferred schema storage'),
                    ('rescuedDataColumn', '_rescued_data when inferred', 'Rescue column')],
        'practices': ['Hints for key columns.', 'Alert on rescued rows.', 'Job retries for streams.',
                      'Measure Photon per job.'],
        'talking': ['Know the defaults.', 'Never lose data silently.', 'Photon is a cost decision.'],
    },
    'references': [
        {'title': 'Databricks documentation: Configure schema inference and evolution in Auto Loader',
         'url': 'https://docs.databricks.com/en/ingestion/cloud-object-storage/auto-loader/schema.html',
         'version': 'current', 'note': 'Modes, defaults and the rescued data column.'},
        {'title': 'Databricks documentation: Auto Loader file detection modes',
         'url': 'https://docs.databricks.com/en/ingestion/cloud-object-storage/auto-loader/'
                'file-detection-modes.html', 'version': 'current', 'note': 'Directory listing and file events.'},
        {'title': 'Databricks documentation: What is Photon?',
         'url': 'https://docs.databricks.com/en/compute/photon.html', 'version': 'current',
         'note': 'Supported operations, limitations and enabling Photon.'},
    ],
}
