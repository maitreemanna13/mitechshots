# Databricks notebook source
# MAGIC %md
# MAGIC # Idempotent foreachBatch with txnVersion
# MAGIC
# MAGIC Fix the duplicates from the previous lab by making foreachBatch writes idempotent with txnAppId and txnVersion.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Run the same crash experiment, but write with the two options.
# MAGIC - Count rows and distinct ids.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Idempotent write

# COMMAND ----------

state = {"crash": True}
def write(df, batch_id):
    (df.write.mode("append")
       .option("txnAppId", "auth_copy_idem")
       .option("txnVersion", batch_id)
       .saveAsTable("workspace.bank_lab.auth_copy_idem"))
    if state["crash"]:
        state["crash"] = False
        raise RuntimeError("Simulated crash")
chk = "/Volumes/workspace/bank_lab/landing/_chk/auth_copy_idem"
for attempt in range(2):
    try:
        (spark.readStream.table("workspace.bank_lab.auth_events").writeStream.foreachBatch(write)
            .option("checkpointLocation", chk).trigger(availableNow=True).start().awaitTermination())
    except Exception as e:
        print("attempt", attempt, "failed")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Check

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT count(*) AS rows, count(DISTINCT auth_id) AS distinct_ids FROM bank_lab.auth_copy_idem;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Drop auth_copy_idem and its checkpoint folder.
