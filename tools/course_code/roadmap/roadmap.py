"""Multi-year data platform roadmap scheduling and engineering-standards adoption. Standard library only.

Initiatives take a number of quarters on one team, depend on others, and deliver value each quarter after they
finish. Three teams work in parallel for eight quarters. Two ordering strategies are compared. A second part
checks pipelines against engineering standards and simulates adoption with CI checks versus manual review.
"""
import random
import re

INITIATIVES = {   # id: (name, quarters on one team, value per quarter after done, depends on, deadline quarter)
    'I1': ('Data contracts for top 20 sources', 2, 3, (), None),
    'I2': ('Open table format migration', 4, 2, (), None),
    'I3': ('Central catalogue and lineage', 3, 2, ('I2',), None),
    'I4': ('Orchestrator upgrade before end of support', 2, 1, (), 3),
    'I5': ('Self-service semantic layer', 3, 5, ('I3',), None),
    'I6': ('Streaming positions for trading', 3, 4, ('I1',), None),
    'I7': ('Data quality framework', 2, 3, ('I1',), None),
    'I8': ('Decommission Hadoop', 2, 6, ('I2', 'I4'), None),
    'I9': ('ML feature store', 3, 3, ('I5', 'I7'), None),
    'I10': ('Cost guardrails', 1, 2, (), None),
}
TEAMS, QUARTERS = 3, 8


def schedule(priority, extra_deps=None):
    """List scheduling on TEAMS lanes. Returns {id: (start, end)} with quarters numbered from 1; end inclusive."""
    extra_deps = extra_deps or {}
    deps = {i: tuple(v[3]) + tuple(extra_deps.get(i, ())) for i, v in INITIATIVES.items()}
    free_at = [1] * TEAMS
    done, plan = {}, {}
    pending = set(INITIATIVES)
    while pending:
        lane = min(range(TEAMS), key=lambda t: free_at[t])
        q = free_at[lane]
        if q > QUARTERS:
            break
        ready = [i for i in pending if all(d in done and done[d] < q for d in deps[i])]
        if not ready:
            nxt = min((done[d] + 1 for i in pending for d in deps[i] if d in done and done[d] >= q), default=None)
            if nxt is None:
                waiting = [free_at[t] for t in range(TEAMS) if free_at[t] > q]
                nxt = min(waiting) if waiting else QUARTERS + 1
            free_at[lane] = nxt
            continue
        pick = min(ready, key=priority)
        start = q
        end = start + INITIATIVES[pick][1] - 1
        plan[pick] = (start, end)
        done[pick] = end
        free_at[lane] = end + 1
        pending.remove(pick)
    return plan


def value_by_quarter(plan):
    out = []
    for q in range(1, QUARTERS + 1):
        out.append(sum(INITIATIVES[i][2] for i, (_, end) in plan.items() if end < q))
    return out


def deadlines_missed(plan):
    return [i for i, v in INITIATIVES.items() if v[4] is not None and (i not in plan or plan[i][1] > v[4])]


PLATFORM = ('I2', 'I3', 'I4', 'I8')
PLATFORM_FIRST_DEPS = {i: ('I2', 'I3') for i in INITIATIVES if i not in PLATFORM}   # "build the platform, then use cases"


def in_id_order(i):
    return int(i[1:])


def unlocked_value(i):
    """Own value plus value of initiatives that directly depend on it."""
    return INITIATIVES[i][2] + sum(v[2] for v in INITIATIVES.values() if i in v[3])


def value_first(i):
    name, quarters, value, deps, deadline = INITIATIVES[i]
    return (deadline if deadline is not None else 99, -unlocked_value(i) / quarters, i)


# ---------- engineering standards ----------
STANDARDS = {
    'owner tag': lambda p: bool(p['owner']),
    'naming: domain_layer_name': lambda p: re.fullmatch(r'[a-z]+_(bronze|silver|gold)_[a-z0-9_]+', p['name']) is not None,
    'tests on outputs': lambda p: p['tests'] > 0,
    'data contract for source': lambda p: p['contract'],
    'runbook link': lambda p: p['runbook'],
}


def make_pipelines(n=60, seed=31):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        good_name = rnd.random() < 0.55
        out.append({'name': f"{rnd.choice(['sales', 'risk', 'ops'])}_{rnd.choice(['bronze', 'silver', 'gold'])}_feed_{i}" if good_name else f'Job{i}_load',
                    'owner': rnd.random() < 0.7, 'tests': rnd.choice([0, 0, 1, 3]), 'contract': rnd.random() < 0.3,
                    'runbook': rnd.random() < 0.4})
    return out


def compliance(pipes):
    per = {s: sum(check(p) for p in pipes) / len(pipes) for s, check in STANDARDS.items()}
    full = sum(all(check(p) for check in STANDARDS.values()) for p in pipes) / len(pipes)
    return per, full


def fix(p):
    p.update(owner=True, tests=max(p['tests'], 1), contract=True, runbook=True)
    if not STANDARDS['naming: domain_layer_name'](p):
        p['name'] = 'ops_silver_' + re.sub(r'[^a-z0-9_]', '', p['name'].lower())


def adoption(mode, quarters=4, change_rate=0.25, seed=32):
    """Each quarter a share of pipelines change. CI checks block non-compliant changes; manual review catches half."""
    rnd = random.Random(seed)
    pipes = make_pipelines()
    trend = [compliance(pipes)[1]]
    for _ in range(quarters):
        for p in pipes:
            if rnd.random() < change_rate:
                if mode == 'ci checks' or (mode == 'manual review' and rnd.random() < 0.5):
                    fix(p)
        trend.append(compliance(pipes)[1])
    return trend
