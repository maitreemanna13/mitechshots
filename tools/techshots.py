"""Daily Tech Shot: one question and one technical insight a day.

How publishing works on this static site (no server, no paid scheduler):
  - every day from START to today + HORIZON_DAYS gets an entry at build time;
  - the browser shows the newest entry whose publish time (PUBLISH_TIME in TZ) has passed, so a scheduled
    entry appears on its own at that time without a rebuild;
  - if the schedule runs out (no rebuild for HORIZON_DAYS), the newest published entry is shown with its real date,
    never labelled as today's;
  - publishing a change means editing this file and pushing: only people with push access can do it.

Content:
  - questions come from the existing quiz bank (tools/quizbank*.py); QUESTIONS lists the first ones in order, each with
    a production note; after those, the rest of the bank (Intermediate and Advanced) follows in a fixed shuffled order;
  - insights link to an existing guide section, a production challenge, or an original post in POSTS (own page);
  - SCHEDULE overrides any day: another question, another insight, a later time, or status draft / archived.

Manager (run locally):  python tools/techshots.py list [YYYY-MM-DD] [days]   |   python tools/techshots.py calendar [YYYY-MM]
"""
import datetime, hashlib, html, json, re, sys

TZ = 'Asia/Kolkata'            # publishing time zone; the browser converts with Intl, so any IANA name works
TZ_OFFSET = '+05:30'           # used only to write the ISO publish time into the data file
PUBLISH_TIME = '06:00'
START = datetime.date(2026, 12, 5)
HORIZON_DAYS = 60
HUB = 'daily-tech-shots/'

# (question id from the bank, production note shown after the answer)
QUESTIONS = [
    ('pyspark-014', 'Check the Spark UI first: a stage where the max task time is many times the median, with one task reading far more '
     'shuffle data, is skew. Fix the data shape (salting, splitting the hot key, or filtering junk keys such as NULL or "unknown") rather '
     'than adding executors, which leaves the hot key on one task.'),
    ('sql-114', 'Fan-out from joining at the wrong grain is one of the most common causes of wrong dashboard totals. Aggregate the child '
     'table to the parent grain before joining, and add a reconciliation test that compares the total with the source table.'),
    ('kafka-011', 'In production, commit offsets only after the side effect (the database write) succeeds, and make that write idempotent '
     'with a natural key or an upsert. Then a crash means a replay, never a loss.'),
    ('airflow-025', 'Overlapping runs usually appear after a slow day or a manual trigger. Set max_active_runs=1 for DAGs that write shared '
     'tables, and make each run overwrite only its own data interval so a rerun cannot double data.'),
    ('dbx-108', 'Enable the change data feed before you need it: it records changes only from the version where it was turned on. Track the '
     'last processed version per consumer, and remember that VACUUM and log retention limit how far back changes can be read.'),
    ('genai-010', 'Treat every model output that triggers an action as untrusted input. Enforce limits in code (amount caps, allow-lists, '
     'per-user quotas), log every tool call, and route anything risky to a person. A better prompt alone is not a control.'),
    ('arch-018', 'Design every write so that running it twice gives the same table: overwrite a partition for the run date, or MERGE on a '
     'business key. Then retries, backfills and manual reruns all become safe operations.'),
    ('python-for-data-engineers-07', 'Abstract base classes are a cheap way to make every source or sink in a pipeline framework implement '
     'the same methods. The error appears when the class is created, not hours into a run when a missing method is finally called.'),
    ('pyspark-015', 'Broadcast only tables that comfortably fit in executor memory, and check the plan after the change (BroadcastHashJoin). '
     'A table that grows past the limit later can cause out-of-memory errors, so watch its size over time.'),
    ('sql-111', 'Prefer NOT EXISTS or a LEFT JOIN ... IS NULL for anti-joins on columns that can be NULL. A single NULL in the subquery makes '
     'NOT IN return nothing, and that kind of bug passes tests built on clean sample data.'),
    ('kafka-012', 'Alert on lag that keeps growing, not on a single high value. Scale consumers up to the partition count first; when that '
     'is not enough, make processing cheaper (batching, async I/O) or add partitions, which changes key-to-partition mapping.'),
    ('airflow-015', 'Before a large backfill, confirm the tasks are idempotent per interval, cap concurrency so the source and warehouse are '
     'not overloaded, and run a few days first to check the results.'),
    ('aws-data-engineer-associate-06', 'Partition projection suits predictable partition schemes such as dates and hours. Define the range '
     'and format carefully: a projection that does not match the S3 layout silently returns no rows.'),
    ('genai-015', 'Run the index like any other derived dataset: capture source changes, re-embed only changed documents, delete chunks of '
     'removed or replaced documents, and monitor freshness (time since the source changed).'),
    ('arch-024', 'Partition by low-cardinality columns that queries filter on, usually a date. For high-cardinality filters such as '
     'customer_id, use clustering (Z-ordering or liquid clustering) so files can be skipped without millions of folders.'),
    ('pyspark-026', 'Small files usually come from many output partitions or frequent tiny appends. Size the output before writing, and '
     'schedule compaction (OPTIMIZE on Delta) for streaming tables that append often.'),
    ('sql-109', 'Always add a tie-breaker (for example a unique id) to ORDER BY in ROW_NUMBER, or results can change between runs. Use RANK '
     'or DENSE_RANK when ties should all be kept.'),
    ('kafka-015', 'Find hot keys early by measuring messages per key. Splitting a key across partitions is safe only when downstream code '
     'does not rely on strict ordering for that key, or can restore order using an event timestamp or sequence number.'),
    ('databricks-data-engineer-associate-04', 'Set the retention to match how far back you really need to time travel or restore, and do '
     'not lower it below the longest-running reader or stream, which may still need old files.'),
    ('genai-008', 'Validate every model response against the schema before loading it, send failures to a retry or a review queue, and '
     'track the failure rate. A model or prompt change can raise it overnight.'),
    ('arch-019', 'Many-to-many relationships are where totals go wrong. Agree the grain of every fact table, document it, and test totals '
     'against the source system after each model change.'),
    ('pyspark-007', 'When a window function returns "wrong" values, check the frame first. With ORDER BY, the default frame stops at the '
     'current row, which suits running totals but not last or max over the whole partition.'),
    ('airflow-014', 'Every task that calls an external system should have execution_timeout, retries with a delay, and an alert on final '
     'failure. Otherwise one slow API can quietly hold a worker slot all night.'),
    ('aws-data-engineer-associate-10', 'Bookmarks track what has been processed, so test reruns and resets before going live. Rewriting or '
     'moving source files, or resetting a bookmark, can cause data to be skipped or loaded twice.'),
    ('kafka-004', 'acks=all with min.insync.replicas=2 and replication factor 3 is the usual production baseline: one broker can fail '
     'without stopping writes, and an acknowledged write is on at least two brokers.'),
    ('sql-fundamentals-04', 'Look for NOT IN over nullable columns in code reviews. It is correct on clean test data and silently returns '
     'nothing as soon as one NULL arrives in production.'),
    ('arch-013', 'Keep a map of where personal data lives (raw files, bronze, silver, gold, exports and backups) so an erasure request can '
     'reach every copy, and record what was deleted and when.'),
    ('pyspark-002', 'Filters on nullable columns drop NULL rows silently. Decide what NULL means for each column, and use eqNullSafe or '
     'coalesce when NULL rows must be kept.'),
]

# insights that point to an existing guide section (checked against the section index at build time)
INSIGHTS = [
    dict(id='salting-skewed-joins', title='Salting a skewed join in Spark', tech='Apache Spark',
         desc='When one key holds most of the rows, one task does most of the work. Salting spreads that key over several partitions, then joins it back.',
         link='Spark Databricks Reference.html#tuning--salting-a-skewed-join'),
    dict(id='kafka-offsets', title='Kafka offsets and delivery guarantees', tech='Streaming',
         desc='At-most-once, at-least-once and exactly-once come down to when offsets are committed relative to your writes.',
         link='Streaming Kafka Kinesis Reference.html#offsets'),
    dict(id='airflow-data-intervals', title='Airflow scheduling, data intervals and catchup', tech='Orchestration',
         desc='Why a daily DAG for 5 December runs on 6 December, and how catchup and backfills use the same data intervals.',
         link='Apache Airflow Reference.html#scheduling'),
    dict(id='lambda-vs-kappa', title='Lambda vs Kappa, side by side', tech='Data architecture',
         desc='Two codebases or one stream with replay: how the two architectures compare on cost, correctness and operations.',
         link='Data Architecture Patterns Reference.html#compare'),
    dict(id='rag-chunking', title='Chunking and indexing strategies for RAG', tech='Generative AI',
         desc='Chunk size, overlap and metadata decide whether retrieval finds the exact clause or only the right topic.',
         link='GenAI for Data Engineers Reference.html#ai-chunking'),
    dict(id='sql-null-traps', title='SQL NULL traps that change your results', tech='SQL',
         desc='Comparisons with NULL are unknown, not false. That small rule breaks NOT IN, COUNT, joins and filters in surprising ways.',
         link='SQL Interview Questions Reference.html#nulls'),
    dict(id='scd2-single-merge', title='SCD Type 2 with a single, idempotent Delta MERGE', tech='Databricks',
         desc='Close the old version and insert the new one in one MERGE, in a way that is safe to rerun.',
         link='Databricks Advanced Reference.html#scd2--method-1-a-single-idempotent-delta-merge'),
    dict(id='athena-partition-projection', title='Athena partition projection', tech='AWS',
         desc='Stop running crawlers or MSCK REPAIR TABLE just to register partitions: let Athena compute them from rules.',
         link='AWS Athena Reference.html#tables--partition-projection-no-partition-management-at-all'),
    dict(id='backfill-reprocessing', title='Backfill and reprocessing without double counting', tech='Data architecture',
         desc='How to reload months of history safely: idempotent writes per interval, limited concurrency and checks before and after.',
         link='Incremental Load Reference.html#backfill'),
    dict(id='transactional-outbox', title='The transactional outbox pattern', tech='Data architecture',
         desc='Write the business change and the event in one transaction, so a service never publishes an event for a change that was rolled back.',
         link='Data Architecture Patterns Reference.html#cdc--the-transactional-outbox-pattern'),
    dict(id='spill-and-oom', title='Why spilling does not always prevent out-of-memory errors', tech='Apache Spark',
         desc='Spark can spill some data to disk, but not everything. What still has to fit in memory, and what to change when it does not.',
         link='Spark Databricks Reference.html#gc--why-spilling-does-not-always-prevent-oom'),
    dict(id='table-formats-compared', title='Delta Lake vs Apache Iceberg vs Apache Hudi', tech='Open table formats',
         desc='The three open table formats compared on updates, engines, metadata and the workloads each one fits best.',
         link='Apache Hudi Reference.html#compare'),
    dict(id='redshift-dist-sort', title='Redshift distribution and sort keys', tech='AWS',
         desc='Where rows live and how they are ordered decides how much data moves during a join and how much a filter can skip.',
         link='AWS Redshift Reference.html#design'),
    dict(id='llm-failure-modes', title='Hallucination and prompt injection in data pipelines', tech='Generative AI',
         desc='How LLM failures show up in pipelines, and the checks in code that keep a wrong or manipulated answer out of your tables.',
         link='GenAI for Data Engineers Reference.html#ai-failures'),
    dict(id='kafka-lag', title='Monitoring Kafka and Kinesis lag', tech='Streaming',
         desc='Which lag numbers to watch, what a steadily growing lag means, and the first fixes to try.',
         link='Streaming Kafka Kinesis Reference.html#monitoring'),
    dict(id='medallion-mistakes', title='Common medallion architecture mistakes', tech='Data architecture',
         desc='Bronze, silver and gold are simple to draw and easy to get wrong. The mistakes teams make most often, and what to do instead.',
         link='Data Architect Reference.html#medallion--common-mistakes'),
    dict(id='glue-bookmarks', title='AWS Glue incremental processing and job bookmarks', tech='AWS',
         desc='How a Glue job remembers what it has already read, so each run processes only new files or rows.',
         link='AWS Glue Reference.html#incremental'),
    dict(id='watermarks', title='Watermarks in Flink and Spark', tech='Streaming',
         desc='How streaming engines decide when a time window is complete, and what happens to events that arrive after that.',
         link='Streaming Kafka Kinesis Reference.html#watermarks'),
    dict(id='dynamodb-access-patterns', title='DynamoDB: design for access patterns first', tech='AWS',
         desc='In DynamoDB you list the queries before the tables. How keys and indexes follow from the access patterns.',
         link='AWS DynamoDB Reference.html#modeling'),
    dict(id='liquid-clustering', title='Liquid clustering on Databricks', tech='Databricks',
         desc='Clustering that adapts as data and query patterns change, instead of fixed partitions or a full Z-order rewrite.',
         link='Spark Databricks Reference.html#liquid-clustering'),
    dict(id='airflow-reliability', title='Airflow retries, alerts and resource control', tech='Orchestration',
         desc='Timeouts, retries, pools and concurrency limits: the settings that keep one bad task from stalling the whole platform.',
         link='Apache Airflow Reference.html#reliability'),
    dict(id='sql-window-functions', title='SQL window functions in depth', tech='SQL',
         desc='Partitions, ordering and frames: how window functions really work, with the traps that change results.',
         link='Advanced SQL Reference.html#sql-windows'),
    dict(id='s3-storage-classes', title='S3 storage classes and lifecycle rules', tech='AWS',
         desc='Match each dataset to a storage class by how often it is read, and let lifecycle rules move it automatically.',
         link='AWS S3 Reference.html#classes'),
    dict(id='vacuum', title='VACUUM: deleting files nobody needs', tech='Databricks',
         desc='What VACUUM removes, how retention protects time travel and running readers, and how often to run it.',
         link='Spark Databricks Reference.html#table-maintenance--vacuum-deleting-files-nobody-needs'),
    dict(id='python-functional', title='Functional Python for data pipelines', tech='Python',
         desc='map, filter, generators and pure functions: the parts of functional style that make pipeline code easier to test.',
         link='Python for Data Engineers Reference.html#py-functional'),
]

# original standalone posts: each gets its own page at daily-tech-shots/<slug>/
POSTS = {
    'idempotent-pipelines': dict(
        title='Idempotent pipelines: the one property that makes retries safe', tech='Data architecture', level='Intermediate',
        desc='Every pipeline step will run twice one day. Idempotent writes make that harmless. Three patterns that do it, with code.',
        body='''
<p>Every pipeline step will run more than once at some point: a retry after a timeout, a backfill after a bug fix, someone pressing
“rerun” on a failed job. If running a step twice gives a different result from running it once, you get duplicated rows, double-counted
revenue and a long afternoon of cleanup.</p>
<p>A step is <strong>idempotent</strong> when running it again with the same input leaves the target in the same state. That single
property is what makes retries, backfills and manual reruns safe.</p>
<h2>Pattern 1: overwrite the slice you own</h2>
<p>If a daily job produces one day of data, let it replace exactly that day, never append to it.</p>
<pre><code>(daily_df.write
  .format("delta")
  .mode("overwrite")
  .option("replaceWhere", "order_date = '2026-12-05'")
  .saveAsTable("silver.orders"))</code></pre>
<p>Run it once or five times: the table holds one copy of 5 December.</p>
<h2>Pattern 2: MERGE on a business key</h2>
<p>When changes arrive for rows that already exist, upsert on a key that identifies the record.</p>
<pre><code>MERGE INTO silver.customers AS t
USING staged_changes AS s
ON t.customer_id = s.customer_id
WHEN MATCHED AND s.updated_at &gt; t.updated_at THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *</code></pre>
<p>The <code>updated_at</code> check also stops an old change replayed later from overwriting a newer one.</p>
<h2>Pattern 3: commit progress after the write</h2>
<p>For streams and queues, record progress (a Kafka offset, a file bookmark, a high-water mark) only after the write succeeds. A crash
between the two then causes a replay, and patterns 1 and 2 make the replay harmless.</p>
<h2>What does not work</h2>
<ul>
<li><strong>A downstream dedup job.</strong> It hides duplicates until the day it is skipped or its key is wrong.</li>
<li><strong>“It only runs once.”</strong> Schedulers retry, people rerun, and backfills are a normal part of the job.</li>
<li><strong>Append plus DISTINCT.</strong> Rows that differ only by a load timestamp are not removed.</li>
</ul>
<h2>Check it</h2>
<p>Run the step twice in a test environment and compare row counts and totals. If they change, the step is not idempotent yet.</p>
''',
        refs=[('Incremental Load: Backfill & Reprocessing', 'Incremental Load Reference.html#backfill'),
              ('Delivery Semantics & Idempotency', 'Incremental Load Reference.html#semantics')]),
    'sql-null-rules': dict(
        title='Three NULL rules that prevent wrong SQL answers', tech='SQL', level='Beginner',
        desc='NULL means unknown, and unknown spreads. Three rules explain most NULL bugs in filters, NOT IN and aggregates.',
        body='''
<p>Most surprising SQL results come from one fact: <code>NULL</code> means <em>unknown</em>, and comparing anything with unknown gives
unknown, not true and not false. Three rules follow from it.</p>
<h2>Rule 1: WHERE keeps only TRUE</h2>
<p><code>WHERE amount &lt;&gt; 100</code> drops rows where <code>amount</code> is NULL, because <code>NULL &lt;&gt; 100</code> is unknown.
If those rows matter, say so:</p>
<pre><code>WHERE amount &lt;&gt; 100 OR amount IS NULL</code></pre>
<h2>Rule 2: NOT IN breaks on a single NULL</h2>
<p><code>x NOT IN (1, 2, NULL)</code> means <code>x &lt;&gt; 1 AND x &lt;&gt; 2 AND x &lt;&gt; NULL</code>. The last part is unknown,
so the whole condition is never true and the query returns nothing. Use <code>NOT EXISTS</code> for anti-joins:</p>
<pre><code>SELECT c.id
FROM customers c
WHERE NOT EXISTS (
  SELECT 1 FROM orders o WHERE o.customer_id = c.id
);</code></pre>
<h2>Rule 3: aggregates skip NULL, COUNT(*) does not</h2>
<p><code>COUNT(x)</code> counts non-NULL values, <code>COUNT(*)</code> counts rows, and <code>AVG(x)</code> divides by the non-NULL
count. On an empty table <code>SUM(x)</code> returns NULL, not 0, so wrap it when a number is expected:</p>
<pre><code>SELECT COALESCE(SUM(amount), 0) AS revenue FROM orders;</code></pre>
<h2>In production</h2>
<p>Test queries with NULLs in every nullable column, not only clean sample data. Most NULL bugs pass tests and fail on the first
real feed.</p>
''',
        refs=[('SQL Interview Questions: NULL Traps', 'SQL Interview Questions Reference.html#nulls')]),
    'kafka-consumer-lag': dict(
        title='Kafka consumer lag: what it tells you and what to do first', tech='Streaming', level='Intermediate',
        desc='Lag is the gap between what producers wrote and what consumers processed. How to read it, and the first fixes in order.',
        body='''
<p><strong>Consumer lag</strong> is, per partition, the latest offset written minus the offset the consumer group has committed. It
tells you how far behind processing is, in messages.</p>
<h2>Read the trend, not the number</h2>
<ul>
<li><strong>Lag rises and falls back</strong> after bursts: consumers keep up on average. Usually fine.</li>
<li><strong>Lag grows steadily</strong>: consumers process slower than producers write. It will not fix itself.</li>
<li><strong>Lag high on one partition only</strong>: a hot key or a stuck consumer, not a capacity problem.</li>
</ul>
<h2>First fixes, in order</h2>
<ol>
<li><strong>Add consumers</strong> up to the number of partitions. A 12-partition topic can use 12 consumers in one group; a 13th sits idle.</li>
<li><strong>Make each message cheaper</strong>: batch database writes, avoid a network call per message, use async I/O.</li>
<li><strong>Add partitions</strong> if you need more parallelism, knowing that keys move to new partitions, so per-key order is only
guaranteed for messages written after the change.</li>
<li><strong>Split hot keys</strong> when one key dominates, if the business can accept relaxed ordering for that key.</li>
</ol>
<h2>Watch for rebalances</h2>
<p>If lag jumps every few minutes and consumers leave the group, processing a batch may take longer than
<code>max.poll.interval.ms</code>. Process smaller batches or raise the interval.</p>
<pre><code>kafka-consumer-groups.sh --bootstrap-server broker:9092 \\
  --describe --group orders-loader</code></pre>
<p>The output shows current offset, log-end offset and lag for every partition, which is the quickest way to tell a hot partition from a
slow group.</p>
''',
        refs=[('Kafka & Kinesis: Monitoring & Lag', 'Streaming Kafka Kinesis Reference.html#monitoring'),
              ('Scaling: Resharding & Rebalancing', 'Streaming Kafka Kinesis Reference.html#scaling')]),
}

# optional per-day overrides: dict(date='YYYY-MM-DD', q='bank id', insight='insight id | post:<slug> | challenge:<slug>',
#                                   time='HH:MM', status='scheduled' | 'draft' | 'archived')
SCHEDULE = []

# order of insights: an original post every week, then the guide insights, then the production challenges
POST_DAYS = {0: 'idempotent-pipelines', 7: 'sql-null-rules', 14: 'kafka-consumer-lag'}


def _seeded(ids, seed='mitechshots-techshot'):
    return sorted(ids, key=lambda i: hashlib.md5((seed + i).encode()).hexdigest())


def question_order(bank):
    first = [q for q, _ in QUESTIONS]
    rest = _seeded([q['id'] for q in bank if q['level'] != 'Beginner' and q['id'] not in first])
    return first + rest


def insight_order(challenges):
    seq, gi = [], 0
    n = len(INSIGHTS) + len(POSTS)
    for day in range(n):
        if day in POST_DAYS:
            seq.append('post:' + POST_DAYS[day])
        else:
            seq.append(INSIGHTS[gi]['id']); gi += 1
    return seq + ['challenge:' + c['slug'] for c in challenges]


def days(today, bank, challenges):
    """Every scheduled day from START to today + HORIZON_DAYS, with overrides applied; drafts removed."""
    qo, io = question_order(bank), insight_order(challenges)
    over = {s['date']: s for s in SCHEDULE}
    out = []
    end = today + datetime.timedelta(days=HORIZON_DAYS)
    d, i = START, 0
    while d <= end:
        o = over.get(d.isoformat(), {})
        status = o.get('status', 'scheduled')
        if status != 'draft':
            out.append({'date': d.isoformat(), 'time': o.get('time', PUBLISH_TIME), 'status': status,
                        'q': o.get('q', qo[i % len(qo)]), 'insight': o.get('insight', io[i % len(io)])})
        d += datetime.timedelta(days=1); i += 1
    return out


def published(entry, today):
    return entry['date'] <= today.isoformat()


# ---------------------------------------------------------------------------------------------------- manager CLI
def _cli():
    sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
    import glob, os
    from challenges import CHALLENGES
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bank = [q for f in sorted(glob.glob(os.path.join(root, 'assets', 'quizbank', '*.json')))
            for q in json.load(open(f, encoding='utf-8'))]        # the bank as last built
    by = {q['id']: q for q in bank}
    today = datetime.date.today()
    args = sys.argv[1:] or ['list']
    plan = days(today, bank, CHALLENGES)
    if args[0] == 'list':
        start = args[1] if len(args) > 1 else today.isoformat()
        n = int(args[2]) if len(args) > 2 else 14
        rows = [e for e in plan if e['date'] >= start][:n]
        for e in rows:
            st = 'published' if e['date'] <= today.isoformat() and e['status'] != 'archived' else e['status']
            q = re.sub('<[^>]+>', '', by[e['q']]['q'])[:60] if e['q'] in by else '??'
            print(f"{e['date']} {e['time']} {st:10} Q {e['q']:<32} {q}\n{'':28}I {e['insight']}")
    elif args[0] == 'calendar':
        ym = args[1] if len(args) > 1 else today.strftime('%Y-%m')
        y, m = map(int, ym.split('-'))
        first = datetime.date(y, m, 1)
        mark = {e['date']: e for e in plan}
        print(first.strftime('%B %Y').center(34)); print(' Mo   Tu   We   Th   Fr   Sa   Su')
        line = '     ' * first.weekday()
        d = first
        while d.month == m:
            e = mark.get(d.isoformat())
            s = '  . ' if not e else (' P  ' if d <= today and e['status'] != 'archived' else ' A  ' if e['status'] == 'archived' else ' S  ')
            line += f'{d.day:2}{s[1:]}'
            if d.weekday() == 6: print(line); line = ''
            d += datetime.timedelta(days=1)
        if line: print(line)
        print('P published · S scheduled · A archived · . nothing scheduled (drafts are not listed)')
    else:
        print(__doc__)


if __name__ == '__main__':
    _cli()
