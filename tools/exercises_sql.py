"""In-browser SQL exercises (Practice). Runs on SQLite: sql.js in the browser, Python's sqlite3 at build time.

Each exercise: the build runs `solution` to get the expected result, and asserts every query in `traps`
(the common wrong answers) returns something different, so the checker really catches those mistakes.
Results are compared ignoring row order unless `ordered` is True, and ignoring column names.
"""

EXERCISES = [
    dict(slug='find-duplicate-emails', title='Find duplicate emails', level='Beginner', topic='Aggregation',
         prompt='Return every email that appears more than once in <code>users</code>, with how many times it appears. '
                'Columns: <code>email</code>, <code>n</code>.',
         setup="""CREATE TABLE users (id INTEGER, email TEXT);
INSERT INTO users VALUES (1, 'asha@mail.com'), (2, 'ben@mail.com'), (3, 'asha@mail.com'),
  (4, 'chen@mail.com'), (5, 'ben@mail.com'), (6, 'asha@mail.com'), (7, 'dev@mail.com');""",
         solution="""SELECT email, COUNT(*) AS n
FROM users
GROUP BY email
HAVING COUNT(*) > 1;""",
         traps=["SELECT email, COUNT(*) FROM users GROUP BY email",
                "SELECT DISTINCT email, 2 FROM users"],
         hints=['Group the rows by email.', 'Filter groups with HAVING, which runs after GROUP BY. WHERE cannot see COUNT(*).'],
         explain='WHERE filters rows before grouping; HAVING filters groups after aggregation, so the count condition belongs in HAVING.',
         question=None),
    dict(slug='second-highest-salary', title='Second highest salary', level='Beginner', topic='Ranking',
         prompt='Return the second highest <em>distinct</em> salary from <code>employees</code> as a single column named '
                '<code>second_highest</code>. Two people share the top salary, so the answer is not the second row.',
         setup="""CREATE TABLE employees (id INTEGER, name TEXT, salary INTEGER);
INSERT INTO employees VALUES (1, 'Asha', 120), (2, 'Ben', 120), (3, 'Chen', 110), (4, 'Dev', 95), (5, 'Eli', 110);""",
         solution="""SELECT MAX(salary) AS second_highest
FROM employees
WHERE salary < (SELECT MAX(salary) FROM employees);""",
         traps=["SELECT salary FROM employees ORDER BY salary DESC LIMIT 1 OFFSET 1",
                "SELECT salary FROM (SELECT salary, ROW_NUMBER() OVER (ORDER BY salary DESC) rn FROM employees) WHERE rn = 2"],
         hints=['Duplicates at the top mean ORDER BY … OFFSET 1 returns 120 again.',
                'Either take the MAX below the overall MAX, or use DENSE_RANK() and keep rank 2.'],
         explain=('ROW_NUMBER and OFFSET count rows, not distinct values. DENSE_RANK or a nested MAX works on distinct values, '
                  'and the MAX version returns NULL rather than no rows when there is no second salary.'),
         question='nth-highest-distinct-salary'),
    dict(slug='customers-without-orders', title='Customers who never ordered', level='Beginner', topic='Joins & NULLs',
         prompt='Return the <code>name</code> of every customer with no orders. One order was imported without a customer, '
                'so <code>orders.customer_id</code> contains a NULL.',
         setup="""CREATE TABLE customers (id INTEGER, name TEXT);
CREATE TABLE orders (id INTEGER, customer_id INTEGER, amount INTEGER);
INSERT INTO customers VALUES (1, 'Asha'), (2, 'Ben'), (3, 'Chen'), (4, 'Dev');
INSERT INTO orders VALUES (10, 1, 300), (11, 1, 150), (12, 3, 80), (13, NULL, 60);""",
         solution="""SELECT c.name
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id);""",
         traps=["SELECT name FROM customers WHERE id NOT IN (SELECT customer_id FROM orders)"],
         hints=['Try NOT IN first and look at the result: why is it empty?',
                'Use NOT EXISTS, or a LEFT JOIN that keeps rows where the order side IS NULL.'],
         explain=('With a NULL in the list, <code>id NOT IN (1, 3, NULL)</code> is never TRUE, so NOT IN returns no rows. '
                  'NOT EXISTS and LEFT JOIN … IS NULL are both NULL-safe.'),
         question='not-in-with-null'),
    dict(slug='paid-orders-per-customer', title='Paid orders per customer, including zero', level='Intermediate', topic='Joins & NULLs',
         prompt='List every customer with the number of their orders whose status is <code>\'paid\'</code>. Customers with no '
                'paid orders must appear with 0. Columns: <code>name</code>, <code>paid_orders</code>.',
         setup="""CREATE TABLE customers (id INTEGER, name TEXT);
CREATE TABLE orders (id INTEGER, customer_id INTEGER, status TEXT);
INSERT INTO customers VALUES (1, 'Asha'), (2, 'Ben'), (3, 'Chen');
INSERT INTO orders VALUES (10, 1, 'paid'), (11, 1, 'paid'), (12, 1, 'refunded'), (13, 2, 'refunded');""",
         solution="""SELECT c.name, COUNT(o.id) AS paid_orders
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id AND o.status = 'paid'
GROUP BY c.id, c.name;""",
         traps=["SELECT c.name, COUNT(o.id) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.status = 'paid' GROUP BY c.id, c.name",
                "SELECT c.name, COUNT(*) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id AND o.status = 'paid' GROUP BY c.id, c.name"],
         hints=['A condition on the right-hand table in WHERE turns a LEFT JOIN into an INNER JOIN.',
                'Move the status filter into the ON clause, and count a column from orders, not *.'],
         explain=('Filtering <code>o.status</code> in WHERE drops customers whose order columns are NULL. In the ON clause it only '
                  'limits which orders match. COUNT(*) would count the NULL-extended row as 1, so count <code>o.id</code>.'),
         question=None),
    dict(slug='top-earner-per-department', title='Top earner per department, keeping ties', level='Intermediate', topic='Window functions',
         prompt='For each department return the highest-paid employee. If two people tie for the top salary, return both. '
                'Columns: <code>dept</code>, <code>name</code>, <code>salary</code>.',
         setup="""CREATE TABLE employees (name TEXT, dept TEXT, salary INTEGER);
INSERT INTO employees VALUES ('Asha', 'Data', 150), ('Ben', 'Data', 150), ('Chen', 'Data', 120),
  ('Dev', 'Sales', 90), ('Eli', 'Sales', 110), ('Fay', 'Ops', 70);""",
         solution="""WITH ranked AS (
  SELECT dept, name, salary,
         RANK() OVER (PARTITION BY dept ORDER BY salary DESC) AS rnk
  FROM employees
)
SELECT dept, name, salary FROM ranked WHERE rnk = 1;""",
         traps=["SELECT dept, name, salary FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY dept ORDER BY salary DESC) rn FROM employees) WHERE rn = 1"],
         hints=['Rank employees within each department (PARTITION BY dept).',
                'ROW_NUMBER picks one of the tied rows at random; RANK or DENSE_RANK gives both rank 1.'],
         explain=('ROW_NUMBER always breaks ties, so one of Asha and Ben would vanish, and which one can change between runs. '
                  'RANK() = 1 keeps every tied row. A window function cannot go in WHERE, so rank in a CTE and filter outside.'),
         question='top-n-per-group-with-ties'),
    dict(slug='running-total-by-day', title='Running total of revenue', level='Intermediate', topic='Window functions',
         prompt='<code>sales</code> has one row per sale. Return one row per day with that day\'s revenue and the running total '
                'up to and including that day, ordered by day. Columns: <code>day</code>, <code>revenue</code>, <code>running_total</code>.',
         setup="""CREATE TABLE sales (day TEXT, amount INTEGER);
INSERT INTO sales VALUES ('2026-03-01', 100), ('2026-03-01', 50), ('2026-03-02', 80),
  ('2026-03-03', 120), ('2026-03-03', 30), ('2026-03-04', 40);""",
         solution="""SELECT day,
       SUM(amount) AS revenue,
       SUM(SUM(amount)) OVER (ORDER BY day) AS running_total
FROM sales
GROUP BY day
ORDER BY day;""",
         ordered=True,
         traps=["SELECT day, amount, SUM(amount) OVER (ORDER BY day) FROM sales ORDER BY day",
                "SELECT day, SUM(amount), SUM(amount) FROM sales GROUP BY day ORDER BY day"],
         hints=['First aggregate to one row per day with GROUP BY.',
                'A window function can wrap an aggregate: SUM(SUM(amount)) OVER (ORDER BY day).'],
         explain=('Window functions run after GROUP BY, so <code>SUM(SUM(amount)) OVER (ORDER BY day)</code> adds up the daily totals. '
                  'Without grouping first you get one row per sale, and tied days share the same running total.'),
         question='running-total-and-moving-average'),
    dict(slug='month-over-month-growth', title='Month-over-month growth', level='Intermediate', topic='Window functions',
         prompt='From <code>monthly_revenue</code>, return each month, its revenue and the growth versus the previous month as a '
                'percentage rounded to 1 decimal place (NULL for the first month). Order by month. Columns: <code>month</code>, '
                '<code>revenue</code>, <code>growth_pct</code>.',
         setup="""CREATE TABLE monthly_revenue (month TEXT, revenue INTEGER);
INSERT INTO monthly_revenue VALUES ('2026-01', 2000), ('2026-02', 2500), ('2026-03', 2250), ('2026-04', 3000);""",
         solution="""SELECT month, revenue,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
             / LAG(revenue) OVER (ORDER BY month), 1) AS growth_pct
FROM monthly_revenue
ORDER BY month;""",
         ordered=True,
         traps=["SELECT month, revenue, ROUND(100 * (revenue - LAG(revenue) OVER (ORDER BY month)) / LAG(revenue) OVER (ORDER BY month), 1) FROM monthly_revenue ORDER BY month"],
         hints=['LAG(revenue) OVER (ORDER BY month) gives the previous month\'s revenue.',
                'Integer division truncates in SQLite: multiply by 100.0, not 100.'],
         explain=('LAG reads the previous row in window order. The classic bug is integer division: '
                  '<code>100 * 750 / 2250</code> is 33 in SQLite, PostgreSQL and SQL Server, not 33.3. Multiply by 100.0 to force decimal arithmetic.'),
         question='month-over-month-growth'),
    dict(slug='keep-latest-row-per-key', title='Keep the latest row per customer', level='Intermediate', topic='Deduplication',
         prompt='<code>customer_updates</code> has several versions of some customers. Return only the latest version of each '
                '<code>customer_id</code> (largest <code>updated_at</code>). Columns: <code>customer_id</code>, <code>email</code>, '
                '<code>updated_at</code>.',
         setup="""CREATE TABLE customer_updates (customer_id INTEGER, email TEXT, updated_at TEXT);
INSERT INTO customer_updates VALUES
  (1, 'asha@old.com', '2026-01-05'), (1, 'asha@new.com', '2026-02-10'),
  (2, 'ben@mail.com', '2026-01-20'),
  (3, 'chen@a.com', '2026-01-02'), (3, 'chen@b.com', '2026-03-01'), (3, 'chen@c.com', '2026-02-14');""",
         solution="""SELECT customer_id, email, updated_at
FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY updated_at DESC) AS rn
  FROM customer_updates
)
WHERE rn = 1;""",
         traps=["SELECT customer_id, MIN(email), MAX(updated_at) FROM customer_updates GROUP BY customer_id",
                "SELECT customer_id, email, updated_at FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY updated_at) rn FROM customer_updates) WHERE rn = 1"],
         hints=['Number the versions of each customer, newest first.',
                'ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY updated_at DESC), then keep rn = 1.'],
         explain=('<code>MAX(updated_at)</code> with <code>MAX(email)</code> mixes values from different rows. Ranking whole rows with '
                  'ROW_NUMBER keeps each row\'s columns together. Here ties on updated_at cannot happen; in real data add a tie-breaker.'),
         question='remove-duplicates-keep-latest'),
    dict(slug='login-streaks', title='Users with a 3-day login streak', level='Advanced', topic='Gaps and islands',
         prompt='<code>logins</code> has one row per user per day they logged in (some days repeat). Return the '
                '<code>user_id</code> of every user who logged in on at least 3 consecutive days.',
         setup="""CREATE TABLE logins (user_id INTEGER, day TEXT);
INSERT INTO logins VALUES
  (1, '2026-05-01'), (1, '2026-05-02'), (1, '2026-05-04'), (1, '2026-05-05'),
  (2, '2026-05-01'), (2, '2026-05-02'), (2, '2026-05-02'), (2, '2026-05-03'),
  (3, '2026-05-10'), (3, '2026-05-11'), (3, '2026-05-12'), (3, '2026-05-13'),
  (4, '2026-05-01'), (4, '2026-05-03'), (4, '2026-05-05');""",
         solution="""WITH d AS (SELECT DISTINCT user_id, day FROM logins),
g AS (
  SELECT user_id, day,
         julianday(day) - ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY day) AS grp
  FROM d
)
SELECT DISTINCT user_id
FROM g
GROUP BY user_id, grp
HAVING COUNT(*) >= 3;""",
         traps=["""SELECT DISTINCT user_id FROM (SELECT user_id, julianday(day) - ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY day) grp FROM logins) GROUP BY user_id, grp HAVING COUNT(*) >= 3""",
                "SELECT user_id FROM logins GROUP BY user_id HAVING COUNT(DISTINCT day) >= 3"],
         hints=['Remove duplicate (user, day) rows first, or the repeated day breaks the pattern.',
                'Day minus ROW_NUMBER() is constant across a run of consecutive days: group by it and count.'],
         explain=('Subtracting a row number from consecutive dates gives the same value for every day in a run, so each streak becomes '
                  'one group. Deduplicate first: user 2\'s repeated 2 May shifts the row numbers and splits a real 3-day streak. '
                  'Counting distinct days is not enough either: user 1 and user 4 have 3+ days but no 3 in a row.'),
         question='gaps-and-islands-consecutive-days'),
    dict(slug='join-fan-out', title='Order and payment totals without double counting', level='Advanced', topic='Joins',
         prompt='Each order can have several shipments and several payments. Return each customer\'s total order amount and '
                'total payment amount. Columns: <code>customer_id</code>, <code>order_total</code>, <code>paid_total</code>.',
         setup="""CREATE TABLE orders (order_id INTEGER, customer_id INTEGER, amount INTEGER);
CREATE TABLE shipments (order_id INTEGER, box INTEGER);
CREATE TABLE payments (order_id INTEGER, paid INTEGER);
INSERT INTO orders VALUES (1, 100, 400), (2, 100, 100), (3, 200, 250);
INSERT INTO shipments VALUES (1, 1), (1, 2), (2, 1), (3, 1), (3, 2), (3, 3);
INSERT INTO payments VALUES (1, 200), (1, 200), (2, 100), (3, 250);""",
         solution="""WITH paid AS (
  SELECT order_id, SUM(paid) AS paid FROM payments GROUP BY order_id
)
SELECT o.customer_id,
       SUM(o.amount) AS order_total,
       SUM(COALESCE(p.paid, 0)) AS paid_total
FROM orders o
LEFT JOIN paid p ON p.order_id = o.order_id
GROUP BY o.customer_id;""",
         traps=["SELECT o.customer_id, SUM(o.amount), SUM(p.paid) FROM orders o JOIN shipments s ON s.order_id = o.order_id JOIN payments p ON p.order_id = o.order_id GROUP BY o.customer_id",
                "SELECT o.customer_id, SUM(o.amount), SUM(p.paid) FROM orders o JOIN payments p ON p.order_id = o.order_id GROUP BY o.customer_id"],
         hints=['Do you need the shipments table at all? Every extra one-to-many join multiplies the rows.',
                'Aggregate payments to one row per order first, then join that to orders.'],
         explain=('Joining two one-to-many tables multiplies rows: order 1 has 2 payments, so joining payments alone already counts '
                  'its 400 twice. Pre-aggregate each child table to the parent\'s grain before joining, and drop joins you do not need.'),
         question='join-fan-out-double-counting'),
]
