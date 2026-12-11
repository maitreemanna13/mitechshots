"""A small, deterministic model of a Kafka topic partition: an append-only log split into segments, retention,
compaction, and replication with an in-sync replica set (ISR) and a high watermark.

It is a teaching model, not Kafka. It keeps the rules that explain Kafka's behaviour (which records a consumer may
read, which acknowledged records survive a leader failure) and leaves out networking, timing and the file format.
Segment size is counted in records instead of bytes, and "rounds" stand in for replica.lag.time.max.ms.
"""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Record:
    offset: int
    key: Optional[str]
    value: Optional[str]          # None is a tombstone (delete marker) in a compacted topic


class OffsetOutOfRange(Exception):
    pass


class NotEnoughReplicas(Exception):
    pass


class Log:
    """One replica's copy of a partition. Offsets are assigned on append and never reused."""

    def __init__(self, segment_records: int = 4):
        self.segment_records = segment_records
        self.segments: List[List[Record]] = [[]]
        self.next_offset = 0                          # the log end offset (LEO)

    # --- writing -------------------------------------------------------------------------------------------
    def append(self, key, value) -> int:
        if len(self.segments[-1]) >= self.segment_records:
            self.segments.append([])                  # roll: the full segment is closed, a new active one opens
        off = self.next_offset
        self.segments[-1].append(Record(off, key, value))
        self.next_offset += 1
        return off

    def append_record(self, r: Record):               # followers copy records with the leader's offsets
        if len(self.segments[-1]) >= self.segment_records:
            self.segments.append([])
        self.segments[-1].append(Record(r.offset, r.key, r.value))
        self.next_offset = r.offset + 1

    def truncate_to(self, offset: int):
        """Drop every record at or above offset (a returning replica doing this to match the new leader)."""
        self.segments = [[r for r in s if r.offset < offset] for s in self.segments]
        self.segments = [s for s in self.segments if s] or [[]]
        self.next_offset = offset

    # --- reading -------------------------------------------------------------------------------------------
    @property
    def log_start_offset(self) -> int:
        for s in self.segments:
            if s:
                return s[0].offset
        return self.next_offset

    def records(self) -> List[Record]:
        return [r for s in self.segments for r in s]

    def read(self, offset: int, max_records: int = 100, upto: Optional[int] = None) -> List[Record]:
        if offset < self.log_start_offset or offset > self.next_offset:
            raise OffsetOutOfRange(f'offset {offset} outside [{self.log_start_offset}, {self.next_offset}]')
        end = self.next_offset if upto is None else upto
        return [r for r in self.records() if offset <= r.offset < end][:max_records]

    def segment_bases(self) -> List[int]:
        return [s[0].offset for s in self.segments if s]

    # --- cleanup -------------------------------------------------------------------------------------------
    def apply_retention(self, max_segments: int) -> int:
        """Delete whole closed segments, oldest first, until at most max_segments remain. Returns records deleted."""
        deleted = 0
        while len(self.segments) > max_segments and len(self.segments) > 1:
            deleted += len(self.segments.pop(0))
        return deleted

    def compact(self, remove_tombstones: bool = False) -> int:
        """Keep only the latest record per key in closed segments; the active (last) segment is not cleaned.
        Offsets are kept, so a compacted log has gaps. Returns records removed."""
        latest = {}
        for r in self.records():
            latest[r.key] = r.offset
        removed = 0
        for i, seg in enumerate(self.segments[:-1]):
            keep = [r for r in seg if latest[r.key] == r.offset and not (remove_tombstones and r.value is None)]
            removed += len(seg) - len(keep)
            self.segments[i] = keep
        self.segments = [s for s in self.segments[:-1] if s] + [self.segments[-1]]
        return removed


@dataclass
class Replica:
    broker: str
    log: Log = field(default_factory=Log)
    alive: bool = True
    fetching: bool = True
    lag_rounds: int = 0
    epoch: int = 0                # the leader epoch this replica last followed


class Partition:
    """A replicated partition. The leader takes writes; followers fetch; the high watermark (HW) is the lowest
    log end offset in the ISR, and consumers may only read below it."""

    def __init__(self, brokers, min_insync: int = 2, max_lag_rounds: int = 2, unclean_election: bool = False):
        self.replicas = {b: Replica(b) for b in brokers}
        self.leader = brokers[0]
        self.isr = list(brokers)
        self.min_insync = min_insync
        self.max_lag_rounds = max_lag_rounds
        self.unclean_election = unclean_election
        self.hw = 0
        self.epoch = 0
        self.epoch_start = {0: 0}     # leader epoch -> first offset written in it

    def produce(self, records, acks='all') -> List[int]:
        if acks == 'all' and len(self.isr) < self.min_insync:
            raise NotEnoughReplicas(f'ISR {self.isr} has {len(self.isr)} replicas, min.insync.replicas is '
                                    f'{self.min_insync}')
        leader = self.replicas[self.leader].log
        offsets = [leader.append(k, v) for k, v in records]
        self.hw = min(self.replicas[b].log.next_offset for b in self.isr)
        if acks == 'all':
            # the producer's request waits until the HW covers its records: every ISR member has them, or a
            # follower that cannot keep up has been removed from the ISR
            for _ in range(self.max_lag_rounds + 1):
                self.replicate()
                if self.hw > offsets[-1]:
                    break
            else:
                raise TimeoutError('request timed out before the records were replicated')
        return offsets

    def replicate(self):
        """One fetch round: live, fetching followers copy what they lack; laggards leave the ISR."""
        leader = self.replicas[self.leader]
        for b, rep in self.replicas.items():
            if b == self.leader or not rep.alive:
                continue
            if rep.fetching:
                for r in leader.log.read(rep.log.next_offset):
                    rep.log.append_record(r)
                rep.lag_rounds = 0
                if b not in self.isr and rep.log.next_offset == leader.log.next_offset:
                    self.isr.append(b)               # caught up: rejoins the ISR
            elif rep.log.next_offset < leader.log.next_offset:
                rep.lag_rounds += 1
                if rep.lag_rounds >= self.max_lag_rounds and b in self.isr:
                    self.isr.remove(b)
        self.hw = min(self.replicas[b].log.next_offset for b in self.isr)

    def consumer_read(self, offset: int) -> List[Record]:
        return self.replicas[self.leader].log.read(offset, upto=self.hw)

    def fail(self, broker: str) -> str:
        """Broker crashes. If it led, elect a new leader. Returns the new leader."""
        self.replicas[broker].alive = False
        if broker in self.isr:
            self.isr.remove(broker)
        if broker != self.leader:
            return self.leader
        candidates = [b for b in self.isr if self.replicas[b].alive]
        if not candidates and self.unclean_election:
            candidates = [b for b, r in self.replicas.items() if r.alive]     # out-of-sync replicas allowed
        if not candidates:
            raise RuntimeError('partition offline: no eligible replica')
        self.leader = candidates[0]
        self.epoch += 1
        self.epoch_start[self.epoch] = self.replicas[self.leader].log.next_offset
        for r in self.replicas.values():
            if r.alive:
                r.epoch = self.epoch
        if self.leader not in self.isr:
            self.isr = [self.leader]
        new_leo = self.replicas[self.leader].log.next_offset
        for b in self.isr:                            # the ISR now follows the new leader's log
            self.replicas[b].log.truncate_to(min(self.replicas[b].log.next_offset, new_leo))
        self.hw = min(self.replicas[b].log.next_offset for b in self.isr)
        return self.leader

    def restart(self, broker: str):
        """A failed broker returns as a follower. It asks the leader where its last epoch ended (the start of the
        next epoch), truncates anything after that, then fetches from the leader."""
        rep = self.replicas[broker]
        rep.alive, rep.fetching = True, True
        if rep.epoch < self.epoch:
            rep.log.truncate_to(min(rep.log.next_offset, self.epoch_start[rep.epoch + 1]))
            rep.epoch = self.epoch
        self.replicate()
