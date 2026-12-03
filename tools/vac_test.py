import glob, os
from urllib.parse import urlparse, unquote
for day in range(20):
    (spark.range(day * 1000, day * 1000 + 1000)
          .select(F.col("id").alias("order_id"), (F.col("id") % 50).alias("customer_id"), (F.col("id") % 97 * 1.5).alias("amount"))
          .coalesce(1).write.format("delta").mode("append").saveAsTable("orders"))
loc = unquote(urlparse(spark.sql("DESCRIBE DETAIL orders").first().location).path).lstrip("/")
print("location:", loc, os.path.isdir(loc))
on_disk = lambda: len(glob.glob(os.path.join(loc, "*.parquet")))
print("disk before:", on_disk())
spark.sql("OPTIMIZE orders")
print("disk after optimize:", on_disk())
spark.conf.set("spark.databricks.delta.retentionDurationCheck.enabled", "false")
spark.sql("VACUUM orders RETAIN 0 HOURS")
print("disk after vacuum:", on_disk())
try:
    print("count from log stats:", spark.read.option("versionAsOf", 5).table("orders").count())
    n = spark.read.option("versionAsOf", 5).table("orders").agg(F.sum("amount")).first()[0]
    print("time travel v5 sum returned", n)
except Exception as e:
    print("time travel v5 failed:", type(e).__name__, str(e)[:150])
