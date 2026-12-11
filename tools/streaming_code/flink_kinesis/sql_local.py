"""Run the page's Kinesis SQL (source table, deduplication, 1-minute TUMBLE window) on a local mini cluster.

The CREATE TABLE is sql_pipelines.KINESIS_SOURCE with only the connector options swapped for a local JSON
file holding the sample events in arrival order, including a producer retry of T1. Schema, event-time
column, watermark, deduplication and window are unchanged.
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

kinesis_options = q.KINESIS_SOURCE[q.KINESIS_SOURCE.index(") WITH ("):]
local_options = (") WITH (\n  'connector' = 'filesystem',\n  'path' = '" + folder.replace("\\", "/") + "',\n"
                 "  'format' = 'json',\n  'json.ignore-parse-errors' = 'true'\n)\n")

t_env = TableEnvironment.create(EnvironmentSettings.in_streaming_mode())
t_env.get_config().set("parallelism.default", "1")
t_env.get_config().set("table.exec.state.ttl", "24 h")       # forget transaction ids after a day
t_env.execute_sql(q.KINESIS_SOURCE.replace(kinesis_options, local_options))
t_env.execute_sql(q.DEDUP)

with t_env.execute_sql(q.MINUTE_TOTALS).collect() as rows:
    for r in sorted(rows, key=lambda r: (str(r[1]), r[0])):
        print(f"window  {r[0]}  {r[1].strftime('%H:%M')}-{r[2].strftime('%H:%M')}  "
              f"count={r[3]}  amount={r[4]}")
