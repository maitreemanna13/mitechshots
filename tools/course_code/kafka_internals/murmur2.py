"""Kafka's default partitioner hash (murmur2), ported from org.apache.kafka.common.utils.Utils.murmur2.

partition_for(key) is the partition the Java producer's default partitioner chooses for a non-null key:
toPositive(murmur2(key bytes)) % number of partitions.
"""


def _i32(x: int) -> int:
    x &= 0xFFFFFFFF
    return x - (1 << 32) if x & 0x80000000 else x


def murmur2(data: bytes) -> int:
    """32-bit murmur2 with Kafka's seed, as a signed int (same value Java returns)."""
    length = len(data)
    seed = 0x9747B28C
    m = 0x5BD1E995
    r = 24
    h = (seed ^ length) & 0xFFFFFFFF
    length4 = length // 4
    for i in range(length4):
        i4 = i * 4
        k = (data[i4] & 0xFF) | ((data[i4 + 1] & 0xFF) << 8) | ((data[i4 + 2] & 0xFF) << 16) | \
            ((data[i4 + 3] & 0xFF) << 24)
        k = (k * m) & 0xFFFFFFFF
        k ^= k >> r                      # unsigned shift on a 32-bit value
        k = (k * m) & 0xFFFFFFFF
        h = (h * m) & 0xFFFFFFFF
        h ^= k
    rest = length % 4
    tail = length & ~3
    if rest == 3:
        h ^= (data[tail + 2] & 0xFF) << 16
    if rest >= 2:
        h ^= (data[tail + 1] & 0xFF) << 8
    if rest >= 1:
        h ^= data[tail] & 0xFF
        h = (h * m) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * m) & 0xFFFFFFFF
    h ^= h >> 15
    return _i32(h)


def to_positive(n: int) -> int:
    return n & 0x7FFFFFFF


def partition_for(key: str, partitions: int) -> int:
    return to_positive(murmur2(key.encode("utf-8"))) % partitions
