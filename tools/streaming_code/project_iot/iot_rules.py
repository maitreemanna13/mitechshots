"""Project 6: per-device windows, anomaly detection and offline detection. Used by iot_job.py and run_local.py.

build(readings) takes rows (device_id, temperature, battery, ts in ms) and returns:
  windows  one row per device and minute; a late reading re-emits the window with a higher revision
  events   'anomaly', 'offline' and 'online' events
  late     readings that came after the window's allowed lateness
"""
from datetime import datetime, timezone
from math import sqrt

from pyflink.common import Duration, Row, Time, Types, WatermarkStrategy
from pyflink.common.watermark_strategy import TimestampAssigner
from pyflink.datastream import OutputTag
from pyflink.datastream.functions import AggregateFunction, KeyedProcessFunction, ProcessWindowFunction
from pyflink.datastream.state import StateTtlConfig, ValueStateDescriptor
from pyflink.datastream.window import TumblingEventTimeWindows

READING = Types.ROW_NAMED(["device_id", "temperature", "battery", "ts"],
                          [Types.STRING(), Types.DOUBLE(), Types.INT(), Types.LONG()])
WINDOW = Types.ROW_NAMED(["device_id", "window_start", "readings", "avg_temp", "max_temp", "min_battery", "revision"],
                         [Types.STRING(), Types.LONG(), Types.LONG(), Types.DOUBLE(), Types.DOUBLE(), Types.INT(), Types.INT()])
EVENT = Types.ROW_NAMED(["device_id", "kind", "detail", "ts"], [Types.STRING(), Types.STRING(), Types.STRING(), Types.LONG()])
LATE = OutputTag("late")
OFFLINE_MS, WARM_UP, Z, ALPHA, MIN_STD = 120_000, 5, 4.0, 0.2, 0.5


def hhmmss(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%H:%M:%S")


class EventTime(TimestampAssigner):
    def extract_timestamp(self, v, record_timestamp):
        return v[3]


class Stats(AggregateFunction):
    def create_accumulator(self):
        return 0, 0.0, float("-inf"), 2**31 - 1

    def add(self, v, a):
        return a[0] + 1, a[1] + v[1], max(a[2], v[1]), min(a[3], v[2])

    def get_result(self, a):
        return a

    def merge(self, a, b):
        return a[0] + b[0], a[1] + b[1], max(a[2], b[2]), min(a[3], b[3])


class Emit(ProcessWindowFunction):
    """The first firing is revision 1. Each late reading fires again with the next revision."""

    def process(self, key, context, elements):
        n, total, high, battery = next(iter(elements))
        rev = context.window_state().get_state(ValueStateDescriptor("revision", Types.INT()))
        revision = (rev.value() or 0) + 1
        rev.update(revision)
        yield Row(key, context.window().start, n, round(total / n, 2), high, battery, revision)

    def clear(self, context):
        context.window_state().get_state(ValueStateDescriptor("revision", Types.INT())).clear()


class DeviceMonitor(KeyedProcessFunction):
    """Keyed by device: an exponentially weighted mean and variance, and an event-time timer for silence."""

    def open(self, ctx):
        d = ValueStateDescriptor("stats", Types.TUPLE([Types.LONG(), Types.DOUBLE(), Types.DOUBLE()]))
        d.enable_time_to_live(StateTtlConfig.new_builder(Time.days(7)).build())       # retired devices disappear
        self.stats = ctx.get_state(d)
        self.deadline = ctx.get_state(ValueStateDescriptor("deadline", Types.LONG()))
        self.offline = ctx.get_state(ValueStateDescriptor("offline", Types.BOOLEAN()))

    def process_element(self, v, ctx):
        if v[3] + OFFLINE_MS <= ctx.timer_service().current_watermark():
            return                                                                       # old news: says nothing about the device now
        if self.offline.value():
            self.offline.clear()
            yield Row(v[0], "online", "readings resumed", v[3])
        deadline = max(v[3] + OFFLINE_MS, self.deadline.value() or 0)                  # out of order never shortens it
        if deadline != self.deadline.value():
            if self.deadline.value():
                ctx.timer_service().delete_event_time_timer(self.deadline.value())
            ctx.timer_service().register_event_time_timer(deadline)
            self.deadline.update(deadline)
        n, mean, var = self.stats.value() or (0, v[1], 0.0)
        z = abs(v[1] - mean) / max(sqrt(var), MIN_STD)
        if n >= WARM_UP and z > Z:
            yield Row(v[0], "anomaly", f"{v[1]} C, usual {mean:.1f} C, z-score {z:.1f}", v[3])
            return                                                                       # do not learn from the anomaly
        diff = v[1] - mean
        self.stats.update((n + 1, mean + ALPHA * diff, (1 - ALPHA) * (var + ALPHA * diff * diff)))

    def on_timer(self, timestamp, ctx):
        self.offline.update(True)
        self.deadline.clear()
        yield Row(ctx.get_current_key(), "offline", f"no reading for {OFFLINE_MS // 1000} s", timestamp)


def build(readings):
    timed = readings.assign_timestamps_and_watermarks(
        WatermarkStrategy.for_bounded_out_of_orderness(Duration.of_seconds(10))
        .with_timestamp_assigner(EventTime()).with_idleness(Duration.of_minutes(1))).uid("event-time")
    by_device = timed.key_by(lambda v: v[0], key_type=Types.STRING())
    windows = (by_device.window(TumblingEventTimeWindows.of(Time.minutes(1)))
               .allowed_lateness(60_000).side_output_late_data(LATE)
               .aggregate(Stats(), Emit(), accumulator_type=Types.TUPLE([Types.LONG(), Types.DOUBLE(), Types.DOUBLE(), Types.INT()]),
                          output_type=WINDOW).uid("minute-windows"))
    events = by_device.process(DeviceMonitor(), output_type=EVENT).uid("device-monitor")
    return windows, events, windows.get_side_output(LATE)
