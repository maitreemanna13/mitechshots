"""Five Flink use cases on one card-transaction stream, run on a local PyFlink mini cluster.

  1. real-time alert       - any single transaction of 50,000 or more, immediately
  2. repeated transaction  - same card, merchant and amount again within 2 minutes
  3. fraud pattern         - a small "test" charge (< 100) followed by a large one (>= 20,000) within 5 minutes
  4. enrichment            - every transaction joined with the customer profile (broadcast state)
  5. sessions              - per card, activity separated by 10 minutes of inactivity, as session summaries
"""
from datetime import datetime, timezone

from pyflink.common import Configuration, Duration, Row, Time, Types, WatermarkStrategy
from pyflink.common.watermark_strategy import TimestampAssigner
from pyflink.datastream import StreamExecutionEnvironment
from pyflink.datastream.functions import (KeyedBroadcastProcessFunction, KeyedProcessFunction,
                                          ProcessWindowFunction, RuntimeContext)
from pyflink.datastream.state import MapStateDescriptor, ValueStateDescriptor
from pyflink.datastream.window import EventTimeSessionWindows
from pyflink.table import StreamTableEnvironment

CARD = Types.ROW_NAMED(["card", "customer", "merchant", "amount", "ts"],
                       [Types.STRING(), Types.STRING(), Types.STRING(), Types.DOUBLE(), Types.LONG()])
BASE = int(datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc).timestamp() * 1000)


def at(minute, second=0):
    return BASE + (minute * 60 + second) * 1000


def hhmm(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%H:%M:%S")


EVENTS = [  # card, customer, merchant, amount, event time (UTC, 1 Dec 2026)
    ("CARD-1", "C-101", "M-GROCER", 1250.0, at(0, 5)),
    ("CARD-2", "C-102", "M-FUEL", 3000.0, at(0, 40)),
    ("CARD-1", "C-101", "M-GROCER", 1250.0, at(1, 10)),       # same card, merchant, amount 65 s later
    ("CARD-3", "C-103", "M-ONLINE", 49.0, at(2, 0)),          # small test charge ...
    ("CARD-3", "C-103", "M-JEWEL", 85000.0, at(4, 30)),       # ... then a large one 2.5 min later
    ("CARD-2", "C-102", "M-FUEL", 2800.0, at(9, 0)),
    ("CARD-1", "C-101", "M-CAFE", 420.0, at(25, 0)),          # new session for CARD-1 (gap > 10 min)
]
PROFILES = [("C-101", "Retail", "Kolkata"), ("C-102", "Business", "Mumbai"), ("C-103", "Retail", "Pune")]


class Ts(TimestampAssigner):
    def extract_timestamp(self, value, record_timestamp):
        return value[4]


class Repeated(KeyedProcessFunction):
    """Keyed by card|merchant|amount: flag a repeat within 2 minutes; a timer clears the state."""

    def open(self, ctx: RuntimeContext):
        self.last = ctx.get_state(ValueStateDescriptor("last_ts", Types.LONG()))

    def process_element(self, v, ctx):
        prev = self.last.value()
        if prev is not None and v[4] - prev <= 120_000:
            yield f"repeat   {v[0]} {v[2]} {v[3]:,.0f} at {hhmm(v[4])}, {(v[4] - prev) // 1000} s after the first"
        self.last.update(v[4])
        ctx.timer_service().register_event_time_timer(v[4] + 120_000)

    def on_timer(self, timestamp, ctx):
        if self.last.value() is not None and timestamp >= self.last.value() + 120_000:
            self.last.clear()                                   # nothing newer arrived: forget the card
        yield from ()                                           # PyFlink needs on_timer to be a generator


class SmallThenLarge(KeyedProcessFunction):
    """Keyed by card: a charge under 100 arms the rule for 5 minutes; a charge of 20,000 or more fires it."""

    def open(self, ctx: RuntimeContext):
        self.small_at = ctx.get_state(ValueStateDescriptor("small_at", Types.LONG()))

    def process_element(self, v, ctx):
        armed = self.small_at.value()
        if armed is not None and v[3] >= 20_000 and v[4] - armed <= 300_000:
            yield (f"fraud    {v[0]} small charge at {hhmm(armed)} then {v[3]:,.0f} at {v[2]} "
                   f"{(v[4] - armed) // 1000} s later")
            self.small_at.clear()
        elif v[3] < 100:
            self.small_at.update(v[4])
            ctx.timer_service().register_event_time_timer(v[4] + 300_000)

    def on_timer(self, timestamp, ctx):
        self.small_at.clear()                                   # the 5-minute window has passed
        yield from ()


PROFILE_STATE = MapStateDescriptor("profiles", Types.STRING(), Types.STRING())


class Enrich(KeyedBroadcastProcessFunction):
    """Transactions keyed by customer, profiles broadcast to every subtask."""

    def process_element(self, v, ctx):
        profile = ctx.get_broadcast_state(PROFILE_STATE).get(v[1]) or "unknown"
        yield f"enriched {v[0]} {v[1]} ({profile}) {v[2]} {v[3]:,.0f}"

    def process_broadcast_element(self, p, ctx):
        ctx.get_broadcast_state(PROFILE_STATE).put(p[0], f"{p[1]}, {p[2]}")


class Session(ProcessWindowFunction):
    def process(self, key, context, elements):
        rows = list(elements)
        w = context.window()
        yield (f"session  {key} {hhmm(w.start)}-{hhmm(w.end)} {len(rows)} txns, "
               f"{sum(r[3] for r in rows):,.0f} total")


config = Configuration()
config.set_integer("python.fn-execution.bundle.size", 1)    # see processing_local.py
env = StreamExecutionEnvironment.get_execution_environment(config)
env.set_parallelism(1)
t_env = StreamTableEnvironment.create(env)
# stand-in for Kafka: datagen releases one event index per second, so the watermark advances between events
t_env.execute_sql(f"""
    CREATE TABLE arrivals (i INT) WITH (
      'connector' = 'datagen', 'rows-per-second' = '1',
      'fields.i.kind' = 'sequence', 'fields.i.start' = '0', 'fields.i.end' = '{len(EVENTS) - 1}')""")

profiles = env.from_collection(PROFILES, type_info=Types.TUPLE([Types.STRING()] * 3)).broadcast(PROFILE_STATE)
txns = (t_env.to_data_stream(t_env.from_path("arrivals"))
        .map(lambda r: Row(*EVENTS[r[0]]), output_type=CARD)
        .assign_timestamps_and_watermarks(
            WatermarkStrategy.for_bounded_out_of_orderness(Duration.of_seconds(5)).with_timestamp_assigner(Ts())))

txns.filter(lambda v: v[3] >= 50_000) \
    .map(lambda v: f"alert    {v[0]} {v[3]:,.0f} at {v[2]} {hhmm(v[4])}", output_type=Types.STRING()).print()
txns.key_by(lambda v: f"{v[0]}|{v[2]}|{v[3]}", key_type=Types.STRING()) \
    .process(Repeated(), output_type=Types.STRING()).print()
txns.key_by(lambda v: v[0], key_type=Types.STRING()) \
    .process(SmallThenLarge(), output_type=Types.STRING()).print()
txns.key_by(lambda v: v[1], key_type=Types.STRING()).connect(profiles) \
    .process(Enrich(), output_type=Types.STRING()).print()
txns.key_by(lambda v: v[0], key_type=Types.STRING()) \
    .window(EventTimeSessionWindows.with_gap(Time.minutes(10))) \
    .process(Session(), output_type=Types.STRING()).print()

env.execute("use-cases-local")
