"""A three-replica key-value store, small enough to read in one sitting. Time is a counter, latencies are
model numbers chosen for the example, not measurements. Calder Mutual's policy service is fictional."""

NODES = ['A', 'B', 'C']


class Cluster:
    def __init__(self, mode):
        self.mode = mode                                   # 'CP' (majority quorum) or 'AP' (always answer)
        self.data = {n: {} for n in NODES}                 # node -> key -> (time, value)
        self.groups = [set(NODES)]                         # who can talk to whom
        self.clock = 0

    def partition(self, *groups):
        self.groups = [set(g) for g in groups]

    def heal(self):
        self.groups = [set(NODES)]
        merged = {}
        for n in NODES:                                    # anti-entropy: last writer wins by time
            for k, tv in self.data[n].items():
                if k not in merged or tv > merged[k]:
                    merged[k] = tv
        for n in NODES:
            self.data[n] = dict(merged)

    def reachable(self, node):
        return next(g for g in self.groups if node in g)

    def write(self, node, key, value):
        self.clock += 1
        peers = self.reachable(node)
        if self.mode == 'CP' and len(peers) * 2 <= len(NODES):
            return 'refused'                               # no majority: refuse rather than diverge
        for p in peers:
            self.data[p][key] = (self.clock, value)
        return 'ok'

    def read(self, node, key):
        peers = self.reachable(node)
        if self.mode == 'CP' and len(peers) * 2 <= len(NODES):
            return 'refused', None
        best = max((self.data[p].get(key, (0, None)) for p in peers))
        return 'ok', best[1]


# PACELC: even without a partition, waiting for more replicas costs latency.
LATENCY = {'A': 2, 'B': 30, 'C': 90}                       # model ms from a client next to A


def wait_for(n_replicas):
    return sorted(LATENCY.values())[n_replicas - 1]
