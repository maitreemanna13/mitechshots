"""One awkward week from a source system, and three candidate ways to ingest it.

The candidates are simplified models written for this lab. They are not ratings of real products.
"""

WEEK = [  # (day, change number, order id, operation, row). Column 'channel' appears on day 4.
    (1, 1, 'A', 'insert', {'total': 100}), (1, 2, 'B', 'insert', {'total': 250}), (2, 3, 'A', 'update', {'total': 120}),
    (2, 3, 'A', 'update', {'total': 120}),                                                        # delivered twice
    (3, 5, 'B', 'delete', None), (3, 4, 'C', 'insert', {'total': 80}),                            # out of order
    (4, 6, 'D', 'insert', {'total': 60, 'channel': 'app'}), (5, 7, 'C', 'update', {'total': 95, 'channel': 'web'}),
]
EXPECTED = {'A': {'total': 120}, 'C': {'total': 95, 'channel': 'web'}, 'D': {'total': 60, 'channel': 'app'}}


class Crash(Exception):
    pass


class Snapshot:
    """Vendor X, standard plan: polls for inserted and updated rows. It cannot see deletes."""
    def __init__(self):
        self.table, self.done = {}, 0

    def run(self, week, crash_after=None):
        for i, (_, _, key, op, row) in enumerate(week):
            if crash_after == i:
                raise Crash
            if op != 'delete':
                self.table[key] = row


class LogBased:
    """Vendor X, log-based plan: applies every change in sequence order and stores its position."""
    def __init__(self):
        self.table, self.done = {}, 0

    def run(self, week, crash_after=None):
        for i, (_, seq, key, op, row) in enumerate(sorted(week, key=lambda c: c[1])):
            if crash_after == i:
                raise Crash
            if seq <= self.done:
                continue
            self.table.pop(key, None) if op == 'delete' else self.table.__setitem__(key, row)
            self.done = seq


class InHouse:
    """The team's prototype: correct changes and deletes, but fixed columns."""
    columns = ('total',)

    def __init__(self):
        self.table, self.done = {}, 0

    def run(self, week, crash_after=None):
        for i, (_, seq, key, op, row) in enumerate(sorted(week, key=lambda c: c[1])):
            if crash_after == i:
                raise Crash
            if seq <= self.done:
                continue
            self.table.pop(key, None) if op == 'delete' else self.table.__setitem__(key, {c: row[c] for c in self.columns})
            self.done = seq


CANDIDATES = {'vendor, standard': Snapshot, 'vendor, log-based': LogBased, 'in-house prototype': InHouse}


def acceptance(make):
    """The same checks for every candidate, agreed before anyone saw a demonstration."""
    c = make()
    c.run(WEEK)
    once = {k: dict(v) for k, v in c.table.items()}
    c.run(WEEK)
    crashed = make()
    try:
        crashed.run(WEEK, crash_after=4)
    except Crash:
        crashed.run(WEEK)
    totals = {k: v['total'] for k, v in once.items()}
    return {'deleted orders disappear': 'B' not in once,
            'latest total for every order': all(totals.get(k) == v['total'] for k, v in EXPECTED.items()),
            'new column arrives': once.get('D', {}).get('channel') == 'app',
            'second run changes nothing': c.table == once,
            'recovers after a crash': crashed.table == once}
