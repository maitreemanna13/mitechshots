-- Joins lab. Standard SQL; runs on SQLite 3.39+ and PostgreSQL. Each query starts with "-- name:".

-- name: fanout_wrong
-- Joining two one-to-many tables to the same parent multiplies rows: Asha has 2 accounts x 3 loans = 6 rows,
-- so each balance is counted 3 times and each loan twice.
SELECT c.name, SUM(a.balance) AS total_balance, SUM(l.principal) AS total_loans
FROM customer c
LEFT JOIN account a ON a.customer_id = c.customer_id
LEFT JOIN loan l ON l.customer_id = c.customer_id
GROUP BY c.name
ORDER BY c.name;

-- name: fanout_fixed
-- Aggregate each child table to the parent's grain first, then join one row to one row.
WITH bal AS (SELECT customer_id, SUM(balance) AS total_balance FROM account GROUP BY customer_id),
     lns AS (SELECT customer_id, SUM(principal) AS total_loans FROM loan GROUP BY customer_id)
SELECT c.name, COALESCE(b.total_balance, 0) AS total_balance, COALESCE(l.total_loans, 0) AS total_loans
FROM customer c
LEFT JOIN bal b ON b.customer_id = c.customer_id
LEFT JOIN lns l ON l.customer_id = c.customer_id
ORDER BY c.name;

-- name: left_join_where_vs_on
-- A condition on the right table in WHERE removes the unmatched rows the LEFT JOIN kept.
SELECT 'in WHERE' AS placement, COUNT(DISTINCT c.customer_id) AS customers
FROM customer c LEFT JOIN kyc_check k ON k.customer_id = c.customer_id
WHERE k.result = 'pass'
UNION ALL
SELECT 'in ON', COUNT(DISTINCT c.customer_id)
FROM customer c LEFT JOIN kyc_check k ON k.customer_id = c.customer_id AND k.result = 'pass';

-- name: anti_join_not_exists
-- Customers with no account. NOT EXISTS is NULL-safe and states the intent.
SELECT c.customer_id, c.name
FROM customer c
WHERE NOT EXISTS (SELECT 1 FROM account a WHERE a.customer_id = c.customer_id)
ORDER BY c.customer_id;

-- name: anti_join_left_is_null
-- The same anti-join as an outer join: keep rows where the right side did not match.
SELECT c.customer_id, c.name
FROM customer c
LEFT JOIN account a ON a.customer_id = c.customer_id
WHERE a.account_id IS NULL
ORDER BY c.customer_id;

-- name: not_in_null_trap
-- "Customers who referred nobody". referred_by contains NULLs, so NOT IN is never true: zero rows.
SELECT 'not in' AS method, COUNT(*) AS customers FROM customer c
WHERE c.customer_id NOT IN (SELECT referred_by FROM customer)
UNION ALL
SELECT 'not exists', COUNT(*) FROM customer c
WHERE NOT EXISTS (SELECT 1 FROM customer r WHERE r.referred_by = c.customer_id);

-- name: semi_join
-- Customers with at least one loan. A plain JOIN repeats Asha three times; EXISTS returns each customer once.
SELECT 'join' AS method, COUNT(*) AS rows_returned FROM customer c JOIN loan l ON l.customer_id = c.customer_id
UNION ALL
SELECT 'exists', COUNT(*) FROM customer c WHERE EXISTS (SELECT 1 FROM loan l WHERE l.customer_id = c.customer_id);

-- name: latest_kyc_correlated
-- A correlated subquery runs (logically) once per outer row: the latest KYC result per customer.
SELECT c.name, k.checked_on, k.result
FROM customer c
JOIN kyc_check k ON k.customer_id = c.customer_id
WHERE k.checked_on = (SELECT MAX(k2.checked_on) FROM kyc_check k2 WHERE k2.customer_id = c.customer_id)
ORDER BY c.name;

-- name: as_of_join
-- Point-in-time join: each payment uses the FX rate valid on its date (the latest valid_from on or before it).
-- GBP has no rate row, so it is kept by the LEFT JOIN and converted at 1.
SELECT p.payment_id, p.paid_on, p.currency, p.amount, f.valid_from AS rate_from,
       ROUND(p.amount * COALESCE(f.rate_to_gbp, CASE WHEN p.currency = 'GBP' THEN 1 END), 2) AS amount_gbp
FROM payment p
LEFT JOIN fx_rate f
  ON f.currency = p.currency
 AND f.valid_from = (SELECT MAX(f2.valid_from) FROM fx_rate f2
                     WHERE f2.currency = p.currency AND f2.valid_from <= p.paid_on)
ORDER BY p.payment_id;

-- name: reconciliation_full_outer
-- Compare the warehouse with the core ledger. FULL OUTER JOIN keeps accounts missing from either side.
SELECT COALESCE(a.account_id, l.account_id) AS account_id, a.balance AS warehouse, l.balance AS ledger,
       CASE WHEN a.account_id IS NULL THEN 'missing in warehouse'
            WHEN l.account_id IS NULL THEN 'missing in ledger'
            WHEN a.balance <> l.balance THEN 'different'
            ELSE 'ok' END AS status
FROM account a
FULL OUTER JOIN ledger_total l ON l.account_id = a.account_id
ORDER BY 1;

-- name: self_join_referrals
-- A self-join reads the same table twice under two aliases: who referred whom.
SELECT r.name AS referrer, c.name AS referred
FROM customer c
JOIN customer r ON r.customer_id = c.referred_by
ORDER BY r.name, c.name;
