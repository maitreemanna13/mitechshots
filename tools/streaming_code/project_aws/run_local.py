"""Run the order SQL on a local mini cluster, with JSON files in place of the two Kinesis streams."""
import json
import os
import tempfile

from pyflink.table import EnvironmentSettings, TableEnvironment

import orders_sql as q


def order(oid, cust, qty, price, at, sku='SKU-1'):
    return dict(order_id=oid, customer_id=cust, sku=sku, quantity=qty, unit_price=price, event_time=f'2026-12-01T{at}Z')


ORDERS = [order('O1', 'C-1', 2, 499.50, '10:00:05'), order('O2', 'C-2', 1, 1200, '10:00:20'),
          order('O1', 'C-1', 2, 499.50, '10:00:05'),          # producer retry
          order('O3', 'C-1', 1, 80, '10:06:00'),              # after C-1 moved from silver to gold
          order('O4', 'C-9', 3, 10, '10:06:10'),              # no profile
          order('O5', 'C-2', 0, 15, '10:06:20'),              # bad quantity
          order(None, 'C-2', 1, 15, '10:06:30')]              # no id
PROFILES = [dict(customer_id='C-1', tier='silver', region='east', updated_at='2026-12-01T09:00:00Z'),
            dict(customer_id='C-2', tier='gold', region='west', updated_at='2026-12-01T09:00:00Z'),
            dict(customer_id='C-1', tier='gold', region='east', updated_at='2026-12-01T10:05:00Z')]


def files(rows):
    folder = tempfile.mkdtemp()
    with open(os.path.join(folder, 'data.json'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(json.dumps(r) for r in rows) + '\n')
    return (f"'connector' = 'filesystem', 'path' = '{folder.replace(os.sep, '/')}', 'format' = 'json', "
            "'json.ignore-parse-errors' = 'true'")


t_env = TableEnvironment.create(EnvironmentSettings.in_streaming_mode())
t_env.get_config().set('parallelism.default', '1')
q.create(t_env, files(ORDERS), files(PROFILES))
with t_env.execute_sql(q.ENRICHED).collect() as rows:
    for r in sorted(rows, key=lambda r: r[0]):
        print(f'order    {r[0]}  {r[1]}  amount={r[5]}  tier={r[6]}  region={r[7]}  dt={r[9]}')
with t_env.execute_sql(q.REJECTED).collect() as rows:
    for r in rows:
        print(f'rejected {r[0]}  {r[1]}  {r[2]}')
