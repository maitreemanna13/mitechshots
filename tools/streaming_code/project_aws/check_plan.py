"""Plan the production statements with the real Kinesis and Firehose connector jars. Nothing connects to AWS."""
import glob
import os

from pyflink.table import EnvironmentSettings, TableEnvironment

import orders_sql as q

t_env = TableEnvironment.create(EnvironmentSettings.in_streaming_mode())
t_env.get_config().set('pipeline.jars', ';'.join(
    'file:///' + p.replace('\\', '/') for p in glob.glob(os.path.join(os.environ['FLINK_JARS'], '*kinesis*.jar'))))
q.create(t_env, q.kinesis('orders'), q.kinesis('customer-profiles'))
plan = q.statements(t_env).explain()
for line in plan.split('== Optimized Execution Plan ==')[1].splitlines():
    if any(w in line for w in ('Sink(', 'TemporalJoin(', 'Deduplicate(')):
        print('plan ok ', line.strip(' +-:')[:100])
