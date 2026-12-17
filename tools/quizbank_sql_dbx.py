"""More SQL questions and general Databricks questions for the Quiz centre. Original questions.

SQL questions with a `check` are run by verify_quizbank.py in SQLite: str() of the first column of the first row must equal
the option marked correct. They avoid engine-specific behaviour unless the question names the engine.
"""
from quizbank import Q

S = 'SQL Interview Questions Reference.html'
D = 'Databricks Advanced Reference.html'
DL = 'Delta Lake Reference.html'
SD = 'Spark Databricks Reference.html'


def sq(id, topic, level, q, options, answer, explain, setup, sql, anchor, shown=None):
    """A SQL interpretation question whose answer is checked by running `sql` after `setup`."""
    return Q(id, topic, level, 'sql', q, options, answer, explain, code=shown or (setup + '\n\n' + sql), art=(S, anchor),
             check=dict(setup=setup, sql=sql))


SQL = [
    sq('sql-101', 'Joins', 'Beginner', 'How many rows does the query return?', ['3', '2', '1', '4'], 0,
       'A LEFT JOIN keeps every row of the left table: customers 1, 2 and 3. Customer 1 has one order, so no row is duplicated.',
       "CREATE TABLE c (id INT);\nCREATE TABLE o (cid INT);\nINSERT INTO c VALUES (1), (2), (3);\nINSERT INTO o VALUES (1);",
       "SELECT COUNT(*) FROM c LEFT JOIN o ON o.cid = c.id;", 'joins'),
    sq('sql-102', 'Joins', 'Intermediate', 'The filter moved into WHERE. How many rows does it return now?', ['1', '3', '0', '2'], 0,
       'The WHERE runs after the join and removes rows where o.status is NULL, which turns the LEFT JOIN into an inner join. '
       'Put the condition in the ON clause to keep all customers.',
       "CREATE TABLE c (id INT);\nCREATE TABLE o (cid INT, status TEXT);\nINSERT INTO c VALUES (1), (2), (3);\nINSERT INTO o VALUES (1, 'paid');",
       "SELECT COUNT(*) FROM c LEFT JOIN o ON o.cid = c.id\nWHERE o.status = 'paid';", 'joins'),
    sq('sql-103', 'NULLs', 'Beginner', 'What does the query return?', ['5', 'NULL', '0', '15'], 0,
       'COALESCE returns its first non-NULL argument.',
       "", "SELECT COALESCE(NULL, NULL, 5, 15);", 'nulls', shown="SELECT COALESCE(NULL, NULL, 5, 15);"),
    sq('sql-104', 'NULLs', 'Intermediate', 'Column x holds 10, NULL and 20. What does the query return?', ['15', '10', 'NULL', '30'], 0,
       'AVG ignores NULLs: (10 + 20) / 2. If NULL should count as 0, use AVG(COALESCE(x, 0)), which returns 10.',
       "CREATE TABLE t (x REAL);\nINSERT INTO t VALUES (10), (NULL), (20);", "SELECT CAST(AVG(x) AS INT) FROM t;", 'nulls'),
    sq('sql-105', 'Aggregation', 'Intermediate', 'How many rows does the query return?', ['2', '3', '1', '4'], 0,
       'GROUP BY makes one row per department (Eng, Ops), and HAVING keeps groups whose COUNT(*) is at least 1, which is all of them.',
       "CREATE TABLE e (dept TEXT, sal INT);\nINSERT INTO e VALUES ('Eng', 100), ('Eng', 90), ('Ops', 70);",
       "SELECT COUNT(*) FROM (\n  SELECT dept FROM e GROUP BY dept HAVING COUNT(*) >= 1\n);", 'aggregation'),
    sq('sql-106', 'Aggregation', 'Intermediate', 'What does the query return?', ['2', '3', '1', '0'], 0,
       'COUNT(DISTINCT col) counts distinct non-NULL values: a and b.',
       "CREATE TABLE t (c TEXT);\nINSERT INTO t VALUES ('a'), ('a'), (NULL), ('b');", "SELECT COUNT(DISTINCT c) FROM t;", 'aggregation'),
    sq('sql-107', 'Window functions', 'Intermediate', 'What does the query return for the row with day = 3?', ['60', '30', '50', '20'], 0,
       'A running total: with ORDER BY and no frame, the window runs from the first row to the current one: 10 + 20 + 30.',
       "CREATE TABLE s (day INT, amt INT);\nINSERT INTO s VALUES (1, 10), (2, 20), (3, 30);",
       "SELECT tot FROM (\n  SELECT day, SUM(amt) OVER (ORDER BY day) AS tot FROM s\n) WHERE day = 3;", 'windows'),
    sq('sql-108', 'Window functions', 'Intermediate', 'What does LAG return for the first row?', ['NULL', '0', '10', 'An error'], 0,
       'There is no previous row, so LAG returns NULL unless you pass a default as the third argument: LAG(amt, 1, 0).',
       "CREATE TABLE s (day INT, amt INT);\nINSERT INTO s VALUES (1, 10), (2, 20);",
       "SELECT COALESCE(CAST(prev AS TEXT), 'NULL') FROM (\n  SELECT day, LAG(amt) OVER (ORDER BY day) AS prev FROM s\n) WHERE day = 1;", 'windows',
       shown="CREATE TABLE s (day INT, amt INT);\nINSERT INTO s VALUES (1, 10), (2, 20);\n\nSELECT day, LAG(amt) OVER (ORDER BY day) AS prev FROM s;"),
    sq('sql-109', 'Window functions', 'Advanced', 'You keep the top earner per department with ROW_NUMBER. Two people in Eng earn 100. How many Eng rows survive?',
       ['1', '2', '0', '3'], 0,
       'ROW_NUMBER is always unique, so exactly one Eng row gets 1, and which one is arbitrary unless you add a tie-breaker. '
       'Use RANK or DENSE_RANK to keep both.',
       "CREATE TABLE e (name TEXT, dept TEXT, sal INT);\nINSERT INTO e VALUES ('a', 'Eng', 100), ('b', 'Eng', 100), ('c', 'Eng', 90);",
       "SELECT COUNT(*) FROM (\n  SELECT *, ROW_NUMBER() OVER (PARTITION BY dept ORDER BY sal DESC) AS rn FROM e\n) WHERE rn = 1;", 'windows'),
    sq('sql-110', 'Set operations', 'Beginner', 'How many rows does the query return?', ['2', '3', '4', '1'], 0,
       'UNION removes duplicates across both inputs: 1 and 2. UNION ALL would return all 4 rows.',
       "", "SELECT COUNT(*) FROM (\n  SELECT 1 UNION SELECT 2 UNION SELECT 1 UNION SELECT 2\n);", 'subqueries',
       shown="SELECT 1 UNION SELECT 2 UNION SELECT 1 UNION SELECT 2;"),
    sq('sql-111', 'Subqueries', 'Intermediate', 'How many customers does NOT EXISTS return?', ['2', '0', '1', '3'], 0,
       'NOT EXISTS checks for a matching row and is not affected by the NULL in orders, so customers 2 and 3 are returned. '
       'NOT IN with the same data returns 0 rows.',
       "CREATE TABLE c (id INT);\nCREATE TABLE o (cid INT);\nINSERT INTO c VALUES (1), (2), (3);\nINSERT INTO o VALUES (1), (NULL);",
       "SELECT COUNT(*) FROM c\nWHERE NOT EXISTS (SELECT 1 FROM o WHERE o.cid = c.id);", 'subqueries'),
    sq('sql-112', 'NULLs', 'Intermediate', 'How many rows does the query count?', ['1', '2', '3', '0'], 0,
       'x <> 1 is UNKNOWN for the NULL row, so only 3 passes. Write WHERE x <> 1 OR x IS NULL (or IS DISTINCT FROM) to include it.',
       "CREATE TABLE t (x INT);\nINSERT INTO t VALUES (1), (NULL), (3);", "SELECT COUNT(*) FROM t WHERE x <> 1;", 'nulls'),
    sq('sql-113', 'Ordering', 'Intermediate', 'In SQLite, where does the NULL appear with ORDER BY x ASC?', ['First', 'Last', 'It is removed', 'In the middle'], 0,
       'SQLite, MySQL and SQL Server sort NULLs first in ascending order; PostgreSQL and Oracle sort them last. '
       'Write NULLS FIRST or NULLS LAST when the order matters.',
       "CREATE TABLE t (x INT);\nINSERT INTO t VALUES (2), (NULL), (1);",
       "SELECT CASE WHEN x IS NULL THEN 'First' ELSE 'Not first' END FROM t ORDER BY x LIMIT 1;", 'ordering',
       shown="CREATE TABLE t (x INT);\nINSERT INTO t VALUES (2), (NULL), (1);\n\nSELECT x FROM t ORDER BY x;"),
    sq('sql-114', 'Aggregation', 'Advanced', 'Two orders of 50 each, and each order has 3 line items. What does SUM(o.amount) return after the join?',
       ['300', '100', '150', '50'], 0,
       'The join repeats each order once per line item, so each amount is summed 3 times: (50 + 50) × 3. '
       'Aggregate the line items first, or sum amounts from the orders table on its own.',
       "CREATE TABLE o (id INT, amount INT);\nCREATE TABLE li (oid INT);\nINSERT INTO o VALUES (1, 50), (2, 50);\n"
       "INSERT INTO li VALUES (1), (1), (1), (2), (2), (2);",
       "SELECT SUM(o.amount) FROM o JOIN li ON li.oid = o.id;", 'aggregation'),
    sq('sql-115', 'Hierarchies', 'Advanced', 'The recursive CTE walks a manager chain. How many rows does it count?', ['3', '2', '4', '1'], 0,
       'It starts at employee 3 and follows manager_id up: 3, 2, 1. The recursion stops when manager_id is NULL.',
       "CREATE TABLE emp (id INT, manager_id INT);\nINSERT INTO emp VALUES (1, NULL), (2, 1), (3, 2), (4, 1);",
       "WITH RECURSIVE up(id, manager_id) AS (\n  SELECT id, manager_id FROM emp WHERE id = 3\n  UNION ALL\n"
       "  SELECT e.id, e.manager_id FROM emp e JOIN up ON e.id = up.manager_id\n)\nSELECT COUNT(*) FROM up;", 'hierarchies'),
    Q('sql-116', 'Performance', 'Intermediate', 'single', 'A query filters WHERE LOWER(email) = \'a@b.com\' on a 50-million-row table with an index on email. Why is it slow?',
      ['The index cannot be used because the column is wrapped in a function', 'LOWER is not allowed in WHERE', 'Indexes never help equality filters',
       'The table needs a primary key'], 0,
      'Applying a function to the column hides it from a normal index. Store a normalised column, or create an expression index on LOWER(email) where supported.',
      art=(S, 'performance')),
    Q('sql-117', 'DML', 'Intermediate', 'single', 'What is the safest way to load changes into a target table where rows may be new or updated?',
      ['DELETE everything, then INSERT everything, without a transaction', 'MERGE on the business key (update when matched, insert when not matched)',
       'INSERT only', 'UPDATE only'], 1,
      'MERGE applies inserts and updates in one atomic statement, and rerunning it with the same input gives the same result.',
      art=(S, 'dml')),
    Q('sql-118', 'Performance', 'Advanced', 'multi', 'Which usually speed up a slow analytical query? Select all that apply.',
      ['Filtering early on partition or clustered columns', 'SELECT * on wide tables', 'Pre-aggregating before a large join',
       'Reading the execution plan to find the expensive step', 'Wrapping indexed columns in functions'], [0, 2, 3],
      'Read less data, join less data and check the plan. SELECT * and functions on filter columns usually make things worse.',
      art=(S, 'performance')),
]

DATABRICKS = [
    Q('dbx-101', 'Delta Lake', 'Beginner', 'single', 'What makes a Delta table support ACID transactions on cloud storage?',
      ['A transaction log (_delta_log) recording every commit', 'A lock file on every Parquet file', 'Storing data in a database', 'Using CSV files'], 0,
      'Readers use the log to see a consistent snapshot, and writers commit atomically by adding a new log entry.',
      art=(DL, 'what')),
    Q('dbx-102', 'Delta Lake', 'Intermediate', 'single',
      'You ran a bad UPDATE on a Delta table an hour ago. How do you get the previous data back?',
      ['It is gone', 'Query an earlier version with VERSION AS OF (or TIMESTAMP AS OF), or RESTORE the table to it', 'Run OPTIMIZE', 'Rerun the UPDATE'], 1,
      'Time travel works as long as the old files have not been removed by VACUUM (7 days retention by default).',
      art=(DL, 'time-travel')),
    Q('dbx-103', 'Delta Lake', 'Intermediate', 'tf',
      'True or false: VACUUM with the default retention removes data files no longer referenced by versions newer than 7 days.', None, 0,
      'True. After VACUUM you cannot time travel past the retention window. Shortening it below 7 days is risky for long-running readers.',
      art=(DL, 'optimize')),
    Q('dbx-104', 'Ingestion', 'Intermediate', 'single', 'What does Auto Loader (cloudFiles) give you over reading a folder with spark.read?',
      ['It reads only CSV', 'Incremental processing of new files, with state kept in a checkpoint, and schema inference and evolution',
       'Faster SQL queries', 'Free storage'], 1,
      'Auto Loader tracks which files it has processed, so each run only ingests new ones, and it can handle new columns.',
      art=(SD, 'autoloader')),
    Q('dbx-105', 'Unity Catalog', 'Beginner', 'single', 'What is the three-level namespace in Unity Catalog?',
      ['catalog.schema.table', 'workspace.cluster.table', 'database.folder.file', 'account.user.table'], 0,
      'Catalogs hold schemas, which hold tables, views, volumes, functions and models. Permissions are granted at any level and inherited.',
      art=(D, 'unity-catalog')),
    Q('dbx-106', 'Unity Catalog', 'Intermediate', 'multi', 'Which does Unity Catalog provide? Select all that apply.',
      ['Central access control across workspaces', 'Automatic lineage between tables and notebooks', 'Audit logs of data access',
       'A replacement for Spark', 'Row filters and column masks'], [0, 1, 2, 4],
      'Unity Catalog is the governance layer: permissions, lineage, auditing, discovery and fine-grained access. Spark is still the engine.',
      art=(D, 'unity-catalog')),
    Q('dbx-107', 'Performance', 'Intermediate', 'single', 'What is liquid clustering?',
      ['A way to cool the cluster', 'A layout method that clusters data by chosen keys incrementally, replacing fixed partitioning and Z-ORDER for many tables',
       'A type of cluster policy', 'A streaming trigger'], 1,
      'Clustering keys can be changed without rewriting the whole table, and new data is clustered as OPTIMIZE runs. It avoids over-partitioning.',
      art=(SD, 'liquid-clustering')),
    Q('dbx-108', 'Change data', 'Advanced', 'scenario',
      'Downstream jobs need only the rows that changed in a Delta table since their last run, including deletes. What do you enable?',
      ['Change data feed (delta.enableChangeDataFeed = true), then read changes with table_changes or readChangeFeed', 'A full table scan every run',
       'VACUUM', 'Photon'], 0,
      'The change data feed records inserts, updates (before and after images) and deletes per version, so consumers process only what changed.',
      art=(DL, 'cdf')),
    Q('dbx-109', 'Deployment', 'Intermediate', 'single', 'How do teams usually deploy Databricks jobs and pipelines between dev, test and prod?',
      ['Copying notebooks by hand', 'Databricks Asset Bundles in Git, deployed by CI/CD with per-environment targets', 'Emailing JSON files',
       'Editing production directly'], 1,
      'Bundles describe jobs, pipelines and their settings as code, so the same definition is deployed to each target with different parameters.',
      art=(SD, 'bundles')),
    Q('dbx-110', 'Lakeflow', 'Intermediate', 'single',
      'In Lakeflow Declarative Pipelines (formerly Delta Live Tables), what does an expectation with ON VIOLATION DROP ROW do?',
      ['Stops the pipeline', 'Drops rows that fail the rule and records how many were dropped in the pipeline metrics',
       'Deletes the table', 'Ignores the rule'], 1,
      'Expectations can warn (keep the row, count it as failed), drop the row, or fail the update. Passed, failed and dropped counts are '
      'written to the pipeline event log, in flow_progress events (details:flow_progress.data_quality), and shown in the pipeline UI. '
      'They can be missing: FAIL UPDATE records no metrics because the update stops, and there are none when a flow has no expectations, '
      'writes no new data in that run, is a sink, or is a view that nothing queried.',
      art=('databricks/lakeflow/', 'event-log', 'Lakeflow: the pipeline event log')),
]
