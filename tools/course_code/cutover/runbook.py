"""Cutover runbooks: downtime, rollback time and the go/no-go rule.

Each step has a duration, dependencies, whether users are locked out during it, and how long undoing it takes.
A cutover is safe to start only if the downtime plus the worst-case rollback fits the maintenance window.
All durations are illustrative (minutes).
"""
from datetime import datetime, timedelta

WINDOW_START = datetime(2027, 3, 6, 22, 0)   # Saturday 22:00
WINDOW_MINUTES = 240                         # until 02:00
WRITES_PER_HOUR = 600                        # business writes once users are back on

# name, minutes, depends on, users locked out, minutes to undo
STRATEGIES = {
    'big bang (offline copy)': [
        ('freeze writes', 5, [], True, 5),
        ('export changed tables', 180, ['freeze writes'], True, 0),
        ('load into Delta', 120, ['export changed tables'], True, 0),
        ('reconcile', 60, ['load into Delta'], True, 0),
        ('switch connections', 20, ['reconcile'], True, 20),
        ('smoke test', 20, ['switch connections'], True, 0),
    ],
    'CDC, short freeze': [
        ('freeze writes', 5, [], True, 5),
        ('drain CDC lag', 10, ['freeze writes'], True, 0),
        ('reconcile', 30, ['drain CDC lag'], True, 0),
        ('start reverse CDC', 10, ['reconcile'], True, 10),
        ('switch connections', 15, ['reconcile'], True, 15),
        ('smoke test', 15, ['switch connections', 'start reverse CDC'], True, 0),
    ],
    'CDC, reports first': [
        ('repoint reports (read-only)', 20, [], False, 10),
        ('freeze writes', 5, ['repoint reports (read-only)'], True, 5),
        ('drain CDC lag', 10, ['freeze writes'], True, 0),
        ('reconcile', 30, ['drain CDC lag'], True, 0),
        ('start reverse CDC', 10, ['reconcile'], True, 10),
        ('switch connections', 15, ['reconcile'], True, 15),
        ('smoke test', 15, ['switch connections', 'start reverse CDC'], True, 0),
    ],
}


def schedule(steps):
    """Earliest start for each step given dependencies (steps listed in a valid order). {name: (start, end)}"""
    out = {}
    for name, minutes, deps, *_ in steps:
        start = max((out[d][1] for d in deps), default=0)
        out[name] = (start, start + minutes)
    return out


def downtime(steps):
    s = schedule(steps)
    locked = [s[n] for n, _, _, lock, _ in steps if lock]
    return max(e for _, e in locked) - min(b for b, _ in locked) if locked else 0


def rollback(steps, failed_at):
    """Minutes to undo every step that started before the failure, in reverse order (failure found at the
    end of `failed_at`)."""
    s = schedule(steps)
    cutoff = s[failed_at][1]
    return sum(undo for name, _, _, _, undo in steps if s[name][0] < cutoff)


def go_no_go(steps):
    """(downtime, worst-case rollback, finish if rollback at the last step, fits the window?)."""
    last = steps[-1][0]
    total = schedule(steps)[last][1]
    worst = rollback(steps, last)
    return downtime(steps), worst, total + worst, total + worst <= WINDOW_MINUTES


def clock(minutes):
    return (WINDOW_START + timedelta(minutes=minutes)).strftime('%a %H:%M')


def after_go_live(hours, reverse_cdc):
    """Rolling back after users have been writing to the new platform. Returns writes at risk."""
    return 0 if reverse_cdc else hours * WRITES_PER_HOUR
