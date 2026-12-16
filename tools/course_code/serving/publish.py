"""Publishing a new gold version to a serving store, and caching in front of it.

In-place: upsert rows one by one into the live collection; a reader during the load can see two days mixed.
Alias swap: load into a new collection, validate it, then switch the alias the API reads in one step.
"""
from stores import Document, customers


def in_place(n=10_000, read_every=500):
    """Returns how many reads during the load saw a mix of day 1 and day 2."""
    live = Document()
    for r in customers(n, 1):
        live.upsert(r)
    mixed = reads = 0
    for i, r in enumerate(customers(n, 2)):
        live.upsert(r)
        if i % read_every == 0:                       # a report reading two customers at either end
            reads += 1
            days = {live.by_id(0)['day'], live.by_id(n - 1)['day']}
            mixed += len(days) > 1
    return mixed, reads


def alias_swap(n=10_000, read_every=500, expected=None):
    """Returns (mixed reads, reads, published) with validation before the switch."""
    collections = {'gold_v1': Document()}
    for r in customers(n, 1):
        collections['gold_v1'].upsert(r)
    alias = 'gold_v1'
    collections['gold_v2'] = Document()
    mixed = reads = 0
    new_rows = customers(n, 2)
    for i, r in enumerate(new_rows):
        collections['gold_v2'].upsert(r)
        if i % read_every == 0:
            reads += 1
            live = collections[alias]
            mixed += len({live.by_id(0)['day'], live.by_id(n - 1)['day']}) > 1
    ok = len(collections['gold_v2'].docs) == (expected if expected is not None else n)
    if ok:
        alias = 'gold_v2'                                # one atomic switch
    return mixed, reads, alias


def requests(n_req=20_000, n_keys=10_000):
    """Deterministic skewed key stream: a few keys are requested far more than others."""
    out, x = [], 12345
    for _ in range(n_req):
        x = (x * 1103515245 + 12345) % 2**31
        u = x / 2**31
        out.append(int(n_keys * u ** 4))              # skew: small ids are hot
    return out


def cache_aside(ttl_s, publish_every_s=300, req_per_s=20, n_req=20_000):
    """Hit rate and share of responses older than the latest publish."""
    cache, hits, stale = {}, 0, 0
    for i, key in enumerate(requests(n_req)):
        t = i / req_per_s
        version = int(t // publish_every_s)            # the store's current version at time t
        entry = cache.get(key)
        if entry and t - entry[1] < ttl_s:
            hits += 1
            stale += entry[0] < version
        else:
            cache[key] = (version, t)
    return hits / n_req, stale / n_req
