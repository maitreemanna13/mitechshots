"""SQL quiz (Practice). Output questions carry `check`: verify_quiz.py runs the SQL and asserts the
real result equals the option marked correct, so the answer key cannot drift from what engines do."""

QUIZ = dict(
    slug='sql-fundamentals',
    title='SQL fundamentals quiz',
    intro=('12 questions on the traps interviewers love: NULLs, joins, window functions and query plans. '
           'Choose an answer for each, then check your score. Every "what does this return" answer was verified '
           'by running the query.'),
    questions=[
        dict(q='Salaries are 100, 90, 90 and 80. What does <code>DENSE_RANK() OVER (ORDER BY salary DESC)</code> return for 80?',
             options=['2', '3', '4', 'NULL'], answer=1,
             explain='DENSE_RANK leaves no gaps after ties: 100 is 1, both 90s are 2, so 80 is 3. RANK would return 4.',
             check=dict(setup="CREATE TABLE t (salary INT); INSERT INTO t VALUES (100), (90), (90), (80);",
                        sql="SELECT r FROM (SELECT salary, DENSE_RANK() OVER (ORDER BY salary DESC) AS r FROM t) WHERE salary = 80")),
        dict(q='Column <code>x</code> holds 1, NULL and 3. What does <code>SELECT COUNT(x) FROM t</code> return?',
             options=['3', '2', 'NULL', '4'], answer=1,
             explain='COUNT(column) counts non-NULL values only. COUNT(*) counts rows, so it would return 3.',
             check=dict(setup="CREATE TABLE t (x INT); INSERT INTO t VALUES (1), (NULL), (3);",
                        sql="SELECT COUNT(x) FROM t")),
        dict(q='Table A has 3 rows with key 1. Table B has 2 rows with key 1. How many rows does <code>A INNER JOIN B ON A.key = B.key</code> return?',
             options=['2', '3', '5', '6'], answer=3,
             explain='A join returns every matching pair: 3 × 2 = 6. This is the fan-out that inflates sums after joins.',
             check=dict(setup="CREATE TABLE a (k INT); CREATE TABLE b (k INT); INSERT INTO a VALUES (1), (1), (1); INSERT INTO b VALUES (1), (1);",
                        sql="SELECT COUNT(*) FROM a JOIN b ON a.k = b.k")),
        dict(q=('<code>customers</code> has ids 1, 2, 3. <code>orders.customer_id</code> holds 1 and NULL. How many rows does '
                '<code>SELECT * FROM customers WHERE id NOT IN (SELECT customer_id FROM orders)</code> return?'),
             options=['0', '1', '2', '3'], answer=0,
             explain=('The NULL makes every NOT IN check UNKNOWN (id &lt;&gt; NULL is UNKNOWN), so no row passes. '
                      'NOT EXISTS would correctly return customers 2 and 3.'),
             check=dict(setup="CREATE TABLE customers (id INT); CREATE TABLE orders (customer_id INT); INSERT INTO customers VALUES (1), (2), (3); INSERT INTO orders VALUES (1), (NULL);",
                        sql="SELECT COUNT(*) FROM customers WHERE id NOT IN (SELECT customer_id FROM orders)")),
        dict(q='Why can\'t you write <code>WHERE ROW_NUMBER() OVER (...) = 1</code>?',
             options=['ROW_NUMBER needs a PARTITION BY first',
                      'WHERE is evaluated before window functions are computed',
                      'Window functions only work inside GROUP BY queries',
                      'It works, but it is slow'], answer=1,
             explain=('Logical order: FROM, WHERE, GROUP BY, HAVING, window functions, SELECT, ORDER BY. Compute the '
                      'row number in a CTE and filter outside it, or use QUALIFY where supported.')),
        dict(q='<code>order_date</code> has an index. Which filter for the year 2026 can use it for a range seek?',
             options=["WHERE YEAR(order_date) = 2026",
                      "WHERE CAST(order_date AS VARCHAR) LIKE '2026%'",
                      "WHERE order_date >= '2026-01-01' AND order_date < '2027-01-01'",
                      "WHERE EXTRACT(YEAR FROM order_date) = 2026"], answer=2,
             explain=('Only the half-open range leaves the column untouched (a sargable predicate). Wrapping the column in '
                      'a function forces the engine to evaluate every row.')),
        dict(q='<code>OVER (ORDER BY day)</code> has no frame clause. Which frame does the window use?',
             options=['ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING',
                      'RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW',
                      'ROWS BETWEEN 1 PRECEDING AND CURRENT ROW',
                      'The whole partition, because no frame was given'], answer=1,
             explain=('With an ORDER BY, the default is RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW. That is why '
                      'LAST_VALUE returns the current row and why tied dates share a running total.')),
        dict(q='How many rows does <code>SELECT COUNT(*) FROM t WHERE NULL = NULL</code> count, if <code>t</code> has 5 rows?',
             options=['5', '1', '0', 'It raises an error'], answer=2,
             explain='NULL = NULL is UNKNOWN, not TRUE, and WHERE keeps only TRUE rows. Use IS NULL to test for NULL.',
             check=dict(setup="CREATE TABLE t (x INT); INSERT INTO t VALUES (1), (2), (3), (4), (5);",
                        sql="SELECT COUNT(*) FROM t WHERE NULL = NULL")),
        dict(q='In PostgreSQL, SQL Server or SQLite, what does <code>SELECT 1 / 2</code> return?',
             options=['0.5', '0', '1', 'NULL'], answer=1,
             explain=('Both operands are integers, so these engines do integer division and truncate to 0. Write '
                      '1.0 / 2 or cast first. (DuckDB and MySQL return 0.5, which is why this trips people up.)'),
             check=dict(engine='sqlite', setup='', sql='SELECT 1 / 2')),
        dict(q='How many rows does <code>SELECT 1 UNION SELECT 1 UNION ALL SELECT 1</code> return?',
             options=['1', '2', '3', 'It depends on the engine'], answer=1,
             explain=('Set operators run left to right: 1 UNION 1 removes the duplicate (1 row), then UNION ALL appends '
                      'another 1 without deduplicating, giving 2 rows.'),
             check=dict(setup='', sql='SELECT COUNT(*) FROM (SELECT 1 AS x UNION SELECT 1 UNION ALL SELECT 1) s')),
        dict(q=('3 customers; only customer 1 has an order, with status \'paid\'. How many rows does '
                '<code>customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.status = \'paid\'</code> return?'),
             options=['3', '2', '1', '0'], answer=2,
             explain=('For customers without orders, o.status is NULL, so the WHERE filter removes them and the LEFT JOIN '
                      'behaves like an INNER JOIN. Put the condition in the ON clause to keep all customers.'),
             check=dict(setup=("CREATE TABLE customers (id INT); CREATE TABLE orders (customer_id INT, status VARCHAR); "
                               "INSERT INTO customers VALUES (1), (2), (3); INSERT INTO orders VALUES (1, 'paid');"),
                        sql="SELECT COUNT(*) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.status = 'paid'")),
        dict(q='Table <code>t</code> is empty. What does <code>SELECT SUM(x) FROM t</code> return?',
             options=['0', 'No rows', 'One row containing NULL', 'An error'], answer=2,
             explain=('An aggregate without GROUP BY always returns one row; SUM over no values is NULL. Wrap it in '
                      'COALESCE(SUM(x), 0) when a report needs 0. With GROUP BY on an empty table you would get no rows.'),
             check=dict(setup="CREATE TABLE t (x INT);", sql="SELECT SUM(x) FROM t", expect_rows=1)),
    ],
)
