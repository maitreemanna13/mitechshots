"""Retention, deletion and privacy by design.

Part 1 applies a retention schedule (period per record class, counted from a trigger date) with legal holds.
Part 2 follows one erasure request through every copy of the data and finds when it is really gone: table
history kept for time travel, backups, feature stores and vendor exports each add delay. Part 3 compares a design
where identifiers are tokenised at ingestion, so most copies never hold them. Periods are illustrative
assumptions, not legal advice.
"""
import random
from datetime import date, timedelta

TODAY = date(2026, 12, 17)
SCHEDULE = {   # class: (trigger, days to keep after trigger)
    'transaction': ('account_closed', 7 * 365),
    'kyc_document': ('relationship_ended', 5 * 365),
    'marketing_consent': ('consent_withdrawn', 2 * 365),
    'web_session': ('created', 90),
    'call_recording': ('created', 365),
}
LEGAL_HOLDS = {'C0042', 'C0117'}       # customers under litigation or investigation


def generate(n=4000, seed=5):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        cls = rng.choices(list(SCHEDULE), weights=[40, 5, 10, 35, 10])[0]
        created = TODAY - timedelta(days=rng.randrange(0, 12 * 365))
        trigger = created if SCHEDULE[cls][0] == 'created' else (
            None if rng.random() < 0.6 else created + timedelta(days=rng.randrange(0, (TODAY - created).days + 1)))
        rows.append({'id': i, 'customer': f'C{rng.randrange(1, 400):04d}', 'class': cls, 'created': created,
                     'trigger': trigger})
    return rows


def due(row, today=TODAY):
    """Date the record must be deleted, or None while its trigger has not happened."""
    if row['trigger'] is None:
        return None
    return row['trigger'] + timedelta(days=SCHEDULE[row['class']][1])


def sweep(rows, today=TODAY):
    out = {'keep': 0, 'delete': 0, 'held': 0, 'overdue_days': []}
    for r in rows:
        d = due(r, today)
        if d is None or d > today:
            out['keep'] += 1
        elif r['customer'] in LEGAL_HOLDS:
            out['held'] += 1
        else:
            out['delete'] += 1
            out['overdue_days'].append((today - d).days)
    return out


# Part 2: one erasure request through every copy. (store, holds direct identifiers, days until processed,
# extra days the data survives after processing)
COPIES_A = [
    ('bronze raw events', True, 3, 30),        # delete job weekly-ish; table history kept 30 days for time travel
    ('silver customer', True, 1, 7),           # history kept 7 days, then VACUUM
    ('gold aggregates', False, 0, 0),          # no identifiers
    ('feature store', True, 7, 7),             # rebuilt weekly
    ('nightly backups', True, 0, 35),          # 35-day rotation; restored copies must be re-erased
    ('marketing vendor export', True, 10, 0),  # contract: vendor deletes within 10 days of notice
]
COPIES_B = [   # privacy by design: identifiers replaced by tokens at ingestion; only the vault holds them
    ('token vault', True, 1, 0),
    ('bronze raw events', False, 0, 0), ('silver customer', False, 0, 0), ('gold aggregates', False, 0, 0),
    ('feature store', False, 0, 0), ('nightly backups', False, 0, 0),
    ('marketing vendor export', False, 0, 0),  # vendor receives tokens plus consented contact via a separate API
]
RESPONSE_LIMIT = 30   # days to complete, as assumed in this lab


def erasure(copies):
    """Days until no copy holds the person's direct identifiers, and the slowest copy."""
    with_ids = [(name, process + survive) for name, ids, process, survive in copies if ids]
    worst = max(with_ids, key=lambda kv: kv[1])
    return worst[1], worst[0], with_ids
