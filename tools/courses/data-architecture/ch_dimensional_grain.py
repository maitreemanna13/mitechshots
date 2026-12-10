"""Chapter: Dimensional modelling: star and snowflake schemas, and fact table grain (Module 1, Advanced SQL and
Enterprise Data Modelling).

Written from the public Kimball Group technique descriptions and general dimensional practice; explanations,
examples, templates and diagrams are original. Lab code: tools/course_code/dim_model, run by
tools/test_course_code.py (Python standard library and SQLite).
"""

CHAPTER = {
    'slug': 'dimensional-modelling-grain',
    'title': 'Dimensional Modelling: Star and Snowflake Schemas, and Fact Table Grain',
    'description': 'Design star schemas that answer business questions correctly: declare the grain, choose '
                   'dimensions and measures, handle unknowns, and avoid mixed grain.',
    'level': 'I',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Vendor-neutral dimensional modelling. Lab tested with Python 3.10 and its bundled SQLite 3.40.',
    'lab_minutes': 55,
    'prerequisites': [
        'Conceptual, logical and physical models; OLTP versus OLAP (previous chapter) or equivalent.',
        'Joins and GROUP BY.',
    ],
    'objectives': [
        'Apply the four design steps: business process, grain, dimensions, facts.',
        'Write a grain statement and test it.',
        'Classify measures as additive, semi-additive or non-additive, and aggregate each correctly.',
        'Handle missing dimension members with unknown rows instead of losing facts.',
        'Choose between star and snowflake schemas, and recognise mixed-grain facts.',
    ],
    'why': '<p>Dimensional models are the most common shape for analytical data because they match how people ask '
           'questions: "spend by month and merchant category for gold customers". Facts hold the measurements of a '
           'business process; dimensions hold the context used to filter and group them. A well-designed star makes '
           'correct queries easy and incorrect ones hard.</p>'
           '<p>The single most important decision is the <strong>grain</strong>: what one row of the fact table '
           'means. Most dimensional modelling errors (double counting, wrong averages, measures that cannot be '
           'summed) are grain errors. This chapter teaches the design steps and the tests that keep the grain true '
           'in production.</p>',
    'roles': ['Analytics Engineer', 'Data Modeller', 'BI Developer', 'Senior Data Engineer', 'Data Architect'],
    'outcomes': [
        'A star built from source rows with a declared grain, surrogate keys, a generated date dimension and an '
        'unknown member.',
        'Grain and integrity tests that return zero when the model is right.',
        'Measured examples of semi-additive and non-additive measures and of mixed grain.',
    ],
    'concepts': {
        'simple': '''
<p>A <strong>star schema</strong> has a <strong>fact table</strong> in the middle and <strong>dimension
tables</strong> around it.</p>
<ul>
<li>A <strong>fact</strong> row records a measurement of a business event: a card transaction with its amount.</li>
<li>A <strong>dimension</strong> row describes context: the customer (name, tier, region), the merchant (category),
the date (month, month-end flag).</li>
</ul>
<p>The fact table holds foreign keys to each dimension and the numeric <strong>measures</strong>. Queries join the
fact to the dimensions they need, filter and group by dimension attributes, and aggregate measures.</p>
<p>The <strong>grain</strong> is a plain-language statement of what one fact row represents: "one row per card
transaction". Everything else follows from it: which dimensions apply, which measures belong, and which key must
be unique.</p>
<p>A <strong>snowflake</strong> schema normalises dimensions into sub-tables (merchant, category, category group).
It saves a little space but needs more joins for the same question.</p>''',
        'intermediate': '''
<p><strong>The four design steps</strong> (as described by the Kimball Group): choose the business process
(card authorisation and settlement); declare the grain (one row per transaction); identify the dimensions true to
that grain (date, customer, merchant, card, channel); identify the facts (amount, approved flag, fee).</p>
<p><strong>Measures by additivity:</strong></p>
<ul>
<li><strong>Additive:</strong> can be summed across every dimension (amount spent).</li>
<li><strong>Semi-additive:</strong> can be summed across some dimensions but not time (an account balance can be
summed across customers at one date, but summing January and February balances is meaningless; use the period-end
value or an average).</li>
<li><strong>Non-additive:</strong> cannot be summed at all (ratios, percentages, unit prices). Store the additive
components (approved count, total count) and compute the ratio after aggregation. In the lab, the average of
customer approval rates is 0.778 while the true rate is 0.800.</li>
</ul>
<p><strong>Dimension design.</strong> Dimensions are wide and denormalised, with descriptive, human-readable
attributes and hierarchies (category, category group) flattened into one table. Each has a <strong>surrogate
key</strong> (an integer the warehouse assigns) and keeps the source's <strong>natural key</strong> as an attribute.
A <strong>date dimension</strong> is generated, one row per day, with the calendar and fiscal attributes reports
need.</p>''',
        'advanced': '''
<p><strong>Unknown and not-applicable members.</strong> When a fact arrives with a key not yet in the dimension
(a new merchant), an inner join would drop the fact and totals would be wrong. Load it against a reserved member
(key -1, "Unknown merchant") so the totals stay correct, and correct the key when the member arrives (see
<em>Temporal and bitemporal models; late-arriving facts and dimensions</em>). Use a separate reserved member for
"not applicable" (a cash withdrawal has no merchant), so the two cases can be told apart.</p>
<p><strong>Degenerate dimensions.</strong> Identifiers such as the transaction number or invoice number belong on
the fact row with no dimension table; they are useful for drill-through and for the grain test.</p>
<p><strong>Mixed grain.</strong> Measures from different grains must not share a fact table. A delivery fee is
charged per basket; putting it on each basket line counts it once per line (22.95 instead of 8.98 in the lab). Put
it in a basket-grain fact, or allocate it to lines by a documented rule so that line fees sum to the basket fee.</p>
<p><strong>Role-playing dimensions.</strong> One physical date dimension can play several roles (order date,
ship date, payment date) through views or aliases; each role is a separate foreign key on the fact.</p>
<p><strong>Junk dimensions</strong> group low-cardinality flags (channel, card-present, contactless) into one small
dimension of their combinations, instead of many tiny dimensions or many flag columns on the fact.</p>''',
        'architect': '''
<p>Dimensional design is an enterprise concern when several facts share dimensions. If card spend and loan
payments both use a customer dimension, it must be the same dimension (same keys, same attributes, same
definitions) so that a report combining them is consistent. This is the <strong>conformed dimension</strong> idea,
planned with a bus matrix of business processes against dimensions (see <em>Conformed dimensions, surrogate keys
and natural keys</em>).</p>
<p>Three architect-level choices:</p>
<ol>
<li><strong>Atomic grain first.</strong> Build facts at the lowest grain the source provides. Aggregates can be
derived; detail cannot be recovered. Aggregated facts are added for performance, not instead of atomic ones.</li>
<li><strong>Tests as part of the model.</strong> The grain statement, key uniqueness, referential integrity and
reconciliation to source belong in the model's definition and run on every load.</li>
<li><strong>Semantic layer on top.</strong> Additivity rules (sum, last value, ratio of sums) are encoded once in
a semantic layer or metric definitions, so that tools cannot sum a balance across months (see <em>Master data,
reference data, semantic layers and data marts</em>).</li>
</ol>
<p>On modern columnar platforms, wide denormalised tables ("one big table") are sometimes used instead of stars.
They are convenient for one use, but they repeat dimension attributes on every row and make history and
conformance harder. A star remains the better default for shared, governed analytics.</p>''',
    },
    'diagrams': [
        {
            'id': 'star',
            'title': 'The lab\'s star schema',
            'caption': 'Grain: one row per card transaction. The fact holds surrogate keys, a degenerate dimension '
                       '(source_txn_id) and measures. Merchant key -1 is the unknown member.',
            'svg': '''<svg viewBox="0 0 640 240" role="img" aria-labelledby="st-t st-d" class="dg">
<title id="st-t">Star schema for card transactions</title>
<desc id="st-d">fact_card_txn in the centre with source_txn_id, date_key, customer_key, merchant_key, amount and approved. It joins to dim_date with month and month-end flag, dim_customer with name, tier and region, and dim_merchant with name, category and category group, including the unknown member with key minus one.</desc>
<rect class="dg-acc" x="220" y="80" width="200" height="100" rx="8"/>
<text class="dg-txt" x="320" y="102" text-anchor="middle">fact_card_txn</text>
<text class="dg-mut" x="320" y="122" text-anchor="middle">source_txn_id (degenerate)</text>
<text class="dg-mut" x="320" y="140" text-anchor="middle">date, customer, merchant keys</text>
<text class="dg-mut" x="320" y="158" text-anchor="middle">amount, approved</text>
<rect class="dg-box" x="10" y="10" width="180" height="70" rx="6"/><text class="dg-txt" x="100" y="32" text-anchor="middle">dim_date</text><text class="dg-mut" x="100" y="52" text-anchor="middle">full_date, month</text><text class="dg-mut" x="100" y="68" text-anchor="middle">is_month_end</text>
<rect class="dg-box" x="450" y="10" width="180" height="70" rx="6"/><text class="dg-txt" x="540" y="32" text-anchor="middle">dim_customer</text><text class="dg-mut" x="540" y="52" text-anchor="middle">card_no (natural key)</text><text class="dg-mut" x="540" y="68" text-anchor="middle">name, tier, region</text>
<rect class="dg-box" x="230" y="196" width="180" height="40" rx="6"/><text class="dg-txt" x="320" y="214" text-anchor="middle">dim_merchant</text><text class="dg-mut" x="320" y="230" text-anchor="middle">category, group; -1 unknown</text>
<g class="dg-line"><line x1="190" y1="60" x2="220" y2="100"/><line x1="450" y1="60" x2="420" y2="100"/><line x1="320" y1="180" x2="320" y2="196"/></g>
</svg>''',
        },
        {
            'id': 'additivity',
            'title': 'Additive, semi-additive and non-additive measures',
            'caption': 'Figures from the lab. Sum additive measures freely; take the period-end value (or an '
                       'average) of balances across time; compute ratios from summed components.',
            'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="ad-t ad-d" class="dg">
<title id="ad-t">How to aggregate each kind of measure</title>
<desc id="ad-d">Additive: spend can be summed across all dimensions. Semi-additive: balances summed across two month-ends give 2670, which is meaningless; the latest month-end total is 1670. Non-additive: the average of customer approval rates is 0.778, but the true approval rate is 8 of 10, 0.800.</desc>
<rect class="dg-acc" x="10" y="20" width="200" height="140" rx="8"/>
<text class="dg-txt" x="110" y="44" text-anchor="middle">Additive</text><text class="dg-mut" x="110" y="70" text-anchor="middle">spend</text><text class="dg-mut" x="110" y="92" text-anchor="middle">SUM across every</text><text class="dg-mut" x="110" y="110" text-anchor="middle">dimension</text>
<rect class="dg-warn" x="220" y="20" width="200" height="140" rx="8"/>
<text class="dg-txt" x="320" y="44" text-anchor="middle">Semi-additive</text><text class="dg-mut" x="320" y="70" text-anchor="middle">balance</text><text class="dg-mut" x="320" y="92" text-anchor="middle">SUM over months: 2670 (no)</text><text class="dg-mut" x="320" y="110" text-anchor="middle">latest month-end: 1670</text><text class="dg-mut" x="320" y="128" text-anchor="middle">or average: 1335</text>
<rect class="dg-box" x="430" y="20" width="200" height="140" rx="8"/>
<text class="dg-txt" x="530" y="44" text-anchor="middle">Non-additive</text><text class="dg-mut" x="530" y="70" text-anchor="middle">approval rate</text><text class="dg-mut" x="530" y="92" text-anchor="middle">avg of rates: 0.778 (no)</text><text class="dg-mut" x="530" y="110" text-anchor="middle">8 / 10 = 0.800</text><text class="dg-mut" x="530" y="128" text-anchor="middle">store counts</text>
<text class="dg-mut" x="10" y="182">Encode the rule once (semantic layer) so no tool can apply the wrong aggregation.</text>
</svg>''',
        },
        {
            'id': 'mixed-grain',
            'title': 'Mixed grain: a basket fee on line rows',
            'caption': 'A fee charged once per basket, repeated on each line, is summed once per line. Keep each '
                       'measure at its own grain or allocate it.',
            'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="mg-t mg-d" class="dg">
<title id="mg-t">Mixed grain double counting</title>
<desc id="mg-d">Basket B1 has three lines and a delivery fee of 4.99. Placed on each line, the fee is summed three times, 14.97. Across all baskets the summed fee is 22.95 while the fees charged were 8.98.</desc>
<rect class="dg-box" x="20" y="20" width="160" height="40" rx="6"/><text class="dg-txt" x="100" y="45" text-anchor="middle">basket B1, fee 4.99</text>
<g class="dg-warn"><rect x="240" y="10" width="200" height="30" rx="4"/><rect x="240" y="46" width="200" height="30" rx="4"/><rect x="240" y="82" width="200" height="30" rx="4"/></g>
<g class="dg-txt"><text x="250" y="30">line 1 bread, fee 4.99</text><text x="250" y="66">line 2 milk, fee 4.99</text><text x="250" y="102">line 3 coffee, fee 4.99</text></g>
<g class="dg-line"><line x1="180" y1="40" x2="240" y2="25"/><line x1="180" y1="40" x2="240" y2="61"/><line x1="180" y1="40" x2="240" y2="97"/></g>
<text class="dg-txt" x="460" y="66">B1 sums to 14.97</text>
<text class="dg-mut" x="20" y="140">All baskets: SUM over lines 22.95; fees charged 8.98.</text>
<text class="dg-mut" x="20" y="162">Fix: basket-grain fact, or allocate (lines sum to 4.99).</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Build a star schema from source rows at a declared grain, test it, and reproduce the three most '
                'common aggregation errors on real (invented) numbers.',
        'setup': '<p>Python 3.9 or later; nothing to install. Save <code>star_lab.py</code> and '
                 '<code>test_star.py</code> in one folder. All data is invented.</p>',
        'steps': [
            '<strong>Read the source</strong> at the top of <code>star_lab.py</code>. Merchant M-NEW is not in the '
            'merchant feed yet.',
            '<strong>Run it.</strong> <code>python star_lab.py</code>. The build generates a date dimension with a '
            'recursive CTE, assigns surrogate keys and maps T08 to the unknown merchant (-1).',
            '<strong>Read the grain tests.</strong> Each returns 0: unique grain, every key resolves, no rows lost.',
            '<strong>Additivity.</strong> Compare summed balances (2670) with the latest month-end (1670), and the '
            'average of rates (0.778) with the true rate (0.800).',
            '<strong>Mixed grain.</strong> The basket fee summed over lines is 22.95, against 8.98 charged.',
            '<strong>Star versus snowflake.</strong> Same answer, one join versus three.',
            '<strong>Run the tests.</strong> <code>python -m unittest test_star.py</code>.',
        ],
        'code': [
            {'title': 'star_lab.py: build, test and measure', 'lang': 'python', 'status': 'tested',
             'file': 'dim_model/star_lab.py', 'output': 'dim_model/star_lab'},
            {'title': 'test_star.py', 'lang': 'python', 'status': 'tested', 'file': 'dim_model/test_star.py'},
        ],
        'verify': '''<ul>
<li>59 date rows (January and February 2026), 2 month-ends; 10 fact rows; T08 on merchant -1.</li>
<li>All four grain and integrity tests return 0.</li>
<li>Approved spend: 2026-01 Everyday 227.05; 2026-02 Everyday 115.40, Leisure 310.00, Unknown 12.99.</li>
<li>Average of rates 0.778, true rate 0.800; fee 22.95 versus 8.98; star and snowflake identical.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a "not applicable" merchant member (-2) for cash withdrawals and load a withdrawal.</li>
<li>Build <code>fact_basket</code> at basket grain with the fee, and a line fact with an allocated fee that sums
correctly. Add a test.</li>
<li>Add a junk dimension for channel and contactless flags.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-balance-summed',
            'title': 'Deposits "grew" every quarter in a dashboard',
            'industry': 'Banking',
            'kind': 'Metric error',
            'context': 'A bank\'s deposits dashboard shows total deposits by quarter.',
            'architecture': 'Daily balance snapshot fact; BI tool default aggregation is SUM.',
            'volume': 'Illustrative: millions of accounts, one row per account per day.',
            'problem': 'Quarterly deposits appear about ninety times larger than the balance sheet.',
            'symptoms': '<ul><li>Quarter totals equal the sum of daily balances.</li><li>Month totals look '
                        'plausible only when one day is selected.</li></ul>',
            'impact': 'An executive briefing used the wrong figure.',
            'investigation': '<ol><li>Compare the dashboard with the general ledger at quarter-end.</li><li>Inspect '
                             'the metric definition: SUM over all dates.</li></ol>',
            'root_cause': 'A semi-additive measure was summed across time.',
            'mitigation': 'Restrict the dashboard to a single as-of date.',
            'solution': 'Define the balance metric in the semantic layer as the period-end value (and an average '
                        'balance metric separately); block SUM across dates.',
            'steps': '<ol><li>Define metrics.</li><li>Update dashboards to use them.</li><li>Reconcile to the ledger.'
                     '</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Period-end balance',
                     'src': '''SELECT d.quarter, SUM(f.balance) AS deposits_at_quarter_end
FROM fact_balance_snapshot f
JOIN dim_date d ON d.date_key = f.date_key
WHERE d.is_quarter_end = 1
GROUP BY d.quarter;'''},
            'alternatives': '<ul><li>A separate quarter-end snapshot fact.</li></ul>',
            'tradeoffs': 'Metric rules prevent misuse but need a semantic layer that tools respect.',
            'validation': 'Equals the balance sheet at each quarter-end.',
            'monitoring': 'Daily reconciliation of deposits to the ledger.',
            'interview': '"Balances are semi-additive, and the tool summed them over days. I defined period-end '
                         'and average balance metrics centrally and reconciled them to the ledger."',
        },
        {
            'id': 'sc-lost-facts',
            'title': 'Sales disappearing from the warehouse for new products',
            'industry': 'Retail',
            'kind': 'Data loss',
            'context': 'A retailer launches products weekly; the product master feed arrives a day after sales.',
            'architecture': 'Fact load joins sales to dim_product with an inner join to look up surrogate keys.',
            'volume': 'Illustrative: tens of thousands of products, a few hundred new each week.',
            'problem': 'Launch-day sales of new products are missing; total sales are below the till system.',
            'symptoms': '<ul><li>Source row count higher than fact row count on launch days.</li></ul>',
            'impact': 'Product launch performance under-reported.',
            'investigation': '<ol><li>Reconcile counts by day.</li><li>Find inner-join lookups dropping unmatched '
                             'product codes.</li></ol>',
            'root_cause': 'Inner-join key lookup with no unknown member for late dimensions.',
            'mitigation': 'Reload affected days after the product feed arrives.',
            'solution': 'Lookup with a LEFT JOIN to an unknown member (or create an inferred member with the '
                        'natural key), and re-point facts when the member arrives; add a source-to-fact count test.',
            'steps': '<ol><li>Add the unknown member.</li><li>Change lookups.</li><li>Add count reconciliation.'
                     '</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Lookup that never loses facts',
                     'src': '''INSERT INTO fact_sales (date_key, product_key, store_key, qty, amount)
SELECT s.date_key, COALESCE(p.product_key, -1), st.store_key, s.qty, s.amount
FROM stg_sales s
LEFT JOIN dim_product p ON p.product_code = s.product_code AND p.is_current = 1
JOIN dim_store st ON st.store_code = s.store_code;'''},
            'alternatives': '<ul><li>Inferred members: insert a placeholder product row with the natural key, '
                            'filled in later.</li></ul>',
            'tradeoffs': 'Unknown members keep totals right but need re-pointing; inferred members keep keys right '
                         'but add rows with missing attributes.',
            'validation': 'Source and fact counts and totals equal per day.',
            'monitoring': 'Count of facts on unknown members, alert if it persists.',
            'interview': '"Inner-join lookups dropped sales for products not yet in the dimension. I mapped them '
                         'to an unknown member, re-pointed them when the product arrived, and added count '
                         'reconciliation."',
        },
        {
            'id': 'sc-header-line',
            'title': 'Shipping revenue overstated in an order line fact',
            'industry': 'E-commerce',
            'kind': 'Modelling error',
            'context': 'An online shop reports product revenue and shipping revenue from one fact table.',
            'architecture': 'fact_order_line with a shipping_charge column copied from the order header.',
            'volume': 'Illustrative: orders average four lines.',
            'problem': 'Shipping revenue in reports is several times the payment provider\'s figure.',
            'symptoms': '<ul><li>Overstatement roughly equal to average lines per order.</li></ul>',
            'impact': 'Margin analysis wrong.',
            'investigation': '<ol><li>Check grain: line. Shipping is header grain.</li></ol>',
            'root_cause': 'Mixed grain in one fact.',
            'mitigation': 'Report shipping from the order header table.',
            'solution': 'Create fact_order at order grain for header measures, or allocate shipping to lines by '
                        'value with a rule that sums back to the header.',
            'steps': '<ol><li>Agree allocation rule with finance, or separate fact.</li><li>Rebuild.</li><li>'
                     'Reconcile with payments.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Allocate a header amount to lines',
                     'src': '''SELECT l.order_id, l.line_no, l.amount,
       h.shipping_charge * l.amount / SUM(l.amount) OVER (PARTITION BY l.order_id) AS shipping_allocated
FROM order_line l JOIN order_header h ON h.order_id = l.order_id;
-- rounding: put any remainder on the largest line so lines sum exactly to the header'''},
            'alternatives': '<ul><li>Two facts at two grains, joined through conformed dimensions.</li></ul>',
            'tradeoffs': 'Allocation enables line-level margin but is a business rule finance must own.',
            'validation': 'Allocated shipping sums to header shipping for every order.',
            'monitoring': 'Daily reconciliation with payments.',
            'interview': '"Shipping was a header measure on a line-grain fact, so it was multiplied by lines. I '
                         'separated the grains, and where finance needed line margin we allocated with a rule that '
                         'sums back exactly."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['grain'], 'format': 'Conceptual',
         'q': 'What is the grain of a fact table and why is it declared before choosing dimensions?',
         'hint': 'What does one row mean?',
         'solution': 'The grain states what one fact row represents (one row per card transaction). It determines '
                     'which dimensions are true to each row and which measures belong, and defines the uniqueness '
                     'test.',
         'why': 'Dimensions and measures must match the grain or results double count.',
         'alternatives': 'None; every fact needs a grain.',
         'mistakes': 'Choosing columns first and discovering the grain afterwards.',
         'interview': 'Grain first: it decides dimensions, measures and the uniqueness test.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['additivity'], 'format': 'Multiple choice',
         'q': 'Which measure is semi-additive?',
         'options': ['Sales amount', 'Account balance', 'Unit price', 'Quantity sold'], 'answer': 1,
         'hint': 'Can you sum it across time?',
         'solution': 'Balance sums across accounts at a point in time but not across time.',
         'why': 'It is a level, not a flow.', 'alternatives': 'Inventory on hand behaves the same way.',
         'mistakes': 'Summing balances across days.', 'interview': 'Levels are semi-additive; flows are additive.',
         'related': ['#diagrams']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['star', 'snowflake'], 'format': 'Conceptual',
         'q': 'What is the difference between a star and a snowflake schema, and which is the usual default?',
         'hint': 'Normalised dimensions.',
         'solution': 'A snowflake normalises dimensions into sub-tables; a star keeps each dimension as one wide '
                     'table. Stars are the usual default: fewer joins and simpler queries; the space saved by '
                     'snowflaking is usually small.',
         'why': 'Dimensions are small compared with facts.',
         'alternatives': 'Snowflake a very large, shared sub-dimension if it changes independently.',
         'mistakes': 'Snowflaking out of OLTP habit.', 'interview': 'Star by default; snowflake only with a reason.',
         'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['unknown-member'], 'format': 'Conceptual',
         'q': 'Why load a fact with a missing dimension key to an "unknown" member instead of dropping it?',
         'hint': 'Totals.',
         'solution': 'Dropping it makes totals wrong. An unknown member keeps the fact and its measures in every '
                     'total, visibly labelled, until the key can be corrected.',
         'why': 'Completeness of measures outweighs completeness of context.',
         'alternatives': 'Inferred members with the natural key.',
         'mistakes': 'Inner-join lookups during loading.', 'interview': 'Never lose a fact; label it unknown.',
         'related': ['#scenarios']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['design-steps'], 'format': 'Architecture design',
         'q': 'Apply the four design steps to an insurer\'s claim payments process.',
         'hint': 'Process, grain, dimensions, facts.',
         'solution': 'Process: claim payment. Grain: one row per payment transaction on a claim. Dimensions: '
                     'payment date, claim, policy, product, claimant, payee, payment method, handler. Facts: '
                     'payment amount, reserve change, tax.',
         'why': 'Each dimension is single-valued for a payment.',
         'alternatives': 'A claim snapshot fact for status over time (next chapter).',
         'mistakes': 'Including dimensions that are multi-valued per payment (all diagnoses).',
         'interview': 'Process, grain, dimensions true to the grain, facts.',
         'related': ['advanced-sql-data-modelling/fact-table-types']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['non-additive'], 'format': 'Scenario',
         'q': 'A dashboard shows the average of each branch\'s conversion rate as the bank\'s conversion rate. '
              'What is wrong and how do you fix it?',
         'hint': 'Ratio of sums versus average of ratios.',
         'solution': 'Averaging rates gives each branch equal weight regardless of volume. Store converted and '
                     'total counts, sum them, then divide.',
         'why': 'Ratios are non-additive.', 'alternatives': 'A volume-weighted average gives the same result.',
         'mistakes': 'Storing only the rate.', 'interview': 'Store the components, compute the ratio last.',
         'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['degenerate'], 'format': 'Conceptual',
         'q': 'What is a degenerate dimension? Give an example and a use.',
         'hint': 'A key without a table.',
         'solution': 'An identifier stored on the fact with no dimension table, such as an invoice or '
                     'transaction number. It is used to group lines of one invoice, to drill through to source and '
                     'to test the grain.',
         'why': 'All its descriptive context already lives in other dimensions.',
         'alternatives': 'A full dimension if the identifier has its own attributes.',
         'mistakes': 'Creating a dimension with one column.', 'interview': 'Transaction IDs live on the fact.',
         'related': ['#diagrams']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['date-dimension'], 'format': 'Conceptual',
         'q': 'Why use a date dimension instead of date functions in every query?',
         'hint': 'Fiscal calendars and holidays.',
         'solution': 'It holds attributes once (fiscal periods, holidays, month-end flags, week numbering), so '
                     'every report uses the same calendar rules, and it allows filtering without functions on the '
                     'fact\'s date key.',
         'why': 'Consistency and sargable filters.',
         'alternatives': 'A shared calendar view.',
         'mistakes': 'Each report computing its own fiscal month.',
         'interview': 'A generated date dimension makes calendar rules consistent.',
         'related': ['advanced-sql-data-modelling/execution-plans-query-tuning']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['mixed-grain'], 'format': 'Debugging',
         'q': 'Shipping revenue is overstated by roughly the average number of lines per order. What is the cause '
              'and what are the two fixes?',
         'hint': 'Header measure, line grain.',
         'solution': 'Mixed grain: a header-level measure was repeated on line rows. Fix by a separate '
                     'order-grain fact for header measures, or by allocating the header amount to lines with a '
                     'rule that sums back exactly.',
         'why': 'Each measure must live at its own grain.',
         'alternatives': 'Store on the first line only, which is fragile.',
         'mistakes': 'Dividing by line count in reports.',
         'interview': 'Mixed grain; separate the grains or allocate.', 'related': ['#scenarios']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['role-playing'], 'format': 'Conceptual',
         'q': 'An order fact has order date, ship date and delivery date. How do you model the dates?',
         'hint': 'One table, three roles.',
         'solution': 'Three foreign keys to the same date dimension, exposed as three role-playing views or '
                     'aliases (order_date, ship_date, delivery_date) with clearly named attributes.',
         'why': 'One calendar, several meanings.',
         'alternatives': 'Separate physical date tables, which duplicate maintenance.',
         'mistakes': 'Joining all three keys to one alias.',
         'interview': 'Role-playing views over one date dimension.', 'related': ['#concepts']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['junk'], 'format': 'Configuration',
         'q': 'A card fact has six yes/no flags. How should they be modelled?',
         'hint': 'Combinations.',
         'solution': 'A junk dimension containing each combination of the flags actually seen (at most 64), with '
                     'one key on the fact. It keeps the fact narrow and the flags readable.',
         'why': 'Avoids many tiny dimensions or wide fact rows.',
         'alternatives': 'Flags on the fact if few and rarely used for filtering.',
         'mistakes': 'One dimension per flag.', 'interview': 'Low-cardinality flags go in a junk dimension.',
         'related': ['#concepts']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['tests'], 'format': 'Configuration',
         'q': 'List the tests every fact table load should run.',
         'hint': 'Grain, keys, reconciliation.',
         'solution': 'Grain uniqueness on the declared key; every foreign key resolves (unknown members allowed); '
                     'source-to-fact row counts and measure totals reconcile; no unexpected NULL measures; '
                     'unknown-member usage within limits.',
         'why': 'They catch the common failures automatically.',
         'alternatives': 'Statistical anomaly checks on volumes.',
         'mistakes': 'Testing only row counts.', 'interview': 'Grain, keys, reconciliation, nulls, unknowns.',
         'related': ['#lab']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['obt'], 'format': 'Technology selection',
         'q': 'A team wants one wide table instead of a star on a columnar warehouse. When do you agree?',
         'hint': 'Single use versus shared, history.',
         'solution': 'Agree for a single, stable use case (a feature table for one model, a narrow dashboard) '
                     'built from the star. Prefer the star for shared analytics: conformed dimensions, history '
                     'handling, smaller updates when attributes change and consistent metrics.',
         'why': 'Wide tables are a serving shape, not a system of record for analytics.',
         'alternatives': 'Wide views over the star.',
         'mistakes': 'Replacing the star with many wide tables with diverging logic.',
         'interview': 'Wide tables as derived serving layers; stars as the governed model.',
         'related': ['advanced-sql-data-modelling/mdm-reference-semantic-layers']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['atomic'], 'format': 'Architecture design',
         'q': 'Finance asks for a monthly revenue fact only. Why would you still build an atomic fact, and how do '
              'you serve the monthly need?',
         'hint': 'Questions change.',
         'solution': 'Atomic facts answer future questions (by day, by product, by customer) and can be '
                     'reconciled to source; monthly summaries are derived from them as aggregate facts or '
                     'materialised views, with tests that they equal the atomic totals.',
         'why': 'Detail cannot be recovered from aggregates.',
         'alternatives': 'Build monthly first when the source only provides monthly data.',
         'mistakes': 'Building only aggregates, then rebuilding when questions change.',
         'interview': 'Atomic first; aggregates are derived and reconciled.', 'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['semantic'], 'format': 'Architecture design',
         'q': 'How do you stop every BI tool from summing balances or averaging rates incorrectly?',
         'hint': 'Encode aggregation rules once.',
         'solution': 'Define metrics centrally (semantic layer or metric store) with their aggregation rule '
                     '(sum, last value over time, ratio of sums) and certified status; expose metrics rather than '
                     'raw columns to tools; test metric results against reconciled figures.',
         'why': 'Rules in one place cannot diverge.',
         'alternatives': 'Pre-aggregated tables per use.',
         'mistakes': 'Relying on documentation alone.',
         'interview': 'Metrics with aggregation rules, defined once and certified.',
         'related': ['advanced-sql-data-modelling/mdm-reference-semantic-layers']},
    ],
    'mistakes': [
        {'title': 'No declared grain', 'why': 'Measures and dimensions drift to different grains.',
         'detect': 'No uniqueness test is possible; totals change with joins.',
         'instead': 'Write the grain statement first and test it.', 'caveat': 'None.'},
        {'title': 'Summing semi-additive measures over time', 'why': 'Totals become meaningless.',
         'detect': 'Balances growing with the number of days in the period.',
         'instead': 'Period-end or average, defined centrally.', 'caveat': 'Flows such as deposits made are additive.'},
        {'title': 'Storing ratios', 'why': 'Ratios cannot be re-aggregated.',
         'detect': 'Averages of percentages in reports.', 'instead': 'Store numerator and denominator.',
         'caveat': 'Display-only ratios at a fixed grain can be stored as well, never instead.'},
        {'title': 'Inner-join key lookups', 'why': 'Facts with unknown keys disappear.',
         'detect': 'Source-to-fact count differences.', 'instead': 'Unknown or inferred members.',
         'caveat': 'If a missing key is a hard error by contract, fail the load instead.'},
    ],
    'decision': {
        'intro': 'Common dimensional design choices.',
        'rows': [
            ('Default dimension shape', 'Star (denormalised)', 'Fewer joins, simpler queries.'),
            ('Fact grain', 'Atomic (lowest available)', 'Derive aggregates; detail cannot be recovered.'),
            ('Measure at a different grain', 'Separate fact or allocation', 'Avoid mixed grain.'),
            ('Missing dimension member', 'Unknown or inferred member', 'Never lose facts.'),
            ('Several dates on a fact', 'Role-playing date views', 'One calendar.'),
            ('Many flags', 'Junk dimension', 'Narrow fact, readable flags.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'What are the four dimensional design steps, in order?',
             'options': ['Facts, dimensions, grain, process', 'Process, grain, dimensions, facts',
                         'Grain, process, facts, dimensions', 'Dimensions, facts, process, grain'], 'answer': 1,
             'explain': 'Process first, then grain.', 'topic': 'Design steps'},
            {'q': 'In the lab, what is the summed fee over basket lines?',
             'options': ['8.98', '22.95', '4.99', '14.97'], 'answer': 1, 'explain': 'Each fee repeats per line.',
             'topic': 'Lab'},
            {'q': 'An approval rate should be computed as:',
             'options': ['The average of stored rates', 'Sum of approved divided by sum of transactions',
                         'The maximum rate', 'The median of rates'], 'answer': 1,
             'explain': 'Ratio of sums.', 'topic': 'Additivity'},
            {'q': 'Which key identifies a dimension row inside the warehouse?',
             'options': ['Natural key', 'Surrogate key', 'Degenerate key', 'Date key only'], 'answer': 1,
             'explain': 'Warehouse-assigned.', 'topic': 'Keys'},
            {'q': 'A transaction number kept on the fact without a dimension table is:',
             'options': ['A junk dimension', 'A degenerate dimension', 'A role-playing dimension', 'A measure'],
             'answer': 1, 'explain': 'It has no attributes of its own.', 'topic': 'Degenerate dimensions'},
            {'q': 'Why does a snowflake need more joins than a star for the same question?',
             'options': ['Its facts are bigger', 'Its dimensions are split into sub-tables',
                         'It has no surrogate keys', 'It uses views'], 'answer': 1,
             'explain': 'Hierarchy levels are separate tables.', 'topic': 'Snowflake'},
        ],
        'assignment': '<p>Design a star for a business process you know (or loan repayments at a bank): grain '
                      'statement, dimensions with five attributes each, measures classified by additivity, unknown '
                      'members, and the load tests. Implement a small version by adapting <code>star_lab.py</code> '
                      'and make all tests return 0.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: grain 2, dimensions 2, measures and additivity 2, '
                   'unknown handling 2, tests run 2. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Process, grain, dimensions, facts.', 'Grain is a sentence and a uniqueness test.',
                  'Additive, semi-additive, non-additive.', 'Store components, compute ratios last.',
                  'Unknown members keep totals right.', 'One grain per fact table.', 'Star by default.'],
        'terms': [('Fact', 'Measurements of a business event at a declared grain.'),
                  ('Dimension', 'Descriptive context used to filter and group.'),
                  ('Grain', 'What one fact row represents.'),
                  ('Degenerate dimension', 'An identifier on the fact without a dimension table.'),
                  ('Junk dimension', 'Combinations of low-cardinality flags.'),
                  ('Role-playing dimension', 'One dimension used in several roles.')],
        'configs': [('Surrogate key', 'Warehouse-assigned integer', 'Every dimension'),
                    ('Unknown member', 'Key -1', 'Missing keys'), ('Not applicable', 'Key -2', 'Inapplicable keys'),
                    ('Date key', 'YYYYMMDD integer', 'Readable and sortable')],
        'practices': ['Build atomic facts first.', 'Test grain and keys on every load.', 'Reconcile to source.',
                      'Encode aggregation rules centrally.'],
        'talking': ['Most dimensional errors are grain errors.', 'Never lose a fact.', 'Balances are levels, not '
                    'flows.'],
    },
    'references': [
        {'title': 'Kimball Group: Dimensional Modeling Techniques',
         'url': 'https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/',
         'version': 'Current', 'note': 'Four-step design, grain, additivity, special dimensions.'},
        {'title': 'Kimball Group: Declare the Grain',
         'url': 'https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/grain/',
         'version': 'Current', 'note': 'Grain declaration.'},
        {'title': 'dbt documentation: Data tests', 'url': 'https://docs.getdbt.com/docs/build/data-tests',
         'version': 'dbt 1.8+', 'note': 'unique, not_null and relationships tests for models.'},
        {'title': 'SQLite documentation: Date and Time Functions', 'url': 'https://www.sqlite.org/lang_datefunc.html',
         'version': 'SQLite 3.40', 'note': 'Used to generate the date dimension.'},
    ],
}
