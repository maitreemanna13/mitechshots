from pyspark.sql import SparkSession, Window, functions as F

spark = SparkSession.builder.appName("reference").getOrCreate()

orders = spark.createDataFrame([
    (1, "C1", "UPI", 120.0, "2026-12-01"), (2, "C1", "CARD", 300.0, "2026-12-02"),
    (3, "C2", "UPI", 80.0, "2026-12-02"), (4, "C2", None, 50.0, "2026-12-03"),
    (5, "C3", "CARD", None, "2026-12-03")], "order_id INT, cust STRING, channel STRING, amount DOUBLE, day STRING")
orders = orders.withColumn("day", F.to_date("day"))

customers = spark.createDataFrame([("C1", "Asha", "Pune"), ("C2", "Ravi", "Delhi"), ("C4", "Meera", "Pune")], "cust STRING, name STRING, city STRING")
emp = spark.createDataFrame([("Asha", "IT", 90), ("Ravi", "IT", 90), ("Meera", "IT", 70), ("John", "HR", 60), ("Sara", "HR", 50)], "name STRING, dept STRING, salary INT")
