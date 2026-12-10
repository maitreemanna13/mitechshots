"""Chapter: Case study: a banking transaction and risk reporting model (Module 1, Advanced SQL and Enterprise
Data Modelling).

An original, invented case study that applies the module's patterns; no real institution is described.
Lab code: tools/course_code/bank_case, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'enterprise-modelling-case-study',
    'title': 'Case Study: A Banking Transaction and Risk Reporting Model',
    'description': 'Design and build a bank\'s transaction, daily balance and credit exposure model end to end: '
                   'bus matrix, grains, Type 2 ratings, FX and reconciliation.',
    'level': 'E',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Standard SQL. Lab tested with Python 3.10 and its bundled SQLite 3.40 (recursive CTEs and window '
                'functions).',
    'lab_minutes': 90,
    'prerequisites': [
        'All earlier chapters of this module, especially grain, fact table types, conformed dimensions and SCDs.',
    ],
    'objectives': [
        'Turn reporting requirements into a bus matrix, grains and conformed dimensions.',
        'Build a transaction fact and a daily balance periodic snapshot that reconcile exactly.',
        'Attach Type 2 customer ratings and as-of FX rates by date, and report exposure as was.',
        'Handle semi-additive balances correctly.',
        'Present the design and its trade-offs as you would in an architecture review or interview.',
    ],
    'why': '<p>Each chapter so far isolated one technique. Real designs combine them, and the hard part is the '
           'combination: choosing grains that reconcile with each other, deciding which dimensions are shared, '
           'getting history and currency conversion right on the same row, and proving the numbers add up.</p>'
           '<p>Banking is a good test because its requirements are strict: balances must reconcile to transactions to '
           'the penny, risk must be reported as it was on the reporting date, and currencies mix. This chapter works '
           'through an invented bank\'s requirements to a tested model. It is also the shape of a common senior '
           'interview question: "design the data model for a bank\'s reporting".</p>',
    'roles': ['Data Architect', 'Principal Data Engineer', 'Data Modeller', 'Analytics Engineering Lead'],
    'outcomes': [
        'A tested model: 31 dates, 4 customer versions, 4 accounts, 7 transactions, 124 daily balance rows.',
        'Exact reconciliation of closing balances to opening plus movements for every account.',
        'A credit exposure report whose rating migration between 15 and 31 January is visible and explained.',
    ],
    'concepts': {
        'simple': '''
<p><strong>The brief</strong> (invented): a retail bank wants three things.</p>
<ol>
<li><strong>Transactions:</strong> every posting, analysable by date, customer, account, currency and type.</li>
<li><strong>Daily balances:</strong> every account's end-of-day balance, including days without activity, for
average balance and month-end reporting.</li>
<li><strong>Credit exposure:</strong> loan exposure in pounds by customer rating, as the rating stood on the
reporting date.</li>
</ol>
<p>The design maps each requirement to a business process with its own fact table, and shares (conforms) the
dimensions between them: date, customer, account and currency. A <strong>bus matrix</strong> records which
dimensions each process uses.</p>''',
        'intermediate': '''
<p><strong>Grains.</strong> The transaction fact is one row per posted transaction (a transaction fact). The balance
fact is one row per account per calendar day (a periodic snapshot), generated from a date spine so quiet days still
have a row: 31 days times 4 accounts gives 124 rows. Exposure is not a separate table in the lab; it is a filtered
view of the month-end balance snapshot, which keeps it consistent by construction.</p>
<p><strong>Dimensions.</strong> Customer is Type 2 on rating: Asha moves from B to A on 20 January. Account holds
product, currency and opening balance. FX rates are a dated reference table with half-open validity, looked up
"as of" the transaction or snapshot date, exactly like a Type 2 dimension.</p>
<p><strong>Reconciliation.</strong> For every account, closing balance must equal opening balance plus the sum of
transactions. The lab reports the difference per account and makes "differences = 0" a check. This single test
catches missing transactions, duplicate loads and snapshot bugs.</p>''',
        'advanced': '''
<p><strong>Semi-additive balances.</strong> Balances add across accounts on one day but not across days. Summing A1's
daily balances over January gives 38,000, which means nothing; its average daily balance is 1,225.81 and its
month-end balance 1,000. Encode this in the semantic layer (aggregate balances over time with AVG or last value)
so users cannot sum them by accident.</p>
<p><strong>Two kinds of "as of".</strong> Each fact row carries the customer version valid on its date
(<code>customer_key</code>) and a GBP amount converted at the rate valid on its date. On 15 January Asha's loan is
4,000 at rating B; on 31 January it is 4,250 at rating A. Ben's EUR loan shows 1,290 then 1,275 GBP: part of that
change is a repayment and part is the rate moving from 0.86 to 0.85, which a risk report should separate (constant
currency versus reported currency).</p>
<p><strong>Rating migration</strong> shows up as exposure leaving one rating and appearing in another between
dates, with no transaction. Reporting it as is (today's ratings for all dates) would hide the migration;
regulatory risk reporting is normally as was.</p>
<p><strong>Precision.</strong> Money is stored as exact decimals in production (DECIMAL or NUMERIC with fixed
scale); conversion results are rounded once, at a documented point. The lab rounds GBP amounts to 2 decimal places
when loading.</p>''',
        'architect': '''
<p><strong>Presenting the design.</strong> In a review or interview, walk through it in this order:</p>
<ol>
<li>Requirements and consumers (finance, risk, product).</li>
<li>Bus matrix: processes against conformed dimensions.</li>
<li>Grain of each fact, stated in one sentence.</li>
<li>History policy per dimension attribute (rating Type 2; name Type 1).</li>
<li>Currency policy (rate source, as-of date, rounding point, reporting currency).</li>
<li>Controls: reconciliation, completeness, one current row, late-data policy.</li>
<li>Physical design: partition facts by date; cluster by account; snapshot generation cost.</li>
<li>What you would add next, and what you deliberately left out.</li>
</ol>
<p><strong>Scaling the snapshot.</strong> Accounts times days grows fast (a million accounts is 365 million rows a
year). Options: keep daily snapshots for a rolling window and month-end beyond it; store only change rows with
validity ranges and expand on query; or partition by month and compress. Choose by query patterns and regulatory
retention.</p>
<p><strong>Upstream layers.</strong> In a larger bank, the conformed dimensions here would be fed by mastered
customers (crosswalk to core, cards and CRM), reference data for currencies and products, and possibly a Data Vault
integration layer if many source systems change often. The reporting model on top stays the same.</p>''',
    },
    'diagrams': [
        {
            'id': 'bus-matrix',
            'title': 'Bus matrix for the case study',
            'caption': 'Three business processes share four conformed dimensions. Rating is an attribute of the '
                       'Type 2 customer dimension.',
            'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="bm-t bm-d" class="dg">
<title id="bm-t">Bus matrix</title>
<desc id="bm-d">Transactions use date, customer, account, currency and transaction type. Daily balances use date, customer, account and currency. Credit exposure uses date, customer, account, currency and rating.</desc>
<g class="dg-txt"><text x="160" y="30">Date</text><text x="235" y="30">Customer</text><text x="330" y="30">Account</text><text x="420" y="30">Currency</text><text x="510" y="30">Txn type</text><text x="590" y="30">Rating</text></g>
<g class="dg-txt"><text x="10" y="70">Transactions</text><text x="10" y="115">Daily balances</text><text x="10" y="160">Credit exposure</text></g>
<g class="dg-acc"><rect x="160" y="52" width="40" height="26" rx="3"/><rect x="245" y="52" width="40" height="26" rx="3"/><rect x="335" y="52" width="40" height="26" rx="3"/><rect x="425" y="52" width="40" height="26" rx="3"/><rect x="515" y="52" width="40" height="26" rx="3"/>
<rect x="160" y="97" width="40" height="26" rx="3"/><rect x="245" y="97" width="40" height="26" rx="3"/><rect x="335" y="97" width="40" height="26" rx="3"/><rect x="425" y="97" width="40" height="26" rx="3"/>
<rect x="160" y="142" width="40" height="26" rx="3"/><rect x="245" y="142" width="40" height="26" rx="3"/><rect x="335" y="142" width="40" height="26" rx="3"/><rect x="425" y="142" width="40" height="26" rx="3"/></g>
<rect class="dg-warn" x="590" y="142" width="40" height="26" rx="3"/>
<text class="dg-mut" x="160" y="186">Highlighted cells use the dimension; shared columns are conformed.</text>
</svg>''',
        },
        {
            'id': 'reconcile',
            'title': 'Two facts that must agree',
            'caption': 'Closing balance from the snapshot equals opening balance plus transactions, for every account. '
                       'Account A2 from the lab.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="rc-t rc-d" class="dg">
<title id="rc-t">Balance reconciliation for one account</title>
<desc id="rc-d">Account A2 opens at minus 5000, has a repayment of 1000 on 15 January and interest of minus 250 on 28 January, and closes at minus 4250. Difference zero.</desc>
<rect class="dg-box" x="20" y="60" width="120" height="50" rx="4"/><text class="dg-txt" x="80" y="82" text-anchor="middle">opening</text><text class="dg-txt" x="80" y="100" text-anchor="middle">-5,000</text>
<rect class="dg-acc" x="180" y="30" width="140" height="40" rx="4"/><text class="dg-txt" x="250" y="55" text-anchor="middle">T3 01-15 +1,000</text>
<rect class="dg-acc" x="180" y="100" width="140" height="40" rx="4"/><text class="dg-txt" x="250" y="125" text-anchor="middle">T7 01-28 -250</text>
<rect class="dg-box" x="360" y="60" width="120" height="50" rx="4"/><text class="dg-txt" x="420" y="82" text-anchor="middle">closing</text><text class="dg-txt" x="420" y="100" text-anchor="middle">-4,250</text>
<rect class="dg-warn" x="510" y="60" width="110" height="50" rx="4"/><text class="dg-txt" x="565" y="82" text-anchor="middle">difference</text><text class="dg-txt" x="565" y="100" text-anchor="middle">0</text>
<g class="dg-line"><line x1="140" y1="85" x2="180" y2="50"/><line x1="140" y1="85" x2="180" y2="120"/><line x1="320" y1="50" x2="360" y2="85"/><line x1="320" y1="120" x2="360" y2="85"/><line x1="480" y1="85" x2="510" y2="85"/></g>
<text class="dg-mut" x="20" y="160">The same check runs for all four accounts; any non-zero difference fails the load.</text>
</svg>''',
        },
        {
            'id': 'exposure-migration',
            'title': 'Exposure by rating on two dates',
            'caption': 'From the lab. Asha\'s loan moves from rating B to A on 20 January without any transaction; '
                       'Ben\'s EUR loan changes partly because the FX rate moves.',
            'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="em-t em-d" class="dg">
<title id="em-t">Credit exposure by rating on 15 and 31 January</title>
<desc id="em-d">15 January: rating B 4000 GBP, rating C 1290 GBP. 31 January: rating A 4250 GBP, rating C 1275 GBP.</desc>
<text class="dg-txt" x="20" y="34">01-15</text><text class="dg-txt" x="20" y="104">01-31</text>
<rect class="dg-box" x="100" y="16" width="200" height="26" rx="3"/><text class="dg-txt" x="110" y="34">B 4,000</text>
<rect class="dg-warn" x="300" y="16" width="65" height="26" rx="3"/><text class="dg-txt" x="375" y="34">C 1,290</text>
<rect class="dg-acc" x="100" y="86" width="212" height="26" rx="3"/><text class="dg-txt" x="110" y="104">A 4,250</text>
<rect class="dg-warn" x="312" y="86" width="64" height="26" rx="3"/><text class="dg-txt" x="386" y="104">C 1,275</text>
<text class="dg-mut" x="100" y="140">B to A: rating migration. 1,290 to 1,275: EUR 1,500 at 0.86, then at 0.85.</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Build the case study model, load a month of data, reconcile the two facts, demonstrate '
                'semi-additivity, and produce as-was credit exposure on two dates.',
        'setup': '<p>Python 3.9 or later; nothing to install. All SQL is in <code>bank_model.py</code>. Customers, '
                 'accounts and amounts are invented; FX rates are illustrative, not market data.</p>',
        'steps': [
            '<strong>Read the DDL.</strong> State each fact\'s grain from the comments; find the conformed '
            'dimensions in the bus matrix.',
            '<strong>Read LOAD_DATES</strong> (recursive date spine) and <strong>LOAD_TRANSACTIONS</strong> (customer '
            'version and FX rate as of the transaction date).',
            '<strong>Read LOAD_BALANCES.</strong> Cross join dates and accounts, running total of daily movements, '
            'then as-of customer and FX lookups.',
            '<strong>Run it.</strong> <code>python bank_model.py</code>. Check the row counts and the transaction '
            'fact\'s ratings: T3 is B, T6 is A.',
            '<strong>Reconcile.</strong> Every difference is 0.',
            '<strong>Semi-additivity.</strong> Compare the meaningless 38,000 with 1,225.81 and 1,000.',
            '<strong>Exposure.</strong> Explain every change between 15 and 31 January. Then run '
            '<code>python -m unittest test_bank_model.py</code>.',
        ],
        'code': [
            {'title': 'bank_model.py', 'lang': 'python', 'status': 'tested', 'file': 'bank_case/bank_model.py',
             'output': 'bank_case/bank_model'},
            {'title': 'test_bank_model.py', 'lang': 'python', 'status': 'tested',
             'file': 'bank_case/test_bank_model.py'},
        ],
        'verify': '''<ul>
<li>Counts: dim_date 31, dim_customer 4, dim_account 4, fact_transaction 7, fact_balance_daily 124.</li>
<li>T4 converts to 430 GBP at 0.86; T3 joins rating B and T6 rating A.</li>
<li>Closing balances 1000, -4250, -1500, 200; all differences 0.</li>
<li>A1: sum over days 38000, average 1225.81, month end 1000.</li>
<li>Exposure 15 January: B 4000, C 1290. 31 January: A 4250, C 1275. All checks 0.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a constant-currency exposure column (all EUR at the 1 January rate) and split Ben's 15 GBP change into
repayment and FX effects.</li>
<li>Add February with a late-arriving January transaction. Which snapshot rows must be regenerated, and does the
reconciliation still pass?</li>
<li>Store only balance change rows with validity ranges instead of 124 daily rows, and rewrite the exposure query
against them.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-interview-design',
            'title': 'The design interview: "model a bank\'s reporting"',
            'industry': 'Banking',
            'kind': 'Interview walkthrough',
            'context': 'A senior data engineering or architect interview gives forty minutes to design reporting for '
                       'a retail bank.',
            'architecture': 'Whiteboard; no tools.',
            'volume': 'Illustrative: the interviewer suggests millions of accounts and daily reporting.',
            'problem': 'Candidates often jump to tables without requirements, grains or controls.',
            'symptoms': '<ul><li>One giant table; balances summed over time; current ratings used for history.</li>'
                        '</ul>',
            'impact': 'A design that cannot reconcile or reproduce risk reports.',
            'investigation': '<ol><li>Ask who consumes what.</li><li>List processes.</li></ol>',
            'root_cause': 'No structured approach.',
            'mitigation': 'Use the eight-step presentation order in this chapter.',
            'solution': 'Requirements, bus matrix, grains, history policy, currency policy, controls, physical '
                        'design, next steps; illustrate with one reconciliation query.',
            'steps': '<ol><li>Spend five minutes on requirements.</li><li>Draw the bus matrix.</li><li>State grains.'
                     '</li><li>Show the reconciliation.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'The one query worth writing on the board',
                     'src': '''-- closing = opening + movements, per account, for the period
SELECT a.account_id,
       b.balance - a.opening_balance - COALESCE(SUM(t.amount), 0) AS difference
FROM dim_account a
JOIN fact_balance_daily b ON b.account_key = a.account_key AND b.date_key = :period_end
LEFT JOIN fact_transaction t ON t.account_key = a.account_key
GROUP BY a.account_id, b.balance, a.opening_balance
HAVING b.balance - a.opening_balance - COALESCE(SUM(t.amount), 0) <> 0;'''},
            'alternatives': '<ul><li>Start from a Data Vault if the interviewer stresses many changing sources.</li>'
                            '</ul>',
            'tradeoffs': 'Time spent on requirements pays back in a coherent design.',
            'validation': 'The interviewer can follow every decision.',
            'monitoring': 'Not applicable.',
            'interview': '"I start with consumers and processes, draw the bus matrix, state each grain, then show how '
                         'balances reconcile to transactions."',
        },
        {
            'id': 'sc-fx-exposure',
            'title': 'Exposure rose but no loans were drawn',
            'industry': 'Banking',
            'kind': 'Reporting investigation',
            'context': 'A bank\'s monthly risk pack showed foreign-currency loan exposure up, with no new lending.',
            'architecture': 'Exposure in reporting currency from daily snapshots with as-of FX.',
            'volume': 'Illustrative: thousands of foreign-currency loans.',
            'problem': 'Risk committee asked why exposure rose.',
            'symptoms': '<ul><li>Exposure change not explained by transactions.</li></ul>',
            'impact': 'Committee time spent on a currency effect.',
            'investigation': '<ol><li>Recompute at constant currency.</li><li>Compare.</li></ol>',
            'root_cause': 'The reporting currency weakened; converted exposure rose.',
            'mitigation': 'Explain verbally.',
            'solution': 'Report exposure in reported and constant currency, with a movement analysis splitting '
                        'drawdowns, repayments, FX and rating migration.',
            'steps': '<ol><li>Add constant-currency columns.</li><li>Build the movement analysis.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Exposure at constant currency',
                     'src': '''SELECT c.rating,
       SUM(-b.balance * r_now.rate_to_gbp)  AS exposure_reported,
       SUM(-b.balance * r_base.rate_to_gbp) AS exposure_constant
FROM fact_balance_daily b
JOIN dim_account a  ON a.account_key = b.account_key
JOIN dim_customer c ON c.customer_key = b.customer_key
JOIN fx_rate r_now  ON r_now.currency = a.currency
                   AND b.date_key >= r_now.valid_from AND b.date_key < r_now.valid_to
JOIN fx_rate r_base ON r_base.currency = a.currency
                   AND :base_date >= r_base.valid_from AND :base_date < r_base.valid_to
WHERE b.date_key = :as_of AND a.product = 'Loan'
GROUP BY c.rating;'''},
            'alternatives': '<ul><li>Report in original currencies.</li></ul>',
            'tradeoffs': 'Two figures need clear labelling.',
            'validation': 'Movement analysis sums to the total change.',
            'monitoring': 'FX share of exposure change each month.',
            'interview': '"Exposure moved with the exchange rate. We added constant-currency figures and a movement '
                         'analysis so FX, repayments and migration are separate."',
        },
        {
            'id': 'sc-snapshot-cost',
            'title': 'The daily balance table became the largest in the warehouse',
            'industry': 'Banking',
            'kind': 'Cost and performance',
            'context': 'A bank kept daily balances for every account since launch.',
            'architecture': 'One row per account per day, never pruned.',
            'volume': 'Illustrative: billions of rows, most unchanged from the previous day.',
            'problem': 'Storage cost and slow month-end queries.',
            'symptoms': '<ul><li>Most rows equal the previous day\'s balance.</li></ul>',
            'impact': 'Growing cost; slow risk runs.',
            'investigation': '<ol><li>Measure the share of unchanged rows.</li><li>Collect query patterns.</li></ol>',
            'root_cause': 'Daily granularity retained beyond its use.',
            'mitigation': 'Partition by month; compress.',
            'solution': 'Daily snapshots for a rolling period; month-end snapshots beyond it; or change rows with '
                        'validity ranges, expanded on query when daily detail is needed.',
            'steps': '<ol><li>Agree retention with risk and finance.</li><li>Build the month-end table.</li><li>Archive '
                     'old daily partitions.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Month-end snapshot from daily',
                     'src': '''INSERT INTO fact_balance_month_end
SELECT b.*
FROM fact_balance_daily b
JOIN dim_date d ON d.date_key = b.date_key
WHERE d.is_month_end = 1 AND d.month = :month;'''},
            'alternatives': '<ul><li>Keep everything in cheaper storage tiers.</li></ul>',
            'tradeoffs': 'Old daily detail needs reconstruction from transactions.',
            'validation': 'Month-end figures identical before and after.',
            'monitoring': 'Table growth per month.',
            'interview': '"Daily balances were kept forever. We kept daily detail for the period people used it and '
                         'month-end beyond, reconstructing from transactions if needed."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['grain'], 'format': 'Conceptual',
         'q': 'State the grain of the case study\'s two fact tables.',
         'hint': 'One sentence each.',
         'solution': 'Transaction fact: one row per posted transaction. Balance fact: one row per account per '
                     'calendar day.',
         'why': 'Grain decides what each row means.', 'alternatives': 'Month-end balance grain for long history.',
         'mistakes': 'Mixing daily and transaction rows in one table.', 'interview': 'State grain first.',
         'related': ['advanced-sql-data-modelling/dimensional-modelling-grain']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['semi-additive'], 'format': 'Multiple choice',
         'q': 'Which aggregation of daily balances over a month is meaningful?',
         'options': ['SUM', 'AVG or the period-end value', 'COUNT', 'MAX only'], 'answer': 1, 'hint': 'A1 in the lab.',
         'solution': 'Average daily balance or period-end balance.', 'why': 'Balances are semi-additive over time.',
         'alternatives': 'Period-start value.', 'mistakes': 'Summing over days (38,000 for A1).',
         'interview': 'Balances add across accounts, not across days.',
         'related': ['advanced-sql-data-modelling/fact-table-types']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['bus-matrix'], 'format': 'Conceptual',
         'q': 'What does the bus matrix tell you in this case study?',
         'hint': 'Shared dimensions.',
         'solution': 'Which dimensions each business process uses; date, customer, account and currency are shared, '
                     'so they must be conformed.',
         'why': 'Conformed dimensions allow drill-across.', 'alternatives': 'An entity-relationship overview.',
         'mistakes': 'Building process-specific customer dimensions.', 'interview': 'Processes by dimensions.',
         'related': ['advanced-sql-data-modelling/conformed-dimensions-keys']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['reconciliation'], 'format': 'Conceptual',
         'q': 'Why is the reconciliation check so valuable?',
         'hint': 'What can make it fail?',
         'solution': 'It fails on missing or duplicate transactions, wrong opening balances and snapshot bugs, so '
                     'one simple check covers many failure modes.',
         'why': 'Two independently built facts must agree.', 'alternatives': 'Reconcile to the source ledger too.',
         'mistakes': 'Only checking row counts.', 'interview': 'Closing = opening + movements.', 'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['as-was'], 'format': 'SQL',
         'q': 'Using the lab, show January net transaction value in GBP by customer rating as was.',
         'hint': 'The fact\'s customer_key already points to the right version.',
         'solution': '''SELECT d.month, c.rating, SUM(f.amount_gbp) AS net_gbp, COUNT(*) AS txns
FROM fact_transaction f
JOIN dim_date d     ON d.date_key = f.date_key
JOIN dim_customer c ON c.customer_key = f.customer_key
GROUP BY d.month, c.rating
ORDER BY c.rating;''',
         'output': '''month    rating  net_gbp  txns
-------  ------  -------  ----
2026-01  A       -550     2
2026-01  B       1200     4
2026-01  C       430      1''',
         'why': 'Asha\'s transactions before 20 January count under B, after under A.',
         'alternatives': 'As is: join on customer_id to the current row.',
         'mistakes': 'Joining on is_current = 1, which puts all of Asha\'s under A.',
         'interview': 'The fact stores the version key; as was is the default join.',
         'related': ['advanced-sql-data-modelling/slowly-changing-dimensions']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['migration'], 'format': 'SQL',
         'q': 'Show account A2\'s exposure and rating on 19 and 20 January.',
         'hint': 'Snapshot rows carry the customer version for their day.',
         'solution': '''SELECT b.date_key, a.account_id, c.rating, -b.balance_gbp AS exposure_gbp
FROM fact_balance_daily b
JOIN dim_account a  ON a.account_key = b.account_key
JOIN dim_customer c ON c.customer_key = b.customer_key
WHERE a.account_id = 'A2' AND b.date_key IN ('2026-01-19', '2026-01-20')
ORDER BY b.date_key;''',
         'output': '''date_key    account_id  rating  exposure_gbp
----------  ----------  ------  ------------
2026-01-19  A2          B       4000
2026-01-20  A2          A       4000''',
         'why': 'Same exposure, different rating: a migration without a transaction.',
         'alternatives': 'A migration matrix of rating at start against rating at end.',
         'mistakes': 'Looking for a transaction to explain the change.',
         'interview': 'Snapshot rows show migration directly.', 'related': ['#diagrams']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['fx'], 'format': 'Debugging',
         'q': 'Ben\'s EUR loan exposure fell from 1,290 to 1,275 GBP. His only transaction was on 12 January. '
              'Explain.',
         'hint': 'Rate change on 20 January.',
         'solution': 'The balance stayed at -1,500 EUR from 12 January; the EUR to GBP rate moved from 0.86 to 0.85 '
                     'on 20 January, so converted exposure fell by 15 GBP. It is an FX effect, not a repayment.',
         'why': 'Converted values move with rates.', 'alternatives': 'Constant-currency reporting.',
         'mistakes': 'Attributing FX moves to customer behaviour.', 'interview': 'Separate FX from flows.',
         'related': ['#scenarios']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['date-spine'], 'format': 'Debugging',
         'q': 'The balance snapshot has fewer rows than accounts times days. What is the likely cause?',
         'hint': 'Days without transactions.',
         'solution': 'The snapshot was generated from transactions instead of from a date spine crossed with '
                     'accounts, so quiet days have no row. Generate every account-day, carrying the running total '
                     'forward.',
         'why': 'A periodic snapshot needs a row per period even without activity.',
         'alternatives': 'Validity-range rows expanded on query.', 'mistakes': 'Averaging over active days only.',
         'interview': 'Date spine cross accounts.', 'related': ['#lab']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['scale'], 'format': 'Architecture design',
         'q': 'The bank has ten million accounts. How do you design the balance snapshot?',
         'hint': 'Rows per year.',
         'solution': 'Daily rows would be 3.65 billion a year. Partition by date and cluster by account; keep daily '
                     'detail for an agreed window and month-end beyond; or store change rows with validity ranges '
                     'and expand when needed. Base the choice on query patterns and retention rules.',
         'why': 'Most daily rows are unchanged.', 'alternatives': 'Columnar compression of daily rows.',
         'mistakes': 'Keeping daily rows forever by default.', 'interview': 'Window of daily, month-end beyond.',
         'related': ['advanced-sql-data-modelling/indexing-partitioning-bucketing']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['late-data'], 'format': 'Scenario',
         'q': 'A January transaction arrives on 3 February. What must happen in this model?',
         'hint': 'Snapshot rows after the transaction date.',
         'solution': 'Load the transaction with as-of customer and FX for its date; regenerate balance snapshot rows '
                     'for that account from the transaction date onward; re-run reconciliation; apply the '
                     'restatement policy to any published January figures.',
         'why': 'Running totals change for every later day.', 'alternatives': 'Book it in February if January is '
                                                                              'closed.',
         'mistakes': 'Loading the fact but not regenerating snapshots.', 'interview': 'Regenerate affected snapshot '
                                                                                     'range.',
         'related': ['advanced-sql-data-modelling/temporal-bitemporal-late-data']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['precision'], 'format': 'Configuration',
         'q': 'How should money and converted amounts be stored and rounded?',
         'hint': 'Exact types; round once.',
         'solution': 'Store amounts as fixed-scale decimals; store the rate used; round converted values once at a '
                     'documented point (the lab rounds GBP to 2 places on load); aggregate rounded or unrounded '
                     'consistently and state which.',
         'why': 'Floating point and repeated rounding create reconciliation differences.',
         'alternatives': 'Integer minor units (pence).', 'mistakes': 'Floats for money.',
         'interview': 'Decimals, stored rates, single rounding point.',
         'related': ['advanced-sql-data-modelling/execution-plans-query-tuning']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['exposure'], 'format': 'Technology selection',
         'q': 'Should exposure be its own fact table or derived from the balance snapshot?',
         'hint': 'Consistency versus extra measures.',
         'solution': 'Derive it while exposure equals the negative loan balance, so it is consistent by '
                     'construction. Create a separate exposure fact when risk adds its own measures (undrawn '
                     'commitments, collateral, probability of default), at its own grain, sharing the conformed '
                     'dimensions.',
         'why': 'Avoid duplicate logic until requirements diverge.', 'alternatives': 'A view over the snapshot.',
         'mistakes': 'Copying balances into a second table with separate logic.',
         'interview': 'Derive first; separate fact when measures diverge.', 'related': ['#concepts']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['presentation'], 'format': 'Open-ended',
         'q': 'Present this design to an architecture review board in five minutes. What do you cover?',
         'hint': 'Eight steps.',
         'solution': 'Consumers and requirements; bus matrix; grains; history policy; currency policy; controls '
                     '(reconciliation, completeness, one current row); physical design and growth; deliberate '
                     'omissions and next steps. Show one reconciliation result as evidence.',
         'why': 'Reviewers need decisions and evidence, not table lists.', 'alternatives': 'Start with risks if '
                                                                                           'the board asks.',
         'mistakes': 'Presenting every column.', 'interview': 'Decisions, controls, evidence.',
         'related': ['#concepts']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['layers'], 'format': 'Architecture design',
         'q': 'Where do MDM, reference data and Data Vault fit around this reporting model in a large bank?',
         'hint': 'Upstream.',
         'solution': 'MDM supplies mastered customers and the crosswalk feeding the customer dimension; reference '
                     'data supplies currencies, products and rating scales; a Data Vault may integrate many '
                     'changing sources beneath. The dimensional model here remains the reporting layer, with marts '
                     'and a semantic layer on top.',
         'why': 'Each layer solves a different problem.', 'alternatives': 'Lakehouse bronze and silver instead of '
                                                                          'a vault.',
         'mistakes': 'Reporting directly from the integration layer.', 'interview': 'Integration below, reporting '
                                                                                    'model above.',
         'related': ['advanced-sql-data-modelling/mdm-reference-semantic-layers']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['controls'], 'format': 'Architecture design',
         'q': 'List the controls you would make blocking for this model and say why.',
         'hint': 'The lab\'s checks and more.',
         'solution': 'Reconciliation differences = 0; snapshot completeness (accounts times days); transactions '
                     'loaded = staged; facts on the right customer version; one current customer row; FX rate '
                     'present for every currency and date; reconciliation of total movements to the source ledger. '
                     'Each detects a failure that would otherwise publish wrong figures.',
         'why': 'Financial reporting must not publish on failed controls.', 'alternatives': 'Warn-only for '
                                                                                            'non-material checks.',
         'mistakes': 'Checks that only log.', 'interview': 'Block on reconciliation and completeness.',
         'related': ['#lab']},
    ],
    'mistakes': [
        {'title': 'Summing balances over time', 'why': 'Meaningless totals.', 'detect': 'Monthly "balance" far '
                                                                                      'above any daily value.',
         'instead': 'Average or period-end.', 'caveat': 'Summing across accounts on one day is correct.'},
        {'title': 'Current rating for historic exposure', 'why': 'Hides migration; irreproducible.',
         'detect': 'Past figures change when ratings change.', 'instead': 'Store version keys on snapshot rows.',
         'caveat': 'As-is views are fine when labelled.'},
        {'title': 'Snapshot built from transactions only', 'why': 'Quiet days missing.',
         'detect': 'Rows below accounts times days.', 'instead': 'Date spine.', 'caveat': 'None.'},
        {'title': 'No reconciliation', 'why': 'Silent divergence between facts.',
         'detect': 'Finance disputes.', 'instead': 'Blocking closing = opening + movements.', 'caveat': 'None.'},
        {'title': 'FX effects reported as business change', 'why': 'Misleading commentary.',
         'detect': 'Exposure moves without transactions.', 'instead': 'Constant-currency columns.',
         'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Key design choices in the case study.',
        'rows': [
            ('Every posting analysed', 'Transaction fact', 'Additive amounts.'),
            ('Balances on every day', 'Periodic snapshot from a date spine', 'Semi-additive.'),
            ('Exposure equals loan balance', 'Derived from the snapshot', 'Consistent by construction.'),
            ('Ratings change over time', 'Type 2 customer', 'As-was risk.'),
            ('Multiple currencies', 'Dated FX table, as-of lookup', 'Reported and constant currency.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'How many rows does the balance snapshot have?', 'options': ['7', '31', '124', '128'], 'answer': 2,
             'explain': '31 days times 4 accounts.', 'topic': 'Grain'},
            {'q': 'A1\'s average daily balance in January is:', 'options': ['1,000', '1,225.81', '38,000', '1,500'],
             'answer': 1, 'explain': '38,000 / 31.', 'topic': 'Semi-additivity'},
            {'q': 'T6 (25 January) joins rating:', 'options': ['A', 'B', 'C', 'None'], 'answer': 0,
             'explain': 'Asha is A from 20 January.', 'topic': 'Type 2'},
            {'q': 'Why did Ben\'s exposure fall by 15 GBP after 20 January?',
             'options': ['Repayment', 'FX rate change', 'Rating change', 'Interest'], 'answer': 1,
             'explain': '1,500 EUR at 0.86 then 0.85.', 'topic': 'FX'},
            {'q': 'The reconciliation difference for every account is:', 'options': ['0', '250', '1,000', 'Varies'],
             'answer': 0, 'explain': 'Closing = opening + movements.', 'topic': 'Controls'},
            {'q': 'Which dimensions are shared by all three processes?',
             'options': ['Date, Customer, Account, Currency', 'Only Date', 'Rating and Date',
                         'Transaction type'], 'answer': 0, 'explain': 'The conformed set.', 'topic': 'Bus matrix'},
        ],
        'assignment': '<p>Extend the case study to cards: add a card account product, a card authorisation process '
                      'with its own fact (state the grain), and a monthly statement snapshot. Update the bus matrix, '
                      'add reconciliation between authorisations, postings and statement balances, and present the '
                      'design in one page using the eight-step order.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: bus matrix and grains 3, implementation 3, '
                   'reconciliation 2, presentation 2. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Start from consumers and processes.', 'Bus matrix, then grains.', 'Snapshot from a date spine.',
                  'Version keys and FX as of the row\'s date.', 'Balances are semi-additive.',
                  'Reconcile facts to each other and to the ledger.', 'Separate FX from flows.'],
        'terms': [('Bus matrix', 'Processes against conformed dimensions.'), ('Date spine', 'Generated list of '
                  'every date in a period.'), ('Semi-additive', 'Additive across some dimensions, not time.'),
                  ('Constant currency', 'Converted at a fixed base rate.'), ('Rating migration', 'Exposure moving '
                  'between ratings.')],
        'configs': [('Balance grain', 'Account x day', 'Periodic snapshot'),
                    ('FX lookup', 'valid_from <= date < valid_to', 'Transactions and snapshots'),
                    ('Rounding', '2 dp GBP at load', 'Converted amounts'),
                    ('Retention', 'Daily window, month-end beyond', 'Large snapshots')],
        'practices': ['Make reconciliation blocking.', 'Label as-was and as-is.', 'Report constant currency '
                      'alongside reported.', 'State grains in table comments.'],
        'talking': ['Requirements, bus matrix, grains, history, currency, controls, physical, next.', 'Closing = '
                    'opening + movements.', 'Exposure as was.'],
    },
    'references': [
        {'title': 'Kimball Group: Dimensional Modeling Techniques (bus matrix, periodic snapshots, semi-additive '
                  'facts)',
         'url': 'https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/',
         'version': 'Current', 'note': 'Techniques combined in this case study.'},
        {'title': 'SQLite documentation: WITH clause (recursive common table expressions)',
         'url': 'https://www.sqlite.org/lang_with.html', 'version': 'SQLite 3.8.3+', 'note': 'Date spine.'},
        {'title': 'SQLite documentation: Window functions', 'url': 'https://www.sqlite.org/windowfunctions.html',
         'version': 'SQLite 3.25+', 'note': 'Running balances.'},
        {'title': 'PostgreSQL documentation: Numeric types',
         'url': 'https://www.postgresql.org/docs/current/datatype-numeric.html', 'version': 'Current',
         'note': 'Exact decimal types for money.'},
    ],
}
