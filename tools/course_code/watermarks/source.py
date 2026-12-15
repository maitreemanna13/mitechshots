"""A policy table that changes during the day. Each change has the time it was committed and the updated_at value
the application wrote. They differ when a transaction runs long. Calder Mutual is fictional."""

# (commit_time, policy_id, status, updated_at); status None means the row was deleted
CHANGES = [(t, i, 'new', t) for i, t in zip(range(1, 7), (10, 20, 30, 40, 50, 60))] + [
    (100, 7, 'new', 100),        # committed at the moment of the first extraction
    (101, 8, 'new', 100),        # same updated_at, committed a moment after the extraction
    (105, 3, 'lapsed', 95),      # long transaction: updated_at written at 95, committed at 105
    (150, 2, 'renewed', 150),    # ordinary update of an old row
    (160, 9, 'new', 160),
    (170, 5, None, 170),         # hard delete
    (250, 10, 'new', 250),
]
RUNS = [100, 200, 300]           # extraction times


def visible(at):
    """What a query sees at time 'at': the latest committed version of each row."""
    rows = {}
    for t, i, status, upd in sorted(CHANGES):
        if t <= at:
            rows[i] = (status, upd)
    return {i: v for i, v in rows.items() if v[0] is not None}
