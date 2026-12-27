"""Back-of-the-envelope estimation for architecture interviews, with a checker for common slips.

Each prompt gives users or devices, events per day, event size, peak factor, compression and retention.
The estimator derives events per second (average and peak), raw and stored volume, and storage cost.
The checker compares a candidate's numbers and names the likely slip from the ratio. Prompts are fictional;
the storage price is an illustrative list price, not a quote.
"""

STORAGE_PRICE_GB_MONTH = 0.023
SECONDS_PER_DAY = 86_400

PROMPTS = {
    'clickstream': dict(text='50 million daily users, 40 events each, 1 KB per event, peak 3x average, '
                             'compression 6:1, keep 2 years',
                        units=50e6, per_day=40, bytes=1000, peak=3, compression=6, days=730),
    'iot': dict(text='2 million devices sending 200 bytes every 10 seconds, peak 1.5x, compression 10:1, keep 1 year',
                units=2e6, per_day=SECONDS_PER_DAY / 10, bytes=200, peak=1.5, compression=10, days=365),
    'payments': dict(text='30 million accounts, 4 transactions a day each, 2 KB per transaction with history, '
                          'peak 5x, compression 5:1, keep 7 years',
                     units=30e6, per_day=4, bytes=2000, peak=5, compression=5, days=7 * 365),
}

SLIPS = [
    (1000, 'unit slip: KB/MB/GB/TB off by one step'),
    (SECONDS_PER_DAY, 'per day and per second mixed up'),
    (24, 'hours and days mixed up'),
    (3600, 'hours and seconds mixed up'),
]


def estimate(p):
    events_day = p['units'] * p['per_day']
    avg_s = events_day / SECONDS_PER_DAY
    raw_tb_day = events_day * p['bytes'] / 1e12
    stored_tb = raw_tb_day * p['days'] / p['compression']
    cost_month = stored_tb * 1000 * STORAGE_PRICE_GB_MONTH
    return dict(events_day=events_day, avg_per_s=avg_s, peak_per_s=avg_s * p['peak'], raw_tb_day=raw_tb_day,
                stored_tb=stored_tb, cost_month=cost_month)


def diagnose(candidate, truth, prompt):
    """Return a short diagnosis for one number."""
    if truth == 0:
        return 'n/a'
    r = candidate / truth
    if 0.8 <= r <= 1.25:
        return 'ok'
    factors = SLIPS + [(prompt['peak'], 'peak factor applied wrongly or missing'),
                       (prompt['compression'], 'compression ignored or applied twice')]
    signed = [(f, f'x{f:g} ({why})') for f, why in factors] + [(1 / f, f'/{f:g} ({why})') for f, why in factors]
    for x, label in signed:
        if 0.8 <= r / x <= 1.25:
            return label
    for i, (x, a) in enumerate(signed):          # two slips together
        for y, b in signed[i + 1:]:
            if 0.8 <= r / (x * y) <= 1.25:
                return f'{a} and {b}'
    return f'off by {r:.2g}x'


def fmt(x):
    for unit, size in (('bn', 1e9), ('m', 1e6), ('k', 1e3)):
        if abs(x) >= size:
            return f'{x / size:.1f}{unit}'
    return f'{x:.1f}' if x < 100 else f'{x:.0f}'
