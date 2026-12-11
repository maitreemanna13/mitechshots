"""Discrete-time simulations (one tick = one minute) of backpressure, retries, dead letter queues and replay.
Deterministic: no randomness, no clocks."""


def flow(arrivals, capacity, max_in_flight=None):
    """A consumer reads from a Kafka topic and processes `capacity` records per minute.

    max_in_flight=None: the consumer fetches everything available into memory (no backpressure).
    max_in_flight=N:    it fetches only while fewer than N records are in memory (backpressure).
    Returns per-minute (kafka lag, records in memory) and the minute the backlog is cleared."""
    produced = fetched = processed = 0
    trace, cleared = [], None
    for minute, n in enumerate(arrivals):
        produced += n
        room = produced - fetched if max_in_flight is None else max(0, max_in_flight - (fetched - processed))
        fetched += min(room, produced - fetched)
        processed += min(capacity, fetched - processed)
        lag, memory = produced - fetched, fetched - processed
        trace.append((lag, memory))
        if cleared is None and minute > 0 and lag == 0 and memory == 0 and any(a > capacity for a in arrivals[:minute]):
            cleared = minute
    return trace, cleared


# --- retries -----------------------------------------------------------------------------------------------------
RETRY_DELAYS = [3, 10]        # retry-1 topic after 3 minutes, retry-2 after 10 more, then the DLQ


def make_messages():
    """20 messages over 4 keys. failures[i] = how many attempts fail before success ('always' = poison)."""
    msgs = [(i, f'k{i % 4}') for i in range(20)]
    failures = {5: 1, 9: 'always', 13: 2}
    return msgs, failures


def fails(failures, i, attempt):
    f = failures.get(i, 0)
    return f == 'always' or attempt < f


def blocking(msgs, failures):
    """Retry in place, waiting out each delay: nothing behind the message moves."""
    t, applied, dlq = 0, [], []
    for i, key in msgs:
        attempt = 0
        while True:
            t += 1
            if not fails(failures, i, attempt):
                applied.append((t, i, key))
                break
            if attempt == len(RETRY_DELAYS):
                dlq.append(i)
                break
            t += RETRY_DELAYS[attempt]
            attempt += 1
    return t, applied, dlq


def retry_topics(msgs, failures, park_keys=False):
    """Failed messages go to retry topics and the main consumer moves on. With park_keys, a message whose key has a
    message waiting in a retry topic is parked behind it; parked messages are processed, in order, once the retried
    message succeeds or goes to the DLQ. Each step (process, or route to a retry topic or a parking lot) takes one
    minute; retried messages are taken as soon as they are due."""
    t, applied, dlq = 0, [], []
    pending, parked, ready, main = [], {}, [], list(msgs)

    def waiting(key):
        return sum(1 for p in pending if p[3] == key)

    def release(key):
        if park_keys and waiting(key) == 0 and parked.get(key):
            ready[0:0] = parked.pop(key)

    def process(i, key, attempt):
        if not fails(failures, i, attempt):
            applied.append((t, i, key))
            release(key)
        elif attempt == len(RETRY_DELAYS):
            dlq.append(i)
            release(key)
        else:
            pending.append((t + RETRY_DELAYS[attempt], attempt + 1, i, key))

    while main or pending or ready or any(parked.values()):
        t += 1
        due = sorted(p for p in pending if p[0] <= t)
        if due:
            pending.remove(due[0])
            _, attempt, i, key = due[0]
            process(i, key, attempt)
            continue
        if ready:
            i, key = ready.pop(0)
        elif main:
            i, key = main.pop(0)
        else:
            continue                                   # idle: waiting for a retry to fall due
        if park_keys and waiting(key):
            parked.setdefault(key, []).append((i, key))
            continue
        process(i, key, 0)
    return t, applied, dlq


def overtaken(applied):
    """Messages applied after a later message (higher offset) for the same key."""
    out, seen = [], {}
    for _, i, key in applied:
        if any(j > i for j in seen.get(key, [])):
            out.append(i)
        seen.setdefault(key, []).append(i)
    return out


def order_violations(applied):
    """Pairs of messages for the same key applied in the opposite order to their offsets."""
    last = {}
    bad = 0
    for _, i, key in applied:
        if key in last and i < last[key]:
            bad += 1
        last[key] = max(last.get(key, -1), i)
    return bad


# --- replay ------------------------------------------------------------------------------------------------------
def replay_into(sink, ids):
    """An idempotent sink keyed by message ID: returns how many replayed IDs were new."""
    before = len(sink)
    sink.update(ids)
    return len(sink) - before
