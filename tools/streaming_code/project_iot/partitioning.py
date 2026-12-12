"""Partition keys for a Kinesis stream, and what they do to the shards.

Kinesis hashes the key with MD5 and sends the record to the shard that owns that part of the 128-bit range.
"""
import hashlib
from collections import Counter

HOT_DEVICES = {'GW-1': 8}                    # gateways that send far more than one shard accepts: key -> number of parts


def partition_key(device_id, sequence):
    """Normal devices keep one key, so their readings stay in order. A hot gateway is spread over a few keys."""
    parts = HOT_DEVICES.get(device_id)
    return f'{device_id}#{sequence % parts}' if parts else device_id


def shard_of(key, shards):
    return int(hashlib.md5(key.encode()).hexdigest(), 16) * shards // 2**128


def load(events, shards, key_of):
    """Records per shard for (device_id, sequence) events."""
    counts = Counter(shard_of(key_of(d, s), shards) for d, s in events)
    return [counts.get(i, 0) for i in range(shards)]


if __name__ == '__main__':
    events = [(f'D-{i}', s) for i in range(900) for s in range(2)]            # 900 sensors, 2 records each
    events += [('GW-1', s) for s in range(2_000)]                             # one gateway sends 2,000
    for name, key_of in [('constant key', lambda d, s: 'iot'), ('device id', lambda d, s: d), ('hot key split', partition_key)]:
        per_shard = load(events, 8, key_of)
        print(f'{name:<14} busiest shard {max(per_shard):>5} of {sum(per_shard):,} records  {per_shard}')
