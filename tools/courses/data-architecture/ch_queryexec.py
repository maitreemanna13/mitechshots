"""Chapter: Distributed query execution (Module 9).

Original explanations, examples and diagrams. Tested code: tools/course_code/queryexec. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'distributed-query-execution',
    'title': 'Distributed Query Execution: Joins, Shuffles and Skew',
    'description': 'How engines such as Spark and Trino run SQL across many workers: broadcast and shuffle joins, '
                   'partition pruning, skew, salting and caching.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library model). Spark and Trino settings as described in their documentation.',
    'lab_minutes': 40,
    'prerequisites': ['Columnar file formats and replication, partitioning and sharding (this module).'],
    'objectives': [
        'Describe how a distributed engine splits a query into stages, tasks and exchanges.',
        'Choose between broadcast and shuffle joins from table sizes.',
        'Use partition pruning to avoid reading data.',
        'Recognise and fix skew, including salting.',
        'Use result caches safely with table versions.',
    ],
    'why': '<p>A Calder Mutual claims report joined 200,000 claims to three tables on eight workers. One join was fast, one moved far more data than needed, and one task ran for ages while seven sat idle. The SQL was the same shape each time. What differed was how the engine moved rows between machines.</p>'
           '<p>The lab models it. Broadcasting a 50-row region table costs 24,000 bytes in the model, while shuffling the claims to meet it costs about 21 million. For a 100,000-row customer table the answer flips: broadcast 48 million, shuffle about 26 million. A broker policy with 40% of claims makes one task 3.8 times the average; salting brings it to about 1.4. Pruning by month reads 8% of the rows, and a cache keyed by table version gives 8 hits in 10 runs without ever serving stale data.</p>',
    'roles': ['Data Engineer', 'Analytics Engineer', 'Data Architect'],
    'outcomes': ['A way to read query plans.', 'Join strategy choices you can justify.', 'Skew fixes.'],
    'concepts': {
        'simple': ul(
            '<strong>Task</strong>: one worker processing one slice of data.',
            '<strong>Stage</strong>: tasks that can run without moving data between workers.',
            '<strong>Shuffle (exchange)</strong>: sending rows across the network so rows with the same key meet.',
            '<strong>Broadcast join</strong>: copy a small table to every worker; the large table stays put.',
            '<strong>Skew</strong>: some keys have far more rows than others, so some tasks do most of the work.'),
        'intermediate': '''
<p><strong>Plans have stages.</strong> A distributed engine reads files in parallel tasks, filters and projects locally, and inserts an exchange wherever rows must be grouped by a key: joins, GROUP BY and ORDER BY. Each exchange writes, sends and reads data, so plans are judged largely by how much they shuffle. Read plans with <code>EXPLAIN</code> and look for exchange or shuffle operators.</p>
<p><strong>Broadcast or shuffle.</strong> In the model, broadcasting costs dimension size × workers; a shuffle join moves most rows of both sides. A 50-row table is cheap to copy everywhere (24,000 bytes). A 20,000-row policy table still favours broadcast (9.6 million against 22 million). A 100,000-row customer table does not (48 million against 26 million). Engines decide with size estimates and thresholds, and you can override with hints.</p>
<p><strong>Do not read what you can skip.</strong> Partition pruning drops whole partitions by path when the filter matches the partition column: March is 8% of the rows in the lab. File statistics and Bloom filters (earlier chapters) skip more inside partitions. Filters on expressions of the partition column (for example a function on the date) may prevent pruning.</p>''',
        'advanced': '''
<p><strong>Skew.</strong> Hash partitioning sends all rows of one key to one task. When a broker policy holds 40% of claims, the task holding it gets 94,660 rows against an average of about 25,000, and the whole stage waits for it. Symptoms: one long task in the stage timeline, spills to disk, and out-of-memory errors on one executor.</p>
<p><strong>Fixes.</strong> (1) Broadcast the other side if it is small, which avoids partitioning the skewed side at all. (2) Salting: add a random or round-robin salt 0..N-1 to the skewed side\'s key and copy the other side N times, so a hot key spreads over N tasks. In the lab salt 8 cuts the largest task from 3.8× to about 1.4× the average, at the cost of more bytes (29.4 million against 22 million) for the copies. (3) Adaptive execution: Spark\'s adaptive query execution can split skewed partitions at run time. (4) Handle the hot key separately and union the results.</p>
<p><strong>Caches.</strong> Result caches return a stored answer for a repeated query. They are safe only when keyed by the data version: in the lab a new load creates version 2, and the next run recomputes. Caches that expire by time alone can serve stale results; lakehouse table versions and warehouse metadata make version keys possible.</p>''',
        'architect': '''
<p><strong>Design tables for the engine.</strong> Partition fact tables on the common coarse filter (date), cluster on join and filter keys, keep dimensions narrow so they can be broadcast, and keep statistics fresh so the optimiser estimates sizes well. Bucketing (pre-partitioning both tables by the join key into the same number of buckets) can remove the shuffle for repeated large-to-large joins, at the cost of rigid layout.</p>
<p><strong>Engine differences.</strong> Spark runs batch jobs with stages and writes shuffle files; it adapts plans at run time. Trino and similar MPP engines stream data between stages in memory for interactive queries, and choose join distribution by cost or session setting. Cloud warehouses do the same internally and expose plans and query profiles. The concepts carry across.</p>
<p><strong>Operate by evidence.</strong> For a slow query: look at the plan (joins and exchanges), the bytes read against bytes needed, the task duration spread in each stage (skew), and spills. Fix the largest cost first and measure again. Avoid tuning many settings at once.</p>''',
    },
    'diagrams': [
        {'id': 'joins', 'title': 'Broadcast join and shuffle join',
         'caption': 'From the lab, 8 workers, model bytes. Broadcast wins for small dimensions; shuffle wins when the dimension is large.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="qj-t qj-d" class="dg">
<title id="qj-t">Broadcast and shuffle joins</title>
<desc id="qj-d">Broadcast: the small table is copied to all workers, and claims stay in place. Shuffle: both tables are repartitioned by key so matching rows meet. Model bytes: regions broadcast 24 thousand against shuffle 21 million; policies 9.6 million against 22 million; customers 48 million against 26 million.</desc>
<rect class="dg-acc" x="10" y="20" width="130" height="30" rx="4"/>
<rect class="dg-box" x="10" y="80" width="60" height="40" rx="4"/><rect class="dg-box" x="80" y="80" width="60" height="40" rx="4"/><rect class="dg-box" x="150" y="80" width="60" height="40" rx="4"/><rect class="dg-box" x="220" y="80" width="60" height="40" rx="4"/>
<g class="dg-line"><line x1="75" y1="50" x2="40" y2="80"/><line x1="75" y1="50" x2="110" y2="80"/><line x1="75" y1="50" x2="180" y2="80"/><line x1="75" y1="50" x2="250" y2="80"/></g>
<g class="dg-txt"><text x="22" y="40">small table</text><text x="10" y="145">broadcast: copy small side</text></g>
<g class="dg-mut"><text x="18" y="104">claims</text><text x="88" y="104">claims</text><text x="158" y="104">claims</text><text x="228" y="104">claims</text></g>
<rect class="dg-box" x="340" y="20" width="60" height="30" rx="4"/><rect class="dg-box" x="410" y="20" width="60" height="30" rx="4"/><rect class="dg-box" x="480" y="20" width="60" height="30" rx="4"/><rect class="dg-box" x="550" y="20" width="60" height="30" rx="4"/>
<rect class="dg-warn" x="340" y="90" width="60" height="30" rx="4"/><rect class="dg-warn" x="410" y="90" width="60" height="30" rx="4"/><rect class="dg-warn" x="480" y="90" width="60" height="30" rx="4"/><rect class="dg-warn" x="550" y="90" width="60" height="30" rx="4"/>
<g class="dg-line"><line x1="370" y1="50" x2="440" y2="90"/><line x1="440" y1="50" x2="370" y2="90"/><line x1="510" y1="50" x2="580" y2="90"/><line x1="580" y1="50" x2="510" y2="90"/><line x1="440" y1="50" x2="580" y2="90"/></g>
<g class="dg-txt"><text x="340" y="145">shuffle: both sides move by key</text></g>
<g class="dg-mut"><text x="348" y="110">keys A</text><text x="418" y="110">keys B</text><text x="488" y="110">keys C</text><text x="558" y="110">keys D</text>
<text x="10" y="175">regions 50 rows: broadcast 24,000, shuffle 21 million</text><text x="10" y="195">policies 20,000 rows: broadcast 9.6 million, shuffle 22 million</text><text x="10" y="215">customers 100,000 rows: broadcast 48 million, shuffle 26 million</text></g></svg>'''},
        {'id': 'skew', 'title': 'Skew and salting',
         'caption': 'From the lab. A hot key makes one task 3.8 times the average; salting spreads it.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="qs-t qs-d" class="dg">
<title id="qs-t">Rows per task with and without salting</title>
<desc id="qs-d">Without salt, eight tasks; one has 94,660 rows and the others about 15 thousand each, 3.8 times the average. With salt 8, the largest task has 35,388 rows, 1.4 times the average, at the cost of more bytes moved.</desc>
<g class="dg-txt"><text x="10" y="20">no salt: largest task 3.8× average</text><text x="340" y="20">salt 8: largest 1.4× average</text></g>
<rect class="dg-box" x="20" y="150" width="26" height="24"/><rect class="dg-box" x="52" y="150" width="26" height="24"/><rect class="dg-warn" x="84" y="34" width="26" height="140"/><rect class="dg-box" x="116" y="150" width="26" height="24"/><rect class="dg-box" x="148" y="150" width="26" height="24"/><rect class="dg-box" x="180" y="150" width="26" height="24"/><rect class="dg-box" x="212" y="150" width="26" height="24"/><rect class="dg-box" x="244" y="150" width="26" height="24"/>
<rect class="dg-acc" x="350" y="122" width="26" height="52"/><rect class="dg-acc" x="382" y="140" width="26" height="34"/><rect class="dg-acc" x="414" y="128" width="26" height="46"/><rect class="dg-acc" x="446" y="134" width="26" height="40"/><rect class="dg-acc" x="478" y="148" width="26" height="26"/><rect class="dg-acc" x="510" y="136" width="26" height="38"/><rect class="dg-acc" x="542" y="144" width="26" height="30"/><rect class="dg-acc" x="574" y="130" width="26" height="44"/>
<g class="dg-mut"><text x="118" y="60">94,660 rows</text><text x="20" y="194">8 tasks, one hot key</text><text x="350" y="194">bytes 22.0 million to 29.4 million</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Compare join strategies, pruning, skew handling and result caching in a modelled cluster.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Bytes come from fixed model row sizes (120 bytes per claim, 60 per dimension row), so compare them with each other, not with real clusters.</p>',
        'steps': [
            '<strong>Read</strong> <code>engine.py</code>. Write down the formula for broadcast bytes and roughly for shuffle bytes.',
            '<strong>Run</strong> <code>python queryexec_lab.py</code>. At what dimension size does shuffle start to win with 8 workers?',
            '<strong>Change</strong> the worker count to 32. Does the break-even point move? Why?',
            '<strong>Try</strong> salts of 2, 4 and 16 on the skewed join. Plot largest task against bytes.',
            '<strong>Handle the hot key separately</strong>: broadcast-join only policy 0, shuffle-join the rest, and union.',
            '<strong>Break the cache</strong>: key it by query text only and show it returning a stale count after a load.',
        ],
        'code': [
            tested('engine.py: joins, salting and cache', 'queryexec/engine.py'),
            tested('queryexec_lab.py', 'queryexec/queryexec_lab.py', 'queryexec/queryexec_lab'),
            tested('test_queryexec.py', 'queryexec/test_queryexec.py'),
            snippet('Join hints and skew settings in Spark SQL (untested here)', '''-- ask for a broadcast of the small side
SELECT /*+ BROADCAST(r) */ c.claim_id, r.region_name
FROM claims c JOIN regions r ON c.region_id = r.region_id;

-- adaptive execution can split skewed partitions at run time
SET spark.sql.adaptive.enabled = true;
SET spark.sql.adaptive.skewJoin.enabled = true;''', 'sql', 'untested'),
        ],
        'verify': ul('Regions: broadcast 24,000 bytes; customers: shuffle cheaper than broadcast.', 'March pruning scans 8% of rows.', 'Skew: largest task about 3.8× average, about 1.4× with salt 8; cache 8 hits and 2 misses.'),
        'extend': ul('Add a two-stage aggregation (partial counts per worker, then merge) and count bytes.', 'Add bucketing: pre-partition both tables and show the shuffle disappear.'),
    },
    'scenarios': [
        {'id': 'sc-broker', 'title': 'The broker who stalled the nightly job', 'industry': 'Insurance', 'kind': 'Skew', 'context': 'A nightly Spark job joined claims to policy details.', 'architecture': 'Spark on a lakehouse.', 'volume': 'Illustrative.',
         'problem': 'The job ran hours longer after a large broker joined.', 'symptoms': ul('One task far longer than others.', 'Spills on one executor.'), 'impact': 'Late morning reports.',
         'investigation': ol('Read the stage timeline.', 'Counted rows per policy id.'), 'root_cause': 'One policy id held a large share of claims.', 'mitigation': 'More memory for the night.',
         'solution': 'Adaptive skew handling enabled, and the policy table broadcast once it was confirmed small enough.',
         'steps': ol('Find hot keys.', 'Enable skew handling.', 'Broadcast where possible.'), 'code': snippet('Find hot keys', '''SELECT policy_id, count(*) AS n,
       count(*) * 1.0 / sum(count(*)) OVER () AS share
FROM claims
GROUP BY policy_id
ORDER BY n DESC
LIMIT 10;'''),
         'alternatives': ul('Salting.', 'Hot key handled separately.'), 'tradeoffs': 'Extra copies with salting.', 'validation': 'Task duration spread.', 'monitoring': 'Largest task against median.',
         'interview': '"Hash partitioning sends every row of a hot key to one task."'},
        {'id': 'sc-broadcast', 'title': 'The broadcast that ran out of memory', 'industry': 'Retail', 'kind': 'Wrong join strategy', 'context': 'A hint forced a broadcast of the customer table.', 'architecture': 'Spark.', 'volume': 'Illustrative.',
         'problem': 'Jobs failed after the customer table grew.', 'symptoms': ul('Driver and executor out-of-memory errors.'), 'impact': 'Failed loads.',
         'investigation': ol('Found the hard-coded hint.'), 'root_cause': 'A hint chosen when the table was small.', 'mitigation': 'Removed the hint.',
         'solution': 'Hints removed; statistics kept fresh so the optimiser chooses; a test fails if a broadcast side exceeds a limit.',
         'steps': ol('Remove hints.', 'Refresh statistics.', 'Guard in tests.'), 'code': snippet('Refresh statistics (Spark SQL)', '''ANALYZE TABLE customers COMPUTE STATISTICS;''', 'sql', 'untested'),
         'alternatives': ul('Shuffle join with bucketing.'), 'tradeoffs': 'Optimiser may choose differently over time.', 'validation': 'Plan check in CI.', 'monitoring': 'Broadcast sizes.',
         'interview': '"Hints freeze yesterday\'s table sizes."'},
        {'id': 'sc-prune', 'title': 'The filter that stopped pruning', 'industry': 'Insurance', 'kind': 'Partition pruning', 'context': 'A dashboard filtered on a formatted date string.', 'architecture': 'Trino over month-partitioned Parquet.', 'volume': 'Illustrative.',
         'problem': 'Queries scanned every partition.', 'symptoms': ul('Bytes read equal to the table size.'), 'impact': 'Slow dashboards and high scan costs.',
         'investigation': ol('EXPLAIN showed no partition filter.'), 'root_cause': 'A function on the partition column hid it from pruning.', 'mitigation': 'Rewrote the filter.',
         'solution': 'Filters compare the partition column directly; a lint rule flags functions on partition columns.',
         'steps': ol('Rewrite filters.', 'Add a lint rule.', 'Monitor bytes read.'), 'code': snippet('Prunable filter', '''-- hides the partition column:
-- WHERE format_datetime(claim_date, 'yyyy-MM') = '2026-03'
-- prunable:
WHERE claim_date >= DATE '2026-03-01' AND claim_date < DATE '2026-04-01\''''),
         'alternatives': ul('A generated month column.'), 'tradeoffs': 'None worth mentioning.', 'validation': 'EXPLAIN shows the partition filter.', 'monitoring': 'Bytes read per query.',
         'interview': '"Compare the partition column itself."'},
    ],
    'questions': [
        Q(1, 'E', 'shuffle', 'Conceptual', 'What is a shuffle?', 'Moving rows.', 'Sending rows between workers so that rows with the same key end up on the same worker, needed for joins, GROUP BY and ORDER BY.', 'Often the most expensive step.', 'Broadcast for small sides.', 'Ignoring shuffles in plans.', 'Rows move so keys meet.'),
        Q(2, 'E', 'broadcast', 'Multiple choice', 'When is a broadcast join a good choice?', 'Small side.', 'When one side is small enough to copy to every worker cheaply.', 'Avoids moving the large side.', 'Shuffle join.', 'Broadcasting large tables.', 'Copy the small side.', '#lab',
          options=['When one side is small', 'When both sides are huge', 'When the key is skewed on both sides', 'Never'], answer=0),
        Q(3, 'E', 'prune', 'Conceptual', 'What is partition pruning?', 'Skip partitions.', 'Skipping whole partitions whose values cannot match the filter, before reading any data.', 'Read less.', 'Statistics and Bloom filters.', 'Wrapping the partition column in functions.', 'Filter on the partition column.'),
        Q(4, 'E', 'skew', 'Conceptual', 'What is data skew in a distributed join?', 'Uneven keys.', 'Some keys have many more rows, so the tasks holding them do much more work and the stage waits for them.', 'One slow task delays all.', 'Salting, broadcast, adaptive execution.', 'Adding more workers to fix it.', 'Hot keys, slow tasks.'),
        Q(5, 'I', 'sql', 'SQL', 'Table claims(claim_id, policy_id). Return policy ids holding more than 10% of all claims.', 'Window share.', 'SELECT policy_id, COUNT(*) AS n\nFROM claims\nGROUP BY policy_id\nHAVING COUNT(*) > 0.1 * (SELECT COUNT(*) FROM claims)\nORDER BY n DESC;', 'Finds skew candidates.', 'A window over grouped counts.', 'Checking only the top key.', 'Share of total.', '#lab',
          output='With 10 claims, 4 on policy 7 and one each on 6 others: policy 7 with 4.'),
        Q(6, 'I', 'coding', 'Coding', 'Write choose_join(small_bytes, large_bytes, workers) using the lab model: broadcast if small_bytes × workers is less than small_bytes + large_bytes, otherwise shuffle.', 'Compare.', "def choose_join(small_bytes, large_bytes, workers):\n    if small_bytes * workers < small_bytes + large_bytes:\n        return 'broadcast'\n    return 'shuffle'", 'A rough cost model.', 'Engine thresholds and statistics.', 'Ignoring worker count.', 'Copy cost versus move cost.', '#lab',
          output="Regions (3,000 bytes) against claims (24,000,000) on 8 workers gives broadcast; customers (6,000,000) gives shuffle."),
        Q(7, 'I', 'explain', 'Debugging', 'A query is slow. What do you look for in its plan and run statistics?', 'Evidence.', 'Join types and exchanges in the plan; bytes read against bytes needed (pruning); task duration spread per stage (skew); spills to disk; row estimates far from actual counts.', 'Find the largest cost.', 'Query profile tools.', 'Changing settings blindly.', 'Plan, bytes, spread, spills.', '#concepts'),
        Q(8, 'I', 'salt', 'Conceptual', 'How does salting fix a skewed join, and what does it cost?', 'Spread the key.', 'Add a salt 0..N-1 to the skewed side\'s key and copy the other side N times, so a hot key spreads over N tasks. The cost is N copies of the other side (29.4 against 22.0 million model bytes in the lab).', 'Trade bytes for balance.', 'Adaptive skew handling.', 'Salting both sides randomly.', 'Spread hot keys, copy the other side.', '#lab'),
        Q(9, 'A', 'hint', 'Scenario', 'A broadcast hint now causes out-of-memory errors. What do you change?', 'Sizes change.', 'Remove the hint, refresh statistics so the optimiser chooses, and add a check that fails when a broadcast side exceeds a limit.', 'Hints freeze assumptions.', 'Shuffle with bucketing.', 'Raising memory each time.', 'Let statistics decide.', '#scenarios'),
        Q(10, 'A', 'cache', 'Scenario', 'How do you make a result cache safe for a table that loads hourly?', 'Version key.', 'Key cached results by query and table version (or snapshot id) so a new load misses; do not rely on time expiry alone.', 'No stale answers.', 'Materialised views with refresh.', 'Caching by query text only.', 'Key by data version.', '#lab'),
        Q(11, 'A', 'bucket', 'Architecture design', 'Two large tables are joined on customer_id many times a day. How can you avoid the shuffle?', 'Pre-partition.', 'Bucket (or cluster) both tables by customer_id into the same number of buckets, so matching rows are already together; the engine can join bucket by bucket.', 'Pay the layout cost once.', 'Materialise the joined table.', 'Different bucket counts.', 'Co-locate by key.', '#concepts'),
        Q(12, 'A', 'engines', 'Technology selection', 'Spark or an MPP engine such as Trino for interactive dashboards on a lake?', 'Latency.', 'An MPP engine suits short interactive queries with in-memory exchanges; Spark suits heavy batch transforms. Many platforms use both on the same tables.', 'Different strengths.', 'A cloud warehouse.', 'One engine for all workloads.', 'Interactive MPP, batch Spark.', '#concepts'),
        Q(13, 'X', 'aqe', 'Open-ended', 'What can adaptive query execution change at run time, and why does that help?', 'Real sizes.', 'After a stage finishes, the engine knows actual sizes; it can switch a join to broadcast, merge small partitions, or split skewed ones. Plans made from estimates are corrected with facts.', 'Estimates are often wrong.', 'Fresh statistics.', 'Assuming the first plan is final.', 'Re-plan with real sizes.', '#concepts'),
        Q(14, 'X', 'twostage', 'Open-ended', 'Why do engines aggregate in two stages?', 'Partial results.', 'Each worker computes partial aggregates (counts, sums) before the shuffle, so only one row per key per worker moves; the second stage merges them. It cuts shuffle bytes greatly for low-cardinality groups.', 'Less data moved.', 'Single-stage for distinct counts.', 'Thinking every row must move.', 'Combine before moving.', '#lab'),
        Q(15, 'X', 'design', 'Architecture design', 'Design the table layout and query practices for 30 dashboards over a 3-billion-row claims table joined to policies and customers.', 'Layout and rules.', 'Partition by month; cluster by policy; keep dimensions narrow and broadcastable; bucket claims and customers if they join often; fresh statistics; result caching keyed by table version; adaptive execution on; monitor bytes read and task spread per dashboard.', 'Engine-friendly design.', 'Pre-aggregated marts.', 'Tuning only the engine.', 'Design data for the engine.', '#concepts'),
    ],
    'mistakes': [
        M('Hard-coded broadcast hints', 'Worked once.', 'Out-of-memory as tables grow.', 'Statistics and adaptive execution.', 'Tables with fixed size.'),
        M('Functions on partition columns', 'Convenient filters.', 'No pruning.', 'Compare the column directly.', 'None.'),
        M('Fixing skew with more workers', 'More is faster.', 'The hot task stays slow.', 'Broadcast, salt or split the hot key.', 'None.'),
        M('Caches without version keys', 'Simple.', 'Stale results.', 'Key by table version.', 'Static data.')],
    'decision': {'intro': 'Which technique for which problem?', 'rows': [
        ('Small dimension', 'Broadcast join', 'Large side stays put.'),
        ('Two large tables', 'Shuffle join or bucketing', 'Keys meet.'),
        ('Hot keys', 'Adaptive skew handling or salting', 'Spread the work.'),
        ('Date filters', 'Partition pruning', 'Read less.'),
        ('Repeated dashboards', 'Version-keyed result cache', 'No stale answers.')]},
    'assessment': {
        'quiz': [
            Z('Reg', 'Model bytes to broadcast the 50-row region table to 8 workers?', ['24,000', '21 million', '9.6 million', '48 million'], '50 × 60 × 8.'),
            Z('Cust', 'For the 100,000-row customer table, which was cheaper in the model?', ['Shuffle', 'Broadcast', 'Equal', 'Neither'], '26 million against 48 million.'),
            Z('Prune', 'Share of rows scanned for March with month partitions?', ['8%', '25%', '50%', '100%'], 'One month of twelve.'),
            Z('Skew', 'Largest task against average without salt?', ['About 3.8×', 'About 1.4×', 'About 1×', 'About 8×'], 'One hot key.'),
            Z('SaltCost', 'What did salting cost?', ['More bytes moved', 'Wrong results', 'Fewer tasks', 'Lost rows'], 'Copies of the other side.'),
            Z('Cache', 'Cache hits in 10 runs with one load in the middle?', ['8', '10', '9', '5'], 'Two misses.')],
        'assignment': '<p>Pick a slow query you know. Capture its plan and run statistics, identify the largest cost (shuffle, missing pruning, skew or spills), apply one fix, and show before-and-after evidence. If you have no cluster, reproduce the shape in the lab model.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: diagnosis 4, fix 3, evidence 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Exchanges are the expensive steps.', 'Broadcast small sides; shuffle when both are large.', 'Prune by filtering the partition column directly.', 'Skew: broadcast, salt, adapt or split.', 'Cache by data version.'],
        'terms': [('Stage', 'Tasks without data movement between them.'), ('Exchange', 'A shuffle between stages.'), ('Broadcast join', 'Small side copied to all workers.'), ('Salting', 'Spreading a hot key with an added suffix.'), ('Bucketing', 'Pre-partitioning tables by a key.')],
        'configs': [('spark.sql.autoBroadcastJoinThreshold', 'Spark', 'Size limit for automatic broadcast'), ('spark.sql.adaptive.skewJoin.enabled', 'Spark', 'Split skewed partitions'), ('join_distribution_type', 'Trino session property', 'Broadcast, partitioned or automatic')],
        'practices': ['Read plans before tuning.', 'Keep statistics fresh.', 'Watch task duration spread.'],
        'talking': ['Hash partitioning sends every row of a hot key to one task.', 'Hints freeze yesterday\'s table sizes.', 'Compare the partition column itself.']},
    'references': [
        {'title': 'Apache Spark: performance tuning', 'url': 'https://spark.apache.org/docs/latest/sql-performance-tuning.html', 'version': 'latest', 'note': 'Join strategies, adaptive query execution and skew.'},
        {'title': 'Apache Spark: hints', 'url': 'https://spark.apache.org/docs/latest/sql-ref-syntax-qry-select-hints.html', 'version': 'latest', 'note': 'Join and partitioning hints.'},
        {'title': 'Trino: cost-based optimizations', 'url': 'https://trino.io/docs/current/optimizer/cost-based-optimizations.html', 'version': 'current', 'note': 'Join distribution and reordering.'},
        {'title': 'DuckDB: EXPLAIN ANALYZE', 'url': 'https://duckdb.org/docs/stable/guides/meta/explain_analyze', 'version': 'stable', 'note': 'Reading a profiled plan locally.'},
        {'title': 'PostgreSQL: using EXPLAIN', 'url': 'https://www.postgresql.org/docs/current/using-explain.html', 'version': 'current', 'note': 'Plan reading basics.'}],
}
