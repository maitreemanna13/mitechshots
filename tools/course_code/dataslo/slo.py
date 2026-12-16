"""SLIs, SLO attainment, error budgets and multi-window burn-rate alerts."""


def good_minutes(ages, threshold):
    return [a <= threshold for a in ages]


def attainment(good):
    return sum(good) / len(good)


def burn(good, end, window, slo):
    """Burn rate over the `window` minutes ending at `end`: observed bad fraction / allowed bad fraction."""
    start = max(0, end - window)
    seg = good[start:end]
    if not seg:
        return 0.0
    bad = 1 - sum(seg) / len(seg)
    return bad / (1 - slo)


def prefix_bad(good):
    out = [0]
    for g in good:
        out.append(out[-1] + (0 if g else 1))
    return out


def burn_p(pre, end, window, slo):
    start = max(0, end - window)
    if end == start:
        return 0.0
    return (pre[end] - pre[start]) / (end - start) / (1 - slo)


def alerts(good, slo, rules):
    """rules: (name, long window, short window, threshold). An alert fires when both windows exceed the
    threshold, and stays open until the condition has not held for one short window. Returns (start, end, name)."""
    fired, pre = [], prefix_bad(good)
    for name, long_w, short_w, threshold in rules:
        start = last_hit = None
        for m in range(1, len(good) + 1):
            hit = burn_p(pre, m, long_w, slo) >= threshold and burn_p(pre, m, short_w, slo) >= threshold
            if hit:
                if start is None:
                    start = m
                last_hit = m
            elif start is not None and m - last_hit >= short_w:
                fired.append((start, last_hit, name))
                start = None
        if start is not None:
            fired.append((start, last_hit, name))
    return sorted(fired)
