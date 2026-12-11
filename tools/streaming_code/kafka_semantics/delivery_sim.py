"""Deterministic simulation of Kafka delivery semantics (no broker needed).

Models one partition, one consumer and a sink, and replays the failure timelines from the
reference page:
  1. producer retry after a lost acknowledgement (with and without idempotence)
  2. consumer crash after processing, before committing  -> duplicates (at-least-once)
  3. consumer commits before processing, then crashes      -> loss (at-most-once)
  4. at-least-once plus an idempotent sink keyed by transaction_id -> correct sink state

Run:  python delivery_sim.py
"""
from dataclasses import dataclass, field

EVENTS = [
    {"transaction_id": f"T{i}", "customer_id": f"C{100 + i % 3}", "transaction_amount": 10.0 * i}
    for i in range(1, 7)
]


# ------------------------------------------------------------------ producer side
@dataclass
class Partition:
    """Append-only log. With idempotence the broker remembers the last sequence per producer id."""
    log: list = field(default_factory=list)
    last_seq: dict = field(default_factory=dict)

    def append(self, record, producer_id=None, seq=None):
        if producer_id is not None:
            if seq <= self.last_seq.get(producer_id, -1):
                return "DUPLICATE_SEQUENCE (ignored, acked again)"
            self.last_seq[producer_id] = seq
        self.log.append(record)
        return f"appended at offset {len(self.log) - 1}"


def producer_retry(idempotent):
    """The first acknowledgement for T2 is lost on the network; the producer retries T2."""
    p = Partition()
    pid = 7 if idempotent else None
    lines = []
    for seq, ev in enumerate(EVENTS[:3]):
        r = p.append(ev, pid, seq if idempotent else None)
        lines.append(f"send {ev['transaction_id']} seq={seq if idempotent else '-'}: {r}")
        if ev["transaction_id"] == "T2":
            lines.append("  ack lost (timeout); producer retries the same batch")
            r = p.append(ev, pid, seq if idempotent else None)
            lines.append(f"  retry {ev['transaction_id']}: {r}")
    lines.append("log: " + ", ".join(e["transaction_id"] for e in p.log))
    return lines, [e["transaction_id"] for e in p.log]


# ------------------------------------------------------------------ consumer side
def consume(strategy, crash_after, sink_mode="append", batch=3):
    """Poll a batch, process, commit, according to `strategy`.

    strategy: 'commit-after' (at-least-once) or 'commit-before' (at-most-once).
    crash_after: number of records processed in the first run before the process dies.
    sink_mode: 'append' (insert every row) or 'upsert' (keyed by transaction_id).
    """
    log = EVENTS
    committed = 0
    sink = {} if sink_mode == "upsert" else []
    lines = []

    def write(ev):
        if sink_mode == "upsert":
            sink[ev["transaction_id"]] = ev
        else:
            sink.append(ev["transaction_id"])

    for run in (1, 2):
        pos = committed
        processed_in_run = 0
        lines.append(f"run {run}: start from committed offset {committed}")
        while pos < len(log):
            records = log[pos:pos + batch]
            if strategy == "commit-before":
                committed = pos + len(records)
                lines.append(f"  commit offset {committed} (before processing)")
            for ev in records:
                if run == 1 and processed_in_run == crash_after:
                    lines.append(f"  CRASH before processing {ev['transaction_id']}")
                    break
                write(ev)
                processed_in_run += 1
                lines.append(f"  processed {ev['transaction_id']}")
            else:
                if strategy == "commit-after":
                    committed = pos + len(records)
                    lines.append(f"  commit offset {committed} (after processing)")
                pos += len(records)
                continue
            break  # crashed
    ids = sorted(sink) if sink_mode == "upsert" else sink
    lines.append("sink: " + ", ".join(ids))
    return lines, ids


def main():
    print("== 1a. producer retry, enable.idempotence=false")
    for l in producer_retry(False)[0]:
        print(l)
    print("\n== 1b. producer retry, enable.idempotence=true")
    for l in producer_retry(True)[0]:
        print(l)
    print("\n== 2. at-least-once (process, then commit): crash after 4 records")
    for l in consume("commit-after", crash_after=4)[0]:
        print(l)
    print("\n== 3. at-most-once (commit, then process): crash after 4 records")
    for l in consume("commit-before", crash_after=4)[0]:
        print(l)
    print("\n== 4. at-least-once + idempotent upsert sink: crash after 4 records")
    for l in consume("commit-after", crash_after=4, sink_mode="upsert")[0]:
        print(l)


if __name__ == "__main__":
    main()
