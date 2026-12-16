"""Chapter: AWS storage and processing: S3, Glue, EMR, Lambda and containers (Module 11).

Original explanations, examples and diagrams. Tested code: tools/course_code/aws_storage (boto3 against moto, a local
AWS mock; no AWS account is used). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'aws-storage-processing',
    'title': 'AWS Storage and Processing: S3, Glue, EMR, Lambda and Containers',
    'description': 'S3 as the lake, and an idempotent S3-triggered ingestion built with boto3 and tested locally; then '
                   'choosing Lambda, containers, Glue or EMR for each job.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10, boto3 1.34, moto 5.2.7 (local AWS mock). AWS limits checked against documentation on 2026-12-16.',
    'lab_minutes': 45,
    'prerequisites': ['Medallion architecture (Module 4).', 'Python and SQL basics.'],
    'objectives': [
        'Lay out an S3 data lake with buckets, prefixes, partitions and storage classes.',
        'Build an S3-triggered ingestion that survives duplicate events and crashes.',
        'Register partitions in the Glue Data Catalog so engines can find the data.',
        'Choose Lambda, containers, Glue or EMR from run time, memory, Spark need and frequency.',
        'Test AWS code locally without an account or cost.',
    ],
    'why': '<p>Calder Mutual\'s claims files arrive in S3 from partner systems all day. The first ingestion was a Lambda function that appended every row it saw to a daily file. Within a month finance found duplicate claims: S3 had delivered some events twice, and a timeout had made Lambda retry a half-finished run.</p>'
           '<p>The lab rebuilds that ingestion with boto3 against moto, a local mock of AWS, so it runs free with no account. Three files produce 4 good rows and 3 quarantined ones (non-numeric amount, missing claim id, negative amount), written to date-partitioned bronze keys and registered as two Glue partitions. A duplicate event is skipped by a DynamoDB ledger. A crash after writing output but before the ledger leads to a retry that overwrites the same key: 2 rows for 15 December, not 3.</p>',
    'roles': ['Data Engineer', 'Data Architect', 'Cloud Engineer'],
    'outcomes': ['An S3 layout you can explain.', 'An idempotent event-driven ingestion.', 'A compute choice rule.', 'A local test harness for AWS code.'],
    'concepts': {
        'simple': ul(
            '<strong>S3</strong>: object storage. Data lives as objects under keys in buckets; it is the lake on AWS.',
            '<strong>Prefix</strong>: the part of a key before the file name, such as <code>claims/dt=2026-12-14/</code>; engines treat it like a folder.',
            '<strong>Glue Data Catalog</strong>: the shared list of databases, tables, columns and partitions that Athena, Glue, EMR and Redshift Spectrum read.',
            '<strong>Lambda</strong>: runs a function per event, up to 15 minutes, with no servers to manage.',
            '<strong>Glue jobs and EMR</strong>: managed Spark; Glue is serverless per job, EMR gives clusters (or EMR Serverless) you configure.'),
        'intermediate': '''
<p><strong>Lay out the lake.</strong> Separate buckets by zone and access (raw, bronze, silver, gold, quarantine) so policies and lifecycle rules stay simple. Inside, use Hive-style partitions (<code>dt=2026-12-14/</code>) that engines prune. S3 offers strong read-after-write consistency for new objects, overwrites and deletes, so a reader sees a file as soon as the write succeeds. Request rates scale per prefix (AWS documents at least 3,500 writes and 5,500 reads per second per prefix), so very hot data spreads across prefixes.</p>
<p><strong>Event-driven ingestion.</strong> S3 can notify Lambda, SQS or EventBridge when objects are created. Notifications are delivered at least once and not necessarily in order, so handlers must be idempotent. The lab uses two defences: output keys derived from input keys, so a rerun overwrites rather than appends; and a DynamoDB ledger keyed by object and ETag, so a duplicate delivery skips work. Writing the ledger last means a crash causes a harmless rerun rather than a lost file.</p>
<p><strong>Catalog the data.</strong> A table in the Glue Data Catalog points at an S3 location; each partition points at its prefix. The handler registers the partition when it writes one, ignoring "already exists". Crawlers can infer schemas, but explicit tables in code keep schemas under review.</p>''',
        'advanced': '''
<p><strong>Choosing compute.</strong> Lambda: short, event-driven, non-Spark work within 15 minutes and 10,240 MB of memory. Containers on ECS with Fargate or AWS Batch: longer Python or JVM jobs without Spark. Glue jobs: serverless Spark (or Python shell and Ray) billed per run, good for scheduled pipelines without cluster management. EMR: Spark and other engines on clusters you tune, on EKS, or as EMR Serverless; better for heavy, frequent or specialised workloads and teams who run clusters. The lab\'s first-cut rule picks Lambda for per-file validation, containers for a 40-minute Python job, Glue for a daily Spark join and EMR for hourly Spark on a shared cluster.</p>
<p><strong>Storage classes and formats.</strong> Standard for active data, Intelligent-Tiering when access is unpredictable, Standard-IA and Glacier classes for older data (with minimum durations and retrieval fees). Bronze often keeps source formats; silver and gold use Parquet in an open table format (Iceberg, Delta or Hudi), which adds transactions and schema evolution on top of S3. AWS also offers S3 Tables, managed Iceberg tables in table buckets.</p>
<p><strong>Testing AWS code locally.</strong> moto intercepts boto3 calls and keeps S3, DynamoDB, Glue and other state in memory. It checks request shapes and many behaviours (conditional writes, ETags, "already exists" errors) but not IAM enforcement, performance or every service feature; keep a small integration test in a real sandbox account for those.</p>''',
        'architect': '''
<p><strong>One lake, many engines.</strong> Keep data in S3 in open formats with one catalog, so Athena, Glue, EMR, Redshift and third-party engines read the same tables. Compute becomes replaceable; storage and catalog are the platform.</p>
<p><strong>Design ingestion for at-least-once.</strong> Every AWS delivery path (S3 events, SQS, Kinesis, Lambda retries) can repeat. Deterministic outputs, ledgers and conditional writes belong in the design, not in incident follow-ups.</p>
<p><strong>Pick compute per job, not per platform.</strong> A platform can use Lambda, Glue and EMR side by side. Standardise how jobs are packaged, deployed, logged and catalogued instead of forcing one engine.</p>
<p><strong>Check limits and prices when you decide.</strong> Service limits and pricing change; record what you relied on and the date, as the lab does for Lambda.</p>''',
    },
    'diagrams': [
        {'id': 'flow', 'title': 'Idempotent S3-triggered ingestion',
         'caption': 'From the lab. Output keys come from input keys; the ledger is written last.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="ai-t ai-d" class="dg">
<title id="ai-t">S3 ingestion flow</title>
<desc id="ai-d">A CSV lands in the raw bucket. S3 sends an event, possibly more than once, to the handler. The handler checks the DynamoDB ledger and skips duplicates, validates rows, writes good rows to bronze dt partitions and bad rows to quarantine, registers the Glue partition, and finally writes the ledger entry.</desc>
<rect class="dg-box" x="10" y="90" width="110" height="44" rx="6"/><rect class="dg-acc" x="170" y="90" width="120" height="44" rx="6"/>
<rect class="dg-box" x="340" y="10" width="140" height="40" rx="6"/><rect class="dg-box" x="340" y="70" width="140" height="40" rx="6"/><rect class="dg-warn" x="340" y="130" width="140" height="40" rx="6"/><rect class="dg-box" x="340" y="186" width="140" height="40" rx="6"/>
<rect class="dg-box" x="520" y="90" width="110" height="44" rx="6"/>
<g class="dg-line"><line x1="120" y1="112" x2="170" y2="112"/><line x1="290" y1="112" x2="340" y2="30"/><line x1="290" y1="112" x2="340" y2="90"/><line x1="290" y1="112" x2="340" y2="150"/><line x1="290" y1="112" x2="340" y2="206"/><line x1="480" y1="90" x2="520" y2="112"/></g>
<g class="dg-txt"><text x="20" y="110">raw CSV</text><text x="180" y="110">handler</text><text x="350" y="34">1 ledger: seen?</text><text x="350" y="94">2 bronze dt=…</text><text x="350" y="154">3 quarantine</text><text x="350" y="210">4 Glue partition</text><text x="530" y="110">5 ledger</text></g>
<g class="dg-mut"><text x="20" y="126">S3 event ×1 or ×2</text><text x="180" y="126">Lambda-style</text><text x="530" y="126">written last</text></g></svg>'''},
        {'id': 'compute', 'title': 'Choosing compute on AWS',
         'caption': 'A first-cut rule from the lab; the decision matrices chapter adds cost.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="cc-t cc-d" class="dg">
<title id="cc-t">Compute choice</title>
<desc id="cc-d">If the job needs no Spark and fits 15 minutes and 10 GB, use Lambda. If no Spark but longer or larger, use containers on ECS Fargate or AWS Batch. If Spark and occasional, use a Glue job. If Spark and frequent or on a team-run cluster, use EMR.</desc>
<rect class="dg-box" x="10" y="80" width="120" height="44" rx="6"/><rect class="dg-box" x="180" y="30" width="140" height="44" rx="6"/><rect class="dg-box" x="180" y="130" width="140" height="44" rx="6"/>
<rect class="dg-acc" x="370" y="10" width="120" height="36" rx="6"/><rect class="dg-acc" x="370" y="60" width="120" height="36" rx="6"/><rect class="dg-acc" x="370" y="114" width="120" height="36" rx="6"/><rect class="dg-acc" x="370" y="160" width="120" height="36" rx="6"/>
<g class="dg-line"><line x1="130" y1="102" x2="180" y2="52"/><line x1="130" y1="102" x2="180" y2="152"/><line x1="320" y1="52" x2="370" y2="28"/><line x1="320" y1="52" x2="370" y2="78"/><line x1="320" y1="152" x2="370" y2="132"/><line x1="320" y1="152" x2="370" y2="178"/></g>
<g class="dg-txt"><text x="20" y="106">needs Spark?</text><text x="190" y="50">no: ≤15 min, ≤10 GB?</text><text x="190" y="150">yes: frequent or</text><text x="190" y="166">team-run cluster?</text><text x="380" y="33">Lambda</text><text x="380" y="83">containers</text><text x="380" y="137">Glue job</text><text x="380" y="183">EMR</text></g>
<g class="dg-mut"><text x="500" y="33">yes</text><text x="500" y="83">no</text><text x="500" y="137">no</text><text x="500" y="183">yes</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Build and test an idempotent S3-triggered ingestion into a partitioned, catalogued bronze layer, locally with boto3 and moto.',
        'setup': '<p>Python 3.10 or later and <code>pip install "moto[s3,dynamodb,glue]==5.2.7" boto3</code>. moto keeps AWS state in memory; no AWS account, network access or cost is involved. <code>aws_local.py</code> sets dummy credentials so nothing can reach real AWS.</p>',
        'steps': [
            '<strong>Read</strong> <code>ingest.py</code>. Which two mechanisms make the handler idempotent, and why is the ledger written last?',
            '<strong>Run</strong> <code>python storage_lab.py</code>. Account for every row in the three input files.',
            '<strong>Move</strong> the ledger write before the output write and rerun the crash case. What is lost?',
            '<strong>Change</strong> output keys to include a timestamp. What happens on a duplicate event if the ledger table is unavailable?',
            '<strong>Add</strong> a schema check: reject files whose header does not match <code>COLUMNS</code>, and quarantine the whole file.',
            '<strong>Write</strong> the compute choice for three jobs you know, with run time, memory, Spark need and frequency.',
        ],
        'code': [
            tested('aws_local.py: boto3 against moto', 'aws_storage/aws_local.py'),
            tested('ingest.py: handler, ledger, catalog, compute rule', 'aws_storage/ingest.py'),
            tested('storage_lab.py', 'aws_storage/storage_lab.py', 'aws_storage/storage_lab'),
            tested('test_ingest.py', 'aws_storage/test_ingest.py'),
        ],
        'verify': ul('4 good rows and 3 quarantined in step 1.', 'The duplicate event is skipped.', 'After crash and retry, 2 rows for 2026-12-15.', 'Two Glue partitions; four ledger entries.'),
        'extend': ul('Write bronze as Parquet with pyarrow.', 'Deploy the same handler to a sandbox account with infrastructure as code, and compare behaviour.'),
    },
    'scenarios': [
        {'id': 'sc-dup', 'title': 'Duplicate claims from a Lambda', 'industry': 'Insurance', 'kind': 'At-least-once delivery', 'context': 'A Lambda appended each new file\'s rows to a daily output file.', 'architecture': 'S3 event notification to Lambda.', 'volume': 'Thousands of files a day (illustrative).',
         'problem': 'Some claims appeared twice in bronze.', 'symptoms': ul('Duplicate claim ids on certain days.', 'Lambda retries in the logs.'), 'impact': 'Overstated claim totals.',
         'investigation': ol('Matched duplicates to repeated event ids and retries.'), 'root_cause': 'Appending output and no idempotency.', 'mitigation': 'Deduplicated bronze by claim id.',
         'solution': 'One output object per input object with a derived key; a ledger keyed by object and ETag; ledger written last.',
         'steps': ol('Derive output keys.', 'Add a ledger.', 'Test duplicates and crashes.'), 'code': snippet('Derived output key', '''out_key = f"claims/dt={day}/{source_file_stem}.jsonl"   # rerun overwrites, never appends''', 'python'),
         'alternatives': ul('SQS between S3 and Lambda with deduplication downstream.'), 'tradeoffs': 'A ledger table to run.', 'validation': 'Replay all events for a day; counts unchanged.', 'monitoring': 'Duplicate skips per day.',
         'interview': '"Every AWS delivery path can repeat; design for it."'},
        {'id': 'sc-lambda-timeout', 'title': 'The Lambda that hit 15 minutes', 'industry': 'Retail', 'kind': 'Wrong compute', 'context': 'A nightly transform grew from 5 to 20 minutes.', 'architecture': 'Scheduled Lambda.', 'volume': 'A few GB a night.',
         'problem': 'The function timed out and retried from the start.', 'symptoms': ul('Task timed out after 900 seconds.'), 'impact': 'Missing nightly data.',
         'investigation': ol('Compared duration trend with the limit.'), 'root_cause': 'Work outgrew Lambda\'s 15-minute maximum.', 'mitigation': 'Split the input.',
         'solution': 'Moved the job to a container on Fargate scheduled by EventBridge; Lambda kept for per-file validation.',
         'steps': ol('Track duration against limits.', 'Move long jobs.', 'Keep event work in Lambda.'), 'code': snippet('Duration alarm (illustrative)', '''aws cloudwatch put-metric-alarm --alarm-name nightly-near-timeout \\
  --namespace AWS/Lambda --metric-name Duration --dimensions Name=FunctionName,Value=nightly \\
  --statistic Maximum --period 86400 --threshold 600000 --comparison-operator GreaterThanThreshold \\
  --evaluation-periods 1''', 'bash', 'untested'),
         'alternatives': ul('Glue Python shell job.'), 'tradeoffs': 'Container image to maintain.', 'validation': 'Run time headroom.', 'monitoring': 'Duration against limit.',
         'interview': '"Lambda is for events, not for jobs that grow."'},
        {'id': 'sc-catalog', 'title': 'Data in S3, nothing in Athena', 'industry': 'Media', 'kind': 'Catalog drift', 'context': 'New daily prefixes were written but never registered.', 'architecture': 'S3 plus Glue Catalog; Athena for analysts.', 'volume': 'Illustrative.',
         'problem': 'Queries returned no rows for recent days.', 'symptoms': ul('Partitions missing from the catalog.'), 'impact': 'Analysts reported zero activity.',
         'investigation': ol('Compared S3 prefixes with catalog partitions.'), 'root_cause': 'Partition registration depended on a weekly crawler.', 'mitigation': 'Ran the crawler.',
         'solution': 'The writer registers the partition when it writes it; a daily check compares prefixes with partitions.',
         'steps': ol('Register on write.', 'Reconcile daily.', 'Alert on gaps.'), 'code': snippet('Register a partition', '''glue.create_partition(DatabaseName="bronze", TableName="claims", PartitionInput={
    "Values": [day], "StorageDescriptor": {"Location": f"s3://calder-bronze/claims/dt={day}/"}})''', 'python'),
         'alternatives': ul('Partition projection in Athena.', 'Open table formats that track files themselves.'), 'tradeoffs': 'Writer needs catalog permissions.', 'validation': 'Prefix and partition counts match.', 'monitoring': 'Unregistered prefixes.',
         'interview': '"If the catalog does not know, the data does not exist."'},
    ],
    'questions': [
        Q(1, 'E', 's3', 'Conceptual', 'What is a prefix in S3 and why does it matter?', 'Key structure.', 'The part of an object key before the name; engines treat it like a folder for partitions, and request rates scale per prefix.', 'Layout and performance.', 'Table formats tracking files.', 'Random flat keys.', 'Folder-like key part.'),
        Q(2, 'E', 'atleastonce', 'Multiple choice', 'How are S3 event notifications delivered?', 'Delivery guarantee.', 'At least once, not necessarily in order.', 'Handlers must be idempotent.', 'SQS with dedup downstream.', 'Assuming exactly once.', 'At least once.', '#concepts',
          options=['At least once, possibly out of order', 'Exactly once, in order', 'At most once', 'Only for files over 1 MB'], answer=0),
        Q(3, 'E', 'catalog', 'Conceptual', 'What does the Glue Data Catalog do?', 'Shared metadata.', 'Holds databases, tables, columns and partitions that Athena, Glue, EMR and Redshift Spectrum use to find and read S3 data.', 'One catalog, many engines.', 'Hive metastore.', 'Unregistered partitions.', 'Where engines look.'),
        Q(4, 'E', 'lambda', 'Conceptual', 'When is Lambda the wrong choice?', 'Limits.', 'For work over 15 minutes, needing more than 10,240 MB of memory, or needing Spark.', 'Use containers, Glue or EMR.', 'Split the work.', 'Long jobs in Lambda.', 'Over limits or Spark.'),
        Q(5, 'I', 'sql', 'SQL', 'An Athena table over bronze claims is partitioned by dt. Count claims for 14 December, scanning only that day.', 'Filter the partition.', "SELECT COUNT(*) AS claims\nFROM bronze.claims\nWHERE dt = '2026-12-14';", 'Partition pruning cuts cost.', 'Partition projection.', 'Filtering on claim_date only.', 'Filter on the partition column.', '#lab',
          output='3 with the lab data (C1, C2, C6).'),
        Q(6, 'I', 'coding', 'Coding', 'Write a boto3 call that records an object in a DynamoDB ledger only if it is not there yet.', 'Conditional write.', "ddb.put_item(TableName='ingest-ledger',\n             Item={'object': {'S': ledger_id}},\n             ConditionExpression='attribute_not_exists(#o)',\n             ExpressionAttributeNames={'#o': 'object'})", 'Atomic check-and-set.', 'get_item then put_item.', 'Unconditional writes.', 'attribute_not_exists.', '#lab',
          output='A second call raises ConditionalCheckFailedException.'),
        Q(7, 'I', 'ledgerlast', 'Scenario', 'Why write the ledger after the output?', 'Crash order.', 'If the process crashes between the two, the object is processed again and the derived output key is overwritten; writing the ledger first would mark it done with no output.', 'Prefer rerun over loss.', 'Transactions across stores.', 'Marking before doing.', 'Lose nothing; rerun is safe.', '#lab'),
        Q(8, 'I', 'etag', 'Scenario', 'Why key the ledger by object and ETag rather than object alone?', 'Versions.', 'A partner may overwrite a file with corrected content under the same key; a new ETag makes it new work, while duplicate events for the same version are skipped.', 'Correct reprocessing.', 'Version ids with versioning on.', 'Ignoring corrections.', 'Key plus content identity.', '#lab'),
        Q(9, 'A', 'glue-emr', 'Architecture design', 'When would you choose EMR over Glue jobs?', 'Control and frequency.', 'For frequent or heavy Spark workloads, specific engine versions or configurations, other engines, or teams that tune clusters; Glue suits scheduled jobs without cluster management.', 'Fit the job.', 'EMR Serverless.', 'One engine for all.', 'Control versus convenience.', '#concepts'),
        Q(10, 'A', 'buckets', 'Architecture design', 'Why separate buckets by zone?', 'Policy and lifecycle.', 'Different access policies, encryption keys, lifecycle rules and replication per zone are simpler and safer per bucket than per prefix.', 'Least privilege.', 'Prefix-level policies.', 'One bucket for everything.', 'Bucket per zone.', '#concepts'),
        Q(11, 'A', 'moto', 'Scenario', 'What does moto not test?', 'Limits of mocks.', 'IAM enforcement, performance, quotas and some service behaviours; keep a small integration test in a sandbox account.', 'Honest testing.', 'LocalStack.', 'Trusting mocks completely.', 'Logic yes, cloud behaviour partly.', '#concepts'),
        Q(12, 'A', 'formats', 'Scenario', 'Why use an open table format on S3 for silver and gold?', 'Transactions.', 'Atomic commits, schema evolution, time travel and file tracking on top of objects, readable by many engines.', 'Reliable tables on S3.', 'Plain Parquet with catalog partitions.', 'Readers seeing half-written data.', 'Tables, not files.', '#concepts'),
        Q(13, 'X', 'onelake', 'Open-ended', 'Why treat storage and catalog, not compute, as the platform?', 'Replaceable engines.', 'Data in open formats with one catalog outlives engine choices; compute can be swapped per job without moving data.', 'Avoid lock-in.', 'Engine-specific storage.', 'Copying data per engine.', 'Data stays, engines change.', '#concepts'),
        Q(14, 'X', 'limits', 'Open-ended', 'How should a design record service limits?', 'Dated facts.', 'List each limit relied on with source and date, add alarms on metrics approaching them, and recheck at reviews.', 'Limits change.', 'Quota increase requests.', 'Limits from memory.', 'Source, date, alarm.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design ingestion for 50,000 partner files a day into the lake.', 'End to end.', 'Buckets per zone; S3 events to SQS to Lambda for validation; derived output keys and a ledger; quarantine; partition registration on write; Parquet in silver via scheduled Glue or EMR; alarms on duplicates, quarantine rate and duration; local tests with moto plus a sandbox integration test.', 'Complete design.', 'Crawler-only cataloguing.', 'Appending outputs.', 'Idempotent, catalogued, monitored.', '#lab'),
    ],
    'mistakes': [
        M('Appending in event handlers', 'Simple.', 'Duplicates on retries.', 'Derived output keys and a ledger.', 'None.'),
        M('Marking done before doing', 'Prevents duplicates.', 'Lost files after crashes.', 'Write the ledger last.', 'None.'),
        M('Relying on crawlers for partitions', 'Automatic.', 'Missing recent data.', 'Register on write; reconcile.', 'Schema discovery for new sources.'),
        M('Lambda for long jobs', 'Familiar.', 'Timeouts at 15 minutes.', 'Containers, Glue or EMR.', 'Short work.')],
    'decision': {'intro': 'Which AWS compute for which job?', 'rows': [
        ('Per-event work under 15 minutes, no Spark', 'Lambda', 'No servers, per-invocation billing.'),
        ('Longer Python or JVM jobs, no Spark', 'ECS on Fargate or AWS Batch', 'No time limit.'),
        ('Scheduled Spark, no cluster team', 'Glue jobs', 'Serverless Spark.'),
        ('Heavy or frequent Spark, tuned clusters', 'EMR (EC2, EKS or Serverless)', 'Control and cost at scale.'),
        ('SQL over the lake, ad hoc', 'Athena', 'Next chapter.')]},
    'assessment': {
        'quiz': [
            Z('Good', 'Good rows from the three files?', ['4', '7', '3', '5'], '2 + 1 + 1.'),
            Z('Bad', 'Rows quarantined?', ['3', '1', '0', '4'], 'From batch-002.'),
            Z('Dup', 'What happens to the duplicate event?', ['Skipped by the ledger', 'Processed again', 'An error', 'Appended'], 'Same object and ETag.'),
            Z('Crash', 'Rows for 2026-12-15 after crash and retry?', ['2', '3', '1', '0'], 'Overwrite, not append.'),
            Z('Part', 'Glue partitions registered?', ['2', '1', '3', '4'], 'Two days.'),
            Z('Comp', 'Compute for a 40-minute Python job?', ['Containers', 'Lambda', 'Glue Spark', 'EMR'], 'Over 15 minutes, no Spark.')],
        'assignment': '<p>Extend the lab for a source you know: define the bucket and prefix layout, the validation rules and quarantine, the ledger key, and the catalog table; add tests for duplicates, crashes and corrected files; and write the compute choice for its downstream jobs.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: layout 2, idempotency and tests 4, catalog 2, compute choice 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Buckets per zone; Hive-style partitions.', 'S3 events are at least once.', 'Derived keys plus ledger, ledger last.', 'Register partitions on write.', 'Choose compute per job.', 'Test locally with moto; integrate in a sandbox.'],
        'terms': [('Prefix', 'Key path before the object name.'), ('ETag', 'Identifier of an object version\'s content.'), ('Glue Data Catalog', 'Shared table metadata.'), ('EMR Serverless', 'Spark without managing clusters.'), ('moto', 'Local mock of AWS APIs for tests.')],
        'configs': [('ConditionExpression', 'DynamoDB', 'Conditional writes'), ('Timeout (max 900 s)', 'Lambda', 'Function limit'), ('LocationConstraint', 'S3 CreateBucket', 'Region outside us-east-1')],
        'practices': ['Record limits with dates.', 'Alarm on duration near limits.', 'Reconcile prefixes with partitions.'],
        'talking': ['Every AWS delivery path can repeat.', 'Lambda is for events, not jobs that grow.', 'If the catalog does not know, the data does not exist.']},
    'references': [
        {'title': 'Amazon S3: event notifications', 'url': 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html', 'version': 'current', 'note': 'Delivery semantics and destinations.'},
        {'title': 'Amazon S3: consistency model', 'url': 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html#ConsistencyModel', 'version': 'current', 'note': 'Strong read-after-write consistency.'},
        {'title': 'Amazon S3: optimizing performance', 'url': 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance.html', 'version': 'current', 'note': 'Request rates per prefix.'},
        {'title': 'AWS Lambda quotas', 'url': 'https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html', 'version': 'current', 'note': 'Timeout, memory and storage limits.'},
        {'title': 'AWS Glue: Data Catalog and jobs', 'url': 'https://docs.aws.amazon.com/glue/latest/dg/what-is-glue.html', 'version': 'current', 'note': 'Catalog, crawlers and job types.'},
        {'title': 'Amazon EMR Serverless', 'url': 'https://docs.aws.amazon.com/emr/latest/EMR-Serverless-UserGuide/emr-serverless.html', 'version': 'current', 'note': 'Serverless Spark and Hive.'},
        {'title': 'moto documentation', 'url': 'https://docs.getmoto.org/en/latest/', 'version': '5.x', 'note': 'Mocking AWS services in tests.'}],
}
