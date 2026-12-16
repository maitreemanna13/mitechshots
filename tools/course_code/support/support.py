"""Operational support models compared on a deterministic year of incidents.

Incident counts, severities, fix times, response times, team sizes and costs are assumptions for illustration.
Replace them with your incident history and real staffing costs.
"""
import zlib
from dataclasses import dataclass

WEEK_MIN = 7 * 24 * 60
BUDGET_999 = 365 * 24 * 60 * 0.001   # minutes of outage a year allowed by a 99.9% objective: 525.6
FIX_MIN = {1: 90, 2: 60, 3: 45}                  # hands-on time to fix, by severity


def incidents(n=120):
    """(minute of week, severity) for a year's incidents. About 10% sev 1, 30% sev 2, 60% sev 3."""
    out = []
    for i in range(n):
        h = zlib.crc32(f'incident-{i}'.encode())
        minute = h % WEEK_MIN
        r = (h // WEEK_MIN) % 10
        out.append((minute, 1 if r == 0 else 2 if r <= 3 else 3))
    return out


def business_hours(minute):
    day, m = divmod(minute, 24 * 60)
    return day < 5 and 9 * 60 <= m < 17 * 60


def wait_for_business(minute):
    """Minutes until the next business-hours start (Monday to Friday, 09:00)."""
    t = minute
    while not business_hours(t % WEEK_MIN):
        t += 1
    return t - minute


@dataclass(frozen=True)
class Model:
    name: str
    engineers: int
    oncall_allowance: float          # yearly cost units for out-of-hours cover
    paged_severities: tuple          # severities that page out of hours
    in_hours_response: int = 5
    out_hours_response: int = 15
    follow_the_sun: bool = False


MODELS = [
    Model('business hours only', 5, 0, ()),
    Model('24x7 on-call', 6, 1.0, (1, 2, 3)),
    Model('follow-the-sun', 10, 0.3, (1, 2, 3), out_hours_response=5, follow_the_sun=True),
    Model('on-call for sev 1-2', 5, 0.6, (1, 2)),
]
ENGINEER_COST = 1.0                  # yearly cost units per engineer


def run(model, events=None, fix=None):
    """Minutes from incident start to resolution, summed by severity. fix overrides FIX_MIN."""
    events = events or incidents()
    fix = {**FIX_MIN, **(fix or {})}
    downtime = {1: 0, 2: 0, 3: 0}
    pages = 0
    for minute, sev in events:
        if business_hours(minute) or model.follow_the_sun:
            wait = model.in_hours_response if business_hours(minute) else model.out_hours_response
        elif sev in model.paged_severities:
            wait, pages = model.out_hours_response, pages + 1
        else:
            wait = wait_for_business(minute) + model.in_hours_response
        downtime[sev] += wait + fix[sev]
    cost = model.engineers * ENGINEER_COST + model.oncall_allowance
    return {'sev 1 minutes': downtime[1], 'sev 2 minutes': downtime[2], 'sev 3 minutes': downtime[3],
            'out-of-hours pages': pages, 'yearly cost': cost}


def alert_precision(alerts, actionable):
    return actionable / alerts


def tco(infra_month, ops_hours_month, hour_cost, months=12):
    """Total cost of ownership: infrastructure plus the people time to run it."""
    return (infra_month + ops_hours_month * hour_cost) * months
