"""Requirements as data: check that each one is measurable, derive design decisions from them with explicit rules,
and trace every requirement to the components that meet it. Calder Mutual is fictional."""
import re

VAGUE = ['fast', 'real-time', 'realtime', 'scalable', 'secure', 'quickly', 'robust', 'easy', 'asap', 'big']

REQUIREMENTS = [
    {'id': 'R1', 'kind': 'volume', 'text': 'Ingest claim and policy events', 'target': 40, 'unit': 'GB/day', 'owner': 'claims ops'},
    {'id': 'R2', 'kind': 'latency', 'text': 'Fraud scores visible after a claim event', 'target': 60, 'unit': 's', 'owner': 'fraud team'},
    {'id': 'R3', 'kind': 'freshness', 'text': 'Finance dashboard data age', 'target': 24, 'unit': 'h', 'owner': 'finance'},
    {'id': 'R4', 'kind': 'retention', 'text': 'Keep claim history', 'target': 10, 'unit': 'years', 'owner': 'compliance'},
    {'id': 'R5', 'kind': 'privacy', 'text': 'Personal data masked for analysts', 'target': None, 'unit': None, 'owner': 'DPO'},
    {'id': 'R6', 'kind': 'availability', 'text': 'Claims API available', 'target': 99.9, 'unit': '%/30d', 'owner': 'claims ops'},
    {'id': 'R7', 'kind': 'latency', 'text': 'Reports must be fast', 'target': None, 'unit': None, 'owner': None},
    {'id': 'R8', 'kind': 'recovery', 'text': 'Data loss after a regional outage', 'target': 15, 'unit': 'min', 'owner': 'risk'},
]


def problems(req):
    """Return reasons a requirement cannot be designed against yet."""
    out = []
    words = re.findall(r'[a-z-]+', req['text'].lower())
    vague = [w for w in words if w in VAGUE]
    if vague and req['target'] is None:
        out.append(f'vague word(s) {vague} with no number')
    if req['kind'] not in ('privacy',) and req['target'] is None:
        out.append('no measurable target')
    if req['target'] is not None and not req['unit']:
        out.append('target without a unit')
    if not req['owner']:
        out.append('no owner to confirm it')
    return out


RULES = [
    # (description, condition on a requirement, decision)
    ('latency under 5 minutes needs a streaming path', lambda r: r['kind'] == 'latency' and r['unit'] == 's' and r['target'] is not None and r['target'] < 300, 'streaming path (event log + stream processor)'),
    ('freshness of hours allows batch', lambda r: r['kind'] == 'freshness' and r['unit'] == 'h' and r['target'] >= 1, 'scheduled batch into the warehouse'),
    ('retention over 7 years needs a cheap archive tier', lambda r: r['kind'] == 'retention' and r['unit'] == 'years' and r['target'] > 7, 'archive storage tier with lifecycle rules'),
    ('privacy needs masking and access control', lambda r: r['kind'] == 'privacy', 'masking policies + role-based access'),
    ('RPO of minutes across regions needs async replication', lambda r: r['kind'] == 'recovery' and r['unit'] == 'min' and r['target'] is not None, 'cross-region asynchronous replication'),
    ('availability of 99.9% or more needs multi-zone redundancy', lambda r: r['kind'] == 'availability' and r['target'] is not None and r['target'] >= 99.9, 'multi-zone deployment'),
]


def decisions(reqs):
    out = []
    for r in reqs:
        if problems(r):
            continue
        for desc, cond, decision in RULES:
            if cond(r):
                out.append((r['id'], decision, desc))
    return out


def trace(reqs, components):
    """components: name -> list of requirement ids it serves. Return unmet ids and components serving nothing."""
    served = {rid for ids in components.values() for rid in ids}
    unmet = [r['id'] for r in reqs if r['id'] not in served]
    orphans = [c for c, ids in components.items() if not ids]
    return unmet, orphans
