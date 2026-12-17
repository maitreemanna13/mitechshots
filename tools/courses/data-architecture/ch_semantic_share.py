"""Chapter: Semantic layers and data sharing (Module 10).

Original explanations, examples and diagrams. Tested code: tools/course_code/semantic. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'semantic-layer-sharing',
    'title': 'Semantic Layers and Data Sharing at Platform Scale',
    'description': 'A semantic layer as a platform component: routing to pre-aggregates safely, enforcing row policies, '
                   'and choosing live sharing or replication.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 with its bundled SQLite. Data volumes and transfer costs are labelled assumptions.',
    'lab_minutes': 40,
    'prerequisites': ['Master data, reference data and semantic layers (Module 1).', 'Integrating batch and streaming, and data sharing (Module 4).'],
    'objectives': [
        'Place a semantic layer in a platform design: what it owns and what it must not.',
        'Route metric queries to pre-aggregates only when the answer stays correct.',
        'Explain why distinct counts and ratios cannot be rolled up naively.',
        'Enforce row-level policies in the semantic layer so no query shape can bypass them.',
        'Choose live sharing or replication for a consumer in another region from query volume and change volume.',
    ],
    'why': '<p>Calder Mutual\'s dashboards ran against a 100,000-row orders table (millions in production) and were slow, so a team built daily aggregates. Within a week, a report showed 72,956 customers for the month, though the company has 5,000: it had summed daily distinct counts. A partner portal built on the same aggregates showed every region\'s revenue to a partner entitled to one.</p>'
           '<p>The lab builds a small semantic layer over SQLite. It answers revenue, orders and average order value from a 2,400-row aggregate and sends distinct customers to the base table. It shows the two classic errors: summed daily distinct counts (72,956 against 5,000) and the average of group averages (135.07 against 117.06). A row policy for a partner is added to every compiled query, so asking for another region returns nothing. Finally, for a consumer in another region, live sharing costs less below 75 queries a day and replication above it.</p>',
    'roles': ['Data Architect', 'Analytics Engineer', 'Data Engineer'],
    'outcomes': ['A semantic layer design with routing and policy rules.', 'Checks for non-additive metrics.', 'A share-or-replicate rule.'],
    'concepts': {
        'simple': ul(
            '<strong>Semantic layer</strong>: one place where metrics, dimensions and their meaning are defined, which tools query instead of raw tables.',
            '<strong>Pre-aggregate</strong>: a smaller table of totals at a coarser grain, used to answer queries faster.',
            '<strong>Additive metric</strong>: one whose totals can be added up, such as revenue or order count.',
            '<strong>Row policy</strong>: a rule that limits which rows a consumer can see.',
            '<strong>Data sharing</strong>: giving another team or company access to data without copying it by hand.'),
        'intermediate': '''
<p><strong>What the layer owns.</strong> Metric definitions (expression, grain, filters), allowed dimensions, routing to physical tables, access policies and caching. It does not own transformation logic that belongs in pipelines, or the data itself. Products include dbt\'s semantic layer (MetricFlow), Cube, LookML in Looker and Power BI semantic models; the design questions are the same in each.</p>
<p><strong>Routing to pre-aggregates.</strong> A query can use an aggregate when its dimensions and filters are all in the aggregate\'s grain and every metric can be computed from the aggregate\'s columns. In the lab, revenue and orders by region read 2,400 rows instead of 100,000. Average order value is computed as a ratio of sums (sum of revenue ÷ sum of orders), which the aggregate supports.</p>
<p><strong>Non-additive metrics.</strong> Distinct counts cannot be added across groups: a customer who orders on several days is counted once a day. Summing daily distinct counts in the lab gives 72,956 instead of 5,000. Averages of averages weight small groups like large ones: 135.07 instead of 117.06. The layer must send such metrics to a table at the right grain or to sketches designed for merging (such as HyperLogLog), with their approximation stated.</p>''',
        'advanced': '''
<p><strong>Policies in the layer, not in each tool.</strong> When every tool writes its own filters, one forgets. In the lab the partner\'s policy (<code>region = \'north\'</code>) is appended to every compiled query with AND, so asking for south returns nothing, and filter values are bound as parameters so a crafted value cannot change the SQL. Keep the warehouse\'s own row and column security as a second line, because some users will query tables directly.</p>
<p><strong>Refuse the undefined.</strong> A layer that accepts unknown metrics or dimensions becomes a pass-through. The lab refuses <code>margin</code> and <code>email</code>. New metrics arrive by review, with an owner and tests that compare the routed answer with the base table, as <code>test_semantic.py</code> does.</p>
<p><strong>Sharing across regions.</strong> A live share lets a consumer query your data in place; if they are in another region, each query moves data across regions. Replication copies changes to their region once and they query locally. With 2 GB read per query and 150 GB of daily change, sharing transfers less below 75 queries a day and replication above it. Some platforms require replication before sharing to another region; check yours.</p>''',
        'architect': '''
<p><strong>One definition, many tools.</strong> The value of a semantic layer is that a metric means the same in a dashboard, a notebook, an API and a partner extract. Measure that: reconcile each tool\'s answer for key metrics against the layer regularly.</p>
<p><strong>Performance is a design choice.</strong> Decide which aggregates to build from query logs (most frequent dimension sets), and cache results with lifetimes tied to data freshness. Report the share of queries served from aggregates.</p>
<p><strong>Sharing is a product with a contract.</strong> For each recipient: what objects, which rows and columns, freshness, how they are told of changes, how access is revoked and audited, and who pays for compute and transfer. Open protocols such as Delta Sharing let recipients use different tools; vendor sharing may be simpler inside one platform.</p>
<p><strong>Keep the layer thin and available.</strong> If every dashboard depends on it, the semantic layer needs an availability objective, scaling and a failure plan like any serving component.</p>''',
    },
    'diagrams': [
        {'id': 'routing', 'title': 'Routing a metric query',
         'caption': 'From the lab. The layer checks grain and additivity before using the aggregate, and always adds the consumer\'s policy.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="sm-t sm-d" class="dg">
<title id="sm-t">Semantic layer routing</title>
<desc id="sm-d">A tool asks for metrics by dimensions. The semantic layer checks names, adds the consumer row policy, then routes: if all dimensions are in the aggregate grain and all metrics are additive or ratios of sums, it reads agg_daily with 2,400 rows; otherwise, such as distinct customers, it reads orders with 100,000 rows.</desc>
<rect class="dg-box" x="10" y="80" width="110" height="44" rx="6"/><rect class="dg-acc" x="160" y="60" width="170" height="84" rx="6"/>
<rect class="dg-box" x="390" y="20" width="230" height="44" rx="6"/><rect class="dg-warn" x="390" y="140" width="230" height="44" rx="6"/>
<g class="dg-line"><line x1="120" y1="102" x2="160" y2="102"/><line x1="330" y1="90" x2="390" y2="42"/><line x1="330" y1="114" x2="390" y2="162"/></g>
<g class="dg-txt"><text x="22" y="98">dashboard,</text><text x="22" y="114">API, partner</text><text x="172" y="84">semantic layer</text><text x="402" y="40">agg_daily: 2,400 rows</text><text x="402" y="160">orders: 100,000 rows</text></g>
<g class="dg-mut"><text x="172" y="104">check names</text><text x="172" y="120">add row policy</text><text x="172" y="136">route</text><text x="402" y="56">revenue, orders, aov</text><text x="402" y="176">distinct customers</text></g></svg>'''},
        {'id': 'share', 'title': 'Live share or replicate for another region',
         'caption': 'From the lab, with 2 GB per query and 150 GB of daily change. Transfer per day in cost units.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="sr-t sr-d" class="dg">
<title id="sr-t">Share or replicate</title>
<desc id="sr-d">At 10 queries a day sharing transfers 20 units against 150 for replication; at 50, 100 against 150; at 100, 200 against 150; at 500, 1,000 against 150. Break-even is 75 queries a day.</desc>
<g class="dg-mut"><text x="10" y="34">10 queries/day</text><text x="10" y="74">50 queries/day</text><text x="10" y="114">100 queries/day</text><text x="10" y="154">500 queries/day</text></g>
<rect class="dg-acc" x="140" y="22" width="9" height="14" rx="2"/><rect class="dg-box" x="140" y="38" width="68" height="10" rx="2"/>
<rect class="dg-acc" x="140" y="62" width="45" height="14" rx="2"/><rect class="dg-box" x="140" y="78" width="68" height="10" rx="2"/>
<rect class="dg-warn" x="140" y="102" width="90" height="14" rx="2"/><rect class="dg-box" x="140" y="118" width="68" height="10" rx="2"/>
<rect class="dg-warn" x="140" y="142" width="450" height="14" rx="2"/><rect class="dg-box" x="140" y="158" width="68" height="10" rx="2"/>
<g class="dg-txt"><text x="220" y="34">share 20 · replicate 150</text><text x="220" y="74">share 100 · replicate 150</text><text x="240" y="114">share 200 · replicate 150</text><text x="460" y="182">share 1,000</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Build a semantic layer that routes to a pre-aggregate only when correct, enforces a partner\'s row policy, and decides between sharing and replication.',
        'setup': '<p>Python 3.10 or later; SQLite is included. Nothing to install. Transfer costs are in placeholder units; use current prices for real decisions.</p>',
        'steps': [
            '<strong>Read</strong> <code>semantic.py</code>. What two conditions must hold to use <code>agg_daily</code>?',
            '<strong>Run</strong> <code>python semantic_lab.py</code>. Check one routed answer against the base table by hand in SQL.',
            '<strong>Add</strong> a metric <code>revenue_per_customer</code>. Can it use the aggregate? Make the layer route it correctly.',
            '<strong>Add</strong> a monthly aggregate with a distinct customer count and route <code>customers</code> by month to it.',
            '<strong>Try</strong> to make <code>partner_north</code> see south through any argument. Explain why it fails.',
            '<strong>Change</strong> the sharing inputs for a consumer you know and find the break-even query rate.',
        ],
        'code': [
            tested('semantic.py: metrics, routing, policies', 'semantic/semantic.py'),
            tested('semantic_lab.py', 'semantic/semantic_lab.py', 'semantic/semantic_lab'),
            tested('test_semantic.py', 'semantic/test_semantic.py'),
        ],
        'verify': ul('Revenue, orders and aov by region read agg_daily (2,400 rows); customers read orders (100,000).', 'Summed daily distinct counts: 72,956 against 5,000.', 'Average of averages 135.07 against 117.06.', 'partner_north sees only north; south returns nothing.', 'Break-even at 75 queries a day.'),
        'extend': ul('Add a result cache keyed by compiled SQL, cleared when agg_daily is rebuilt.', 'Add column policies that hide amount from one consumer.'),
    },
    'scenarios': [
        {'id': 'sc-distinct', 'title': 'Seventy-three thousand customers', 'industry': 'Insurance', 'kind': 'Non-additive metric', 'context': 'A monthly report summed customer counts from daily aggregates.', 'architecture': 'BI tool over pre-aggregated tables.', 'volume': 'Illustrative.',
         'problem': 'The report showed far more customers than exist.', 'symptoms': ul('Monthly customers larger than the customer master.'), 'impact': 'Wrong figures in a board pack.',
         'investigation': ol('Traced the report\'s SQL to SUM over daily distinct counts.'), 'root_cause': 'Distinct counts treated as additive.', 'mitigation': 'Recomputed from the base table.',
         'solution': 'Distinct metrics are flagged non-additive in the semantic layer and routed to the right grain.',
         'steps': ol('Flag additivity.', 'Route by grain.', 'Test against base.'), 'code': snippet('Wrong and right', '''-- wrong: counts a customer once per day
SELECT SUM(daily_customers) FROM agg_daily;
-- right: distinct over the period
SELECT COUNT(DISTINCT customer_id) FROM orders WHERE day BETWEEN 0 AND 29;'''),
         'alternatives': ul('Mergeable sketches with stated error.'), 'tradeoffs': 'Base-table queries are slower.', 'validation': 'Routed answer equals base answer.', 'monitoring': 'Reconciliation of key metrics.',
         'interview': '"Additivity is part of a metric\'s definition."'},
        {'id': 'sc-partner', 'title': 'A partner saw every region', 'industry': 'Retail', 'kind': 'Policy bypass', 'context': 'A partner portal filtered by region in its own code.', 'architecture': 'Portal querying shared aggregates.', 'volume': 'Illustrative.',
         'problem': 'A new chart omitted the filter.', 'symptoms': ul('Partner saw other regions\' revenue.'), 'impact': 'Contract breach risk.',
         'investigation': ol('Found filters written per chart.'), 'root_cause': 'Policy enforced in each tool, not centrally.', 'mitigation': 'Removed the chart.',
         'solution': 'Row policies applied by the semantic layer to every query, plus warehouse row security underneath.',
         'steps': ol('Central policy.', 'Parameters for values.', 'Second line in the warehouse.'), 'code': snippet('Policy applied on compile', '''sql += " WHERE " + " AND ".join(user_conditions + [policy_for(consumer)])''', 'python'),
         'alternatives': ul('Separate share per partner with only their rows.'), 'tradeoffs': 'Policies to maintain.', 'validation': 'Tests that try to bypass the policy.', 'monitoring': 'Audit of queries per consumer.',
         'interview': '"Security that every tool must remember is security one tool will forget."'},
        {'id': 'sc-egress', 'title': 'The share that cost more than a copy', 'industry': 'Media', 'kind': 'Cross-region transfer', 'context': 'A partner in another region queried a live share heavily.', 'architecture': 'Live share across regions.', 'volume': 'Illustrative.',
         'problem': 'Transfer charges grew with the partner\'s usage.', 'symptoms': ul('Cross-region bytes far above daily change volume.'), 'impact': 'Unbudgeted cost.',
         'investigation': ol('Compared bytes read per day with daily change.'), 'root_cause': 'Query volume above break-even.', 'mitigation': 'Rate-limited the partner.',
         'solution': 'Replicated the shared tables to the partner\'s region; they query locally.',
         'steps': ol('Measure query bytes.', 'Compare with change volume.', 'Replicate above break-even.'), 'code': snippet('Break-even', '''break_even_queries_per_day = daily_change_gb / gb_read_per_query''', 'text'),
         'alternatives': ul('Share pre-aggregated data only.'), 'tradeoffs': 'Replication lag and storage in two regions.', 'validation': 'Transfer per day after the change.', 'monitoring': 'Bytes shared per recipient.',
         'interview': '"Share when they read little; replicate when they read a lot."'},
    ],
    'questions': [
        Q(1, 'E', 'what', 'Conceptual', 'What is a semantic layer for?', 'Meaning.', 'Defining metrics, dimensions and their meaning once, so every tool computes them the same way.', 'One definition, many tools.', 'Definitions per tool.', 'Copying SQL between dashboards.', 'Define once.'),
        Q(2, 'E', 'additive', 'Multiple choice', 'Which metric can be summed across days from daily totals?', 'Additivity.', 'Revenue.', 'Sums add up.', 'Sketches for distinct counts.', 'Summing distinct counts.', 'Sums add; distinct counts do not.', '#concepts',
          options=['Revenue', 'Distinct customers', 'Average order value as an average of averages', 'Median order value'], answer=0),
        Q(3, 'E', 'route', 'Conceptual', 'When can a query use a pre-aggregate?', 'Grain and metrics.', 'When all its dimensions and filters are in the aggregate\'s grain and every metric can be computed from the aggregate\'s columns.', 'Fast and correct.', 'Always use base.', 'Routing distinct counts to sums.', 'Grain plus additivity.', '#lab'),
        Q(4, 'E', 'ratio', 'Conceptual', 'How should average order value be computed from an aggregate?', 'Ratio of sums.', 'Sum of revenue divided by sum of orders, not the average of group averages.', 'Weights by size.', 'From base.', 'Average of averages.', 'Ratio of sums.', '#lab'),
        Q(5, 'I', 'sql', 'SQL', 'agg_daily(day, region, revenue, orders). Compute average order value by region correctly.', 'Sums first.', 'SELECT region, SUM(revenue) * 1.0 / SUM(orders) AS aov\nFROM agg_daily\nGROUP BY region;', 'Correct ratio.', 'Compute from base.', 'AVG(revenue / orders).', 'Divide sums.', '#lab',
          output='One row per region; equal to SUM(amount) / COUNT(*) on the base table.'),
        Q(6, 'I', 'coding', 'Coding', 'Write can_use_agg(dims, metrics, agg_dims, additive) returning True when the aggregate may answer.', 'Subset and all.', 'def can_use_agg(dims, metrics, agg_dims, additive):\n    return set(dims) <= set(agg_dims) and all(m in additive for m in metrics)', 'The lab\'s routing rule.', 'Cost-based choice among several aggregates.', 'Ignoring filters.', 'Grain and additivity.', '#lab',
          output="(['region'], ['revenue'], {'day','region'}, {'revenue'}) gives True; with ['customers'] False."),
        Q(7, 'I', 'policy', 'Scenario', 'Why enforce row policies in the semantic layer rather than in each tool?', 'Forgetting.', 'One central rule applies to every query shape; per-tool filters get omitted. Keep warehouse row security underneath for direct access.', 'Defence in depth.', 'Separate shares per partner.', 'Per-chart filters.', 'Central plus database.', '#scenarios'),
        Q(8, 'I', 'params', 'Scenario', 'Why bind filter values as parameters when compiling SQL?', 'Injection.', 'So a crafted value cannot change the query, for example to escape a row policy; the lab test tries exactly that.', 'Safety.', 'Allow-lists of values.', 'String formatting user input.', 'Values are data, not SQL.', '#lab'),
        Q(9, 'A', 'which-aggs', 'Architecture design', 'How do you decide which aggregates to build?', 'Query logs.', 'From the most frequent dimension sets and slowest queries in logs, weighed against build cost and freshness; then measure the share of queries they serve.', 'Data-driven performance.', 'Aggregate everything.', 'Guessing.', 'Logs decide.', '#concepts'),
        Q(10, 'A', 'share', 'Scenario', 'A consumer in another region reads 2 GB per query and your data changes by 150 GB a day. When should you replicate?', 'Break-even.', 'Above 75 queries a day, when per-query transfer exceeds copying the daily change once.', 'Cost by volume.', 'Share aggregates only.', 'Sharing by default.', 'Change ÷ bytes per query.', '#lab'),
        Q(11, 'A', 'refuse', 'Conceptual', 'Why should the layer refuse undefined metrics and dimensions?', 'Governance.', 'Otherwise it becomes a pass-through and definitions drift; new metrics should arrive by review with an owner and tests.', 'Keeps meaning governed.', 'Sandbox for exploration.', 'Accepting any SQL.', 'Defined or refused.', '#concepts'),
        Q(12, 'A', 'distinct', 'Scenario', 'How can you answer distinct counts over many periods quickly?', 'Mergeable sketches.', 'Store mergeable sketches such as HyperLogLog per period and merge them, stating the approximation; or keep an aggregate at the needed grain.', 'Speed with stated error.', 'Base table queries.', 'Summing distinct counts.', 'Merge sketches, not counts.', '#concepts'),
        Q(13, 'X', 'contract', 'Open-ended', 'What does a data-sharing contract with a partner cover?', 'Product.', 'Objects, rows and columns, freshness, change notice, revocation, audit, who pays for compute and transfer, and support.', 'Sharing is a product.', 'Ad hoc extracts.', 'Granting access and forgetting it.', 'Scope, terms, exit.', '#concepts'),
        Q(14, 'X', 'availability', 'Open-ended', 'Why does a semantic layer need an availability objective?', 'Dependency.', 'Every dashboard and API depends on it; if it fails, all fail. It needs scaling, monitoring and a failure plan.', 'It is serving infrastructure.', 'Direct table fallback.', 'Treating it as configuration only.', 'Critical path component.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design the semantic layer and sharing for the 10 TB-a-day platform.', 'Components.', 'Governed metric definitions with additivity; aggregates chosen from logs with routing tests; row and column policies in the layer and the warehouse; caching tied to freshness; sharing contracts per recipient; share or replicate by break-even; reconciliation and availability monitoring.', 'Complete design.', 'Tool-specific definitions.', 'Ignoring policy and cost.', 'Define, route, protect, share.', '#lab'),
    ],
    'mistakes': [
        M('Summing distinct counts', 'They look like numbers.', 'Inflated counts.', 'Flag non-additive; route by grain.', 'None.'),
        M('Averaging averages', 'Convenient.', 'Wrong weights.', 'Ratio of sums.', 'Equal-size groups.'),
        M('Policies in each tool', 'Fast to build.', 'One tool leaks.', 'Central policy plus database security.', 'None.'),
        M('Sharing across regions without counting reads', 'No copy needed.', 'Transfer cost grows.', 'Break-even check.', 'Low query volume.')],
    'decision': {'intro': 'Where should a metric query be answered?', 'rows': [
        ('Additive metrics, dimensions in aggregate grain', 'Pre-aggregate', 'Fewer rows, same answer.'),
        ('Distinct counts across periods', 'Base table, aggregate at that grain, or sketches', 'Not additive.'),
        ('Ratios', 'Ratio of summed parts', 'Correct weighting.'),
        ('Consumer with row limits', 'Layer adds policy; database enforces too', 'Defence in depth.'),
        ('Consumer in another region, heavy use', 'Replicate to their region', 'Above break-even.')]},
    'assessment': {
        'quiz': [
            Z('Rows', 'Rows read for revenue by region in the lab?', ['2,400', '100,000', '60', '4'], 'From agg_daily.'),
            Z('Cust', 'Sum of daily distinct customers?', ['72,956', '5,000', '30', '150,000'], 'Counted once per day.'),
            Z('AOV', 'True average order value?', ['117.06', '135.07', '90.05', '200.55'], 'Ratio of sums.'),
            Z('Pol', 'What does partner_north get when asking for south?', ['No rows', 'South revenue', 'An error', 'All regions'], 'Policy ANDed.'),
            Z('BE', 'Share or replicate break-even?', ['75 queries/day', '150 queries/day', '2 queries/day', '10 queries/day'], '150 ÷ 2.'),
            Z('Route', 'Where are distinct customers answered?', ['orders (base)', 'agg_daily', 'A cache', 'Nowhere'], 'Not additive.')],
        'assignment': '<p>For a set of dashboards you know, list the five most used metrics with their additivity, design one aggregate and its routing rule, write row policies for one external consumer, and decide share or replicate for one consumer with your own numbers. Extend the lab to test your routing rule against the base table.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: metrics and additivity 3, aggregate and routing 3, policy and sharing 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Define metrics once, with additivity.', 'Route to aggregates only when grain and metrics allow.', 'Distinct counts and averages do not add.', 'Policies in the layer and the database.', 'Share below break-even, replicate above.'],
        'terms': [('Semantic layer', 'Governed definitions of metrics and dimensions.'), ('Aggregate awareness', 'Routing queries to pre-aggregates when valid.'), ('Additive', 'Can be summed across groups.'), ('Row policy', 'Rule limiting visible rows.'), ('Live share', 'Access to data in place, without copies.')],
        'configs': [('metric type: simple, ratio, distinct', 'semantic layer', 'Drives routing'), ('pre-aggregations', 'Cube', 'Aggregate tables'), ('row access policy', 'warehouse', 'Second line of security')],
        'practices': ['Test routed answers against base tables.', 'Bind values as parameters.', 'Measure bytes per share recipient.'],
        'talking': ['Additivity is part of a metric\'s definition.', 'Security every tool must remember is security one tool forgets.', 'Share when they read little; replicate when they read a lot.']},
    'references': [
        {'title': 'dbt: about MetricFlow', 'url': 'https://docs.getdbt.com/docs/build/about-metricflow', 'version': 'current', 'note': 'Semantic models and metrics.'},
        {'title': 'Cube: pre-aggregations', 'url': 'https://cube.dev/docs/product/caching/using-pre-aggregations', 'version': 'current', 'note': 'Aggregate routing.'},
        {'title': 'Looker: aggregate awareness', 'url': 'https://cloud.google.com/looker/docs/aggregate_awareness', 'version': 'current', 'note': 'Choosing aggregate tables.'},
        {'title': 'Delta Sharing protocol', 'url': 'https://github.com/delta-io/delta-sharing/blob/main/PROTOCOL.md', 'version': 'main', 'note': 'Open protocol for sharing tables.'},
        {'title': 'Apache DataSketches: HyperLogLog', 'url': 'https://datasketches.apache.org/docs/HLL/HllSketches.html', 'version': 'current', 'note': 'Mergeable distinct count sketches.'}],
}
