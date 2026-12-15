"""Checks that a platform can run for every contract: rows, batches, proposed changes and meaning."""
import re

TYPES = {'str': str, 'int': int}


def row_problems(row, contract, seen):
    out = []
    for name, f in contract['fields'].items():
        v = row.get(name)
        if v is None:
            if f['required']:
                out.append(f'{name} missing')
            continue
        if type(v) is not TYPES[f['type']]:
            out.append(f'{name} is {type(v).__name__}, expected {f["type"]}')
            continue
        if 'min' in f and v < f['min']:
            out.append(f'{name} below {f["min"]}')
        if 'allowed' in f and v not in f['allowed']:
            out.append(f'{name} {v!r} not allowed')
        if 'pattern' in f and not re.fullmatch(f['pattern'], v):
            out.append(f'{name} does not match')
        if f.get('unique'):
            if v in seen.setdefault(name, set()):
                out.append(f'{name} {v} repeated')
            seen[name].add(v)
    unknown = sorted(set(row) - set(contract['fields']))
    return out + [f'unknown field {u}' for u in unknown]


def check_batch(rows, contract, hours_old):
    """Row problems go to quarantine. Problems with the batch as a whole stop it."""
    seen, good, quarantine = {}, [], []
    for r in rows:
        p = row_problems(r, contract, seen)
        (quarantine.append((r['order_id'], p)) if p else good.append(r))
    b = contract['batch']
    stop = []
    if not b['min_rows'] <= len(rows) <= b['max_rows']:
        stop.append(f'{len(rows)} rows, expected {b["min_rows"]} to {b["max_rows"]}')
    if hours_old > b['fresh_hours']:
        stop.append(f'{hours_old} hours old, promised {b["fresh_hours"]}')
    if len(quarantine) > len(rows) // 2:
        stop.append(f'{len(quarantine)} of {len(rows)} rows broken')
    return good, quarantine, stop


def compare(old, new, consumers):
    """Classify each difference between two versions, and name the consumers it touches."""
    found = []
    of, nf = old['fields'], new['fields']
    for name in sorted(set(of) | set(nf)):
        a, b = of.get(name), nf.get(name)
        if a and not b:
            kind, what = 'breaking', 'field removed'
        elif b and not a:
            kind, what = ('breaking', 'new required field') if b['required'] else ('safe', 'new optional field')
        elif a['type'] != b['type']:
            kind, what = 'breaking', f'type {a["type"]} to {b["type"]}'
        elif set(b.get('allowed', [])) - set(a.get('allowed', [])) and a.get('allowed'):
            kind, what = 'notice', 'new allowed values ' + ', '.join(sorted(set(b['allowed']) - set(a['allowed'])))
        elif set(a.get('allowed', [])) - set(b.get('allowed', [])):
            kind, what = 'safe', 'fewer allowed values'
        elif a['required'] != b['required']:
            kind, what = ('safe', 'now always filled') if b['required'] else ('breaking', 'may now be empty')
        elif a.get('meaning') != b.get('meaning'):
            kind, what = 'breaking', 'meaning changed'
        else:
            continue
        who = sorted(c for c, used in consumers.items() if name in used) if kind != 'safe' else []
        found.append((name, kind, what, who))
    return found


def needed_version(old_version, changes):
    major, minor = map(int, old_version.split('.'))
    if any(k == 'breaking' for _, k, _, _ in changes):
        return f'{major + 1}.0'
    return f'{major}.{minor + 1}' if changes else old_version


def drift(today, history, limit_pct):
    """Schema checks cannot see a change of meaning. A comparison with earlier days can."""
    avg = sum(history) / len(history)
    pct = round((today - avg) * 100 / avg, 1)
    return pct, abs(pct) > limit_pct
