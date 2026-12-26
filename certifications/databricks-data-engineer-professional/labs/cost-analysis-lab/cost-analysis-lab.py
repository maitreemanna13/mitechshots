# Databricks notebook source
# MAGIC %md
# MAGIC # Cost per job and per tag
# MAGIC
# MAGIC Turn DBU usage into list-price cost per job and per custom tag for the last month, and find the top five cost drivers.
# MAGIC
# MAGIC ## Steps
# MAGIC
# MAGIC - Join usage to list prices on SKU and the price's validity window.
# MAGIC - Group by usage_metadata.job_id and by custom_tags['cost_center'].
# MAGIC - Note that list price is not your negotiated price.

# COMMAND ----------

# MAGIC %md
# MAGIC ### Cost by job and tag

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT u.usage_metadata.job_id AS job_id, u.custom_tags['cost_center'] AS cost_center,
# MAGIC        sum(u.usage_quantity) AS dbus, sum(u.usage_quantity * p.pricing.default) AS list_cost
# MAGIC FROM system.billing.usage u
# MAGIC JOIN system.billing.list_prices p
# MAGIC   ON u.sku_name = p.sku_name AND u.cloud = p.cloud
# MAGIC  AND u.usage_end_time >= p.price_start_time AND (p.price_end_time IS NULL OR u.usage_end_time < p.price_end_time)
# MAGIC WHERE u.usage_date >= date_trunc('MONTH', current_date() - INTERVAL 1 MONTH) AND u.usage_date < date_trunc('MONTH', current_date())
# MAGIC GROUP BY ALL ORDER BY list_cost DESC LIMIT 5;

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clean up
# MAGIC
# MAGIC - Nothing created.
