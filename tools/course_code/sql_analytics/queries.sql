-- Analytical SQL lab. Standard SQL that runs on SQLite 3.28+, PostgreSQL and most warehouses.
-- Each query starts with a "-- name:" line; run_queries.py runs them in order.

-- name: running_balance
-- A running balance per account. ROWS + a unique tie-breaker (txn_id) gives one value per row.
SELECT account_id, txn_date, txn_id, amount,
       SUM(amount) OVER (PARTITION BY account_id
                         ORDER BY txn_date, txn_id
                         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS balance
FROM txn
WHERE account_id = 'A100'
ORDER BY txn_date, txn_id;

-- name: rows_vs_range
-- The default frame with ORDER BY is RANGE ... CURRENT ROW, which includes every peer (same txn_date).
-- Rows 2 and 3 share a date, so the default frame gives both the same "running" total.
SELECT txn_id, txn_date, amount,
       SUM(amount) OVER (ORDER BY txn_date) AS default_frame,
       SUM(amount) OVER (ORDER BY txn_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS rows_frame
FROM txn
WHERE account_id = 'A100'
ORDER BY txn_date, txn_id;

-- name: ranking_ties
-- Largest debits per customer. ROW_NUMBER breaks ties arbitrarily unless told how; RANK leaves gaps; DENSE_RANK does not.
SELECT a.customer, t.txn_id, t.amount,
       ROW_NUMBER() OVER w AS row_num,
       RANK()       OVER w AS rnk,
       DENSE_RANK() OVER w AS dense_rnk
FROM txn t JOIN account a USING (account_id)
WHERE t.amount < 0 AND a.customer IN ('Chen', 'Asha')
WINDOW w AS (PARTITION BY a.customer ORDER BY t.amount)
ORDER BY a.customer, row_num;

-- name: top_n_per_group
-- The largest credit per account: rank inside a CTE, filter outside (a window cannot appear in WHERE).
WITH ranked AS (
    SELECT account_id, txn_id, txn_date, amount,
           ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY amount DESC, txn_id) AS rn
    FROM txn
    WHERE amount > 0
)
SELECT account_id, txn_id, txn_date, amount
FROM ranked
WHERE rn = 1
ORDER BY account_id;

-- name: dormancy_gaps
-- LAG compares each row with the previous one in the same account: flag gaps of more than 30 days.
WITH g AS (
    SELECT account_id, txn_date, day_no,
           day_no - LAG(day_no) OVER (PARTITION BY account_id ORDER BY day_no, txn_id) AS days_since_prev
    FROM txn
)
SELECT account_id, txn_date, days_since_prev
FROM g
WHERE days_since_prev > 30
ORDER BY account_id, txn_date;

-- name: moving_7_day
-- A 7-day moving sum of debits per account. RANGE with an offset works on the value of day_no,
-- so missing days are handled correctly; ROWS 6 PRECEDING would count rows, not days.
SELECT account_id, txn_date, amount,
       SUM(amount) OVER (PARTITION BY account_id ORDER BY day_no
                         RANGE BETWEEN 6 PRECEDING AND CURRENT ROW) AS debits_7d
FROM txn
WHERE amount < 0 AND account_id = 'A100'
ORDER BY txn_date, txn_id;

-- name: overdraft_islands
-- Gaps and islands: consecutive transactions that left account A200 overdrawn form one episode.
-- Step 1 balance; step 2 flag; step 3 group number = row number minus row number within the flag.
WITH bal AS (
    SELECT account_id, txn_id, txn_date,
           SUM(amount) OVER (PARTITION BY account_id ORDER BY txn_date, txn_id
                             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS balance
    FROM txn
), flagged AS (
    SELECT *, CASE WHEN balance < 0 THEN 1 ELSE 0 END AS overdrawn,
           ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY txn_date, txn_id) AS rn
    FROM bal
), grouped AS (
    SELECT *, rn - ROW_NUMBER() OVER (PARTITION BY account_id, overdrawn ORDER BY txn_date, txn_id) AS grp
    FROM flagged
)
SELECT account_id, MIN(txn_date) AS episode_start, MAX(txn_date) AS last_overdrawn_txn,
       COUNT(*) AS txns, MIN(balance) AS lowest_balance
FROM grouped
WHERE overdrawn = 1
GROUP BY account_id, grp
ORDER BY account_id, episode_start;

-- name: branch_rollup
-- A recursive CTE walks the hierarchy down from each top-level region, then net flows roll up to it.
-- depth is a safety limit: a cycle in parent_id would otherwise recurse until the engine stops it.
WITH RECURSIVE tree (root_id, branch_id, depth) AS (
    SELECT branch_id, branch_id, 0 FROM branch WHERE parent_id IS NULL
    UNION ALL
    SELECT t.root_id, b.branch_id, t.depth + 1
    FROM branch b JOIN tree t ON b.parent_id = t.branch_id
    WHERE t.depth < 10
)
SELECT r.name AS region, COUNT(DISTINCT a.account_id) AS accounts, SUM(x.amount) AS net_flow
FROM tree
JOIN branch r ON r.branch_id = tree.root_id
JOIN account a ON a.branch_id = tree.branch_id
JOIN txn x ON x.account_id = a.account_id
GROUP BY r.name
ORDER BY r.name;

-- name: monthly_share
-- A window over an aggregate: monthly net flow per account, the quarter's total and the change on the previous month.
WITH monthly AS (
    SELECT account_id, substr(txn_date, 1, 7) AS month, SUM(amount) AS net
    FROM txn
    GROUP BY account_id, substr(txn_date, 1, 7)
)
SELECT account_id, month, net,
       SUM(net) OVER (PARTITION BY account_id) AS quarter_net,
       net - LAG(net, 1, 0) OVER (PARTITION BY account_id ORDER BY month) AS change_vs_prev_month
FROM monthly
WHERE account_id IN ('A100', 'A300')
ORDER BY account_id, month;
