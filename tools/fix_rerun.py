p = 'architect_medallion.py'
s = open(p, encoding='utf-8').read()
i = s.index(" h3('Tested: how COPY INTO behaves on a re-run'),")
j = s.index(" h3('Typical enterprise flow, end to end'),")
new = ''' h3('Tested: what happens when a load runs twice'),
 p('Jobs get re-run after failures, so loading from landing into bronze must be <strong>idempotent</strong>: a re-run must not load the same file again. We put two files of 5 rows each in a landing folder and compared a plain batch load with a streaming load that keeps a checkpoint:'),
 pre(\'\'\'
# plain batch: no memory of what was loaded
spark.read.schema(schema).json("/lake/landing/orders") \\
     .write.format("delta").mode("append").save("/lake/bronze/orders")

# incremental: the checkpoint records which files were processed
(spark.readStream.schema(schema).json("/lake/landing/orders")
     .writeStream.format("delta")
     .option("checkpointLocation", "/lake/_checkpoints/bronze_orders")
     .trigger(availableNow=True)        # process what is there, then stop
     .start("/lake/bronze/orders"))\'\'\'),
 table(['Run', 'Batch append', 'Stream with checkpoint'], [
  ['First run (10 rows landed)', '10', '10'],
  ['Same job again, no new files', '<strong>20: every row duplicated</strong>', '10: nothing reloaded'],
  ['After a third file with 3 rows', '-', '13: only the new file loaded'],
 ]),
 p('Managed tools give the same guarantee: <strong>Auto Loader</strong> (a streaming read with file tracking that scales to millions of files), Databricks and Snowflake <code>COPY INTO</code>, which skip files they have already loaded unless forced, and <strong>Snowpipe</strong>, which keeps load history per pipe:'),
 pre(\'\'\'
COPY INTO prod_bronze.shop.orders
FROM '/Volumes/prod/landing/shop/orders/'
FILEFORMAT = JSON
FORMAT_OPTIONS ('rescuedDataColumn' = '_rescued_data')
COPY_OPTIONS ('mergeSchema' = 'true');     -- 'force' = 'true' would reload everything\'\'\'),
'''
s = s[:i] + new + s[j:]
s = s.replace("dlt.apply_changes(target=", "dlt.create_auto_cdc_flow(target=")
s = s.replace("                  stored_as_scd_type=1)'''),", "                  stored_as_scd_type=1)        # older name: dlt.apply_changes'''),")
open(p, 'w', encoding='utf-8').write(s)
