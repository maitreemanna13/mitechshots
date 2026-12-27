"""Multi-agent DataOps case study: a month of operations events handled by four designs. Standard library only.

Root causes produce one or more correlated events (an upstream outage fails several downstream jobs and freshness
checks). Designs are compared on correct resolution, wrong actions, duplicate work, human time and tokens.
Agent accuracies are modelled probabilities, seeded, so every run gives the same numbers.
"""
import random

# root type: (event kinds, fan-out range, correct action, risk, monthly count)
ROOTS = {
    'upstream_outage': (('pipeline', 'quality'), (3, 8), 'wait_and_notify', 'low', 20),
    'schema_drift': (('pipeline',), (1, 3), 'add_cast_rule', 'medium', 35),
    'bad_batch': (('quality',), (2, 4), 'quarantine_batch', 'medium', 40),
    'cost_spike': (('cost',), (1, 2), 'resize_cluster', 'high', 15),
    'access_request': (('access',), (1, 1), 'route_to_owner', 'low', 55),
    'novel': (('pipeline', 'quality', 'cost'), (1, 3), 'escalate', 'none', 15),
}
SPECIALIST = {'pipeline': {'wait_and_notify', 'add_cast_rule'}, 'quality': {'quarantine_batch', 'wait_and_notify'},
              'cost': {'resize_cluster'}, 'access': {'route_to_owner'}}
MINUTES = {'approval': 3, 'escalation': 20, 'cleanup': 60, 'duplicate': 4, 'manual_root': 35, 'manual_event': 5}
ACTION_RISK = {'wait_and_notify': 'low', 'route_to_owner': 'low', 'add_cast_rule': 'medium', 'quarantine_batch': 'medium',
               'rerun_job': 'medium', 'resize_cluster': 'high'}
APPROVER_CATCH = 0.5          # share of wrong actions a busy approver rejects
TOKENS = {'generalist': 30_000, 'router': 3_000, 'specialist': 12_000, 'correlator': 2_000, 'verifier': 6_000}


def make_month(seed=11):
    rnd = random.Random(seed)
    roots, events = [], []
    for rtype, (kinds, (lo, hi), action, risk, count) in ROOTS.items():
        for _ in range(count):
            rid = len(roots)
            roots.append({'id': rid, 'type': rtype, 'action': action, 'risk': risk})
            for _ in range(rnd.randint(lo, hi)):
                events.append({'root': rid, 'kind': rnd.choice(kinds)})
    rnd.shuffle(events)
    for i, ev in enumerate(events):
        ev['i'] = i
    return roots, events


DESIGNS = {
    # name: generalist?, router accuracy, correlator recall, verifier catch rate
    'single generalist agent': dict(generalist=True, router=1.0, correlate=0.0, verify=0.0),
    'supervisor + 4 specialists': dict(generalist=False, router=0.95, correlate=0.0, verify=0.0),
    '+ incident correlator': dict(generalist=False, router=0.95, correlate=0.9, verify=0.0),
    '+ verifier and risk approvals': dict(generalist=False, router=0.95, correlate=0.9, verify=0.7),
}


def choose(root, kind, cfg, rnd, down=()):
    """Return (action, tokens) for one handling of a root cause."""
    right = root['action']
    if cfg['generalist']:
        tokens = TOKENS['generalist']
        if root['type'] == 'novel':
            return ('escalate' if rnd.random() < 0.6 else 'rerun_job'), tokens
        return (right if rnd.random() < 0.78 else 'rerun_job'), tokens
    tokens = TOKENS['router'] + TOKENS['specialist']
    target = kind if rnd.random() < cfg['router'] else rnd.choice([k for k in SPECIALIST if k != kind])
    if target in down:
        return 'escalate', TOKENS['router']                      # fallback: a down specialist means hand over
    if root['type'] == 'novel':
        return ('escalate' if rnd.random() < 0.85 else 'rerun_job'), tokens
    if right not in SPECIALIST[target]:                          # misrouted: the specialist lacks the right tool
        return ('escalate' if rnd.random() < 0.8 else 'rerun_job'), tokens
    return (right if rnd.random() < 0.92 else 'rerun_job'), tokens


def run(design, seed=11, router=None, down=(), down_share=0.0):
    cfg = dict(DESIGNS[design])
    if router is not None:
        cfg['router'] = router
    roots, events = make_month(seed)
    rnd = random.Random(seed + 1)
    # group events into handled incidents
    handled = []
    seen = {}
    for ev in events:
        if cfg['correlate'] and ev['root'] in seen and rnd.random() < cfg['correlate']:
            continue                                             # merged into the open incident
        seen[ev['root']] = True
        handled.append(ev)
    m = dict(resolved=0, wrong=0, duplicates=0, escalations=0, approvals=0, tokens=len(events) * TOKENS['correlator'] * (cfg['correlate'] > 0))
    outcome = {}
    for ev in handled:
        root = roots[ev['root']]
        rnd = random.Random(seed * 100_003 + ev['i'])            # one stream per event: designs differ only by logic
        is_down = rnd.random() < down_share and bool(down)
        action, tokens = choose(root, ev['kind'], cfg, rnd, down if is_down else ())
        m['tokens'] += tokens
        if action != 'escalate' and cfg['verify']:
            m['tokens'] += TOKENS['verifier']
            if action != root['action'] and rnd.random() < cfg['verify']:
                action = 'escalate'                              # the verifier blocks it and hands over
        risk = ACTION_RISK.get(action, 'none')
        if risk == 'high' or (cfg['verify'] and risk == 'medium'):
            m['approvals'] += 1
            if action != root['action'] and rnd.random() < APPROVER_CATCH:
                action = 'escalate'                              # the approver rejects it
        prev = outcome.get(root['id'])
        if prev is not None:
            m['duplicates'] += 1
        if action == 'escalate':
            m['escalations'] += 1
        elif action != root['action']:
            m['wrong'] += 1
        outcome.setdefault(root['id'], []).append(action)
    for root in roots:
        acts = outcome.get(root['id'], [])
        if root['action'] in acts and all(a in (root['action'], 'escalate') for a in acts):
            m['resolved'] += 1
    m['roots'], m['events'], m['handled'] = len(roots), len(events), len(handled)
    m['human_hours'] = (m['approvals'] * MINUTES['approval'] + m['escalations'] * MINUTES['escalation']
                        + m['wrong'] * MINUTES['cleanup'] + m['duplicates'] * MINUTES['duplicate']) / 60
    return m


def manual_hours(seed=11):
    roots, events = make_month(seed)
    return (len(roots) * MINUTES['manual_root'] + (len(events) - len(roots)) * MINUTES['manual_event']) / 60
