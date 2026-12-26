# Databricks notebook source
# MAGIC %md
# MAGIC # Checkpoint recovery after a failure
# MAGIC
# MAGIC Show that a restarted stream resumes from its checkpoint without duplicates, and what goes wrong if the checkpoint is lost.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Run a stream from auth_events into `auth_copy` with checkpoint A.
# MAGIC - Append a few rows and simulate a crash by raising an error inside foreachBatch on the first attempt.
# MAGIC - Fix and restart with checkpoint A; check for duplicates.
# MAGIC - In a scratch copy, delete the checkpoint and restart to see duplicates; then drop that copy.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Stream with a simulated crash

# COMMAND ----------

import os
state = {"crash": True}
def write(df, batch_id):
    df.write.mode("append").saveAsTable("workspace.bank_lab.auth_copy")
    if state["crash"]:
        state["crash"] = False
        raise RuntimeError(f"Simulated crash after writing batch {batch_id}")
def run(chk):
    (spark.readStream.table("workspace.bank_lab.auth_events").writeStream
        .foreachBatch(write).option("checkpointLocation", chk).trigger(availableNow=True).start().awaitTermination())
chk = "/Volumes/workspace/bank_lab/landing/_chk/auth_copy"
try:
    run(chk)
except Exception as e:
    print("first run failed:", str(e)[:80])
run(chk)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Count duplicates

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT count(*) AS rows, count(DISTINCT auth_id) AS distinct_ids FROM bank_lab.auth_copy;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.auth_copy;` and remove the auth_copy checkpoint folder.
