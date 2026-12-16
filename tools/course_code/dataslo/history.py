"""Thirty days of a simulated hourly claims load, seeded. Each hour's load lands after a variable delay and carries
data up to the top of that hour. Two incidents are injected: an outage and a slow week. Calder Mutual is fictional."""
import random

DAYS = 30
MINUTES = DAYS * 24 * 60


def simulate(seed=4):
    rnd = random.Random(seed)
    loads = []                                   # (finished_minute, data_up_to_minute, rows, expected, checks_passed)
    for h in range(DAYS * 24):
        start = h * 60
        delay = rnd.uniform(10, 25)
        day = h // 24
        if day == 17 and 8 <= h % 24 < 14:       # day 18: the source is down for six hours, loads fail
            continue
        if 23 <= day <= 25:                      # days 24-26: a slow upstream adds 30 to 60 minutes
            delay += rnd.uniform(30, 60)
        expected = 40_000
        rows = expected if rnd.random() > 0.02 else int(expected * rnd.uniform(0.90, 0.99))
        passed = rnd.random() > 0.01
        loads.append((start + delay, start, rows, expected, passed))
    return loads


def data_age(loads):
    """Age of the newest available data at each minute: now minus the data_up_to of the latest finished load."""
    ages, i, newest = [], 0, None
    ordered = sorted(loads)
    for m in range(MINUTES):
        while i < len(ordered) and ordered[i][0] <= m:
            newest = ordered[i][1] if newest is None else max(newest, ordered[i][1])
            i += 1
        ages.append(m - newest if newest is not None else 0)
    return ages
