"""Project 2: customer-level fraud rules in event time. Used by fraud_job.py (Kafka) and run_local.py.

build(raw) takes JSON strings and returns (alerts, rejected). Rules:
  velocity  5 or more transactions, or 200,000 or more spent, in any 5-minute window that slides by 1 minute
  travel    two countries within 10 minutes
  spike     10,000 or more, and over 8 times the customer's own running average (after 3 transactions)
"""
import json
from datetime import datetime, timezone

from pyflink.common import Duration, Row, Time, Types, WatermarkStrategy
from pyflink.common.watermark_strategy import TimestampAssigner
from pyflink.datastream import OutputTag
from pyflink.datastream.functions import (AggregateFunction, KeyedProcessFunction, ProcessFunction,
                                          ProcessWindowFunction)
from pyflink.datastream.state import StateTtlConfig, ValueStateDescriptor
from pyflink.datastream.window import SlidingEventTimeWindows

TXN = Types.ROW_NAMED(["txn_id", "customer_id", "amount", "country", "ts"],
                      [Types.STRING(), Types.STRING(), Types.DOUBLE(), Types.STRING(), Types.LONG()])
HIT = Types.ROW_NAMED(["customer_id", "rule", "detail", "ts"],
                      [Types.STRING(), Types.STRING(), Types.STRING(), Types.LONG()])
REJECTED = OutputTag("rejected", Types.STRING())
MAX_COUNT, MAX_SUM, COOLDOWN_MS = 5, 200_000, 10 * 60_000


def to_ms(iso):
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)


def hhmmss(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%H:%M:%S")


def ttl(time):
    return (StateTtlConfig.new_builder(time).set_update_type(StateTtlConfig.UpdateType.OnCreateAndWrite)
            .set_state_visibility(StateTtlConfig.StateVisibility.NeverReturnExpired).build())


def state(ctx, name, kind, keep):
    d = ValueStateDescriptor(name, kind)
    d.enable_time_to_live(ttl(keep))
    return ctx.get_state(d)


class Parse(ProcessFunction):
    def process_element(self, value, ctx):
        try:
            d = json.loads(value)
            yield Row(d["txn_id"], d["customer_id"], float(d["amount"]), d["country"], to_ms(d["event_time"]))
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            yield REJECTED, json.dumps({"error": type(e).__name__, "raw": value})


class EventTime(TimestampAssigner):
    def extract_timestamp(self, value, record_timestamp):
        return value[4]


class Dedup(KeyedProcessFunction):
    """Keyed by txn_id. A producer or upstream retry must not count twice towards velocity."""

    def open(self, ctx):
        self.seen = state(ctx, "seen", Types.BOOLEAN(), Time.hours(1))

    def process_element(self, v, ctx):
        if not self.seen.value():
            self.seen.update(True)
            yield v


class CountAndSum(AggregateFunction):
    """Keeps two numbers per window instead of every transaction."""

    def create_accumulator(self):
        return 0, 0.0

    def add(self, v, acc):
        return acc[0] + 1, acc[1] + v[2]

    def get_result(self, acc):
        return acc

    def merge(self, a, b):
        return a[0] + b[0], a[1] + b[1]


class Velocity(ProcessWindowFunction):
    def process(self, key, context, elements):
        count, total = next(iter(elements))
        if count >= MAX_COUNT or total >= MAX_SUM:
            w = context.window()
            yield Row(key, "velocity", f"{count} transactions, {total:,.0f} in {hhmmss(w.start)}-{hhmmss(w.end)}", w.end - 1)


class Profile(KeyedProcessFunction):
    """Keyed by customer: last country and time, and a running average. Idle customers expire after 30 days."""

    def open(self, ctx):
        self.last = state(ctx, "last_seen", Types.TUPLE([Types.STRING(), Types.LONG()]), Time.days(30))
        self.avg = state(ctx, "average", Types.TUPLE([Types.LONG(), Types.DOUBLE()]), Time.days(30))

    def process_element(self, v, ctx):
        last, (n, mean) = self.last.value(), self.avg.value() or (0, 0.0)
        if last and last[0] != v[3] and abs(v[4] - last[1]) <= 10 * 60_000:
            yield Row(v[1], "travel", f"{last[0]} then {v[3]}, {abs(v[4] - last[1]) // 1000} s apart", v[4])
        if n >= 3 and v[2] >= 10_000 and v[2] > 8 * mean:
            yield Row(v[1], "spike", f"{v[2]:,.0f} against an average of {mean:,.0f}", v[4])
        if last is None or v[4] >= last[1]:                       # an out-of-order event must not move the clock back
            self.last.update((v[3], v[4]))
        self.avg.update((n + 1, mean + (v[2] - mean) / (n + 1)))


class OneAlertPerIncident(KeyedProcessFunction):
    """Keyed by customer|rule. Overlapping windows report one burst several times; pass one per 10 minutes."""

    def open(self, ctx):
        self.sent = state(ctx, "alerted_at", Types.LONG(), Time.hours(1))

    def process_element(self, h, ctx):
        sent = self.sent.value()
        if sent is None or h[3] - sent >= COOLDOWN_MS:
            self.sent.update(h[3])
            yield json.dumps({"alert_id": f"{h[0]}|{h[1]}|{h[3]}", "customer_id": h[0], "rule": h[1],
                              "detail": h[2], "event_time": hhmmss(h[3])})


def build(raw, out_of_orderness_s=20):
    parsed = raw.process(Parse(), output_type=TXN).uid("parse")
    watermarks = (WatermarkStrategy.for_bounded_out_of_orderness(Duration.of_seconds(out_of_orderness_s))
                  .with_timestamp_assigner(EventTime()).with_idleness(Duration.of_minutes(1)))
    txns = (parsed.assign_timestamps_and_watermarks(watermarks).uid("event-time")
            .key_by(lambda v: v[0], key_type=Types.STRING()).process(Dedup(), output_type=TXN).uid("dedup"))
    by_customer = txns.key_by(lambda v: v[1], key_type=Types.STRING())
    velocity = (by_customer.window(SlidingEventTimeWindows.of(Time.minutes(5), Time.minutes(1)))
                .aggregate(CountAndSum(), Velocity(),
                           accumulator_type=Types.TUPLE([Types.LONG(), Types.DOUBLE()]), output_type=HIT).uid("velocity"))
    profile = by_customer.process(Profile(), output_type=HIT).uid("profile")
    alerts = (velocity.union(profile).key_by(lambda h: f"{h[0]}|{h[1]}", key_type=Types.STRING())
              .process(OneAlertPerIncident(), output_type=Types.STRING()).uid("one-alert-per-incident"))
    return alerts, parsed.get_side_output(REJECTED)
