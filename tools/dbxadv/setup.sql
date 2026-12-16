-- Sample banking data used by the examples. On Databricks, create these in a schema such as bank.core
-- (USE CATALOG bank; USE SCHEMA core;). Each CREATE builds a Delta table.
CREATE OR REPLACE TABLE customers (cust_id STRING, name STRING, city STRING, segment STRING, email STRING) USING DELTA;
INSERT INTO customers VALUES
  ('C1', 'Asha Rao', 'Pune', 'RETAIL', 'asha@example.com'),
  ('C2', 'Ravi Kumar', 'Delhi', 'PREMIUM', 'ravi@example.com'),
  ('C3', 'Meera Iyer', 'Chennai', 'RETAIL', NULL),
  ('C4', 'John Mathew', 'Mumbai', 'SME', 'john@example.com');
CREATE OR REPLACE TABLE accounts (acct_id STRING, cust_id STRING, acct_type STRING, opened DATE, balance DECIMAL(12,2), status STRING) USING DELTA;
INSERT INTO accounts VALUES
  ('A100', 'C1', 'SAVINGS', DATE'2024-01-15', 52000.00, 'ACTIVE'),
  ('A101', 'C1', 'CURRENT', DATE'2025-06-01', 8000.00, 'ACTIVE'),
  ('A200', 'C2', 'SAVINGS', DATE'2023-03-20', 250000.00, 'ACTIVE'),
  ('A300', 'C3', 'SAVINGS', DATE'2026-02-11', 1200.00, 'DORMANT'),
  ('A400', 'C4', 'CURRENT', DATE'2022-09-05', 98000.00, 'ACTIVE');
CREATE OR REPLACE TABLE transactions (txn_id BIGINT, acct_id STRING, txn_ts TIMESTAMP, amount DECIMAL(12,2), channel STRING, merchant STRING, status STRING) USING DELTA;
INSERT INTO transactions VALUES
  (1, 'A100', TIMESTAMP'2026-12-01 09:15:00', -1200.00, 'UPI', 'Grocer', 'SUCCESS'),
  (2, 'A100', TIMESTAMP'2026-12-01 18:40:00', 45000.00, 'NEFT', 'Salary', 'SUCCESS'),
  (3, 'A101', TIMESTAMP'2026-12-02 11:05:00', -300.00, 'CARD', 'Cafe', 'SUCCESS'),
  (4, 'A200', TIMESTAMP'2026-12-02 12:00:00', -75000.00, 'RTGS', 'Property', 'SUCCESS'),
  (5, 'A200', TIMESTAMP'2026-12-03 08:30:00', -150.00, 'UPI', 'Metro', 'FAILED'),
  (6, 'A400', TIMESTAMP'2026-12-03 16:20:00', 12000.00, 'NEFT', 'Client', 'SUCCESS'),
  (7, 'A300', TIMESTAMP'2026-12-04 10:00:00', -50.00, 'UPI', 'Tea', 'SUCCESS');
