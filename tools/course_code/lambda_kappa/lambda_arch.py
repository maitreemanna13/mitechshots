"""Lambda: a batch view that is recomputed, a speed view for the rest, and a query that adds the two."""
from events import LOG, add, total


def by_time(batch_until, speed_signed=True):
    """Split at an event time. The batch job ran when offsets 0 to 3 had arrived. Event 4 came later with an older time."""
    arrived = [e for e in LOG if e[0] <= 3]
    batch = [e for e in arrived if e[1] < batch_until]
    speed = [e for e in LOG if e[1] >= batch_until]
    return total(batch), total(speed, speed_signed)


def by_offset(batch_end, speed_signed=True):
    """Split at a position in the log: everything up to batch_end is batch, the rest is speed."""
    return (total([e for e in LOG if e[0] <= batch_end]), total([e for e in LOG if e[0] > batch_end], speed_signed))


def overlap(batch_end, speed_from):
    """The speed view was not trimmed after the batch run, so some events are in both."""
    return total([e for e in LOG if e[0] <= batch_end]), total([e for e in LOG if e[0] >= speed_from])


def query(views):
    return add(*views)
