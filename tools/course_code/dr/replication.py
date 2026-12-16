"""Cross-region replication of a table and what a reader finds in the secondary region after a failure.

A table commits once a minute. Each commit writes data files, then a log entry naming them (as Delta Lake
and Apache Iceberg do). Object replication copies each object on its own, with its own lag, and does not
keep write order. Small log files usually arrive faster than large data files, so the secondary can hold a
log entry whose data files have not arrived yet.
"""
from dataclasses import dataclass, field

COMMIT_EVERY_S = 60
FILES_PER_COMMIT = 3
EVENTS_PER_COMMIT = 1_000
LOG_DELAY_S = 10           # the log entry is written this long after the commit's data files


def lag_s(key: int, low: int = 20, spread: int = 581) -> int:
    """Deterministic replication lag between low and low + spread - 1 seconds (a stand-in for real variance)."""
    return low + (key * 2654435761 % 2**32) % spread


@dataclass
class Obj:
    path: str
    written_s: int
    lag: int

    @property
    def arrives_s(self) -> int:
        return self.written_s + self.lag


@dataclass
class Commit:
    version: int
    at_s: int
    files: list = field(default_factory=list)
    log: Obj = None
    first_offset: int = 0


def build_table(until_s: int, ordered: bool = False) -> list:
    """Commits written in the primary before until_s.

    ordered=True models replication that ships a log entry only after its data files have arrived.
    """
    commits, v = [], 0
    while v * COMMIT_EVERY_S < until_s:
        t = v * COMMIT_EVERY_S
        c = Commit(v, t, first_offset=v * EVENTS_PER_COMMIT)
        c.files = [Obj(f'part-{v:05d}-{i}.parquet', t, lag_s(v * 10 + i)) for i in range(FILES_PER_COMMIT)]
        log_lag = lag_s(v * 10 + 9, low=5, spread=56)   # small object: replicates quickly
        if ordered:
            last_file = max(f.arrives_s for f in c.files)
            log_lag = max(log_lag, last_file - (t + LOG_DELAY_S) + 1)
        c.log = Obj(f'_log/{v:020d}.json', t + LOG_DELAY_S, log_lag)
        if c.log.written_s < until_s:
            commits.append(c)
        v += 1
    return commits


def secondary_view(commits: list, fail_s: int) -> dict:
    """What a reader in the secondary region sees when the primary fails at fail_s."""
    present = lambda o: o.arrives_s <= fail_s
    readable = -1                       # readers follow the log while entries are contiguous
    for c in commits:
        if not present(c.log):
            break
        readable = c.version
    consistent = -1                     # contiguous log AND every referenced file present
    for c in commits:
        if not present(c.log) or not all(present(f) for f in c.files):
            break
        consistent = c.version
    broken = [c.version for c in commits[:readable + 1] if not all(present(f) for f in c.files)]
    missing = sum(1 for c in commits[:readable + 1] for f in c.files if not present(f))
    last_primary = commits[-1].version
    return {
        'last primary version': last_primary,
        'latest readable version': readable,
        'versions with missing files': broken,
        'missing data files': missing,
        'consistent version': consistent,
        'achieved RPO (s)': fail_s - (commits[consistent].at_s if consistent >= 0 else 0),
        'events to replay from source': (last_primary - consistent) * EVENTS_PER_COMMIT,
        'restart source at offset': (consistent + 1) * EVENTS_PER_COMMIT,
    }
