"""An order log that both architectures read. Meridale is fictional. Offsets are the order of arrival, minutes the time of the event."""

LOG = [  # (offset, minute, country, pence, kind)
    (0, 5, 'UK', 1000, 'sale'), (1, 20, 'DE', 700, 'sale'), (2, 50, 'UK', 300, 'refund'), (3, 65, 'UK', 2000, 'sale'),
    (4, 58, 'DE', 400, 'sale'), (5, 80, 'DE', 900, 'sale'), (6, 95, 'UK', 500, 'refund'), (7, 110, 'UK', 600, 'sale'),
]                                                                      # offset 4 is late: minute 58, read after minute 65


def total(events, signed=True):
    out = {}
    for _, _, country, pence, kind in events:
        out[country] = out.get(country, 0) + (-pence if signed and kind == 'refund' else pence)
    return dict(sorted(out.items()))


def add(a, b):
    return {k: a.get(k, 0) + b.get(k, 0) for k in sorted(set(a) | set(b))}
