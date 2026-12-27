"""Technical leadership signals from a data platform team's work log. Standard library only.

From a seeded quarter of changes (author, reviewer, component, significant?, ADR?, lead time, failed?) it computes:
  bus factor per component (people with at least 20% of its changes), review load concentration, decision record coverage and delivery metrics,
then plans pairing to raise the bus factor where knowledge is concentrated.
"""
import random
from collections import Counter, defaultdict
from statistics import median

PEOPLE = ['Asha', 'Ben', 'Chen', 'Dara', 'Eli', 'Farah', 'Goran', 'Hana']
COMPONENTS = {   # component: (main experts with weights, changes in the quarter)
    'ingestion': ({'Asha': 6, 'Ben': 3, 'Chen': 1}, 70),
    'cdc': ({'Goran': 9, 'Asha': 1}, 40),
    'orchestration': ({'Ben': 4, 'Dara': 4, 'Eli': 2}, 60),
    'quality': ({'Farah': 5, 'Hana': 4, 'Chen': 1}, 45),
    'lakehouse-tables': ({'Chen': 5, 'Dara': 3, 'Asha': 2}, 80),
    'semantic-layer': ({'Hana': 10}, 35),
    'access-control': ({'Eli': 8, 'Ben': 2}, 25),
    'cost-reporting': ({'Farah': 6, 'Goran': 4}, 20),
}


def make_quarter(seed=7, rotation=False):
    rnd = random.Random(seed)
    changes = []
    for comp, (experts, n) in COMPONENTS.items():
        names, weights = zip(*experts.items())
        for _ in range(n):
            author = rnd.choices(names, weights)[0]
            # reviews drift to the most senior reviewer: Asha reviews ~45% of everything
            senior = rnd.random() < 0.45
            reviewer = 'Asha' if author != 'Asha' and senior and not rotation else rnd.choice([p for p in PEOPLE if p != author])
            significant = rnd.random() < 0.15
            adr = significant and rnd.random() < 0.4
            lead = rnd.lognormvariate(1.0, 0.6) * (2.2 if reviewer == 'Asha' else 1.0)   # days, Asha's queue is long
            failed = rnd.random() < ((0.08 if adr else 0.25) if significant else 0.04)
            changes.append(dict(author=author, reviewer=reviewer, component=comp, significant=significant,
                                adr=adr, lead_days=lead, failed=failed))
    return changes


def knows(changes, component, min_share=0.2):
    counts = Counter(c['author'] for c in changes if c['component'] == component)
    total = sum(counts.values())
    return {p for p, n in counts.items() if n / total >= min_share}


def bus_factor(changes, component, min_share=0.2):
    """People who could maintain the component today: authors of at least `min_share` of its changes."""
    return len(knows(changes, component, min_share))


def review_concentration(changes):
    counts = Counter(c['reviewer'] for c in changes)
    top, n = counts.most_common(1)[0]
    return top, n / len(changes)


def adr_coverage(changes):
    sig = [c for c in changes if c['significant']]
    with_adr = [c for c in sig if c['adr']]
    fail = lambda xs: sum(c['failed'] for c in xs) / len(xs)
    without = [c for c in sig if not c['adr']]
    return len(sig), len(with_adr) / len(sig), fail(with_adr), fail(without)


def delivery(changes):
    """Median lead time in days overall, for changes reviewed by the top reviewer, and the change failure rate."""
    top, _ = review_concentration(changes)
    by_top = [c['lead_days'] for c in changes if c['reviewer'] == top]
    return median(c['lead_days'] for c in changes), median(by_top), sum(c['failed'] for c in changes) / len(changes)


def pairing_plan(changes, min_knowers=2, min_share=0.2):
    """Greedy plan: for components with fewer than `min_knowers` people above `min_share`, pair the least-loaded
    teammate who does not yet know it with the current expert."""
    load = defaultdict(float)
    for p, n in Counter(c['reviewer'] for c in changes).items():
        load[p] += n / 50                                        # heavy reviewers are poor learners this quarter
    for comp in COMPONENTS:
        for p in knows(changes, comp, min_share):
            load[p] += 1
    plan = []
    for comp in sorted(COMPONENTS, key=lambda c: len(knows(changes, c, min_share))):
        known = knows(changes, comp, min_share)
        while len(known) < min_knowers:
            learner = min((p for p in PEOPLE if p not in known), key=lambda p: (load[p], p))
            expert = max(known, key=lambda p: (sum(1 for c in changes if c['component'] == comp and c['author'] == p), p))
            plan.append((comp, expert, learner))
            known = known | {learner}
            load[learner] += 1
    return plan
