"""Four classic anomalies, each as a fixed interleaving of two transactions. Each returns (anomaly?, note);
the note says whether it was avoided by an abort, by a snapshot, or only by luck."""
from engine import Abort, Store


def dirty_read(level):
    s = Store({'claim_7': 'open'})
    t1, t2 = s.begin(level), s.begin(level)
    s.write(t1, 'claim_7', 'paid')                 # not committed yet
    seen = s.read(t2, 'claim_7')
    s.abort(t1)                                    # the payment is rolled back
    return seen == 'paid', f'T2 saw {seen!r}; T1 rolled back'


def non_repeatable(level):
    s = Store({'reserve': 100})
    t1, t2 = s.begin(level), s.begin(level)
    first = s.read(t1, 'reserve')
    s.write(t2, 'reserve', 150)
    s.commit(t2)
    second = s.read(t1, 'reserve')
    return first != second, f'T1 read {first} then {second}'


def lost_update(level):
    s = Store({'reserve': 100})
    t1, t2 = s.begin(level), s.begin(level)
    a, b = s.read(t1, 'reserve'), s.read(t2, 'reserve')
    s.write(t1, 'reserve', a + 10)
    s.write(t2, 'reserve', b + 20)
    s.commit(t1)
    try:
        s.commit(t2)
    except Abort as e:
        return False, f'T2 aborted ({e}); final {s.value("reserve")}'
    return s.value('reserve') != 130, f'final {s.value("reserve")}, expected 130'


def write_skew(level):
    """Rule: at least one senior adjuster must stay on call."""
    s = Store({'alice': True, 'bob': True})
    t1, t2 = s.begin(level), s.begin(level)
    if s.read(t1, 'alice') + s.read(t1, 'bob') >= 2:
        s.write(t1, 'alice', False)
    if s.read(t2, 'alice') + s.read(t2, 'bob') >= 2:
        s.write(t2, 'bob', False)
    else:
        s.commit(t1)
        return False, "T2 saw T1's uncommitted change (itself a dirty read) and skipped its update"
    s.commit(t1)
    try:
        s.commit(t2)
    except Abort as e:
        return False, f'T2 aborted ({e})'
    on_call = s.value('alice') + s.value('bob')
    return on_call == 0, f'{on_call} on call'


ANOMALIES = [('dirty read', dirty_read), ('non-repeatable read', non_repeatable), ('lost update', lost_update),
             ('write skew', write_skew)]
