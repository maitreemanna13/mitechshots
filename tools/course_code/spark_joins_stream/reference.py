"""The same left outer join computed in batch over all the data, as a reference for the streaming result."""


def minutes(hhmm):
    h, m = hhmm.split(':')
    return int(h) * 60 + int(m)


def left_outer(auths, captures, within=10):
    """auths: (auth_id, card, 'HH:MM'); captures: (auth_id, amount, 'HH:MM'). Returns sorted output lines in the
    lab's format."""
    out = []
    for a_id, _, at in auths:
        matches = [(amt, ct) for c_id, amt, ct in captures
                   if c_id == a_id and minutes(at) <= minutes(ct) <= minutes(at) + within]
        if matches:
            out += [f'{a_id} {at} -> captured {amt} at {ct}' for amt, ct in matches]
        else:
            out.append(f'{a_id} {at} -> NO CAPTURE')
    return sorted(out)
