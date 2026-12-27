"""Architecture reviews and disagreements. Standard library only.

Part A splits a disagreement into facts (scores) and values (weights): people preferring different options often
agree once the facts are settled, and what remains is a values choice for the decision owner.
Part B compares a fortnightly review board with asynchronous written reviews and escalation.
"""
import random
from statistics import median

OPTIONS = ('streaming (Kafka + Flink)', 'micro-batch every 5 min')
CRITERIA = ('latency', 'run cost', 'operational complexity', 'team skills', 'ecosystem fit')

PEOPLE = {   # weights (sum 100) and the person's own scores 1-5 for each option, per criterion
    'Head of Trading': {'weights': (50, 10, 10, 10, 20),
                        'scores': {OPTIONS[0]: (5, 3, 3, 3, 4), OPTIONS[1]: (3, 4, 4, 4, 4)}},
    'Data Architect': {'weights': (30, 20, 20, 15, 15),
                       'scores': {OPTIONS[0]: (5, 3, 2, 3, 4), OPTIONS[1]: (2, 4, 4, 4, 4)}},
    'Platform Lead': {'weights': (20, 20, 30, 20, 10),
                      'scores': {OPTIONS[0]: (5, 2, 1, 2, 4), OPTIONS[1]: (3, 4, 4, 4, 4)}},
    'FinOps Lead': {'weights': (15, 45, 15, 10, 15),
                    'scores': {OPTIONS[0]: (5, 1, 2, 3, 4), OPTIONS[1]: (3, 4, 4, 4, 4)}},
}
# scores after a two-week spike: measured latency, metered cost, an on-call drill and a skills survey
EVIDENCE = {OPTIONS[0]: (5, 3, 3, 3, 4), OPTIONS[1]: (4, 4, 4, 4, 4)}


def total(weights, scores):
    return sum(w * s for w, s in zip(weights, scores)) / sum(weights)


def preference(weights, scores_by_option):
    a, b = (total(weights, scores_by_option[o]) for o in OPTIONS)
    return (OPTIONS[0] if a > b else OPTIONS[1]), a - b


def views(use_evidence=False, common_weights=None):
    out = {}
    for name, p in PEOPLE.items():
        w = common_weights or p['weights']
        s = EVIDENCE if use_evidence else p['scores']
        out[name] = preference(w, s)
    return out


def fact_gaps():
    """Criteria where people's scores for the same option differ by 2 or more points."""
    gaps = []
    for o in OPTIONS:
        for k, c in enumerate(CRITERIA):
            vals = [p['scores'][o][k] for p in PEOPLE.values()]
            if max(vals) - min(vals) >= 2:
                gaps.append((o, c, vals))
    return gaps


def break_even_latency_weight():
    """Latency weight (others scaled proportionally) at which streaming starts to win on evidence."""
    base = PEOPLE['Data Architect']['weights']
    others = sum(base[1:])
    for lw in range(0, 101):
        w = (lw,) + tuple(x * (100 - lw) / others for x in base[1:])
        if preference(w, EVIDENCE)[0] == OPTIONS[0]:
            return lw
    return None


# ---------- Part B: review process ----------
def arrivals(weeks=26, rate=2.3, seed=41):
    rnd = random.Random(seed)
    days, t = [], 0.0
    while True:
        t += rnd.expovariate(rate / 7)
        if t > weeks * 7:
            return days
        days.append(t)


def board_process(arr, every=14, capacity=6, second_round=0.3, seed=42):
    rnd = random.Random(seed)
    queue, waits, t = [], [], 0
    pending = sorted((a, a) for a in arr)          # (ready_time, original_arrival)
    meeting = every
    while pending or queue:
        while pending and pending[0][0] <= meeting:
            queue.append(pending.pop(0))
        queue.sort()
        for _ in range(min(capacity, len(queue))):
            ready, arrived = queue.pop(0)
            if rnd.random() < second_round and ready == arrived:
                pending.append((meeting + 7, arrived))   # rework, back to the next meeting it can make
                pending.sort()
            else:
                waits.append(meeting - arrived)
        meeting += every
        if meeting > 400:
            break
    return waits


def async_process(arr, sla=(1, 7), second_round=0.3, escalate=0.15, every=14, seed=43):
    rnd = random.Random(seed)
    waits = []
    for a in arr:
        t = a + rnd.uniform(*sla)
        if rnd.random() < second_round:
            t += 3 + rnd.uniform(*sla) / 2
        if rnd.random() < escalate:
            t = (int(t // every) + 1) * every            # next board meeting, escalations first
        waits.append(t - a)
    return waits


def summary(waits):
    w = sorted(waits)
    return median(w), w[int(0.9 * (len(w) - 1))], sum(x > 21 for x in w) / len(w)
