"""A primary with two lagging read replicas, and two ways of routing reads.
Ticks and lags are model numbers. Calder Mutual's claims store is fictional."""
WRITES = {0: 1, 10: 2, 20: 3, 30: 4, 40: 5}    # tick -> version written to the primary
LAG = {'R1': 3, 'R2': 8, 'P': 0}


def version(node, tick):
    return max([v for t, v in WRITES.items() if t <= tick - LAG[node]], default=0)


def route(tick, n, token, use_token):
    """Round-robin over replicas; with a token, skip replicas older than the token and fall back to the primary."""
    order = ['R1', 'R2'] if n % 2 == 0 else ['R2', 'R1']
    if not use_token:
        return order[0]
    for node in order:
        if version(node, tick) >= token:
            return node
    return 'P'


def loader(use_token):
    """After each write the loader reads back its own row to check it."""
    misses, primary = 0, 0
    for n, (tick, v) in enumerate(sorted(WRITES.items())):
        node = route(tick + 1, n, v, use_token)
        primary += node == 'P'
        misses += version(node, tick + 1) < v
    return misses, primary


def dashboard(use_token, ticks=50):
    """A dashboard refreshes every tick and remembers the newest version it has shown."""
    backwards, primary, seen = 0, 0, 0
    for t in range(ticks):
        node = route(t, t, seen, use_token)
        primary += node == 'P'
        v = version(node, t)
        backwards += v < seen
        seen = max(seen, v)
    return backwards, primary


def converged(tick):
    return len({version(n, tick) for n in LAG}) == 1
