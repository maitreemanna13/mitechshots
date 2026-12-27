"""Prepare to present and defend an architecture proposal. Standard library only.

Claims in the proposal carry evidence of different strength. Likely challenges from reviewers are scored by
likelihood and severity; a challenge is weak when the best evidence in its category is below a reference
customer. Preparation actions add evidence and are chosen greedily by risk removed per hour. A deck outline is
checked for answer-first order.
"""
STRENGTH = {'assertion': 0, 'estimate': 1, 'reference': 2, 'benchmark': 3}

CLAIMS = [
    # category, statement, evidence type
    ('latency', 'Positions table refreshes within 15 minutes', 'assertion'),
    ('cost', 'Run cost falls 22% after migration', 'estimate'),
    ('security', 'Customer identifiers masked for all non-privileged roles', 'reference'),
    ('reliability', 'Recovery point objective of 5 minutes', 'assertion'),
    ('migration', 'Cut-over in four waves without downtime for reports', 'estimate'),
    ('skills', 'Team can operate the streaming layer', 'assertion'),
    ('lock-in', 'Open table format keeps an exit route', 'reference'),
]

CHALLENGES = [
    # persona, question, category, likelihood 1-3, severity 1-3
    ('Head of Trading', 'What freshness will my desk actually see at market open?', 'latency', 3, 3),
    ('CFO', 'What does this cost in year one including the migration?', 'cost', 3, 3),
    ('CISO', 'Who can see raw account numbers during migration?', 'security', 2, 3),
    ('Head of Operations', 'What happens when the stream processor fails at 08:55?', 'reliability', 3, 3),
    ('Report owners', 'Will month-end reports change during cut-over?', 'migration', 2, 2),
    ('Engineering manager', 'Who on the team has run this in production?', 'skills', 2, 2),
    ('Enterprise architect', 'How do we leave this vendor if we need to?', 'lock-in', 1, 2),
    ('CFO', 'What is the cost if volumes double?', 'cost', 2, 2),
]

ACTIONS = [
    # category, evidence it adds, hours of preparation
    ('latency', 'benchmark', 6),          # replay one trading morning through a prototype
    ('reliability', 'benchmark', 5),      # failover test with the stream processor killed
    ('cost', 'benchmark', 8),             # metered pilot for two weeks
    ('cost', 'reference', 2),             # call a peer bank with the same stack
    ('skills', 'reference', 3),           # training plan plus a named partner engineer
    ('migration', 'reference', 3),        # wave plan reviewed by report owners
    ('security', 'benchmark', 4),         # masking test with each role
]

OUTLINE_BAD = ['background', 'current architecture', 'technology overview', 'options', 'detailed design',
               'migration', 'risks', 'costs', 'recommendation', 'questions']
OUTLINE_GOOD = ['recommendation and ask', 'problem in business terms', 'options and criteria', 'why this option',
                'evidence', 'risks and mitigations', 'cost and timeline', 'ask again', 'appendix: detailed design']


def best(category, claims):
    return max((STRENGTH[e] for c, _, e in claims if c == category), default=0)


def challenge_risk(claims=CLAIMS):
    """Risk per challenge = likelihood x severity x shortfall below a reference customer (strength 2)."""
    rows = []
    for persona, q, cat, like, sev in CHALLENGES:
        s = best(cat, claims)
        rows.append((like * sev * max(0, 2 - s), persona, q, cat, s))
    return sorted(rows, reverse=True)


def total_risk(claims=CLAIMS):
    return sum(r[0] for r in challenge_risk(claims))


def prepare(hours, claims=CLAIMS):
    """Greedy: pick actions with the most risk removed per hour until the budget is used."""
    claims, used, done = list(claims), 0, []
    while True:
        base = total_risk(claims)
        options = []
        for a in ACTIONS:
            if a in done or used + a[2] > hours:
                continue
            gain = base - total_risk(claims + [(a[0], 'prepared', a[1])])
            if gain > 0:
                options.append((gain / a[2], gain, a))
        if not options:
            return claims, used, done
        _, gain, a = max(options, key=lambda o: (o[0], o[1], o[2][0]))
        claims.append((a[0], 'prepared', a[1]))
        used += a[2]
        done.append(a)


def answer_first(outline):
    """Position (1-based) of the recommendation; answer-first decks put it on slide 1."""
    for i, title in enumerate(outline, 1):
        if 'recommendation' in title:
            return i
    return None
