"""A model of barrier-based checkpoints (the approach Flink uses, after Chandy and Lamport), for one keyed operator
reading two input channels.

Each source puts a barrier into its channel and records its offset at that point. The operator snapshots its state
when it has seen the barrier from every channel; the checkpoint is (source offsets, operator state).

aligned=True  (exactly-once mode): after a channel's barrier arrives, the operator stops reading that channel until
              the other barriers arrive, so the snapshot contains exactly the records before the barriers.
aligned=False (at-least-once mode): the operator keeps reading all channels; records after an early barrier enter the
              state before the snapshot, and are replayed again after a restore.
(Flink's unaligned checkpoints avoid this by also storing the in-flight records; they are not modelled here.)
"""
import zlib

SOURCES = {
    'A': [('acct-1', 10), ('acct-2', 5), ('acct-1', 7), ('acct-3', 2), ('acct-2', 4), ('acct-1', 1),
          ('acct-3', 8), ('acct-2', 6)],
    'B': [('acct-2', 3), ('acct-3', 9), ('acct-1', 2), ('acct-2', 1), ('acct-3', 4), ('acct-1', 5)],
}
BARRIER_AFTER = {'A': 3, 'B': 2}       # each source emits the barrier after this many records
SCHEDULE = 'AAB'                        # the order in which the operator polls channels (A is faster)


def run(aligned, crash_after=None, restore=None):
    """Process both channels. Returns dict with final state, the checkpoint taken, and records processed between
    a channel's own barrier and the snapshot (records that should not be in the snapshot). crash_after: stop after this many records (simulated failure).
    restore: a checkpoint to start from instead of the beginning."""
    if restore:
        state = dict(restore['state'])
        queues = {c: [('rec', r) for r in SOURCES[c][restore['offsets'][c]:]] for c in SOURCES}
        checkpoint_done = True
    else:
        state = {}
        queues = {c: [('rec', r) for r in SOURCES[c][:BARRIER_AFTER[c]]] + [('barrier', BARRIER_AFTER[c])]
                  + [('rec', r) for r in SOURCES[c][BARRIER_AFTER[c]:]] for c in SOURCES}
        checkpoint_done = False
    seen_barrier, offsets, checkpoint, after_barrier = set(), {}, None, 0
    processed, i = 0, 0
    while any(queues.values()):
        c = SCHEDULE[i % len(SCHEDULE)]
        i += 1
        if not queues[c] or (aligned and c in seen_barrier and not checkpoint_done):
            continue                                  # empty, or blocked during alignment
        kind, item = queues[c].pop(0)
        if kind == 'barrier':
            seen_barrier.add(c)
            offsets[c] = item
            if seen_barrier == set(SOURCES):
                checkpoint = {'offsets': dict(offsets), 'state': dict(state)}
                checkpoint_done = True
            continue
        if c in seen_barrier and not checkpoint_done:
            after_barrier += 1                        # this record belongs after the checkpoint
        key, amount = item
        state[key] = state.get(key, 0) + amount
        processed += 1
        if crash_after is not None and processed == crash_after:
            return {'state': state, 'checkpoint': checkpoint, 'after_barrier': after_barrier, 'crashed': True}
    return {'state': state, 'checkpoint': checkpoint, 'after_barrier': after_barrier, 'crashed': False}


def expected():
    out = {}
    for recs in SOURCES.values():
        for k, v in recs:
            out[k] = out.get(k, 0) + v
    return out


# --- savepoints and rescaling ------------------------------------------------------------------------------------
MAX_PARALLELISM = 128


def key_group(key):
    return zlib.crc32(key.encode()) % MAX_PARALLELISM      # Flink uses a murmur hash; any stable hash shows the idea


def ranges(parallelism):
    return [((i * MAX_PARALLELISM + parallelism - 1) // parallelism, ((i + 1) * MAX_PARALLELISM - 1) // parallelism)
            for i in range(parallelism)]


def split_state(state, parallelism):
    """Keyed state as each subtask holds it: grouped by key group."""
    parts = [{} for _ in range(parallelism)]
    for k, v in state.items():
        g = key_group(k)
        for i, (lo, hi) in enumerate(ranges(parallelism)):
            if lo <= g <= hi:
                parts[i].setdefault(g, {})[k] = v
    return parts


def restore_rescaled(savepoint_parts, new_parallelism):
    """Each new subtask reads the key groups in its range from whichever old subtasks wrote them."""
    groups = {}
    for part in savepoint_parts:
        groups.update(part)
    out = [{} for _ in range(new_parallelism)]
    for i, (lo, hi) in enumerate(ranges(new_parallelism)):
        for g in range(lo, hi + 1):
            if g in groups:
                out[i][g] = groups[g]
    return out


# --- state TTL ---------------------------------------------------------------------------------------------------
def ttl_run(events, ttl):
    """events: (minute, key). Keeps last-seen state per key; with ttl, entries not written for ttl minutes are
    removed. Returns (peak entries, entries at the end, times a returning key found its state gone)."""
    state, peak, seen, lost = {}, 0, set(), 0
    for minute, key in events:
        if ttl is not None:
            for k in [k for k, last in state.items() if minute - last >= ttl]:
                del state[k]
        if key in seen and key not in state:
            lost += 1
        seen.add(key)
        state[key] = minute
        peak = max(peak, len(state))
    return peak, len(state), lost
