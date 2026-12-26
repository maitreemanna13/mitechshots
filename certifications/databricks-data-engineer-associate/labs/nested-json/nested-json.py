# Databricks notebook source
# MAGIC %md
# MAGIC # Load nested JSON and flatten it
# MAGIC
# MAGIC Load nested customer JSON, then flatten structs and explode an array of accounts into rows.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Write the JSON lines file with the Python cell.
# MAGIC - Load it with read_files (format json) into a bronze table.
# MAGIC - Select address fields with dot notation and explode the accounts array.
# MAGIC - Use explode_outer to keep the customer with no accounts.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Write nested JSON

# COMMAND ----------

import json
docs = [
  {"customer_id": 1, "name": "Asha", "address": {"city": "Pune", "country": "IN"}, "accounts": [{"account_id": 11, "type": "savings"}, {"account_id": 12, "type": "card"}]},
  {"customer_id": 2, "name": "Ben", "address": {"city": "Leeds", "country": "GB"}, "accounts": [{"account_id": 21, "type": "current"}]},
  {"customer_id": 3, "name": "Chen", "address": {"city": "Austin", "country": "US"}, "accounts": []},
  {"customer_id": 4, "name": "Dara", "address": {"city": "Pune", "country": "IN"}, "accounts": [{"account_id": 41, "type": "loan"}]},
  {"customer_id": 5, "name": "Eli", "address": {"city": "Leeds", "country": "GB"}, "accounts": [{"account_id": 51, "type": "savings"}]}]
dbutils.fs.put("/Volumes/workspace/bank_lab/landing/customers_json/c.json", "\n".join(json.dumps(d) for d in docs), True)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Bronze and flattened silver

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.customers_json AS
# MAGIC SELECT * FROM read_files('/Volumes/workspace/bank_lab/landing/customers_json/', format => 'json');
# MAGIC
# MAGIC CREATE OR REPLACE TABLE bank_lab.customer_accounts AS
# MAGIC SELECT customer_id, name, address.city AS city, address.country AS country, a.account_id, a.type AS account_type
# MAGIC FROM bank_lab.customers_json
# MAGIC LATERAL VIEW OUTER explode(accounts) t AS a;
# MAGIC SELECT * FROM bank_lab.customer_accounts ORDER BY customer_id;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.customers_json;` (keep customer_accounts if you like).
