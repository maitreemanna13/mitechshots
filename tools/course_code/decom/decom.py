"""Migration risk, cost and decommissioning: Monte Carlo schedules, the cost of running two platforms, a risk
register and the gate before switching anything off. All figures are illustrative (weeks, USD thousands).
"""
import math

TASKS = [  # name, optimistic, most likely, pessimistic (weeks), run one after another
    ('assessment and design', 4, 6, 10),
    ('wave 1', 8, 10, 16),
    ('wave 2', 10, 14, 24),
    ('wave 3', 8, 12, 22),
    ('parallel run and cutover', 4, 6, 12),
    ('decommission legacy', 4, 6, 14),
]
PLANNED_WEEKS = 60          # sum of most likely (54) plus 6 weeks contingency
WEEKS_PER_MONTH = 52 / 12
LEGACY_MONTHLY, NEW_MONTHLY, TEAM_MONTHLY = 120, 55, 90


class Rng:
    def __init__(self, seed):
        self.x = seed

    def uniform(self):
        self.x = (self.x * 1103515245 + 12345) % 2 ** 31
        return ((self.x >> 8) + 0.5) / 2 ** 23


def triangular(u, a, m, b):
    """Inverse CDF of the triangular distribution (a <= m <= b)."""
    f = (m - a) / (b - a)
    return a + math.sqrt(u * (b - a) * (m - a)) if u < f else b - math.sqrt((1 - u) * (b - a) * (b - m))


def simulate(n=5000, seed=17, tasks=TASKS):
    r = Rng(seed)
    return sorted(sum(triangular(r.uniform(), a, m, b) for _, a, m, b in tasks) for _ in range(n))


def pct(sorted_values, p):
    return sorted_values[min(len(sorted_values) - 1, int(len(sorted_values) * p / 100))]


def prob_within(sorted_values, weeks):
    return sum(1 for v in sorted_values if v <= weeks) / len(sorted_values)


def project_cost(weeks):
    """Legacy, new platform and team all paid until legacy is switched off."""
    return weeks / WEEKS_PER_MONTH * (LEGACY_MONTHLY + NEW_MONTHLY + TEAM_MONTHLY)


def delay_cost_per_week():
    return (LEGACY_MONTHLY + TEAM_MONTHLY) / WEEKS_PER_MONTH   # the new platform is paid for either way


RISKS = [  # risk, probability, delay in weeks, direct cost (USD k)
    ('hidden consumers found late', 0.5, 6, 0),
    ('CDC cannot keep up with month-end volume', 0.3, 4, 0),
    ('key engineers leave', 0.2, 8, 0),
    ('licence renewal forced before exit', 0.25, 0, 400),
    ('regulator asks for extra reconciliation', 0.15, 6, 0),
]


def register():
    """Expected cost of each risk: probability x (delay x weekly cost of delay + direct cost), largest first."""
    return sorted(((p * (w * delay_cost_per_week() + c), name, p, w, c) for name, p, w, c in RISKS), reverse=True)


GATE = [  # check, done
    ('no reads or writes on legacy for 30 days (query logs)', True),
    ('every consumer confirmed moved by its owner', True),
    ('archive taken and a restore tested', False),
    ('retention obligations mapped to the archive', True),
    ('licence and support end dates agreed', True),
    ('backups, jobs and replication stopped', False),
    ('credentials revoked, firewall rules and DNS removed', False),
    ('reverse CDC retention period ended', True),
]


def gate_ready(gate=GATE):
    return all(done for _, done in gate), [c for c, done in gate if not done]
