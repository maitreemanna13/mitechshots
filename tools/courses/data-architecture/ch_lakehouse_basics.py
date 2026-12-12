"""Chapter: Data lake, data warehouse and lakehouse (Module 4).

Original explanations, examples and diagrams. Tested code: a Parquet folder against a Delta table under four events
(tools/course_code/lakehouse_basics) and the module's orders pipeline (tools/course_code/lakehouse_pipeline).
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'lake-warehouse-lakehouse',
    'title': 'Data Lake, Data Warehouse and Lakehouse',
    'description': 'What a table format adds to files in a data lake, how lake, warehouse and lakehouse differ, and '
                   'how bronze, silver and gold layers fit in.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'PySpark 3.5.0, Delta Lake 3.2.0, Python 3.10.',
    'lab_minutes': 45,
    'prerequisites': ['Parquet and Spark basics (Module 2).'],
    'objectives': [
        'Explain what a folder of Parquet files cannot guarantee.',
        'Compare a data lake, a data warehouse and a lakehouse by guarantees, not by product names.',
        'Describe what a table format adds: a commit log, schema checks, row changes and history.',
        'Assign responsibilities to bronze, silver and gold tables.',
        'Run a small files-to-gold pipeline and account for every input line.',
    ],
    'why': '<p>Many lakes are folders that everybody agrees to treat as tables. The agreement breaks the first time a '
           'job dies halfway, a producer changes a type, or somebody asks for one customer to be deleted. The '
           'lakehouse idea is to keep cheap open files and add the missing guarantees with a table format.</p>'
           '<p>The first lab puts a Parquet folder and a Delta table through the same four events and prints what '
           'readers see. The second builds the orders pipeline used in the rest of this module: files to bronze, '
           'silver and gold, with every line accounted for.</p>',
    'roles': ['Data Engineer', 'Analytics Engineer', 'Data Architect'],
    'outcomes': ['Evidence of what a table format changes.', 'A working bronze, silver and gold pipeline.',
                 'A way to choose between lake, warehouse and lakehouse.'],
    'concepts': {
        'simple': ul(
            '<strong>Data lake</strong>: files of any kind in cheap storage. Flexible and open; a "table" is only a '
            'folder and a convention.',
            '<strong>Data warehouse</strong>: a database that owns its storage. Transactions, schema and fast SQL; data '
            'is usually reached through that system.',
            '<strong>Lakehouse</strong>: open files in a lake plus a <em>table format</em> (Delta Lake, Apache Iceberg '
            'or Apache Hudi) that records which files make up the table, so several engines can use it with '
            'transactions and history.'),
        'intermediate': '''
<p><strong>What the folder cannot do.</strong> In the lab a job dies after writing one file. Readers of the Parquet
folder see 6 rows and a total of 210.0; readers of the Delta table still see 4 rows and 100.0, because the stray file
is not in the table's log. A string amount is accepted by the folder and then breaks every reader; Delta rejects the
write.</p>
<p><strong>Layers.</strong> <em>Bronze</em> keeps what arrived, unchanged, with its source file. <em>Silver</em> is
typed, checked and deduplicated: one row per business key. <em>Gold</em> is shaped for a question, such as revenue per
day and country. The names are a convention; the responsibilities are what matter.</p>''',
        'advanced': '''
<p><strong>Why keep raw lines in bronze?</strong> Because silver's rules will be wrong at some point. With the raw
text you can fix the rule and rebuild. In the pipeline lab a producer adds a <code>channel</code> field: silver does
not use it yet, but nothing is lost, and a query over bronze reports it.</p>
<p><strong>Account for every row.</strong> A pipeline that filters bad rows quietly will lose data without an error.
The lab reconciles instead: 9 bronze lines equal 2 quarantined lines, 2 older or repeated versions and 5 orders in
silver, and gold adds up to silver.</p>
<p><strong>Atomic does not mean correct.</strong> A table format makes each commit all-or-nothing. It does not stop you
committing the same batch twice; that needs keys and MERGE.</p>''',
        'architect': '''
<p><strong>Choose by workload.</strong> A warehouse is a good answer when the users are analysts, the data is
relational and one SQL engine is enough. A lakehouse earns its extra moving parts when several engines (Spark jobs,
SQL, streaming, machine learning) must share the same data, or when volumes make a second copy unattractive. Many
organisations sensibly run both.</p>
<p><strong>What you take on.</strong> With open tables you own file sizes, retention, catalogue and access control, or
you pay a platform to. Later chapters cover each one. Decide who owns them before the first table is created.</p>''',
    },
    'diagrams': [
        {'id': 'three-kinds', 'title': 'Lake, warehouse and lakehouse',
         'caption': 'The table format is the layer that turns open files into tables with guarantees.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="tk-t tk-d" class="dg">
<title id="tk-t">Three architectures</title>
<desc id="tk-d">Lake: engines read files directly. Warehouse: SQL users go through an engine that owns its storage. Lakehouse: several engines go through a table format over open files.</desc>
<g class="dg-txt"><text x="10" y="20">Data lake</text><text x="225" y="20">Data warehouse</text><text x="440" y="20">Lakehouse</text></g>
<g class="dg-box"><rect x="10" y="32" width="190" height="44" rx="4"/><rect x="10" y="150" width="190" height="44" rx="4"/>
<rect x="225" y="32" width="190" height="44" rx="4"/><rect x="225" y="91" width="190" height="103" rx="4"/>
<rect x="440" y="32" width="190" height="44" rx="4"/><rect x="440" y="150" width="190" height="44" rx="4"/></g>
<rect class="dg-acc" x="440" y="91" width="190" height="44" rx="4"/>
<g class="dg-mut"><text x="20" y="58">many engines</text><text x="20" y="176">open files</text><text x="20" y="118">convention only</text>
<text x="235" y="58">SQL users</text><text x="235" y="130">one engine that</text><text x="235" y="150">owns its storage</text>
<text x="450" y="58">many engines</text><text x="450" y="176">open files</text></g>
<g class="dg-txt"><text x="450" y="117">table format (log)</text></g>
<g class="dg-line"><line x1="140" y1="76" x2="140" y2="150"/><line x1="320" y1="76" x2="320" y2="91"/><line x1="535" y1="76" x2="535" y2="91"/><line x1="535" y1="135" x2="535" y2="150"/></g>
</svg>'''},
        {'id': 'crash', 'title': 'A job dies halfway: who notices?',
         'caption': 'From the lab. The same stray file is in both folders; only the log decides what is in the table.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="cr-t cr-d" class="dg">
<title id="cr-t">Effect of a half-finished write</title>
<desc id="cr-d">Parquet folder: readers see 6 rows, total 210.0. Delta table: readers see 4 rows, total 100.0.</desc>
<rect class="dg-box" x="10" y="45" width="170" height="56" rx="4"/>
<g class="dg-txt"><text x="20" y="69">job writes a file,</text><text x="20" y="89">then dies</text></g>
<rect class="dg-warn" x="250" y="10" width="380" height="52" rx="4"/><rect class="dg-acc" x="250" y="84" width="380" height="52" rx="4"/>
<g class="dg-txt"><text x="262" y="32">Parquet folder: 6 rows, 210.0</text><text x="262" y="106">Delta table: 4 rows, 100.0</text></g>
<g class="dg-mut"><text x="262" y="52">every file in the folder is read</text><text x="262" y="126">the file is not in the log, so it is ignored</text></g>
<g class="dg-line"><line x1="180" y1="65" x2="250" y2="36"/><line x1="180" y1="80" x2="250" y2="110"/></g></svg>'''},
        {'id': 'medallion', 'title': 'The orders pipeline',
         'caption': 'From the lab: 9 lines in, 5 orders out, and the other 4 explained.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="me-t me-d" class="dg">
<title id="me-t">Bronze, silver and gold</title>
<desc id="me-d">Landing files feed bronze with 9 raw lines. Bronze feeds silver with 5 orders; 2 bad lines go to quarantine and 2 are older or repeated versions. Silver feeds gold, revenue per day and country.</desc>
<g class="dg-box"><rect x="10" y="30" width="120" height="56" rx="4"/><rect x="170" y="30" width="130" height="56" rx="4"/></g>
<rect class="dg-acc" x="340" y="30" width="130" height="56" rx="4"/><rect class="dg-acc" x="510" y="30" width="120" height="56" rx="4"/>
<rect class="dg-warn" x="170" y="125" width="200" height="50" rx="4"/>
<g class="dg-txt"><text x="20" y="54">landing</text><text x="180" y="54">bronze</text><text x="350" y="54">silver</text><text x="520" y="54">gold</text><text x="180" y="147">quarantine</text></g>
<g class="dg-mut"><text x="20" y="74">3 files</text><text x="180" y="74">9 raw lines</text><text x="350" y="74">5 orders</text><text x="520" y="74">day, country</text><text x="180" y="166">2 lines with a reason</text>
<text x="392" y="150">2 older or repeated</text><text x="392" y="168">versions not kept</text></g>
<g class="dg-line"><line x1="130" y1="58" x2="170" y2="58"/><line x1="300" y1="58" x2="340" y2="58"/><line x1="470" y1="58" x2="510" y2="58"/><line x1="235" y1="86" x2="235" y2="125"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'See what a table format adds, then build a files-to-gold pipeline and reconcile it.',
        'setup': '<p>Java 8, 11 or 17, PySpark 3.5 and <code>pip install delta-spark==3.2.0</code>. Both labs write to a '
                 'temporary folder.</p>',
        'steps': [
            '<strong>Predict</strong> what a reader of each table sees after the job dies, then run '
            '<code>python lake_lab.py</code>.',
            '<strong>Read</strong> <code>orders.py</code>: find the correction, the repeat, the bad amount, the cut-off '
            'line and the new field.',
            '<strong>Read</strong> <code>pipeline.py</code> from <code>ingest</code> to <code>build_gold</code>.',
            '<strong>Run</strong> <code>python ingest_lab.py</code> and check the reconciliation by hand.',
            '<strong>Break it</strong>: remove the quarantine MERGE, run again and see what the reconciliation reports.',
        ],
        'code': [
            tested('lake_lab.py', 'lakehouse_basics/lake_lab.py', 'lakehouse_basics/lake_lab'),
            tested('orders.py: the landing files', 'lakehouse_pipeline/orders.py'),
            tested('pipeline.py: files to gold', 'lakehouse_pipeline/pipeline.py'),
            tested('ingest_lab.py', 'lakehouse_pipeline/ingest_lab.py', 'lakehouse_pipeline/ingest_lab'),
        ],
        'verify': ul('The folder shows 6 rows after the crash; the Delta table shows 4.',
                     'The string amount is rejected by Delta and breaks the folder\'s readers.',
                     'The second ingest run adds 0 lines.',
                     'Bronze 9 = quarantined 2 + older or repeated 2 + silver 5, and gold matches silver.'),
        'extend': ul('Add the <code>channel</code> field to silver and rebuild it from bronze.',
                     'Add a gold table of revenue per customer and extend the reconciliation.'),
    },
    'scenarios': [
        {'id': 'sc-half-load', 'title': 'The dashboard that was right by nine o\'clock', 'industry': 'Retail',
         'kind': 'Data quality',
         'context': 'A nightly job overwrote a Parquet folder that a dashboard read directly.',
         'architecture': 'Spark job writing to a folder; SQL engine reading the folder.', 'volume': 'Illustrative.',
         'problem': 'Figures were low early in the morning and correct later.',
         'symptoms': ul('Different totals on refresh.', 'Occasional file-not-found errors.'),
         'impact': 'Store managers acted on partial sales.',
         'investigation': ol('Compared query times with the job\'s write window.', 'Listed the folder during a run.'),
         'root_cause': 'Readers saw files while they were being replaced.', 'mitigation': 'Moved the refresh later.',
         'solution': 'Converted the folder to a Delta table, so readers see the old version until the commit.',
         'steps': ol('Convert.', 'Point readers at the table.', 'Remove direct folder access.'),
         'code': snippet('Convert in place', 'CONVERT TO DELTA parquet.`/lake/sales` PARTITIONED BY (dt DATE);'),
         'alternatives': ul('Write to a new folder and switch a view.'), 'tradeoffs': 'Readers need a Delta-aware engine.',
         'validation': 'Totals compared during a run.', 'monitoring': 'Row count per commit.',
         'interview': '"A folder has no commit point; a table format gives readers one."'},
        {'id': 'sc-second-copy', 'title': 'Two copies that never agreed', 'industry': 'Insurance', 'kind': 'Architecture',
         'context': 'Data scientists used the lake and analysts used a warehouse copy.',
         'architecture': 'Lake files loaded nightly into a warehouse.', 'volume': 'Illustrative.',
         'problem': 'Claim counts differed between the two.', 'symptoms': ul('Two numbers in every meeting.'),
         'impact': 'Time spent reconciling instead of analysing.',
         'investigation': ol('Traced both to the source.', 'Found different deduplication rules.'),
         'root_cause': 'Business rules lived in both copies.', 'mitigation': 'Documented the differences.',
         'solution': 'One silver table with the rule, read by both groups; the warehouse kept only for reporting marts '
                     'built from it.',
         'steps': ol('Agree the rule.', 'Build silver.', 'Repoint both groups.'),
         'code': snippet('One rule, one place', 'SELECT * FROM silver.claims;  -- both groups read this table'),
         'alternatives': ul('Everything in the warehouse.'), 'tradeoffs': 'Shared tables need an owner.',
         'validation': 'Counts equal for a month.', 'monitoring': 'Daily count comparison during the move.',
         'interview': '"Two copies are fine; two definitions are not."'},
        {'id': 'sc-silent-filter', 'title': 'Rows that nobody missed for six weeks', 'industry': 'Logistics',
         'kind': 'Incident',
         'context': 'A silver job filtered out rows that failed to parse.', 'architecture': 'Bronze to silver with a WHERE.',
         'volume': 'Illustrative.', 'problem': 'A depot changed its date format and vanished from reports.',
         'symptoms': ul('No errors.', 'One depot missing.'), 'impact': 'Wrong staffing decisions.',
         'investigation': ol('Counted bronze against silver by depot.'),
         'root_cause': 'Bad rows were dropped, not recorded.', 'mitigation': 'Reparsed the depot\'s files.',
         'solution': 'Quarantine with a reason, and a reconciliation that must balance before gold is published.',
         'steps': ol('Quarantine table.', 'Reconciliation.', 'Alert on quarantine growth.'),
         'code': snippet('The lab\'s rule', "CASE WHEN keys IS NULL THEN 'not valid JSON'\n"
                         "     WHEN amount IS NULL THEN 'amount is not a number' END AS reason"),
         'alternatives': ul('Fail the job on any bad row.'), 'tradeoffs': 'Someone must look at the quarantine.',
         'validation': 'Replayed six weeks from bronze.', 'monitoring': 'Quarantined rows per source.',
         'interview': '"If you filter, count what you filtered."'},
    ],
    'questions': [
        Q(1, 'E', 'lake', 'Conceptual', 'What is missing when a "table" is only a folder of Parquet files?',
          'Think about a job that dies.', 'A record of which files belong to the table, so there is no atomic commit, '
          'no enforced schema, no row-level change and no history.', 'Readers just list the folder.',
          'Switching a view between folders.', 'Saying Parquet itself is unreliable.', 'A commit point is missing.'),
        Q(2, 'E', 'layers', 'Conceptual', 'What does each of bronze, silver and gold hold?', 'Raw, trusted, shaped.',
          'Bronze: what arrived, unchanged. Silver: typed, checked, one row per key. Gold: shaped for a question.',
          'Each layer has one responsibility.', 'Other names such as raw, core and mart.', 'Cleaning data in bronze.',
          'Raw, trusted, shaped for use.', '#diagrams'),
        Q(3, 'E', 'format', 'Multiple choice', 'Which of these is a table format?', 'It records files.',
          'Apache Iceberg. Parquet and ORC are file formats; Spark is an engine.', 'A table format tracks files and commits.',
          'Delta Lake, Apache Hudi.', 'Calling Parquet a table format.', 'Files, formats and engines are three layers.',
          options=['Apache Parquet', 'Apache Iceberg', 'Apache Spark', 'Apache ORC'], answer=1),
        Q(4, 'E', 'quality', 'Conceptual', 'Why write rejected rows to a quarantine table?', 'Counting.',
          'So that rejected rows are visible, have a reason and can be replayed after a fix.', 'Nothing disappears silently.',
          'Failing the job.', 'Filtering with WHERE and moving on.', 'Reject loudly, keep the evidence.', '#scenarios'),
        Q(5, 'I', 'reconcile', 'Scenario', 'Bronze has 9 lines and silver has 5 rows. Is that a bug?',
          'Account for each line.', 'Not necessarily. In the lab 2 lines are quarantined and 2 are older or repeated '
          'versions: 5 + 2 + 2 = 9.', 'Every line has a destination.', 'Comparing distinct keys.',
          'Expecting equal row counts across layers.', 'Reconcile by reason, not by raw count.', '#lab'),
        Q(6, 'I', 'schema', 'Scenario', 'A producer sends amount as text. What happens in the folder and in the Delta table?',
          'One rejects at write time.', 'The folder accepts the file and later reads fail; Delta rejects the append.',
          'Delta compares the write with the table schema.', 'Checking types before writing.',
          'Assuming Spark would convert it.', 'Schema on write moves the error to its cause.', '#lab'),
        Q(7, 'I', 'sql', 'SQL', 'Report fields that producers send but silver does not use, from bronze raw JSON.',
          'json_object_keys.', "SELECT field, count(*) AS lines FROM (\n  SELECT explode(array_except(json_object_keys(raw),\n"
          "         array('order_id','customer','country','amount','order_date','updated_at'))) AS field\n"
          "  FROM bronze) GROUP BY field;", 'It compares what arrived with what you expect.',
          'A schema registry.', 'Finding out from the producer\'s release notes.', 'Detect drift from the data.', '#lab',
          output='One row for the lab files: channel, 1.'),
        Q(8, 'I', 'choice', 'Technology selection', 'Ten analysts, relational data, one SQL tool. Lakehouse or warehouse?',
          'Who else needs the data?', 'A warehouse is the simpler answer; revisit if other engines need the same data.',
          'Fewer moving parts.', 'A lakehouse with a SQL engine.', 'Choosing a lakehouse because it is newer.',
          'Match guarantees to users.', '#decision'),
        Q(9, 'A', 'replay', 'Scenario', 'A silver rule was wrong for a month. How do you repair it?', 'Bronze is raw.',
          'Fix the rule, rebuild the affected silver rows from bronze, then replace the affected gold days.',
          'Bronze still has the original text.', 'Reloading from the source, if it still has the data.',
          'Patching gold by hand.', 'Fix the rule and replay.', '#lab'),
        Q(10, 'A', 'atomic', 'Debugging', 'A Delta table has duplicates although every commit is atomic. Explain.',
          'Atomic is not idempotent.', 'The same batch was committed twice, for example after a retry of an append.',
          'Each commit was valid on its own.', 'Delta\'s txnAppId and txnVersion options for appends.',
          'Blaming the table format.', 'Atomic commits, idempotent writes: you need both.',
          'lakehouse-databricks/merge-cdc-scd2'),
        Q(11, 'A', 'layers', 'Architecture design', 'A team wants to skip silver and build gold from bronze. When is that '
          'acceptable?', 'How many gold tables?', 'For one simple consumer with few rules. With several gold tables the '
          'rules get copied and drift apart.', 'Silver exists to hold shared rules once.', 'A view as silver.',
          'Treating three layers as mandatory.', 'Layers are responsibilities, not a ritual.', '#concepts'),
        Q(12, 'A', 'landing', 'Configuration', 'How should a producer put files into the landing folder?', 'Half-written files.',
          'Write elsewhere, then move the finished file in with a new name.', 'A reader never sees a partial file.',
          'Object stores make an uploaded object visible only when complete.', 'Writing in place, reusing file names.',
          'Publish files atomically and never reuse names.', '#lab'),
        Q(13, 'X', 'architecture', 'Open-ended', 'What new responsibilities does a lakehouse bring compared with a warehouse?',
          'What did the warehouse do for you?', 'File sizing, clean-up and retention, catalogue, access control across '
          'engines and compatibility between writers and readers.', 'The warehouse hides storage.',
          'A managed lakehouse platform.', 'Comparing only storage price.', 'You own the storage layer.', '#concepts'),
        Q(14, 'X', 'migration', 'Architecture design', 'Plan a move from warehouse-only to shared lakehouse tables without a '
          'big bang.', 'Domain by domain.', 'Pick one domain with several consumers, build its silver table, feed the '
          'existing marts from it, compare figures, repoint, then repeat.', 'Each step is reversible.',
          'A full parallel run.', 'Moving all tables first and consumers later.', 'Move by domain, prove by comparison.',
          'lakehouse-databricks/hadoop-lakehouse-case-study'),
        Q(15, 'X', 'engines', 'Scenario', 'Two engines must write the same table. What do you check first?',
          'Features and commits.', 'That both support the table\'s format version and features, and that commits go through '
          'the same catalogue or commit protocol.', 'Otherwise one can break the other\'s guarantees.',
          'One writer, many readers.', 'Testing only reads.', 'One writer engine is the safe default.',
          'lakehouse-databricks/iceberg-hudi-comparison'),
    ],
    'mistakes': [
        M('Cleaning data on the way into bronze', 'It feels efficient.', 'You cannot explain a rejected row.',
          'Keep raw lines and clean in silver.', 'Remove personal data you must not store at all.'),
        M('Dropping bad rows silently', 'A WHERE clause is easy.', 'Bronze and silver counts do not reconcile.',
          'Quarantine with a reason and count it.', 'None for business data.'),
        M('Letting readers use the folder path', 'It works at first.', 'Queries that bypass the table name.',
          'Give access to tables, not folders.', 'Tools that write raw landing files.'),
        M('Three layers for everything', 'Copying a diagram.', 'Silver tables that only copy bronze.',
          'Add a layer when it has a job to do.', 'Consistency can justify it in large teams.'),
    ],
    'decision': {'intro': 'Choose by the guarantees and engines you need.', 'rows': [
        ('One SQL engine, relational data', 'Data warehouse', 'Least to operate.'),
        ('Several engines on the same data', 'Lakehouse tables', 'One copy with transactions.'),
        ('Raw files, images, logs to keep', 'Data lake', 'No table guarantees needed yet.'),
        ('Reporting marts for analysts', 'Warehouse or gold tables', 'Either works; avoid defining rules twice.'),
        ('Deletes and corrections required', 'A table format', 'Folders have no row-level change.')]},
    'assessment': {
        'quiz': [
            Z('Guarantees', 'A job dies after writing a file into a Delta table folder. Readers see:',
              ['The table as it was before', 'The extra rows', 'An error until repair', 'An empty table'],
              'The file is not in the log.'),
            Z('Layers', 'Deduplication by business key belongs in:', ['Silver', 'Landing', 'Bronze', 'The dashboard'],
              'Silver is the trusted layer.'),
            Z('Formats', 'Apache Parquet is:', ['A file format', 'A table format', 'An engine', 'A catalogue'],
              'It has no notion of table commits.'),
            Z('Pipeline', 'In the lab, the second ingest run adds 0 lines because:',
              ['The stream checkpoint lists files already read', 'The files were deleted', 'Delta removes duplicates',
               'Bronze is read-only'], 'The file stream remembers them.'),
            Z('Quality', 'A bad line in the lab ends up:', ['In quarantine with a reason', 'In silver as NULL',
              'Nowhere', 'In gold'], 'It stays visible and can be replayed.'),
            Z('Choice', 'The strongest reason for a lakehouse is:', ['Several engines need the same tables',
              'SQL is needed', 'Data is relational', 'The team is small'], 'Sharing one governed copy.')],
        'assignment': '<p>Add a fourth landing file with a late correction, a repeated line, a new field and two bad '
                      'lines. Predict every number in the reconciliation, run the pipeline, then add a revenue-per-customer '
                      'gold table that reconciles too.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: prediction 3, gold table 4, reconciliation 3. Pass: 4 of 6 and 7 of '
                   '10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['A folder has no commit point.', 'Lakehouse = open files + table format.',
                  'Bronze raw, silver trusted, gold shaped.', 'Quarantine, never drop silently.',
                  'Atomic is not the same as idempotent.'],
        'terms': [('Table format', 'Metadata that says which files form a table.'), ('Bronze', 'Data as it arrived.'),
                  ('Silver', 'Typed, checked, one row per key.'), ('Gold', 'Shaped for a question.'),
                  ('Quarantine', 'Rejected rows with a reason.')],
        'configs': [('checkpointLocation', 'one per stream', 'Remembers files already read'),
                    ('trigger(availableNow=True)', 'batch-style run', 'Process what is there, then stop')],
        'practices': ['Keep raw input.', 'Reconcile every run.', 'Publish landing files atomically.'],
        'talking': ['Guarantees, not product names.', 'Two copies are fine; two definitions are not.',
                    'If you filter, count what you filtered.']},
    'references': [
        {'title': 'Databricks documentation: What is a data lakehouse?', 'url': 'https://docs.databricks.com/aws/en/lakehouse/',
         'version': 'current', 'note': 'The vendor\'s definition, including the medallion layers.'},
        {'title': 'Armbrust et al.: Lakehouse, CIDR 2021', 'url': 'https://www.cidrdb.org/cidr2021/papers/cidr2021_paper17.pdf',
         'version': '2021', 'note': 'The paper that argued for the architecture; written by people who build one.'},
        {'title': 'Delta Lake documentation: Table batch reads and writes', 'url': 'https://docs.delta.io/latest/delta-batch.html',
         'version': 'latest', 'note': 'Creating tables, writes and time travel.'}],
}
