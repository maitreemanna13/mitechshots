"""Chapter: Reading execution plans and tuning queries (Module 1, Advanced SQL and Enterprise Data Modelling).

Written from the PostgreSQL, SQLite and Apache Spark documentation. Plan node names are quoted from each engine's
documentation or from the lab's own output; no performance figures are claimed beyond the lab's deterministic work
measure. Lab code: tools/course_code/sql_plans, run by tools/test_course_code.py with Python's built-in SQLite.
"""

CHAPTER = {
    'slug': 'execution-plans-query-tuning',
    'title': 'Reading Execution Plans and Tuning Queries',
    'description': 'Read query plans in SQLite, PostgreSQL and Spark, find why a query is slow, and fix it with '
                   'evidence: sargable filters, indexes, rewrites and statistics.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'SQLite 3.40 (lab, bundled with Python 3.10), PostgreSQL 17 EXPLAIN, Apache Spark 3.5 explain(). '
                'Plan wording differs between versions; the concepts do not.',
    'lab_minutes': 60,
    'prerequisites': [
        'Comfortable writing joins, aggregates and subqueries.',
        'Knowing what an index is, in general terms.',
        'Helpful: the chapters on analytical SQL and on joins in this module.',
    ],
    'objectives': [
        'Read a query plan as a tree: access paths, join methods, aggregation and sorting, and the order rows flow.',
        'Tell estimated from actual row counts, and recognise a misestimate as the root of a bad plan.',
        'Recognise the common causes of slow queries: full scans of large tables, non-sargable predicates, wrong '
        'composite index order, per-row subqueries, spills and shuffles.',
        'Tune with a method: measure, read the plan, change one thing, measure again, keep the answer identical.',
        'Map the same ideas to a distributed engine\'s plan (Spark exchanges and join strategies).',
    ],
    'why': '<p>"The query is slow" is one of the most common requests a senior data engineer receives, and the '
           'least productive response is to guess: add an index here, a hint there, more compute everywhere. '
           'The execution plan is the database\'s own account of how it will run the query. Reading it turns '
           'tuning from guesswork into diagnosis.</p>'
           '<p>Plans also explain cost. On cloud warehouses you pay for data scanned or compute time, so a query '
           'that reads a whole table to return one customer is not only slow but expensive, every time it runs. '
           'This chapter teaches you to read plans on three engines and to tune with evidence, using a lab where '
           'every claim is measured.</p>',
    'roles': ['Senior Data Engineer', 'Analytics Engineer', 'Database Developer', 'Data Platform Engineer',
              'Data Architect'],
    'outcomes': [
        'Six measured experiments: missing index, non-sargable predicate, composite index order, covering index, '
        'correlated subquery with and without an index, and leading wildcards.',
        'A repeatable tuning method and a checklist of plan warning signs.',
        'A translation table between SQLite, PostgreSQL and Spark plan terms.',
    ],
    'concepts': {
        'simple': '''
<p>SQL says <em>what</em> you want, not <em>how</em> to get it. The database's <strong>optimiser</strong> chooses
how: which table to read first, whether to use an index, which join method to use. The result is an
<strong>execution plan</strong>, and <code>EXPLAIN</code> shows it.</p>
<p>The two most basic choices are how to read a table:</p>
<ul>
<li>A <strong>scan</strong> reads every row. It is right when you need most of the table.</li>
<li>A <strong>search</strong> (an index seek) jumps to the matching rows using an index, like a book's index. It is
right when you need a few rows.</li>
</ul>
<p>An <strong>index</strong> is a sorted copy of one or more columns, with pointers to the rows. It speeds up
reading the rows it can find and slows down writes slightly, because it must be updated.</p>
<p>In the lab, finding one account's transactions in 60,000 rows took 1,801 work units with a scan and 1 with an
index search. The answer was identical.</p>''',
        'intermediate': '''
<p><strong>Reading a plan.</strong> A plan is a tree. Leaves read tables or indexes; inner nodes join, filter,
aggregate and sort; rows flow upwards. Read from the most indented (deepest) node outwards. In SQLite you see
<code>SCAN</code>, <code>SEARCH ... USING INDEX</code>, <code>USING COVERING INDEX</code> and
<code>CORRELATED SCALAR SUBQUERY</code>. In PostgreSQL, <code>EXPLAIN</code> shows nodes such as Seq Scan, Index
Scan, Index Only Scan, Bitmap Heap Scan, Nested Loop, Hash Join, Merge Join, Sort and HashAggregate, each with an
estimated cost and row count.</p>
<p><strong>Sargable predicates.</strong> A filter can use an index only if the indexed column appears bare on one
side of the comparison. <code>substr(txn_date, 1, 7) = '2026-03'</code> hides the column inside a function, so the
whole index must be read; <code>txn_date &gt;= '2026-03-01' AND txn_date &lt; '2026-04-01'</code> lets the engine
seek to a range (2,451 versus 152 work units in the lab). The same applies to arithmetic on the column, implicit
type conversions and <code>LIKE '%suffix'</code>.</p>
<p><strong>Composite indexes.</strong> An index on (a, b) is sorted by a, then by b within each a. It can seek on a
alone, or on a and b together, but not efficiently on b alone. Put equality columns first and the range column
last: (account_id, txn_date) answers "account 77 since June" with one seek.</p>
<p><strong>Covering indexes.</strong> If the index contains every column a query needs, the engine never visits
the table (SQLite: <code>USING COVERING INDEX</code>; PostgreSQL: Index Only Scan, which also depends on the
visibility map).</p>''',
        'advanced': '''
<p><strong>Estimates versus actuals.</strong> The optimiser chooses using <em>estimated</em> row counts from
statistics. <code>EXPLAIN ANALYZE</code> in PostgreSQL runs the query and shows actual rows and loops beside the
estimates (add <code>BUFFERS</code> to see pages read). A node whose actual rows are orders of magnitude away from
the estimate is usually the root cause: the optimiser picked a nested loop for what it thought were 10 rows and got
a million. Fixes: refresh statistics (<code>ANALYZE</code>), extended statistics for correlated columns
(<code>CREATE STATISTICS</code> in PostgreSQL), or rewriting predicates the estimator cannot read. Remember that
EXPLAIN ANALYZE executes the statement: wrap data-changing statements in a transaction you roll back.</p>
<p><strong>Join methods.</strong> Nested loop: for each outer row, look up inner rows; good when the outer side is
small and the inner side is indexed. Hash join: build a hash table on the smaller side, probe with the larger;
good for large equality joins, needs memory. Merge join: both sides sorted on the key; good when they already are.
</p>
<p><strong>Correlated subqueries are not always bad.</strong> Experiment 5 in the lab shows three plans for the
same 53 rows. A correlated subquery with a supporting index did 69 units of work, because it seeks once per outer
row. The same subquery without a usable index did 127,314 units: a full pass per outer row. Aggregating all 2,000
accounts and then joining did 6,372 units, because it computed results nobody asked for. The right shape depends
on selectivity and indexes; the plan and a measurement tell you which.</p>
<p><strong>Memory and spills.</strong> Sorts and hash tables that exceed their memory grant spill to disk
(PostgreSQL shows "external merge" sorts and hash batches greater than 1 in EXPLAIN ANALYZE; <code>work_mem</code>
sets the per-operation limit). Spills appear as I/O, not as wrong answers.</p>''',
        'architect': '''
<p><strong>Distributed plans.</strong> In Spark, <code>df.explain(mode="formatted")</code> or <code>EXPLAIN
FORMATTED</code> shows the physical plan. The node that matters most is <code>Exchange</code>: a shuffle that moves
data across the network between stages. Joins appear as BroadcastHashJoin (one side small enough to copy to every
executor), SortMergeJoin (both sides shuffled and sorted) or ShuffledHashJoin. Adaptive Query Execution (enabled by
default since Spark 3.2) can change the join strategy and partition counts at run time, so the plan you see before
running may be revised; the Spark UI's SQL tab shows the final plan. Cloud warehouses have their own equivalents
(query profiles showing bytes scanned, partitions pruned and spilled bytes).</p>
<p><strong>Tuning is a design activity.</strong> Most expensive queries are expensive because of the model or the
physical layout, not the SQL: a fact table without partition pruning on the date most queries filter by, a
dimension joined through a many-to-many bridge, a report recomputing history daily instead of incrementally. A
query-level fix helps one query; a layout or model fix helps every query (see <em>Indexing, partitioning,
bucketing and materialised views</em>).</p>
<p><strong>Govern performance like correctness.</strong> Keep the plans of critical queries under review, alert on
regressions (bytes scanned, duration, spills) and treat statistics maintenance as part of the pipeline. A plan that
changes after a statistics refresh or an engine upgrade is a release risk; capture "before" plans for the queries
that matter.</p>''',
    },
    'diagrams': [
        {
            'id': 'plan-tree',
            'title': 'A plan is a tree; rows flow upwards',
            'caption': 'The lab\'s "aggregate then join" plan. Read from the deepest node: scan the index, '
                       'materialise the aggregate, scan it, and look up each account by primary key.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="pt-t pt-d" class="dg">
<title id="pt-t">Execution plan tree for aggregate then join</title>
<desc id="pt-d">At the bottom, a scan of txn using covering index ix_acct_date feeds a materialised subquery m. The plan scans m and, for each row, searches account a by its integer primary key. Rows flow from the leaves up to the result.</desc>
<defs><marker id="pt-ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" class="dg-arrow"/></marker></defs>
<rect class="dg-acc" x="230" y="10" width="180" height="36" rx="6"/><text class="dg-txt" x="320" y="33" text-anchor="middle">result: 53 rows</text>
<rect class="dg-box" x="60" y="78" width="220" height="36" rx="6"/><text class="dg-txt" x="170" y="101" text-anchor="middle">SCAN m (materialised)</text>
<rect class="dg-box" x="360" y="78" width="250" height="36" rx="6"/><text class="dg-txt" x="485" y="101" text-anchor="middle">SEARCH a USING PRIMARY KEY</text>
<rect class="dg-box" x="40" y="140" width="260" height="36" rx="6"/><text class="dg-txt" x="170" y="163" text-anchor="middle">MATERIALIZE m: GROUP BY account</text>
<rect class="dg-warn" x="40" y="182" width="260" height="34" rx="6"/><text class="dg-txt" x="170" y="204" text-anchor="middle">SCAN txn USING COVERING INDEX</text>
<g class="dg-line" marker-end="url(#pt-ar)"><line x1="170" y1="78" x2="290" y2="48"/><line x1="485" y1="78" x2="360" y2="48"/>
<line x1="170" y1="140" x2="170" y2="116"/></g>
<text class="dg-mut" x="330" y="160">deepest node runs first;</text>
<text class="dg-mut" x="330" y="178">its 60,000 rows are the cost</text>
<text class="dg-mut" x="330" y="196">of this plan (6,372 work units)</text>
</svg>''',
        },
        {
            'id': 'composite-order',
            'title': 'Composite index order: equality first, range last',
            'caption': 'An index sorted by (account_id, txn_date) keeps each account\'s rows together and in date '
                       'order, so one seek finds "account 77 since June". Sorted by date first, the same rows are '
                       'scattered.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="co-t co-d" class="dg">
<title id="co-t">Composite index column order</title>
<desc id="co-d">Left: index on txn_date then account_id. Rows for account 77 after June are spread across the date range, so the engine seeks on the date and checks every later entry, 1385 work units. Right: index on account_id then txn_date. Account 77's rows are contiguous and date-ordered, so one seek covers them, 1 work unit.</desc>
<text class="dg-txt" x="20" y="22">(txn_date, account_id)</text>
<g class="dg-box"><rect x="20" y="34" width="280" height="22"/><rect x="20" y="58" width="280" height="22"/><rect x="20" y="82" width="280" height="22"/><rect x="20" y="106" width="280" height="22"/><rect x="20" y="130" width="280" height="22"/></g>
<g class="dg-mut"><text x="28" y="50">2026-06-01, 12</text><text x="28" y="74">2026-06-01, 77</text><text x="28" y="98">2026-06-02, 431</text><text x="28" y="122">... every date to December ...</text><text x="28" y="146">2026-11-20, 77</text></g>
<rect class="dg-warn" x="20" y="58" width="280" height="22" fill-opacity="0.6"/><rect class="dg-warn" x="20" y="130" width="280" height="22" fill-opacity="0.6"/>
<text class="dg-txt" x="20" y="180">seek on date, then check all later rows: 1,385</text>
<text class="dg-txt" x="340" y="22">(account_id, txn_date)</text>
<g class="dg-box"><rect x="340" y="34" width="280" height="22"/><rect x="340" y="106" width="280" height="22"/><rect x="340" y="130" width="280" height="22"/></g>
<rect class="dg-acc" x="340" y="58" width="280" height="46"/>
<g class="dg-mut"><text x="348" y="50">76, 2026-12-01</text><text x="348" y="122">78, 2026-01-03</text><text x="348" y="146">78, 2026-02-10</text></g>
<text class="dg-txt" x="348" y="74">77, 2026-06-02</text><text class="dg-txt" x="348" y="96">77, 2026-11-20</text>
<text class="dg-txt" x="340" y="180">one seek, contiguous range: 1</text>
</svg>''',
        },
        {
            'id': 'tuning-loop',
            'title': 'The tuning loop',
            'caption': 'Change one thing at a time, and keep the answer identical. A faster query that returns a '
                       'different result is a new bug.',
            'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="tl-t tl-d" class="dg">
<title id="tl-t">Measure, read the plan, change one thing, verify</title>
<desc id="tl-d">Five steps in a loop: measure the baseline; read the plan and find the most expensive node; form a hypothesis; change one thing; verify the answer is identical and measure again. Repeat until the target is met.</desc>
<defs><marker id="tl-ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" class="dg-arrow"/></marker></defs>
<rect class="dg-box" x="8" y="40" width="110" height="50" rx="6"/><text class="dg-txt" x="63" y="62" text-anchor="middle">Measure</text><text class="dg-mut" x="63" y="80" text-anchor="middle">baseline</text>
<rect class="dg-box" x="136" y="40" width="110" height="50" rx="6"/><text class="dg-txt" x="191" y="62" text-anchor="middle">Read plan</text><text class="dg-mut" x="191" y="80" text-anchor="middle">costliest node</text>
<rect class="dg-box" x="264" y="40" width="110" height="50" rx="6"/><text class="dg-txt" x="319" y="62" text-anchor="middle">Hypothesis</text><text class="dg-mut" x="319" y="80" text-anchor="middle">why that node</text>
<rect class="dg-box" x="392" y="40" width="110" height="50" rx="6"/><text class="dg-txt" x="447" y="62" text-anchor="middle">Change one</text><text class="dg-mut" x="447" y="80" text-anchor="middle">index, rewrite</text>
<rect class="dg-acc" x="520" y="40" width="112" height="50" rx="6"/><text class="dg-txt" x="576" y="62" text-anchor="middle">Verify</text><text class="dg-mut" x="576" y="80" text-anchor="middle">same answer?</text>
<g class="dg-line" marker-end="url(#tl-ar)"><line x1="118" y1="65" x2="134" y2="65"/><line x1="246" y1="65" x2="262" y2="65"/><line x1="374" y1="65" x2="390" y2="65"/><line x1="502" y1="65" x2="518" y2="65"/>
<path d="M576 92 C 576 135, 63 135, 63 92" fill="none"/></g>
<text class="dg-mut" x="320" y="130" text-anchor="middle">repeat until the target is met</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Run six tuning experiments on a 60,000-transaction synthetic bank, read each plan before and after '
                'one change, and measure the difference without relying on timings.',
        'setup': '<p>Python 3.9 or later; nothing to install. The data is generated from a fixed random seed, so '
                 'every run is identical. Work is measured in hundreds of SQLite virtual machine steps (a '
                 'progress handler counts them), which is deterministic on the same data and SQLite version, '
                 'unlike wall-clock time. Plan text is from SQLite 3.40; other versions may word it differently.</p>',
        'steps': [
            '<strong>Run it.</strong> <code>python plan_lab.py</code> prints each experiment\'s plans and work.',
            '<strong>Experiment 1:</strong> a filter on an unindexed column is a <code>SCAN</code>; after the '
            'index, a <code>SEARCH</code>.',
            '<strong>Experiment 2:</strong> <code>substr()</code> on the indexed column forces a scan of the whole '
            'index; the equivalent range seeks.',
            '<strong>Experiment 3:</strong> the index led by the date can seek only on the date; leading with the '
            'equality column seeks on both.',
            '<strong>Experiment 4:</strong> a covering index avoids table lookups.',
            '<strong>Experiment 5:</strong> compare three plans for the same 53 rows. Which is cheapest, and why '
            'does the answer depend on the index?',
            '<strong>Experiment 6:</strong> <code>LIKE \'%fer\'</code> cannot seek; equality can.',
            '<strong>Run the tests.</strong> <code>python -m unittest test_plans.py</code> checks every plan change '
            'and that every rewrite returns the same answer.',
        ],
        'code': [
            {'title': 'plan_lab.py: data, plans and the work measure', 'lang': 'python', 'status': 'tested',
             'file': 'sql_plans/plan_lab.py', 'output': 'sql_plans/plan_lab'},
            {'title': 'test_plans.py: plan shapes and identical answers', 'lang': 'python', 'status': 'tested',
             'file': 'sql_plans/test_plans.py'},
        ],
        'verify': '''<ul>
<li>Experiment 1: 1,801 work units as a scan, 1 after the index.</li>
<li>Experiment 2: 2,451 with the function, 152 with the range.</li>
<li>Experiment 3: 1,385 with (txn_date, account_id); 1 with (account_id, txn_date).</li>
<li>Experiment 5: 69 (correlated, indexed), 127,314 (correlated, not indexed), 6,372 (aggregate then join).</li>
<li>All seven tests pass. One of them rounds floating-point sums before comparing: two plans add the same
values in a different order, and floating-point addition is not exactly associative. Use exact decimal types for
money.</li>
</ul>''',
        'extend': '''<ul>
<li>Run <code>ANALYZE</code> on the connection before experiment 3 without the <code>INDEXED BY</code> hints.
Which index does SQLite choose?</li>
<li>Load the same data into PostgreSQL and run each query with <code>EXPLAIN (ANALYZE, BUFFERS)</code>. Map each
SQLite plan line to its PostgreSQL node.</li>
<li>Add a query that groups by month and orders by total; find the temporary B-tree in the plan and remove it
with an index.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-month-filter',
            'title': 'A month-end report that scans five years of transactions',
            'industry': 'Banking',
            'kind': 'Performance incident',
            'context': 'A bank\'s finance team runs a month-end report on the current month\'s card transactions.',
            'architecture': 'PostgreSQL reporting replica; transactions table with an index on '
                            '<code>txn_ts</code>.',
            'volume': 'Illustrative: several years of transactions, hundreds of millions of rows.',
            'problem': 'The report takes far longer than expected and slows other users of the replica.',
            'symptoms': '<ul><li>EXPLAIN shows a Seq Scan on the transactions table.</li><li>The filter is '
                        '<code>WHERE date_trunc(\'month\', txn_ts) = date_trunc(\'month\', now())</code>.</li></ul>',
            'impact': 'Month-end close delayed; replica contention.',
            'investigation': '<ol><li>EXPLAIN (ANALYZE, BUFFERS): sequential scan reading the whole table, '
                             'filter removing almost every row.</li><li>Note the function on the indexed column.'
                             '</li></ol>',
            'root_cause': 'A non-sargable predicate: the function hides <code>txn_ts</code> from its index.',
            'mitigation': 'Run the report off-peak.',
            'solution': 'Rewrite as a half-open range on the bare column.',
            'steps': '<ol><li>Rewrite the filter.</li><li>Confirm Index Scan or Bitmap Heap Scan in the plan.</li>'
                     '<li>Compare results with the old query for three months.</li><li>Add a review rule: no '
                     'functions on filtered columns.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Sargable month filter (PostgreSQL)',
                     'src': '''-- before: WHERE date_trunc('month', txn_ts) = date_trunc('month', now())
SELECT card_id, SUM(amount)
FROM card_txn
WHERE txn_ts >= date_trunc('month', now())
  AND txn_ts <  date_trunc('month', now()) + interval '1 month'
GROUP BY card_id;'''},
            'alternatives': '<ul><li>An expression index on <code>date_trunc(\'month\', txn_ts)</code>: works, but '
                            'only for that exact expression.</li><li>Partitioning by month, which also enables '
                            'pruning.</li></ul>',
            'tradeoffs': 'The rewrite is free and general; an expression index costs writes and helps one shape.',
            'validation': 'Same results; plan uses the index; buffers read fall.',
            'monitoring': 'Track the report\'s duration and buffers each month-end.',
            'interview': '"The plan showed a full scan because the filter wrapped the indexed column in a function. '
                         'I rewrote it as a half-open range on the bare column, confirmed the index was used and '
                         'that results were identical."',
        },
        {
            'id': 'sc-stale-stats',
            'title': 'A nightly job that suddenly takes hours: a misestimate',
            'industry': 'Insurance',
            'kind': 'Performance regression',
            'context': 'An insurer\'s nightly claims enrichment joins new claims to policies.',
            'architecture': 'PostgreSQL warehouse; a bulk load inserts the day\'s claims into a staging table, '
                            'then the join runs immediately.',
            'volume': 'Illustrative: usually thousands of claims a night; after a storm, hundreds of thousands.',
            'problem': 'After a storm, the job ran for hours instead of minutes.',
            'symptoms': '<ul><li>EXPLAIN ANALYZE: Nested Loop with the staging table estimated at a handful of '
                        'rows, actual rows several orders of magnitude higher.</li></ul>',
            'impact': 'Claims handlers started the day without enriched data.',
            'investigation': '<ol><li>Compare estimated and actual rows node by node: the staging scan is the '
                             'first large misestimate.</li><li>Statistics on the staging table were from the last '
                             'small load.</li></ol>',
            'root_cause': 'Stale statistics: the table was queried right after a bulk load, before automatic '
                          'statistics collection ran, so the optimiser chose a nested loop for a large input.',
            'mitigation': 'Run ANALYZE on the staging table and re-run the job.',
            'solution': 'Make ANALYZE part of the pipeline after every bulk load, before dependent queries.',
            'steps': '<ol><li>Add ANALYZE after the load step.</li><li>Capture the plan of the join in the job '
                     'log.</li><li>Alert when duration exceeds a multiple of the median.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Statistics as a pipeline step',
                     'src': '''-- after: COPY claims_staging FROM ...
ANALYZE claims_staging;
EXPLAIN (ANALYZE, BUFFERS)
SELECT c.claim_id, p.policy_id, p.product
FROM claims_staging c JOIN policy p ON p.policy_id = c.policy_id;'''},
            'alternatives': '<ul><li>Tuning autovacuum thresholds: helps, but timing is not guaranteed.</li><li>'
                            'Disabling nested loops for the session: a blunt hint that can hurt other plans.</li></ul>',
            'tradeoffs': 'ANALYZE adds a little time to every run and removes a class of regressions.',
            'validation': 'Run with a storm-sized test load; confirm a hash join is chosen.',
            'monitoring': 'Duration and row-count alerts; stored plans for comparison.',
            'interview': '"EXPLAIN ANALYZE showed the optimiser expected a few rows and got hundreds of thousands, '
                         'because statistics were taken before the bulk load. I made ANALYZE a pipeline step after '
                         'each load, so estimates match the data the join actually sees."',
        },
        {
            'id': 'sc-spark-shuffle',
            'title': 'A Spark job where most time is spent in one join',
            'industry': 'Retail',
            'kind': 'Performance investigation',
            'context': 'A retailer\'s daily sales job joins sales lines to a store dimension and a product '
                       'dimension in Spark.',
            'architecture': 'Spark 3.5 on a managed cluster; Parquet tables.',
            'volume': 'Illustrative: hundreds of millions of sales lines, thousands of stores, around a million '
                      'products.',
            'problem': 'The job misses its SLA; the stage with the join takes most of the time.',
            'symptoms': '<ul><li>The formatted plan shows SortMergeJoin with an Exchange on both sides for the '
                        'store join.</li><li>The store table is small, but its size statistics are missing, so it '
                        'is not broadcast.</li></ul>',
            'impact': 'Stores receive replenishment data late.',
            'investigation': '<ol><li><code>df.explain(mode="formatted")</code> and the Spark UI SQL tab.</li><li>'
                             'Check the store table\'s size estimate; it is unknown because it is read through a '
                             'view with a UDF.</li></ol>',
            'root_cause': 'The optimiser could not see that the store side was small, so it shuffled the large '
                          'sales table for a sort-merge join.',
            'mitigation': 'Add a broadcast hint on the store table.',
            'solution': 'Remove the UDF from the view so size estimates flow through, compute table statistics, '
                        'and keep the hint only if the plan still needs it.',
            'steps': '<ol><li>Rewrite the view without the UDF.</li><li>ANALYZE TABLE ... COMPUTE STATISTICS.</li>'
                     '<li>Confirm BroadcastHashJoin in the plan.</li><li>Compare output counts and sums.</li></ol>',
            'code': {'lang': 'python', 'status': 'illustrative', 'title': 'Inspect and hint (PySpark)',
                     'src': '''from pyspark.sql.functions import broadcast

joined = sales.join(broadcast(stores), "store_id").join(products, "product_id")
joined.explain(mode="formatted")   # expect BroadcastHashJoin for stores'''},
            'alternatives': '<ul><li>Raise the broadcast threshold: global and can cause memory errors elsewhere.'
                            '</li><li>Rely on AQE to convert the join at run time, which needs accurate runtime '
                            'statistics after the shuffle.</li></ul>',
            'tradeoffs': 'Hints fix one query and can become wrong when data grows; better statistics fix the '
                         'cause.',
            'validation': 'Same output counts and totals; plan shows broadcast.',
            'monitoring': 'Stage durations and shuffle bytes per run.',
            'interview': '"The plan showed both sides shuffled for a sort-merge join although stores were small, '
                         'because a UDF in a view hid the size. I removed the UDF and computed statistics so the '
                         'optimiser broadcast the small table, and verified the output was unchanged."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['plans', 'basics'], 'format': 'Conceptual',
         'q': 'What is the difference between a scan and an index seek (SEARCH), and when is a scan the better choice?',
         'hint': 'How much of the table is needed?',
         'solution': 'A scan reads every row; a seek uses an index to jump to matching rows. A scan is better when '
                     'a large fraction of the table is needed, because index lookups cost extra reads per row.',
         'why': 'The optimiser compares estimated costs of both.',
         'alternatives': 'Bitmap scans in PostgreSQL sit between the two for medium selectivity.',
         'mistakes': 'Assuming every scan is a problem.',
         'interview': 'Seeks win for few rows, scans for many; selectivity decides.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['sargable'], 'format': 'Multiple choice',
         'q': 'Which filter can use an index on order_date?',
         'options': ['YEAR(order_date) = 2026', "CAST(order_date AS TEXT) LIKE '2026%'",
                     "order_date >= '2026-01-01' AND order_date < '2027-01-01'", 'order_date + 1 > CURRENT_DATE'],
         'answer': 2, 'hint': 'The column must be bare.',
         'solution': 'Only the range on the bare column is sargable.',
         'why': 'Functions and arithmetic on the column hide it from the index.',
         'alternatives': 'An expression index matching the exact expression.',
         'mistakes': 'Wrapping the column instead of the constant.',
         'interview': 'Keep indexed columns bare; move functions to the constant side.',
         'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['explain'], 'format': 'Conceptual',
         'q': 'What is the difference between EXPLAIN and EXPLAIN ANALYZE in PostgreSQL, and what is the risk of '
              'the second?',
         'hint': 'One runs the query.',
         'solution': 'EXPLAIN shows the chosen plan with estimates; EXPLAIN ANALYZE also executes it and reports '
                     'actual rows, loops and time. Executing an INSERT, UPDATE or DELETE changes data, so wrap it in '
                     'a transaction and roll back.',
         'why': 'Actuals reveal misestimates, which estimates alone cannot.',
         'alternatives': 'auto_explain to log plans of slow queries in production.',
         'mistakes': 'Running EXPLAIN ANALYZE on a DELETE outside a transaction.',
         'interview': 'EXPLAIN predicts, EXPLAIN ANALYZE measures; I roll back data changes.',
         'related': ['#concepts']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['covering'], 'format': 'Conceptual',
         'q': 'What makes an index "covering" for a query, and why does it help?',
         'hint': 'Does the engine still need the table?',
         'solution': 'It contains every column the query reads (filters, joins and outputs), so the engine answers '
                     'from the index alone without looking up table rows.',
         'why': 'It removes one random read per matching row.',
         'alternatives': 'INCLUDE columns (PostgreSQL 11+, SQL Server) add payload columns without sorting by them.',
         'mistakes': 'Adding many wide columns to every index, which slows writes and wastes space.',
         'interview': 'A covering index answers the query from the index alone.',
         'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['composite'], 'format': 'Configuration',
         'q': 'Queries filter by customer_id = ? AND status = ? AND created_at >= ?. Propose a composite index and '
              'justify the column order.',
         'hint': 'Equality first, range last.',
         'solution': '(customer_id, status, created_at): the two equality columns first (most selective first if '
                     'other queries share the prefix), the range column last so the seek covers a contiguous range.',
         'why': 'After a range column, later index columns cannot narrow the seek.',
         'alternatives': '(customer_id, created_at) if status has few values and other queries use that prefix.',
         'mistakes': 'Putting created_at first because it is "most selective" in isolation.',
         'interview': 'Equality columns first, then the range; reuse prefixes across queries.',
         'related': ['advanced-sql-data-modelling/indexing-partitioning-bucketing']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['misestimate'], 'format': 'Debugging',
         'q': 'EXPLAIN ANALYZE shows a Nested Loop whose outer side was estimated at 12 rows and returned 800,000. '
              'What do you do?',
         'hint': 'Fix the estimate, not the join.',
         'solution': 'Find why the estimate is wrong: stale statistics (run ANALYZE), correlated predicates (extended '
                     'statistics), or a predicate the estimator cannot read (functions, opaque views). Then re-check '
                     'the plan; a correct estimate usually leads to a hash join.',
         'why': 'The join choice was reasonable for 12 rows; the input to the decision was wrong.',
         'alternatives': 'Session-level planner settings as a temporary measure.',
         'mistakes': 'Forcing a join type permanently.',
         'interview': 'The biggest gap between estimated and actual rows is usually the root cause.',
         'related': ['#scenarios']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['correlated'], 'format': 'Scenario',
         'q': 'In the lab, why did the correlated subquery do less work than aggregating all accounts and joining?',
         'hint': 'How many accounts were needed?',
         'solution': 'Only 53 accounts were needed, and an index on account_id let each subquery seek directly. '
                     'Aggregating first computed results for all 2,000 accounts. Without the index, the correlated '
                     'form scanned the table once per account and became the most expensive by far.',
         'why': 'Cost depends on selectivity and access paths, not on the query\'s shape.',
         'alternatives': 'Push the account filter into the aggregate (join first, then group).',
         'mistakes': 'Rules of thumb such as "never use correlated subqueries".',
         'interview': 'I choose the shape by measuring, because selectivity and indexes decide.',
         'related': ['advanced-sql-data-modelling/complex-joins-subqueries']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['spark'], 'format': 'Conceptual',
         'q': 'In a Spark physical plan, what does an Exchange node mean, and why does it matter?',
         'hint': 'Data movement.',
         'solution': 'An Exchange is a shuffle: data is repartitioned across executors over the network, marking a '
                     'stage boundary. Shuffles are usually the most expensive part of a job, so fewer and smaller '
                     'exchanges usually mean a cheaper job.',
         'why': 'Network, serialisation and disk I/O dominate distributed costs.',
         'alternatives': 'BroadcastExchange copies a small side to every executor instead of shuffling both sides.',
         'mistakes': 'Ignoring exchanges and tuning only executor sizes.',
         'interview': 'Exchange equals shuffle equals stage boundary; I minimise them.',
         'related': ['advanced-spark-pyspark/data-skew-production-troubleshooting']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['join-methods'], 'format': 'Conceptual',
         'q': 'When would an optimiser choose a nested loop, a hash join or a merge join?',
         'hint': 'Sizes, indexes, sort order and memory.',
         'solution': 'Nested loop: small outer input and an indexed inner side. Hash join: large equality joins '
                     'where the build side fits in memory. Merge join: both inputs already sorted on the key (or '
                     'cheap to sort), and non-equality range merges in some engines.',
         'why': 'Each method is cheapest under different conditions.',
         'alternatives': 'Distributed engines add broadcast versus shuffle as another dimension.',
         'mistakes': 'Believing one method is always best.',
         'interview': 'Nested loop for small-plus-index, hash for large equality, merge for sorted inputs.',
         'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['spill', 'memory'], 'format': 'Debugging',
         'q': 'A PostgreSQL query plan shows "Sort Method: external merge Disk". What does that mean and what '
              'are the options?',
         'hint': 'Memory per operation.',
         'solution': 'The sort exceeded work_mem and spilled to disk. Options: sort fewer rows or narrower rows '
                     '(filter or project earlier); provide order from an index; raise work_mem for that session or '
                     'role, remembering it applies per operation and per parallel worker.',
         'why': 'Spills add disk I/O but do not change results.',
         'alternatives': 'Pre-aggregate before sorting.',
         'mistakes': 'Raising work_mem globally, which multiplies across concurrent operations.',
         'interview': 'External merge means a spill; I reduce the input or raise memory locally.',
         'related': ['advanced-spark-pyspark/data-skew-production-troubleshooting']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['parameters'], 'format': 'Scenario',
         'q': 'A prepared statement is fast for most customers but very slow for one very large customer. What '
              'could cause this?',
         'hint': 'One plan for all parameter values.',
         'solution': 'A cached or generic plan chosen for typical values (an index seek) is reused for a value with '
                     'very different selectivity (where a scan or hash join would be better). In PostgreSQL, '
                     'plan_cache_mode controls custom versus generic plans; SQL Server calls this parameter '
                     'sniffing. Options: force custom plans for that statement, split the query path for very large '
                     'customers, or improve statistics on skewed values.',
         'why': 'Skewed data makes one plan wrong for some values.',
         'alternatives': 'Recompile hints per execution.',
         'mistakes': 'Clearing the plan cache and hoping.',
         'interview': 'Skewed parameters plus plan reuse; I force per-value planning where it matters.',
         'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['floating-point'], 'format': 'Conceptual',
         'q': 'After adding an index, a report\'s total changes in the 10th decimal place. Is the index wrong?',
         'hint': 'Order of addition.',
         'solution': 'No. The new plan reads rows in a different order, and floating-point addition is not exactly '
                     'associative, so the sum differs slightly. Use exact DECIMAL/NUMERIC types for money and '
                     'compare floats with a tolerance.',
         'why': 'Plans change row order; results must not depend on it.',
         'alternatives': 'Round at a defined precision before comparison.',
         'mistakes': 'Storing currency in FLOAT or DOUBLE.',
         'interview': 'Plan changes reorder additions; money uses exact decimals.',
         'related': ['#lab']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['method'], 'format': 'Open-ended',
         'q': 'Describe your method for tuning a critical query you have never seen, on an engine you know less '
              'well.',
         'hint': 'Evidence first.',
         'solution': 'Agree the target and capture a baseline (duration, rows, bytes scanned, plan). Read the plan '
                     'to find the costliest node and the largest estimate gap. Form one hypothesis, change one '
                     'thing, verify the answer is identical (counts, sums, checksums), measure again, and record '
                     'the before and after plans. Prefer fixes in statistics, layout and model over hints.',
         'why': 'A method transfers between engines; tricks do not.',
         'alternatives': 'Workload-level tuning when many queries share the same problem.',
         'mistakes': 'Changing several things at once.',
         'interview': 'Baseline, plan, one change, identical answer, measure, record.',
         'related': ['#diagrams']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['governance', 'regression'], 'format': 'Architecture design',
         'q': 'How would you prevent query performance regressions when upgrading the database engine?',
         'hint': 'Capture and compare.',
         'solution': 'Identify critical queries; capture their plans and metrics on the current version; replay '
                     'them on the new version with production-like statistics; compare plan shapes, row estimates '
                     'and work; investigate differences before cut-over; keep a rollback path; and monitor after.',
         'why': 'Optimiser changes between versions can change plans for the better or worse.',
         'alternatives': 'Plan stability features where the engine provides them.',
         'mistakes': 'Testing upgrades on small datasets whose plans differ from production.',
         'interview': 'I replay critical queries with captured plans and compare before cut-over.',
         'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['design'], 'format': 'Architecture design',
         'q': 'Dashboards on a cloud warehouse cost more each month because many queries scan a large fact table. '
              'What do you look at beyond individual query tuning?',
         'hint': 'Layout, model and reuse.',
         'solution': 'Whether the table is partitioned or clustered on the columns most filters use; whether '
                     'aggregates or materialised views can serve the dashboards; whether results are cached or '
                     'incrementally maintained; whether the semantic layer generates sargable SQL; and query '
                     'governance (limits, cost monitoring per workload).',
         'why': 'Layout and reuse change the cost of every query at once.',
         'alternatives': 'A dedicated serving store for high-concurrency dashboards.',
         'mistakes': 'Scaling compute to hide inefficient access patterns.',
         'interview': 'I fix layout and reuse first, then individual queries.',
         'related': ['advanced-sql-data-modelling/indexing-partitioning-bucketing']},
    ],
    'mistakes': [
        {'title': 'Tuning without a plan', 'why': 'Guesses waste time and add unneeded indexes.',
         'detect': 'Changes made without a before-and-after plan or measurement.',
         'instead': 'Measure, read the plan, change one thing, verify.',
         'caveat': 'Obvious defects (a missing index on a foreign key) may be fixed directly, then verified.'},
        {'title': 'Functions on filtered columns', 'why': 'They prevent index seeks and partition pruning.',
         'detect': 'Scans with a filter that removes most rows; functions on the column side.',
         'instead': 'Rewrite as ranges on the bare column, or use an expression index.',
         'caveat': 'If the query reads most rows anyway, a scan is fine.'},
        {'title': 'Ignoring estimate versus actual gaps', 'why': 'The optimiser chose for different data.',
         'detect': 'Large differences in EXPLAIN ANALYZE rows.',
         'instead': 'Refresh or extend statistics; simplify predicates.',
         'caveat': 'Small gaps are normal and harmless.'},
        {'title': 'Faster but different', 'why': 'A rewrite that changes results is a new bug.',
         'detect': 'No answer comparison in the tuning process.',
         'instead': 'Compare counts, sums and checksums before and after.',
         'caveat': 'Float sums may differ slightly by order; compare with tolerance.'},
        {'title': 'Hints as the first resort', 'why': 'Hints freeze a plan that may become wrong as data grows.',
         'detect': 'Many hints in production SQL.',
         'instead': 'Fix statistics, layout and predicates; use hints sparingly, with comments.',
         'caveat': 'A hint is acceptable as a documented, temporary mitigation.'},
    ],
    'decision': {
        'intro': 'What to try first, by what the plan shows.',
        'rows': [
            ('Scan with a highly selective filter', 'Index (equality columns first)', 'Seek instead of scan.'),
            ('Scan despite an index', 'Check for functions, casts, leading wildcards', 'Make the predicate sargable.'),
            ('Index lookups for many rows', 'Covering index or accept a scan', 'Avoid per-row table lookups.'),
            ('Huge estimate versus actual gap', 'ANALYZE or extended statistics', 'Fix the optimiser\'s input.'),
            ('Spill to disk', 'Reduce input or raise memory locally', 'Fit the operation in memory.'),
            ('Exchange of a large table to join a small one', 'Broadcast via statistics or hint', 'Avoid shuffle.'),
            ('Same heavy scan in many queries', 'Partitioning, clustering or materialised aggregates',
             'Fix layout once.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'In which direction do rows flow in a plan tree?',
             'options': ['From the root down to the leaves', 'From the leaves up to the root', 'Left to right only',
                         'In the order of the SQL text'], 'answer': 1,
             'explain': 'Leaves read data; parents consume their children\'s rows.', 'topic': 'Plan reading'},
            {'q': 'An index on (a, b) can seek efficiently on:',
             'options': ['b alone', 'a alone, or a and b', 'neither', 'only a and b together'], 'answer': 1,
             'explain': 'The index is sorted by a first.', 'topic': 'Composite indexes'},
            {'q': 'In the lab, experiment 2\'s function-based filter did how much more work than the range?',
             'options': ['About the same', 'About 16 times more', 'Less', 'Twice as much'], 'answer': 1,
             'explain': '2,451 versus 152 work units.', 'topic': 'Lab'},
            {'q': 'What usually causes the optimiser to choose a nested loop for a very large input?',
             'options': ['Too many indexes', 'A row-count misestimate', 'Using CTEs', 'Using ORDER BY'], 'answer': 1,
             'explain': 'It believed the input was small.', 'topic': 'Estimates'},
            {'q': 'In Spark, a BroadcastHashJoin avoids:',
             'options': ['Reading the large table', 'Shuffling the large table', 'Using memory', 'Sorting the output'],
             'answer': 1, 'explain': 'The small side is copied to every executor.', 'topic': 'Distributed plans'},
            {'q': 'Why measure work units in the lab instead of time?',
             'options': ['Time cannot be measured in Python', 'Work units are deterministic for the same data and '
                         'version', 'Work units include network time', 'Timings are always faster'], 'answer': 1,
             'explain': 'Timings vary with the machine and its load.', 'topic': 'Method'},
        ],
        'assignment': '<p>Take a slow query from your work (or write one against the lab data with at least two '
                      'joins and an aggregate). Produce a one-page tuning record: the baseline plan and measure, '
                      'the costliest node and your hypothesis, the single change, the new plan and measure, and the '
                      'evidence that the answer is identical. Repeat for a second change if needed.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: baseline 2, plan diagnosis 3, change and new plan 2, '
                   'answer verification 3. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['A plan is a tree; read from the deepest node.', 'Scan for many rows, seek for few.',
                  'Keep filtered columns bare (sargable).', 'Composite index: equality first, range last.',
                  'Covering indexes avoid table lookups.', 'The largest estimate gap is usually the root cause.',
                  'Exchange = shuffle in Spark.', 'Verify identical answers after every change.'],
        'terms': [('Optimiser', 'The component that chooses an execution plan.'),
                  ('Sargable', 'A predicate that can use an index (search argument able).'),
                  ('Covering index', 'An index containing every column a query needs.'),
                  ('Misestimate', 'A large gap between estimated and actual row counts.'),
                  ('Spill', 'An operation that exceeds memory and writes to disk.'),
                  ('Exchange', 'A shuffle between stages in a distributed plan.')],
        'configs': [('EXPLAIN QUERY PLAN', 'SQLite plan', 'Lab'),
                    ('EXPLAIN (ANALYZE, BUFFERS)', 'PostgreSQL actuals and pages', 'Executes the query'),
                    ('ANALYZE / CREATE STATISTICS', 'PostgreSQL statistics', 'After bulk loads'),
                    ('work_mem', 'PostgreSQL memory per sort or hash', 'Per operation'),
                    ('df.explain(mode="formatted")', 'Spark physical plan', 'Before running'),
                    ('spark.sql.adaptive.enabled', 'Adaptive Query Execution', 'Default true since Spark 3.2')],
        'practices': ['Capture before-and-after plans.', 'Change one thing at a time.', 'Compare answers.',
                      'Refresh statistics after loads.', 'Prefer layout and model fixes to hints.'],
        'talking': ['The plan is the database telling you what it will do.',
                    'Fix the estimate and the plan usually fixes itself.',
                    'A faster query with a different answer is a bug.'],
    },
    'references': [
        {'title': 'PostgreSQL documentation: Using EXPLAIN', 'url': 'https://www.postgresql.org/docs/current/using-explain.html',
         'version': 'PostgreSQL 17', 'note': 'Plan nodes, costs, EXPLAIN ANALYZE and BUFFERS.'},
        {'title': 'PostgreSQL documentation: Statistics Used by the Planner',
         'url': 'https://www.postgresql.org/docs/current/planner-stats.html', 'version': 'PostgreSQL 17',
         'note': 'Including extended statistics.'},
        {'title': 'SQLite documentation: EXPLAIN QUERY PLAN', 'url': 'https://www.sqlite.org/eqp.html',
         'version': 'SQLite 3.40', 'note': 'The plan format used in the lab.'},
        {'title': 'SQLite documentation: Query Planning', 'url': 'https://www.sqlite.org/queryplanner.html',
         'version': 'Current', 'note': 'How indexes, covering indexes and multi-column indexes are used.'},
        {'title': 'Apache Spark documentation: Performance Tuning (Adaptive Query Execution, join hints)',
         'url': 'https://spark.apache.org/docs/latest/sql-performance-tuning.html', 'version': 'Spark 3.5',
         'note': 'AQE and broadcast join configuration.'},
    ],
}
