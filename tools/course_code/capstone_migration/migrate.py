"""Capstone 4 core: plan a Hadoop-to-lakehouse migration in waves and validate migrated tables.

Part 1 classifies an inventory of Hive datasets (retire, lift, refactor) and compares wave plans
by months, reverse-sync bridges and dual-run storage. Part 2 compares a source table with its
migrated copy using counts, exact decimal sums, null counts, ranges and column checksums.
Inventory and rows are generated and fictional.
"""
import hashlib
import random
from decimal import Decimal

TEAMS = ['finance', 'marketing', 'supply']
CAPACITY = 6            # datasets the migration team can move per month
DUAL_RUN_COST = 0.6     # thousand per TB-month kept in both platforms
BRIDGE_COST = 15.0      # thousand to build and run one reverse-sync bridge (cloud back to Hadoop)


def inventory(seed=41):
    rnd = random.Random(seed)
    items = []
    for layer, prefix, n in (('raw', 'r', 12), ('staged', 's', 12), ('mart', 'm', 12)):
        for i in range(n):
            name = f'{prefix}{i:02d}'
            if layer == 'raw':
                deps = []
            elif layer == 'staged':
                deps = sorted(rnd.sample([f'r{j:02d}' for j in range(12)], rnd.randint(1, 2)))
            else:
                deps = sorted(rnd.sample([f's{j:02d}' for j in range(12)], rnd.randint(1, 3)))
            items.append(dict(name=name, layer=layer, deps=deps, team=TEAMS[(i + {'raw': 0, 'staged': 1, 'mart': 2}[layer]) % 3],
                              size_tb=round(rnd.uniform(0.2, 12.0) if layer == 'raw' else rnd.uniform(0.1, 4.0), 1),
                              queries_90d=0 if rnd.random() < 0.17 else rnd.randint(5, 900),
                              udfs=rnd.choices([0, 1, 2, 4], weights=[55, 25, 12, 8])[0]))
    return items


def consumers(items):
    out = {i['name']: [] for i in items}
    for i in items:
        for d in i['deps']:
            out[d].append(i['name'])
    return out


def classify(items):
    """retire: unused for 90 days and nothing live reads it; refactor: 2+ UDFs; otherwise lift."""
    cons = consumers(items)
    status = {}
    # marts first so that upstream retirement sees retired consumers
    for i in sorted(items, key=lambda x: {'mart': 0, 'staged': 1, 'raw': 2}[x['layer']]):
        live = [c for c in cons[i['name']] if status.get(c) != 'retire']
        if i['queries_90d'] == 0 and not live:
            status[i['name']] = 'retire'
        else:
            status[i['name']] = 'refactor' if i['udfs'] >= 2 else 'lift'
    return status


def plan(items, status, order):
    """Assign months by a priority order with CAPACITY per month; refactors count double."""
    month, used, when = 1, 0, {}
    for i in sorted((x for x in items if status[x['name']] != 'retire'), key=order):
        cost = 2 if status[i['name']] == 'refactor' else 1
        if used + cost > CAPACITY:
            month, used = month + 1, 0
        when[i['name']] = month
        used += cost
    return when


def evaluate(items, status, when):
    by = {i['name']: i for i in items}
    cons = consumers(items)
    bridges = sum(1 for i in items if i['name'] in when for d in i['deps']
                  if d in when and when[i['name']] < when[d])
    dual = 0.0
    for name, m in when.items():
        last = max([when[c] for c in cons[name] if c in when] + [m])
        dual += by[name]['size_tb'] * (last - m + 1)   # at least the validation month in both
    months = max(when.values())
    first_mart = min(m for n, m in when.items() if by[n]['layer'] == 'mart')
    cost = round(dual * DUAL_RUN_COST + bridges * BRIDGE_COST, 1)
    return dict(months=months, bridges=bridges, dual_tb_months=round(dual, 1), cost=cost, first_mart=first_mart)


STRATEGIES = {
    'by team': lambda i: (TEAMS.index(i['team']), i['name']),
    'biggest first': lambda i: (-i['size_tb'], i['name']),
    'by dependency layer': lambda i: ({'raw': 0, 'staged': 1, 'mart': 2}[i['layer']], i['name']),
}


# ---------- part 2: validation ----------

def source_rows(n=5000, seed=43):
    rnd = random.Random(seed)
    rows = []
    for k in range(n):
        ts = 1_793_491_200 + rnd.randrange(0, 31 * 86400)  # December 2026, seconds
        amount = Decimal(rnd.randrange(100, 500000)) / 100
        country = '' if rnd.random() < 0.02 else rnd.choice(['UK', 'DE', 'FR', 'IN'])
        rows.append(dict(id=k, ts=ts, amount=amount, country=country))
    return rows


def migrated_with_defects(rows):
    """Typical migration defects: a timezone shift, decimals passed through float (scale lost: 12.50 -> 12.5),
    and empty strings turned into NULL."""
    out = []
    for r in rows:
        m = dict(r)
        m['ts'] = r['ts'] - 3600                                   # read as local time, written as UTC
        m['amount'] = Decimal(str(round(float(r['amount']) * 1.0000001, 2)))  # float round trip
        m['country'] = None if r['country'] == '' else r['country']
        out.append(m)
    return out


def checksum(rows, col):
    h = hashlib.sha256()
    for v in sorted(repr(r[col]) for r in rows):
        h.update(v.encode())
    return h.hexdigest()[:12]


def validate(src, dst):
    """Return a list of (check, source value, target value, passed)."""
    checks = [('row count', len(src), len(dst))]
    checks.append(('sum(amount)', sum(r['amount'] for r in src), sum(r['amount'] for r in dst)))
    checks.append(('min(ts)', min(r['ts'] for r in src), min(r['ts'] for r in dst)))
    checks.append(('null country', sum(r['country'] is None for r in src), sum(r['country'] is None for r in dst)))
    checks.append(('empty country', sum(r['country'] == '' for r in src), sum(r['country'] == '' for r in dst)))
    for col in ('id', 'ts', 'amount', 'country'):
        checks.append((f'checksum {col}', checksum(src, col), checksum(dst, col)))
    return [(name, a, b, a == b) for name, a, b in checks]
