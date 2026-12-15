"""Availability arithmetic for a design review. Every input is an ASSUMPTION you must label; the maths only shows
how assumptions combine. Failures are treated as independent, which real systems often are not."""

MIN_PER_30_DAYS = 30 * 24 * 60


def series(*parts):
    """All parts are needed: multiply."""
    a = 1.0
    for p in parts:
        a *= p
    return a


def parallel(a, n):
    """Any one of n identical, independent copies is enough."""
    return 1 - (1 - a) ** n


def downtime_minutes(a, minutes=MIN_PER_30_DAYS):
    return (1 - a) * minutes


def budget_left(slo, bad_minutes, minutes=MIN_PER_30_DAYS):
    return (1 - slo) * minutes - bad_minutes


def rpo_rto(strategy):
    """Worst-case data loss (RPO) and restore time (RTO) in minutes for common recovery strategies, from the
    stated assumptions in the table."""
    table = {
        'nightly backup': (24 * 60, 240),                   # restore takes about 4 hours (assumed)
        'backup + log shipping every 5 min': (5, 60),
        'async replica in another zone': (1, 5),            # replica lag up to a minute (assumed)
        'sync replica in another zone': (0, 2),
    }
    return table[strategy]
