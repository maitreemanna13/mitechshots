"""Approximate nearest-neighbour indexes, built from scratch with numpy: IVF and HNSW against exact search.

Cost is counted as distance computations per query, a stable stand-in for latency that does not depend on the
machine. Vectors are synthetic and clustered, like embeddings of documents on a limited set of topics.
"""
import heapq
import math
import random

import numpy as np


def dataset(n=3000, d=32, clusters=40, queries=100, seed=7, labels=False):
    rng = np.random.default_rng(seed)
    centres = rng.normal(size=(clusters, d))
    labels_ = rng.integers(0, clusters, n)
    x = centres[labels_] + 0.35 * rng.normal(size=(n, d))
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    qlabels = rng.integers(0, clusters, queries)
    q = centres[qlabels] + 0.35 * rng.normal(size=(queries, d))
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    if labels:
        return x.astype(np.float32), q.astype(np.float32), labels_, qlabels
    return x.astype(np.float32), q.astype(np.float32)


def exact(x, q, k=10):
    """Brute force: one distance per stored vector. The ground truth for recall."""
    sims = q @ x.T
    return np.argsort(-sims, axis=1)[:, :k], x.shape[0]


def recall(found, truth):
    return float(np.mean([len(set(f) & set(t)) / len(t) for f, t in zip(found, truth)]))


# ---------------------------------------------------------------- IVF

class IVF:
    """Inverted file: k-means centroids partition the vectors; a query scans only the nprobe closest lists."""

    def __init__(self, nlist=48, iters=12, seed=0):
        self.nlist, self.iters, self.seed = nlist, iters, seed

    def build(self, x):
        rng = np.random.default_rng(self.seed)
        c = x[rng.choice(len(x), self.nlist, replace=False)].copy()
        self.build_cost = 0
        for _ in range(self.iters):
            assign = np.argmax(x @ c.T, axis=1)
            self.build_cost += len(x) * self.nlist
            for j in range(self.nlist):
                members = x[assign == j]
                if len(members):
                    v = members.mean(axis=0)
                    c[j] = v / np.linalg.norm(v)
        self.centroids = c
        assign = np.argmax(x @ c.T, axis=1)
        self.lists = [np.where(assign == j)[0] for j in range(self.nlist)]
        self.x = x
        return self

    def add(self, x_all, ids):
        """Assign new vectors to the existing centroids, without retraining them."""
        self.x = x_all
        assign = np.argmax(x_all[ids] @ self.centroids.T, axis=1)
        for j in range(self.nlist):
            self.lists[j] = np.concatenate([self.lists[j], np.asarray(ids)[assign == j]])

    def delete(self, ids):
        """Deleting from an inverted list is a real removal: the id simply leaves its list."""
        gone = set(int(i) for i in ids)
        self.lists = [np.array([i for i in l if int(i) not in gone], dtype=int) for l in self.lists]

    def search(self, qv, k=10, nprobe=4):
        order = np.argsort(-(self.centroids @ qv))[:nprobe]
        cand = np.concatenate([self.lists[j] for j in order])
        sims = self.x[cand] @ qv
        top = cand[np.argsort(-sims)[:k]]
        return top, self.nlist + len(cand)

    def list_sizes(self):
        return [len(l) for l in self.lists]


# ---------------------------------------------------------------- HNSW

class HNSW:
    """Hierarchical navigable small world graph (simplified but faithful to the idea).

    Each vector gets a random top layer; upper layers are sparse 'express lanes', layer 0 holds everything.
    Search enters at the top, walks greedily down, then runs a beam search of width ef on layer 0."""

    def __init__(self, m=8, ef_construction=40, seed=1, heuristic=True):
        self.m, self.m0, self.efc, self.heuristic = m, 2 * m, ef_construction, heuristic
        self.ml = 1 / math.log(m)
        self.rng = random.Random(seed)
        self.graph = []          # graph[layer][node] -> list of neighbours
        self.entry, self.top = None, -1
        self.dist_count = 0
        self.deleted = set()

    def _sim(self, qv, ids):
        self.dist_count += len(ids)
        return self.x[ids] @ qv

    def _search_layer(self, qv, entries, ef, layer):
        sims = self._sim(qv, entries)
        visited = set(entries)
        cand = [(-s, e) for s, e in zip(sims, entries)]          # max-heap by similarity
        best = [(s, e) for s, e in zip(sims, entries)]           # min-heap of the ef best
        heapq.heapify(cand)
        heapq.heapify(best)
        while len(best) > ef:
            heapq.heappop(best)
        while cand:
            s, e = heapq.heappop(cand)
            if -s < best[0][0] and len(best) >= ef:
                break
            nbrs = [n for n in self.graph[layer].get(e, []) if n not in visited]
            if not nbrs:
                continue
            visited.update(nbrs)
            for ns, n in zip(self._sim(qv, nbrs), nbrs):
                if len(best) < ef or ns > best[0][0]:
                    heapq.heappush(cand, (-ns, n))
                    heapq.heappush(best, (ns, n))
                    if len(best) > ef:
                        heapq.heappop(best)
        return sorted(best, reverse=True)

    def _select(self, ranked, m):
        """ranked: (similarity to the base, id) best first. Simple = the m closest. Heuristic = keep a candidate
        only if it is closer to the base than to every neighbour already kept, which spreads links across
        directions and keeps bridges between clusters."""
        if not self.heuristic:
            return [n for _, n in ranked[:m]]
        kept = []
        for s, n in ranked:
            if len(kept) == m:
                break
            if not kept or np.max(self._sim(self.x[n], kept)) < s:
                kept.append(n)
        return kept

    def build(self, x):
        self.x = x
        for i in range(len(x)):
            self._insert(i)
        self.build_cost = self.dist_count
        return self

    def _insert(self, i):
        level = int(-math.log(1 - self.rng.random()) * self.ml)
        while len(self.graph) <= level:
            self.graph.append({})
        if self.entry is None:
            for l in range(level + 1):
                self.graph[l][i] = []
            self.entry, self.top = i, level
            return
        qv = self.x[i]
        ep = [self.entry]
        for l in range(self.top, level, -1):
            ep = [self._search_layer(qv, ep, 1, l)[0][1]]
        for l in range(min(level, self.top), -1, -1):
            found = self._search_layer(qv, ep, self.efc, l)
            cap = self.m0 if l == 0 else self.m
            nbrs = self._select(found, self.m)
            self.graph[l][i] = nbrs
            for n in nbrs:
                lst = self.graph[l].setdefault(n, [])
                lst.append(i)
                if len(lst) > cap:                                   # too many links: re-select
                    sims = self._sim(self.x[n], lst)
                    ranked = sorted(zip(sims, lst), reverse=True)
                    self.graph[l][n] = self._select(ranked, cap)
            ep = [n for _, n in found]
        for l in range(self.top + 1, level + 1):
            self.graph[l][i] = []
        if level > self.top:
            self.entry, self.top = i, level

    def search(self, qv, k=10, ef=40):
        start = self.dist_count
        ep = [self.entry]
        for l in range(self.top, 0, -1):
            ep = [self._search_layer(qv, ep, 1, l)[0][1]]
        found = self._search_layer(qv, ep, max(ef, k), 0)
        live = [n for _, n in found if n not in self.deleted][:k]     # tombstoned nodes still route, never return
        return np.array(live, dtype=int), self.dist_count - start

    def delete(self, ids):
        """HNSW deletes are tombstones: the node stays in the graph so other nodes can still be reached."""
        self.deleted.update(int(i) for i in ids)

    def layer_sizes(self):
        return [len(g) for g in self.graph]

    def edges(self):
        return sum(len(v) for g in self.graph for v in g.values())


def memory(index, x):
    """Bytes for the vectors plus the index structure (4-byte ids), ignoring language overhead."""
    vec = x.nbytes
    if isinstance(index, IVF):
        return vec, index.centroids.nbytes + 4 * sum(index.list_sizes())
    return vec, 4 * index.edges()


def evaluate(index, x, q, truth, k=10, **params):
    found, costs = [], []
    for qv in q:
        ids, cost = index.search(qv, k, **params)
        found.append(ids)
        costs.append(cost)
    return recall(found, truth), float(np.mean(costs))
