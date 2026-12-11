"""A deterministic model of Kafka consumer groups: partition assignment, rebalancing, committed offsets, lag and
delivery semantics. A teaching model: no network, no heartbeats; a "crash" is an exception at a chosen record.

Assignors follow the rules of Kafka's RangeAssignor, RoundRobinAssignor and (in simplified form) the sticky
assignors: keep what each member owns where possible, and move only what must move to balance the group.
"""
from typing import Dict, List, Tuple

TP = Tuple[str, int]                                   # (topic, partition)


def range_assign(members: List[str], topics: Dict[str, int]) -> Dict[str, List[TP]]:
    out = {m: [] for m in members}
    ms = sorted(members)
    for t in sorted(topics):
        n, extra = divmod(topics[t], len(ms))
        start = 0
        for i, m in enumerate(ms):
            count = n + (1 if i < extra else 0)
            out[m] += [(t, p) for p in range(start, start + count)]
            start += count
    return out


def round_robin_assign(members: List[str], topics: Dict[str, int]) -> Dict[str, List[TP]]:
    out = {m: [] for m in members}
    ms = sorted(members)
    tps = [(t, p) for t in sorted(topics) for p in range(topics[t])]
    for i, tp in enumerate(tps):
        out[ms[i % len(ms)]].append(tp)
    return out


def sticky_assign(members: List[str], topics: Dict[str, int], previous: Dict[str, List[TP]]) -> Dict[str, List[TP]]:
    ms = sorted(members)
    tps = [(t, p) for t in sorted(topics) for p in range(topics[t])]
    base, extra = divmod(len(tps), len(ms))
    quota = {m: base + (1 if i < extra else 0) for i, m in enumerate(ms)}
    out = {m: [] for m in ms}
    taken = set()
    for m in ms:                                       # keep owned partitions, up to the member's quota
        for tp in previous.get(m, []):
            if tp in tps and tp not in taken and len(out[m]) < quota[m]:
                out[m].append(tp)
                taken.add(tp)
    for tp in tps:                                     # hand out the rest to members below quota
        if tp not in taken:
            m = min((m for m in ms if len(out[m]) < quota[m]), key=lambda m: (len(out[m]), m))
            out[m].append(tp)
            taken.add(tp)
    return {m: sorted(v) for m, v in out.items()}


def moved(before: Dict[str, List[TP]], after: Dict[str, List[TP]]) -> int:
    owner = {tp: m for m, tps in before.items() for tp in tps}
    return sum(1 for m, tps in after.items() for tp in tps if tp in owner and owner[tp] != m)


class Crash(Exception):
    pass


def consume(records: List[str], committed: int, mode: str, sink: list, crash_at: int = None) -> int:
    """Process records[committed:] one by one and return the new committed offset.

    mode 'at-most-once':  commit the offset, then process.
    mode 'at-least-once': process, then commit.
    mode 'idempotent':    process then commit, but the sink ignores a record ID it already holds, so a replay
                          after a crash has no extra effect (exactly-once effect on the output).
    crash_at: the offset at which the consumer dies after the first action and before the second.
    """
    for off in range(committed, len(records)):
        rec = records[off]
        if mode == 'at-most-once':
            committed = off + 1
            if off == crash_at:
                raise Crash(committed)
            sink.append(rec)
        else:
            if mode == 'idempotent':
                if rec not in sink:
                    sink.append(rec)
            else:
                sink.append(rec)
            if off == crash_at:
                raise Crash(committed)
            committed = off + 1
    return committed


def run_with_crash(records: List[str], mode: str, crash_at: int):
    sink, committed = [], 0
    try:
        committed = consume(records, committed, mode, sink, crash_at)
    except Crash as c:
        committed = c.args[0]                          # what was committed before the crash
    committed = consume(records, committed, mode, sink)   # the restarted consumer resumes from the commit
    return sink


class Broker:
    """Producer retries with and without idempotence. With idempotence the broker tracks the last sequence number
    per producer ID and partition, and drops a retried batch it has already written."""

    def __init__(self, idempotent: bool):
        self.idempotent = idempotent
        self.log: List[str] = []
        self.last_seq = {}

    def write(self, pid: int, seq: int, value: str):
        if self.idempotent and self.last_seq.get(pid, -1) >= seq:
            return 'duplicate ignored'
        self.log.append(value)
        self.last_seq[pid] = seq
        return 'written'
