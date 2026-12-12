"""Entry point of the Managed Flink application (packaged with orders_sql.py and the connector jar)."""
from pyflink.table import EnvironmentSettings, TableEnvironment

import orders_sql as q

t_env = TableEnvironment.create(EnvironmentSettings.in_streaming_mode())
q.create(t_env, q.kinesis('orders'), q.kinesis('customer-profiles'))
q.statements(t_env).execute()
