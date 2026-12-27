"""Capstone 2 core: an event-time stream processor for card transactions.

Events arrive out of order and some are redelivered (at-least-once). The processor
can deduplicate by transaction id, uses a watermark with allowed lateness to close
one-minute tumbling windows, raises velocity alerts, and writes to an append or an
idempotent (upsert) sink so a crash and replay can be compared. Fictional data.
"""
import random

WINDOW = 60
VELOCITY_LIMIT = 4  # transactions by one card inside one window


def generate(n=6000, seed=21, cards=400, duration=3600):
    rnd = random.Random(seed)
    events = []
    for i in range(n):
        t = rnd.uniform(0, duration)
        card = f'C{rnd.randrange(cards):03d}'
        amount = round(rnd.lognormvariate(3.3, 0.9), 2)
        delay = rnd.expovariate(1 / 2.0)
        if rnd.random() < 0.04:
            delay += rnd.uniform(15, 120)  # a slow mobile network or a retrying gateway
        events.append(dict(tx_id=f'T{i:05d}', card=card, amount=amount, event_time=t, arrival=t + delay))
    # a burst of rapid transactions on a few cards (card testing)
    for k, card in enumerate(['C900', 'C901', 'C902']):
        start = 600 + k * 900
        for j in range(6):
            t = start + j * 4
            events.append(dict(tx_id=f'B{k}{j}', card=card, amount=1.0, event_time=t, arrival=t + rnd.uniform(0.2, 3)))
    # redeliveries: 3% of events arrive a second time, later
    for e in rnd.sample(events, int(len(events) * 0.03)):
        events.append(dict(e, arrival=e['arrival'] + rnd.uniform(1, 30)))
    events.sort(key=lambda e: (e['arrival'], e['tx_id']))
    return events


def truth(events):
    seen, totals, per_card = set(), {}, {}
    for e in events:
        if e['tx_id'] in seen:
            continue
        seen.add(e['tx_id'])
        w = int(e['event_time'] // WINDOW)
        totals[w] = round(totals.get(w, 0.0) + e['amount'], 2)
        per_card[(e['card'], w)] = per_card.get((e['card'], w), 0) + 1
    alerts = {k for k, c in per_card.items() if c >= VELOCITY_LIMIT}
    return totals, alerts


class Processor:
    def __init__(self, dedupe, lateness, corrections=False):
        self.dedupe, self.lateness, self.corrections = dedupe, lateness, corrections
        self.final = {}      # closed window -> total, kept for corrections
        self.corrected = 0
        self.seen = set()
        self.open = {}       # window -> total
        self.counts = {}     # (card, window) -> count
        self.alerts = set()
        self.max_event = 0.0
        self.closed = set()
        self.late = 0
        self.dupes_counted = 0

    def snapshot(self):
        return (set(self.seen), dict(self.open), dict(self.counts), set(self.alerts), self.max_event,
                set(self.closed), self.late, self.dupes_counted, dict(self.final), self.corrected)

    def restore(self, snap):
        (self.seen, self.open, self.counts, self.alerts, self.max_event, self.closed, self.late,
         self.dupes_counted, self.final, self.corrected) = (set(snap[0]), dict(snap[1]), dict(snap[2]), set(snap[3]),
                                                           snap[4], set(snap[5]), snap[6], snap[7], dict(snap[8]), snap[9])

    def process(self, e):
        """Returns (window, total, emitted_at, is_correction) for windows closed or corrected by this event."""
        if e['tx_id'] in self.seen:
            if self.dedupe:
                return []
            self.dupes_counted += 1
        self.seen.add(e['tx_id'])
        w = int(e['event_time'] // WINDOW)
        out = []
        if w in self.closed:
            if self.corrections:
                self.final[w] = round(self.final[w] + e['amount'], 2)
                self.corrected += 1
                out.append((w, self.final[w], e['arrival'], True))
            else:
                self.late += 1
        else:
            self.open[w] = round(self.open.get(w, 0.0) + e['amount'], 2)
        if w not in self.closed or self.corrections:
            key = (e['card'], w)
            self.counts[key] = self.counts.get(key, 0) + 1
            if self.counts[key] >= VELOCITY_LIMIT:
                self.alerts.add(key)
        self.max_event = max(self.max_event, e['event_time'])
        watermark = self.max_event - self.lateness
        for win in sorted(self.open):
            if (win + 1) * WINDOW <= watermark:
                self.final[win] = self.open.pop(win)
                out.append((win, self.final[win], e['arrival'], False))
                self.closed.add(win)
        return out

    def flush(self, at):
        out = [(w, t, at, False) for w, t in sorted(self.open.items())]
        self.final.update(self.open)
        self.closed.update(self.open)
        self.open = {}
        return out


def run(events, dedupe, lateness, corrections=False):
    p = Processor(dedupe, lateness, corrections)
    emitted = []
    for e in events:
        emitted += p.process(e)
    emitted += p.flush(events[-1]['arrival'])
    return p, emitted


def score(emitted, true_totals):
    got = {w: t for w, t, _, _ in emitted}  # the last result per window wins
    correct = sum(1 for w, t in true_totals.items() if abs(got.get(w, 0.0) - t) < 0.005)
    error = round(sum(abs(got.get(w, 0.0) - t) for w, t in true_totals.items()), 2)
    first = [(w, at) for w, _, at, corr in emitted if not corr]
    delay = sum(at - (w + 1) * WINDOW for w, at in first) / len(first)
    return correct, error, round(delay, 1)


def crash_and_replay(events, lateness, checkpoint_at, crash_at, corrections=True):
    """Run to crash_at, restore the checkpoint taken at checkpoint_at, replay.

    Returns (rows the replay wrote twice to the append sink, amount in those repeated rows, upsert sink total).
    """
    p = Processor(True, lateness, corrections)
    append_sink, upsert_sink = [], {}
    snap = None
    for i, e in enumerate(events[:crash_at]):
        if i == checkpoint_at:
            snap = p.snapshot()
        for w, t, _, _ in p.process(e):
            append_sink.append((w, t))
            upsert_sink[w] = t
    p.restore(snap)
    for e in events[checkpoint_at:]:
        for w, t, _, _ in p.process(e):
            append_sink.append((w, t))
            upsert_sink[w] = t
    for w, t, _, _ in p.flush(events[-1]['arrival']):
        append_sink.append((w, t))
        upsert_sink[w] = t
    seen, repeated, amount = set(), 0, 0.0
    for row in append_sink:
        if row in seen:
            repeated += 1
            amount += row[1]
        seen.add(row)
    return repeated, round(amount, 2), round(sum(upsert_sink.values()), 2)
