"""Card: Advanced SQL for Data Engineers. All queries run in DuckDB at build time."""
from adv_common import *

db = SQL()
SETUP = '''
CREATE TABLE customers (customer_id INT, name VARCHAR, city VARCHAR, signup_date DATE);
INSERT INTO customers VALUES
 (1, 'Asha',  'Pune',   '2026-01-05'), (2, 'Ravi',  'Delhi',  '2026-01-20'),
 (3, 'Meera', 'Pune',   '2026-02-11'), (4, 'John',  NULL,     '2026-03-02'),
 (5, 'Sara',  'Mumbai', '2026-03-15');

CREATE TABLE orders (order_id INT, customer_id INT, order_date DATE, amount DECIMAL(10,2), status VARCHAR);
INSERT INTO orders VALUES
 (101, 1, '2026-03-01', 120.00, 'DELIVERED'), (102, 1, '2026-03-03',  80.00, 'DELIVERED'),
 (103, 2, '2026-03-03', 200.00, 'CANCELLED'), (104, 3, '2026-03-04',  50.00, 'DELIVERED'),
 (105, 3, '2026-03-09', 300.00, 'DELIVERED'), (106, 1, '2026-03-10',  40.00, 'RETURNED'),
 (107, 2, '2026-03-12', 150.00, 'DELIVERED'), (108, NULL, '2026-03-12', 75.00, 'DELIVERED');

CREATE TABLE employees (emp_id INT, name VARCHAR, dept VARCHAR, manager_id INT, salary INT);
INSERT INTO employees VALUES
 (1, 'Nisha', 'Exec',        NULL, 300000), (2, 'Arjun', 'Engineering', 1, 220000),
 (3, 'Kiran', 'Engineering', 2, 150000),   (4, 'Leela', 'Engineering', 2, 150000),
 (5, 'Vikram','Engineering', 2, 120000),   (6, 'Pooja', 'Sales',       1, 180000),
 (7, 'Rahul', 'Sales',       6, 90000),    (8, 'Tara',  'Sales',       6, 95000);

CREATE TABLE logins (user_id INT, login_date DATE);
INSERT INTO logins VALUES
 (1, '2026-03-01'), (1, '2026-03-02'), (1, '2026-03-03'), (1, '2026-03-06'), (1, '2026-03-07'),
 (2, '2026-03-01'), (2, '2026-03-03'), (2, '2026-03-04'), (2, '2026-03-05'), (2, '2026-03-06');

CREATE TABLE app_logs (line VARCHAR);
INSERT INTO app_logs VALUES
 ('2026-03-01 10:02:11 ERROR [payments] order=103 user=ravi@mail.com code=E502'),
 ('2026-03-01 10:05:40 INFO  [orders] order=104 user=meera@mail.com'),
 ('2026-03-01 10:07:02 ERROR [orders] order=105 user=meera@mail.com code=E404'),
 ('2026-03-01 10:09:15 WARN  [payments] order=107 user=ravi@mail.com retry=2');
'''
db.setup(SETUP)

S = []

# ------------------------------------------------------------------------------------------------ 1
S.append(('sql-select', 'How SQL Really Runs, and Advanced SELECT', [
 p('SQL is written in one order but evaluated in another. Knowing the <strong>logical processing order</strong> explains most "why does this fail?" moments: why a column alias cannot be used in <code>WHERE</code>, why <code>HAVING</code> exists, and why window functions cannot appear in <code>WHERE</code>.'),
 table(['Step', 'Clause', 'What happens'], [
  ['1', 'FROM / JOIN', 'Build the working set of rows'], ['2', 'WHERE', 'Filter individual rows (no aggregates, no aliases)'],
  ['3', 'GROUP BY', 'Collapse rows into groups'], ['4', 'HAVING', 'Filter groups (aggregates allowed)'],
  ['5', 'Window functions', 'Computed over the remaining rows'], ['6', 'SELECT', 'Compute expressions and aliases'],
  ['7', 'DISTINCT', 'Remove duplicate result rows'], ['8', 'ORDER BY', 'Sort (aliases allowed here)'], ['9', 'LIMIT / OFFSET', 'Trim the result'],
 ]),
 p('The sample database used on this page has <code>customers</code>, <code>orders</code>, <code>employees</code>, <code>logins</code> and <code>app_logs</code>. Every result below is real output from running the query.'),
 h3('NULL is "unknown", not a value'),
 p('SQL uses <strong>three-valued logic</strong>: TRUE, FALSE and UNKNOWN. Any comparison with NULL is UNKNOWN, and WHERE keeps only TRUE rows. That is why <code>city = NULL</code> never matches and <code>city &lt;&gt; \'Pune\'</code> silently drops the NULL city.'),
 db.q('''SELECT
  COUNT(*) FILTER (WHERE city <> 'Pune')                AS not_pune_naive,
  COUNT(*) FILTER (WHERE city IS DISTINCT FROM 'Pune')  AS not_pune_null_safe,
  COUNT(*) FILTER (WHERE city = NULL)                   AS equals_null,
  COUNT(*) FILTER (WHERE city IS NULL)                  AS is_null
FROM customers;'''),
 h3('CASE, COALESCE and NULLIF'),
 db.q('''SELECT order_id, amount,
       CASE WHEN status = 'DELIVERED' AND amount >= 100 THEN 'high value'
            WHEN status = 'DELIVERED'                    THEN 'standard'
            ELSE 'not revenue' END                       AS bucket,
       COALESCE(CAST(customer_id AS VARCHAR), 'guest')   AS customer,
       amount / NULLIF(0, 0)                             AS safe_divide
FROM orders
ORDER BY order_id
LIMIT 5;'''),
 note('<code>NULLIF(x, 0)</code> turns a zero divisor into NULL, so the division returns NULL instead of failing. <code>COALESCE</code> returns the first non-NULL argument.'),
 h3('DISTINCT vs GROUP BY, and "latest row per key"'),
 p('<code>DISTINCT</code> removes duplicate result rows. For "the latest order per customer" you need one whole row per key, which is a ranking problem (section 8). Some engines add a shortcut, <code>DISTINCT ON</code> in PostgreSQL and DuckDB:'),
 db.q('''SELECT DISTINCT ON (customer_id) customer_id, order_id, order_date, amount
FROM orders
WHERE customer_id IS NOT NULL
ORDER BY customer_id, order_date DESC;'''),
 say('"SQL is evaluated FROM, WHERE, GROUP BY, HAVING, window functions, SELECT, DISTINCT, ORDER BY, LIMIT. That is why aliases are not visible in WHERE, why aggregates are filtered in HAVING, and why window results must be filtered in an outer query or with QUALIFY. And NULL comparisons are UNKNOWN, so I use IS NULL and IS DISTINCT FROM."'),
]))

# ------------------------------------------------------------------------------------------------ 2
S.append(('sql-joins', 'Joins', [
 table(['Join', 'Returns', 'Typical use'], [
  ['INNER', 'Only matching rows', 'Facts with their dimensions'],
  ['LEFT', 'All left rows, NULLs where no match', 'Keep every customer, even without orders'],
  ['FULL OUTER', 'All rows from both sides', 'Reconciliation: what exists only on one side'],
  ['SEMI (EXISTS / IN)', 'Left rows that have a match, once each', 'Customers who ordered'],
  ['ANTI (NOT EXISTS)', 'Left rows with no match', 'Customers who never ordered'],
  ['CROSS', 'Every combination', 'Date × store grids, scaffolding'],
  ['SELF', 'A table joined to itself', 'Employee → manager'],
 ]),
 h3('Anti join: customers with no delivered order'),
 db.q('''SELECT c.customer_id, c.name
FROM customers c
WHERE NOT EXISTS (
  SELECT 1 FROM orders o
  WHERE o.customer_id = c.customer_id AND o.status = 'DELIVERED')
ORDER BY c.customer_id;'''),
 h3('The LEFT JOIN filter trap'),
 p('A condition on the right table placed in <code>WHERE</code> removes the NULL rows a LEFT JOIN created, quietly turning it into an INNER JOIN. Put right-side filters in the <code>ON</code> clause:'),
 db.q('''SELECT 'filter in WHERE' AS version, COUNT(DISTINCT c.customer_id) AS customers
FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id
WHERE o.status = 'DELIVERED'
UNION ALL
SELECT 'filter in ON', COUNT(DISTINCT c.customer_id)
FROM customers c LEFT JOIN orders o
  ON o.customer_id = c.customer_id AND o.status = 'DELIVERED';'''),
 note('With the filter in WHERE, John and Sara (no delivered orders) disappear and only 3 customers remain. With the filter in ON, all 5 customers are kept, with NULL order columns where nothing matched.'),
 h3('Self join: who reports to whom'),
 db.q('''SELECT e.name AS employee, m.name AS manager
FROM employees e
LEFT JOIN employees m ON e.manager_id = m.emp_id
ORDER BY e.emp_id;''', max_rows=8),
 h3('Join explosion: check cardinality before you trust totals'),
 p('Joining on a key that is not unique on either side multiplies rows. Always know the expected cardinality (one-to-one, one-to-many, many-to-many) and verify it:'),
 db.q('''SELECT
  (SELECT COUNT(*) FROM orders)                                       AS order_rows,
  (SELECT COUNT(*) FROM orders o JOIN orders o2 ON o.customer_id = o2.customer_id) AS self_join_rows;'''),
 note('Orders joined to orders on customer_id is many-to-many: 8 order rows become 17 (customer 1 has 3 orders, so 3×3 = 9, plus 2×2 + 2×2 for customers 2 and 3; the NULL customer on order 108 matches nothing). The section "Joining Two Fact Tables" in the Enterprise Data Architect guide explains why this inflates sums.'),
 h3('NULL keys never match'),
 p('Order 108 has a NULL customer_id. It disappears from every inner join, and from <code>NOT IN</code> logic (section 6). Decide explicitly how to treat unknown keys, for example by mapping them to an "unknown" dimension member.'),
 say('"I pick the join by the question: INNER for matches, LEFT to keep the driving table, FULL for reconciliation, EXISTS and NOT EXISTS for semi and anti joins. I keep right-side filters in the ON clause of a LEFT JOIN, I check key uniqueness so joins don\'t explode, and I remember NULL keys never match."'),
]))

# ------------------------------------------------------------------------------------------------ 3
S.append(('sql-grouping', 'Sorting and Grouping', [
 p('<code>GROUP BY</code> collapses rows; every selected column must be grouped or aggregated. <code>HAVING</code> filters groups after aggregation. <code>ORDER BY</code> can use aliases and control where NULLs go.'),
 db.q('''SELECT COALESCE(city, '(unknown)') AS city, COUNT(*) AS customers
FROM customers
GROUP BY city
HAVING COUNT(*) >= 1
ORDER BY customers DESC, city NULLS LAST;'''),
 h3('Subtotals in one pass: ROLLUP, CUBE and GROUPING SETS'),
 p('Reports often need detail rows <em>and</em> subtotals <em>and</em> a grand total. Instead of three queries joined with UNION ALL, use <code>ROLLUP</code> (hierarchical subtotals), <code>CUBE</code> (every combination) or <code>GROUPING SETS</code> (exactly the combinations you list). <code>GROUPING(col)</code> returns 1 on rows where that column was rolled up.'),
 db.q('''SELECT
  CASE WHEN GROUPING(status) = 1 THEN 'ALL' ELSE status END            AS status,
  CASE WHEN GROUPING(order_date) = 1 THEN 'ALL' ELSE CAST(order_date AS VARCHAR) END AS day,
  SUM(amount) AS revenue
FROM orders
WHERE order_date <= '2026-03-04'
GROUP BY ROLLUP (status, order_date)
ORDER BY GROUPING(status), status, GROUPING(order_date), day;''', max_rows=12),
 h3('Sorting rules worth knowing'),
 ul(['Without <code>ORDER BY</code>, row order is <strong>not guaranteed</strong>, even if it looks stable',
     'Make sorts <strong>deterministic</strong> with a tie-breaker, such as <code>ORDER BY amount DESC, order_id</code>, or pagination will repeat and skip rows',
     'NULLs sort last ascending in PostgreSQL, Oracle and Snowflake but first in SQL Server and MySQL; say <code>NULLS FIRST/LAST</code> explicitly',
     'Sorting is expensive on big data (a full shuffle in Spark); sort only for the final output or a window that needs it']),
 say('"GROUP BY collapses rows and HAVING filters groups. For subtotals I use ROLLUP, CUBE or GROUPING SETS with GROUPING() to label total rows, instead of UNION ALL. I always add a tie-breaker to ORDER BY and state NULLS FIRST or LAST, because default NULL ordering differs between databases."'),
]))

# ------------------------------------------------------------------------------------------------ 4
S.append(('sql-aggregation', 'Aggregation', [
 table(['Function', 'Counts or computes', 'NULL handling'], [
  ['COUNT(*)', 'All rows', 'Counts NULL rows too'], ['COUNT(col)', 'Non-NULL values of col', 'Ignores NULLs'],
  ['COUNT(DISTINCT col)', 'Distinct non-NULL values', 'Ignores NULLs'], ['SUM / AVG / MIN / MAX', 'Over non-NULL values', 'AVG divides by non-NULL count'],
 ]),
 db.q('''SELECT COUNT(*)                    AS all_rows,
       COUNT(customer_id)          AS with_customer,
       COUNT(DISTINCT customer_id) AS distinct_customers,
       AVG(amount)                 AS avg_amount
FROM orders;'''),
 h3('Conditional aggregation: pivot in one pass'),
 p('Instead of filtering several times, aggregate with a condition. <code>FILTER (WHERE ...)</code> is the standard form; <code>SUM(CASE WHEN ... THEN x END)</code> works everywhere.'),
 db.q('''SELECT customer_id,
       SUM(amount) FILTER (WHERE status = 'DELIVERED')            AS delivered,
       SUM(CASE WHEN status = 'CANCELLED' THEN amount ELSE 0 END) AS cancelled,
       COUNT(*) FILTER (WHERE status = 'RETURNED')                AS returns
FROM orders
WHERE customer_id IS NOT NULL
GROUP BY customer_id
ORDER BY customer_id;'''),
 h3('Medians, percentiles and lists'),
 db.q('''SELECT dept,
       COUNT(*)                                             AS people,
       AVG(salary)                                          AS mean_salary,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY salary)  AS median_salary,
       STRING_AGG(name, ', ' ORDER BY name)                 AS team
FROM employees
GROUP BY dept
ORDER BY dept;'''),
 note('Mean and median differ when data is skewed: averages hide outliers, medians resist them. On huge data, approximate functions such as <code>APPROX_COUNT_DISTINCT</code> (HyperLogLog) and <code>APPROX_PERCENTILE</code> are far cheaper and usually accurate to about 1–2%.'),
 say('"COUNT(*) counts rows, COUNT(col) skips NULLs, and AVG divides by non-NULL values only. I pivot with conditional aggregation using FILTER or SUM(CASE ...), use PERCENTILE_CONT for medians, and approximate distinct counts and percentiles on very large tables."'),
]))

# ------------------------------------------------------------------------------------------------ 5
S.append(('sql-ctes', 'Common Table Expressions (CTEs)', [
 p('A <strong>CTE</strong> (<code>WITH name AS (...)</code>) names an intermediate result so a complex query reads top to bottom as steps. CTEs can reference earlier CTEs, which makes them ideal for pipelines: filter, then aggregate, then rank.'),
 db.q('''WITH delivered AS (
  SELECT customer_id, order_date, amount
  FROM orders
  WHERE status = 'DELIVERED' AND customer_id IS NOT NULL
),
per_customer AS (
  SELECT customer_id, COUNT(*) AS orders, SUM(amount) AS revenue
  FROM delivered
  GROUP BY customer_id
)
SELECT c.name, p.orders, p.revenue,
       ROUND(100.0 * p.revenue / SUM(p.revenue) OVER (), 1) AS pct_of_total
FROM per_customer p
JOIN customers c USING (customer_id)
ORDER BY p.revenue DESC;'''),
 h3('CTE, subquery, temp table or view?'),
 table(['Option', 'Lifetime', 'Use when'], [
  ['CTE', 'One statement', 'Readability; step-by-step logic; recursion'],
  ['Subquery', 'One statement', 'A small, single-use filter or value'],
  ['Temp table', 'Session', 'A result reused by several statements, or worth indexing'],
  ['View', 'Permanent definition', 'Logic shared across users and tools'],
  ['Materialized view / table', 'Permanent data', 'Expensive results read often'],
 ]),
 note('Whether a CTE is computed once or inlined into each reference depends on the engine (PostgreSQL 12+ inlines by default unless you write <code>MATERIALIZED</code>; Spark re-evaluates unless cached). Do not assume a CTE referenced twice runs once.'),
 say('"I use CTEs to make queries read as named steps and to support recursion. They exist for one statement; for results reused across statements I use temp tables, and for shared logic a view. I don\'t assume a CTE is materialised: that depends on the engine."'),
]))

# ------------------------------------------------------------------------------------------------ 6
S.append(('sql-subqueries', 'Subqueries', [
 table(['Kind', 'Returns', 'Example'], [
  ['Scalar', 'One value', '<code>salary &gt; (SELECT AVG(salary) FROM employees)</code>'],
  ['Multi-row', 'A list for IN / ANY', '<code>customer_id IN (SELECT ...)</code>'],
  ['Correlated', 'Re-evaluated per outer row', 'Compare each employee to their own department'],
  ['Derived table', 'A table in FROM', '<code>FROM (SELECT ...) t</code>'],
 ]),
 h3('Correlated subquery: earning above the department average'),
 db.q('''SELECT name, dept, salary
FROM employees e
WHERE salary > (SELECT AVG(salary) FROM employees x WHERE x.dept = e.dept)
ORDER BY dept, salary DESC;'''),
 note('Modern optimisers usually rewrite this into a join with a grouped subquery, but on some engines a correlated subquery runs once per row. A window function (<code>AVG(salary) OVER (PARTITION BY dept)</code>) expresses the same idea in one pass.'),
 h3('The NOT IN trap'),
 p('If the subquery returns even one NULL, <code>NOT IN</code> returns no rows, because <code>x NOT IN (1, NULL)</code> means <code>x &lt;&gt; 1 AND x &lt;&gt; NULL</code>, and the second part is UNKNOWN. <code>NOT EXISTS</code> does not have this problem:'),
 db.q('''SELECT 'NOT IN' AS method, COUNT(*) AS customers_without_orders
FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders)
UNION ALL
SELECT 'NOT EXISTS', COUNT(*)
FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id);'''),
 note('Customers 4 and 5 have no orders, but <code>NOT IN</code> reports 0 because order 108 has a NULL customer_id.'),
 say('"I use scalar subqueries for single values, EXISTS for semi joins and NOT EXISTS for anti joins, never NOT IN against a nullable column, because one NULL makes it return nothing. For per-group comparisons, a window function is usually clearer and faster than a correlated subquery."'),
]))

# ------------------------------------------------------------------------------------------------ 7
S.append(('sql-strings', 'Advanced String Functions and Regular Expressions', [
 p('Raw data arrives as text: logs, file names, free-form addresses, JSON. Data engineers clean and parse it with string functions and <strong>regular expressions</strong>.'),
 db.q('''SELECT
  UPPER(TRIM('  pune '))                       AS upper_trim,
  SPLIT_PART('2026-03-01_sales_eu.csv', '_', 3) AS part_3,
  REPLACE('ravi@mail.com', '@mail.com', '')    AS user_name,
  CONCAT_WS('-', 'IN', 'MH', 'PUN')            AS code,
  LPAD(CAST(42 AS VARCHAR), 6, '0')            AS padded,
  'Mumbai' ILIKE 'mum%'                        AS case_insensitive_like;'''),
 h3('Parsing log lines with regex'),
 db.q('''SELECT
  CAST(regexp_extract(line, '^(\\S+ \\S+)', 1) AS TIMESTAMP)  AS ts,
  regexp_extract(line, '(ERROR|WARN|INFO)', 1)               AS level,
  regexp_extract(line, '\\[(\\w+)\\]', 1)                      AS service,
  CAST(regexp_extract(line, 'order=(\\d+)', 1) AS INT)        AS order_id,
  regexp_replace(regexp_extract(line, 'user=(\\S+)', 1),
                 '^(.).*@', '\\1***@')                         AS user_masked,
  NULLIF(regexp_extract(line, 'code=(E\\d+)', 1), '')          AS error_code
FROM app_logs
ORDER BY ts;'''),
 p('The regex building blocks used above:'),
 table(['Pattern', 'Meaning'], [
  ['<code>^</code> / <code>$</code>', 'Start / end of string'], ['<code>\\d</code>, <code>\\w</code>, <code>\\S</code>', 'Digit, word character, non-space'],
  ['<code>+</code>, <code>*</code>, <code>?</code>, <code>{2,4}</code>', 'One or more, zero or more, optional, range'],
  ['<code>( )</code>', 'Capture group, returned by regexp_extract'], ['<code>[ ]</code>', 'Character class, e.g. <code>[A-Z]</code>'],
  ['<code>|</code>', 'Alternation: ERROR|WARN'],
 ]),
 h3('Dialect map'),
 table(['Task', 'PostgreSQL', 'Snowflake', 'BigQuery', 'Spark SQL'], [
  ['Extract', '<code>substring(s from \'re\')</code>', '<code>REGEXP_SUBSTR</code>', '<code>REGEXP_EXTRACT</code>', '<code>regexp_extract</code>'],
  ['Replace', '<code>regexp_replace</code>', '<code>REGEXP_REPLACE</code>', '<code>REGEXP_REPLACE</code>', '<code>regexp_replace</code>'],
  ['Test', '<code>s ~ \'re\'</code>', '<code>REGEXP_LIKE</code>', '<code>REGEXP_CONTAINS</code>', '<code>s RLIKE \'re\'</code>'],
 ]),
 note('Regex is slow on big tables and hard to read. Parse once in silver, store the parsed columns, and keep patterns in one place with tests. Mask personal data such as emails before it reaches analytics layers.'),
 say('"I clean text with TRIM, UPPER, SPLIT_PART and REPLACE, and parse semi-structured text such as logs with regexp_extract using capture groups. I parse once into typed columns in silver, mask personal data, and remember that regex function names differ across PostgreSQL, Snowflake, BigQuery and Spark."'),
]))

# ------------------------------------------------------------------------------------------------ 8
S.append(('sql-windows', 'Window Functions', [
 p('A <strong>window function</strong> computes a value for each row using a set of related rows (the window), <em>without collapsing rows</em> like GROUP BY does. Syntax: <code>func() OVER (PARTITION BY ... ORDER BY ... frame)</code>.'),
 table(['Family', 'Functions', 'Use'], [
  ['Ranking', 'ROW_NUMBER, RANK, DENSE_RANK, NTILE', 'Top-N per group, deduplication, quartiles'],
  ['Offset', 'LAG, LEAD, FIRST_VALUE, LAST_VALUE, NTH_VALUE', 'Previous/next row, change detection'],
  ['Aggregate', 'SUM, AVG, COUNT, MIN, MAX OVER (...)', 'Running totals, moving averages, share of total'],
 ]),
 h3('ROW_NUMBER vs RANK vs DENSE_RANK'),
 db.q('''SELECT name, salary,
       ROW_NUMBER() OVER (ORDER BY salary DESC) AS row_number,
       RANK()       OVER (ORDER BY salary DESC) AS rank,
       DENSE_RANK() OVER (ORDER BY salary DESC) AS dense_rank
FROM employees
WHERE dept = 'Engineering'
ORDER BY salary DESC, name;'''),
 note('Kiran and Leela tie on 150,000: ROW_NUMBER breaks the tie arbitrarily, RANK leaves a gap (2, 2, 4), DENSE_RANK does not (2, 2, 3). For "Nth highest salary" use DENSE_RANK.'),
 h3('Top-N per group with QUALIFY'),
 db.q('''SELECT dept, name, salary
FROM employees
QUALIFY DENSE_RANK() OVER (PARTITION BY dept ORDER BY salary DESC) <= 2
ORDER BY dept, salary DESC;'''),
 note('Engineering returns three people because Kiran and Leela tie for second place; use ROW_NUMBER if you need exactly two. <code>QUALIFY</code> filters on a window result (Snowflake, BigQuery, Databricks, DuckDB). Elsewhere wrap the query: <code>SELECT * FROM (... ) t WHERE rnk &lt;= 2</code>.'),
 h3('Running totals, moving averages and change from previous'),
 db.q('''WITH daily AS (
  SELECT order_date, SUM(amount) AS revenue
  FROM orders WHERE status = 'DELIVERED'
  GROUP BY order_date
)
SELECT order_date, revenue,
       SUM(revenue) OVER (ORDER BY order_date)                                   AS running_total,
       AVG(revenue) OVER (ORDER BY order_date ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS moving_avg_3,
       revenue - LAG(revenue) OVER (ORDER BY order_date)                         AS change_vs_prev
FROM daily
ORDER BY order_date;'''),
 h3('Frames: ROWS vs RANGE'),
 p('The frame decides which rows of the partition are included. <code>ROWS</code> counts physical rows; <code>RANGE</code> uses values, so ties on the ORDER BY value are included together. With ORDER BY and no frame, most engines default to <code>RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW</code>, which surprises people when there are ties:'),
 db.q('''SELECT order_id, order_date, amount,
       SUM(amount) OVER (ORDER BY order_date)                                        AS default_range,
       SUM(amount) OVER (ORDER BY order_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS rows_frame
FROM orders
WHERE order_date BETWEEN '2026-03-01' AND '2026-03-04'
ORDER BY order_date, order_id;'''),
 note('Orders 102 and 103 share 3 March: the RANGE frame gives both the total including both (400); the ROWS frame adds them one at a time.'),
 h3('Gaps and islands: consecutive login streaks'),
 p('A classic interview pattern. Subtracting a row number from the date gives the same "group key" for consecutive dates; each change in that key starts a new island:'),
 db.q('''WITH numbered AS (
  SELECT user_id, login_date,
         login_date - CAST(ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY login_date) AS INT) AS grp
  FROM logins
)
SELECT user_id, MIN(login_date) AS streak_start, MAX(login_date) AS streak_end, COUNT(*) AS days
FROM numbered
GROUP BY user_id, grp
ORDER BY user_id, streak_start;'''),
 say('"Window functions compute per-row results over related rows without collapsing them. I use ROW_NUMBER for deduplication, DENSE_RANK for Nth-highest, LAG and LEAD for changes, and SUM OVER with an explicit ROWS frame for running totals and moving averages. I know the default frame is RANGE, which groups ties, and I filter window results with QUALIFY or an outer query. Gaps and islands is date minus row number."'),
]))

# ------------------------------------------------------------------------------------------------ 9
S.append(('sql-recursive', 'Recursive CTEs', [
 p('A <strong>recursive CTE</strong> has an <em>anchor</em> query (the starting rows) and a <em>recursive</em> query that joins back to the CTE, repeated until it returns no new rows. It solves hierarchies (org charts, bills of materials, folder trees), graph walks and series generation.'),
 h3('Org chart with level and path'),
 db.q('''WITH RECURSIVE org AS (
  SELECT emp_id, name, manager_id, 1 AS level, name AS path
  FROM employees
  WHERE manager_id IS NULL                       -- anchor: the top of the tree
  UNION ALL
  SELECT e.emp_id, e.name, e.manager_id, o.level + 1, o.path || ' > ' || e.name
  FROM employees e
  JOIN org o ON e.manager_id = o.emp_id          -- recursive step: direct reports
)
SELECT level, name, path
FROM org
ORDER BY path;'''),
 h3('Total salary cost under each manager'),
 db.q('''WITH RECURSIVE reports AS (
  SELECT emp_id AS manager_id, emp_id, salary FROM employees
  UNION ALL
  SELECT r.manager_id, e.emp_id, e.salary
  FROM reports r JOIN employees e ON e.manager_id = r.emp_id
)
SELECT m.name AS manager, COUNT(*) - 1 AS people_below, SUM(r.salary) AS cost_incl_self
FROM reports r JOIN employees m ON m.emp_id = r.manager_id
GROUP BY m.name
HAVING COUNT(*) > 1
ORDER BY cost_incl_self DESC;'''),
 h3('Date spine: fill missing days'),
 p('Reports need a row for every day, even days with no sales. Generate the calendar recursively, then LEFT JOIN the facts:'),
 db.q('''WITH RECURSIVE days AS (
  SELECT DATE '2026-03-01' AS d
  UNION ALL
  SELECT d + 1 FROM days WHERE d < DATE '2026-03-06'
)
SELECT d AS day, COALESCE(SUM(o.amount), 0) AS revenue
FROM days
LEFT JOIN orders o ON o.order_date = d AND o.status = 'DELIVERED'
GROUP BY d
ORDER BY d;'''),
 note('Always include a stop condition (<code>WHERE d &lt; ...</code>, a maximum level, or a visited-path check for graphs that may contain cycles). Without one, a cycle recurses until the engine\'s recursion limit stops it, or forever.'),
 say('"A recursive CTE has an anchor and a recursive member joined back to the CTE, repeated until no new rows appear. I use it for hierarchies with level and path, for rolling costs up a tree, and for date spines. I always add a stop condition and cycle protection."'),
]))

# ------------------------------------------------------------------------------------------------ 10
S.append(('sql-performance', 'Writing Fast SQL, and Interview Practice', [
 table(['Practice', 'Why'], [
  ['Filter early and select only needed columns', 'Columnar engines read only the columns you name; less data to shuffle'],
  ['Keep predicates "sargable"', '<code>WHERE order_date &gt;= \'2026-03-01\'</code> can use an index or partition pruning; <code>WHERE YEAR(order_date) = 2026</code> often cannot'],
  ['Aggregate before joining', 'Join small results, not raw facts'],
  ['Prefer EXISTS to IN for large subqueries', 'Stops at the first match; no NULL trap with NOT EXISTS'],
  ['Avoid functions on join keys', 'Pre-compute normalised keys in silver'],
  ['Read the plan', '<code>EXPLAIN</code> / <code>EXPLAIN ANALYZE</code> shows scans, joins and row estimates'],
  ['Partition and cluster big tables', 'Prune files by date; co-locate rows by common filters'],
 ]),
 pre("EXPLAIN SELECT customer_id, SUM(amount) FROM orders WHERE order_date >= '2026-03-05' GROUP BY customer_id;"),
 out(db.rows("EXPLAIN SELECT customer_id, SUM(amount) FROM orders WHERE order_date >= '2026-03-05' GROUP BY customer_id")[1][0][1], 'Plan (DuckDB, read bottom to top)'),
 note('Read the plan bottom-up. The SEQ_SCAN reads only the two columns the query needs (<code>Projections: customer_id, amount</code>) and applies the date filter inside the scan (<code>Filters: order_date&gt;=...</code>), before the GROUP BY. That is projection and predicate pushdown.'),
 h3('Practice questions using this page\'s data'),
 table(['Question', 'Technique'], [
  ['Second-highest salary per department', 'DENSE_RANK() with PARTITION BY, filter = 2'],
  ['Remove duplicate rows keeping the latest', 'ROW_NUMBER() OVER (PARTITION BY key ORDER BY ts DESC) = 1'],
  ['Customers who ordered in March but not April', 'Anti join with NOT EXISTS'],
  ['Month-over-month growth', 'LAG over monthly aggregates'],
  ['Longest login streak per user', 'Gaps and islands'],
  ['All reports under a manager', 'Recursive CTE'],
  ['Revenue by city with subtotals', 'GROUP BY ROLLUP'],
 ]),
 deep('SQL Interview Questions Reference.html', 'SQL Interview Questions'),
]))

def sections():
    return S
