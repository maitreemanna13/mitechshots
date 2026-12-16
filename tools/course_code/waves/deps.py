"""Dependency discovery and migration waves.

Lineage comes from two places: the ETL scripts (what writes what) and the query logs (who reads what). Scripts alone
miss readers outside the ETL, such as reports and extracts. Cycles (strongly connected components) must move together;
waves follow dependency order and respect a size limit. Everything here is illustrative (Calder Mutual is fictional).
"""
import re

SCRIPTS = {
    'stg_claims': 'INSERT INTO stg.claims SELECT * FROM src.claims_raw WHERE load_date = :d',
    'stg_policy': 'INSERT INTO stg.policy SELECT * FROM src.policy_raw',
    'stg_customer': 'INSERT INTO stg.customer SELECT * FROM src.customer_raw',
    'dim_customer': 'MERGE INTO dw.dim_customer USING stg.customer s ON (...)',
    'dim_policy': 'INSERT INTO dw.dim_policy SELECT p.*, c.sk FROM stg.policy p JOIN dw.dim_customer c ON ...',
    'fact_claims': 'INSERT INTO dw.fact_claims SELECT ... FROM stg.claims c JOIN dw.dim_policy p ON ... '
                   'LEFT JOIN dw.claims_adjust a ON ...',
    'claims_adjust': 'INSERT INTO dw.claims_adjust SELECT ... FROM dw.fact_claims f JOIN ref.adjust_rules r ON ...',
    'mart_claims': 'INSERT INTO mart.claims_monthly SELECT ... FROM dw.fact_claims f JOIN dw.dim_policy p ON ...',
    'mart_finance': 'INSERT INTO mart.finance SELECT ... FROM dw.fact_claims f JOIN src.ledger_raw l ON ...',
    'mart_risk': 'INSERT INTO mart.risk SELECT ... FROM mart.claims_monthly m JOIN dw.dim_customer c ON ...',
}

# (reader, table) pairs from 90 days of query logs; readers are reports, extracts and people
QUERY_LOG = [
    ('board pack', 'mart.finance'), ('board pack', 'mart.risk'),
    ('actuarial extract', 'dw.fact_claims'), ('actuarial extract', 'stg.policy'),
    ('finance spreadsheet', 'mart.finance'), ('claims dashboard', 'mart.claims_monthly'),
]

SIZE_GB = {
    'src.claims_raw': 18000, 'src.policy_raw': 4000, 'src.customer_raw': 2500, 'src.ledger_raw': 6000,
    'ref.adjust_rules': 1, 'stg.claims': 15000, 'stg.policy': 3500, 'stg.customer': 2000,
    'dw.dim_customer': 1500, 'dw.dim_policy': 2500, 'dw.fact_claims': 30000, 'dw.claims_adjust': 800,
    'mart.claims_monthly': 300, 'mart.finance': 400, 'mart.risk': 200,
}

_TARGET = re.compile(r'\b(?:INSERT\s+INTO|MERGE\s+INTO)\s+([a-z_]+\.[a-z_]+)', re.I)
_SOURCE = re.compile(r'\b(?:FROM|JOIN|USING)\s+([a-z_]+\.[a-z_]+)', re.I)


def parse(sql):
    """Returns (target, sources) from one script. Real parsers handle CTEs, views and dynamic SQL; this does not."""
    target = _TARGET.search(sql).group(1).lower()
    sources = sorted({s.lower() for s in _SOURCE.findall(sql)} - {target})
    return target, sources


def lineage(scripts=SCRIPTS):
    """Edges upstream table -> downstream table."""
    edges = set()
    for sql in scripts.values():
        target, sources = parse(sql)
        edges |= {(s, target) for s in sources}
    return edges


def nodes(edges):
    return sorted({n for e in edges for n in e})


def scc(edges):
    """Tarjan's algorithm. Returns components (sorted lists), each a group that must migrate together."""
    graph = {n: [] for n in nodes(edges)}
    for a, b in sorted(edges):
        graph[a].append(b)
    index, low, stack, on, out = {}, {}, [], set(), []

    def visit(v):
        index[v] = low[v] = len(index)
        stack.append(v)
        on.add(v)
        for w in graph[v]:
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            out.append(sorted(comp))

    for v in graph:
        if v not in index:
            visit(v)
    return sorted(out)


def condense(edges):
    """Groups and edges between groups (a DAG)."""
    groups = scc(edges)
    of = {n: i for i, g in enumerate(groups) for n in g}
    dag = {(of[a], of[b]) for a, b in edges if of[a] != of[b]}
    return groups, of, dag


def topo(n, dag):
    """Kahn's algorithm with the lowest index first, so the order is deterministic."""
    indeg = [0] * n
    for _, b in dag:
        indeg[b] += 1
    ready, order = sorted(i for i in range(n) if indeg[i] == 0), []
    while ready:
        i = ready.pop(0)
        order.append(i)
        for a, b in sorted(dag):
            if a == i:
                indeg[b] -= 1
                if indeg[b] == 0:
                    ready.append(b)
                    ready.sort()
    if len(order) != n:
        raise ValueError('cycle left after condensation')
    return order


def waves(edges, limit_gb, size=SIZE_GB):
    """Places each group in the earliest wave that is not before any upstream group's wave and has room.
    Returns a list of waves, each a list of groups."""
    groups, _, dag = condense(edges)
    wave_of, load = {}, []
    for g in topo(len(groups), dag):
        gb = sum(size[n] for n in groups[g])
        if gb > limit_gb:
            raise ValueError(f'group {groups[g]} ({gb} GB) exceeds the wave limit; split it or raise the limit')
        w = max([wave_of[a] for a, b in dag if b == g], default=0)
        while w < len(load) and load[w] + gb > limit_gb:
            w += 1
        if w == len(load):
            load.append(0)
        load[w] += gb
        wave_of[g] = w
    return [[groups[g] for g in sorted(wave_of) if wave_of[g] == w] for w in range(len(load))], load


def repoint(plan, log=QUERY_LOG):
    """Readers can move once every table they read has migrated: the latest wave among those tables."""
    where = {n: w for w, gs in enumerate(plan) for g in gs for n in g}
    readers = {}
    for reader, table in log:
        readers.setdefault(reader, set()).add(table)
    return {r: (max(where[t] for t in ts), sorted(ts)) for r, ts in sorted(readers.items())}


def hidden_contracts(edges, log=QUERY_LOG):
    """Reads from outside the ETL of tables that the scripts treat as intermediate (they feed other tables).
    These are undocumented contracts: changing or retiring such a table breaks someone."""
    feeds = {a for a, _ in edges}
    return sorted((r, t) for r, t in log if t in feeds)
