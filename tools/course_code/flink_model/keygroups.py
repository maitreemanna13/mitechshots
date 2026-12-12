"""How Flink spreads keyed state over parallel subtasks, ported from Flink's KeyGroupRangeAssignment and
MathUtils.murmurHash (a teaching port of the Java source; not checked against a running Flink).

A key is hashed into one of max_parallelism key groups; each subtask owns a contiguous range of key groups.
Rescaling moves whole key groups, never individual keys, and max_parallelism cannot change without losing state.
"""


def _i32(x):
    x &= 0xFFFFFFFF
    return x - (1 << 32) if x & 0x80000000 else x


def _rotl(x, r):
    x &= 0xFFFFFFFF
    return _i32((x << r) | (x >> (32 - r)))


def java_string_hash(s: str) -> int:
    h = 0
    for ch in s:
        h = _i32(31 * h + ord(ch))
    return h


def _bit_mix(x):
    x &= 0xFFFFFFFF
    x ^= x >> 16
    x = (x * 0x85EBCA6B) & 0xFFFFFFFF
    x ^= x >> 13
    x = (x * 0xC2B2AE35) & 0xFFFFFFFF
    x ^= x >> 16
    return _i32(x)


def murmur_hash(code: int) -> int:
    code = _i32(code * 0xCC9E2D51)
    code = _rotl(code, 15)
    code = _i32(code * 0x1B873593)
    code = _rotl(code, 13)
    code = _i32(code * 5 + 0xE6546B64)
    code ^= 4
    code = _bit_mix(code)
    if code >= 0:
        return code
    return -code if code != -(1 << 31) else 0


def key_group(key: str, max_parallelism: int) -> int:
    return murmur_hash(java_string_hash(key)) % max_parallelism


def operator_index(group: int, max_parallelism: int, parallelism: int) -> int:
    return group * parallelism // max_parallelism


def subtask_for(key: str, max_parallelism: int, parallelism: int) -> int:
    return operator_index(key_group(key, max_parallelism), max_parallelism, parallelism)


def default_max_parallelism(parallelism: int) -> int:
    """Flink's default: next power of two of 1.5 x parallelism, at least 128, at most 32768."""
    target = parallelism + parallelism // 2
    p = 1
    while p < target:
        p *= 2
    return min(max(p, 128), 32768)


def key_group_ranges(max_parallelism: int, parallelism: int):
    out = []
    for i in range(parallelism):
        start = (i * max_parallelism + parallelism - 1) // parallelism
        end = ((i + 1) * max_parallelism - 1) // parallelism
        out.append((start, end))
    return out
