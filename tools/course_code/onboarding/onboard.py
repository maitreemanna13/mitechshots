"""Onboard a source from one metadata row: find a reader, profile a sample, propose column metadata, load, keep state."""
from connectors import REGISTRY


def guess(values):
    present = [v for v in values if v not in (None, '')]
    ints = sum(1 for v in present if isinstance(v, int) or (isinstance(v, str) and v.lstrip('-').isdigit()))
    if present and ints == len(present):
        return 'integer', None
    if present and ints / len(present) >= 0.8:
        return 'text', f'{round(100 * ints / len(present))}% look like integers: check before deciding'
    return 'text', None


def profile(rows):
    cols = list(rows[0]) if rows else []
    out = []
    for c in cols:
        values = [r.get(c) for r in rows]
        kind, note = guess(values)
        nulls = sum(v in (None, '') for v in values)
        key = nulls == 0 and len(set(values)) == len(values)
        out.append({'column': c, 'type': kind, 'nulls': nulls, 'candidate_key': key, 'note': note})
    return out


def onboard(meta, make_reader, state=None):
    if meta['kind'] not in REGISTRY:
        raise ValueError(f"no reader for kind '{meta['kind']}'; known kinds: {', '.join(sorted(REGISTRY))}")
    reader = make_reader()
    rows, new_state = reader.read(state or {})
    return rows, new_state, profile(rows)
