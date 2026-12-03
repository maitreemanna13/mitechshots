"""SQL interview question bank: one page per question (questions/sql/<slug>/).

Each question has: level, topic, scenario, short (interview-ready) answer, detailed explanation, runnable
examples (executed by run_qbank.py; real output saved to qbank_sql_out.json), production considerations,
common mistakes and related questions. Text is HTML; keep code lines under ~90 characters.
"""

LEVELS = ['Beginner', 'Intermediate', 'Advanced', 'Architect']

# Shared sample data, so readers meet the same tables across questions.
EMPLOYEES = """CREATE TABLE employees (emp_id INT, name VARCHAR, dept VARCHAR, salary INT);
INSERT INTO employees VALUES
  (1, 'Asha', 'Engineering', 120), (2, 'Ben',  'Engineering', 110),
  (3, 'Chen', 'Engineering', 110), (4, 'Dev',  'Engineering',  90),
  (5, 'Eli',  'Sales',        95), (6, 'Fay',  'Sales',        80);"""

QUESTIONS = [
# ----------------------------------------------------------------------------------------------------------------
dict(
    slug='row-number-vs-rank-vs-dense-rank', topic='Window functions', level='Beginner',
    q='What is the difference between ROW_NUMBER, RANK and DENSE_RANK?',
    guide=('SQL Interview Questions Reference.html', 'windows'),
    scenario=('HR wants to rank employees by salary within each department. Ben and Chen in Engineering earn '
              'exactly the same, and the ranking has to treat them fairly.'),
    short=('All three number rows within a window, and they differ only on ties. <code>ROW_NUMBER</code> is '
           'always unique (1, 2, 3, 4). <code>RANK</code> gives tied rows the same number and then skips '
           '(1, 2, 2, 4). <code>DENSE_RANK</code> gives tied rows the same number with no gap (1, 2, 2, 3). '
           'Pick the one whose tie behaviour matches the business rule.'),
    explain=[
        'A window function computes a value for each row from a set of related rows (the window) without '
        'collapsing them the way <code>GROUP BY</code> does. <code>PARTITION BY</code> restarts the numbering for '
        'each group and <code>ORDER BY</code> inside <code>OVER</code> decides the order of numbering.',
        'With no ties, the three functions return identical numbers. With ties, <code>ROW_NUMBER</code> still has '
        'to put one tied row first, and which one it picks is arbitrary unless the <code>ORDER BY</code> includes a '
        'unique tie-breaker. That is why the example below orders <code>ROW_NUMBER</code> by salary and then name.',
        '<code>RANK</code> behaves like a sports table: two people sharing 2nd place means nobody is 3rd. '
        '<code>DENSE_RANK</code> counts distinct values, so it is the natural choice for "the Nth highest '
        'salary".',
    ],
    setup=EMPLOYEES,
    examples=[
        dict(title='All three side by side', sql="""SELECT dept, name, salary,
       ROW_NUMBER() OVER (PARTITION BY dept ORDER BY salary DESC, name) AS row_num,
       RANK()       OVER (PARTITION BY dept ORDER BY salary DESC)       AS rnk,
       DENSE_RANK() OVER (PARTITION BY dept ORDER BY salary DESC)       AS dense_rnk
FROM employees
ORDER BY dept, salary DESC, name;"""),
    ],
    after='Ben and Chen share rank 2. After them, Dev is 4 under <code>RANK</code> but 3 under <code>DENSE_RANK</code>.',
    production=[
        'Always add a unique tie-breaker (a key or timestamp) when <code>ROW_NUMBER</code> drives deduplication or '
        'pagination. Without one, a rerun can keep a different row and results drift between runs.',
        'In Spark and Databricks a window with <code>PARTITION BY</code> shuffles data by the partition key and '
        'sorts each partition. One huge partition (a skewed key) becomes one slow task.',
        'A window with no <code>PARTITION BY</code> sends every row to a single partition. On large tables, '
        'aggregate first or partition by something.',
    ],
    mistakes=[
        'Using <code>ROW_NUMBER</code> for "top 3 salaries" and silently dropping an employee tied for 3rd.',
        'Using <code>RANK</code> for "the 3rd highest salary": with a tie for 2nd there is no rank 3, so the query '
        'returns nothing.',
        'Forgetting <code>PARTITION BY</code>, which ranks across the whole table instead of per department.',
    ],
    related=['top-n-per-group-with-ties', 'nth-highest-distinct-salary', 'remove-duplicates-keep-latest'],
),
# ----------------------------------------------------------------------------------------------------------------
dict(
    slug='running-total-and-moving-average', topic='Window functions', level='Intermediate',
    q='How do you compute a running total and a 7-day moving average?',
    guide=('SQL Interview Questions Reference.html', 'windows'),
    scenario=('A finance dashboard shows daily revenue with a running total and a 7-day moving average. '
              'The shop was closed on 5 January, so that date has no row.'),
    short=('Running total: <code>SUM(revenue) OVER (ORDER BY day ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT '
           'ROW)</code>. Moving average: <code>AVG(revenue) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND '
           'CURRENT ROW)</code>, which is the last 7 <em>rows</em>. If dates can be missing, use a '
           '<code>RANGE</code> frame with an interval, or fill the missing dates first, so the window really '
           'covers 7 calendar days.'),
    explain=[
        'The frame clause says which rows around the current row the function sees. <code>ROWS</code> counts '
        'physical rows; <code>RANGE</code> uses the value of the <code>ORDER BY</code> column, so '
        '<code>RANGE BETWEEN INTERVAL 6 DAYS PRECEDING AND CURRENT ROW</code> means "dates from 6 days ago to '
        'today", however many rows that is.',
        'When a date is missing, a 7-row window reaches back further than 7 days. In the output below, from '
        '8 January the two averages differ because the 7-row window still includes 1 January.',
        'The first rows have fewer than 7 days behind them, so their "7-day" average is really a 1- to 6-day '
        'average. Show it, hide it, or mark it, but decide deliberately.',
    ],
    setup="""CREATE TABLE daily_sales (day DATE, revenue INT);
INSERT INTO daily_sales VALUES
  ('2026-01-01', 100), ('2026-01-02', 120), ('2026-01-03',  80), ('2026-01-04', 110),
  ('2026-01-06', 150), ('2026-01-07',  90), ('2026-01-08', 130), ('2026-01-09', 100);""",
    examples=[
        dict(title='Running total, 7-row and 7-day averages', sql="""SELECT day, revenue,
  SUM(revenue) OVER (ORDER BY day
                     ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total,
  ROUND(AVG(revenue) OVER (ORDER BY day
                     ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 1)     AS avg_7_rows,
  ROUND(AVG(revenue) OVER (ORDER BY day
                     RANGE BETWEEN INTERVAL 6 DAYS PRECEDING AND CURRENT ROW), 1) AS avg_7_days,
  COUNT(*) OVER (ORDER BY day
                 RANGE BETWEEN INTERVAL 6 DAYS PRECEDING AND CURRENT ROW)       AS days_in_window
FROM daily_sales
ORDER BY day;"""),
    ],
    production=[
        'Aggregate to one row per day before applying the window. Windowing millions of raw orders is slower and '
        'gives several rows per date.',
        'For month-to-date totals add <code>PARTITION BY date_trunc(\'month\', day)</code> so the total restarts '
        'each month.',
        'A calendar (date spine) table joined with <code>LEFT JOIN</code> makes missing days explicit as zero, '
        'which most dashboards want anyway.',
        '<code>RANGE</code> with an interval is supported in PostgreSQL, Oracle, DuckDB and Spark SQL; SQL Server '
        'only supports <code>RANGE</code> with <code>UNBOUNDED</code> or <code>CURRENT ROW</code>, so fill the '
        'dates and use <code>ROWS</code> there.',
    ],
    mistakes=[
        'Writing only <code>ORDER BY day</code> with no frame. The default frame is <code>RANGE BETWEEN UNBOUNDED '
        'PRECEDING AND CURRENT ROW</code>, which gives tied dates the same running total.',
        'Calling a 7-row window "7 days" when dates have gaps.',
        'Forgetting that <code>AVG</code> ignores NULLs, so a NULL day lowers the divisor rather than counting as zero.',
    ],
    related=['last-value-window-frame-trap', 'month-over-month-growth', 'gaps-and-islands-consecutive-days'],
),
# ----------------------------------------------------------------------------------------------------------------
dict(
    slug='last-value-window-frame-trap', topic='Window functions', level='Advanced',
    q='Why does LAST_VALUE(salary) OVER (PARTITION BY dept ORDER BY salary) return each row\'s own salary?',
    guide=('SQL Interview Questions Reference.html', 'windows'),
    scenario=('A report should show every employee next to the highest salary in their department. The '
              'developer used <code>LAST_VALUE</code> ordered by salary, and every row shows its own salary '
              'instead.'),
    short=('Because of the default window frame. With an <code>ORDER BY</code>, the frame is <code>RANGE BETWEEN '
           'UNBOUNDED PRECEDING AND CURRENT ROW</code>, so the last row of the frame is the current row (or its '
           'ties). Extend the frame to <code>UNBOUNDED FOLLOWING</code>, or use <code>MAX(salary) OVER (PARTITION '
           'BY dept)</code> or <code>FIRST_VALUE</code> with a descending order.'),
    explain=[
        'Every window function sees a frame: the rows from the partition it may look at for the current row. '
        'Ranking functions ignore the frame, but value functions such as <code>LAST_VALUE</code>, '
        '<code>FIRST_VALUE</code> and <code>NTH_VALUE</code>, and aggregates such as <code>SUM</code>, use it.',
        'When <code>OVER</code> has an <code>ORDER BY</code> but no frame clause, the SQL standard default is '
        '<code>RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW</code>. The frame grows row by row and ends at '
        'the current row, so <code>LAST_VALUE</code> returns the current value. With ties it returns the value '
        'of the last tied peer, which is the same salary.',
        '<code>FIRST_VALUE</code> does not have this problem, because the frame always starts at the first row. '
        'That is why ordering descending and taking <code>FIRST_VALUE</code> is the common fix.',
    ],
    setup=EMPLOYEES,
    examples=[
        dict(title='The trap and three fixes', sql="""SELECT dept, name, salary,
  LAST_VALUE(salary) OVER (PARTITION BY dept ORDER BY salary)            AS last_default,
  LAST_VALUE(salary) OVER (PARTITION BY dept ORDER BY salary
       ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)         AS last_full_frame,
  FIRST_VALUE(salary) OVER (PARTITION BY dept ORDER BY salary DESC)     AS first_desc,
  MAX(salary) OVER (PARTITION BY dept)                                  AS max_salary
FROM employees
ORDER BY dept, salary;"""),
    ],
    after='Only <code>last_default</code> is wrong. Ben and Chen both show 110 because they are tied peers.',
    production=[
        'Prefer <code>MAX</code>/<code>MIN</code> with <code>PARTITION BY</code> when you only need the extreme '
        'value: it states the intent and needs no sort.',
        'When you need another column from the top row (for example the top earner\'s name), use '
        '<code>FIRST_VALUE(name) OVER (... ORDER BY salary DESC, emp_id)</code> with a tie-breaker.',
        'The same default frame applies in PostgreSQL, SQL Server, Oracle, Snowflake, BigQuery and Spark SQL.',
    ],
    mistakes=[
        'Adding <code>ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW</code> and expecting a different result: it '
        'still ends at the current row.',
        'Assuming ties are broken in a stable way. Without a unique tie-breaker, which tied row is "first" can '
        'change between runs.',
    ],
    related=['running-total-and-moving-average', 'row-number-vs-rank-vs-dense-rank', 'top-n-per-group-with-ties'],
),
# ----------------------------------------------------------------------------------------------------------------
dict(
    slug='filter-on-window-function', topic='Window functions', level='Intermediate',
    q='Can you filter on a window function in WHERE?',
    guide=('SQL Interview Questions Reference.html', 'windows'),
    scenario='You need the latest order of each customer, using ROW_NUMBER, and try to filter rn = 1 in WHERE.',
    short=('No. <code>WHERE</code> is evaluated before window functions are computed, so the column does not '
           'exist yet. Compute the window in a CTE or subquery and filter outside it, or use '
           '<code>QUALIFY</code> where it is supported (Databricks, Snowflake, BigQuery, DuckDB, Teradata).'),
    explain=[
        'SQL runs clauses in a logical order: <code>FROM</code> and joins, <code>WHERE</code>, <code>GROUP BY</code>, '
        '<code>HAVING</code>, window functions, <code>SELECT</code>, <code>DISTINCT</code>, <code>ORDER BY</code>, '
        '<code>LIMIT</code>. Window functions run after <code>WHERE</code> and <code>HAVING</code>, so neither '
        'can reference them.',
        'The portable fix is a CTE or derived table: compute the row number inside, filter outside. '
        '<code>QUALIFY</code> is a filter that runs after window functions, so it does the same thing in one '
        'statement.',
        'Filtering in <code>WHERE</code> first and then numbering gives a different answer: <code>WHERE status = '
        '\'paid\'</code> before <code>ROW_NUMBER</code> finds the latest <em>paid</em> order, which is not the same '
        'question as "is the latest order paid?".',
    ],
    setup="""CREATE TABLE orders (order_id INT, customer_id INT, order_ts TIMESTAMP, status VARCHAR);
INSERT INTO orders VALUES
  (1, 10, '2026-01-05 09:00', 'paid'),   (2, 10, '2026-01-09 14:30', 'refunded'),
  (3, 20, '2026-01-03 11:15', 'paid'),   (4, 20, '2026-01-07 16:45', 'paid'),
  (5, 30, '2026-01-08 10:00', 'paid');""",
    examples=[
        dict(title='Filtering in WHERE fails', error=True, sql="""SELECT order_id, customer_id,
       ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_ts DESC) AS rn
FROM orders
WHERE rn = 1;"""),
        dict(title='Portable fix: a CTE', sql="""WITH ranked AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id
                               ORDER BY order_ts DESC, order_id DESC) AS rn
  FROM orders
)
SELECT order_id, customer_id, order_ts, status
FROM ranked
WHERE rn = 1
ORDER BY customer_id;"""),
        dict(title='Same result with QUALIFY', sql="""SELECT order_id, customer_id, order_ts, status
FROM orders
QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id
                           ORDER BY order_ts DESC, order_id DESC) = 1
ORDER BY customer_id;"""),
    ],
    production=[
        'In Databricks and Snowflake <code>QUALIFY</code> is idiomatic and easy to read in latest-record and '
        'deduplication logic.',
        'In PostgreSQL, <code>SELECT DISTINCT ON (customer_id) ... ORDER BY customer_id, order_ts DESC</code> is a '
        'shortcut for "first row per group".',
        'For huge tables, check whether you can filter the input first (for example to the last 30 days) before '
        'the window, as long as that does not change the meaning.',
    ],
    mistakes=[
        'Trying <code>HAVING rn = 1</code>: <code>HAVING</code> also runs before window functions.',
        'Moving a condition from outside the CTE to inside it, which changes the question being answered.',
        'Ordering by a timestamp with ties and no tie-breaker, so "latest" changes between runs.',
    ],
    related=['remove-duplicates-keep-latest', 'top-n-per-group-with-ties', 'row-number-vs-rank-vs-dense-rank'],
),
# ----------------------------------------------------------------------------------------------------------------
dict(
    slug='top-n-per-group-with-ties', topic='Window functions', level='Intermediate',
    q='Top 3 products by revenue per category: ROW_NUMBER, RANK or DENSE_RANK?',
    guide=('SQL Interview Questions Reference.html', 'windows'),
    scenario=('Merchandising wants the top 3 products in each category for a homepage banner. In Books, '
              'two products share first place and two share third.'),
    short=('It depends on how ties should be handled, so ask. <code>ROW_NUMBER &lt;= 3</code> returns exactly 3 '
           'rows and drops one tied product (pick it with a tie-breaker). <code>RANK &lt;= 3</code> returns every '
           'product tied for a top-3 place, so it can return more than 3. <code>DENSE_RANK &lt;= 3</code> returns '
           'the products with the top 3 revenue <em>values</em>, which can be many more rows.'),
    explain=[
        'A banner with exactly three slots needs <code>ROW_NUMBER</code> plus a deliberate tie-breaker (for '
        'example newest product or best rating).',
        'A "top performers" report usually wants <code>RANK</code>: anyone tied with third place is included, '
        'which is the fair reading of "top 3".',
        '<code>DENSE_RANK &lt;= 3</code> answers a different question: "which products have one of the three '
        'highest revenue figures?". With many ties it can return many products.',
    ],
    setup="""CREATE TABLE product_revenue (category VARCHAR, product VARCHAR, revenue INT);
INSERT INTO product_revenue VALUES
  ('Books', 'SQL Basics', 900), ('Books', 'Spark Guide', 900), ('Books', 'Data Design', 700),
  ('Books', 'Kafka Notes', 700), ('Books', 'dbt Primer', 600), ('Books', 'Iceberg Intro', 400),
  ('Games', 'Chess', 800), ('Games', 'Go', 600), ('Games', 'Poker', 300), ('Games', 'Bridge', 200);""",
    examples=[
        dict(title='How many rows each rule returns per category', sql="""WITH ranked AS (
  SELECT category, product, revenue,
    ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue DESC, product) AS rn,
    RANK()       OVER (PARTITION BY category ORDER BY revenue DESC)          AS rnk,
    DENSE_RANK() OVER (PARTITION BY category ORDER BY revenue DESC)          AS drnk
  FROM product_revenue
)
SELECT category,
       COUNT(*) FILTER (WHERE rn   <= 3) AS by_row_number,
       COUNT(*) FILTER (WHERE rnk  <= 3) AS by_rank,
       COUNT(*) FILTER (WHERE drnk <= 3) AS by_dense_rank
FROM ranked
GROUP BY category
ORDER BY category;"""),
        dict(title='Top 3 per category, ties included (RANK)', sql="""SELECT category, product, revenue
FROM product_revenue
QUALIFY RANK() OVER (PARTITION BY category ORDER BY revenue DESC) <= 3
ORDER BY category, revenue DESC, product;"""),
    ],
    after=('In Books, <code>RANK</code> numbers the products 1, 1, 3, 3, 5, 6 and <code>DENSE_RANK</code> numbers '
           'them 1, 1, 2, 2, 3, 4, so the three rules return 3, 4 and 5 products. Games has no ties, so all three '
           'agree.'),
    production=[
        'Write the tie rule into the specification or the column comment. "Top 3" is ambiguous and the three '
        'functions give different answers.',
        'If the result feeds a UI with a fixed number of slots, a deterministic <code>ROW_NUMBER</code> tie-breaker '
        'stops the banner changing on every refresh.',
    ],
    mistakes=[
        'Using <code>LIMIT 3</code>: that gives the top 3 overall, not per category.',
        'Assuming <code>DENSE_RANK &lt;= 3</code> means at most 3 rows.',
        'Leaving the tie-breaker out of <code>ROW_NUMBER</code>, so different runs show different products.',
    ],
    related=['row-number-vs-rank-vs-dense-rank', 'nth-highest-distinct-salary', 'filter-on-window-function'],
),
# ----------------------------------------------------------------------------------------------------------------
dict(
    slug='month-over-month-growth', topic='Window functions', level='Intermediate',
    q='How do you compute month-over-month revenue growth?',
    guide=('SQL Interview Questions Reference.html', 'windows'),
    scenario='A KPI tile shows revenue growth versus the previous month. There were no sales at all in March.',
    short=('Aggregate to one row per month, then compare each month with <code>LAG(revenue) OVER (ORDER BY '
           'month)</code>: <code>(revenue - prev) / NULLIF(prev, 0)</code>. Build a month spine first so a month '
           'with no sales exists as zero; otherwise <code>LAG</code> compares April with February.'),
    explain=[
        '<code>LAG(x, n)</code> returns the value from n rows earlier in the window order (default 1). It looks '
        'at rows, not calendar months, which is why missing months matter.',
        '<code>NULLIF(prev, 0)</code> turns a zero denominator into NULL, so growth after a zero month is NULL '
        'rather than a divide-by-zero error. Multiply by <code>100.0</code> to avoid integer division.',
        'The first example shows the wrong answer when March has no row: April is compared with February. The '
        'second builds a month spine with <code>generate_series</code> and fills March with 0.',
    ],
    setup="""CREATE TABLE sales (sale_date DATE, amount INT);
INSERT INTO sales VALUES
  ('2026-01-10', 400), ('2026-01-22', 600), ('2026-02-03', 700),
  ('2026-02-25', 500), ('2026-04-12', 900);""",
    examples=[
        dict(title='Wrong: LAG over the months that happen to exist', sql="""WITH monthly AS (
  SELECT CAST(date_trunc('month', sale_date) AS DATE) AS month, SUM(amount) AS revenue
  FROM sales GROUP BY 1
)
SELECT month, revenue,
       LAG(revenue) OVER (ORDER BY month) AS prev_revenue,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
             / NULLIF(LAG(revenue) OVER (ORDER BY month), 0), 1) AS growth_pct
FROM monthly ORDER BY month;"""),
        dict(title='Right: a month spine, so March exists as zero', sql="""WITH months AS (
  SELECT CAST(m AS DATE) AS month
  FROM generate_series(DATE '2026-01-01', DATE '2026-04-01', INTERVAL 1 MONTH) AS t(m)
),
monthly AS (
  SELECT m.month, COALESCE(SUM(s.amount), 0) AS revenue
  FROM months m
  LEFT JOIN sales s ON date_trunc('month', s.sale_date) = m.month
  GROUP BY m.month
)
SELECT month, revenue,
       LAG(revenue) OVER (ORDER BY month) AS prev_revenue,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
             / NULLIF(LAG(revenue) OVER (ORDER BY month), 0), 1) AS growth_pct
FROM monthly ORDER BY month;"""),
    ],
    after='April shows NULL growth in the second result: growth from zero is undefined, which is the honest answer.',
    production=[
        'Keep a calendar dimension (one row per day with month, quarter and fiscal attributes) and join to it '
        'instead of generating the spine in every query.',
        'Decide how the KPI displays growth from zero ("new", "n/a") rather than showing an infinite percentage.',
        'Compare complete months only. The current, partial month makes growth look like a collapse.',
    ],
    mistakes=[
        'Integer division: <code>(200 - 100) / 100</code> is 1, but <code>(150 - 100) / 100</code> is 0 in '
        'integer arithmetic.',
        'Using <code>LAG</code> without a spine when months can be missing.',
        'Computing growth on raw rows before aggregating to months.',
    ],
    related=['running-total-and-moving-average', 'gaps-and-islands-consecutive-days', 'not-in-with-null'],
),
# ----------------------------------------------------------------------------------------------------------------
dict(
    slug='gaps-and-islands-consecutive-days', topic='Gaps and islands', level='Advanced',
    q='What is the gaps-and-islands problem? Find users with 3 or more consecutive login days.',
    guide=('SQL Interview Questions Reference.html', 'puzzles'),
    scenario=('Product wants to reward users with a login streak of at least 3 days. Users can log in several '
              'times a day.'),
    short=('An island is a run of consecutive values; a gap is where the run breaks. Deduplicate to one row per '
           'user per day, then subtract <code>ROW_NUMBER()</code> days from each date: consecutive days produce '
           'the same result, which becomes the island key. Group by user and key and keep islands with '
           '<code>COUNT(*) &gt;= 3</code>.'),
    explain=[
        'For consecutive dates, the date and its row number both go up by 1 each row, so <code>date - '
        'row_number</code> stays constant. When a day is skipped the date jumps by 2 while the row number goes '
        'up by 1, so the difference changes and a new island starts.',
        'Deduplicating first matters: two logins on the same day would get two row numbers and break the '
        'arithmetic. <code>SELECT DISTINCT user_id, login_date</code> fixes it.',
        'The same pattern finds consecutive months of payment, runs of sensor readings above a threshold, or '
        'ranges of sequential IDs.',
    ],
    setup="""CREATE TABLE logins (user_id INT, login_ts TIMESTAMP);
INSERT INTO logins VALUES
  (1, '2026-03-01 08:00'), (1, '2026-03-02 09:10'), (1, '2026-03-02 21:40'),
  (1, '2026-03-03 07:30'), (1, '2026-03-05 10:00'), (1, '2026-03-06 10:00'),
  (2, '2026-03-01 12:00'), (2, '2026-03-03 12:00'), (2, '2026-03-04 12:00'),
  (3, '2026-03-10 18:00'), (3, '2026-03-11 18:00'), (3, '2026-03-12 18:00'),
  (3, '2026-03-13 18:00');""",
    examples=[
        dict(title='Step 1: the island key', sql="""WITH days AS (
  SELECT DISTINCT user_id, CAST(login_ts AS DATE) AS login_date FROM logins
)
SELECT user_id, login_date,
       ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY login_date) AS rn,
       login_date - CAST(ROW_NUMBER() OVER (PARTITION BY user_id
                                            ORDER BY login_date) AS INT) AS island
FROM days
ORDER BY user_id, login_date;"""),
        dict(title='Step 2: streaks of 3 or more days', sql="""WITH days AS (
  SELECT DISTINCT user_id, CAST(login_ts AS DATE) AS login_date FROM logins
),
islands AS (
  SELECT user_id, login_date,
         login_date - CAST(ROW_NUMBER() OVER (PARTITION BY user_id
                                              ORDER BY login_date) AS INT) AS island
  FROM days
)
SELECT user_id, MIN(login_date) AS streak_start, MAX(login_date) AS streak_end,
       COUNT(*) AS days
FROM islands
GROUP BY user_id, island
HAVING COUNT(*) >= 3
ORDER BY user_id, streak_start;"""),
    ],
    after=('User 1 logged in twice on 2 March but still has one 3-day streak. User 2\'s best run is 2 days, so '
           'user 2 is not returned.'),
    production=[
        'Use the user\'s local date, not UTC, if a "day" means their day. Converting timestamps is part of the '
        'logic, not a detail.',
        'For a current streak on a large event table, keep a daily activity table (user, date) and compute '
        'streaks from that instead of from raw events.',
        'Date arithmetic differs by engine: <code>DATEADD(day, -rn, d)</code> in SQL Server, <code>date_sub(d, '
        'rn)</code> in Spark SQL, <code>d - rn</code> in PostgreSQL and DuckDB.',
    ],
    mistakes=[
        'Skipping the deduplication step, so repeat logins on the same day break streaks.',
        'Using <code>LAG</code> to flag breaks and then forgetting to turn the flags into a running group number '
        '(the other valid approach is a running <code>SUM</code> of "new island" flags).',
        'Using <code>RANK</code> instead of <code>ROW_NUMBER</code> on non-unique dates.',
    ],
    related=['running-total-and-moving-average', 'row-number-vs-rank-vs-dense-rank', 'month-over-month-growth'],
),
# ----------------------------------------------------------------------------------------------------------------
dict(
    slug='remove-duplicates-keep-latest', topic='Deduplication', level='Intermediate',
    q='How do you remove duplicate rows, keeping the latest version of each key?',
    guide=('SQL Interview Questions Reference.html', 'puzzles'),
    scenario=('A customer feed lands every hour and the same customer arrives several times with updated '
              'details. Silver must hold one row per customer: the latest.'),
    short=('Number the rows per business key with <code>ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY '
           'updated_at DESC, ingested_at DESC)</code> and keep <code>rn = 1</code>, using a CTE or '
           '<code>QUALIFY</code>. Write the result to a new table or <code>MERGE</code> it into the target; '
           'deleting "from the CTE" only works in SQL Server.'),
    explain=[
        '<code>ROW_NUMBER</code> (not <code>RANK</code>) guarantees exactly one row per key, even if two versions '
        'share the same <code>updated_at</code>. The second sort column decides those ties deterministically.',
        'A plain <code>DISTINCT</code> does not help: the versions differ in some column, so they are not '
        'duplicates to <code>DISTINCT</code>. Those are versions of a key, and you have to choose one.',
        'How you apply it depends on the engine. In a lakehouse you usually rebuild the clean table or '
        '<code>MERGE</code> the latest rows into it. In PostgreSQL you can delete with a join on a unique row id; '
        'in SQL Server you can delete through a CTE.',
    ],
    setup="""CREATE TABLE customers_raw (customer_id INT, email VARCHAR, city VARCHAR,
                            updated_at TIMESTAMP, ingested_at TIMESTAMP);
INSERT INTO customers_raw VALUES
  (1, 'asha@x.com',   'Pune',   '2026-02-01 10:00', '2026-02-01 11:00'),
  (1, 'asha@x.com',   'Mumbai', '2026-02-05 09:00', '2026-02-05 10:00'),
  (2, 'ben@x.com',    'Delhi',  '2026-02-03 12:00', '2026-02-03 13:00'),
  (2, 'ben@new.com',  'Delhi',  '2026-02-03 12:00', '2026-02-03 14:00'),
  (3, 'chen@x.com',   'Chennai','2026-02-02 08:00', '2026-02-02 09:00');""",
    examples=[
        dict(title='Latest version per customer', sql="""CREATE OR REPLACE TABLE customers AS
SELECT customer_id, email, city, updated_at
FROM customers_raw
QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id
                           ORDER BY updated_at DESC, ingested_at DESC) = 1;

SELECT * FROM customers ORDER BY customer_id;"""),
    ],
    after=('Customer 2 has two versions with the same <code>updated_at</code>; the later <code>ingested_at</code> '
           'wins, so the new email is kept.'),
    production=[
        'Agree the ordering rule with the source owner. "Latest" can mean source update time, CDC sequence number '
        'or ingestion time, and they disagree when data arrives late.',
        'In Delta Lake or Iceberg, deduplicate the incoming batch this way and then <code>MERGE</code> into the '
        'target with a condition such as <code>WHEN MATCHED AND s.updated_at &gt; t.updated_at THEN UPDATE</code>, '
        'so an older late record never overwrites a newer one.',
        'Count rows before and after, and alert if the duplicate ratio jumps: it often signals a broken upstream '
        'extract.',
    ],
    mistakes=[
        '<code>WITH d AS (...) DELETE FROM d WHERE rn &gt; 1</code> outside SQL Server: PostgreSQL, Spark SQL and '
        'most others reject deleting from a CTE.',
        'Using <code>RANK</code>, which keeps both rows when the timestamps tie.',
        'Using <code>MAX(updated_at)</code> with <code>GROUP BY</code> and then joining back, which also returns '
        'two rows on ties and is slower.',
    ],
    related=['filter-on-window-function', 'row-number-vs-rank-vs-dense-rank', 'join-fan-out-double-counting'],
),
# ----------------------------------------------------------------------------------------------------------------
dict(
    slug='nth-highest-distinct-salary', topic='Ranking', level='Intermediate',
    q='Return the Nth highest distinct salary, or NULL if there is none.',
    guide=('SQL Interview Questions Reference.html', 'puzzles'),
    scenario=('An interview classic: return the 2nd highest salary. Two employees share the second-highest '
              'value, and the query must return NULL (not an empty result) when the Nth salary does not exist.'),
    short=('Rank the distinct values with <code>DENSE_RANK() OVER (ORDER BY salary DESC)</code> and pick rank N, '
           'or use <code>SELECT DISTINCT salary ... ORDER BY salary DESC LIMIT 1 OFFSET N-1</code>. Wrap either '
           'in a scalar subquery: a scalar subquery with no rows returns NULL, which satisfies the "or NULL" '
           'part.'),
    explain=[
        '"Distinct" is the key word. The salaries are 120, 110, 110, 95, 90 and 80, so the 2nd highest distinct '
        'salary is 110 and the 3rd is 95. <code>DENSE_RANK</code> gives exactly that numbering; <code>RANK</code> '
        'would number 95 as 4.',
        'A query that finds nothing returns zero rows, not NULL. Selecting it as a scalar subquery '
        '(<code>SELECT (subquery) AS nth</code>) always returns exactly one row: the value, or NULL.',
        'Per-group versions use <code>PARTITION BY dept</code> and filter on the rank.',
    ],
    setup=EMPLOYEES,
    examples=[
        dict(title='2nd, 3rd and 10th highest distinct salary', sql="""SELECT
  (SELECT DISTINCT salary FROM employees
   ORDER BY salary DESC LIMIT 1 OFFSET 1)                     AS second_highest,
  (SELECT salary FROM (SELECT salary,
            DENSE_RANK() OVER (ORDER BY salary DESC) AS r FROM employees) x
   WHERE r = 3 LIMIT 1)                                      AS third_highest,
  (SELECT DISTINCT salary FROM employees
   ORDER BY salary DESC LIMIT 1 OFFSET 9)                     AS tenth_highest;"""),
        dict(title='Second highest per department', sql="""SELECT dept, salary AS second_highest
FROM (SELECT DISTINCT dept, salary FROM employees) d
QUALIFY DENSE_RANK() OVER (PARTITION BY dept ORDER BY salary DESC) = 2
ORDER BY dept;"""),
    ],
    production=[
        'Departments with a single distinct salary have no 2nd highest and simply do not appear in the per-group '
        'result. If the report needs every department, <code>LEFT JOIN</code> the result to the department list.',
        'SQL Server uses <code>OFFSET 1 ROWS FETCH NEXT 1 ROWS ONLY</code> instead of <code>LIMIT</code>.',
    ],
    mistakes=[
        '<code>SELECT MAX(salary) FROM employees WHERE salary &lt; (SELECT MAX(salary) ...)</code> works for N = 2 '
        'but does not generalise.',
        'Forgetting <code>DISTINCT</code> with <code>OFFSET</code>, so a tie for first returns the top value again.',
        'Using <code>RANK</code>, which skips numbers after ties and can find nothing for N.',
    ],
    related=['row-number-vs-rank-vs-dense-rank', 'top-n-per-group-with-ties', 'not-in-with-null'],
),
# ----------------------------------------------------------------------------------------------------------------
dict(
    slug='join-fan-out-double-counting', topic='Joins', level='Advanced',
    q='Why does revenue double after joining orders to items and payments, and how do you fix it?',
    guide=('SQL Interview Questions Reference.html', 'joins'),
    scenario=('A finance report joins orders to order_items (to count items) and to payments (to check what was '
              'paid). Total revenue comes out higher than the orders table says.'),
    short=('Join fan-out. Joining one order to 3 items and 2 payments produces 3 × 2 = 6 rows for that order, so '
           'every order-level amount is summed 6 times. Fix it by aggregating each child table to the order '
           'grain (one row per order) before joining, and always state and test the grain of a query.'),
    explain=[
        'A join returns every matching pair. Joining a parent to two independent child tables multiplies their '
        'row counts per parent. This is sometimes called a chasm trap.',
        '<code>COUNT(DISTINCT ...)</code> can rescue counts, but there is no equivalent fix for sums. '
        '<code>SUM(DISTINCT amount)</code> is wrong whenever two different rows happen to have the same amount.',
        'The fix is to bring each child to the parent\'s grain first, in CTEs, then join one-to-one.',
    ],
    setup="""CREATE TABLE orders (order_id INT, order_total INT);
CREATE TABLE order_items (order_id INT, sku VARCHAR);
CREATE TABLE payments (order_id INT, paid INT);
INSERT INTO orders VALUES (1, 300), (2, 100);
INSERT INTO order_items VALUES (1, 'A'), (1, 'B'), (1, 'C'), (2, 'D');
INSERT INTO payments VALUES (1, 200), (1, 100), (2, 100);""",
    examples=[
        dict(title='Wrong: joining both children at once', sql="""SELECT SUM(o.order_total) AS revenue,
       COUNT(i.sku)       AS items,
       SUM(p.paid)        AS paid
FROM orders o
JOIN order_items i ON i.order_id = o.order_id
JOIN payments    p ON p.order_id = o.order_id;"""),
        dict(title='Right: aggregate each child to the order grain first', sql="""WITH items AS (
  SELECT order_id, COUNT(*) AS items FROM order_items GROUP BY order_id
),
paid AS (
  SELECT order_id, SUM(paid) AS paid FROM payments GROUP BY order_id
)
SELECT SUM(o.order_total) AS revenue, SUM(i.items) AS items, SUM(p.paid) AS paid
FROM orders o
LEFT JOIN items i ON i.order_id = o.order_id
LEFT JOIN paid  p ON p.order_id = o.order_id;"""),
    ],
    after='The true figures are 400 revenue, 4 items and 400 paid. The first query reports 1,900, 7 and 1,000.',
    production=[
        'Add a uniqueness test on the declared grain of every model, for example a dbt <code>unique</code> test on '
        '<code>order_id</code> for an orders mart.',
        'Compare row counts before and after each join in development. A join that should be one-to-one but '
        'multiplies rows is the bug.',
        'In star schemas, join facts to dimensions (many-to-one), never fact to fact on a shared key. Aggregate '
        'facts to a common grain first, a technique called drill-across.',
    ],
    mistakes=[
        'Adding <code>DISTINCT</code> to the final select to "remove duplicates", which hides the fan-out.',
        'Using <code>SUM(DISTINCT ...)</code>, which also drops legitimate equal amounts.',
        'Switching to <code>LEFT JOIN</code>, which fixes missing rows but not multiplication.',
    ],
    related=['remove-duplicates-keep-latest', 'not-in-with-null', 'sargable-predicates-and-indexes'],
),
# ----------------------------------------------------------------------------------------------------------------
dict(
    slug='not-in-with-null', topic='NULL handling', level='Intermediate',
    q='Why does NOT IN return no rows when the subquery contains a NULL? What should you use instead?',
    guide=('SQL Interview Questions Reference.html', 'nulls'),
    scenario=('You need customers who have never placed an order. One order row has a NULL customer_id, and the '
              '<code>NOT IN</code> query suddenly returns nothing.'),
    short=('<code>x NOT IN (1, 2, NULL)</code> means <code>x &lt;&gt; 1 AND x &lt;&gt; 2 AND x &lt;&gt; NULL</code>. '
           'The last comparison is UNKNOWN, so the whole condition is never TRUE and no rows pass. Use '
           '<code>NOT EXISTS</code> (or a <code>LEFT JOIN ... WHERE right.key IS NULL</code>), which is NULL-safe.'),
    explain=[
        'SQL has three-valued logic: TRUE, FALSE and UNKNOWN. Any comparison with NULL is UNKNOWN, and '
        '<code>WHERE</code> keeps only rows where the condition is TRUE.',
        '<code>TRUE AND UNKNOWN</code> is UNKNOWN, so one NULL in the list makes every <code>NOT IN</code> check '
        'UNKNOWN. <code>IN</code> does not have the problem because <code>TRUE OR UNKNOWN</code> is TRUE.',
        '<code>NOT EXISTS</code> asks "is there a matching row?", which is always TRUE or FALSE, so NULLs in the '
        'subquery cannot poison it.',
    ],
    setup="""CREATE TABLE customers (customer_id INT, name VARCHAR);
CREATE TABLE orders (order_id INT, customer_id INT);
INSERT INTO customers VALUES (1, 'Asha'), (2, 'Ben'), (3, 'Chen');
INSERT INTO orders VALUES (100, 1), (101, 1), (102, NULL);""",
    examples=[
        dict(title='Three ways to find customers with no orders', sql="""SELECT 'NOT IN' AS method, COUNT(*) AS customers_found
FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders)
UNION ALL
SELECT 'NOT EXISTS', COUNT(*)
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id)
UNION ALL
SELECT 'LEFT JOIN / IS NULL', COUNT(*)
FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id
WHERE o.order_id IS NULL;"""),
    ],
    after='Ben and Chen have no orders, so the right answer is 2. <code>NOT IN</code> finds 0.',
    production=[
        'Prefer <code>NOT EXISTS</code> for anti joins by default. Optimisers turn it into an efficient anti '
        'join in PostgreSQL, SQL Server, Oracle and Spark.',
        'If you must use <code>NOT IN</code>, filter the subquery: <code>WHERE customer_id IS NOT NULL</code>.',
        'Declare join keys <code>NOT NULL</code> where the business allows it. The constraint documents the data '
        'and removes the trap.',
    ],
    mistakes=[
        'Testing only on clean sample data and shipping a query that breaks the first time a NULL arrives.',
        'Writing <code>WHERE col = NULL</code> instead of <code>WHERE col IS NULL</code>.',
        'In the <code>LEFT JOIN</code> version, testing a nullable column of the right table instead of its key.',
    ],
    related=['join-fan-out-double-counting', 'month-over-month-growth', 'nth-highest-distinct-salary'],
),
# ----------------------------------------------------------------------------------------------------------------
dict(
    slug='sargable-predicates-and-indexes', topic='Query optimisation', level='Advanced',
    q='Why doesn\'t WHERE YEAR(order_date) = 2026 use the index on order_date?',
    guide=('SQL Interview Questions Reference.html', 'performance'),
    scenario=('A report filtering a year of orders is slow even though <code>order_date</code> has an index. '
              'The query wraps the column in a function.'),
    short=('An index is sorted by the column\'s value, not by <code>YEAR(order_date)</code>, so the database cannot '
           'seek into it and scans every row. Rewrite the filter so the column stands alone, as a half-open '
           'range: <code>order_date &gt;= \'2026-01-01\' AND order_date &lt; \'2027-01-01\'</code>. Such a predicate '
           'is called sargable (Search ARGument ABLE).'),
    explain=[
        'A B-tree index on <code>order_date</code> lets the engine jump to the first 2026 date and read forward. '
        'With a function around the column, the engine would have to compute the function for every row to know '
        'which rows match, so it scans.',
        'The same applies to <code>CAST(col AS ...)</code>, <code>col + 1 = 10</code>, <code>LOWER(email) = '
        '...</code> and <code>LIKE \'%abc\'</code>. Move the arithmetic to the constant side, or create an '
        'expression index (PostgreSQL) or indexed computed column (SQL Server) when the function is unavoidable.',
        'The example uses SQLite (built into Python) so the plan output is real: <code>SCAN</code> means a full '
        'scan, <code>SEARCH ... USING INDEX</code> means an index range seek.',
    ],
    engine='sqlite',
    setup="""CREATE TABLE orders (order_id INTEGER PRIMARY KEY, order_date TEXT, amount INTEGER);
CREATE INDEX ix_orders_date ON orders (order_date);""",
    examples=[
        dict(title='Function on the column: full scan', plan=True, sql="""EXPLAIN QUERY PLAN
SELECT SUM(amount) FROM orders
WHERE strftime('%Y', order_date) = '2026';"""),
        dict(title='Half-open range: index seek', plan=True, sql="""EXPLAIN QUERY PLAN
SELECT SUM(amount) FROM orders
WHERE order_date >= '2026-01-01' AND order_date < '2027-01-01';"""),
    ],
    production=[
        'Use half-open ranges (<code>&gt;= start AND &lt; next_start</code>) for dates and timestamps. '
        '<code>BETWEEN \'2026-01-01\' AND \'2026-12-31\'</code> misses everything after midnight on 31 December '
        'for timestamp columns.',
        'Lakehouse tables have no B-tree indexes, but the same rule decides data skipping: Delta and Iceberg keep '
        'min/max statistics per file, and a plain range filter on the column lets the engine skip files. Wrapping '
        'the column in a function can stop that pruning.',
        'Read the plan (<code>EXPLAIN</code>, <code>EXPLAIN ANALYZE</code>) before and after a change rather than '
        'trusting intuition.',
    ],
    mistakes=[
        'Comparing a date column to a string in a format the engine has to convert row by row.',
        'Implicit type conversion, such as comparing a <code>VARCHAR</code> column to a number, which can apply a '
        'function to the column silently.',
        'Adding more indexes instead of fixing the predicate.',
    ],
    related=['join-fan-out-double-counting', 'not-in-with-null', 'running-total-and-moving-average'],
),
]
