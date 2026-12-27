"""Capstone assessment: deliverable checklist, weighted rubric and hard gates.

A submission is a dict of deliverable -> score 0..4 (missing deliverables are absent).
Weights sum to 100. Gates are deliverables that must score at least 2 or the
submission fails whatever its total. All data is fictional teaching material.
"""

DELIVERABLES = [
    # (key, title, weight, gate)
    ('problem', 'Problem statement and success measures', 6, True),
    ('requirements', 'Functional and non-functional requirements', 8, True),
    ('architecture', 'Architecture diagram and component choices', 12, True),
    ('adrs', 'Architecture decision records (at least 3)', 10, True),
    ('data_model', 'Data model and contracts', 10, False),
    ('pipeline', 'Working pipeline code', 12, False),
    ('tests', 'Automated tests and data quality checks', 10, False),
    ('security', 'Security, privacy and governance design', 10, True),
    ('cost', 'Cost estimate with ranges', 7, False),
    ('operations', 'Runbook, monitoring and recovery plan', 7, False),
    ('presentation', 'Ten-minute executive presentation', 8, False),
]
WEIGHTS = {k: w for k, _, w, _ in DELIVERABLES}
GATES = [k for k, _, _, g in DELIVERABLES if g]
PASS_SCORE = 65.0
DISTINCTION = 85.0
LEVEL = {0: 'missing', 1: 'weak', 2: 'adequate', 3: 'good', 4: 'excellent'}

SUBMISSIONS = {
    # The code-heavy submission: excellent pipeline, thin on decisions and security.
    'code-first': dict(problem=2, requirements=2, architecture=3, adrs=1, data_model=3, pipeline=4,
                       tests=4, security=1, cost=0, operations=2, presentation=2),
    # The slide-heavy submission: polished documents, little that runs.
    'slides-first': dict(problem=4, requirements=3, architecture=4, adrs=3, data_model=2, pipeline=1,
                         tests=0, security=3, cost=3, operations=1, presentation=4),
    # The balanced submission: nothing dazzling, everything present and defended.
    'balanced': dict(problem=3, requirements=3, architecture=3, adrs=3, data_model=3, pipeline=3,
                     tests=3, security=3, cost=3, operations=3, presentation=3),
}


def weighted(sub):
    """Weighted score out of 100: each deliverable contributes weight * score / 4."""
    return round(sum(WEIGHTS[k] * sub.get(k, 0) / 4 for k in WEIGHTS), 1)


def failed_gates(sub):
    return [k for k in GATES if sub.get(k, 0) < 2]


def grade(sub):
    score = weighted(sub)
    gates = failed_gates(sub)
    if gates:
        return score, 'fail (gate)', gates
    if score >= DISTINCTION:
        return score, 'distinction', gates
    if score >= PASS_SCORE:
        return score, 'pass', gates
    return score, 'fail (score)', gates


def best_improvement(sub, hours, cost_per_point):
    """Greedy plan: spend hours raising deliverables one level at a time.

    cost_per_point[k] is hours to raise k by one level. Gates are fixed first,
    then the step with the largest weighted gain per hour. Returns (plan, new_sub).
    """
    sub = dict(sub)
    plan = []
    left = hours
    while True:
        options = []
        for k in WEIGHTS:
            if sub.get(k, 0) >= 4 or cost_per_point[k] > left:
                continue
            gate_fix = k in GATES and sub.get(k, 0) < 2
            gain = WEIGHTS[k] / 4 / cost_per_point[k]
            options.append((not gate_fix, -gain, k))
        if not options:
            break
        _, _, k = min(options)
        sub[k] = sub.get(k, 0) + 1
        left -= cost_per_point[k]
        plan.append(k)
    return plan, sub


HOURS_PER_LEVEL = dict(problem=2, requirements=3, architecture=5, adrs=3, data_model=5, pipeline=10,
                       tests=6, security=5, cost=4, operations=4, presentation=4)


def reviewer_spread(scores_by_reviewer):
    """Largest disagreement between reviewers per deliverable (for moderation)."""
    keys = scores_by_reviewer[0].keys()
    return {k: max(r[k] for r in scores_by_reviewer) - min(r[k] for r in scores_by_reviewer) for k in keys}
