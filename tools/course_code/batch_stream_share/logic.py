"""One piece of business logic, run as batch and as stream, and three ways to share its result. Meridale Group is fictional."""

SALES = [  # (hour, product, supplier, pence)
    (9, 'tea', 'S1', 300), (9, 'jam', 'S2', 450), (9, 'tea', 'S1', 300), (10, 'bread', 'S3', 120),
    (10, 'jam', 'S2', 450), (10, 'tea', 'S1', 600), (11, 'milk', 'S3', 90), (11, 'tea', 'S1', 300),
    (11, 'cake', 'S2', 1250), (12, 'bread', 'S3', 120)]


def clean(rows):
    """The shared logic: the same function is used by batch and by stream."""
    return [r for r in rows if r[3] > 0]


def batch_average(rows):
    rows = clean(rows)
    return round(sum(r[3] for r in rows) / len(rows), 1)


def stream_average_wrong(rows, size):
    """Averages each micro-batch, then averages the averages."""
    avgs = [batch_average(rows[i:i + size]) for i in range(0, len(rows), size)]
    return round(sum(avgs) / len(avgs), 1)


def stream_average_right(rows, size):
    """Keeps a running sum and count, which can be combined across micro-batches."""
    total = count = 0
    for i in range(0, len(rows), size):
        part = clean(rows[i:i + size])
        total += sum(r[3] for r in part)
        count += len(part)
    return round(total / count, 1)


class DayTable:
    """One table for readers. The stream writes provisional hours; the nightly batch replaces the day as final."""

    def __init__(self):
        self.rows = {}

    def stream_write(self, hour, pence):
        self.rows[hour] = (self.rows.get(hour, (0, ''))[0] + pence, 'provisional')

    def batch_replace(self, totals):
        self.rows = {h: (p, 'final') for h, p in totals.items()}

    def read(self):
        return sorted(self.rows.items())


class Export:
    """A file sent to the supplier: a copy that stays with them."""

    def __init__(self, rows):
        self.copy = list(rows)

    def read(self):
        return self.copy


class Share:
    """A live share: the supplier reads a filtered view of the current data, and every read is logged."""

    def __init__(self, source, supplier):
        self.source, self.supplier, self.active, self.log = source, supplier, True, 0

    def read(self):
        if not self.active:
            return []
        self.log += 1
        return [r for r in self.source if r[2] == self.supplier]
