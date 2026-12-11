"""Processing shared by the Kafka job (txn_job.py) and the local run (processing_local.py).

build(raw) takes a stream of JSON strings and returns three streams:
  totals  - per customer, per 1-minute event-time window: count and amount, as JSON
  invalid - records that failed parsing or validation, with the reason (dead-letter output)
  late    - valid records that arrived after their window had closed
"""
import json
from datetime import datetime

from pyflink.common import Duration, Row, Time, Types, WatermarkStrategy
from pyflink.common.watermark_strategy import TimestampAssigner
from pyflink.datastream import OutputTag
from pyflink.datastream.functions import KeyedProcessFunction, ProcessFunction, ProcessWindowFunction, RuntimeContext
from pyflink.datastream.state import StateTtlConfig, ValueStateDescriptor
from pyflink.datastream.window import TumblingEventTimeWindows

REQUIRED = ("transaction_id", "customer_id", "transaction_amount", "currency", "event_time")
TXN = Types.ROW_NAMED(["transaction_id", "customer_id", "amount", "currency", "event_ms"],
                      [Types.STRING(), Types.STRING(), Types.DOUBLE(), Types.STRING(), Types.LONG()])
INVALID = OutputTag("invalid", Types.STRING())
LATE = OutputTag("late")          # untyped: rows travel pickled (a typed row tag cannot be serialised here)


def to_ms(iso):
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)


def utc(ms):
    return datetime.utcfromtimestamp(ms / 1000).strftime("%H:%M:%S")


class Parse(ProcessFunction):
    """JSON string -> TXN row, or a dead-letter record on the INVALID side output."""

    def process_element(self, value, ctx):
        try:
            d = json.loads(value)
        except ValueError:
            yield INVALID, json.dumps({"reason": "not JSON", "raw": value})
            return
        missing = [f for f in REQUIRED if d.get(f) is None]
        if missing:
            yield INVALID, json.dumps({"reason": "missing " + ",".join(missing), "id": d.get("transaction_id")})
            return
        if d["transaction_amount"] <= 0:
            yield INVALID, json.dumps({"reason": "amount <= 0", "id": d["transaction_id"]})
            return
        yield Row(d["transaction_id"], d["customer_id"], float(d["transaction_amount"]),
                  d["currency"].upper(), to_ms(d["event_time"]))


class EventTime(TimestampAssigner):
    def extract_timestamp(self, value, record_timestamp):
        return value[4]                                    # event_ms


class Dedup(KeyedProcessFunction):
    """Keyed by transaction_id: pass the first copy, drop redeliveries seen within 24 hours."""

    def open(self, runtime_context: RuntimeContext):
        desc = ValueStateDescriptor("seen", Types.BOOLEAN())
        desc.enable_time_to_live(StateTtlConfig.new_builder(Time.hours(24))
                                 .set_update_type(StateTtlConfig.UpdateType.OnCreateAndWrite)
                                 .set_state_visibility(StateTtlConfig.StateVisibility.NeverReturnExpired)
                                 .build())
        self.seen = runtime_context.get_state(desc)

    def process_element(self, value, ctx):
        if self.seen.value():
            return
        self.seen.update(True)
        yield value


class MinuteTotals(ProcessWindowFunction):
    def process(self, key, context, elements):
        rows = list(elements)
        w = context.window()
        yield json.dumps({"customer_id": key, "window_start": utc(w.start), "window_end": utc(w.end),
                          "txn_count": len(rows), "amount": round(sum(r[2] for r in rows), 2)})


def build(raw, out_of_orderness_s=30):
    # stable uids let a savepoint map each operator's state to the new version of the job
    parsed = raw.process(Parse(), output_type=TXN).uid("parse-validate")
    invalid = parsed.get_side_output(INVALID)

    watermarks = (WatermarkStrategy.for_bounded_out_of_orderness(Duration.of_seconds(out_of_orderness_s))
                  .with_timestamp_assigner(EventTime())
                  .with_idleness(Duration.of_minutes(1)))       # an idle partition must not stall the windows
    timed = parsed.assign_timestamps_and_watermarks(watermarks).uid("event-time")

    unique = timed.key_by(lambda r: r[0], key_type=Types.STRING()).process(Dedup(), output_type=TXN).uid("dedup")

    totals = (unique.key_by(lambda r: r[1], key_type=Types.STRING())
              .window(TumblingEventTimeWindows.of(Time.minutes(1)))
              .side_output_late_data(LATE)
              .process(MinuteTotals(), output_type=Types.STRING())
              .uid("minute-totals"))
    late = totals.get_side_output(LATE).map(
        lambda r: json.dumps({"transaction_id": r[0], "customer_id": r[1], "event_time": utc(r[4])}),
        output_type=Types.STRING())
    return totals, invalid, late
