# Databricks notebook source
# MAGIC %md
# MAGIC # Kafka to a bronze Delta table
# MAGIC
# MAGIC Read a Kafka topic with Structured Streaming, keep the raw payload plus Kafka metadata in bronze, and parse JSON in silver.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Store the Kafka username and password in a secret scope `kafka_lab` (Databricks CLI: `databricks secrets put-secret kafka_lab user`).
# MAGIC - Run the bronze stream with availableNow, keeping key, value, topic, partition, offset and timestamp.
# MAGIC - Parse value with from_json into a silver table.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Bronze from Kafka

# COMMAND ----------

from pyspark.sql.functions import col
user = dbutils.secrets.get("kafka_lab", "user")
pw = dbutils.secrets.get("kafka_lab", "password")
jaas = f'kafkashaded.org.apache.kafka.common.security.plain.PlainLoginModule required username="{user}" password="{pw}";'
raw = (spark.readStream.format("kafka")
       .option("kafka.bootstrap.servers", "<broker-1>:9096,<broker-2>:9096")
       .option("subscribe", "card-auth")
       .option("startingOffsets", "earliest")
       .option("kafka.security.protocol", "SASL_SSL")
       .option("kafka.sasl.mechanism", "PLAIN")
       .option("kafka.sasl.jaas.config", jaas)
       .load())
(raw.select(col("key").cast("string"), col("value").cast("string").alias("value"), "topic", "partition", "offset", "timestamp")
    .writeStream.option("checkpointLocation", "/Volumes/workspace/bank_lab/landing/_chk/kafka_bronze")
    .trigger(availableNow=True).toTable("workspace.bank_lab.auth_bronze").awaitTermination())

# COMMAND ----------

# MAGIC %md
# MAGIC ### Silver parse

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.auth_silver AS
# MAGIC SELECT p.*, topic, partition, offset
# MAGIC FROM (SELECT from_json(value, 'auth_id STRING, card_id STRING, amount DECIMAL(12,2), merchant STRING, event_time TIMESTAMP') AS p, topic, partition, offset
# MAGIC       FROM bank_lab.auth_bronze);

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Drop auth_bronze and auth_silver, remove the checkpoint folder, and delete the secret scope if not needed.
