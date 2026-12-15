"""A file-triggered function, as on a serverless platform: events arrive at least once, runs have a time limit,
and many copies run at the same time. Prices are made-up units, not any provider's prices."""
import math


def events():
    """Five files land. The platform delivers one event twice, and two out of order."""
    files = [('sales/2026-12-01.csv', 'v1', 120), ('sales/2026-12-02.csv', 'v1', 80), ('sales/2026-12-03.csv', 'v1', 100),
             ('sales/2026-12-02.csv', 'v2', 90), ('sales/2026-12-04.csv', 'v1', 110)]
    order = [0, 3, 1, 2, 1, 4]          # v2 of file 2 arrives before v1, and v1 is delivered twice
    return [dict(key=files[i][0], version=files[i][1], rows=files[i][2]) for i in order]


class Naive:
    """Appends whatever arrives."""

    def __init__(self):
        self.table = []

    def handle(self, e):
        self.table.append((e['key'], e['rows']))

    def total(self):
        return sum(r for _, r in self.table)


class Idempotent:
    """Writes per file, keeps the newest version, and ignores what it has already seen."""

    def __init__(self):
        self.table, self.seen = {}, set()

    def handle(self, e):
        if (e['key'], e['version']) in self.seen:
            return 'skipped, already processed'
        self.seen.add((e['key'], e['version']))
        old = self.table.get(e['key'])
        if old and old[0] > e['version']:
            return 'skipped, older version'
        self.table[e['key']] = (e['version'], e['rows'])
        return 'written'

    def total(self):
        return sum(r for _, r in self.table.values())


def chunks_needed(total_minutes, limit_minutes, safety=0.8):
    """How many runs, if each may use only part of the time limit."""
    return math.ceil(total_minutes / (limit_minutes * safety))


def waves(files, concurrency, db_connections):
    """Each running copy needs a database connection. The smaller limit decides."""
    parallel = min(concurrency, db_connections)
    return parallel, math.ceil(files / parallel), max(0, concurrency - db_connections)


def monthly_cost(runs_per_day, seconds_per_run, gb, price_gb_second, cluster_hours, price_hour, days=30):
    per_use = runs_per_day * days * seconds_per_run * gb * price_gb_second
    always_on = cluster_hours * days * price_hour
    return round(per_use, 2), round(always_on, 2)
