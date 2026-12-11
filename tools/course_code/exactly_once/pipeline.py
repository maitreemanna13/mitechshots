"""An end-to-end pipeline (replayable source -> processing -> sink) run under different delivery strategies, with
a crash injected after any single durable action, followed by a restart that runs to the end.

Durable state survives a crash: the sink's visible rows, the committed source offset, open and prepared
transactions, and the last completed checkpoint. Anything else is lost.

Strategies:
  commit-first     commit the offset, then write the row                  -> at most once
  write-first      write the row, then commit the offset                  -> at least once
  idempotent       upsert by an ID derived from the input, then commit    -> exactly-once effect
  random-id        upsert by an ID generated at processing time           -> duplicates on replay
  same-txn         write the row and the offset in one transaction        -> exactly once
  two-phase        write into a sink transaction; every 3 records: pre-commit, checkpoint (offset + transaction
                   ID), then commit; on restart, commit the checkpointed transaction and abort the others
                                                                           -> exactly once (Flink/Kafka style)
  two-phase-no-recovery-commit   the same, but a restart aborts every pending transaction instead of committing
                   the one named in the checkpoint                         -> losses
"""

STRATEGIES = ['commit-first', 'write-first', 'idempotent', 'random-id', 'same-txn', 'two-phase',
              'two-phase-no-recovery-commit']
BATCH = 3


class Crash(Exception):
    pass


class Durable:
    def __init__(self):
        self.rows = {}              # visible sink rows: id -> value
        self.appended = []          # visible sink rows for append-only sinks
        self.offset = 0             # committed source offset
        self.txns = {}              # transaction id -> {'rows': [...], 'state': 'open' | 'prepared' | 'done'}
        self.checkpoint = None      # {'offset': n, 'txn': id}


def process(record):
    return {'payment': record, 'fee': len(record)}            # deterministic processing


def run(strategy, records, durable, crash_after=None, attempt=0):
    """Runs from the durable state to the end. Raises Crash after `crash_after` durable actions."""
    count = [0]

    def act(fn):
        fn()
        count[0] += 1
        if crash_after is not None and count[0] == crash_after:
            raise Crash()

    if strategy.startswith('two-phase'):
        run_two_phase(records, durable, act, attempt, recover=strategy == 'two-phase')
        return count[0]
    for off in range(durable.offset, len(records)):
        rec = records[off]
        row = process(rec)
        if strategy == 'commit-first':
            act(lambda: setattr(durable, 'offset', off + 1))
            act(lambda: durable.appended.append(rec))
        elif strategy == 'write-first':
            act(lambda: durable.appended.append(rec))
            act(lambda: setattr(durable, 'offset', off + 1))
        elif strategy == 'idempotent':
            act(lambda: durable.rows.__setitem__(f'id-{rec}', row))
            act(lambda: setattr(durable, 'offset', off + 1))
        elif strategy == 'random-id':
            act(lambda: durable.rows.__setitem__(f'run{attempt}-{off}', row))   # a new ID on every attempt
            act(lambda: setattr(durable, 'offset', off + 1))
        elif strategy == 'same-txn':
            def txn():
                durable.appended.append(rec)
                durable.offset = off + 1
            act(txn)
    return count[0]


def run_two_phase(records, durable, act, attempt, recover=True):
    if durable.checkpoint:                                     # recovery
        cp = durable.checkpoint
        t = durable.txns.get(cp['txn'])
        if recover and t and t['state'] == 'prepared':
            act(lambda: commit(durable, cp['txn']))
        for tid, t in list(durable.txns.items()):
            if t['state'] in ('open', 'prepared') and (tid != cp['txn'] or not recover):
                act(lambda tid=tid: durable.txns[tid].update(state='aborted'))
        start = cp['offset']
    else:
        for tid, t in list(durable.txns.items()):
            if t['state'] in ('open', 'prepared'):
                act(lambda tid=tid: durable.txns[tid].update(state='aborted'))
        start = 0
    off = start
    while off < len(records):
        tid = f'txn-a{attempt}-{off}'
        act(lambda: durable.txns.__setitem__(tid, {'rows': [], 'state': 'open'}))
        end = min(off + BATCH, len(records))
        for i in range(off, end):
            act(lambda i=i: durable.txns[tid]['rows'].append(records[i]))  # written, invisible until commit
        act(lambda: durable.txns[tid].update(state='prepared'))           # pre-commit (flush)
        act(lambda: setattr(durable, 'checkpoint', {'offset': end, 'txn': tid}))   # checkpoint completes
        act(lambda: commit(durable, tid))                                 # notify: commit the transaction
        off = end


def commit(durable, tid):
    t = durable.txns[tid]
    if t['state'] == 'prepared':
        durable.appended.extend(t['rows'])
        t['state'] = 'done'


def output(strategy, durable):
    if strategy in ('idempotent', 'random-id'):
        return sorted(v['payment'] for v in durable.rows.values())
    return sorted(durable.appended)


def crash_everywhere(strategy, records):
    """Crash after every possible durable action, restart, and classify the final output."""
    total = run(strategy, records, Durable())
    expected = sorted(records)
    result = {'crash points': total, 'correct': 0, 'duplicates': 0, 'losses': 0}
    for k in range(1, total + 1):
        d = Durable()
        try:
            run(strategy, records, d, crash_after=k, attempt=0)
        except Crash:
            pass
        run(strategy, records, d, attempt=1)
        out = output(strategy, d)
        if out == expected:
            result['correct'] += 1
        elif len(out) > len(expected) or len(set(out)) < len(out):
            result['duplicates'] += 1
        else:
            result['losses'] += 1
    return result
