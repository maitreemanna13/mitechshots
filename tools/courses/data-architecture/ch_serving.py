"""Chapter: Serving: MongoDB, Redis, analytical databases and APIs (Module 10).

Original explanations, examples and diagrams. Tested code: tools/course_code/serving. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'serving-layer-design',
    'title': 'Serving: MongoDB, Redis, Analytical Databases and APIs',
    'description': 'Choosing a serving store from the access pattern, publishing new data without mixed reads, and '
                   'setting cache lifetimes against staleness.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). The stores are models of access paths, not benchmarks of the products.',
    'lab_minutes': 40,
    'prerequisites': ['SLAs, SLOs and SLIs (this module).', 'Columnar formats (Module 9).'],
    'objectives': [
        'Choose between key-value, document, analytical and search stores from the queries they must answer.',
        'Explain why a lakehouse table is rarely the right store behind a low-latency API.',
        'Publish a new data version to a serving store without readers seeing mixed versions.',
        'Set a cache lifetime from the hit rate and staleness you can accept.',
        'Design a data API: contract, pagination, limits and freshness.',
    ],
    'why': '<p>Calder Mutual\'s customer app showed a policyholder\'s claims summary by querying the gold lakehouse table directly. Each request scanned files, took seconds, and cost money at every page view. The team then loaded the table into a document store each night with upserts, and during the load customers saw totals from two different days on one screen.</p>'
           '<p>The lab compares access paths over 10,000 customers: a lookup by key touches 1 row in a key-value or document store and 10,000 in a columnar scan; a lookup by email touches 10,000 documents without an index and 1 with one. Publishing day 2 by in-place upserts gives mixed results in all 20 reads taken during the load; loading a new collection and switching an alias gives none, and a failed validation leaves the alias on day 1. A cache with a 300-second lifetime serves 54.9% of requests from memory, but 12.8% of all responses are older than the latest version.</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Backend Engineer'],
    'outcomes': ['A store choice justified by access patterns.', 'A safe publish pattern.', 'A cache lifetime chosen with numbers.'],
    'concepts': {
        'simple': ul(
            '<strong>Serving layer</strong>: the stores and APIs that applications and people read from, as opposed to where data is processed.',
            '<strong>Access pattern</strong>: how data is read: by key, by another field, by range, or aggregated over many rows.',
            '<strong>Key-value store</strong> (for example Redis): get and put by key, very fast, usually in memory.',
            '<strong>Document store</strong> (for example MongoDB): records as documents with secondary indexes.',
            '<strong>Analytical database</strong>: scans and aggregates many rows quickly; columnar.'),
        'intermediate': '''
<p><strong>Start from the queries.</strong> List each query an application makes, with its rate, latency target and freshness need. A profile by customer id is a key lookup: 1 row touched in a key-value or document store, 10,000 in a columnar scan of the lab\'s table. A lookup by email needs a secondary index: 10,000 documents touched without one, 1 with one. A top-10 by region scans the region\'s rows in any store; a columnar store reads only 3 of the 5 columns to do it.</p>
<p><strong>Why not serve from the lakehouse?</strong> Lakehouse tables are built for scans over files in object storage: good throughput, but latency per query is often seconds and cost grows with every request. Applications that need milliseconds at high request rates read from a serving store loaded from the lakehouse.</p>
<p><strong>Match the store.</strong> Key lookups at very high rates: a key-value store. Lookups by several fields, nested records: a document store with indexes. Aggregations over many rows with many concurrent users: an analytical database such as ClickHouse, Apache Druid or Apache Pinot. Text and fuzzy search: a search engine such as OpenSearch.</p>''',
        'advanced': '''
<p><strong>Publish versions, not rows.</strong> Upserting a new day into the live collection means a reader during the load sees some customers from day 1 and some from day 2; in the lab, all 20 reads during the load were mixed. Instead, load a new collection, validate it (row counts, totals, null checks), then switch an alias the application reads. Readers see day 1 until the switch and day 2 after it. If validation fails, the alias stays on day 1, as in the lab. Search engines support atomic index alias swaps; in other stores use a view, a configuration entry or a rename where the store documents it as atomic.</p>
<p><strong>Caching.</strong> Cache-aside: the API looks in the cache, and on a miss reads the store and fills the cache with a lifetime (TTL). Longer lifetimes raise hit rates and staleness together: in the lab, 10 seconds gives 20.5% hits and 0.3% stale responses; 300 seconds gives 54.9% and 12.8%; an hour gives 68.7% and 50.4%. Choose the lifetime from the staleness the product accepts, or clear affected keys when a new version is published.</p>
<p><strong>Skew helps caches.</strong> The lab\'s requests are skewed: a few customers are asked for far more often. Real traffic usually is, which is why small caches work. Measure your key distribution before sizing one.</p>''',
        'architect': '''
<p><strong>Design the API as a product.</strong> A data API has a contract (fields, types, meaning), versioning, pagination for lists, rate limits per client, and a stated freshness ("as of" in the response). Return the data version with every response so clients and support can see what they were shown.</p>
<p><strong>Precompute for the read.</strong> Shape serving data for the query: one document per customer with what the screen needs, or a pre-aggregated table per dashboard. Joins at request time are a common source of latency.</p>
<p><strong>Reverse ETL and operational systems.</strong> Pushing gold data into operational tools (CRM, marketing) is serving too: treat each target as a consumer with a contract, idempotent writes and monitoring.</p>
<p><strong>Count the cost per request.</strong> Serving costs scale with request rate, not data volume. Compare cost per thousand requests across options, with today\'s prices recorded as a dated snapshot.</p>''',
    },
    'diagrams': [
        {'id': 'paths', 'title': 'Rows touched by access path',
         'caption': 'From the lab, 10,000 customers. The right store turns a scan into a lookup.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="sv-t sv-d" class="dg">
<title id="sv-t">Rows touched per query</title>
<desc id="sv-d">Profile by id: 1 row in a key-value or document store, 10,000 in a columnar scan. Profile by email: 10,000 documents without an index, 1 with an email index. Top 10 by region: 10,000 rows scanned in a columnar or document store; columnar reads 3 of 5 columns.</desc>
<g class="dg-mut"><text x="10" y="32">id: key-value or document</text><text x="10" y="64">id: columnar scan</text><text x="10" y="96">email: no index</text><text x="10" y="128">email: with index</text><text x="10" y="160">top 10 by region: columnar</text><text x="10" y="192">top 10 by region: documents</text></g>
<rect class="dg-acc" x="220" y="20" width="4" height="16" rx="2"/><rect class="dg-warn" x="220" y="52" width="340" height="16" rx="2"/><rect class="dg-warn" x="220" y="84" width="340" height="16" rx="2"/><rect class="dg-acc" x="220" y="116" width="4" height="16" rx="2"/><rect class="dg-box" x="220" y="148" width="340" height="16" rx="2"/><rect class="dg-warn" x="220" y="180" width="340" height="16" rx="2"/>
<g class="dg-txt"><text x="232" y="33">1</text><text x="568" y="65">10,000</text><text x="568" y="97">10,000</text><text x="232" y="129">1</text><text x="568" y="161">10,000 (3 columns)</text><text x="568" y="193">10,000 (whole)</text></g></svg>'''},
        {'id': 'publish', 'title': 'Publish by alias swap',
         'caption': 'Load and validate a new version beside the live one, then switch the alias in one step.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="ps-t ps-d" class="dg">
<title id="ps-t">Alias swap publishing</title>
<desc id="ps-d">The API reads the alias gold, which points to gold_v1. A load job writes gold_v2 and validates row counts and totals. If validation passes, the alias switches to gold_v2 in one step; if it fails, the alias stays on gold_v1.</desc>
<rect class="dg-acc" x="20" y="70" width="100" height="44" rx="6"/><rect class="dg-box" x="180" y="70" width="110" height="44" rx="6"/>
<rect class="dg-box" x="360" y="20" width="120" height="44" rx="6"/><rect class="dg-warn" x="360" y="120" width="120" height="44" rx="6"/><rect class="dg-box" x="520" y="120" width="100" height="44" rx="6"/>
<g class="dg-line"><line x1="120" y1="92" x2="180" y2="92"/><line x1="290" y1="92" x2="360" y2="42"/><line x1="290" y1="92" x2="360" y2="142" stroke-dasharray="5 4"/><line x1="480" y1="142" x2="520" y2="142"/></g>
<g class="dg-txt"><text x="50" y="96">API</text><text x="192" y="96">alias "gold"</text><text x="372" y="46">gold_v1 (live)</text><text x="372" y="146">gold_v2 (loading)</text><text x="532" y="146">validate</text></g>
<g class="dg-mut"><text x="300" y="120">switch after</text><text x="300" y="134">validation</text><text x="520" y="182">fail: alias stays v1</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Compare access paths across store shapes, publish a new version without mixed reads, and choose a cache lifetime.',
        'setup': '<p>Python 3.10 or later. Nothing to install. The stores count rows touched; they do not measure product latency, which depends on hardware, network and configuration.</p>',
        'steps': [
            '<strong>Read</strong> <code>stores.py</code>. Which operations scan and which look up?',
            '<strong>Run</strong> <code>python serving_lab.py</code>. Why does an email index change 10,000 to 1?',
            '<strong>Add</strong> a region index to the document store. How many documents does the top-10 query touch now, and is it still worth it?',
            '<strong>Change</strong> <code>in_place</code> to read only one customer. Are reads still inconsistent, and could a user notice?',
            '<strong>Add</strong> invalidation: when a new version is published, clear the cache. Compare staleness at a 3,600-second lifetime.',
            '<strong>Write</strong> a serving design for one screen: queries with rates and targets, store, document shape, publish method, cache lifetime and API contract.',
        ],
        'code': [
            tested('stores.py: three access-path models', 'serving/stores.py'),
            tested('publish.py: in-place, alias swap and cache-aside', 'serving/publish.py'),
            tested('serving_lab.py', 'serving/serving_lab.py', 'serving/serving_lab'),
            tested('test_serving.py', 'serving/test_serving.py'),
        ],
        'verify': ul('Key lookup: 1 row; columnar scan by id: 10,000.', 'Email lookup: 10,000 without an index, 1 with it.', 'In-place: 20 of 20 reads mixed; alias swap: 0; failed validation keeps gold_v1.', 'TTL 300 s: 54.9% hits, 12.8% stale.'),
        'extend': ul('Add a pre-aggregated table for the top-10 query and compare rows touched.', 'Add per-client rate limits to the API model.'),
    },
    'scenarios': [
        {'id': 'sc-lake-api', 'title': 'An app reading the lakehouse', 'industry': 'Insurance', 'kind': 'Wrong store', 'context': 'A customer app queried a gold lakehouse table for each page view.', 'architecture': 'SQL engine over object storage behind an API.', 'volume': 'Illustrative.',
         'problem': 'Pages took seconds and query costs rose with traffic.', 'symptoms': ul('High per-request latency.', 'Cost proportional to page views.'), 'impact': 'Poor app experience.',
         'investigation': ol('Listed the app\'s queries: all lookups by policy or customer.'), 'root_cause': 'A scan-oriented store served key lookups.', 'mitigation': 'Cached results.',
         'solution': 'A document per customer, loaded nightly from gold by alias swap, behind the API.',
         'steps': ol('List queries.', 'Pick a store by pattern.', 'Shape documents for the screen.'), 'code': snippet('One document per customer (illustrative)', '''{"customer_id": 4242, "as_of": "2026-12-15", "data_version": "gold_v2",
 "policies": [{"policy_id": "P-17", "status": "active"}],
 "claims_summary": {"open": 1, "paid_ytd": 1250.00}}''', 'json'),
         'alternatives': ul('Key-value store with serialised payloads.'), 'tradeoffs': 'Another store to load and run.', 'validation': 'Latency percentiles under load.', 'monitoring': 'p99 latency and errors per endpoint.',
         'interview': '"Store choice follows the read, not the write."'},
        {'id': 'sc-mixed', 'title': 'Two days on one screen', 'industry': 'Banking', 'kind': 'Publish consistency', 'context': 'Nightly upserts loaded balances into the live collection.', 'architecture': 'Document store loaded by a batch job.', 'volume': 'Illustrative.',
         'problem': 'During the load, a summary showed some accounts from yesterday and some from today.', 'symptoms': ul('Totals that did not add up during load windows.'), 'impact': 'Customer complaints.',
         'investigation': ol('Compared load windows with complaint times.'), 'root_cause': 'Rows updated one by one in the live collection.', 'mitigation': 'Moved loads to quiet hours.',
         'solution': 'Load a new collection, validate, switch an alias; keep the previous version for rollback.',
         'steps': ol('Load beside live.', 'Validate.', 'Switch atomically.'), 'code': snippet('Atomic alias swap in OpenSearch (illustrative)', '''POST _aliases
{"actions": [
  {"remove": {"index": "gold_v1", "alias": "gold"}},
  {"add":    {"index": "gold_v2", "alias": "gold"}}
]}''', 'json'),
         'alternatives': ul('Version field in every query.'), 'tradeoffs': 'Twice the storage during a load.', 'validation': 'No mixed reads in tests.', 'monitoring': 'Data version served.',
         'interview': '"Publish versions, not rows."'},
        {'id': 'sc-cache', 'title': 'The cache that hid a correction', 'industry': 'Retail', 'kind': 'Staleness', 'context': 'Product prices were cached for an hour.', 'architecture': 'API with cache-aside in front of a document store.', 'volume': 'Illustrative.',
         'problem': 'A corrected price took an hour to appear.', 'symptoms': ul('Old values after publishing.'), 'impact': 'Orders at the wrong price.',
         'investigation': ol('Measured stale responses after publishes.'), 'root_cause': 'Long TTL and no invalidation on publish.', 'mitigation': 'Flushed the cache manually.',
         'solution': 'Shorter TTL for prices and key invalidation when a version is published.',
         'steps': ol('Set TTL from accepted staleness.', 'Invalidate on publish.', 'Return as-of in responses.'), 'code': snippet('Invalidate on publish (illustrative)', '''def publish(new_version, changed_keys, cache):
    switch_alias(new_version)
    for key in changed_keys:
        cache.delete(key)''', 'python'),
         'alternatives': ul('Version in cache keys.'), 'tradeoffs': 'Lower hit rate.', 'validation': 'Stale share after publish.', 'monitoring': 'Hit rate and stale rate.',
         'interview': '"A TTL is a promise about staleness; make it on purpose."'},
    ],
    'questions': [
        Q(1, 'E', 'pattern', 'Conceptual', 'What should decide the serving store?', 'Reads.', 'The access patterns: which queries, how often, with what latency and freshness.', 'Store follows read.', 'One store for all.', 'Choosing by familiarity.', 'Queries first.'),
        Q(2, 'E', 'kv', 'Multiple choice', 'Which store suits very high rates of lookups by a single key?', 'Simplest path.', 'A key-value store.', 'One lookup per request.', 'Document store by id.', 'Columnar scans for lookups.', 'Key-value for key lookups.', '#concepts',
          options=['Key-value store', 'Columnar analytical store', 'Object storage files', 'Data warehouse'], answer=0),
        Q(3, 'E', 'index', 'Conceptual', 'What does a secondary index do in the lab?', 'Email lookups.', 'Turns a 10,000-document scan into a 1-document lookup for queries by email.', 'Indexes change access paths.', 'Separate lookup table.', 'Indexing every field.', 'Scan to lookup.', '#lab'),
        Q(4, 'E', 'lake', 'Conceptual', 'Why is a lakehouse table rarely behind a low-latency API?', 'Built for scans.', 'Queries read files from object storage with latency often in seconds and cost per query; APIs need milliseconds at high rates.', 'Different purpose.', 'Cache in front.', 'Serving apps from gold tables.', 'Scans, not lookups.'),
        Q(5, 'I', 'publish', 'Scenario', 'How do you publish a new day without mixed reads?', 'Versions.', 'Load a new collection beside the live one, validate it, then switch an alias atomically; keep the old version for rollback.', 'Readers see one version.', 'Version field in queries.', 'In-place upserts.', 'Load, validate, switch.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write cache_get(cache, key, now, ttl, load) implementing cache-aside, where cache maps key to (value, stored_at).', 'Check age.', 'def cache_get(cache, key, now, ttl, load):\n    hit = cache.get(key)\n    if hit and now - hit[1] < ttl:\n        return hit[0]\n    value = load(key)\n    cache[key] = (value, now)\n    return value', 'The lab\'s cache.', 'Read-through caches.', 'No TTL.', 'Hit, else load and store.', '#lab',
          output='A second call within the TTL returns the cached value without calling load.'),
        Q(7, 'I', 'ttl', 'Scenario', 'What happens as the cache lifetime grows?', 'Two effects.', 'Hit rate rises and so does staleness: in the lab 10 s gives 20.5% hits and 0.3% stale; 3,600 s gives 68.7% and 50.4%.', 'Choose on purpose.', 'Invalidate on publish.', 'Long TTLs on changing data.', 'Hits and staleness together.', '#lab'),
        Q(8, 'I', 'sql', 'SQL', 'Table api_log(endpoint, latency_ms). Give p99 latency per endpoint.', 'Percentile function.', 'SELECT endpoint,\n       PERCENTILE_CONT(0.99) WITHIN GROUP (ORDER BY latency_ms) AS p99_ms\nFROM api_log\nGROUP BY endpoint;', 'Serving objectives use percentiles.', 'Approximate percentiles in large tables.', 'Reporting averages.', 'p99 per endpoint.', '#concepts',
          output='One row per endpoint with its 99th-percentile latency.'),
        Q(9, 'A', 'analytical', 'Architecture design', 'When would you use an analytical database such as ClickHouse, Druid or Pinot for serving?', 'Aggregates at scale.', 'When an application shows aggregates over many rows to many concurrent users with sub-second targets, such as embedded dashboards.', 'Right engine for the read.', 'Pre-aggregated tables in a document store.', 'Using a key-value store for aggregates.', 'Many rows, many users, fast.', '#concepts'),
        Q(10, 'A', 'shape', 'Architecture design', 'Why precompute serving documents per screen?', 'Avoid joins.', 'Request-time joins across stores add latency and failure points; one document with what the screen needs is one lookup.', 'Shape for the read.', 'API composition.', 'Normalised serving data.', 'One read per screen.', '#concepts'),
        Q(11, 'A', 'contract', 'Scenario', 'What belongs in a data API contract?', 'Product thinking.', 'Fields, types and meaning; versioning; pagination; rate limits; error codes; freshness and the data version in each response.', 'Clients depend on it.', 'Schema registry for APIs.', 'Undocumented endpoints.', 'Contract, limits, freshness.', '#concepts'),
        Q(12, 'A', 'validate', 'Scenario', 'What should you validate before switching the alias?', 'Before readers see it.', 'Row counts against gold, totals, null and range checks on key fields, and a sample of known records.', 'Fail safe.', 'Shadow reads.', 'Switching without checks.', 'Counts, totals, samples.', '#lab'),
        Q(13, 'X', 'reverse', 'Open-ended', 'How is reverse ETL a serving problem?', 'Consumers.', 'Pushing gold data into operational tools serves consumers with their own contracts, limits and failure modes; it needs idempotent writes, monitoring and ownership.', 'Same principles.', 'APIs the tools call.', 'Treating it as a one-off export.', 'Another consumer.', '#concepts'),
        Q(14, 'X', 'cost', 'Open-ended', 'How do you compare serving options on cost?', 'Per request.', 'Cost per thousand requests at the expected rate and latency, including store, cache and load jobs, using dated prices.', 'Serving scales with requests.', 'Load tests.', 'Comparing by storage only.', 'Cost per request.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design the serving layer for the 10 TB-a-day platform\'s customer app and dashboards.', 'By pattern.', 'Document store for customer screens loaded by alias swap; key-value cache with TTL from accepted staleness and invalidation on publish; analytical database for embedded dashboards; API with contract, versions, limits and as-of; monitoring per endpoint.', 'Pattern-driven design.', 'Single warehouse for all.', 'Serving from the lake.', 'Pattern, store, publish, cache, API.', '#lab'),
    ],
    'mistakes': [
        M('Serving apps from the lakehouse', 'Data is already there.', 'Slow, costly pages.', 'Load a serving store.', 'Internal, low-rate tools.'),
        M('In-place upserts to live data', 'Simple.', 'Mixed versions.', 'Alias swap.', 'Single-row updates.'),
        M('Missing secondary indexes', 'Lookups by id worked in tests.', 'Scans under load.', 'Index fields used in queries.', 'Rare queries.'),
        M('TTL without a staleness target', 'Default values.', 'Old data after corrections.', 'Set TTL from accepted staleness; invalidate.', 'Static data.')],
    'decision': {'intro': 'Which store for which read?', 'rows': [
        ('Lookup by one key, very high rate', 'Key-value store (Redis)', 'Fastest path.'),
        ('Lookup by several fields, nested records', 'Document store with indexes (MongoDB)', 'Flexible lookups.'),
        ('Aggregates over many rows, many users', 'Analytical database', 'Fast scans at concurrency.'),
        ('Text or fuzzy search', 'Search engine', 'Inverted indexes.'),
        ('Analysts exploring', 'Warehouse or lakehouse SQL', 'Flexibility over latency.')]},
    'assessment': {
        'quiz': [
            Z('Scan', 'Rows touched by a columnar scan to find one customer by id?', ['10,000', '1', '2,500', '3'], 'No index.'),
            Z('Idx', 'Rows touched by email with an index?', ['1', '10,000', '5', '2,500'], 'Lookup.'),
            Z('Mixed', 'Reads mixed during in-place upserts?', ['20 of 20', '0 of 20', '10 of 20', '1 of 20'], 'Ends updated at different times.'),
            Z('Fail', 'Alias after failed validation?', ['gold_v1', 'gold_v2', 'None', 'Both'], 'Stays on the old version.'),
            Z('TTL', 'Hit rate at TTL 300 s?', ['54.9%', '20.5%', '68.7%', '12.8%'], 'From the lab.'),
            Z('Stale', 'Stale responses at TTL 3,600 s?', ['50.4%', '12.8%', '0.3%', '0%'], 'Long lifetime.')],
        'assignment': '<p>For one application screen or dashboard you know, list its queries with rates, latency and freshness; choose a store and document or table shape; describe the publish method with validation; set a cache lifetime with the lab adapted to your traffic; and write the API contract.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: queries and store 3, publish 3, cache and API 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Choose stores from access patterns.', 'Index what you query by.', 'Do not serve apps from the lakehouse.', 'Publish versions by alias swap.', 'TTL trades hits for staleness.', 'APIs need contracts and as-of.'],
        'terms': [('Serving layer', 'Stores and APIs that applications read.'), ('Secondary index', 'Lookup structure on a non-key field.'), ('Alias swap', 'Switching readers to a new version in one step.'), ('Cache-aside', 'API reads cache, loads on miss.'), ('TTL', 'How long a cached value is used.')],
        'configs': [('EXPIRE / SET ... EX', 'Redis', 'Key lifetime'), ('createIndex', 'MongoDB', 'Secondary indexes'), ('_aliases', 'OpenSearch', 'Atomic alias swap')],
        'practices': ['Return data version and as-of in responses.', 'Validate before switching.', 'Measure key skew before sizing caches.'],
        'talking': ['Store choice follows the read.', 'Publish versions, not rows.', 'A TTL is a promise about staleness.']},
    'references': [
        {'title': 'Redis: EXPIRE', 'url': 'https://redis.io/docs/latest/commands/expire/', 'version': 'latest', 'note': 'Key lifetimes.'},
        {'title': 'MongoDB: indexes', 'url': 'https://www.mongodb.com/docs/manual/indexes/', 'version': 'current', 'note': 'Secondary indexes and query plans.'},
        {'title': 'OpenSearch: index aliases', 'url': 'https://opensearch.org/docs/latest/im-plugin/index-alias/', 'version': 'latest', 'note': 'Atomic alias actions.'},
        {'title': 'ClickHouse documentation', 'url': 'https://clickhouse.com/docs', 'version': 'current', 'note': 'Columnar analytical database.'},
        {'title': 'Apache Pinot: concepts', 'url': 'https://docs.pinot.apache.org/basics/concepts', 'version': 'current', 'note': 'Real-time analytical serving.'},
        {'title': 'AWS caching best practices', 'url': 'https://aws.amazon.com/caching/best-practices/', 'version': 'current', 'note': 'Cache-aside and TTL strategies.'}],
}
