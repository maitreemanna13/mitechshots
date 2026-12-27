"""Human-in-the-loop review policies for agent actions, standard library only.

An agent proposes actions over a working week. Each has a type, a blast radius and the agent's stated confidence.
Whether the action is actually wrong is drawn from a hidden rate that the stated confidence over-states (the agent
is overconfident). Policies decide which actions a person reviews. Reviewers catch wrong actions well when lightly
loaded and worse as their daily load grows.
"""
import random

IMPACT = {'read': 0, 'write_staging': 1, 'write_prod': 5, 'delete': 8, 'grant': 6}
MIX = [('read', 0.40), ('write_staging', 0.30), ('write_prod', 0.18), ('delete', 0.06), ('grant', 0.06)]
REVIEW_MINUTES = 3


def proposals(seed=41, n=500):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        r, acc = rnd.random(), 0
        for kind, p in MIX:
            acc += p
            if r < acc:
                break
        stated = rnd.choice([0.55, 0.65, 0.75, 0.85, 0.95])
        true_ok = stated - 0.12 if stated < 0.9 else stated - 0.06      # overconfidence
        out.append({'id': i, 'kind': kind, 'impact': IMPACT[kind], 'confidence': stated,
                    'wrong': rnd.random() > true_ok})
    return out


def risk(p):
    return p['impact'] * (1 - p['confidence'])


POLICIES = {
    'auto-execute all': lambda p: False,
    'review everything': lambda p: True,
    'rules: prod, delete, grant': lambda p: p['kind'] in ('write_prod', 'delete', 'grant'),
    'risk score >= 0.5': lambda p: risk(p) >= 0.5,
    'risk score >= 1.5': lambda p: risk(p) >= 1.5,
}


def catch_rate(per_reviewer_per_day):
    """Reviewer accuracy falls with load: 95% up to 30 reviews a day, down to 60% at 120 or more."""
    if per_reviewer_per_day <= 30:
        return 0.95
    return max(0.60, 0.95 - (per_reviewer_per_day - 30) * (0.35 / 90))


def evaluate(props, policy, reviewers=2, days=5, seed=3):
    rnd = random.Random(seed)
    reviewed = [p for p in props if policy(p)]
    load = len(reviewed) / (reviewers * days)
    catch = catch_rate(load)
    harm = harm_events = 0
    for p in props:
        if not p['wrong']:
            continue
        if policy(p) and rnd.random() < catch:
            continue
        harm += p['impact']
        harm_events += p['impact'] > 0
    return {'reviews': len(reviewed), 'per_day': load, 'catch': catch, 'harm': harm, 'harm_events': harm_events,
            'hours': len(reviewed) * REVIEW_MINUTES / 60}


def calibration(props):
    rows = {}
    for p in props:
        b = rows.setdefault(p['confidence'], [0, 0])
        b[0] += not p['wrong']
        b[1] += 1
    return {c: v[0] / v[1] for c, v in sorted(rows.items())}


def recalibrated(props):
    """Replace stated confidence with the observed accuracy of its bin (fit on a labelled history)."""
    cal = calibration(props)
    return [dict(p, confidence=cal[p['confidence']]) for p in props]
