# Databricks notebook source
# MAGIC %md
# MAGIC # Auto Loader schema evolution and rescued data
# MAGIC
# MAGIC See how Auto Loader handles a new column (addNewColumns) and a type mismatch (rescued data).
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Write the new batch with the cell below.
# MAGIC - Run the Auto Loader cell from the previous lab. The first run fails with an UnknownFieldException: this is the expected stop to record the new schema.
# MAGIC - Run it again: it succeeds and the table has a `merchant` column.
# MAGIC - Query `_rescued_data` for the bad amount.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Batch with a new column and a bad value

# COMMAND ----------

import json
rows = [{"tx_id": 9000 + i, "account_id": 3, "amount": 50.0 + i, "channel": "card", "merchant": "Grocer"} for i in range(5)]
rows.append({"tx_id": 9100, "account_id": 4, "amount": "N/A", "channel": "card", "merchant": "Cafe"})
dbutils.fs.put("/Volumes/workspace/bank_lab/landing/tx_json/batch-new-col.json", "\n".join(json.dumps(r) for r in rows), True)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Inspect the result

# COMMAND ----------

# MAGIC %sql
# MAGIC DESCRIBE TABLE bank_lab.tx_bronze;
# MAGIC SELECT tx_id, amount, _rescued_data FROM bank_lab.tx_bronze WHERE _rescued_data IS NOT NULL;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Keep or drop `bank_lab.tx_bronze` as in the previous lab.
