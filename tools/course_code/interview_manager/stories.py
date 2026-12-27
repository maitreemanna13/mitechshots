"""Story bank for engineering manager interviews: coverage of competencies and assignment of stories to questions.

Each story is rated 0-3 for the competencies it shows. A loop asks about twelve competencies. Picking the
best story every time reuses the same few stories; a capped assignment spreads them and exposes real gaps.
Stories and ratings are fictional examples.
"""

COMPETENCIES = ['hiring', 'performance', 'conflict', 'delivery', 'stakeholders', 'prioritisation',
                'technical', 'failure', 'growing people', 'change', 'budget', 'inclusion']

STORIES = {
    'S1 rebuilt on-call after burnout': {'delivery': 3, 'technical': 2, 'change': 2, 'growing people': 1},
    'S2 managed an underperformer': {'performance': 3, 'growing people': 2, 'conflict': 1},
    'S3 hired six engineers in a quarter': {'hiring': 3, 'growing people': 1, 'budget': 1},
    'S4 missed a regulatory deadline': {'failure': 3, 'stakeholders': 2, 'delivery': 2},
    'S5 cut cloud spend by 30%': {'budget': 3, 'prioritisation': 2, 'technical': 3, 'stakeholders': 1},
    'S6 two leads disagreed on a design': {'conflict': 3, 'technical': 3, 'stakeholders': 1},
    'S7 reorganised into domain teams': {'change': 3, 'stakeholders': 3, 'prioritisation': 2},
    'S8 grew a senior into a lead': {'growing people': 3, 'performance': 2},
}
MAX_USES = 2


def best_each(questions=COMPETENCIES):
    """Pick the strongest story for each question, ignoring repetition."""
    out = {}
    for q in questions:
        name = max(sorted(STORIES), key=lambda s: STORIES[s].get(q, 0))
        out[q] = name if STORIES[name].get(q, 0) > 0 else None
    return out


def assign(questions=COMPETENCIES, max_uses=MAX_USES):
    """Capped assignment: hardest questions first (fewest strong options), then improve by swaps."""
    def options(q):
        return sum(1 for s in STORIES if STORIES[s].get(q, 0) >= 2)

    uses = {s: 0 for s in STORIES}
    out = {}
    for q in sorted(questions, key=lambda q: (options(q), q)):
        ranked = sorted(STORIES, key=lambda s: (-STORIES[s].get(q, 0), uses[s], s))
        pick = next((s for s in ranked if uses[s] < max_uses and STORIES[s].get(q, 0) > 0), None)
        out[q] = pick
        if pick:
            uses[pick] += 1
    improved = True
    while improved:                                   # pairwise swaps that raise the total strength
        improved = False
        for a in questions:
            for b in questions:
                sa, sb = out[a], out[b]
                if a >= b or not sa or not sb:
                    continue
                now = STORIES[sa].get(a, 0) + STORIES[sb].get(b, 0)
                swapped = STORIES[sb].get(a, 0) + STORIES[sa].get(b, 0)
                if swapped > now:
                    out[a], out[b] = sb, sa
                    improved = True
    return out


def strength(plan):
    return sum(STORIES[s].get(q, 0) for q, s in plan.items() if s)


def reuse(plan):
    counts = {}
    for s in plan.values():
        if s:
            counts[s] = counts.get(s, 0) + 1
    return counts


def gaps(plan):
    """Competencies answered with a weak story (strength below 2) or none."""
    return [q for q, s in plan.items() if not s or STORIES[s].get(q, 0) < 2]
