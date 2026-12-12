"""Arithmetic behind three quality attributes: availability of a chain, catching up after an outage, and skew."""
import zlib


def in_series(*parts):
    out = 1.0
    for p in parts:
        out *= p
    return out


def in_parallel(p, n):
    """n independent copies, any one of which is enough. Real copies often share a cause of failure."""
    return 1 - (1 - p) ** n


def minutes_down(availability, days=30):
    return round(days * 1440 * (1 - availability), 1)


def catch_up(arrival, capacity, outage):
    """Minutes to clear the backlog after an outage, or None when there is no spare capacity. Rates are events a second."""
    return None if capacity <= arrival else round(arrival * outage / (capacity - arrival), 1)


def busiest(keys, partitions):
    """Share of all events on the busiest partition. crc32 gives the same placement on every run."""
    load = [0] * partitions
    for key, n in keys.items():
        load[zlib.crc32(key.encode()) % partitions] += n
    return max(load) / sum(load)


def speed_up(keys, partitions):
    """How many times faster than one partition the whole job can finish, limited by the busiest partition."""
    return round(1 / busiest(keys, partitions), 1)
