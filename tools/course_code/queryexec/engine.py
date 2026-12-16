"""A teaching model of a distributed query engine: rows live on workers, joins move rows over a modelled network.
Bytes are counted with a fixed row size per table, so the numbers are model numbers, not measurements."""
import hashlib
import random


def h(key, n):
    return int(hashlib.md5(str(key).encode()).hexdigest(), 16) % n


def spread(rows, workers, seed=3):
    """Rows arrive on workers in no useful order (as after a file scan)."""
    rnd = random.Random(seed)
    parts = [[] for _ in range(workers)]
    for r in rows:
        parts[rnd.randrange(workers)].append(r)
    return parts


def broadcast_join(fact_parts, dim_rows, key, dim_row_bytes):
    """Send the whole dimension to every worker; fact rows stay where they are."""
    workers = len(fact_parts)
    sent = len(dim_rows) * dim_row_bytes * workers
    lookup = {d[key]: d for d in dim_rows}
    out = [[{**f, **lookup[f[key]]} for f in part if f[key] in lookup] for part in fact_parts]
    return out, sent


def shuffle_join(fact_parts, dim_parts, key, fact_row_bytes, dim_row_bytes, salt=0):
    """Repartition both sides by key so matching rows meet. With salt > 1 the fact side spreads each key over
    `salt` buckets and the dimension side is copied into each of them."""
    workers = len(fact_parts)
    sent = 0
    f_new = [[] for _ in range(workers)]
    d_new = [[] for _ in range(workers)]
    for src, part in enumerate(fact_parts):
        for i, f in enumerate(part):
            s = (i % salt) if salt > 1 else 0
            dst = h((f[key], s), workers)
            f_new[dst].append((s, f))
            sent += fact_row_bytes if dst != src else 0
    for src, part in enumerate(dim_parts):
        for d in part:
            for s in range(max(1, salt)):
                dst = h((d[key], s), workers)
                d_new[dst].append((s, d))
                sent += dim_row_bytes if dst != src else 0
    out, task_rows = [], []
    for w in range(workers):
        lookup = {(s, d[key]): d for s, d in d_new[w]}
        rows = [{**f, **lookup[(s, f[key])]} for s, f in f_new[w] if (s, f[key]) in lookup]
        out.append(rows)
        task_rows.append(len(f_new[w]))
    return out, sent, task_rows


class ResultCache:
    """Cache results by (query text, table version); a new table version makes old entries unusable."""

    def __init__(self):
        self.store, self.hits, self.misses = {}, 0, 0

    def run(self, sql, version, compute):
        k = (sql, version)
        if k in self.store:
            self.hits += 1
        else:
            self.misses += 1
            self.store[k] = compute()
        return self.store[k]
