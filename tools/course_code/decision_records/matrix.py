"""Evidence for ADR-004: three load strategies on the same five nights, then a matrix that respects hard limits."""

NIGHTS, ROWS = 5, 1000


def nights():
    """Yields (night, full source table, changes announced). On night 3 the source forgets to announce one change."""
    table = {i: 0 for i in range(ROWS)}
    for n in range(1, NIGHTS + 1):
        changed = [(n * 137 + j * 41) % ROWS for j in range(10)]
        table.update({i: n for i in changed})
        yield n, dict(table), {i: n for i in (changed[1:] if n == 3 else changed)}


def simulate(strategy):
    """Returns (rows written over all nights, wrong rows at the end)."""
    target, written = {i: 0 for i in range(ROWS)}, 0
    for n, full, changes in nights():
        if strategy == 'full reload':
            target, written = dict(full), written + len(full)
            continue
        target.update(changes)
        written += len(changes)
        if strategy == 'merge + weekly compare' and n == NIGHTS:
            repair = {k: v for k, v in full.items() if target[k] != v}
            target.update(repair)
            written += len(repair)
    return written, sum(target[k] != v for k, v in full.items())


def choose(options, limits, weights):
    """options: {name: {criterion: value}}. limits: {criterion: largest value allowed}; a breach removes the option.
    weights apply to 1-5 scores. Returns (removed, {name: score})."""
    removed = {o: [c for c, top in limits.items() if v[c] > top] for o, v in options.items()}
    total = sum(weights.values())
    return ({o: c for o, c in removed.items() if c},
            {o: round(sum(w * v[c] for c, w in weights.items()) / total, 2) for o, v in options.items() if not removed[o]})
