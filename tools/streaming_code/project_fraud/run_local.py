"""Run fraud_rules.build on a local PyFlink mini cluster. datagen releases one sample event a second, in
arrival order, so watermarks move between events as they would with Kafka."""
import json

from pyflink.common import Configuration, Types
from pyflink.datastream import StreamExecutionEnvironment
from pyflink.table import StreamTableEnvironment

from fraud_rules import build


def e(tid, cust, amount, at, country="IN"):
    return json.dumps({"txn_id": tid, "customer_id": cust, "amount": amount, "country": country, "event_time": f"2026-12-01T{at}Z"})


EVENTS = [
    e("T1", "C-101", 900, "10:00:05"), e("T2", "C-101", 1100, "10:00:30"), e("T3", "C-102", 450, "10:00:50"),
    e("T4", "C-101", 1000, "10:01:10"), e("T5", "C-101", 800, "10:01:40"),
    e("T4", "C-101", 1000, "10:01:10"),                      # producer retry: the fifth record but not a fifth transaction
    '{"txn_id": "T6", "customer_id": ',                      # cut off
    e("T7", "C-102", 500, "10:02:00"),
    e("T8", "C-102", 480, "10:01:55", country="AE"),         # 5 s out of order, and another country
    e("T9", "C-101", 1200, "10:02:20"),                      # the real fifth transaction: velocity
    e("T10", "C-103", 300, "10:03:00"), e("T11", "C-103", 350, "10:05:00"), e("T12", "C-103", 250, "10:07:00"),
    e("T13", "C-103", 48000, "10:09:30"),                    # against an average of 300: spike
    e("T14", "C-104", 100, "10:25:00"),                      # moves the watermark on
]

config = Configuration()
config.set_integer("python.fn-execution.bundle.size", 1)     # hand each event over at once, for a readable demo
env = StreamExecutionEnvironment.get_execution_environment(config)
env.set_parallelism(1)
t_env = StreamTableEnvironment.create(env)
t_env.execute_sql(f"""CREATE TABLE arrivals (i INT) WITH ('connector' = 'datagen', 'rows-per-second' = '1',
    'fields.i.kind' = 'sequence', 'fields.i.start' = '0', 'fields.i.end' = '{len(EVENTS) - 1}')""")
raw = t_env.to_data_stream(t_env.from_path("arrivals")).map(lambda r: EVENTS[r[0]], output_type=Types.STRING())

alerts, rejected = build(raw)
alerts.map(lambda a: "alert    " + a, output_type=Types.STRING()).print()
rejected.map(lambda a: "rejected " + a, output_type=Types.STRING()).print()
env.execute("fraud-local")
