"""Source-to-target reconciliation across every hop, with break classification and ageing.

A day of transactions travels source -> landing (hourly files) -> silver (cleaned) -> report (converted to GBP).
Three things go wrong: one hourly file never lands, a silver filter drops refunds with no channel, and the report
rounds each converted amount. Transactions booked just before midnight arrive the next day. Reconciling counts
and totals at each hop shows where the differences enter; key-level comparison classifies each break, and the
next day's run clears timing breaks while real breaks age. All data is generated.
"""
import random
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

D = date(2026, 12, 16)
FX = {'GBP': Decimal('1'), 'EUR': Decimal('0.8473'), 'USD': Decimal('0.7871')}
LOST_HOUR = 14
CUTOFF_MIN = 23 * 60 + 50          # extraction for day D runs at 23:50; later bookings arrive in D+1's extract
TOLERANCE = Decimal('0.01')         # per transaction, for currency rounding


def generate(n=6000, seed=8):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        minute = rng.randrange(24 * 60)
        kind = rng.choices(['PAYMENT', 'REFUND'], [93, 7])[0]
        amt = Decimal(str(round(rng.lognormvariate(3.4, 1.0), 2))) * (-1 if kind == 'REFUND' else 1)
        rows.append({'txn_id': f'T{i:06d}', 'booked': datetime.combine(D, datetime.min.time()) + timedelta(minutes=minute),
                     'type': kind, 'amount': amt, 'currency': rng.choices(list(FX), [75, 18, 7])[0],
                     'channel': None if rng.random() < 0.05 else rng.choice(['card', 'online', 'mobile'])})
    return rows


def extract(rows, day_offset=0):
    """Rows extracted on run day D+day_offset: day 0 misses bookings after the cut-off; day 1 adds them."""
    cut = lambda r: r['booked'].hour * 60 + r['booked'].minute < CUTOFF_MIN
    return [r for r in rows if cut(r)] if day_offset == 0 else list(rows)


def land(rows, lost_hour=LOST_HOUR):
    return [r for r in rows if r['booked'].hour != lost_hour]


def silver(rows):
    """Bug: a cleaning rule meant for test payments drops every refund with no channel."""
    return [r for r in rows if not (r['type'] == 'REFUND' and r['channel'] is None)]


def report(rows):
    """Convert to GBP, rounding each transaction to pence."""
    return [dict(r, gbp=(r['amount'] * FX[r['currency']]).quantize(Decimal('0.01'), ROUND_HALF_UP)) for r in rows]


def totals(rows):
    t = defaultdict(lambda: [0, Decimal(0)])
    for r in rows:
        t[r['currency']][0] += 1
        t[r['currency']][1] += r['amount']
    return dict(t)


def hops(source, day_offset=0):
    e = extract(source, day_offset)
    l = land(e)
    s = silver(l)
    return [('source system', source), ('extract', e), ('landing', l), ('silver', s), ('report', report(s))]


def breaks(source, target, day_offset=0):
    """Key-level comparison of source against report, in GBP."""
    tgt = {r['txn_id']: r for r in target}
    out = []
    for r in source:
        expected = r['amount'] * FX[r['currency']]
        t = tgt.get(r['txn_id'])
        if t is None:
            late = r['booked'].hour * 60 + r['booked'].minute >= CUTOFF_MIN and day_offset == 0
            reason = 'timing' if late else 'lost file' if r['booked'].hour == LOST_HOUR else \
                'filtered in silver' if r['type'] == 'REFUND' and r['channel'] is None else 'missing'
            out.append((r['txn_id'], 'missing: ' + reason, expected))
        elif abs(t['gbp'] - expected) > TOLERANCE:
            out.append((r['txn_id'], 'value', t['gbp'] - expected))
    src_ids = {r['txn_id'] for r in source}
    out += [(k, 'extra', v['gbp']) for k, v in tgt.items() if k not in src_ids]
    return out
