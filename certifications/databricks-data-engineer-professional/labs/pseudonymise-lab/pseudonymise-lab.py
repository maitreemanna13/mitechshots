# Databricks notebook source
# MAGIC %md
# MAGIC # Column masking and pseudonymisation
# MAGIC
# MAGIC Build an analyst-safe customer table: salted hash for joins, generalised age band, suppressed address, and a mask that reveals the phone only to a group.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the raw table.
# MAGIC - Create the analyst table with the salted hash, age band and no address.
# MAGIC - Add a mask to the phone column.
# MAGIC - Check that the same email gives the same pseudonym across runs.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Pseudonymised table

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.customers_raw AS SELECT * FROM VALUES
# MAGIC  (1, 'asha@example.com', '+91-90000-00001', 34, '12 MG Road, Pune'),
# MAGIC  (2, 'ben@example.com', '+44-7000-000002', 51, '4 Park Row, Leeds'),
# MAGIC  (3, 'chen@example.com', '+1-512-000-0003', 27, '9 Oak St, Austin'),
# MAGIC  (4, 'dara@example.com', '+91-90000-00004', 45, '2 FC Road, Pune'),
# MAGIC  (5, 'eli@example.com', '+44-7000-000005', 62, '7 Kirk Ln, Leeds') AS t(customer_id, email, phone, age, address);
# MAGIC
# MAGIC CREATE OR REPLACE TABLE bank_lab.customers_analyst AS
# MAGIC SELECT sha2(concat(secret('pii', 'salt'), lower(trim(email))), 256) AS customer_key,
# MAGIC        concat(CAST(floor(age / 10) * 10 AS INT), '-', CAST(floor(age / 10) * 10 + 9 AS INT)) AS age_band,
# MAGIC        phone
# MAGIC FROM bank_lab.customers_raw;
# MAGIC
# MAGIC CREATE OR REPLACE FUNCTION bank_lab.mask_phone(p STRING) RETURN
# MAGIC   CASE WHEN is_account_group_member('pii_readers') THEN p ELSE concat(left(p, 3), '-*****-', right(p, 2)) END;
# MAGIC ALTER TABLE bank_lab.customers_analyst ALTER COLUMN phone SET MASK bank_lab.mask_phone;
# MAGIC SELECT * FROM bank_lab.customers_analyst;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Drop the mask, both tables and the function; delete the secret scope if not needed.
