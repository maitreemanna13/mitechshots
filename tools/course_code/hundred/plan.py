"""Framework rules applied to every source: readiness, load strategy, rules, schedule and a simulated night."""
import math
from collections import Counter

FULL_BELOW = 1_000_000
SLOTS = 8


def ready(s):
    problems = []
    if not s['owner']:
        problems.append('no owner')
    if not s['key_described']:
        problems.append('key not described')
    return problems


def strategy(s):
    if s['kind'] == 'topic':
        return 'offsets'
    if s['kind'] == 'file':
        return 'full per new file'
    if s['kind'] == 'api':
        return 'incremental by cursor' if s['api_cursor'] else 'full'
    if s['rows'] < FULL_BELOW:
        return 'full'
    if s['updated_at']:
        return 'incremental + look-back' + (' + key compare' if s['hard_deletes'] else '')
    return 'CDC requested'


def rules(s):
    r = ['unique key', 'not null key', 'volume']
    if s['personal']:
        r.append('personal data masked')
    if s['depends_on']:
        r.append('reference to master')
    return r


def group(s):
    return {'topic': 'streaming', 'api': 'hourly'}.get(s['kind'], 'nightly')


def levels(sources):
    ids = {s['id'] for s in sources}
    deps = {s['id']: [d for d in s['depends_on'] if d in ids] for s in sources}
    out, done = [], set()
    while deps:
        lv = sorted(k for k, v in deps.items() if set(v) <= done)
        out.append(lv)
        done.update(lv)
        for k in lv:
            del deps[k]
    return out


def waves(level_sizes, slots=SLOTS):
    return sum(math.ceil(n / slots) for n in level_sizes)


def night(sources, failures):
    """failures: id -> 'transient' (recovers on retry) | 'data' | 'config'. Returns outcome per id."""
    by_id = {s['id']: s for s in sources}
    out = {}
    for lv in levels(sources):
        for i in lv:
            if any(out.get(d) in ('failed', 'blocked') for d in by_id[i]['depends_on'] if d in by_id):
                out[i] = 'blocked'
            elif failures.get(i) in ('data', 'config'):
                out[i] = 'failed'
            else:
                out[i] = 'retried, ok' if failures.get(i) == 'transient' else 'ok'
    return Counter(out.values()), out
