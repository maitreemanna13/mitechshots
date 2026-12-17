"""Kestrel Freight shipment transforms under test (fictional company, generated data)."""
from datetime import date

LB_TO_KG = 0.45359237
STATUSES = {'CREATED', 'IN_TRANSIT', 'DELIVERED', 'RETURNED', 'LOST'}


def to_kg(weight, unit):
    if unit == 'lb':
        return round(weight * LB_TO_KG, 3)
    return round(weight, 3)


def normalise(raw):
    status = raw['status'].strip().upper()
    return {'shipment_id': raw['shipment_id'].strip(),
            'customer_id': raw['customer_id'].strip(),
            'status': status,
            'weight_kg': to_kg(float(raw['weight']), raw['unit'].strip().lower()),
            'shipped': date.fromisoformat(raw['shipped']),
            'delivered': date.fromisoformat(raw['delivered']) if raw['delivered'] else None}


def transit_days(s):
    if s['delivered'] is None:
        return None
    return (s['delivered'] - s['shipped']).days


def on_time(s, sla_days=3):
    d = transit_days(s)
    return d is not None and d <= sla_days


def daily_sla(rows, sla_days=3):
    out = {}
    for s in rows:
        if s['status'] != 'DELIVERED':
            continue
        day = s['delivered'].isoformat()
        n, ok = out.get(day, (0, 0))
        out[day] = (n + 1, ok + on_time(s, sla_days))
    return {d: (n, ok, round(ok / n, 3)) for d, (n, ok) in sorted(out.items())}
