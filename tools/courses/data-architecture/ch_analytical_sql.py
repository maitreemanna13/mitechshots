"""Chapter: Analytical SQL: CTEs, recursive CTEs and window functions (Module 1, Advanced SQL and Enterprise Data
Modelling).

Written from the PostgreSQL and SQLite documentation and the SQL standard's published behaviour. Engine-specific
features (QUALIFY, MAXRECURSION, MATERIALIZED, SEARCH and CYCLE) are named with the engines that document them.
Lab code: tools/course_code/sql_analytics, run by tools/test_course_code.py with Python's built-in SQLite.
"""

CHAPTER = {
    'slug': 'analytical-sql-ctes-windows',
    'title': 'Analytical SQL: CTEs, Recursive CTEs and Window Functions',
    'description': 'Write analytical SQL that is correct under ties, gaps and hierarchies: CTEs, recursive CTEs, '
                   'window frames, ranking and gaps-and-islands.',
    'level': 'I',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Standard SQL window functions and WITH RECURSIVE. Lab tested with Python 3.10 and its bundled '
                'SQLite 3.40 (window frames with offsets need SQLite 3.28 or later); the queries also run on '
                'PostgreSQL 12 or later.',
    'lab_minutes': 60,
    'prerequisites': [
        'Comfortable with SELECT, JOIN, GROUP BY and HAVING.',
        'Have written at least one report or pipeline query against a production database or warehouse.',
        'No prior experience of window functions or recursive queries is needed.',
    ],
    'objectives': [
        'Structure a long query as named steps with common table expressions (CTEs), and know when an engine '
        'inlines or materialises them.',
        'Explain the parts of a window: partition, order and frame, and the default frame that catches most people.',
        'Choose between ROW_NUMBER, RANK and DENSE_RANK, and write deterministic top-N-per-group queries.',
        'Use LAG, LEAD and moving frames for period-over-period and rolling calculations, with ROWS or RANGE '
        'chosen on purpose.',
        'Solve gaps-and-islands problems (streaks, episodes, sessions) with window functions.',
        'Walk hierarchies with recursive CTEs safely, with depth limits and cycle protection.',
    ],
    'why': '<p>Most analytical questions a bank, retailer or insurer asks are about order and context: a balance '
           'after each transaction, the latest version of a record, the change since last month, the longest run '
           'of missed payments, everything under a regional manager. Before window functions, each of these needed '
           'a self-join or a procedural loop, which was slow and easy to get wrong. Window functions and CTEs let '
           'you express them directly, and most warehouses execute them well. They are also among the most common '
           'topics in senior data engineering interviews, because a candidate who understands frames and ties is '
           'a candidate whose reports reconcile.</p>'
           '<p>The hard part is not syntax but correctness. A running total that silently repeats a value for '
           'transactions with the same timestamp, or a "latest record" that changes between two runs of the same '
           'job, passes every quick check and fails the reconciliation a month later. This chapter concentrates on '
           'those traps.</p>',
    'roles': ['Senior Data Engineer', 'Analytics Engineer', 'BI Developer', 'Data Analyst moving into engineering',
              'Data Architect reviewing reporting logic'],
    'outcomes': [
        'A tested set of analytical queries over a synthetic bank: running balances, ranking under ties, top N per '
        'group, dormancy gaps, rolling 7-day sums, overdraft episodes and a regional roll-up.',
        'A checklist for reviewing any window function: partition, deterministic order, explicit frame.',
        'Patterns you can reuse for deduplication, sessionisation and hierarchy reporting.',
    ],
    'concepts': {
        'simple': '''
<p>A <strong>common table expression (CTE)</strong> is a named subquery written before the main query with
<code>WITH name AS (...)</code>. It makes a long query read as steps: first get this, then from that compute this.
</p>
<p>A <strong>window function</strong> computes a value for each row from a set of related rows, without collapsing
them into one row as <code>GROUP BY</code> does. <code>SUM(amount) OVER (PARTITION BY account_id ORDER BY
txn_date)</code> keeps every transaction and adds a running total beside it.</p>
<p>The <code>OVER</code> clause has three parts:</p>
<ul>
<li><strong>PARTITION BY</strong>: which rows belong together (each account separately).</li>
<li><strong>ORDER BY</strong>: the order inside each partition (by date).</li>
<li><strong>Frame</strong>: which of those ordered rows count for the current row (all rows up to this one, or the
last 7 days).</li>
</ul>
<p>A <strong>recursive CTE</strong> refers to itself. It starts with an anchor query (the top of a hierarchy) and
repeatedly adds rows (the children of what it found last) until nothing new appears. It is how SQL walks trees
such as branch hierarchies, organisation charts and bills of materials.</p>''',
        'intermediate': '''
<p><strong>Where windows run.</strong> In logical order, a query does FROM and JOIN, then WHERE, GROUP BY and
HAVING, then window functions, then SELECT, DISTINCT, ORDER BY and LIMIT. Two consequences follow. A window
function cannot appear in WHERE (filter it in an outer query or CTE, or with <code>QUALIFY</code> on engines that
support it, such as Snowflake, BigQuery, Databricks SQL and DuckDB). And a window can be applied to an aggregate:
<code>SUM(SUM(amount)) OVER ()</code> is the grand total of the grouped sums.</p>
<p><strong>Ranking.</strong> On a tie, <code>ROW_NUMBER</code> gives different numbers in an unspecified order,
<code>RANK</code> gives equal numbers and leaves a gap after them (1, 1, 3), and <code>DENSE_RANK</code> gives
equal numbers without a gap (1, 1, 2). For "exactly one row per group" use ROW_NUMBER with a unique tie-breaker;
for "all rows that share first place" use RANK = 1.</p>
<p><strong>Offsets.</strong> <code>LAG(x, n, default)</code> and <code>LEAD(x, n, default)</code> read a value
n rows before or after in the window order. They ignore the frame. <code>FIRST_VALUE</code>,
<code>LAST_VALUE</code> and <code>NTH_VALUE</code> do use the frame.</p>
<p><strong>The default frame.</strong> With ORDER BY and no frame clause, the standard default is
<code>RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW</code>. RANGE includes every <em>peer</em> of the current
row: every row with the same ORDER BY value. Two transactions on the same date therefore get the same "running"
total, and <code>LAST_VALUE</code> returns the current row's peers instead of the partition's last row. Without
ORDER BY, the frame is the whole partition. PostgreSQL, SQLite, SQL Server and Oracle follow this default; check
your engine's documentation before relying on it.</p>''',
        'advanced': '''
<p><strong>ROWS, RANGE and GROUPS.</strong> <code>ROWS</code> counts physical rows; <code>RANGE</code> works on
the value of the single ORDER BY expression (with an offset, <code>RANGE BETWEEN 6 PRECEDING AND CURRENT
ROW</code> means "values within 6 of mine", which is a true 7-day window even when days are missing);
<code>GROUPS</code> counts peer groups. RANGE with an offset needs one numeric or date ORDER BY expression; PostgreSQL
supports it from version 11 and SQLite from 3.28.</p>
<p><strong>Determinism.</strong> If the ORDER BY of a window does not identify one row, the engine may order peers
differently on each run, especially on distributed engines where partitions arrive in any order. ROW_NUMBER,
LAG, LEAD, FIRST_VALUE and ROWS frames can then produce different results from the same data. Always add a unique
tie-breaker (a sequence, a log position, the primary key).</p>
<p><strong>Gaps and islands.</strong> Number the rows (<code>ROW_NUMBER</code>) inside the partition and again
inside each state; the difference is constant while the state does not change, so it labels each island. For
consecutive days, <code>day_no - ROW_NUMBER()</code> is constant across a run of consecutive days. Group by that
label to get each streak, episode or session.</p>
<p><strong>CTE execution.</strong> A CTE is a name, not an instruction to store a result. PostgreSQL 12 and later
inline a non-recursive CTE that has no side effects and is referenced once, and let you force the choice with
<code>MATERIALIZED</code> or <code>NOT MATERIALIZED</code>; earlier versions always materialised CTEs. Other
engines differ: some re-evaluate a CTE each time it is referenced. Read the plan (see
<em>Reading execution plans</em>) before assuming either behaviour.</p>
<p><strong>Recursive CTEs.</strong> The anchor runs once; the recursive member runs against the rows produced by
the previous step only, until it produces none. <code>UNION ALL</code> keeps duplicates and can loop forever on a
cycle; <code>UNION</code> removes duplicates, which stops some cycles but costs a comparison on every step. Defend
with a depth column and a limit, or with a visited-path check. SQL Server stops at 100 levels by default
(<code>OPTION (MAXRECURSION n)</code>); PostgreSQL 14 added the standard <code>SEARCH</code> and <code>CYCLE</code>
clauses.</p>''',
        'architect': '''
<p>For an architect, analytical SQL matters less as a skill than as a <strong>source of metric inconsistency</strong>.
The same "balance at month end" or "active customer" is often computed in several reports, each with slightly
different partitioning, tie-breaking and frames. They agree in testing and disagree in production, when ties,
late data and duplicates appear. Three design choices prevent this:</p>
<ol>
<li><strong>Every event has a total order.</strong> Source systems or ingestion must supply a unique, monotonic
sequence (a posting sequence, a log sequence number, an ingestion offset). Without it, no window over the data is
reproducible. This is a data contract requirement, not a query fix.</li>
<li><strong>Window logic lives in one governed place.</strong> Running balances, latest-record selection and
sessionisation belong in a shared model or semantic layer with tests, not in every dashboard. See <em>Master data,
reference data, semantic layers and data marts</em>.</li>
<li><strong>Hierarchies are data with quality rules.</strong> A cycle or orphan in a branch or product hierarchy
breaks every recursive roll-up. Validate hierarchies on load (no cycles, one root per tree, bounded depth) and
version them, because the hierarchy on the reporting date matters for regulatory figures (see <em>Temporal and
bitemporal models</em>).</li>
</ol>
<p>On distributed engines, window functions trigger a shuffle by the partition key, so a skewed key (one huge
merchant, one default customer ID) puts most rows on one task. The SQL is correct but the job is slow; the fixes
are in <em>Data skew and production troubleshooting in Spark</em>.</p>''',
    },
    'diagrams': [
        {
            'id': 'window-anatomy',
            'title': 'Partition, order and frame',
            'caption': 'For the highlighted row (txn 4), the ROWS frame covers txns 1 to 4 of account A100 only. '
                       'Account A200 is a different partition and never contributes.',
            'svg': '''<svg viewBox="0 0 640 250" role="img" aria-labelledby="wa-t wa-d" class="dg">
<title id="wa-t">The three parts of a window: partition, order and frame</title>
<desc id="wa-d">Rows of two accounts. Account A100 is one partition, ordered by date and transaction id. For the current row, transaction 4, the frame from unbounded preceding to current row covers transactions 1, 2, 3 and 4, and the running balance is minus 250. Account A200 is a separate partition.</desc>
<rect class="dg-ring" x="6" y="22" width="420" height="168" rx="8"/>
<text class="dg-mut" x="16" y="16">PARTITION BY account_id = A100, ORDER BY txn_date, txn_id</text>
<rect class="dg-acc" x="16" y="32" width="300" height="122" rx="6"/>
<text class="dg-mut" x="326" y="84">frame:</text><text class="dg-mut" x="326" y="102">UNBOUNDED</text><text class="dg-mut" x="326" y="120">PRECEDING to</text><text class="dg-mut" x="326" y="138">CURRENT ROW</text>
<rect class="dg-warn" x="20" y="118" width="292" height="30" rx="4"/>
<g class="dg-txt">
<text x="26" y="50">txn 1</text><text x="80" y="50">2026-01-02</text><text x="210" y="50" text-anchor="end">+2500</text>
<text x="26" y="78">txn 2</text><text x="80" y="78">2026-01-05</text><text x="210" y="78" text-anchor="end">-400</text>
<text x="26" y="106">txn 3</text><text x="80" y="106">2026-01-05</text><text x="210" y="106" text-anchor="end">-150</text>
<text x="26" y="138">txn 4</text><text x="80" y="138">2026-01-20</text><text x="210" y="138" text-anchor="end">-2200</text><text x="226" y="138">bal. -250</text>
</g>
<g class="dg-mut"><text x="26" y="176">txn 5</text><text x="80" y="176">2026-01-21</text><text x="210" y="176" text-anchor="end">-100</text><text x="226" y="176">after the frame</text></g>
<rect class="dg-box" x="446" y="22" width="186" height="168" rx="8"/>
<text class="dg-txt" x="539" y="46" text-anchor="middle">Partition A200</text>
<text class="dg-mut" x="539" y="70" text-anchor="middle">txn 8 ... txn 13</text>
<text class="dg-mut" x="539" y="94" text-anchor="middle">computed separately;</text>
<text class="dg-mut" x="539" y="110" text-anchor="middle">never in A100's frame</text>
<text class="dg-mut" x="16" y="216">SUM(amount) OVER (PARTITION BY account_id ORDER BY txn_date, txn_id</text>
<text class="dg-mut" x="16" y="234">                  ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)</text>
</svg>''',
        },
        {
            'id': 'rows-vs-range',
            'title': 'Why the default frame repeats a total on ties',
            'caption': 'Txns 2 and 3 share a date, so they are peers. The default RANGE frame includes both peers '
                       'for each of them; a ROWS frame with a unique tie-breaker does not. Values are from the lab.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="rr-t rr-d" class="dg">
<title id="rr-t">ROWS frame versus the default RANGE frame on tied dates</title>
<desc id="rr-d">For transaction 2 on 5 January, the default RANGE frame includes transactions 1, 2 and 3 and gives 1950. The ROWS frame includes transactions 1 and 2 and gives 2100. For transaction 3 both give 1950.</desc>
<text class="dg-txt" x="20" y="24">txn 2 (2026-01-05, -400): what is in its frame?</text>
<text class="dg-mut" x="20" y="56">Default (RANGE)</text>
<rect class="dg-box" x="150" y="40" width="90" height="28" rx="4"/><text class="dg-txt" x="195" y="59" text-anchor="middle">txn 1</text>
<rect class="dg-warn" x="250" y="40" width="90" height="28" rx="4"/><text class="dg-txt" x="295" y="59" text-anchor="middle">txn 2</text>
<rect class="dg-acc" x="350" y="40" width="90" height="28" rx="4"/><text class="dg-txt" x="395" y="59" text-anchor="middle">txn 3 (peer)</text>
<text class="dg-txt" x="460" y="59">= 1950</text>
<text class="dg-mut" x="20" y="104">ROWS</text>
<rect class="dg-box" x="150" y="88" width="90" height="28" rx="4"/><text class="dg-txt" x="195" y="107" text-anchor="middle">txn 1</text>
<rect class="dg-warn" x="250" y="88" width="90" height="28" rx="4"/><text class="dg-txt" x="295" y="107" text-anchor="middle">txn 2</text>
<text class="dg-txt" x="460" y="107">= 2100</text>
<text class="dg-mut" x="20" y="152">The statement shows 2500, 2100, 1950. The default frame shows 2500, 1950, 1950:</text>
<text class="dg-mut" x="20" y="172">the balance after txn 2 never appears, and a reconciliation against the core system fails.</text>
</svg>''',
        },
        {
            'id': 'gaps-islands',
            'title': 'Gaps and islands: labelling consecutive runs',
            'caption': 'Two row numbers, one over the whole partition and one within each state. Their difference '
                       'is constant inside a run, so it becomes the group key. Account A200 from the lab.',
            'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="gi-t gi-d" class="dg">
<title id="gi-t">Gaps and islands with two row numbers</title>
<desc id="gi-d">Six transactions of account A200 with their balances. Overdrawn rows are transactions 9, 10 and 12. Row number minus row number within the overdrawn state gives group 1 for transactions 9 and 10, and group 2 for transaction 12, so there are two overdraft episodes.</desc>
<g class="dg-mut"><text x="16" y="20">txn</text><text x="76" y="20">balance</text><text x="166" y="20">overdrawn</text><text x="266" y="20">rn</text><text x="326" y="20">rn in state</text><text x="436" y="20">rn - rn in state</text></g>
<rect class="dg-warn" x="430" y="58" width="80" height="54" rx="4" fill-opacity="0.5"/>
<rect class="dg-acc" x="430" y="142" width="80" height="26" rx="4" fill-opacity="0.5"/>
<g class="dg-txt">
<text x="16" y="48">8</text><text x="76" y="48">1200</text><text x="166" y="48">0</text><text x="266" y="48">1</text><text x="326" y="48">1</text><text x="436" y="48">0</text>
<text x="16" y="76">9</text><text x="76" y="76">-100</text><text x="166" y="76">1</text><text x="266" y="76">2</text><text x="326" y="76">1</text><text x="436" y="76">1</text>
<text x="16" y="104">10</text><text x="76" y="104">-50</text><text x="166" y="104">1</text><text x="266" y="104">3</text><text x="326" y="104">2</text><text x="436" y="104">1</text>
<text x="16" y="132">11</text><text x="76" y="132">50</text><text x="166" y="132">0</text><text x="266" y="132">4</text><text x="326" y="132">2</text><text x="436" y="132">2</text>
<text x="16" y="160">12</text><text x="76" y="160">-850</text><text x="166" y="160">1</text><text x="266" y="160">5</text><text x="326" y="160">3</text><text x="436" y="160">2</text>
<text x="16" y="188">13</text><text x="76" y="188">150</text><text x="166" y="188">0</text><text x="266" y="188">6</text><text x="326" y="188">3</text><text x="436" y="188">3</text>
</g>
<text class="dg-txt" x="522" y="90">episode 1</text>
<text class="dg-txt" x="522" y="160">episode 2</text>
<text class="dg-mut" x="16" y="220">Group overdrawn rows by (account, rn - rn in state): two episodes.</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Answer nine reporting questions about a synthetic bank with CTEs, window functions and a recursive '
                'CTE, and see each correctness trap happen on real (invented) data.',
        'setup': '<p>Python 3.9 or later; nothing to install. Python includes SQLite, and SQLite 3.28 or later '
                 'supports everything used here (check with <code>python -c "import sqlite3; '
                 'print(sqlite3.sqlite_version)"</code>). Save the three files in one folder. The bank, its branches '
                 'and its customers are invented. The queries are standard SQL and also run on PostgreSQL 12 or later '
                 'if you load the same tables.</p>',
        'steps': [
            '<strong>Look at the data.</strong> Open <code>bank_data.py</code>: eight branches in a region, area, '
            'branch hierarchy; four accounts; twenty transactions. Note the deliberate traps: txns 2 and 3 share a '
            'date, txns 15 and 16 are identical debits, and account A100 is idle for 38 days.',
            '<strong>Running balance.</strong> Run <code>python run_queries.py</code> and read '
            '<code>running_balance</code>: the frame is explicit (ROWS) and the order has a tie-breaker '
            '(<code>txn_id</code>).',
            '<strong>See the default frame fail.</strong> In <code>rows_vs_range</code>, txns 2 and 3 get the same '
            '<code>default_frame</code> value. The balance after txn 2 (2100) never appears.',
            '<strong>Ranking under ties.</strong> In <code>ranking_ties</code>, Chen\'s two identical debits get '
            'ROW_NUMBER 1 and 2 but RANK and DENSE_RANK 1 and 1. Which one is "the largest debit"?',
            '<strong>Top N per group, gaps, rolling windows.</strong> Read <code>top_n_per_group</code>, '
            '<code>dormancy_gaps</code> and <code>moving_7_day</code>. In the last, the 7-day window on 20 January '
            'contains only that day\'s debit, because RANGE looks at day numbers, not row counts.',
            '<strong>Gaps and islands.</strong> <code>overdraft_islands</code> finds overdraft episodes: A100 has '
            'one, A200 has two. Follow the three CTEs and compare with the diagram above.',
            '<strong>Recursive roll-up.</strong> <code>branch_rollup</code> walks each region down to its branches '
            'and totals the net flow. Add a branch to <code>BRANCHES</code> and re-run.',
            '<strong>Run the tests.</strong> <code>python -m unittest test_queries.py</code> checks each query against '
            'the same answer computed in plain Python.',
        ],
        'code': [
            {'title': 'bank_data.py: the synthetic bank (SQLite, in memory)', 'lang': 'python', 'status': 'tested',
             'file': 'sql_analytics/bank_data.py'},
            {'title': 'queries.sql: the nine lab queries', 'lang': 'sql', 'status': 'tested',
             'file': 'sql_analytics/queries.sql'},
            {'title': 'run_queries.py: runs every query and prints the results', 'lang': 'python', 'status': 'tested',
             'file': 'sql_analytics/run_queries.py', 'output': 'sql_analytics/run_queries'},
            {'title': 'test_queries.py: checks the queries against plain Python', 'lang': 'python',
             'status': 'tested', 'file': 'sql_analytics/test_queries.py'},
        ],
        'verify': '''<ul>
<li>The A100 running balance ends at 2750, the sum of its transactions, and goes negative on 20 January.</li>
<li><code>rows_vs_range</code> shows 1950 twice in <code>default_frame</code> and 2100 then 1950 in
<code>rows_frame</code>.</li>
<li><code>ranking_ties</code> shows (1, 1, 1) and (2, 1, 1) for Chen.</li>
<li><code>dormancy_gaps</code> lists A100 (38 days) and A300 (34 days).</li>
<li><code>overdraft_islands</code> shows one episode for A100 and two for A200 (from 4 January and on 10 January).</li>
<li><code>branch_rollup</code> shows North region 3 accounts, 5800; South region 1 account, 1050.</li>
<li>All seven tests pass.</li>
</ul>''',
        'extend': '''<ul>
<li>Remove <code>txn_id</code> from the ORDER BY of <code>running_balance</code> and switch to the default frame.
Which rows change? Would the test catch it?</li>
<li>Add a cycle to the hierarchy (make North region a child of York Minster) and run <code>branch_rollup</code>.
The depth limit stops the recursion; what does the result show? Write a query that reports the cycle instead.</li>
<li>Rewrite <code>moving_7_day</code> with <code>ROWS BETWEEN 6 PRECEDING AND CURRENT ROW</code> and explain
why the result is wrong for sparse data.</li>
<li>Load the tables into PostgreSQL and compare the plans of <code>top_n_per_group</code> with and without
<code>MATERIALIZED</code> on the CTE.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-statement-balance',
            'title': 'Running balances that do not match customer statements',
            'industry': 'Banking',
            'kind': 'Production incident',
            'context': 'A retail bank builds a new analytical store for account history. A customer-servicing '
                       'dashboard shows the balance after each transaction, and must match the statements produced '
                       'by the core banking system.',
            'architecture': 'Core banking posts transactions with a posting date and a posting sequence number. '
                            'Nightly CDC loads them into a cloud warehouse; a SQL view computes the running balance.',
            'volume': 'Illustrative: tens of millions of transactions a day; many accounts post several '
                      'transactions with the same posting date.',
            'problem': 'Complaints reach customer servicing: the dashboard shows the same balance on two '
                       'consecutive lines, and one intermediate balance from the statement is missing.',
            'symptoms': '<ul><li>Daily reconciliation of end-of-day balances passes.</li><li>Intra-day balances '
                        'differ from statements only for accounts with several postings on one date.</li><li>'
                        'Repeated identical balances on consecutive rows.</li></ul>',
            'impact': 'Customer servicing loses trust in the dashboard; a regulator-facing complaints process '
                      'depends on balances shown to customers being accurate.',
            'investigation': '<ol><li>Reproduce with one account that has two postings on one date.</li><li>Read '
                             'the view: <code>SUM(amount) OVER (PARTITION BY account_id ORDER BY posting_date)</code>, '
                             'with no frame clause.</li><li>Recognise the default RANGE frame: both postings are '
                             'peers and both get the end-of-day total.</li><li>Explain why reconciliation passed: it '
                             'only compared the last balance of each day, which RANGE gets right.</li></ol>',
            'root_cause': 'The window relied on the default frame and ordered by a non-unique column, so peers '
                          'shared a total.',
            'mitigation': 'Hide intra-day balances in the dashboard and show end-of-day balances only, which were '
                          'correct.',
            'solution': 'Order by the posting date and the core system\'s posting sequence, with an explicit ROWS '
                        'frame. Add the posting sequence to the data contract as a required, unique field.',
            'steps': '<ol><li>Confirm with the core banking team that the posting sequence is unique and '
                     'monotonic per account.</li><li>Change the view and add a test with tied dates.</li><li>'
                     'Extend reconciliation to sample intra-day balances against statements.</li><li>Add a lint '
                     'rule: window functions with ORDER BY must state a frame.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Corrected view (adapt names to your schema)',
                     'src': '''CREATE OR REPLACE VIEW account_balance_history AS
SELECT account_id, posting_date, posting_seq, amount,
       SUM(amount) OVER (PARTITION BY account_id
                         ORDER BY posting_date, posting_seq
                         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS balance_after
FROM posted_transaction;'''},
            'alternatives': '<ul><li>Store the balance from the core system on each posting: exact, but needs a '
                            'source change.</li><li>Compute balances in the ingestion pipeline and store them: '
                            'faster to query, harder to correct when late postings arrive.</li></ul>',
            'tradeoffs': 'Computing in a view keeps one definition but recomputes on every query; storing balances '
                         'is fast but must be rebuilt after corrections.',
            'validation': 'Test accounts with ties, reversals and backdated postings; compare a sample of '
                          'statements line by line.',
            'monitoring': 'A daily check that every account\'s last running balance equals its ledger balance, '
                          'plus a sample of intra-day lines.',
            'interview': '"The view used the default frame, which is RANGE up to the current row, and ordered by a '
                         'date that was not unique. Same-day postings were peers and shared the end-of-day total. I '
                         'ordered by the core system\'s posting sequence with an explicit ROWS frame, made the '
                         'sequence part of the data contract and extended reconciliation to intra-day balances."',
        },
        {
            'id': 'sc-flapping-latest',
            'title': 'A "latest customer record" that changes between runs',
            'industry': 'Retail e-commerce',
            'kind': 'Data quality incident',
            'context': 'An online retailer builds its customer dimension from a change data capture (CDC) feed. '
                       'Each run keeps the latest version of every customer.',
            'architecture': 'CDC events land in a lakehouse table; a distributed SQL engine runs '
                            '<code>ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY updated_at DESC)</code> '
                            'and keeps row 1.',
            'volume': 'Illustrative: millions of change events a day; bulk updates from a back-office tool give '
                      'thousands of customers two changes with the same <code>updated_at</code>.',
            'problem': 'Marketing reports that some customers\' email consent flips between "yes" and "no" from '
                       'one day to the next, with no new change from the customer.',
            'symptoms': '<ul><li>Re-running yesterday\'s job on the same input gives a different dimension.</li>'
                        '<li>Affected customers all have two events with identical timestamps.</li></ul>',
            'impact': 'Emails sent to customers who withdrew consent: a privacy and regulatory risk.',
            'investigation': '<ol><li>Run the job twice on the same snapshot and compare: differences confirm '
                             'non-determinism.</li><li>Find duplicate <code>(customer_id, updated_at)</code> pairs.'
                             '</li><li>Find a field that orders them: the CDC log sequence number (LSN).</li></ol>',
            'root_cause': 'ROW_NUMBER ordered by a non-unique column; the distributed engine ordered peers '
                          'differently on each run.',
            'mitigation': 'For the affected customers, apply the most restrictive consent value until the fix is '
                          'deployed.',
            'solution': 'Order by <code>updated_at DESC, lsn DESC</code>. Fail the job if the ordering columns '
                        'are not unique per partition.',
            'steps': '<ol><li>Add the LSN to the landed CDC table.</li><li>Change the deduplication query.</li>'
                     '<li>Add a uniqueness test on <code>(customer_id, updated_at, lsn)</code>.</li><li>Rebuild '
                     'the dimension and re-run consent suppression.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Deterministic deduplication',
                     'src': '''WITH ranked AS (
    SELECT c.*,
           ROW_NUMBER() OVER (PARTITION BY customer_id
                              ORDER BY updated_at DESC, lsn DESC) AS rn
    FROM customer_changes c
)
SELECT * FROM ranked WHERE rn = 1;

-- guard: must return no rows
SELECT customer_id, updated_at, lsn, COUNT(*)
FROM customer_changes
GROUP BY customer_id, updated_at, lsn
HAVING COUNT(*) > 1;'''},
            'alternatives': '<ul><li>MERGE each change in LSN order instead of recomputing: incremental, but '
                            'needs strict ordering of batches.</li><li>Keep full history (SCD Type 2) and pick the '
                            'current row by validity dates.</li></ul>',
            'tradeoffs': 'Recomputing from all changes is simple and self-correcting but costs more as history '
                         'grows; incremental MERGE is cheaper but harder to repair.',
            'validation': 'Run twice on the same input and compare checksums; test with tied timestamps.',
            'monitoring': 'Count of tied timestamps per load; a determinism check in CI on a fixed snapshot.',
            'interview': '"ROW_NUMBER ordered by a timestamp that was not unique, so the engine picked a different '
                         'winner each run. I added the CDC log sequence number as a tie-breaker, added a uniqueness '
                         'test, and made a run-twice comparison part of CI."',
        },
        {
            'id': 'sc-hierarchy-cycle',
            'title': 'A recursive roll-up that never finishes after a reorganisation',
            'industry': 'Telecommunications',
            'kind': 'Production incident',
            'context': 'A telecoms operator reports network incidents rolled up through its organisation: '
                       'technician, team, area, region.',
            'architecture': 'An HR feed loads <code>org_unit(unit_id, parent_id)</code>; a recursive CTE walks '
                            'from each region down to teams to aggregate incidents.',
            'volume': 'Illustrative: a few thousand organisational units, six to eight levels deep.',
            'problem': 'After a reorganisation, the nightly report runs until it is killed; on another engine it '
                       'fails with a recursion limit error.',
            'symptoms': '<ul><li>Recursion depth grows far beyond the organisation\'s real depth.</li><li>Two '
                        'units list each other as parents in the HR feed.</li></ul>',
            'impact': 'No incident report for operations management for two days.',
            'investigation': '<ol><li>Run the CTE with a depth column and stop at depth 20: some paths repeat units.'
                             '</li><li>Find the cycle: unit A\'s parent is B and B\'s parent is A, a mid-reorganisation '
                             'state in the HR system.</li></ol>',
            'root_cause': 'The CTE trusted the hierarchy to be a tree; nothing validated it on load, and the '
                          'recursion had no depth limit or cycle check.',
            'mitigation': 'Run the report with the previous day\'s hierarchy snapshot.',
            'solution': 'Validate the hierarchy on load (single parent, no cycles, bounded depth) and quarantine a '
                        'bad load; add a visited-path check and a depth limit to the CTE.',
            'steps': '<ol><li>Add a load-time check (the query below) that fails the pipeline.</li><li>Keep the '
                     'last valid hierarchy version for reporting.</li><li>Add cycle protection to every recursive '
                     'query that walks the hierarchy.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Cycle detection (PostgreSQL syntax)',
                     'src': '''WITH RECURSIVE walk (unit_id, start_id, path, is_cycle) AS (
    SELECT unit_id, unit_id, ARRAY[unit_id], false FROM org_unit
    UNION ALL
    SELECT o.parent_id, w.start_id, w.path || o.parent_id, o.parent_id = ANY(w.path)
    FROM walk w JOIN org_unit o ON o.unit_id = w.unit_id
    WHERE o.parent_id IS NOT NULL AND NOT w.is_cycle
)
SELECT DISTINCT start_id, path FROM walk WHERE is_cycle;'''},
            'alternatives': '<ul><li>The standard <code>CYCLE</code> clause (PostgreSQL 14 and later).</li><li>'
                            'Store the hierarchy as a closure table or materialised path, validated on write.</li></ul>',
            'tradeoffs': 'A closure table makes reads fast and validation explicit, but needs maintenance on every '
                         'change; recursive CTEs need no extra storage but rely on clean data.',
            'validation': 'Load a hierarchy with a deliberate cycle in a test environment and confirm the pipeline '
                          'stops with a clear error.',
            'monitoring': 'Maximum hierarchy depth per load; count of roots; quarantine alerts.',
            'interview': '"The hierarchy had a cycle from a half-finished reorganisation and the recursive CTE '
                         'trusted it. I validated hierarchies on load, kept the last good version for reporting, and '
                         'added depth limits and cycle checks to recursive queries."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['window', 'basics'], 'format': 'Conceptual',
         'q': 'What is the difference between GROUP BY and a window function? Give an example where you need the '
              'window function.',
         'hint': 'How many rows come out?',
         'solution': 'GROUP BY returns one row per group; a window function returns every input row with a value '
                     'computed from related rows. Showing each transaction with the account\'s running balance, or '
                     'each sale with its share of the day\'s total, needs a window function because the detail rows '
                     'must stay.',
         'why': 'Windows add context to rows without losing them.',
         'alternatives': 'A self-join or a join to an aggregated subquery, which is longer and often slower.',
         'mistakes': 'Using GROUP BY and joining back, then double counting through the join.',
         'interview': 'GROUP BY collapses rows; a window keeps them and adds context.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['ranking', 'ties'], 'format': 'Multiple choice',
         'q': 'Three rows have scores 90, 90 and 80, ordered by score descending. What does RANK() give?',
         'options': ['1, 2, 3', '1, 1, 2', '1, 1, 3', '1, 2, 2'], 'answer': 2,
         'hint': 'RANK leaves gaps after ties.',
         'solution': '1, 1, 3. DENSE_RANK would give 1, 1, 2; ROW_NUMBER 1, 2, 3 in an unspecified order for the tie.',
         'why': 'RANK counts how many rows come before, plus one.',
         'alternatives': 'DENSE_RANK when you need consecutive ranks for "top 3 distinct values".',
         'mistakes': 'Using ROW_NUMBER for "top performers" and dropping a tied row.',
         'interview': 'RANK skips after ties, DENSE_RANK does not, ROW_NUMBER never ties.',
         'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['lag'], 'format': 'SQL',
         'q': 'Using the lab tables, list account A200\'s transactions with the amount of the previous transaction.',
         'hint': 'LAG over the account\'s order.',
         'solution': '''SELECT txn_id, txn_date, amount,
       LAG(amount) OVER (ORDER BY txn_date, txn_id) AS prev_amount
FROM txn
WHERE account_id = 'A200'
ORDER BY txn_date, txn_id;''',
         'output': '''txn_id  txn_date    amount  prev_amount
------  ----------  ------  -----------
     8  2026-01-03    1200         NULL
     9  2026-01-04   -1300         1200
    10  2026-01-06      50        -1300
    11  2026-01-07     100           50
    12  2026-01-10    -900          100
    13  2026-01-15    1000         -900''',
         'why': 'LAG reads one row back in the window order; the first row has no previous row, so NULL.',
         'alternatives': 'LAG(amount, 1, 0) to return 0 instead of NULL.',
         'mistakes': 'Forgetting PARTITION BY when the query covers several accounts.',
         'interview': 'LAG and LEAD read neighbouring rows in the window order and ignore the frame.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['cte'], 'format': 'Conceptual',
         'q': 'Does writing a subquery as a CTE make the query faster?',
         'hint': 'A CTE is a name.',
         'solution': 'Not by itself. Most modern engines treat a non-recursive CTE like a subquery and optimise '
                     'through it; some materialise it, which can help when it is referenced several times and hurt '
                     'when a filter could have been pushed into it. PostgreSQL 12 and later inline single-reference '
                     'CTEs and offer MATERIALIZED and NOT MATERIALIZED. Check the plan.',
         'why': 'Readability and performance are separate questions.',
         'alternatives': 'A temporary table when an expensive intermediate result is reused many times.',
         'mistakes': 'Assuming every engine computes a CTE once and reuses it.',
         'interview': 'CTEs are for readability; whether they are inlined or materialised is engine-specific, so '
                      'I read the plan.',
         'related': ['advanced-sql-data-modelling/execution-plans-query-tuning']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['dedup', 'top-n'], 'format': 'SQL',
         'q': 'Return the latest transaction for each account. Make the result deterministic.',
         'hint': 'ROW_NUMBER in a CTE, filter outside, and break ties.',
         'solution': '''WITH ranked AS (
    SELECT account_id, txn_id, txn_date, amount,
           ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY txn_date DESC, txn_id DESC) AS rn
    FROM txn
)
SELECT account_id, txn_id, txn_date, amount
FROM ranked
WHERE rn = 1
ORDER BY account_id;''',
         'output': '''account_id  txn_id  txn_date    amount
----------  ------  ----------  ------
A100             7  2026-03-02    2500
A200            13  2026-01-15    1000
A300            17  2026-02-28     300
A400            20  2026-02-20     450''',
         'why': 'txn_id is unique, so the ordering identifies one row per account on every run.',
         'alternatives': 'QUALIFY ROW_NUMBER() OVER (...) = 1 on engines that support QUALIFY.',
         'mistakes': 'Ordering by date only: A100 and A300 have same-day transactions, so the winner could change.',
         'interview': 'Latest-record queries need a unique tie-breaker or they are not reproducible.',
         'related': ['#scenarios', 'advanced-sql-data-modelling/slowly-changing-dimensions']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['frame', 'debugging'], 'format': 'Debugging',
         'q': 'A colleague uses LAST_VALUE(amount) OVER (PARTITION BY account_id ORDER BY txn_date) to get each '
              'account\'s final transaction amount, but it returns the current row\'s amount. Why, and how do you fix it?',
         'hint': 'Which rows are in the default frame?',
         'solution': 'The default frame ends at the current row (and its peers), so the "last" value is the current '
                     'one. Use ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING, or FIRST_VALUE with the '
                     'order reversed, and add a tie-breaker.',
         'why': 'FIRST_VALUE and LAST_VALUE use the frame; LAG and LEAD do not.',
         'alternatives': 'FIRST_VALUE(amount) OVER (PARTITION BY account_id ORDER BY txn_date DESC, txn_id DESC).',
         'mistakes': 'Adding the full frame but leaving a non-unique order.',
         'interview': 'LAST_VALUE with the default frame is the current row; I state the frame or reverse the order.',
         'related': ['#concepts']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['window', 'aggregate'], 'format': 'SQL',
         'q': 'Show each account\'s net flow and its percentage of the bank\'s total net flow, in one query.',
         'hint': 'A window over an aggregate.',
         'solution': '''SELECT account_id, SUM(amount) AS net,
       ROUND(100.0 * SUM(amount) / SUM(SUM(amount)) OVER (), 1) AS pct_of_bank
FROM txn
GROUP BY account_id
ORDER BY account_id;''',
         'output': '''account_id  net   pct_of_bank
----------  ----  -----------
A100        2750        40.10
A200         150         2.20
A300        2900        42.30
A400        1050        15.30

(The lab formatter prints floats with two decimals; ROUND(..., 1) returns 40.1 and so on.)''',
         'why': 'Windows are evaluated after GROUP BY, so SUM(SUM(amount)) OVER () totals the grouped sums.',
         'alternatives': 'A CTE with the grouped sums and a second CTE with the total, cross-joined.',
         'mistakes': 'Integer division: 100 * a / b on integer columns truncates in many engines; use 100.0.',
         'interview': 'A window can wrap an aggregate because windows run after grouping.',
         'related': ['#concepts']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['frame', 'rolling'], 'format': 'Conceptual',
         'q': 'You need a 7-day rolling sum of payments per customer, and many customers have no payments on most '
              'days. Should the frame be ROWS BETWEEN 6 PRECEDING AND CURRENT ROW?',
         'hint': 'Does the frame count rows or days?',
         'solution': 'No. ROWS counts the previous six rows, which may span months for sparse data. Use RANGE with '
                     'an interval or a day number (RANGE BETWEEN 6 PRECEDING AND CURRENT ROW over a day number, or '
                     'RANGE BETWEEN INTERVAL \'6 days\' PRECEDING AND CURRENT ROW where the engine supports it), or '
                     'join to a calendar so every day has a row.',
         'why': 'RANGE offsets work on values, so missing days are handled.',
         'alternatives': 'A calendar spine plus ROWS: easy to reason about, more rows to process.',
         'mistakes': 'Testing only with dense data, where ROWS and RANGE agree.',
         'interview': 'For time windows I use RANGE on the time value or a calendar spine; ROWS counts rows.',
         'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['running-total', 'left-join'], 'format': 'SQL',
         'q': 'For every account, return the first date its running balance went below zero, or NULL if it never did.',
         'hint': 'Compute balances in a CTE; keep accounts with no overdraft.',
         'solution': '''WITH bal AS (
    SELECT account_id, txn_date,
           SUM(amount) OVER (PARTITION BY account_id ORDER BY txn_date, txn_id
                             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS balance
    FROM txn
)
SELECT a.account_id, MIN(b.txn_date) AS first_overdrawn
FROM account a
LEFT JOIN bal b ON b.account_id = a.account_id AND b.balance < 0
GROUP BY a.account_id
ORDER BY a.account_id;''',
         'output': '''account_id  first_overdrawn
----------  ---------------
A100        2026-01-20
A200        2026-01-04
A300                   NULL
A400                   NULL''',
         'why': 'The balance filter is in the ON clause, so accounts with no negative balance keep a row with NULL.',
         'alternatives': 'MIN(CASE WHEN balance < 0 THEN txn_date END) grouped from the CTE.',
         'mistakes': 'Putting balance < 0 in WHERE, which turns the LEFT JOIN into an inner join and drops A300 '
                     'and A400.',
         'interview': 'Window in a CTE, then a LEFT JOIN with the condition in ON, so "never" shows as NULL.',
         'related': ['advanced-sql-data-modelling/complex-joins-subqueries']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['recursive', 'hierarchy'], 'format': 'SQL',
         'q': 'Using the lab\'s branch table, list every leaf branch with its full path from the region, '
              'for example "North region > Leeds area > Leeds Central".',
         'hint': 'Build the path in the recursive member; leaves are not anyone\'s parent.',
         'solution': '''WITH RECURSIVE tree (branch_id, name, path, depth) AS (
    SELECT branch_id, name, name, 0 FROM branch WHERE parent_id IS NULL
    UNION ALL
    SELECT b.branch_id, b.name, t.path || ' > ' || b.name, t.depth + 1
    FROM branch b JOIN tree t ON b.parent_id = t.branch_id
    WHERE t.depth < 10
)
SELECT branch_id, depth, path
FROM tree
WHERE branch_id NOT IN (SELECT parent_id FROM branch WHERE parent_id IS NOT NULL)
ORDER BY path;''',
         'output': '''branch_id  depth  path
---------  -----  --------------------------------------------
        3      2  North region > Leeds area > Leeds Central
        4      2  North region > Leeds area > Leeds Headingley
        6      2  North region > York area > York Minster
        8      1  South region > Bristol Harbour''',
         'why': 'Each step appends the child to its parent\'s path; the depth limit protects against cycles.',
         'alternatives': 'NOT EXISTS instead of NOT IN; a stored materialised path column.',
         'mistakes': 'NOT IN against a column containing NULL (the regions\' parent_id) returns no rows at all; '
                     'that is why the subquery filters NULLs.',
         'interview': 'Recursive CTE with the path built in the recursive member, a depth guard, and NOT EXISTS '
                      'or a NULL-safe NOT IN for leaves.',
         'related': ['#lab', 'advanced-sql-data-modelling/complex-joins-subqueries']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['median', 'window'], 'format': 'SQL',
         'q': 'Compute the median debit amount without a MEDIAN or PERCENTILE function.',
         'hint': 'Number the rows and count them in the same window pass.',
         'solution': '''WITH o AS (
    SELECT amount,
           ROW_NUMBER() OVER (ORDER BY amount) AS rn,
           COUNT(*) OVER () AS n
    FROM txn
    WHERE amount < 0
)
SELECT AVG(amount) AS median_debit
FROM o
WHERE rn IN ((n + 1) / 2, (n + 2) / 2);''',
         'output': '''median_debit
------------
     -900.00''',
         'why': 'With integer division, (n+1)/2 and (n+2)/2 are the same middle row when n is odd and the two '
                'middle rows when n is even; AVG handles both.',
         'alternatives': 'PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY amount) where available.',
         'mistakes': 'Using RANK instead of ROW_NUMBER: tied values leave gaps and the middle row can be skipped.',
         'interview': 'ROW_NUMBER plus COUNT over the whole set, take the middle one or two rows and average.',
         'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['determinism', 'distributed'], 'format': 'Scenario',
         'q': 'A daily job keeps one row per order with ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY '
              'event_time DESC). On a distributed engine, a re-run of the same day produces 0.1% different rows. '
              'What is happening and how do you prove it?',
         'hint': 'What decides the order of two rows with the same event_time?',
         'solution': 'Non-deterministic ordering of peers. Prove it by counting (order_id, event_time) pairs with '
                     'more than one row, and by running the job twice on a fixed snapshot and comparing. Fix it '
                     'with a unique tie-breaker (an event sequence or ingestion offset) and a uniqueness test.',
         'why': 'Distributed engines read partitions in any order, so ties resolve differently.',
         'alternatives': 'Deduplicate at ingestion with an idempotent MERGE on a unique event ID.',
         'mistakes': 'Blaming the engine or adding ORDER BY to the outer query, which does not change the window.',
         'interview': 'Ties in the window order make ROW_NUMBER non-deterministic; I add a unique tie-breaker and '
                      'test determinism by running twice.',
         'related': ['#scenarios']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['gaps-islands', 'streaks'], 'format': 'SQL',
         'q': 'For each account, find the longest run of consecutive calendar days with at least one transaction.',
         'hint': 'Distinct days first; then day number minus row number is constant within a run.',
         'solution': '''WITH days AS (
    SELECT DISTINCT account_id, day_no FROM txn
), islands AS (
    SELECT account_id, day_no,
           day_no - ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY day_no) AS grp
    FROM days
), runs AS (
    SELECT account_id, COUNT(*) AS run_days FROM islands GROUP BY account_id, grp
)
SELECT account_id, MAX(run_days) AS longest_run_days
FROM runs
GROUP BY account_id
ORDER BY account_id;''',
         'output': '''account_id  longest_run_days
----------  ----------------
A100                       2
A200                       2
A300                       1
A400                       1''',
         'why': 'Consecutive days increase by one, as does the row number, so their difference is constant within '
                'a run and changes after a gap.',
         'alternatives': 'LAG to flag the start of each run, then a running SUM of the flags as the group id.',
         'mistakes': 'Skipping DISTINCT: two transactions on one day break the arithmetic.',
         'interview': 'Gaps and islands: value minus row number labels each run; group by the label.',
         'related': ['#diagrams']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['architecture', 'metrics'], 'format': 'Architecture design',
         'q': 'Five dashboards compute "balance at month end" in five slightly different ways. Design a fix that '
              'prevents this from recurring.',
         'hint': 'Where should the window logic live, and what must the source guarantee?',
         'solution': 'Require a unique posting sequence in the data contract; compute the balance history once in '
                     'a tested, governed model (or a semantic-layer metric) with explicit ordering and frames; '
                     'publish month-end balance as a certified metric with an owner; retire the dashboard-level '
                     'calculations; and reconcile the model with the ledger daily.',
         'why': 'Consistency comes from one definition with an owner, not from reviewing each dashboard.',
         'alternatives': 'Store month-end balances from the core system directly when it can provide them.',
         'mistakes': 'Writing a style guide and hoping each team follows it.',
         'interview': 'One governed definition, a source-level ordering guarantee and daily reconciliation.',
         'related': ['advanced-sql-data-modelling/mdm-reference-semantic-layers']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['performance', 'spark'], 'format': 'Open-ended',
         'q': 'A window function partitioned by merchant_id is the slowest stage of a Spark SQL job; one task runs '
              'for an hour while the rest finish in minutes. What is your diagnosis and what options do you have?',
         'hint': 'A window shuffles by its partition key.',
         'solution': 'Partition skew: one merchant has most of the rows, so one task gets them. Confirm with the '
                     'Spark UI task metrics and a count by merchant. Options: compute the hot keys separately (for '
                     'example per day, then combine if the metric allows it), pre-aggregate before the window, '
                     'change the grain of the calculation, or accept a longer run if the SLA allows.',
         'why': 'Window results depend on all rows of a partition, so salting is only possible when the metric '
                'can be split and recombined.',
         'alternatives': 'Move the calculation to an incremental model so each run only processes new rows.',
         'mistakes': 'Adding executors: one task cannot use them.',
         'interview': 'A window shuffles by its partition key, so a hot key becomes one slow task; I split or '
                      'pre-aggregate the hot keys where the metric allows.',
         'related': ['advanced-spark-pyspark/data-skew-production-troubleshooting']},
    ],
    'mistakes': [
        {'title': 'Relying on the default frame',
         'why': 'With ORDER BY, the default is RANGE up to the current row, which includes peers; running totals '
                'repeat and LAST_VALUE returns the current row.',
         'detect': 'Window functions with ORDER BY and no ROWS, RANGE or GROUPS clause; repeated running totals.',
         'instead': 'State the frame every time; use ROWS for running totals with a unique order.',
         'caveat': 'RANGE is correct when peers should be treated together, for example end-of-day totals.'},
        {'title': 'Non-unique window ordering',
         'why': 'ROW_NUMBER, LAG, LEAD and ROWS frames give run-to-run differences when peers exist.',
         'detect': 'Counting duplicate (partition key, order key) pairs; running a job twice on the same input.',
         'instead': 'Add a unique tie-breaker such as a sequence number or primary key.',
         'caveat': 'If true ties should share a rank, use RANK or DENSE_RANK instead of breaking them.'},
        {'title': 'Filtering a window in WHERE, or filtering too early',
         'why': 'Windows run after WHERE, so a window cannot be filtered there; and filtering rows before the window '
                'changes what the window sees (a running balance over only debits is not a balance).',
         'detect': 'Syntax errors, or running totals that do not match the ledger.',
         'instead': 'Compute the window in a CTE over the full set, then filter in the outer query or with QUALIFY.',
         'caveat': 'Filtering partitions out early (whole accounts) is safe and faster.'},
        {'title': 'Recursive CTEs without a guard',
         'why': 'A cycle in the data makes UNION ALL recursion run until the engine stops it.',
         'detect': 'Depth far beyond the real hierarchy; recursion limit errors.',
         'instead': 'Validate hierarchies on load; add a depth limit or a visited-path check; use CYCLE where '
                    'supported.',
         'caveat': 'Graphs that legitimately contain cycles (networks, routes) need visited-path logic, not only '
                   'a depth limit.'},
        {'title': 'NOT IN against a nullable column',
         'why': 'x NOT IN (..., NULL) is never true, so the query returns no rows.',
         'detect': 'An anti-join that unexpectedly returns nothing.',
         'instead': 'NOT EXISTS, or filter NULLs out of the subquery.',
         'caveat': 'NOT IN is fine when the column is declared NOT NULL.'},
    ],
    'decision': {
        'intro': 'Which construct to reach for, by question.',
        'rows': [
            ('One row per group (latest, largest)', 'ROW_NUMBER with a unique tie-breaker, filtered outside',
             'Exactly one winner, reproducibly.'),
            ('All rows sharing first place', 'RANK() = 1', 'Keeps true ties.'),
            ('Change since the previous period', 'LAG over the period order', 'Reads the neighbour; no self-join.'),
            ('Running total', 'SUM with ROWS UNBOUNDED PRECEDING and a unique order', 'One value per row.'),
            ('Rolling time window on sparse data', 'RANGE with a time or day offset, or a calendar spine',
             'Counts time, not rows.'),
            ('Streaks, episodes, sessions', 'Gaps and islands with two row numbers or LAG plus running SUM',
             'Labels each run.'),
            ('Hierarchy roll-up', 'Recursive CTE with depth and cycle guards, or a validated closure table',
             'Walks arbitrary depth safely.'),
            ('Intermediate result reused many times', 'Read the plan; consider a materialised CTE or temp table',
             'Avoid recomputation.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'In logical query order, when are window functions evaluated?',
             'options': ['Before WHERE', 'After WHERE but before GROUP BY', 'After GROUP BY and HAVING, before '
                         'ORDER BY', 'After ORDER BY and LIMIT'], 'answer': 2,
             'explain': 'Which is why they cannot be filtered in WHERE and can wrap aggregates.',
             'topic': 'Query processing order'},
            {'q': 'With ORDER BY and no frame clause, what is the standard default frame?',
             'options': ['ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW',
                         'RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW', 'The whole partition',
                         'The current row only'], 'answer': 1,
             'explain': 'RANGE includes the current row\'s peers.', 'topic': 'Frames'},
            {'q': 'Which function ignores the window frame?',
             'options': ['LAST_VALUE', 'SUM', 'LAG', 'FIRST_VALUE'], 'answer': 2,
             'explain': 'LAG and LEAD use row offsets in the window order, not the frame.', 'topic': 'Offsets'},
            {'q': 'In the lab, why does txn 2 have the same default_frame value as txn 3?',
             'options': ['They have the same amount', 'They share a txn_date, so they are peers',
                         'txn_id is not unique', 'SQLite rounds sums'], 'answer': 1,
             'explain': 'The default RANGE frame includes all peers.', 'topic': 'Lab'},
            {'q': 'What does a recursive CTE\'s recursive member see on each iteration?',
             'options': ['All rows produced so far', 'Only the rows produced by the previous iteration',
                         'The anchor rows only', 'The whole base table'], 'answer': 1,
             'explain': 'Each step works on the previous step\'s new rows until none are produced.',
             'topic': 'Recursive CTEs'},
            {'q': 'Which expression labels runs of consecutive days per account?',
             'options': ['day_no - ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY day_no)',
                         'RANK() OVER (ORDER BY day_no)', 'COUNT(*) OVER (PARTITION BY day_no)',
                         'LEAD(day_no) OVER ()'], 'answer': 0,
             'explain': 'The difference is constant within a run.', 'topic': 'Gaps and islands'},
            {'q': 'A 7-day rolling sum over sparse daily data should use:',
             'options': ['ROWS 6 PRECEDING', 'RANGE with a 6-day offset on the date or day number',
                         'GROUPS 6 PRECEDING', 'No frame'], 'answer': 1,
             'explain': 'RANGE offsets work on values, so missing days are not counted.', 'topic': 'Rolling windows'},
        ],
        'assignment': '<p>Extend the lab bank with a <code>card_auth</code> table (authorisations with a timestamp, '
                      'merchant and amount) of at least 30 rows that you invent. Write and test: (1) sessions of '
                      'card use per account, where a gap of more than 30 minutes starts a new session; (2) the '
                      'top two merchants by spend per account, keeping ties; (3) a 24-hour rolling spend per account '
                      'that flags any total above a limit. Include a test for each that computes the answer in plain '
                      'Python, as <code>test_queries.py</code> does.</p>',
        'scoring': '<p>Quiz: one point each (7). Assignment: sessions 3, ranking with ties 2, rolling window 3, '
                   'tests 2. Pass: 5 of 7 and 7 of 10.</p>',
        'pass_mark': 5,
    },
    'revision': {
        'notes': ['Windows keep rows; GROUP BY collapses them.', 'OVER = PARTITION BY + ORDER BY + frame.',
                  'Default frame with ORDER BY is RANGE up to the current row, including peers.',
                  'Always add a unique tie-breaker to window ordering.',
                  'Windows run after GROUP BY and HAVING; filter them in an outer query or with QUALIFY.',
                  'Gaps and islands: value minus row number labels a run.',
                  'Recursive CTEs need depth and cycle guards.'],
        'terms': [('CTE', 'Common table expression: a named subquery in a WITH clause.'),
                  ('Partition', 'The set of rows a window function computes over for each row.'),
                  ('Frame', 'The subset of the ordered partition used by aggregate and value functions.'),
                  ('Peers', 'Rows with equal ORDER BY values in a window.'),
                  ('Gaps and islands', 'A family of problems that group consecutive rows sharing a state.'),
                  ('Anchor and recursive member', 'The two parts of a recursive CTE: the start rows and the step.')],
        'configs': [('ROWS', 'Physical rows', 'Running totals with a unique order'),
                    ('RANGE n PRECEDING', 'Values within n of the current row', 'Time windows on sparse data'),
                    ('GROUPS n PRECEDING', 'n peer groups', 'Windows over distinct values'),
                    ('MATERIALIZED (PostgreSQL 12+)', 'Forces a CTE to be computed once', 'Reused expensive CTEs'),
                    ('OPTION (MAXRECURSION n) (SQL Server)', 'Recursion limit, default 100', 'Deep hierarchies'),
                    ('QUALIFY', 'Filters on window results', 'Snowflake, BigQuery, Databricks SQL, DuckDB')],
        'practices': ['State the frame explicitly.', 'Break ties with a unique column.',
                      'Test with ties, gaps, NULLs and duplicates.', 'Run deduplication twice and compare.',
                      'Validate hierarchies on load.', 'Read the plan before assuming CTE behaviour.'],
        'talking': ['A window adds context to a row without losing the row.',
                    'If the order is not unique, the result is not reproducible.',
                    'The default frame is the most common source of wrong running totals.',
                    'A recursive query is only as safe as the hierarchy it walks.'],
    },
    'references': [
        {'title': 'PostgreSQL documentation: Window Functions (tutorial and syntax)',
         'url': 'https://www.postgresql.org/docs/current/tutorial-window.html', 'version': 'PostgreSQL 17',
         'note': 'Partitions, ordering and frames, including the default frame.'},
        {'title': 'PostgreSQL documentation: WITH Queries (Common Table Expressions)',
         'url': 'https://www.postgresql.org/docs/current/queries-with.html', 'version': 'PostgreSQL 17',
         'note': 'Recursive queries, SEARCH and CYCLE, and CTE materialisation.'},
        {'title': 'SQLite documentation: Window Functions', 'url': 'https://www.sqlite.org/windowfunctions.html',
         'version': 'SQLite 3.28 and later', 'note': 'Frame types and the functions used in the lab.'},
        {'title': 'SQLite documentation: The WITH Clause', 'url': 'https://www.sqlite.org/lang_with.html',
         'version': 'SQLite 3.8.3 and later', 'note': 'Recursive CTE semantics used in the lab.'},
        {'title': 'Snowflake documentation: QUALIFY', 'url': 'https://docs.snowflake.com/en/sql-reference/constructs/qualify',
         'version': 'Current', 'note': 'Filtering on window function results without a subquery.'},
    ],
}
