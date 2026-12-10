"""Chapter: Complex joins, correlated subqueries and anti-join patterns (Module 1, Advanced SQL and Enterprise Data
Modelling).

Written from the PostgreSQL and SQLite documentation. Join semantics are standard SQL; engine differences are named.
Lab code: tools/course_code/sql_joins, run by tools/test_course_code.py with Python's built-in SQLite.
"""

CHAPTER = {
    'slug': 'complex-joins-subqueries',
    'title': 'Complex Joins, Correlated Subqueries and Anti-Join Patterns',
    'description': 'Join without double counting or lost rows: fan-out, outer-join filters, semi- and anti-joins, '
                   'NOT IN with NULLs, as-of joins and reconciliation.',
    'level': 'I',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Standard SQL joins and subqueries. Lab tested with Python 3.10 and its bundled SQLite 3.40 (FULL '
                'OUTER JOIN needs SQLite 3.39 or later); the queries also run on PostgreSQL.',
    'lab_minutes': 50,
    'prerequisites': [
        'INNER and LEFT joins, GROUP BY and basic subqueries.',
        'Some experience of a report whose totals did not match another system.',
    ],
    'objectives': [
        'Predict the number of rows a join returns from the cardinality of its keys, and spot fan-out before it '
        'inflates a total.',
        'Place outer-join conditions correctly in ON or WHERE.',
        'Write semi-joins and anti-joins with EXISTS and NOT EXISTS, and explain why NOT IN fails on NULLs.',
        'Use correlated subqueries where they are clearest, and know how engines execute them.',
        'Write point-in-time (as-of) joins against validity ranges.',
        'Reconcile two systems with a FULL OUTER JOIN that reports every kind of difference.',
    ],
    'why': '<p>Most wrong numbers in data platforms are not caused by bad arithmetic but by joins: a customer '
           'counted three times because they have three loans, a customer lost because a filter turned a LEFT '
           'JOIN into an INNER JOIN, an exclusion list that silently excludes everyone because one value was NULL. '
           'None of these raise an error. They produce plausible numbers that pass a quick look and fail an audit.</p>'
           '<p>Senior engineers are expected to reason about joins by cardinality: before running a query, know '
           'how many rows each join should return and which rows it might drop. This chapter builds that habit '
           'with a small bank whose data has been arranged to trigger each trap.</p>',
    'roles': ['Senior Data Engineer', 'Analytics Engineer', 'BI Developer', 'Data Quality Engineer',
              'Data Architect reviewing reporting logic'],
    'outcomes': [
        'A tested set of queries showing fan-out and its fix, outer-join filters, three anti-join forms, the NOT IN '
        'NULL trap, semi-joins, correlated subqueries, as-of joins, reconciliation and self-joins.',
        'A cardinality checklist to apply to any join before trusting its totals.',
    ],
    'concepts': {
        'simple': '''
<p>A <strong>join</strong> combines rows from two tables where a condition is true. An <strong>INNER JOIN</strong>
keeps only matching pairs. A <strong>LEFT JOIN</strong> keeps every row from the left table and fills the right side
with NULL when nothing matches. A <strong>FULL OUTER JOIN</strong> keeps unmatched rows from both sides.</p>
<p>The <strong>cardinality</strong> of a relationship says how many rows can match: one-to-one, one-to-many or
many-to-many. A join returns one row per matching pair, so joining a customer to their three loans returns three
rows. That is correct, but if you then add up the customer's balance, it is counted three times.</p>
<p>Two questions come up constantly and are not ordinary joins:</p>
<ul>
<li>A <strong>semi-join</strong> asks "which customers have at least one loan?" It should return each customer once,
however many loans they have. Write it with <code>EXISTS</code>.</li>
<li>An <strong>anti-join</strong> asks "which customers have no account?" Write it with <code>NOT EXISTS</code>
or with a LEFT JOIN that keeps rows where the right side is NULL.</li>
</ul>''',
        'intermediate': '''
<p><strong>Fan-out.</strong> If a parent has m rows in one child table and n in another, joining both children to
the parent produces m &times; n rows for that parent. Every measure from the first child is repeated n times and
every measure from the second m times. The fix is to aggregate each child to the parent's grain first, then join
one row to one row. <code>COUNT(DISTINCT ...)</code> hides the symptom for counts but not for sums.</p>
<p><strong>ON versus WHERE in outer joins.</strong> A LEFT JOIN applies its ON condition while matching, then pads
unmatched left rows with NULLs. WHERE runs after the join. A WHERE condition on a right-table column
(<code>WHERE k.result = 'pass'</code>) is false for the NULL-padded rows, so they disappear and the query behaves as
an INNER JOIN. Put conditions that define which right-side rows to match in ON; put conditions that decide which
final rows to keep in WHERE.</p>
<p><strong>NULL and NOT IN.</strong> <code>x NOT IN (a, b, NULL)</code> means <code>x &lt;&gt; a AND x &lt;&gt; b
AND x &lt;&gt; NULL</code>. The last comparison is unknown, so the whole condition is never true and the query
returns nothing. <code>NOT EXISTS</code> does not have this problem, because it asks whether a matching row exists.
</p>
<p><strong>Correlated subqueries</strong> refer to the outer query (<code>WHERE k2.customer_id =
c.customer_id</code>). Logically they run once per outer row. Modern optimisers often rewrite them as joins
(decorrelation), but not always, so check the plan on large tables.</p>''',
        'advanced': '''
<p><strong>How engines execute anti- and semi-joins.</strong> Optimisers recognise EXISTS, NOT EXISTS and often
IN as semi- and anti-joins and run them with hash or merge strategies that stop at the first match. PostgreSQL
shows them as "Hash Semi Join" and "Hash Anti Join" in plans. NOT IN cannot always be turned into an anti-join,
precisely because of its NULL semantics, so it may also be slower. In Spark, the join types are named
<code>left_semi</code> and <code>left_anti</code>.</p>
<p><strong>As-of (point-in-time) joins.</strong> Reference data such as exchange rates, prices and customer
segments changes over time. A fact must be joined to the version valid at the fact's date. With only a
<code>valid_from</code> column, use a correlated MAX, or derive <code>valid_to</code> with
<code>LEAD(valid_from)</code> and join on <code>valid_from &lt;= d AND d &lt; valid_to</code>. Half-open ranges
(inclusive start, exclusive end) never overlap and never leave gaps. Some engines have a dedicated as-of join
(for example DuckDB's <code>ASOF JOIN</code>).</p>
<p><strong>Reconciliation.</strong> A FULL OUTER JOIN on the business key, with a CASE that classifies each row as
matched, different, missing on the left or missing on the right, is the core of every reconciliation between a
source and a warehouse. It finds problems that comparing totals never will: a missing row and an extra row can
cancel out.</p>
<p><strong>Inequality and range joins</strong> (bands, ranges, overlaps) cannot use hash joins, which need
equality. On large tables they can become nested loops; add an equality condition (the currency) wherever
possible, or bucket the range.</p>''',
        'architect': '''
<p>Join problems are model problems in disguise. Each trap in this chapter points to something the data model
should make explicit:</p>
<ol>
<li><strong>Grain must be declared.</strong> If every table states its grain (one row per account per day) and
its keys are enforced or tested, fan-out is visible at design time. Dimensional models make the grain explicit
(see <em>Dimensional modelling: star and snowflake schemas, and fact table grain</em>).</li>
<li><strong>Optional relationships must be known.</strong> Whether a customer always has a KYC check decides
whether a join should be inner or outer. Record optionality in the logical model, and test it.</li>
<li><strong>Time-varying reference data needs validity ranges.</strong> Store <code>valid_from</code> and
<code>valid_to</code> as half-open ranges and test for gaps and overlaps on load; as-of joins then become simple
and correct (see <em>Temporal and bitemporal models</em>).</li>
<li><strong>Reconciliation is a product, not an investigation.</strong> Run row-level reconciliation against the
system of record continuously and publish the result, so that the business trusts the platform because it can see
the evidence.</li>
</ol>''',
    },
    'diagrams': [
        {
            'id': 'fanout',
            'title': 'Fan-out: two one-to-many joins multiply rows',
            'caption': 'Asha has 2 accounts and 3 loans. Joining both to the customer gives 6 rows: each balance '
                       'appears 3 times and each loan twice. Aggregating each child first gives 1 row.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="fo-t fo-d" class="dg">
<title id="fo-t">Fan-out from joining two child tables to one parent</title>
<desc id="fo-d">Customer Asha joins to two accounts and three loans, producing six rows. Summing the balance gives 4500 instead of 1500, and summing loans gives 16000 instead of 8000. Pre-aggregating each child table gives one row with 1500 and 8000.</desc>
<rect class="dg-box" x="10" y="90" width="90" height="40" rx="6"/><text class="dg-txt" x="55" y="115" text-anchor="middle">Asha</text>
<rect class="dg-box" x="150" y="30" width="110" height="30" rx="4"/><text class="dg-txt" x="205" y="50" text-anchor="middle">A1 1000</text>
<rect class="dg-box" x="150" y="68" width="110" height="30" rx="4"/><text class="dg-txt" x="205" y="88" text-anchor="middle">A2 500</text>
<rect class="dg-box" x="150" y="122" width="110" height="30" rx="4"/><text class="dg-txt" x="205" y="142" text-anchor="middle">L1 5000</text>
<rect class="dg-box" x="150" y="160" width="110" height="30" rx="4"/><text class="dg-txt" x="205" y="180" text-anchor="middle">L2 2000</text>
<rect class="dg-box" x="150" y="198" width="110" height="20" rx="4"/><text class="dg-txt" x="205" y="213" text-anchor="middle">L3 1000</text>
<g class="dg-line"><line x1="100" y1="104" x2="150" y2="45"/><line x1="100" y1="108" x2="150" y2="83"/>
<line x1="100" y1="114" x2="150" y2="137"/><line x1="100" y1="118" x2="150" y2="175"/><line x1="100" y1="122" x2="150" y2="208"/></g>
<rect class="dg-warn" x="300" y="40" width="160" height="80" rx="6"/>
<text class="dg-txt" x="380" y="62" text-anchor="middle">join both: 2 x 3 = 6 rows</text>
<text class="dg-txt" x="380" y="86" text-anchor="middle">balance 4500 (x3)</text>
<text class="dg-txt" x="380" y="108" text-anchor="middle">loans 16000 (x2)</text>
<rect class="dg-acc" x="480" y="40" width="150" height="80" rx="6"/>
<text class="dg-txt" x="555" y="62" text-anchor="middle">aggregate first</text>
<text class="dg-txt" x="555" y="86" text-anchor="middle">balance 1500</text>
<text class="dg-txt" x="555" y="108" text-anchor="middle">loans 8000</text>
<text class="dg-mut" x="300" y="160">Rule: join tables at the same grain,</text>
<text class="dg-mut" x="300" y="180">or aggregate the children to the parent's grain first.</text>
</svg>''',
        },
        {
            'id': 'anti-join-forms',
            'title': 'Three ways to ask "which customers have no X?"',
            'caption': 'NOT EXISTS and LEFT JOIN ... IS NULL agree. NOT IN returns nothing as soon as the subquery '
                       'contains a NULL. Counts are from the lab.',
            'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="aj-t aj-d" class="dg">
<title id="aj-t">Anti-join forms and the NOT IN NULL trap</title>
<desc id="aj-d">For customers who referred nobody, NOT EXISTS returns 3 customers, LEFT JOIN with IS NULL also returns 3, and NOT IN returns 0 because the referred_by column contains NULL values.</desc>
<rect class="dg-acc" x="10" y="20" width="195" height="100" rx="6"/>
<text class="dg-txt" x="107" y="46" text-anchor="middle">NOT EXISTS</text><text class="dg-mut" x="107" y="70" text-anchor="middle">NULL-safe; plans as</text><text class="dg-mut" x="107" y="88" text-anchor="middle">an anti-join</text><text class="dg-txt" x="107" y="110" text-anchor="middle">3 customers</text>
<rect class="dg-acc" x="222" y="20" width="195" height="100" rx="6"/>
<text class="dg-txt" x="319" y="46" text-anchor="middle">LEFT JOIN ... IS NULL</text><text class="dg-mut" x="319" y="70" text-anchor="middle">test a non-null column</text><text class="dg-mut" x="319" y="88" text-anchor="middle">of the right table</text><text class="dg-txt" x="319" y="110" text-anchor="middle">3 customers</text>
<rect class="dg-warn" x="434" y="20" width="195" height="100" rx="6"/>
<text class="dg-txt" x="531" y="46" text-anchor="middle">NOT IN (subquery)</text><text class="dg-mut" x="531" y="70" text-anchor="middle">x &lt;&gt; NULL is unknown,</text><text class="dg-mut" x="531" y="88" text-anchor="middle">so nothing qualifies</text><text class="dg-txt" x="531" y="110" text-anchor="middle">0 customers</text>
<text class="dg-mut" x="10" y="150">referred_by = (NULL, 1, 1, NULL, 4): customers 2, 3 and 5 referred nobody.</text>
<text class="dg-mut" x="10" y="170">NOT IN is safe only when the subquery column is NOT NULL or filtered with IS NOT NULL.</text>
</svg>''',
        },
        {
            'id': 'as-of-join',
            'title': 'An as-of join against half-open validity ranges',
            'caption': 'Each payment takes the rate whose range contains its date. Ranges are [valid_from, '
                       'valid_to), derived with LEAD, so they never overlap or leave gaps.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="ao-t ao-d" class="dg">
<title id="ao-t">Point-in-time join of USD payments to exchange rates</title>
<desc id="ao-d">USD rate 0.79 is valid from 1 January to 15 January, and 0.78 from 15 January onwards. A payment on 14 January uses 0.79; a payment on 20 January uses 0.78.</desc>
<line class="dg-line" x1="20" y1="80" x2="620" y2="80"/>
<rect class="dg-box" x="20" y="50" width="260" height="30" rx="4"/><text class="dg-txt" x="150" y="70" text-anchor="middle">USD 0.79  [01-01, 01-15)</text>
<rect class="dg-acc" x="280" y="50" width="340" height="30" rx="4"/><text class="dg-txt" x="450" y="70" text-anchor="middle">USD 0.78  [01-15, 9999-12-31)</text>
<g class="dg-mut"><text x="20" y="100">01-01</text><text x="268" y="100">01-15</text></g>
<rect class="dg-warn" x="226" y="118" width="96" height="40" rx="4"/><text class="dg-txt" x="274" y="135" text-anchor="middle">pay 4: 01-14</text><text class="dg-mut" x="274" y="151" text-anchor="middle">rate 0.79</text>
<rect class="dg-warn" x="352" y="118" width="96" height="40" rx="4"/><text class="dg-txt" x="400" y="135" text-anchor="middle">pay 2: 01-20</text><text class="dg-mut" x="400" y="151" text-anchor="middle">rate 0.78</text>
<g class="dg-line"><line x1="262" y1="118" x2="262" y2="82"/><line x1="380" y1="118" x2="380" y2="82"/></g>
<text class="dg-mut" x="20" y="30">Join: currency = currency AND valid_from &lt;= paid_on AND paid_on &lt; valid_to</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Reproduce and fix the most common join defects on a small synthetic bank, and build an as-of join '
                'and a row-level reconciliation.',
        'setup': '<p>Python 3.9 or later; nothing to install. The FULL OUTER JOIN query needs SQLite 3.39 or later '
                 '(Python 3.11 and later include it; check with <code>python -c "import sqlite3; '
                 'print(sqlite3.sqlite_version)"</code>). Save the four files in one folder. All data is invented.'
                 '</p>',
        'steps': [
            '<strong>Read the data.</strong> In <code>bank_data.py</code>, Asha has two accounts and three loans; '
            'Dara has no account and no KYC check; <code>referred_by</code> contains NULLs; GBP has no FX rate; the '
            'ledger and warehouse disagree on purpose.',
            '<strong>Fan-out.</strong> Run <code>python run_queries.py</code>. Compare <code>fanout_wrong</code> '
            '(Asha 4500 and 16000) with <code>fanout_fixed</code> (1500 and 8000).',
            '<strong>ON versus WHERE.</strong> <code>left_join_where_vs_on</code>: 3 customers when the filter is in '
            'WHERE, 5 when it is in ON.',
            '<strong>Anti- and semi-joins.</strong> The two anti-join forms agree (Dara). <code>not_in_null_trap'
            '</code> returns 0 with NOT IN and 3 with NOT EXISTS. <code>semi_join</code> returns 4 rows with a '
            'join and 2 customers with EXISTS.',
            '<strong>Correlated subquery and as-of join.</strong> Read <code>latest_kyc_correlated</code> and '
            '<code>as_of_join</code>; check payment 4 (14 January) uses the rate from 1 January.',
            '<strong>Reconciliation.</strong> <code>reconciliation_full_outer</code> classifies every account: one '
            'different, two missing in the ledger, one missing in the warehouse.',
            '<strong>Run the tests.</strong> <code>python -m unittest test_queries.py</code>.',
        ],
        'code': [
            {'title': 'bank_data.py: the synthetic bank', 'lang': 'python', 'status': 'tested',
             'file': 'sql_joins/bank_data.py'},
            {'title': 'queries.sql: the eleven lab queries', 'lang': 'sql', 'status': 'tested',
             'file': 'sql_joins/queries.sql'},
            {'title': 'run_queries.py: runs every query and prints the results', 'lang': 'python', 'status': 'tested',
             'file': 'sql_joins/run_queries.py', 'output': 'sql_joins/run_queries'},
            {'title': 'test_queries.py: checks the answers in plain Python', 'lang': 'python', 'status': 'tested',
             'file': 'sql_joins/test_queries.py'},
        ],
        'verify': '''<ul>
<li><code>fanout_fixed</code> gives Asha 1500 and 8000; <code>fanout_wrong</code> gives 4500 and 16000.</li>
<li>Both anti-join forms return only Dara; NOT IN returns 0 rows, NOT EXISTS 3.</li>
<li>The as-of join converts payment 2 at 0.78 and payment 4 at 0.79; the GBP payment has no rate row but is kept.</li>
<li>Reconciliation: A2 different, A4 and A5 missing in ledger, A6 missing in warehouse.</li>
<li>All six tests pass.</li>
</ul>''',
        'extend': '''<ul>
<li>Rewrite <code>fanout_fixed</code> with correlated subqueries in the SELECT list. Is it clearer? Compare plans
on PostgreSQL with a larger generated dataset.</li>
<li>Add a duplicate FX row for the same currency and date. What happens to the as-of join? Add a check that would
catch it on load.</li>
<li>Extend the reconciliation to tolerate differences below a threshold and to report the total difference.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-exposure-doubled',
            'title': 'Credit exposure report doubles for customers with several products',
            'industry': 'Banking',
            'kind': 'Production incident',
            'context': 'A bank\'s risk team receives a weekly exposure report per customer: total deposits and '
                       'total lending.',
            'architecture': 'A warehouse view joins customer to deposit accounts, loans and credit cards, then '
                            'groups by customer.',
            'volume': 'Illustrative: a few million customers; most have one product, a minority have many.',
            'problem': 'After credit cards were added to the view, total lending for multi-product customers rose '
                       'sharply, triggering exposure limit alerts.',
            'symptoms': '<ul><li>The bank-wide lending total exceeds the general ledger.</li><li>Only customers '
                        'with more than one product type are affected.</li><li>Single-product customers look '
                        'correct, so spot checks passed.</li></ul>',
            'impact': 'False limit breaches escalated to credit officers; a risk report that cannot be reconciled '
                      'to the ledger.',
            'investigation': '<ol><li>Reconcile the report total to the ledger: it is higher.</li><li>Pick one '
                             'affected customer and count rows before grouping: accounts x loans x cards.</li><li>'
                             'Confirm fan-out across three one-to-many joins.</li></ol>',
            'root_cause': 'Three child tables were joined to the same parent before aggregation, so each measure '
                          'was multiplied by the row counts of the other children.',
            'mitigation': 'Withdraw the report version with cards and re-issue the previous version.',
            'solution': 'Aggregate each product table to the customer grain in its own CTE, then join the '
                        'aggregates to the customer. Add a reconciliation test to the ledger.',
            'steps': '<ol><li>Rewrite with one CTE per product.</li><li>Add a test: the sum over customers '
                     'equals the sum over the product table.</li><li>Document the grain of each CTE.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Aggregate to the parent grain first',
                     'src': '''WITH dep AS (SELECT customer_id, SUM(balance) AS deposits FROM deposit_account GROUP BY customer_id),
     lend AS (SELECT customer_id, SUM(outstanding) AS loans FROM loan GROUP BY customer_id),
     card AS (SELECT customer_id, SUM(balance) AS cards FROM card_account GROUP BY customer_id)
SELECT c.customer_id,
       COALESCE(d.deposits, 0) AS deposits,
       COALESCE(l.loans, 0) + COALESCE(k.cards, 0) AS lending
FROM customer c
LEFT JOIN dep d  ON d.customer_id = c.customer_id
LEFT JOIN lend l ON l.customer_id = c.customer_id
LEFT JOIN card k ON k.customer_id = c.customer_id;'''},
            'alternatives': '<ul><li>UNION ALL the product rows with a type column, then aggregate once: '
                            'simple and extensible.</li><li>A customer-level summary table maintained by the '
                            'pipeline.</li></ul>',
            'tradeoffs': 'CTEs per product are explicit but grow with each product; UNION ALL scales better but '
                         'needs aligned columns.',
            'validation': 'Totals per product equal ledger totals; a customer with several of each product is in '
                          'the test data.',
            'monitoring': 'Daily reconciliation of report totals to the ledger, with an alert on any difference.',
            'interview': '"Three one-to-many tables were joined before grouping, so balances were multiplied. I '
                         'aggregated each table to the customer grain first, then joined, and added a ledger '
                         'reconciliation test so the error could not return unnoticed."',
        },
        {
            'id': 'sc-suppression-empty',
            'title': 'A marketing suppression list that suppressed everyone',
            'industry': 'Retail',
            'kind': 'Data quality incident',
            'context': 'A retailer sends a weekly offer email to customers who have not opted out.',
            'architecture': '<code>WHERE customer_id NOT IN (SELECT customer_id FROM opt_out)</code>. The opt-out '
                            'table is fed by a new web form.',
            'volume': 'Illustrative: around a million customers; thousands of opt-outs.',
            'problem': 'One week, no emails were sent at all.',
            'symptoms': '<ul><li>The audience query returns zero rows, with no error.</li><li>The opt-out table '
                        'now contains rows with a NULL customer_id from guest users of the new form.</li></ul>',
            'impact': 'A missed campaign; the opposite failure (sending to opted-out customers) would have been a '
                      'regulatory breach, so the team asked how close they came.',
            'investigation': '<ol><li>Run the subquery: it includes NULL.</li><li>Test <code>1 NOT IN (2, NULL)'
                             '</code>: the result is NULL, not true.</li></ol>',
            'root_cause': 'NOT IN against a nullable column; a new source introduced NULLs.',
            'mitigation': 'Re-run the campaign with NULLs filtered from the subquery.',
            'solution': 'Use NOT EXISTS for all suppression logic; make <code>opt_out.customer_id</code> NOT NULL '
                        'and route guest opt-outs (by email) to a separate, matched table.',
            'steps': '<ol><li>Rewrite with NOT EXISTS.</li><li>Add a NOT NULL constraint or test.</li><li>Add a '
                     'check that the audience size is within an expected range before sending.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'NULL-safe suppression',
                     'src': '''SELECT c.customer_id, c.email
FROM customer c
WHERE c.marketing_consent = TRUE
  AND NOT EXISTS (SELECT 1 FROM opt_out o WHERE o.customer_id = c.customer_id)
  AND NOT EXISTS (SELECT 1 FROM opt_out_email e WHERE e.email = c.email);'''},
            'alternatives': '<ul><li>LEFT JOIN ... WHERE o.customer_id IS NULL.</li><li>NOT IN with '
                            '<code>WHERE customer_id IS NOT NULL</code> in the subquery.</li></ul>',
            'tradeoffs': 'All three are correct once NULLs are handled; NOT EXISTS stays correct if the schema '
                         'changes, which is why it is the safer default.',
            'validation': 'A test with a NULL in the suppression table; audience size checks.',
            'monitoring': 'Alert when the audience falls outside a band around last week\'s size.',
            'interview': '"NOT IN returns nothing if the subquery contains a NULL, and a new source added NULLs. '
                         'I switched to NOT EXISTS, made the key non-nullable and added an audience-size check '
                         'before sending."',
        },
        {
            'id': 'sc-fx-wrong-rate',
            'title': 'Revenue converted at the wrong exchange rate',
            'industry': 'Travel and e-commerce',
            'kind': 'Data correctness',
            'context': 'An online travel company reports revenue in GBP from bookings in many currencies.',
            'architecture': 'A daily FX table with <code>rate_date</code>; bookings joined on '
                            '<code>booking_date = rate_date</code>.',
            'volume': 'Illustrative: hundreds of thousands of bookings a day in about 40 currencies.',
            'problem': 'Weekend and holiday bookings are missing from GBP revenue, and finance\'s figures differ '
                       'from the warehouse.',
            'symptoms': '<ul><li>Bookings on dates without a published rate drop out of an inner join.</li>'
                        '<li>When changed to a LEFT JOIN, they appear with NULL revenue.</li></ul>',
            'impact': 'Revenue under-reported; a reconciliation gap every Monday.',
            'investigation': '<ol><li>Count bookings by whether a rate matched: gaps line up with non-publishing '
                             'days.</li><li>Ask finance for the policy: use the latest published rate on or before '
                             'the booking date.</li></ol>',
            'root_cause': 'An equality join was used where the business rule is a point-in-time (as-of) lookup.',
            'mitigation': 'Re-run the affected days with the previous business day\'s rate.',
            'solution': 'Derive <code>valid_to</code> with LEAD and join on a half-open range; test that ranges '
                        'have no gaps or overlaps per currency.',
            'steps': '<ol><li>Build an FX validity view.</li><li>Replace the equality join.</li><li>Add range '
                     'tests.</li><li>Reconcile a month with finance.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'FX validity view',
                     'src': '''CREATE VIEW fx_validity AS
SELECT currency, rate_date AS valid_from,
       LEAD(rate_date, 1, DATE '9999-12-31') OVER (PARTITION BY currency ORDER BY rate_date) AS valid_to,
       rate_to_gbp
FROM fx_rate;
-- join: b.currency = f.currency AND b.booking_date >= f.valid_from AND b.booking_date < f.valid_to'''},
            'alternatives': '<ul><li>Fill rates for every calendar day in the pipeline, then use an equality '
                            'join.</li><li>An engine\'s native as-of join where available.</li></ul>',
            'tradeoffs': 'A filled calendar table is simple to join but larger and hides the source\'s gaps; '
                         'ranges are compact but need range-join performance care.',
            'validation': 'Every booking gets exactly one rate; monthly total matches finance.',
            'monitoring': 'Count of bookings without a rate (should be zero); range gap and overlap checks.',
            'interview': '"The rule was point-in-time but the join was on equal dates, so bookings on days without '
                         'a rate dropped out. I built half-open validity ranges with LEAD and joined on the range, '
                         'with tests that each booking matches exactly one rate."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['left-join', 'count'], 'format': 'SQL',
         'q': 'List every customer with their number of accounts, including customers with none.',
         'hint': 'LEFT JOIN, and count a column from the right table.',
         'solution': '''SELECT c.name, COUNT(a.account_id) AS accounts
FROM customer c
LEFT JOIN account a ON a.customer_id = c.customer_id
GROUP BY c.customer_id, c.name
ORDER BY c.customer_id;''',
         'output': '''name  accounts
----  --------
Asha         2
Ben          1
Chen         1
Dara         0
Eli          1''',
         'why': 'COUNT(column) ignores NULLs, so a customer with no match counts 0.',
         'alternatives': 'A correlated COUNT subquery in the SELECT list.',
         'mistakes': 'COUNT(*) gives Dara 1, because the NULL-padded row is still a row.',
         'interview': 'LEFT JOIN plus COUNT of a right-side column, so unmatched rows count zero.',
         'related': ['#lab']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['null', 'not-in'], 'format': 'Multiple choice',
         'q': 'What does SELECT 1 WHERE 3 NOT IN (1, 2, NULL) return?',
         'options': ['One row', 'No rows', 'An error', 'NULL'], 'answer': 1,
         'hint': 'Expand NOT IN into comparisons joined by AND.',
         'solution': '3 <> NULL is unknown, so the AND is unknown and the row is filtered out.',
         'why': 'WHERE keeps only rows where the condition is true.',
         'alternatives': 'NOT EXISTS against a table avoids the problem.',
         'mistakes': 'Expecting NULLs in a list to be ignored.',
         'interview': 'NOT IN with a NULL in the list is never true.',
         'related': ['#diagrams']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['semi-join'], 'format': 'Conceptual',
         'q': 'Why can "customers with at least one loan" written as an INNER JOIN return duplicates, and what '
              'should you write instead?',
         'hint': 'How many rows does a customer with three loans produce?',
         'solution': 'A join returns one row per matching loan, so a customer with three loans appears three '
                     'times. Use WHERE EXISTS (SELECT 1 FROM loan ...), which returns each customer once.',
         'why': 'EXISTS asks whether a match exists, not how many.',
         'alternatives': 'IN (SELECT customer_id FROM loan); SELECT DISTINCT after the join, which hides the '
                         'intent and does extra work.',
         'mistakes': 'Adding DISTINCT to every query that "has duplicates".',
         'interview': 'For existence I write a semi-join with EXISTS, not a join plus DISTINCT.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['outer-join'], 'format': 'Conceptual',
         'q': 'A LEFT JOIN query with WHERE right_table.status = \'active\' returns fewer rows than the left table. '
              'Why?',
         'hint': 'What is status in an unmatched row?',
         'solution': 'Unmatched left rows have NULL in every right-side column. NULL = \'active\' is not true, so '
                     'WHERE removes them and the query behaves like an inner join. Move the condition into ON if '
                     'the intent is to match only active rows.',
         'why': 'ON decides what matches; WHERE filters the joined result.',
         'alternatives': 'WHERE status = \'active\' OR right_key IS NULL, which is harder to read.',
         'mistakes': 'Assuming the optimiser will "keep" the outer rows.',
         'interview': 'Right-table filters in WHERE turn a LEFT JOIN into an inner join.',
         'related': ['#concepts']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['correlated', 'outer-join'], 'format': 'SQL',
         'q': 'List customers who need KYC attention: their latest check did not pass, or they have never been '
              'checked.',
         'hint': 'Find each customer\'s latest check, then LEFT JOIN customers to it.',
         'solution': '''WITH latest AS (
    SELECT k.customer_id, k.result
    FROM kyc_check k
    WHERE k.checked_on = (SELECT MAX(k2.checked_on) FROM kyc_check k2
                          WHERE k2.customer_id = k.customer_id)
)
SELECT c.name, COALESCE(l.result, 'no check') AS kyc_status
FROM customer c
LEFT JOIN latest l ON l.customer_id = c.customer_id
WHERE l.result IS NULL OR l.result <> 'pass'
ORDER BY c.name;''',
         'output': '''name  kyc_status
----  ----------
Dara  no check
Eli   fail''',
         'why': 'The WHERE explicitly keeps the unmatched rows (result IS NULL), so the outer join\'s purpose is '
                'preserved.',
         'alternatives': 'ROW_NUMBER over checks per customer instead of the correlated MAX.',
         'mistakes': 'Writing only WHERE l.result <> \'pass\', which drops Dara.',
         'interview': 'Latest record per customer, LEFT JOIN, and an explicit IS NULL branch for "never".',
         'related': ['advanced-sql-data-modelling/analytical-sql-ctes-windows']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['fan-out'], 'format': 'Debugging',
         'q': 'A report joins orders, order_lines and shipments on order_id and sums line_amount. Totals are too '
              'high for orders shipped in several parcels. Explain and fix.',
         'hint': 'Count rows per order after the join.',
         'solution': 'order_lines and shipments are both one-to-many from orders, so each line is repeated once per '
                     'shipment. Aggregate lines and shipments to the order grain separately, then join, or remove '
                     'shipments from the query if no shipment column is needed.',
         'why': 'Sibling one-to-many joins multiply.',
         'alternatives': 'A shipment summary (count, last date) per order joined to the line totals.',
         'mistakes': 'SUM(DISTINCT line_amount), which drops lines with equal amounts.',
         'interview': 'Sibling one-to-many joins fan out; I aggregate each child to the parent grain first.',
         'related': ['#scenarios']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['anti-join', 'performance'], 'format': 'Conceptual',
         'q': 'Compare NOT EXISTS, LEFT JOIN ... IS NULL and NOT IN for an anti-join, on correctness and on how '
              'optimisers treat them.',
         'hint': 'One of them has different semantics.',
         'solution': 'NOT EXISTS and LEFT JOIN ... IS NULL (testing a non-nullable right column) are equivalent and '
                     'usually planned as the same anti-join. NOT IN differs when the subquery can return NULL: it '
                     'returns no rows; and because of that, optimisers cannot always plan it as an anti-join.',
         'why': 'Semantics drive what the optimiser may rewrite.',
         'alternatives': 'EXCEPT for set difference on whole rows.',
         'mistakes': 'Testing IS NULL on a right-side column that can itself be NULL.',
         'interview': 'NOT EXISTS by default; LEFT JOIN IS NULL is equivalent; NOT IN only on NOT NULL columns.',
         'related': ['#diagrams']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['self-join'], 'format': 'Conceptual',
         'q': 'How do you list each pair of joint account holders once, rather than twice (A-B and B-A)?',
         'hint': 'Join the holder table to itself on account, with a condition on the two IDs.',
         'solution': 'Self-join holders h1 and h2 on account_id with h1.customer_id < h2.customer_id. The inequality '
                     'removes self-pairs and keeps one ordering of each pair.',
         'why': 'Ordering the pair makes it unique.',
         'alternatives': 'Aggregate holders into a list per account.',
         'mistakes': 'Using <> instead of <, which returns each pair twice.',
         'interview': 'Self-join with a strict inequality on the IDs.',
         'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['exists', 'not-exists'], 'format': 'SQL',
         'q': 'Find customers who have a loan but no account with a positive balance.',
         'hint': 'One EXISTS and one NOT EXISTS.',
         'solution': '''SELECT c.name
FROM customer c
WHERE EXISTS (SELECT 1 FROM loan l WHERE l.customer_id = c.customer_id)
  AND NOT EXISTS (SELECT 1 FROM account a WHERE a.customer_id = c.customer_id AND a.balance > 0)
ORDER BY c.name;''',
         'output': '''name
----
Chen''',
         'why': 'Each condition is a set question; combining them with AND reads exactly as the requirement.',
         'alternatives': 'Aggregate per customer with conditional counts and HAVING.',
         'mistakes': 'Joining to account and filtering balance <= 0, which keeps customers who also have a '
                     'positive account.',
         'interview': 'Existence questions are semi- and anti-joins; I compose them with AND.',
         'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['as-of', 'lead'], 'format': 'SQL',
         'q': 'Convert payments to GBP using validity ranges derived with LEAD instead of a correlated MAX.',
         'hint': 'Build valid_to per currency, then join on a half-open range.',
         'solution': '''WITH rates AS (
    SELECT currency, valid_from, rate_to_gbp,
           LEAD(valid_from, 1, '9999-12-31') OVER (PARTITION BY currency ORDER BY valid_from) AS valid_to
    FROM fx_rate
)
SELECT p.payment_id, p.currency, p.amount, r.rate_to_gbp, ROUND(p.amount * r.rate_to_gbp, 2) AS amount_gbp
FROM payment p
JOIN rates r ON r.currency = p.currency
            AND p.paid_on >= r.valid_from AND p.paid_on < r.valid_to
ORDER BY p.payment_id;''',
         'output': '''payment_id  currency  amount  rate_to_gbp  amount_gbp
----------  --------  ------  -----------  ----------
         1  EUR          100         0.86       86.00
         2  USD          200         0.78      156.00
         3  EUR           50         0.85       42.50
         4  USD           10         0.79        7.90''',
         'why': 'Half-open ranges match each date to exactly one rate. The GBP payment drops out because the '
                'join is inner and GBP has no rate row: decide whether that is a rule or a defect.',
         'alternatives': 'The correlated MAX in the lab, or a native as-of join.',
         'mistakes': 'Using BETWEEN valid_from AND valid_to, which matches two rows on the boundary date.',
         'interview': 'LEAD builds half-open ranges; the range join then matches exactly one version.',
         'related': ['advanced-sql-data-modelling/temporal-bitemporal-late-data']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['reconciliation'], 'format': 'Open-ended',
         'q': 'Totals match between the source and the warehouse, but the business still finds wrong balances. '
              'How is that possible, and what reconciliation would you build?',
         'hint': 'Can two errors cancel?',
         'solution': 'A missing row and an extra row, or an overstatement and an understatement, can cancel in a '
                     'total. Build a row-level FULL OUTER JOIN on the business key that classifies each row as ok, '
                     'different, missing in source or missing in target, and report counts and amounts per class.',
         'why': 'Only row-level comparison shows offsetting errors.',
         'alternatives': 'Hash-based comparison per partition (compare hashes, drill into mismatches) for very '
                         'large tables.',
         'mistakes': 'Reconciling only totals or row counts.',
         'interview': 'Totals can hide offsetting errors; I reconcile by key with a full outer join.',
         'related': ['#lab']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['correlated', 'optimiser'], 'format': 'Conceptual',
         'q': 'A correlated subquery in the SELECT list is fast in development and very slow in production. What '
              'might be happening?',
         'hint': 'Was it decorrelated?',
         'solution': 'The optimiser may execute it once per outer row (a nested loop). With a small table and an '
                     'index it is fast; at production volume or without a supporting index, it repeats a scan per '
                     'row. Read the plan; rewrite as a join to a pre-aggregated CTE or a window, or add an index on '
                     'the correlation column.',
         'why': 'Decorrelation is not guaranteed and depends on the engine and the query shape.',
         'alternatives': 'LATERAL joins (PostgreSQL) for "top N per row" lookups with an index.',
         'mistakes': 'Assuming SQL text order equals execution order.',
         'interview': 'I check whether the subquery is decorrelated and rewrite as a set-based join if not.',
         'related': ['advanced-sql-data-modelling/execution-plans-query-tuning']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['range-join', 'performance'], 'format': 'Architecture design',
         'q': 'You must join 2 billion card transactions to 50 million merchant risk scores that change over time '
              '(valid_from, valid_to), on a distributed engine. How do you make this join efficient?',
         'hint': 'Hash joins need equality.',
         'solution': 'Add the equality key (merchant_id) so the engine can hash-partition both sides; the range '
                     'condition becomes a filter within each merchant. If a merchant has many versions, bucket time '
                     '(for example by month) and add the bucket as an extra equality key after expanding ranges '
                     'across the buckets they cover. Consider a native as-of join where available, and check for '
                     'merchant skew.',
         'why': 'Equality keys enable partitioned joins; ranges alone force nested loops or broadcast.',
         'alternatives': 'Materialise the score on the transaction at ingestion (store the score used).',
         'mistakes': 'A pure range condition without an equality key.',
         'interview': 'Give the engine an equality key to partition on, bucket the time ranges, and watch skew.',
         'related': ['advanced-spark-pyspark/data-skew-production-troubleshooting']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['modelling', 'grain'], 'format': 'Architecture design',
         'q': 'Analysts keep writing queries that fan out across customer, accounts and products. What would you '
              'change in the data model and platform so this stops happening?',
         'hint': 'Make the grain explicit and provide the right tables.',
         'solution': 'Declare and test the grain of every table (unique key tests); publish facts at clear grains '
                     'and customer-level summary tables or semantic-layer metrics for common questions; document '
                     'relationships with cardinality and optionality; add reconciliation tests on published '
                     'metrics.',
         'why': 'Fan-out comes from ambiguous grain; the model should make the safe query the easy one.',
         'alternatives': 'Training alone, which does not scale.',
         'mistakes': 'Fixing each report individually.',
         'interview': 'Declared, tested grain plus governed metrics prevents fan-out at source.',
         'related': ['advanced-sql-data-modelling/dimensional-modelling-grain',
                     'advanced-sql-data-modelling/mdm-reference-semantic-layers']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['null', 'semantics'], 'format': 'Open-ended',
         'q': 'Explain three-valued logic and list three places it changes join or filter results.',
         'hint': 'TRUE, FALSE and UNKNOWN.',
         'solution': 'Comparisons with NULL return UNKNOWN; WHERE and ON keep only TRUE. It affects: NOT IN with '
                     'NULLs (no rows); equality joins on nullable keys (NULL never equals NULL, so NULL keys never '
                     'match); and negated filters (WHERE status <> \'closed\' also drops rows where status is NULL). '
                     'Use IS NULL, IS DISTINCT FROM or COALESCE deliberately.',
         'why': 'Most "missing rows" bugs are three-valued logic.',
         'alternatives': 'Engine-specific null-safe equality (for example <=> in Spark SQL and MySQL).',
         'mistakes': 'Using COALESCE(key, \'\') to join NULL keys, which can match unrelated rows.',
         'interview': 'NULL comparisons are unknown, filters keep only true; I make NULL handling explicit.',
         'related': ['#concepts']},
    ],
    'mistakes': [
        {'title': 'Joining sibling one-to-many tables before aggregating',
         'why': 'Rows multiply, so sums are inflated.',
         'detect': 'Totals exceed the source; row counts per parent equal the product of child counts.',
         'instead': 'Aggregate each child to the parent grain, then join.',
         'caveat': 'If you need child-level detail, keep one child per query.'},
        {'title': 'Filtering the right table of a LEFT JOIN in WHERE',
         'why': 'NULL-padded rows fail the condition and disappear.',
         'detect': 'A LEFT JOIN that returns fewer rows than its left table.',
         'instead': 'Move the condition into ON, or handle IS NULL explicitly.',
         'caveat': 'If you do want only matched rows, write an INNER JOIN so the intent is clear.'},
        {'title': 'NOT IN against a nullable column',
         'why': 'One NULL makes the condition never true.',
         'detect': 'Exclusion queries that return no rows.',
         'instead': 'NOT EXISTS.',
         'caveat': 'NOT IN with a literal list of non-null values is fine.'},
        {'title': 'DISTINCT as a fix for duplicates',
         'why': 'It hides a fan-out instead of fixing it and can merge genuinely different rows.',
         'detect': 'DISTINCT in a query whose grain should already be unique.',
         'instead': 'Find the join that multiplies rows; use EXISTS or pre-aggregation.',
         'caveat': 'DISTINCT is right when deduplication is the requirement.'},
        {'title': 'Equality joins on time-varying reference data',
         'why': 'Facts on dates without an exact match drop out or get NULLs.',
         'detect': 'Missing rows on weekends or holidays.',
         'instead': 'Half-open validity ranges and an as-of join.',
         'caveat': 'If the reference data has a value for every date by contract, equality is fine.'},
    ],
    'decision': {
        'intro': 'Choose the join form by the question asked.',
        'rows': [
            ('Combine detail from parent and one child', 'INNER or LEFT JOIN', 'Grain becomes the child\'s.'),
            ('Totals from several children', 'Aggregate each child, then join', 'Avoids fan-out.'),
            ('"Has at least one"', 'EXISTS (semi-join)', 'One row per parent.'),
            ('"Has none"', 'NOT EXISTS (anti-join)', 'NULL-safe.'),
            ('Value valid at a point in time', 'Range join on [valid_from, valid_to)', 'Exactly one version.'),
            ('Compare two systems', 'FULL OUTER JOIN with status CASE', 'Finds every kind of difference.'),
            ('Per-row lookup of top N', 'LATERAL join or window in a CTE', 'Set-based and indexable.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'A customer has 2 accounts and 3 loans. How many rows does joining both to the customer produce?',
             'options': ['5', '6', '3', '2'], 'answer': 1, 'explain': '2 x 3 = 6.', 'topic': 'Fan-out'},
            {'q': 'Which anti-join form returns no rows if the subquery contains a NULL?',
             'options': ['NOT EXISTS', 'LEFT JOIN ... IS NULL', 'NOT IN', 'EXCEPT'], 'answer': 2,
             'explain': 'x <> NULL is unknown.', 'topic': 'Anti-joins'},
            {'q': 'Where should a condition that selects which right-side rows to match go in a LEFT JOIN?',
             'options': ['WHERE', 'ON', 'HAVING', 'GROUP BY'], 'answer': 1,
             'explain': 'ON decides matching; WHERE filters the result.', 'topic': 'Outer joins'},
            {'q': 'Which range form guarantees each date matches exactly one version?',
             'options': ['[valid_from, valid_to] inclusive', '[valid_from, valid_to) half-open',
                         '(valid_from, valid_to) open', 'valid_from only'], 'answer': 1,
             'explain': 'Half-open ranges neither overlap nor leave gaps.', 'topic': 'As-of joins'},
            {'q': 'In the lab, how many rows does the reconciliation flag as missing in the ledger?',
             'options': ['0', '1', '2', '3'], 'answer': 2, 'explain': 'A4 and A5.', 'topic': 'Lab'},
            {'q': 'Why does a correlated subquery sometimes perform badly?',
             'options': ['It is not allowed in SELECT', 'It may run once per outer row if not decorrelated',
                         'It always scans twice', 'It cannot use indexes'], 'answer': 1,
             'explain': 'Decorrelation is engine- and shape-dependent.', 'topic': 'Correlated subqueries'},
        ],
        'assignment': '<p>Add an <code>insurance_policy</code> table (customer_id, premium) and a <code>'
                      'customer_segment</code> table with validity ranges to the lab. Write and test: (1) a '
                      'customer summary of balances, loans and premiums without fan-out; (2) customers with a policy '
                      'but no account; (3) premiums by the segment valid on each policy\'s start date; (4) a '
                      'reconciliation of your summary against per-table totals.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: no fan-out 3, anti-join 2, as-of join 3, '
                   'reconciliation 2. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Predict row counts from cardinality before trusting totals.',
                  'Sibling one-to-many joins multiply; aggregate first.',
                  'Right-table filters in WHERE cancel a LEFT JOIN.',
                  'EXISTS for "has any", NOT EXISTS for "has none".',
                  'NOT IN fails on NULLs.', 'Half-open ranges for as-of joins.',
                  'Reconcile by key, not by total.'],
        'terms': [('Cardinality', 'How many rows on one side can match a row on the other.'),
                  ('Fan-out', 'Row multiplication from joining several one-to-many relationships.'),
                  ('Semi-join', 'Returns left rows that have at least one match, once each.'),
                  ('Anti-join', 'Returns left rows that have no match.'),
                  ('Correlated subquery', 'A subquery that refers to the outer query\'s row.'),
                  ('As-of join', 'A join to the version of reference data valid at a point in time.')],
        'configs': [('EXISTS / NOT EXISTS', 'Semi- and anti-join', 'All engines'),
                    ('left_semi / left_anti', 'Join types in Spark', 'DataFrame API and SQL'),
                    ('FULL OUTER JOIN', 'Keeps unmatched rows from both sides', 'SQLite 3.39+'),
                    ('LATERAL', 'Per-row subquery in FROM', 'PostgreSQL, others'),
                    ('ASOF JOIN', 'Native point-in-time join', 'DuckDB and some others')],
        'practices': ['State the grain of every CTE.', 'Prefer NOT EXISTS.', 'Test with NULLs and missing '
                      'matches.', 'Reconcile row by row.', 'Add an equality key to range joins.'],
        'talking': ['Wrong totals are usually joins, not arithmetic.', 'DISTINCT hides fan-out; it does not fix it.',
                    'NOT IN plus one NULL equals no rows.'],
    },
    'references': [
        {'title': 'PostgreSQL documentation: Table Expressions (joined tables, LATERAL)',
         'url': 'https://www.postgresql.org/docs/current/queries-table-expressions.html', 'version': 'PostgreSQL 17',
         'note': 'Join types, ON versus WHERE, LATERAL.'},
        {'title': 'PostgreSQL documentation: Subquery Expressions (EXISTS, IN, NOT IN)',
         'url': 'https://www.postgresql.org/docs/current/functions-subquery.html', 'version': 'PostgreSQL 17',
         'note': 'Including the NULL behaviour of NOT IN.'},
        {'title': 'SQLite documentation: SELECT (join operators)', 'url': 'https://www.sqlite.org/lang_select.html',
         'version': 'SQLite 3.39 and later', 'note': 'RIGHT and FULL OUTER JOIN support.'},
        {'title': 'Apache Spark documentation: JOIN (semi and anti joins)',
         'url': 'https://spark.apache.org/docs/latest/sql-ref-syntax-qry-select-join.html', 'version': 'Spark 3.5',
         'note': 'LEFT SEMI and LEFT ANTI join syntax.'},
    ],
}
