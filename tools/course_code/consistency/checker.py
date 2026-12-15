"""Check small histories of one register against two consistency models by brute force.
An operation is (client, kind, value, start, end); kind is 'w' or 'r'. Fine for a handful of operations only."""
from itertools import permutations


def _legal(order):
    current = None
    for _, kind, value, _, _ in order:
        if kind == 'w':
            current = value
        elif value != current:
            return False
    return True


def _respects(order, before):
    pos = {op: i for i, op in enumerate(order)}
    return all(pos[a] < pos[b] for a, b in before)


def linearizable(history):
    """Some legal order exists that respects real time: if a ends before b starts, a comes first."""
    before = [(a, b) for a in history for b in history if a[4] < b[3]]
    return any(_legal(o) and _respects(o, before) for o in permutations(history))


def sequential(history):
    """Some legal order exists that respects each client's own order (real time between clients is ignored)."""
    before = [(a, b) for a in history for b in history if a[0] == b[0] and a[4] < b[3]]
    return any(_legal(o) and _respects(o, before) for o in permutations(history))


HISTORIES = {
    'H1 read overlaps the write': [('c1', 'w', 1, 0, 3), ('c2', 'r', 1, 1, 2), ('c2', 'r', 1, 4, 5)],
    'H2 stale read after a finished write': [('c1', 'w', 1, 0, 1), ('c1', 'w', 2, 2, 3), ('c2', 'r', 1, 4, 5)],
    'H3 reads go backwards': [('c1', 'w', 1, 0, 1), ('c1', 'w', 2, 2, 3), ('c2', 'r', 2, 4, 5), ('c2', 'r', 1, 6, 7)],
}
