"""Data modelling challenges, joining two fact tables, and enterprise data quality KPIs. Every code example is tested in
test_factjoin.py and test_dqkpi.py (PySpark 3.5)."""
from docmerge import *

def summary(lines):
    return ('<div style="background: #f7e1e8; border-radius: 18px; padding: 18px 22px; margin-top: 14px;">'
            '<strong style="font-size: 13px; letter-spacing: .12em; text-transform: uppercase;">Say this in the interview</strong>'
            + ''.join(f'<p style="font-size: 16px; line-height: 1.7; margin: 10px 0 0;">{x}</p>' for x in lines) + '</div>')

# ---------------------------------------------------------------------------------------------- 1. modelling challenges
CHALLENGES = ('modelling-challenges', 'Challenges in Data Modelling', [
 p('Drawing a star schema is easy. The hard part is everything that happens around it: unclear requirements, messy sources, changing history, data that arrives late and tables that grow to billions of rows. Interviewers ask about these challenges because they show whether you have modelled real data or only read about it.'),
 h3('The challenges at a glance'),
 table(['Area', 'Challenge', 'What goes wrong', 'How architects handle it'], [
  ['Requirements', 'Unclear or changing business questions', 'Model built for one report, rebuilt for the next', 'Model business processes, not reports; use a bus matrix; agree definitions in a glossary'],
  ['Grain', 'Undefined or mixed grain', 'Double counting, totals that never match', 'Write the grain as one sentence before any column: "one row per order line"'],
  ['Keys', 'Same entity, different IDs in each source', 'One customer counted three times', 'Surrogate keys, a key-mapping table, MDM golden record'],
  ['History', 'Attributes change over time', 'Old sales reported under the new region', 'SCD Type 1 or 2 per attribute, point-in-time joins'],
  ['Late data', 'Facts arrive before their dimension rows', 'Rows dropped by inner joins or keyed to NULL', 'Inferred (placeholder) members, updated when the real row arrives'],
  ['Late facts', 'Facts arrive days after the event', 'Closed periods change silently', 'Partition by event date, reprocess a rolling window, restatement rules'],
  ['Relationships', 'Many-to-many: one account, many owners', 'Fan-out and inflated totals', 'Bridge tables with allocation weights'],
  ['Hierarchies', 'Ragged or changing hierarchies', 'Broken roll-ups in org charts and product trees', 'Flattened level columns, parent-child with closure table'],
  ['Conformance', 'Each team builds its own customer dimension', 'Reports disagree; facts cannot be compared', 'Conformed dimensions owned once and reused'],
  ['Semantics', '"Revenue" means different things to Sales and Finance', 'Two dashboards, two numbers, no trust', 'Metrics defined once in a semantic layer'],
  ['Deletes', 'Sources hard-delete rows', 'The model keeps ghosts', 'CDC with delete flags, soft deletes, periodic reconciliation'],
  ['Schema drift', 'Sources add, rename or retype columns', 'Pipelines break or load wrong values', 'Data contracts, schema evolution rules, alerting'],
  ['Scale', 'Facts with billions of rows', 'Slow queries, expensive joins', 'Partitioning, clustering, aggregates, avoid fact-to-fact joins'],
  ['Units', 'Mixed currencies, time zones, units', 'Wrong sums and wrong day boundaries', 'Store UTC plus local date; amount plus currency; convert in one place'],
  ['Privacy', 'PII spread across many tables', 'Hard to mask or delete on request', 'Keep PII in few dimensions, tag it, mask by policy'],
  ['Wide vs star', 'One big table or star schema?', 'Wide tables duplicate logic; stars need joins', 'Star as the source of truth; wide tables as derived, rebuildable outputs'],
 ]),
 h3('Grain: the challenge behind most wrong numbers'),
 p('The <strong>grain</strong> is what one row means. If a table mixes order headers and order lines, or a join quietly changes one row per order into one row per order line, every sum after that is wrong. Most "the dashboard is wrong" incidents trace back to grain.'),
 ul(['Declare the grain in writing for every fact table and put it in the table comment',
     'Enforce it with a uniqueness test on the grain columns, such as dbt <code>unique</code> on <code>order_line_id</code>',
     'Never store measures of two different grains in one fact; build two facts and combine them as the next section shows']),
 h3('History: joining to the right version'),
 p('With SCD Type 2 a customer has one row per version. Joining facts to it on the business key alone matches <em>every</em> version, which duplicates rows. Join on the version valid on the event date, or store the version\'s surrogate key in the fact at load time.'),
 pre('''
-- dim_customer_scd2: C1 lived in Pune until 2026-06-30, then Mumbai
SELECT o.order_id, d.customer_sk, d.city, o.amount
FROM orders o
JOIN dim_customer_scd2 d
  ON  o.customer_id = d.customer_id
  AND o.order_date BETWEEN d.valid_from AND d.valid_to;'''),
 table(['Join', 'Rows returned (2 orders)', 'Result'], [
  ['On customer_id only', '4', 'Every order appears once per city: wrong'],
  ['On customer_id and date range', '2', 'O1 in Pune (key 1), O2 in Mumbai (key 2): right'],
 ]),
 note('Tested on PySpark 3.5. A date range join cannot use a plain equi-join alone, so on very large tables resolve the surrogate key once at load time and store it in the fact; queries then join on a simple key.'),
 h3('Late-arriving dimensions: inferred members'),
 p('An order for customer C9 arrives before the CRM sends C9. An inner join drops the order; a left join leaves a NULL key. The standard fix is an <strong>inferred member</strong>: insert a placeholder row for C9 now, key the fact to it, and overwrite the placeholder\'s attributes when the real row arrives. The fact never needs to be touched again.'),
 pre('''
INSERT INTO dim_customer
SELECT (SELECT MAX(customer_sk) FROM dim_customer)
         + ROW_NUMBER() OVER (ORDER BY o.customer_id) AS customer_sk,
       o.customer_id, 'Unknown (pending)' AS name, true AS is_inferred
FROM (SELECT DISTINCT customer_id FROM staged_orders) o
LEFT ANTI JOIN dim_customer d ON o.customer_id = d.customer_id;'''),
 note('Tested: C9 got key 3 with is_inferred = true and both orders loaded. In production, use an identity column or a hash key instead of MAX + ROW_NUMBER, which is not safe when two loads run at once.'),
 h3('Many-to-many: bridge tables'),
 p('A joint bank account has two owners. Join the balance fact to customers directly and the balance is counted twice. A <strong>bridge table</strong> (account_id, customer_id, weight) sits between them; weights such as 0.5 and 0.5 allocate the measure so totals still add up, and queries that need "accounts per customer" can ignore the weight.'),
 h3('A checklist before you call a model done'),
 ul(['Grain written down and tested for uniqueness',
     'Every dimension conformed or deliberately local',
     'SCD type chosen per attribute, not per table',
     'Unknown and inferred members defined; no NULL foreign keys',
     'Late facts and deletes handled, with a reprocessing window',
     'Metrics defined once; totals reconciled to the source system',
     'PII tagged; partitioning and clustering chosen for the main queries']),
 h3('Interview-ready summary'),
 summary([
  '"The hardest modelling problems are rarely the diagram. They are <strong>grain</strong>, <strong>keys</strong>, <strong>history</strong> and <strong>timing</strong>."',
  '"I start by writing the grain of every fact as one sentence and testing it for uniqueness, because mixed grain is the main cause of double counting. I use surrogate keys and conformed dimensions so the same customer is one customer everywhere, with MDM when sources disagree."',
  '"For history I choose SCD type per attribute and join facts to the version valid at the event time. For late-arriving dimensions I insert inferred members, so no fact is dropped. Many-to-many relationships go through bridge tables with weights."',
  '"Finally, I make definitions shared: conformed dimensions, a semantic layer for metrics, data contracts with source teams, and reconciliation against source totals, so the model stays trusted as it grows."',
 ]),
])

# ---------------------------------------------------------------------------------------------- 2. fact-to-fact joins
FACT_JOIN = ('fact-joins', 'Joining Two Fact Tables', [
 p('A classic interview question: <em>"What happens when you join two fact tables, given that facts are huge?"</em> The short answer is that you usually get <strong>wrong numbers</strong> and a <strong>very expensive query</strong> at the same time. The good answer explains why, and what to do instead.'),
 h3('Why fact-to-fact joins go wrong'),
 p('Two fact tables usually share only <strong>dimensions</strong> (customer, product, date), not a one-to-one key. Joining on a shared dimension is a <strong>many-to-many</strong> join: every sales row for a customer pairs with every return row for that customer. Kimball calls the result a <strong>fan trap</strong> (or chasm trap): rows multiply and measures are counted many times.'),
 pre('''
fact_sales (grain: order line)          fact_returns (grain: return line)
customer  line  sales                   customer  return  amount
C1        L1    100                     C1        R1      40
C1        L2     50                     C1        R2      30
C1        L3     30
C2        L4     80

JOIN ON customer_id  ->  C1: 3 sales rows x 2 return rows = 6 rows
                         C2: no returns, so an inner join drops C2 entirely'''),
 pre('''
SELECT s.customer_id,
       COUNT(*)             AS joined_rows,
       SUM(s.sales_amount)  AS total_sales,
       SUM(r.return_amount) AS total_returns
FROM fact_sales s
JOIN fact_returns r ON s.customer_id = r.customer_id
GROUP BY s.customer_id;'''),
 table(['customer', 'joined_rows', 'total_sales', 'total_returns', 'Truth'], [
  ['C1', '6', '360 (doubled)', '210 (tripled)', 'Sales 180, returns 70'],
  ['C2', 'missing', 'missing', 'missing', 'Sales 80, returns 0'],
 ]),
 note('Tested on PySpark 3.5. Each sales row is repeated once per matching return row and each return row once per sales row. No error is raised: the query looks fine and the numbers are silently wrong.'),
 h3('What happens to the engine at huge volume'),
 p('The output size of a many-to-many join is the sum over every key of <em>(rows on the left) × (rows on the right)</em>. With billions of rows that number becomes astronomical, and the engine has to do all the work below before it can return anything:'),
 table(['Stage', 'What happens', 'Symptom'], [
  ['Shuffle', 'Neither fact fits in memory, so broadcast is impossible. Both sides are hash-partitioned on the join key and sent across the network', 'Terabytes of shuffle read and write'],
  ['Sort-merge or hash join', 'Spark chooses a sort-merge join; warehouses use a distributed hash join. Each partition pairs every left row with every right row for the same key', 'Long stages, high CPU'],
  ['Row explosion', 'Output rows = Σ (left rows × right rows) per key, often 100× or 1,000× the inputs', 'Snowflake Query Profile flags an "exploding join"; Spark shows output rows far above input rows'],
  ['Skew', 'Hot keys, such as a marketplace seller or an "unknown" customer, land on one task', 'One task runs for hours while the others finish in seconds'],
  ['Spill and failure', 'Partitions exceed memory and spill to disk', 'Disk spill, out-of-memory errors, executor loss, retries'],
  ['Cost', 'Warehouse credits or cluster hours scale with the exploded rows, not the inputs', 'One dashboard query costs more than the nightly load'],
 ]),
 p('A tested example at small scale: 300,000 sales rows and 30,000 return rows over 1,000 customers.'),
 table(['Approach', 'Rows produced', 'Total sales reported'], [
  ['Naive join on customer_id', '9,000,000 (27× the 330,000 inputs)', '450,161,414: 30× the truth'],
  ['Drill-across (below)', '1,000', '15,005,380: correct'],
 ]),
 p('Scale the same shape to 3 billion sales rows and the naive join would produce trillions of rows. That is why the query either runs for hours or fails, and why the answer would be wrong even if it finished.'),
 h3('Estimate the damage before you join'),
 p('Counting the rows per key on each side tells you how big a join will be, using only cheap aggregations:'),
 pre('''
SELECT SUM(s.n * r.n) AS rows_the_join_will_produce,
       MAX(s.n * r.n) AS rows_from_worst_key
FROM (SELECT customer_id, COUNT(*) AS n FROM fact_sales   GROUP BY customer_id) s
JOIN (SELECT customer_id, COUNT(*) AS n FROM fact_returns GROUP BY customer_id) r
  ON s.customer_id = r.customer_id;'''),
 note('Tested: it predicted 9,000,000 rows and a worst key of 9,000, matching the real join exactly. If the result is far above the larger input, the join is many-to-many.'),
 h3('The right patterns'),
 h3('1. Drill-across: aggregate first, then join'),
 p('Bring each fact to the <strong>same grain</strong> on <strong>conformed dimensions</strong>, then join the small results. This is Kimball\'s drill-across, and it is what BI tools such as Power BI and Looker do behind the scenes when one report uses two facts through shared dimensions.'),
 pre('''
WITH s AS (SELECT customer_id, SUM(sales_amount) AS total_sales
           FROM fact_sales GROUP BY customer_id),
     r AS (SELECT customer_id, SUM(return_amount) AS total_returns
           FROM fact_returns GROUP BY customer_id)
SELECT COALESCE(s.customer_id, r.customer_id) AS customer_id,
       COALESCE(s.total_sales, 0)             AS total_sales,
       COALESCE(r.total_returns, 0)           AS total_returns
FROM s FULL OUTER JOIN r ON s.customer_id = r.customer_id;'''),
 p('Result: C1 180 and 70, C2 80 and 0. Use a <strong>full outer join</strong> so customers that appear in only one fact are kept. The aggregations are cheap because engines aggregate partially before the shuffle, and the join is now one-to-one on far fewer rows.'),
 h3('2. Union, then aggregate (no join at all)'),
 pre('''
SELECT customer_id,
       SUM(sales_amount)  AS total_sales,
       SUM(return_amount) AS total_returns
FROM (
  SELECT customer_id, sales_amount, 0 AS return_amount FROM fact_sales
  UNION ALL
  SELECT customer_id, 0, return_amount FROM fact_returns
) t
GROUP BY customer_id;'''),
 p('Same correct result. Stacking the facts and grouping once avoids the join and its skew entirely, and scales well because a group-by can combine rows partially before the shuffle, unlike a join.'),
 h3('3. Join at the true shared grain'),
 p('Sometimes two facts really are related row to row: a return points to the order line it reverses. Then join on that key (often a <strong>degenerate dimension</strong> such as <code>order_line_id</code>), after aggregating the side that can have several rows per key:'),
 pre('''
SELECT s.order_line_id, s.sales_amount,
       COALESCE(r.returned, 0)                  AS returned,
       s.sales_amount - COALESCE(r.returned, 0) AS net_amount
FROM fact_sales s
LEFT JOIN (SELECT order_line_id, SUM(return_amount) AS returned
           FROM fact_returns GROUP BY order_line_id) r
  ON s.order_line_id = r.order_line_id;'''),
 note('Tested: L1 100 − 40 = 60, L3 30 − 30 = 0, L2 and L4 unchanged. The join is now one-to-one, so no row multiplies.'),
 h3('4. Model it once: consolidated and accumulating facts'),
 table(['Pattern', 'When to use it', 'Example'], [
  ['Consolidated fact', 'Two facts are always analysed together at one grain', 'fact_sales_and_returns_daily by customer, product, day'],
  ['Accumulating snapshot', 'A process with milestones', 'One row per order with ordered, shipped, delivered and returned dates'],
  ['Aggregate table or materialized view', 'Common dashboard queries', 'Daily revenue and returns per store, refreshed incrementally'],
  ['Semantic layer metrics', 'Many tools need the same cross-fact metric', 'Net revenue = sales − returns, defined once'],
 ]),
 h3('When you really must join two large facts'),
 table(['Technique', 'Why it helps'], [
  ['Filter and prune first', 'Restrict dates so partition and file pruning skip most data; select only needed columns'],
  ['Pre-aggregate the many side', 'Turns many-to-many into one-to-many before the join'],
  ['Co-locate on the join key', 'Liquid clustering or Z-order in Delta, clustering keys in Snowflake, clustering in BigQuery, bucketing or storage-partitioned joins in Iceberg and Hive tables reduce or remove the shuffle'],
  ['Adaptive Query Execution', 'Spark 3.2+ enables AQE by default: it splits skewed partitions and switches to broadcast when a side turns out small after filtering'],
  ['Salt hot keys', 'Spreads one huge key across many tasks (below)'],
  ['Process incrementally', 'Join only new or changed partitions instead of the full history every run'],
 ]),
 pre('''
# Salting: spread a hot key across 16 tasks
from pyspark.sql import functions as F
SALT = 16
fact = big_fact.withColumn("salt", (F.rand() * SALT).cast("int"))
other = small_side.crossJoin(spark.range(SALT).withColumnRenamed("id", "salt"))
joined = fact.join(other, ["customer_id", "salt"])'''),
 note('Tested: a key holding 150,000 of 200,000 rows was split into 16 pieces of about 9,300 rows each, and the salted join returned exactly the same count and sum as the plain join. Salt the big side randomly and copy the other side once per salt value; it only makes sense when the other side is small enough to copy.'),
 pre('''
== physical plan of the naive join, with broadcast disabled ==
SortMergeJoin [customer_id], [customer_id], Inner
:- Sort [customer_id ASC]
:  +- Exchange hashpartitioning(customer_id, 8)     <- shuffle of fact 1
+- Sort [customer_id ASC]
   +- Exchange hashpartitioning(customer_id, 8)     <- shuffle of fact 2'''),
 note('Simplified from the tested plan. Two Exchange nodes mean both facts cross the network; that is the cost you pay before a single row is matched.'),
 h3('Common mistakes'),
 table(['Mistake', 'Effect', 'Fix'], [
  ['Joining facts on a shared dimension key', 'Fan-out, inflated totals', 'Drill-across or union then aggregate'],
  ['Inner join between facts', 'Members missing from one fact disappear', 'Full outer join of the aggregates'],
  ['Using COUNT(DISTINCT) or AVG to hide fan-out', 'Some measures look right, sums stay wrong', 'Fix the grain, not the symptom'],
  ['Joining full history every run', 'Cost grows every day', 'Incremental processing and partition filters'],
  ['Ignoring skew', 'One task runs for hours', 'AQE skew handling, salting, filter out unknown keys'],
 ]),
 h3('Interview-ready summary'),
 summary([
  '"Two fact tables normally share only dimensions, so joining them on, say, customer_id is <strong>many-to-many</strong>. Every sales row pairs with every return row for that customer, so totals are multiplied. That is the fan trap. An inner join also drops customers that exist in only one fact."',
  '"At big-data volume it is also a performance problem. Neither side can be broadcast, so both facts are shuffled on the join key and sort-merged. The output is the sum of left rows times right rows per key, so it can be hundreds of times the input. Hot keys cause skew, then spills, out-of-memory failures and high cost."',
  '"So I avoid joining facts directly. I use <strong>drill-across</strong>: aggregate each fact to the same grain on conformed dimensions, then full outer join the small results. Or I union the facts and aggregate once. If the facts are truly related row to row, I join on that shared key, such as order_line_id, after aggregating the many side."',
  '"If the business always needs them together, I model it once as a consolidated fact, an accumulating snapshot or an aggregate table, with the metric in the semantic layer. When a large join is unavoidable I filter early, cluster on the join key, rely on AQE for skew, salt hot keys and process incrementally."',
 ]),
])

# ---------------------------------------------------------------------------------------------- 3. data quality KPIs
DQ_KPI = ('dq-kpis', 'Data Quality KPIs at Enterprise Level', [
 p('Checks catch bad rows; <strong>KPIs</strong> tell leadership whether data quality is improving across the whole company. A good enterprise scorecard measures three things: the <strong>data itself</strong>, the <strong>reliability of delivery</strong>, and how well the <strong>organisation</strong> responds when something breaks.'),
 h3('1. KPIs on the data (quality dimensions)'),
 table(['KPI', 'Formula', 'Typical target for critical data'], [
  ['Completeness rate', 'Non-null required values ÷ required values', '≥ 99.5%'],
  ['Validity rate', 'Values passing format and range rules ÷ values checked', '≥ 99%'],
  ['Uniqueness rate', '1 − duplicate rows on the grain ÷ total rows', '100% on primary keys'],
  ['Consistency rate', 'Records agreeing across systems ÷ records compared', '≥ 99%'],
  ['Accuracy rate', 'Records matching a trusted source or audit sample ÷ records sampled', '≥ 98%'],
  ['Referential integrity', 'Facts with a valid dimension key ÷ facts', '100%; unknown members tracked separately'],
  ['Reconciliation variance', '|platform total − source total| ÷ source total', '&lt; 0.1% for financial data'],
 ]),
 h3('2. KPIs on delivery (reliability)'),
 table(['KPI', 'Formula', 'Why it matters'], [
  ['Freshness SLA attainment', 'Loads landed before the SLA time ÷ scheduled loads', 'Late data is wrong data for a 7 a.m. dashboard'],
  ['Pipeline success rate', 'Successful runs ÷ total runs', 'Shows platform stability'],
  ['Data downtime', 'Σ (time to detect + time to resolve) per incident', 'One number for how long data was wrong or missing'],
  ['MTTD', 'Average time from the issue starting to being detected', 'Measures monitoring coverage'],
  ['MTTR', 'Average time from detection to resolution', 'Measures response and ownership'],
  ['Schema-change breakages', 'Unannounced breaking changes per month', 'Measures how well data contracts work'],
 ]),
 h3('3. KPIs on the programme (governance and impact)'),
 table(['KPI', 'Formula', 'What it shows'], [
  ['Critical data element coverage', 'CDEs with active quality rules ÷ all CDEs', 'Whether the important data is actually monitored'],
  ['Ownership coverage', 'Certified datasets with a named owner and steward ÷ certified datasets', 'Accountability'],
  ['Issues found by consumers', 'Incidents reported by users ÷ all incidents', 'Lower is better: you find problems before the business does'],
  ['Issue backlog and ageing', 'Open DQ issues, and how many are older than 30 days', 'Whether problems get fixed, not just logged'],
  ['Certified dataset usage', 'Queries on certified (gold) data ÷ all analytical queries', 'Trust and adoption'],
  ['Cost of poor quality', 'Rework hours, failed reports, regulatory findings, revenue lost', 'The business case, in money'],
 ]),
 h3('Rolling checks up into a score'),
 p('Store every check result in one table, then roll it up by domain, table and dimension. Weight rules by severity so one failed critical rule counts more than many failed optional ones.'),
 pre('''
SELECT domain,
       ROUND(100 * SUM(rows_passed) / SUM(rows_checked), 2) AS row_pass_pct,
       ROUND(100 * SUM(w * rows_passed / rows_checked) / SUM(w), 2) AS dq_score
FROM (SELECT *, CASE severity WHEN 'critical' THEN 4 WHEN 'high' THEN 3
                              WHEN 'medium' THEN 2 ELSE 1 END AS w
      FROM dq_check_results WHERE run_date = '2026-11-07') t
GROUP BY domain;'''),
 table(['domain', 'row_pass_pct', 'dq_score', 'Reading'], [
  ['crm', '85.00', '88.33', 'Optional phone numbers drag it down; the critical rules are not the problem'],
  ['sales', '99.93', '99.94', 'Healthy: all critical rules near 100%'],
 ]),
 pre('''
SELECT COUNT(*) AS incidents,
       ROUND(AVG((unix_timestamp(detected_at, 'yyyy-MM-dd HH:mm')
                - unix_timestamp(started_at,  'yyyy-MM-dd HH:mm')) / 3600), 2) AS mttd_hours,
       ROUND(AVG((unix_timestamp(resolved_at, 'yyyy-MM-dd HH:mm')
                - unix_timestamp(detected_at, 'yyyy-MM-dd HH:mm')) / 3600), 2) AS mttr_hours,
       ROUND(SUM((unix_timestamp(resolved_at, 'yyyy-MM-dd HH:mm')
                - unix_timestamp(started_at,  'yyyy-MM-dd HH:mm')) / 3600), 2) AS data_downtime_hours,
       ROUND(100 * AVG(CASE WHEN found_by = 'consumer' THEN 1 ELSE 0 END), 0) AS pct_found_by_consumers
FROM dq_incidents;'''),
 note('Tested on PySpark 3.5 with two incidents: MTTD 1.75 h, MTTR 3 h, data downtime 9.5 h, 50% found by consumers. A freshness query over the same sample gave 50% SLA attainment for gold.fact_sales (one late load out of two).'),
 h3('Making KPIs work in practice'),
 ul(['Start with <strong>critical data elements</strong>: the 50 to 200 fields behind revenue, regulatory and customer reporting, not every column',
     'Set targets per tier: gold and regulatory data strict, exploratory data relaxed',
     'Publish one scorecard per domain, with an owner for each red number',
     'Show trends, not snapshots: a score moving from 92% to 97% tells a better story than 97% alone',
     'Collect results automatically from Lakeflow expectations, dbt tests, Great Expectations, Soda or Lakehouse Monitoring into one results table',
     'Tie KPIs to business impact in the language of the business: "the finance close was late twice because of data", not "null rate 0.4%"']),
 h3('Interview-ready summary'),
 summary([
  '"At enterprise level I measure data quality on three layers. First, the <strong>data</strong>: completeness, validity, uniqueness, consistency, accuracy, referential integrity and reconciliation to source, with targets per tier."',
  '"Second, <strong>delivery reliability</strong>: freshness SLA attainment, pipeline success rate, MTTD, MTTR and data downtime. Data that is correct but late is still a failure for the business."',
  '"Third, the <strong>programme</strong>: coverage of critical data elements, named owners, the share of issues found by consumers rather than by us, backlog ageing, and the cost of poor quality."',
  '"I collect every check result in one table, weight rules by severity, roll scores up by domain and publish a trending scorecard with an owner for every red number. That turns quality from a list of failed tests into something leadership can manage."',
 ]),
])

FAQ_MODELLING = [
 ['What are the biggest challenges in data modelling?', 'Grain, keys, history and timing: mixed grain, inconsistent IDs across sources, changing attributes, late-arriving data, many-to-many relationships and inconsistent metric definitions'],
 ['How do you handle a late-arriving dimension?', 'Insert an inferred placeholder member, key the fact to it, and update the placeholder when the real dimension row arrives'],
 ['What happens if you join two fact tables directly?', 'They usually share only dimensions, so the join is many-to-many: rows multiply, measures are double counted, and an inner join drops members missing from one side'],
 ['Why is a fact-to-fact join slow at scale?', 'Both sides are shuffled on the join key, the output is the sum of left × right rows per key, hot keys cause skew, and partitions spill or fail'],
 ['How do you combine two facts correctly?', 'Drill-across: aggregate each fact to the same grain on conformed dimensions, then full outer join; or union the facts and aggregate once'],
 ['What KPIs measure enterprise data quality?', 'Data KPIs (completeness, validity, uniqueness, consistency, accuracy, reconciliation), delivery KPIs (freshness SLA, MTTD, MTTR, data downtime) and programme KPIs (CDE coverage, ownership, issues found by consumers)'],
 ['What is data downtime?', 'The total time data was wrong, missing or late: the sum of time to detect plus time to resolve across incidents'],
]

def apply(sections):
    out = []
    for sid, title, blocks in sections:
        if sid == 'faq':
            blocks = [b.replace('</sc-raw-tbody>', ''.join(
                '<sc-raw-tr><sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + q + '</sc-raw-td>'
                '<sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + a + '</sc-raw-td></sc-raw-tr>'
                for q, a in FAQ_MODELLING) + '</sc-raw-tbody>') for b in blocks]
        out.append((sid, title, blocks))
        if sid == 'semantic':
            out += [CHALLENGES, FACT_JOIN]
        if sid == 'quality':
            out.append(DQ_KPI)
    return out
