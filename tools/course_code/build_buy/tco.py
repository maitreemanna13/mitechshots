"""Three-year cost of ownership in thousands of pounds. All figures are invented for a fictional company."""

OPTIONS = {  # one-off cost, yearly licence, cost per million rows, engineer days a month, exit cost
    'vendor, log-based': dict(setup=20, licence=30, per_million=0.06, days_month=2, exit=25),
    'in-house': dict(setup=90, licence=0, per_million=0.01, days_month=8, exit=0),
}
DAY_RATE = 0.5


def yearly(o, million_rows_month):
    return o['licence'] + 12 * (o['per_million'] * million_rows_month + o['days_month'] * DAY_RATE)


def tco(o, rows_by_year):
    """rows_by_year: million rows a month, one value for each year."""
    return round(o['setup'] + sum(yearly(o, r) for r in rows_by_year) + o['exit'], 1)


def break_even(a, b, years=3, top=2000):
    """Smallest constant volume (million rows a month) at which option b is no dearer than option a."""
    return next((r for r in range(top + 1) if tco(b, [r] * years) <= tco(a, [r] * years)), None)
