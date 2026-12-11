"""Run the page's Flink SQL (source table, watermark, 1-minute TUMBLE window) on a local mini cluster.

The CREATE TABLE is sql_pipelines.KAFKA_SOURCE with only the connector options swapped for a local
JSON file holding the page's sample events; schema, event-time column and watermark are unchanged.
"""
import os
import sys
import tempfile

from pyflink.table import EnvironmentSettings, TableEnvironment

import sql_pipelines as q

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "spark_kafka"))
from events import BATCHES                                     # noqa: E402  (shared sample data)

folder = tempfile.mkdtemp()
with open(os.path.join(folder, "bank_txn.json"), "w", encoding="utf-8") as f:
    f.write("\n".join(e for batch in BATCHES for e in batch) + "\n")

kafka_options = q.KAFKA_SOURCE[q.KAFKA_SOURCE.index(") WITH ("):]
local_options = (") WITH (\n  'connector' = 'filesystem',\n  'path' = '" + folder.replace("\\", "/") + "',\n"
                 "  'format' = 'json',\n  'json.ignore-parse-errors' = 'true'\n)\n")

t_env = TableEnvironment.create(EnvironmentSettings.in_streaming_mode())
t_env.get_config().set("parallelism.default", "1")
t_env.execute_sql(q.KAFKA_SOURCE.replace(kafka_options, local_options))

with t_env.execute_sql(q.MINUTE_TOTALS).collect() as rows:
    for r in sorted(rows, key=lambda r: (str(r[1]), r[0])):
        print(f"window  {r[0]}  {r[1].strftime('%H:%M')}-{r[2].strftime('%H:%M')}  "
              f"count={r[3]}  amount={r[4]}")
