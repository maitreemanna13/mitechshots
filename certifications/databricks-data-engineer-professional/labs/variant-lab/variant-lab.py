# Databricks notebook source
# MAGIC %md
# MAGIC # Process semi-structured payloads with VARIANT
# MAGIC
# MAGIC Store changing payment-gateway JSON as VARIANT, extract typed fields, handle invalid JSON and explode a nested array.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Create a raw table of strings.
# MAGIC - Parse into VARIANT with try_parse_json; send invalid ones to a review table.
# MAGIC - Extract amount and card fields with casts; explode items.

# COMMAND ----------

# MAGIC %md
# MAGIC ### VARIANT end to end

# COMMAND ----------

# MAGIC %sql
# MAGIC CREATE OR REPLACE TABLE bank_lab.gateway_raw AS SELECT * FROM VALUES
# MAGIC  (1, '{"txn":"a1","amount":"120.50","card":{"last4":"0002","brand":"visa"},"items":[{"sku":"X1","qty":2}]}'),
# MAGIC  (2, '{"txn":"a2","amount":80,"card":{"last4":"0010","brand":"mc"},"risk":{"score":0.82}}'),
# MAGIC  (3, '{"txn":"a3","amount":15.0,"card":{"last4":"0028","brand":"visa"},"items":[{"sku":"Y9","qty":1},{"sku":"Z3","qty":5}]}'),
# MAGIC  (4, '{"txn":"a4","amount":"N/A","card":{"last4":"0036"}}'),
# MAGIC  (5, '{"txn":"a5", amount:}') AS t(id, body);
# MAGIC
# MAGIC CREATE OR REPLACE TABLE bank_lab.gateway_bronze AS SELECT id, try_parse_json(body) AS payload, body FROM bank_lab.gateway_raw;
# MAGIC SELECT id, body FROM bank_lab.gateway_bronze WHERE payload IS NULL;
# MAGIC
# MAGIC SELECT id, payload:txn::string AS txn, try_variant_get(payload, '$.amount', 'decimal(12,2)') AS amount,
# MAGIC        payload:card.last4::string AS last4, payload:risk.score::double AS risk_score, schema_of_variant(payload) AS shape
# MAGIC FROM bank_lab.gateway_bronze WHERE payload IS NOT NULL;
# MAGIC
# MAGIC SELECT b.id, i.value:sku::string AS sku, i.value:qty::int AS qty
# MAGIC FROM bank_lab.gateway_bronze b, LATERAL variant_explode(b.payload:items) i
# MAGIC WHERE b.payload IS NOT NULL;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - `DROP TABLE bank_lab.gateway_raw; DROP TABLE bank_lab.gateway_bronze;`
