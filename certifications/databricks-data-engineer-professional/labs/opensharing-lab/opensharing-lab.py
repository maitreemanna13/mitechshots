# Databricks notebook source
# MAGIC %md
# MAGIC # Share a table with OpenSharing
# MAGIC
# MAGIC Create a share with a table (with history) and a recipient, grant access, and read the share as the recipient.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the table with CDF on, then the share and add the table WITH HISTORY.
# MAGIC - Create the recipient: D2D with the partner's sharing identifier, or open (token or OIDC) for an external client.
# MAGIC - Grant SELECT on the share to the recipient.
# MAGIC - As the recipient, create a catalog from the share and query it.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Provider side

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.fraud_indicators TBLPROPERTIES (delta.enableChangeDataFeed = true) AS
# MAGIC SELECT id AS indicator_id, concat('merchant-', id % 4) AS merchant, round(rand(51), 2) AS risk_score FROM range(10);
# MAGIC CREATE SHARE IF NOT EXISTS fraud_share COMMENT 'Synthetic fraud indicators for partners';
# MAGIC ALTER SHARE fraud_share ADD TABLE workspace.bank_lab.fraud_indicators WITH HISTORY;
# MAGIC CREATE RECIPIENT IF NOT EXISTS partner_bank USING ID '<cloud>:<region>:<partner-metastore-uuid>';
# MAGIC GRANT SELECT ON SHARE fraud_share TO RECIPIENT partner_bank;
# MAGIC SHOW ALL IN SHARE fraud_share;

# COMMAND ----------

# MAGIC %md
# MAGIC ### Recipient side (partner workspace)

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE CATALOG IF NOT EXISTS fraud_from_bank USING SHARE `<provider-name>`.fraud_share;
# MAGIC SELECT * FROM fraud_from_bank.bank_lab.fraud_indicators LIMIT 10;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `REVOKE SELECT ON SHARE fraud_share FROM RECIPIENT partner_bank; DROP RECIPIENT partner_bank; DROP SHARE fraud_share; DROP TABLE bank_lab.fraud_indicators;`
