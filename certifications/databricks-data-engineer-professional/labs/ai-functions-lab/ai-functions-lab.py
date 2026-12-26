# Databricks notebook source
# MAGIC %md
# MAGIC # AI functions in a transformation
# MAGIC
# MAGIC Classify complaint texts, extract entities and handle per-row failures with ai_query, in SQL you could put in a pipeline.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create the complaints table.
# MAGIC - Classify and extract with the task-specific functions.
# MAGIC - Call ai_query with failOnError => false and inspect errors.

# COMMAND ----------

# MAGIC %md
# MAGIC ### AI enrichment

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.complaints AS SELECT * FROM VALUES
# MAGIC  (1, 'I was charged a 500 rupee fee twice for the same transfer on 3 December.'),
# MAGIC  (2, 'Someone used my card in another city; I never made these purchases.'),
# MAGIC  (3, 'The branch in Leeds kept me waiting for an hour.'),
# MAGIC  (4, 'Monthly account fee increased without notice.'),
# MAGIC  (5, 'Unknown merchant took 49.99 USD from my card.'),
# MAGIC  (6, 'App login keeps failing after the update.') AS t(id, text);
# MAGIC
# MAGIC SELECT id, ai_classify(text, ARRAY('fees', 'fraud', 'service', 'technical')) AS category,
# MAGIC        ai_extract(text, ARRAY('amount', 'location')) AS entities
# MAGIC FROM bank_lab.complaints;
# MAGIC
# MAGIC SELECT id, ai_query('<chat-endpoint>', concat('Answer yes or no: does this complaint need urgent action? ', text),
# MAGIC                     failOnError => false) AS r
# MAGIC FROM bank_lab.complaints;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.complaints;`
