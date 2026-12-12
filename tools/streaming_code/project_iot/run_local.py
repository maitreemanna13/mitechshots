"""Run iot_rules.build on a local PyFlink mini cluster with one sample reading released per second."""
from datetime import datetime, timezone

from pyflink.common import Configuration, Row, Types
from pyflink.datastream import StreamExecutionEnvironment
from pyflink.table import StreamTableEnvironment

from iot_rules import READING, build, hhmmss


def ms(at):
    h, m, s = map(int, at.split(":"))
    return int(datetime(2026, 12, 1, h, m, s, tzinfo=timezone.utc).timestamp() * 1000)


EVENTS = [(d, t, b, ms(at)) for d, t, b, at in [
    ("D-1", 40.1, 90, "10:00:05"), ("D-2", 20.0, 55, "10:00:10"), ("D-1", 40.4, 90, "10:00:25"),
    ("D-1", 39.8, 90, "10:00:20"),                           # 5 s out of order: same window, no special handling
    ("D-1", 40.2, 89, "10:00:45"), ("D-1", 40.0, 89, "10:01:05"), ("D-1", 40.3, 89, "10:01:25"),
    ("D-2", 20.4, 54, "10:00:40"),                           # 10:00 window already fired: revision 2
    ("D-1", 71.5, 88, "10:01:45"),                           # anomaly
    ("D-1", 40.1, 88, "10:02:15"), ("D-1", 40.2, 88, "10:02:50"), ("D-1", 40.0, 88, "10:03:30"),
    ("D-2", 20.2, 54, "10:00:55"),                           # past the allowed lateness: side output
    ("D-1", 40.1, 87, "10:04:10"),
    ("D-2", 20.1, 53, "10:04:30"),                           # back after a long silence
    ("D-1", 40.3, 87, "10:05:30")]]

config = Configuration()
config.set_integer("python.fn-execution.bundle.size", 1)
env = StreamExecutionEnvironment.get_execution_environment(config)
env.set_parallelism(1)
t_env = StreamTableEnvironment.create(env)
t_env.execute_sql(f"""CREATE TABLE arrivals (i INT) WITH ('connector' = 'datagen', 'rows-per-second' = '1',
    'fields.i.kind' = 'sequence', 'fields.i.start' = '0', 'fields.i.end' = '{len(EVENTS) - 1}')""")
readings = t_env.to_data_stream(t_env.from_path("arrivals")).map(lambda r: Row(*EVENTS[r[0]]), output_type=READING)

windows, events, late = build(readings)
windows.map(lambda w: f"window  {w[0]} {hhmmss(w[1])}  readings={w[2]} avg={w[3]} max={w[4]} battery={w[5]} revision={w[6]}",
            output_type=Types.STRING()).print()
events.map(lambda x: f"{x[1]:<7} {x[0]} {hhmmss(x[3])}  {x[2]}", output_type=Types.STRING()).print()
late.map(lambda v: f"late    {v[0]} {hhmmss(v[3])}  {v[1]} C", output_type=Types.STRING()).print()
env.execute("iot-local")
