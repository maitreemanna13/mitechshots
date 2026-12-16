"""Ways to spread keys over nodes: hash modulo N, a consistent-hash ring with virtual nodes, and ranges.
MD5 is used only as a stable, well-spread hash (Python's hash() changes between runs). Calder Mutual is fictional."""
import bisect
import hashlib


def h(text):
    return int.from_bytes(hashlib.md5(text.encode()).digest()[:8], 'big')


def mod_n(key, nodes):
    return nodes[h(key) % len(nodes)]


class Ring:
    def __init__(self, nodes, vnodes):
        self.points = sorted((h(f'{n}#{v}'), n) for n in nodes for v in range(vnodes))
        self.hashes = [p for p, _ in self.points]

    def owners(self, key, rf=1):
        """The first rf distinct nodes clockwise from the key's position."""
        i = bisect.bisect(self.hashes, h(key)) % len(self.points)
        out = []
        while len(out) < rf:
            node = self.points[i][1]
            if node not in out:
                out.append(node)
            i = (i + 1) % len(self.points)
        return out


def by_range(day, bounds):
    """bounds: list of (upper exclusive day, partition name), sorted."""
    for upper, name in bounds:
        if day < upper:
            return name
    return bounds[-1][1]
