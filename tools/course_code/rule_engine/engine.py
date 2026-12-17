"""A tiny rule engine that reads two declarative formats into one check model.

The formats imitate Great Expectations 1.x expectation suites (JSON) and SodaCL checks (YAML). This is a teaching
engine on the standard library: it supports only the checks used here and a small YAML subset. Real projects use
the tools themselves; their code appears in the chapter as untested snippets.
"""
import json
import random
import re
from collections import Counter
from dataclasses import dataclass, field


@dataclass
class Check:
    name: str
    column: str | None
    kind: str                   # row_count, not_null, unique, in_set, regex, between
    params: dict = field(default_factory=dict)
    mostly: float = 1.0         # share of rows that must pass
    severity: str = 'fail'


def row_ok(check, v):
    p = check.params
    if check.kind == 'not_null':
        return v is not None
    if v is None:
        return True             # other checks ignore nulls, as both tools do by default
    if check.kind == 'in_set':
        return v in p['values']
    if check.kind == 'regex':
        return re.search(p['regex'], v) is not None
    if check.kind == 'between':
        return p['min'] <= v <= p['max']
    raise ValueError(check.kind)


def run(check, rows):
    """Return (passed, observed, failing row indexes, sample bad values)."""
    if check.kind == 'row_count':
        n = len(rows)
        return check.params['min'] <= n <= check.params['max'], n, [], []
    vals = [r.get(check.column) for r in rows]
    if check.kind == 'unique':
        counts = Counter(v for v in vals if v is not None)
        bad = [i for i, v in enumerate(vals) if v is not None and counts[v] > 1]
    else:
        bad = [i for i, v in enumerate(vals) if not row_ok(check, v)]
    share_ok = 1 - len(bad) / len(rows)
    sample = sorted({repr(vals[i]) for i in bad})[:3]
    return share_ok >= check.mostly, share_ok, bad, sample


# ---------------------------------------------------------------- Great Expectations style
GE_KINDS = {'expect_column_values_to_not_be_null': 'not_null', 'expect_column_values_to_be_unique': 'unique',
            'expect_column_values_to_be_in_set': 'in_set', 'expect_column_values_to_match_regex': 'regex',
            'expect_column_values_to_be_between': 'between', 'expect_table_row_count_to_be_between': 'row_count'}


def from_ge(text):
    checks = []
    for e in json.loads(text)['expectations']:
        kw, kind = e['kwargs'], GE_KINDS[e['type']]
        params = {'values': set(kw['value_set'])} if kind == 'in_set' else {'regex': kw['regex']} if kind == 'regex' else \
            {'min': kw['min_value'], 'max': kw['max_value']} if kind in ('between', 'row_count') else {}
        checks.append(Check(e['type'].replace('expect_', ''), kw.get('column'), kind, params, kw.get('mostly', 1.0),
                            e.get('meta', {}).get('severity', 'fail')))
    return checks


# ---------------------------------------------------------------- SodaCL style (subset)
SODA = [
    (r'row_count between (\d+) and (\d+)', lambda m, o: Check(m.group(0), None, 'row_count', {'min': int(m[1]), 'max': int(m[2])})),
    (r'missing_count\((\w+)\) = 0', lambda m, o: Check(m.group(0), m[1], 'not_null')),
    (r'duplicate_count\((\w+)\) = 0', lambda m, o: Check(m.group(0), m[1], 'unique')),
    (r'missing_percent\((\w+)\) < ([\d.]+)%', lambda m, o: Check(m.group(0), m[1], 'not_null', {}, 1 - float(m[2]) / 100)),
    (r'invalid_percent\((\w+)\) < ([\d.]+)%', lambda m, o: Check(m.group(0), m[1], *valid(o), 1 - float(m[2]) / 100)),
    (r'invalid_count\((\w+)\)(?: = 0)?', lambda m, o: Check(m.group(0), m[1], *valid(o), 1.0, 'warn' if 'warn' in o else 'fail')),
]


def valid(opts):
    if 'valid values' in opts:
        return 'in_set', {'values': set(v.strip() for v in opts['valid values'].strip('[]').split(','))}
    if 'valid regex' in opts:
        return 'regex', {'regex': opts['valid regex']}
    return 'between', {'min': float(opts['valid min']), 'max': float(opts['valid max'])}


def from_soda(text):
    """Parse '  - check' lines with optional indented 'key: value' options."""
    items = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith('#') or line.startswith('checks for'):
            continue
        if line.startswith('  - '):
            items.append([line[4:].rstrip(':'), {}])
        else:
            k, v = line.strip().split(':', 1)
            items[-1][1][k] = v.strip()
    checks = []
    for text_, opts in items:
        for pat, make in SODA:
            m = re.fullmatch(pat, text_)
            if m:
                checks.append(make(m, opts))
                break
        else:
            raise ValueError(f'unsupported check: {text_}')
    return checks


# ---------------------------------------------------------------- data and actions
def generate(n=10_000, seed=3):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        r = {'txn_id': f'T{i:07d}', 'account_id': f'AC{rng.randrange(10**7, 10**8)}',
             'amount': round(rng.lognormvariate(3.4, 1.1), 2), 'currency': rng.choices(['GBP', 'EUR', 'USD'], [80, 15, 5])[0],
             'channel': rng.choice(['card', 'online', 'branch', 'mobile'])}
        u = rng.random()
        if u < 0.035:
            r['channel'] = None
        elif u < 0.042:
            r['currency'] = rng.choice(['gbp', 'GBP ', 'XXX'])
        elif u < 0.047:
            r['account_id'] = r['account_id'].lower()
        elif u < 0.0475:
            r['amount'] = r['amount'] * 1000
        rows.append(r)
        if rng.random() < 0.002:
            rows.append(dict(r))
    return rows


def gate(results):
    """Batch decision: any failing 'fail' check stops the batch; 'warn' checks only alert."""
    fails = [c.name for c, (ok, *_) in results if not ok and c.severity == 'fail']
    warns = [c.name for c, (ok, *_) in results if not ok and c.severity == 'warn']
    return ('STOP' if fails else 'PUBLISH'), fails, warns


def quarantine(rows, checks):
    """Alternative to stopping: move rows that break a failing 'fail' check to quarantine and publish the rest.
    Checks that passed within their 'mostly' threshold quarantine nothing. For duplicates the first copy is kept."""
    bad = set()
    for c in checks:
        if c.kind == 'row_count' or c.severity != 'fail':
            continue
        ok, _, idx, _ = run(c, rows)
        if ok:
            continue
        if c.kind == 'unique':
            seen = set()
            for i in idx:
                v = rows[i][c.column]
                if v in seen:
                    bad.add(i)
                seen.add(v)
        else:
            bad |= set(idx)
    return [r for i, r in enumerate(rows) if i not in bad], [r for i, r in enumerate(rows) if i in bad]
