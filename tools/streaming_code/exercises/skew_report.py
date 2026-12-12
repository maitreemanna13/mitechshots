"""Exercise 1: which partition gets how much traffic, and which key is to blame?"""
from collections import Counter
from zlib import crc32


def skew_report(keys, partitions):
    """Return (largest partition's load divided by the average, most common key, its share of all records)."""
    if not keys or partitions < 1:
        raise ValueError("need at least one key and one partition")
    per_partition = Counter(crc32(k.encode()) % partitions for k in keys)      # a stand-in for Kafka's murmur2
    key, count = Counter(keys).most_common(1)[0]
    average = len(keys) / partitions
    return round(max(per_partition.values()) / average, 2), key, round(count / len(keys), 2)


if __name__ == "__main__":
    normal = [f"seller-{i % 500}" for i in range(10_000)]
    sale = normal + ["seller-7"] * 10_000
    print("normal day", skew_report(normal, 12))
    print("flash sale", skew_report(sale, 12))
