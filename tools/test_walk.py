from pyspark.sql import SparkSession
spark = SparkSession.builder.master('local[1]').config('spark.ui.enabled','false').getOrCreate(); spark.sparkContext.setLogLevel('OFF')
spark.sql("""SELECT * FROM VALUES
 ('prod_sales.silver.customer','email','prod_sales.gold.dim_customer','email'),
 ('prod_sales.gold.dim_customer','email','prod_sales.gold.marketing_list','contact'),
 ('prod_sales.gold.marketing_list','contact','prod_sales.gold.export_partner','email_out'),
 ('prod_sales.silver.customer','city','prod_sales.gold.dim_customer','city'),
 ('prod_sales.gold.dim_customer','email', NULL, NULL)
 AS t(source_table_full_name,source_column_name,target_table_full_name,target_column_name)""").createOrReplaceTempView('column_lineage_test')
code = open('walk_snippet.py', encoding='utf-8').read().replace('system.access.column_lineage', 'column_lineage_test')
exec(code)
spark.stop()
