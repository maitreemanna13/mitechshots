"""Chapter: AWS analytics and databases: Redshift, Athena, RDS, Aurora, DynamoDB and OpenSearch (Module 11).

Original explanations, examples and diagrams. Tested code: tools/course_code/aws_analytics (standard library and
boto3 against moto; no AWS account is used). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'aws-analytics-databases',
    'title': 'AWS Analytics and Databases: Redshift, Athena, RDS, Aurora, DynamoDB and OpenSearch',
    'description': 'Choosing the AWS store for each workload, cutting Athena scan bytes 150 times with layout, and '
                   'designing a DynamoDB table from access patterns.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10, boto3 1.34, moto 5.2.7. Service behaviour checked against AWS documentation on 2026-12-16.',
    'lab_minutes': 45,
    'prerequisites': ['AWS storage and processing (this module).', 'Serving: MongoDB, Redis, analytical databases and APIs (Module 10).'],
    'objectives': [
        'Match Athena, Redshift, RDS, Aurora, DynamoDB and OpenSearch to workloads.',
        'Estimate Athena scan bytes and show how format, partitions and columns change them.',
        'Design a DynamoDB table and index from access patterns, and show why scans fail at scale.',
        'Explain when Redshift beats Athena for the same data.',
        'Combine stores in one platform without copying data needlessly.',
    ],
    'why': '<p>Calder Mutual\'s analysts used Athena on raw CSV claims with <code>SELECT *</code>. Each dashboard refresh read every claim ever filed, and the monthly bill grew with every new day of data. Meanwhile the claims app team had put customer claims in DynamoDB with a random key, and the "my claims" screen scanned the whole table.</p>'
           '<p>The lab measures both. For 120,000 claims scaled to production, a full scan of gzip CSV reads 23.33 GB; filtering on a date partition reads 0.78 GB; a columnar layout reading only two columns of one day reads 0.15 GB, 156 times less. In DynamoDB, built with boto3 against moto, a key-designed Query returns a customer\'s 4 claims by reading 4 items; the same answer by Scan reads all 3,000.</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Analytics Engineer'],
    'outcomes': ['A store-per-workload map.', 'A scan cost method.', 'A DynamoDB design method.'],
    'concepts': {
        'simple': ul(
            '<strong>Athena</strong>: serverless SQL over files in S3, billed by bytes scanned.',
            '<strong>Redshift</strong>: a managed data warehouse for fast SQL over curated data, provisioned or serverless.',
            '<strong>RDS and Aurora</strong>: managed relational databases for applications (PostgreSQL, MySQL and others).',
            '<strong>DynamoDB</strong>: a key-value and document database that stays fast at any scale if you design keys for your queries.',
            '<strong>OpenSearch</strong>: search and log analytics over text and events.'),
        'intermediate': '''
<p><strong>Athena cost is bytes scanned.</strong> Athena (based on Trino) reads from S3 and bills on the bytes it scans, with a 10 MB minimum per query. Three levers: partition filters (read one day: 30 times less in the lab), columnar formats such as Parquet (read only needed columns), and compression. One day, two columns, columnar: 0.15 GB against 23.33 GB, 156 times less. The lab\'s columnar stand-in compresses each column with zlib; real Parquet usually compresses further with dictionary and run-length encodings.</p>
<p><strong>When Redshift.</strong> Many concurrent users, repeated dashboard queries, complex joins over curated models, and predictable latency favour a warehouse: data is loaded into managed columnar storage with sort keys, distribution and caching. Redshift Spectrum and data-sharing let it read S3 tables too. Athena suits ad hoc and infrequent queries where paying per query beats keeping capacity running.</p>
<p><strong>Relational databases.</strong> RDS runs managed engines; Aurora is AWS\'s compatible PostgreSQL and MySQL with storage replicated six ways across three Availability Zones and up to 15 read replicas. They serve applications and are sources for change data capture, not analytics engines.</p>''',
        'advanced': '''
<p><strong>DynamoDB design starts with access patterns.</strong> Write the queries first, then choose keys. In the lab: A1 a customer\'s claims in a date range (partition key <code>CUST#id</code>, sort key <code>CLAIM#date#id</code>, Query with <code>between</code>); A2 open claims oldest first (a global secondary index on status and date); A3 one claim by id (a small lookup item). Each answer reads only what it returns. Scan reads everything and filters afterwards: 3,000 items to return 4. Items are limited to 400 KB, and a Query returns at most 1 MB per page.</p>
<p><strong>Index trade-offs.</strong> Global secondary indexes are eventually consistent, cost writes for every projected attribute, and can be throttled separately. Choose on-demand capacity for spiky or unknown traffic and provisioned capacity with autoscaling for steady traffic. Hot partition keys (one huge customer) need write sharding.</p>
<p><strong>OpenSearch.</strong> Inverted indexes for full-text search, fuzzy matching and log analytics, with dashboards. It is not a system of record; feed it from the lake or a stream and rebuild indexes when needed.</p>''',
        'architect': '''
<p><strong>Polyglot, not copies everywhere.</strong> A typical platform: S3 plus catalog as the lake; Athena for exploration; Redshift for curated BI; Aurora for the app\'s transactions and as a CDC source; DynamoDB for high-scale lookups; OpenSearch for search. Each store is fed from the lake or from events, with one owner and a contract.</p>
<p><strong>Choose by access pattern, latency, concurrency and cost model.</strong> Pay-per-query (Athena), capacity (Redshift provisioned, RDS), per-request (DynamoDB on-demand) and serverless capacity units (Redshift Serverless) suit different usage shapes. Estimate each with your query mix.</p>
<p><strong>Make scan cost visible.</strong> Report bytes scanned per query and per team; set workgroup limits in Athena; review the top queries monthly. Layout fixes (partitions, Parquet, compaction) usually beat engine changes.</p>
<p><strong>Check service facts when deciding.</strong> Engines, limits and pricing change; date what you relied on.</p>''',
    },
    'diagrams': [
        {'id': 'scan', 'title': 'Athena bytes scanned at production scale',
         'caption': 'From the lab: 120,000 measured claims scaled 10,000 times.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="as-t as-d" class="dg">
<title id="as-t">Bytes scanned by layout</title>
<desc id="as-d">SELECT star over all days in gzip CSV: 23.33 GB. Columnar, all days: 19.65 GB. One day, CSV: 0.78 GB. One day, columnar, all columns: 0.66 GB. One day, columnar, two columns: 0.15 GB.</desc>
<g class="dg-mut"><text x="10" y="32">all days, CSV</text><text x="10" y="68">all days, columnar</text><text x="10" y="104">one day, CSV</text><text x="10" y="140">one day, columnar</text><text x="10" y="176">one day, 2 columns</text></g>
<rect class="dg-warn" x="170" y="20" width="420" height="16" rx="2"/><rect class="dg-warn" x="170" y="56" width="354" height="16" rx="2"/><rect class="dg-box" x="170" y="92" width="14" height="16" rx="2"/><rect class="dg-box" x="170" y="128" width="12" height="16" rx="2"/><rect class="dg-acc" x="170" y="164" width="3" height="16" rx="2"/>
<g class="dg-txt"><text x="596" y="33">23.33 GB</text><text x="530" y="69">19.65 GB</text><text x="192" y="105">0.78 GB</text><text x="190" y="141">0.66 GB</text><text x="182" y="177">0.15 GB · 156× less</text></g></svg>'''},
        {'id': 'ddb', 'title': 'DynamoDB keys from access patterns',
         'caption': 'From the lab. Each access pattern maps to one key or index read.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="dd-t dd-d" class="dg">
<title id="dd-t">Single-table design</title>
<desc id="dd-d">A1 customer claims in a date range uses PK CUST id and SK CLAIM date id with between. A2 open claims oldest first uses index GSI1 with GSI1PK STATUS open and GSI1SK date. A3 claim by id uses GetItem on PK CLAIM id and SK META. A scan for A1 reads 3,000 items to return 4.</desc>
<rect class="dg-box" x="10" y="20" width="200" height="44" rx="6"/><rect class="dg-box" x="10" y="80" width="200" height="44" rx="6"/><rect class="dg-box" x="10" y="140" width="200" height="44" rx="6"/>
<rect class="dg-acc" x="260" y="20" width="370" height="44" rx="6"/><rect class="dg-acc" x="260" y="80" width="370" height="44" rx="6"/><rect class="dg-acc" x="260" y="140" width="370" height="44" rx="6"/>
<g class="dg-line"><line x1="210" y1="42" x2="260" y2="42"/><line x1="210" y1="102" x2="260" y2="102"/><line x1="210" y1="162" x2="260" y2="162"/></g>
<g class="dg-txt"><text x="20" y="46">A1 customer claims, dates</text><text x="20" y="106">A2 open claims, oldest</text><text x="20" y="166">A3 claim by id</text>
<text x="270" y="40">Query PK=CUST#U007, SK between</text><text x="270" y="100">Query GSI1: STATUS#open by date</text><text x="270" y="160">GetItem PK=CLAIM#id, SK=META</text></g>
<g class="dg-mut"><text x="270" y="56">4 read for 4 (Scan: 3,000 read)</text><text x="270" y="116">5 read for 5</text><text x="270" y="176">1 read</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Measure how layout changes Athena scan bytes, and design a DynamoDB table from access patterns with boto3 against moto.',
        'setup': '<p>Python 3.10 or later and <code>pip install "moto[dynamodb]==5.2.7" boto3</code>. No AWS account is used. Part 1 uses only the standard library; its columnar layout is a stand-in for Parquet.</p>',
        'steps': [
            '<strong>Read</strong> <code>scan_model.py</code>. Why does the CSV layout read all columns whatever the query selects?',
            '<strong>Run</strong> <code>python analytics_lab.py</code>. Which lever gave the biggest reduction?',
            '<strong>Add</strong> a query: one month, columnar, status only. Estimate its bytes before running it.',
            '<strong>Read</strong> <code>claims_table.py</code> and add A4: all claims on one date across customers. Which index would you add?',
            '<strong>Make</strong> customer U007 hold 50% of claims. What happens to its partition, and how would you shard it?',
            '<strong>Write</strong> a store map for a platform you know: workload, store, cost model and why.',
        ],
        'code': [
            tested('scan_model.py: bytes scanned by layout', 'aws_analytics/scan_model.py'),
            tested('claims_table.py: DynamoDB design', 'aws_analytics/claims_table.py'),
            tested('aws_local.py: boto3 against moto', 'aws_analytics/aws_local.py'),
            tested('analytics_lab.py', 'aws_analytics/analytics_lab.py', 'aws_analytics/analytics_lab'),
            tested('test_analytics.py', 'aws_analytics/test_analytics.py'),
        ],
        'verify': ul('23.33 GB full CSV scan; 0.15 GB for one day and two columns.', 'A1 Query reads 4 items; Scan reads 3,000.', 'A2 returns open claims in date order.', 'Tiny queries are billed 10 MB.'),
        'extend': ul('Write real Parquet with pyarrow and compare sizes with the model.', 'Add a DynamoDB Stream consumer that feeds claims to the lake.'),
    },
    'scenarios': [
        {'id': 'sc-athena', 'title': 'The Athena bill that grew every day', 'industry': 'Insurance', 'kind': 'Scan cost', 'context': 'Dashboards ran SELECT * over raw CSV claims.', 'architecture': 'Athena over unpartitioned CSV.', 'volume': 'Growing daily.',
         'problem': 'Query cost and time rose linearly with history.', 'symptoms': ul('Bytes scanned per query equal to table size.'), 'impact': 'Budget overrun.',
         'investigation': ol('Listed top queries by bytes scanned.'), 'root_cause': 'No partitions, row format, SELECT *.', 'mitigation': 'Workgroup scan limit.',
         'solution': 'Silver tables in Parquet partitioned by date; dashboards select needed columns with date filters; frequent dashboards moved to Redshift.',
         'steps': ol('Find top scanners.', 'Convert and partition.', 'Rewrite queries.'), 'code': snippet('CTAS to Parquet partitioned by date (illustrative)', '''CREATE TABLE silver.claims
WITH (format = 'PARQUET', partitioned_by = ARRAY['claim_date'],
      external_location = 's3://calder-silver/claims/')
AS SELECT claim_id, policy_id, customer_id, region, status, CAST(amount AS DECIMAL(12,2)) AS amount, claim_date
FROM bronze.claims_csv;''', 'sql', 'untested'),
         'alternatives': ul('Iceberg tables with compaction.'), 'tradeoffs': 'Conversion jobs to run.', 'validation': 'Bytes scanned per dashboard.', 'monitoring': 'Workgroup scan metrics.',
         'interview': '"On Athena, layout is the bill."'},
        {'id': 'sc-scan', 'title': 'The screen that scanned the table', 'industry': 'Insurance', 'kind': 'Key design', 'context': 'A "my claims" screen used DynamoDB Scan with a filter.', 'architecture': 'DynamoDB with random claim id keys.', 'volume': 'Millions of claims.',
         'problem': 'Latency and cost grew with the table.', 'symptoms': ul('Consumed capacity far above items returned.'), 'impact': 'Slow app, high bill.',
         'investigation': ol('Compared ScannedCount with Count.'), 'root_cause': 'Keys not designed for the access pattern.', 'mitigation': 'Cached per customer.',
         'solution': 'Partition key by customer, sort key by date and claim; GSI for status queue; lookup item by claim id.',
         'steps': ol('List access patterns.', 'Design keys.', 'Migrate with a backfill.'), 'code': snippet('Query by key', '''table.query(KeyConditionExpression=Key("PK").eq("CUST#U007") &
            Key("SK").between("CLAIM#2026-11-01", "CLAIM#2026-11-15~"))''', 'python'),
         'alternatives': ul('Aurora with an index if patterns are relational.'), 'tradeoffs': 'New patterns may need new indexes.', 'validation': 'Items read per request.', 'monitoring': 'Consumed capacity per operation.',
         'interview': '"In DynamoDB, write the queries before the table."'},
        {'id': 'sc-oltp', 'title': 'Reports on the production database', 'industry': 'Retail', 'kind': 'Workload mix', 'context': 'Analysts queried the Aurora primary.', 'architecture': 'Aurora PostgreSQL serving the shop.', 'volume': 'Illustrative.',
         'problem': 'Checkout slowed during reporting.', 'symptoms': ul('Long queries holding resources.'), 'impact': 'Lost orders.',
         'investigation': ol('Matched slow checkouts to report runs.'), 'root_cause': 'Analytics on the transactional primary.', 'mitigation': 'Moved reports to a read replica.',
         'solution': 'CDC from Aurora into the lake and Redshift (or a zero-ETL integration where it fits); reports run there.',
         'steps': ol('Stop analytics on primaries.', 'Stream changes out.', 'Model for analytics.'), 'code': snippet('Separation rule', '''application -> Aurora primary
reports     -> Redshift or Athena, fed by CDC''', 'text'),
         'alternatives': ul('Read replicas for light reporting.'), 'tradeoffs': 'Some delay in analytics.', 'validation': 'Checkout latency during reports.', 'monitoring': 'Replica lag; CDC lag.',
         'interview': '"Transactions and analytics want different databases."'},
    ],
    'questions': [
        Q(1, 'E', 'athena', 'Conceptual', 'How does Athena charge for queries?', 'Bytes.', 'By bytes scanned, with a 10 MB minimum per query (a provisioned capacity option also exists).', 'Layout is cost.', 'Provisioned capacity.', 'SELECT * on CSV.', 'Pay per byte read.'),
        Q(2, 'E', 'store', 'Multiple choice', 'Which store suits key lookups at very high scale with known access patterns?', 'Key-value.', 'DynamoDB.', 'Designed keys, predictable latency.', 'Aurora with indexes.', 'Scans for lookups.', 'DynamoDB.', '#concepts',
          options=['DynamoDB', 'Athena', 'Redshift', 'OpenSearch'], answer=0),
        Q(3, 'E', 'scan', 'Conceptual', 'Why is DynamoDB Scan a poor fit for an app screen?', 'Reads all.', 'It reads every item and filters afterwards: 3,000 items to return 4 in the lab, growing with the table.', 'Design keys.', 'Query or GetItem.', 'Filtering scans.', 'Read what you return.'),
        Q(4, 'E', 'aurora', 'Conceptual', 'What are RDS and Aurora for in a data platform?', 'Applications.', 'Transactional application databases and CDC sources, not analytics engines.', 'Workload fit.', 'Read replicas.', 'Analytics on primaries.', 'OLTP and sources.'),
        Q(5, 'I', 'sql', 'SQL', 'silver.claims is Parquet partitioned by claim_date. Total amount by region for 5 November, scanning as little as possible.', 'Filter and project.', "SELECT region, SUM(amount) AS total\nFROM silver.claims\nWHERE claim_date = '2026-11-05'\nGROUP BY region;", 'Pruning and column projection.', 'Pre-aggregated tables.', 'SELECT * then filter.', 'Partition filter, two columns.', '#lab',
          output='Four rows, one per region.'),
        Q(6, 'I', 'coding', 'Coding', 'With boto3, query a customer\'s claims between two dates from the lab\'s table.', 'Key condition.', "from boto3.dynamodb.conditions import Key\n\nresp = table.query(KeyConditionExpression=Key('PK').eq('CUST#U007') &\n                   Key('SK').between('CLAIM#2026-11-01', 'CLAIM#2026-11-15~'))\nitems = resp['Items']", 'Query uses keys.', 'Paginate with LastEvaluatedKey.', 'Scan with a filter.', 'PK equals, SK between.', '#lab',
          output='4 items for U007 in the lab, 4 read.'),
        Q(7, 'I', 'redshift', 'Scenario', 'When would you move a dashboard from Athena to Redshift?', 'Repetition and concurrency.', 'When it is refreshed often by many users with joins and needs predictable latency; per-query scan cost and latency then exceed a warehouse\'s capacity cost.', 'Cost model fit.', 'Materialised views in Athena via CTAS.', 'Keeping everything on Athena.', 'Frequent, concurrent, joined.', '#concepts'),
        Q(8, 'I', 'gsi', 'Scenario', 'What do global secondary indexes cost?', 'Writes and consistency.', 'Extra writes for projected attributes, separate capacity and throttling, and eventual consistency.', 'Design trade-offs.', 'Sparse indexes.', 'An index per attribute.', 'Writes and eventual reads.', '#concepts'),
        Q(9, 'A', 'hot', 'Scenario', 'One customer holds half of all claims. What happens in DynamoDB and what do you do?', 'Hot partition.', 'Its partition key concentrates traffic and can throttle; shard the key (CUST#id#n), spread writes, and merge on read.', 'Even load.', 'Separate table for large tenants.', 'Ignoring key skew.', 'Write sharding.', '#concepts'),
        Q(10, 'A', 'minimum', 'Scenario', 'Thousands of tiny Athena queries cost more than expected. Why?', 'Minimum.', 'Each is billed at least 10 MB; batch them, cache results, or serve from a store suited to small lookups.', 'Per-query minimums.', 'Result reuse.', 'Tiny queries on Athena.', '10 MB each.', '#lab'),
        Q(11, 'A', 'opensearch', 'Scenario', 'Should OpenSearch be a system of record?', 'Derived index.', 'No; feed it from the lake or a stream and be able to rebuild indexes; keep the source of truth elsewhere.', 'Rebuildable.', 'Snapshots.', 'Only copy in OpenSearch.', 'Index, not record.', '#concepts'),
        Q(12, 'A', 'cdc', 'Architecture design', 'How do you get Aurora data into analytics without loading the primary?', 'Change streams.', 'CDC (DMS or log-based tools) into the lake and warehouse, or a zero-ETL integration where it fits; reports never hit the primary.', 'Separate workloads.', 'Read replicas for small reports.', 'Nightly full extracts from the primary.', 'Stream changes out.', '#scenarios'),
        Q(13, 'X', 'polyglot', 'Open-ended', 'How do you avoid uncontrolled copies in a polyglot platform?', 'Ownership.', 'One source per dataset, feeds from the lake or events, contracts and owners for each derived store, and lineage in the catalog.', 'Traceable copies.', 'One store for all.', 'Ad hoc exports.', 'Source, feed, owner.', '#concepts'),
        Q(14, 'X', 'costmodel', 'Open-ended', 'Compare cost models across Athena, Redshift and DynamoDB.', 'Usage shapes.', 'Athena: per byte scanned; Redshift: provisioned nodes or serverless capacity units over time; DynamoDB: per request (on-demand) or provisioned capacity; pick by usage shape and measure.', 'Cost follows usage.', 'Reserved capacity.', 'Comparing list prices only.', 'Per byte, per hour, per request.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Map Calder Mutual\'s workloads to AWS stores.', 'Store per workload.', 'Lake in S3 with Glue Catalog; Athena for exploration with partitioned Parquet; Redshift for BI; Aurora for the claims app and CDC source; DynamoDB for "my claims" lookups; OpenSearch for claim note search; feeds and owners for each.', 'Complete map.', 'Warehouse only.', 'Analytics on Aurora.', 'Workload to store.', '#lab'),
    ],
    'mistakes': [
        M('SELECT * on Athena', 'Convenient.', 'Pays for every column.', 'Select columns; partition filters; Parquet.', 'Tiny tables.'),
        M('Designing DynamoDB like SQL', 'Familiar.', 'Scans and hot keys.', 'Keys from access patterns.', 'None.'),
        M('Analytics on the OLTP primary', 'Data is there.', 'Slow application.', 'CDC to analytics stores.', 'Tiny databases.'),
        M('OpenSearch as source of truth', 'It has the data.', 'Lost data on rebuilds.', 'Feed from the lake.', 'None.')],
    'decision': {'intro': 'Which AWS store for which need?', 'rows': [
        ('Ad hoc SQL over the lake', 'Athena', 'Pay per query.'),
        ('BI with concurrency and joins', 'Redshift', 'Warehouse performance.'),
        ('Transactional application', 'RDS or Aurora', 'Relational integrity.'),
        ('Key lookups at any scale', 'DynamoDB', 'Designed keys.'),
        ('Search and log analytics', 'OpenSearch', 'Inverted indexes.')]},
    'assessment': {
        'quiz': [
            Z('Full', 'Full scan of gzip CSV at production scale?', ['23.33 GB', '0.15 GB', '0.78 GB', '19.65 GB'], 'From the lab.'),
            Z('Best', 'Lab layout that scanned least?', ['One day, columnar, two columns', 'All days, columnar', 'One day, CSV', 'All days, CSV'], '0.15 GB.'),
            Z('Min', 'Minimum bytes billed per Athena query?', ['10 MB', '1 MB', '100 MB', 'None'], 'Per AWS pricing rules.'),
            Z('Q', 'Items read by the A1 Query?', ['4', '3,000', '1,500', '1'], 'Only matches.'),
            Z('S', 'Items read by the equivalent Scan?', ['3,000', '4', '1,500', '200'], 'Every item.'),
            Z('Idx', 'Which index serves the open-claims queue?', ['GSI1 on status and date', 'The table key', 'A local index on amount', 'None'], 'Status, then date.')],
        'assignment': '<p>For a platform you know, list five workloads with query patterns, latency, concurrency and frequency; map each to an AWS store with its cost model; estimate scan bytes for the top Athena query before and after a layout change; and design DynamoDB keys for one application with at least three access patterns, tested with moto.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: workload map 3, scan estimate 3, DynamoDB design and tests 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Athena bills bytes scanned; minimum 10 MB.', 'Partitions, columnar formats, column lists.', 'Redshift for frequent, concurrent BI.', 'Aurora for apps and CDC.', 'DynamoDB keys from access patterns.', 'OpenSearch is a derived index.'],
        'terms': [('Partition pruning', 'Skipping partitions by filter.'), ('Single-table design', 'Several entity types in one DynamoDB table keyed by access pattern.'), ('GSI', 'Global secondary index.'), ('Spectrum', 'Redshift reading S3 tables.'), ('Zero-ETL', 'Managed replication from operational databases to analytics.')],
        'configs': [('BytesScannedCutoffPerQuery', 'Athena workgroup', 'Cap per-query scans'), ('BillingMode', 'DynamoDB', 'On-demand or provisioned'), ('sort key, distribution style', 'Redshift', 'Table layout')],
        'practices': ['Review top queries by bytes monthly.', 'Write access patterns before DynamoDB tables.', 'Keep analytics off OLTP primaries.'],
        'talking': ['On Athena, layout is the bill.', 'In DynamoDB, write the queries before the table.', 'Transactions and analytics want different databases.']},
    'references': [
        {'title': 'Amazon Athena: performance tuning', 'url': 'https://docs.aws.amazon.com/athena/latest/ug/performance-tuning.html', 'version': 'current', 'note': 'Partitions, formats and compression.'},
        {'title': 'Amazon Athena pricing', 'url': 'https://aws.amazon.com/athena/pricing/', 'version': 'current', 'note': 'Per-byte billing and minimums.'},
        {'title': 'Amazon Redshift: what is Redshift', 'url': 'https://docs.aws.amazon.com/redshift/latest/mgmt/welcome.html', 'version': 'current', 'note': 'Provisioned and serverless.'},
        {'title': 'Amazon Aurora: overview', 'url': 'https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/CHAP_AuroraOverview.html', 'version': 'current', 'note': 'Storage and replicas.'},
        {'title': 'Amazon DynamoDB: best practices for designing and architecting', 'url': 'https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/best-practices.html', 'version': 'current', 'note': 'Keys, indexes and partitions.'},
        {'title': 'Amazon OpenSearch Service', 'url': 'https://docs.aws.amazon.com/opensearch-service/latest/developerguide/what-is.html', 'version': 'current', 'note': 'Search and log analytics.'}],
}
