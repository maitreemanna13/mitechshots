"""Mock system design interviews: a time plan, a rubric and feedback from what a candidate did.

Each mock records minutes spent per phase and simple observations (clarifying questions, numbers,
trade-offs named, failure modes covered, check-ins with the interviewer). The scorer compares timing with
the plan, rates six dimensions from 1 to 4, gives a verdict and the two most useful improvements.
Mocks and prompts are fictional practice material.
"""

PLAN = [('requirements', 5), ('estimates', 5), ('high-level design', 10), ('deep dive', 12),
        ('failures and operations', 8), ('trade-offs and wrap-up', 5)]

PROMPTS = {
    'ride analytics': ['How fresh must driver metrics be?', 'How do you handle late GPS events?', 'What does a day of reprocessing cost?'],
    'fraud features': ['How do you keep online and offline features consistent?', 'What if the feature store is down?'],
    'lakehouse for a bank': ['How do you prove a report is reproducible?', 'Who can see customer data and how is it enforced?'],
    'CDC to analytics': ['What happens on a schema change?', 'How do you backfill a table without double counting?'],
    'clickstream at 70k/s': ['How many partitions and why?', 'How do you deduplicate retries?'],
    'enterprise assistant': ['How do you stop leaks across permissions?', 'How do you evaluate answers?'],
}

MOCKS = {
    'Rina, week 1': dict(minutes={'requirements': 1, 'estimates': 0, 'high-level design': 28, 'deep dive': 14,
                                  'failures and operations': 2, 'trade-offs and wrap-up': 0},
                         clarifying=1, numbers=False, tradeoffs=0, failures=1, checkins=0),
    'Rina, week 2': dict(minutes={'requirements': 6, 'estimates': 4, 'high-level design': 14, 'deep dive': 13,
                                  'failures and operations': 5, 'trade-offs and wrap-up': 3},
                         clarifying=4, numbers=True, tradeoffs=2, failures=3, checkins=2),
    'Rina, week 3': dict(minutes={'requirements': 5, 'estimates': 5, 'high-level design': 10, 'deep dive': 12,
                                  'failures and operations': 8, 'trade-offs and wrap-up': 5},
                         clarifying=5, numbers=True, tradeoffs=4, failures=5, checkins=4),
}

TIPS = {
    'requirements': 'Ask five questions before drawing: users, freshness, volume, retention, regulation.',
    'estimation': 'Say one estimate aloud: events a day, per second at peak, TB stored.',
    'design': 'Spend about 10 minutes on the high-level design, then pick one part to go deep.',
    'failure modes': 'Walk late data, duplicates, schema change, reprocessing and an outage, each with a fix.',
    'trade-offs': 'For each major choice say what you chose, instead of what, and what you give up.',
    'communication': 'Check in every 10 minutes: "Shall I go deeper here or move on?"',
}


def timing(m):
    """Share of the plan covered (each phase counts up to its planned minutes) and phase flags."""
    covered = sum(min(m['minutes'][p], t) for p, t in PLAN)
    flags = []
    for p, t in PLAN:
        got = m['minutes'][p]
        if got == 0:
            flags.append(f'skipped {p}')
        elif got > 1.5 * t:
            flags.append(f'overran {p} ({got} min vs {t})')
    return round(100 * covered / sum(t for _, t in PLAN)), flags


def clamp(x):
    return max(1, min(4, x))


def rubric(m):
    mins = m['minutes']
    return {
        'requirements': clamp(1 + m['clarifying'] // 2 + (mins['requirements'] >= 4)),
        'estimation': 4 if m['numbers'] and mins['estimates'] >= 4 else 3 if m['numbers'] else 1,
        'design': clamp(4 - (mins['high-level design'] > 15) - (mins['high-level design'] > 22) - (mins['deep dive'] < 8)),
        'failure modes': clamp(1 + m['failures'] // 2 + (mins['failures and operations'] >= 6)),
        'trade-offs': clamp(1 + m['tradeoffs']),
        'communication': clamp(1 + m['checkins'] + (mins['trade-offs and wrap-up'] >= 3)),
    }


def verdict(scores):
    avg = sum(scores.values()) / len(scores)
    if avg >= 3.5 and min(scores.values()) >= 3:
        return 'strong hire signal'
    if avg >= 2.75 and min(scores.values()) >= 2:
        return 'hire signal'
    return 'not yet'


def feedback(scores, n=2):
    weakest = sorted(scores, key=lambda d: (scores[d], list(scores).index(d)))[:n]
    return [(d, TIPS[d]) for d in weakest if scores[d] < 4]
