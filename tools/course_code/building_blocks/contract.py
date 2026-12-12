"""An architecture building block (ABB) written as a contract that any solution building block (SBB) can be tested against.
The block: a history store. It says what must be true, and names no product."""

EVENTS = [  # (event id, key, valid from, value); e4 arrives late, e2 arrives twice
    ('e1', 'ACC-1', 10, 'active'), ('e2', 'ACC-1', 30, 'closed'), ('e2', 'ACC-1', 30, 'closed'),
    ('e3', 'ACC-2', 5, 'active'), ('e4', 'ACC-1', 20, 'blocked'),
]


def current_value(store):
    return store.current('ACC-1') == 'closed'


def as_of(store):
    return [store.as_of('ACC-1', t) for t in (9, 10, 25, 30)] == [None, 'active', 'blocked', 'closed']


def duplicate_safe(store):
    before = store.rows()
    store.put(*EVENTS[1])
    return store.rows() == before


def erase_one_key(store):
    store.erase('ACC-1')
    return store.current('ACC-1') is None and store.current('ACC-2') == 'active'


REQUIREMENTS = {  # name -> (check, mandatory)
    'current value': (current_value, True),
    'value at any time, late events included': (as_of, True),
    'duplicate events change nothing': (duplicate_safe, True),
    'one key can be erased': (erase_one_key, True),
}


def assess(make_store):
    """{requirement: True/False}. Each check gets a fresh store with the same events."""
    out = {}
    for name, (check, _) in REQUIREMENTS.items():
        store = make_store()
        for e in EVENTS:
            store.put(*e)
        out[name] = check(store)
    return out


def conforms(results):
    return all(ok for name, ok in results.items() if REQUIREMENTS[name][1])
