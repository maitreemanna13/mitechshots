"""Exercise 5: which Kafka offsets never reached the table?"""
from collections import defaultdict


def offset_gaps(stored, ranges):
    """stored: iterable of (partition, offset). ranges: {partition: (first, end)}, where end is not included.

    Returns {partition: [(from, to), ...]} with both ends included. Partitions without a gap are left out.
    """
    seen = defaultdict(set)
    for partition, offset in stored:
        seen[partition].add(offset)
    gaps = {}
    for partition, (first, end) in ranges.items():
        expected, found = first, []
        for offset in sorted(o for o in seen[partition] if first <= o < end) + [end]:
            if offset > expected:
                found.append((expected, offset - 1))
            expected = offset + 1
        if found:
            gaps[partition] = found
    return gaps


if __name__ == "__main__":
    stored = [(0, o) for o in range(100) if o not in (17, 18, 99)] + [(1, o) for o in range(50)] + [(1, 3)]
    print(offset_gaps(stored, {0: (0, 100), 1: (0, 50), 2: (0, 4)}))
