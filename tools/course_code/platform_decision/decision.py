"""A weighted decision matrix with sensitivity analysis.

Scores are a team's judgements against a written rubric, not facts about products; the point of the tool is to make
those judgements explicit and to show how much a weight would have to change before the recommendation changes.
"""


def normalise(weights):
    s = sum(weights.values())
    return {k: v / s for k, v in weights.items()}


def totals(weights, scores):
    """scores: {option: {criterion: 1..5}}. Returns {option: weighted score}, weights normalised to sum to 1."""
    w = normalise(weights)
    return {o: round(sum(w[c] * s[c] for c in w), 4) for o, s in scores.items()}


def ranking(weights, scores):
    t = totals(weights, scores)
    return sorted(t, key=lambda o: (-t[o], o))


def flip_point(weights, scores, criterion, step=0.5, limit=50):
    """Smallest change (in raw weight units, either direction, in steps) to one criterion's weight that changes the
    top option. Returns (new weight, new winner) or None if no change within the limit."""
    base = ranking(weights, scores)[0]
    for i in range(1, int(limit / step) + 1):
        for sign in (1, -1):
            w = dict(weights)
            w[criterion] = weights[criterion] + sign * i * step
            if w[criterion] < 0:
                continue
            top = ranking(w, scores)[0]
            if top != base:
                return w[criterion], top
    return None
