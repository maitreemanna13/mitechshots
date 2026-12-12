"""Three versions of one load job, and a fault injector that kills each of them at every step."""


class Killed(Exception):
    pass


class World:
    """Durable state: survives a crash. fail_at counts writes; the process dies just before that write."""
    def __init__(self, fail_at=None):
        self.target, self.mark, self.writes, self.fail_at = [], 0, 0, fail_at

    def write(self, action):
        self.writes += 1
        if self.writes == self.fail_at:
            raise Killed
        action()


ROWS = [(i, f'P{i % 4}') for i in range(1, 7)]
BATCH = 2


def _batches(after):
    rows = [r for r in ROWS if r[0] > after]
    return [rows[i:i + BATCH] for i in range(0, len(rows), BATCH)]


def mark_first(w):
    """Moves the mark, then writes the rows."""
    for b in _batches(w.mark):
        w.write(lambda: setattr(w, 'mark', b[-1][0]))
        w.write(lambda: w.target.extend(b))


def rows_first(w):
    """Writes the rows, then moves the mark."""
    for b in _batches(w.mark):
        w.write(lambda: w.target.extend(b))
        w.write(lambda: setattr(w, 'mark', b[-1][0]))


def rows_first_by_key(w):
    """Writes the rows by key, then moves the mark: a repeated batch replaces itself."""
    def upsert(b):
        kept = {r[0]: r for r in w.target}
        kept.update({r[0]: r for r in b})
        w.target[:] = sorted(kept.values())
    for b in _batches(w.mark):
        w.write(lambda: upsert(b))
        w.write(lambda: setattr(w, 'mark', b[-1][0]))


def crash_test(job):
    """Kills the job before each write in turn, restarts it, and compares the result. Returns {outcome: crash points}."""
    clean = World()
    job(clean)
    out = {'correct': 0, 'lost rows': 0, 'duplicates': 0}
    for step in range(1, clean.writes + 1):
        w = World(fail_at=step)
        try:
            job(w)
        except Killed:
            job(w)
        out['correct' if w.target == ROWS else 'lost rows' if len(w.target) < len(ROWS) else 'duplicates'] += 1
    return out
