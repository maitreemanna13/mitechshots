"""Track 3: Distributed algorithms for data engineers. Simulations in plain Python, run at build time; Spark shown as not run."""
from dsaref.kit import chapter, complexity, diagram, followups, h3, mistakes, p, py, refs, table, tip, ul, untested, why

TRACK = {
    'slug': 'distributed', 'short': 'Distributed Algorithms', 'title': 'Distributed', 'accent': 'Algorithms', 'icon': 'network', 'tone': 'rose',
    'card': 'Partitioning, shuffling, distributed joins, streaming, and production scenarios at scale.',
    'when': 'go here once the classical ideas are solid: it shows what changes when data is split across machines and arrives as a stream.',
    'desc': 'Distributed algorithms for data engineers: cost models, partitioning, consistent hashing, distributed Top-K, skew and salting, joins, sketches, streaming windows, backpressure and work stealing, reconciliation, the same problems in Python, SQL and PySpark, and 30 production scenarios.',
    'lead': 'What changes when data no longer fits on one machine: cost is dominated by data movement, keys are not evenly spread, and answers must survive retries. Each idea is simulated in plain Python that runs when the page is built.',
}

SPARK_NOTE = 'needs a Spark cluster or a local Spark installation, which this site build does not run. The logic matches the Python simulation above.'
SPARK_TUNING = ('Spark SQL performance tuning', 'https://spark.apache.org/docs/latest/sql-performance-tuning.html')


def chapters():
    from dsaref import comparisons, scenarios
    return _core() + comparisons.chapters() + scenarios.chapters()


def _core():
    return [
        chapter('cost-model', 'From Big O to Distributed Cost', 'Intermediate',
            p('On one machine we count operations. On a cluster the expensive parts are different: reading from storage, **shuffling** data across the network (with serialization and often a write to local disk on both sides), **skew** (the slowest task sets the stage time) and **fault tolerance** (retries, checkpoints). A distributed job is roughly a sequence of stages separated by shuffles.'),
            table(('Cost', 'Single machine', 'Cluster'),
                  ('Computation', 'O(n) operations', 'O(n / P) per worker if evenly split'),
                  ('Data movement', 'Memory bandwidth', 'Bytes shuffled across the network, serialized, often spilled'),
                  ('Memory', 'One heap', 'Per executor; the biggest partition must fit or spill'),
                  ('Stragglers', 'Not applicable', 'Stage time = slowest task'),
                  ('Failures', 'Rare restart', 'Retries recompute lost partitions; checkpoints bound the work')),
            py('''
                def estimate(data_gb, shuffle_fraction, workers, disk_gb_s=0.2, net_gb_s=0.12):
                    """Back-of-envelope seconds per worker for: scan, then one shuffle of part of the data.
                    Assumed per-worker throughputs (not measurements): 0.2 GB/s read, 0.12 GB/s network."""
                    per_worker = data_gb / workers
                    scan = per_worker / disk_gb_s
                    shuffle = per_worker * shuffle_fraction / net_gb_s
                    return scan, shuffle

                print(f"{'data':>7} {'workers':>8} {'scan s':>7} {'shuffle s':>10}   (shuffle 30% of the input after filtering)")
                for gb, workers in ((100, 10), (1_000, 50), (10_000, 200)):
                    scan, shuffle = estimate(gb, 0.3, workers)
                    print(f"{gb:>6,}G {workers:>8} {scan:>7.0f} {shuffle:>10.0f}")
                scan, shuffle = estimate(1_000, 0.3, 50)
                print(f"filter early so only 5% is shuffled: shuffle {estimate(1_000, 0.05, 50)[1]:.0f} s instead of {shuffle:.0f} s")
            '''),
            p('These are **estimates under stated assumptions**, not benchmarks: real throughput depends on file format, compression, instance types and contention. Their value is in comparing plans: the plan that shuffles less, prunes more and avoids skew usually wins whatever the exact numbers.'),
            mistakes('Comparing algorithms by Big O alone when one of them shuffles the whole dataset.', 'Assuming work divides evenly: one hot key makes one task the bottleneck.'),
            refs(SPARK_TUNING, ('Dean and Ghemawat: MapReduce (OSDI 2004)', 'https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/'))),

        chapter('partitioning', 'Partitioning and Consistent Hashing', 'Intermediate',
            p('**Hash partitioning** (`hash(key) mod P`) spreads keys evenly and sends equal keys to the same partition, which is what joins and group-by need. **Range partitioning** keeps keys ordered, which suits range scans and global sorting, but needs good split points (Spark samples the data to choose them). Both suffer when P changes: with `mod P`, adding one node moves almost every key.'),
            p('**Consistent hashing** places nodes and keys on a ring; a key belongs to the next node clockwise. Adding a node moves only the keys in the arc it takes over, about 1/(N+1) of them. **Virtual nodes** (many points per node) even out the arcs. **Rendezvous (highest random weight) hashing** gives each key to the node with the highest `hash(key, node)`; it needs no ring and also moves about 1/(N+1) of keys.'),
            py('''
                import bisect, hashlib
                from collections import Counter

                def h(s):
                    return int.from_bytes(hashlib.blake2b(s.encode(), digest_size=8).digest(), "big")

                class Ring:
                    def __init__(self, nodes, vnodes=100):
                        self.points = sorted((h(f"{n}#{i}"), n) for n in nodes for i in range(vnodes))
                        self.keys = [p for p, _ in self.points]
                    def owner(self, key):
                        i = bisect.bisect(self.keys, h(key)) % len(self.points)
                        return self.points[i][1]

                def rendezvous(key, nodes):
                    return max(nodes, key=lambda n: h(f"{key}|{n}"))

                keys = [f"customer-{i}" for i in range(20_000)]
                before, after = [f"w{i}" for i in range(4)], [f"w{i}" for i in range(5)]
                moved_mod = sum(h(k) % 4 != h(k) % 5 for k in keys) / len(keys)
                r4, r5 = Ring(before), Ring(after)
                moved_ring = sum(r4.owner(k) != r5.owner(k) for k in keys) / len(keys)
                moved_hrw = sum(rendezvous(k, before) != rendezvous(k, after) for k in keys) / len(keys)
                print(f"keys moved when adding a 5th worker: mod-N {moved_mod:.0%}, ring {moved_ring:.0%}, rendezvous {moved_hrw:.0%} (ideal 20%)")
                for v in (1, 100):
                    load = Counter(Ring(after, v).owner(k) for k in keys)
                    print(f"ring with {v:>3} virtual nodes per worker: largest share {max(load.values()) / len(keys):.0%} (ideal 20%)")
                assert moved_mod > 0.7 and moved_ring < 0.3 and moved_hrw < 0.3
            '''),
            table(('Scheme', 'Balance', 'Keys moved when N changes', 'Ordered scans', 'Used for'),
                  ('hash mod N', 'Good', 'Almost all', 'No', 'Shuffles within one job (N fixed)'),
                  ('Range', 'Needs good split points', 'Only split ranges', 'Yes', 'Sorted output, range queries'),
                  ('Consistent hashing with virtual nodes', 'Good', 'About 1/(N+1)', 'No', 'Caches, key-value stores'),
                  ('Rendezvous hashing', 'Good', 'About 1/(N+1)', 'No', 'Choosing a worker or replica for a key')),
            tip('Kafka assigns a keyed record to a partition by hashing the key, so records with the same key stay in order in one partition. Adding partitions to a topic changes the mapping for existing keys, which breaks per-key ordering across the change.'),
            refs(('Karger et al.: Consistent hashing (STOC 1997)', 'https://doi.org/10.1145/258533.258660'),
                 ('Apache Kafka documentation: producer partitioning', 'https://kafka.apache.org/documentation/#producerconfigs_partitioner.class'))),

        chapter('aggregation-topk', 'Distributed Aggregation and Top-K', 'Advanced',
            p('Aggregations that are **associative and commutative** (sum, count, min, max) can be combined in any order. Engines compute **partial aggregates** on each partition before the shuffle (a combiner), so only one row per key per partition crosses the network. Averages are carried as (sum, count). Medians and exact distinct counts are not decomposable this way: they need all values or a sketch.'),
            h3('The Top-K trap'),
            p('"Top 3 customers by revenue" needs **totals per customer**. If the data is not partitioned by customer, a customer\'s revenue is spread over partitions, and the global winner may not be in any partition\'s local top 3.'),
            py('''
                import heapq
                from collections import Counter

                partitions = [  # (customer, amount) rows as they happen to be stored in 3 files
                    [("A", 50), ("B", 45), ("X", 40), ("C", 30)],
                    [("E", 55), ("F", 48), ("Y", 42), ("C", 25)],
                    [("G", 60), ("H", 52), ("Z", 44), ("C", 22)],
                ]
                totals = Counter()
                for part in partitions:
                    for c, amt in part:
                        totals[c] += amt
                truth = heapq.nlargest(3, totals.items(), key=lambda kv: kv[1])

                wrong = Counter()                      # local top 3 of partial sums, then merge
                for part in partitions:
                    local = Counter()
                    for c, amt in part:
                        local[c] += amt
                    for c, amt in heapq.nlargest(3, local.items(), key=lambda kv: kv[1]):
                        wrong[c] += amt
                wrong_top = heapq.nlargest(3, wrong.items(), key=lambda kv: kv[1])

                print("correct (aggregate first):", truth)
                print("wrong (local top 3 first):", wrong_top)
                assert truth[0] == ("C", 77) and "C" not in dict(wrong_top)

                by_key = [Counter() for _ in range(3)]  # correct and cheap: shuffle by customer, then local top 3 is exact
                for part in partitions:
                    for c, amt in part:
                        by_key[hash(c) % 3][c] += amt
                merged = heapq.nlargest(3, (kv for p in by_key for kv in heapq.nlargest(3, p.items(), key=lambda kv: kv[1])), key=lambda kv: kv[1])
                assert merged == truth
                print("shuffle by customer, local top 3, merge:", merged)
            '''),
            p('Local Top-K then merge **is** correct when each key lives in exactly one partition, and for Top-K of **individual rows** (top 10 transactions). It is wrong for Top-K of totals over unpartitioned data, as shown. **Tree aggregation** combines partial results in several levels (for example 1,000 partitions to 30 to 1) so the driver is not flooded.'),
            untested('''
                from pyspark.sql import functions as F

                top3 = (transactions
                        .groupBy("customer_id").agg(F.sum("amount").alias("revenue"))   # partial + final aggregation
                        .orderBy(F.desc("revenue"), "customer_id")
                        .limit(3))                                                     # planned as a take-ordered step
            ''', 'PySpark', SPARK_NOTE),
            mistakes('Merging local top-K lists of partial sums.', 'Averaging per-partition averages: weight by counts instead.'),
            refs(('Spark RDD programming guide: shuffle operations', 'https://spark.apache.org/docs/latest/rdd-programming-guide.html#shuffle-operations'))),

        chapter('skew', 'Data Skew and Salting', 'Advanced',
            p('Real keys follow skewed distributions: a few customers, products or null values carry most rows. After a shuffle, the partition holding the hot key does most of the work. **Salting** splits a hot key into several sub-keys `(key, salt)` for a first aggregation, then removes the salt and aggregates again. It works for decomposable aggregations; for joins, the other side must be replicated once per salt value.'),
            py('''
                import random, zlib
                from collections import Counter

                rng = random.Random(42)
                customers = [f"c{i}" for i in range(1_000)]
                weights = [1 / (i + 1) ** 1.2 for i in range(1_000)]          # Zipf-like: c0 is very hot
                rows = rng.choices(customers, weights, k=200_000)

                def part(key, n=20):
                    return zlib.crc32(key.encode()) % n

                plain = Counter(part(c) for c in rows)
                SALTS = 16
                salted_rows = [(c, rng.randrange(SALTS)) for c in rows]
                salted = Counter(part(f"{c}#{s}") for c, s in salted_rows)

                stage1 = Counter((c, s) for c, s in salted_rows)               # partial counts per salted key
                stage2 = Counter()
                for (c, _), n in stage1.items():
                    stage2[c] += n                                             # drop the salt, combine
                assert stage2 == Counter(rows)

                ideal = len(rows) / 20
                print(f"hot key c0 holds {Counter(rows)['c0'] / len(rows):.0%} of rows")
                print(f"largest partition: {max(plain.values()) / ideal:.1f}x the average without salt, "
                      f"{max(salted.values()) / ideal:.1f}x with {SALTS} salts")
            '''),
            ul('**Find skew first**: count rows per key (or approximate with a sketch) and look at task time and shuffle read size per task in the Spark UI.',
               '**Nulls** are often the hottest key: filter or handle them separately before a join.',
               '**Adaptive Query Execution** in Spark 3 can split skewed partitions in sort-merge joins automatically (`spark.sql.adaptive.skewJoin.enabled`); check the documented thresholds before relying on it.',
               '**Salt only hot keys** to avoid multiplying the other side of a join for every key.'),
            refs(SPARK_TUNING)),

        chapter('joins', 'Distributed Joins and Their Costs', 'Advanced',
            table(('Strategy', 'How', 'Network cost', 'Good when'),
                  ('Broadcast hash join', 'Copy the small table to every executor; probe with the big one locally', 'small × executors', 'One side fits comfortably in memory (Spark broadcasts automatically below `spark.sql.autoBroadcastJoinThreshold`, 10 MB by default)'),
                  ('Shuffle hash join', 'Shuffle both sides by key; build a hash table per partition', 'both sides once', 'Each partition of the smaller side fits in memory'),
                  ('Sort-merge join', 'Shuffle both by key, sort each partition, merge', 'both sides once, plus sort and spill', 'Both sides large; robust because sorted runs spill well'),
                  ('Bucketed join', 'Both tables pre-partitioned by the key into the same number of buckets', 'none for the join', 'Repeated joins on the same key')),
            p('Every join also pays for its **output**: a key with 1,000 rows on each side produces 1,000,000 rows. Check join keys for duplicates before blaming the algorithm.'),
            py('''
                from collections import defaultdict

                def broadcast_join(big_partitions, small):
                    table = defaultdict(list)
                    for k, v in small:
                        table[k].append(v)
                    return [(k, a, b) for part in big_partitions for k, a in part for b in table.get(k, [])]

                def sort_merge_join(left, right):
                    left, right = sorted(left), sorted(right)
                    i = j = 0
                    out = []
                    while i < len(left) and j < len(right):
                        if left[i][0] < right[j][0]:
                            i += 1
                        elif left[i][0] > right[j][0]:
                            j += 1
                        else:
                            k = left[i][0]
                            i2 = i
                            while i2 < len(left) and left[i2][0] == k:
                                i2 += 1
                            j2 = j
                            while j2 < len(right) and right[j2][0] == k:
                                j2 += 1
                            out += [(k, a, b) for _, a in left[i:i2] for _, b in right[j:j2]]   # all pairs for this key
                            i, j = i2, j2
                    return out

                orders = [[("p1", 10), ("p2", 5)], [("p1", 7), ("p3", 1)]]
                products = [("p1", "pen"), ("p2", "ink")]
                bj = sorted(broadcast_join(orders, products))
                assert bj == sorted(sort_merge_join([r for p in orders for r in p], products))
                assert ("p3", 1, None) not in bj                                     # inner join drops p3
                dup_left = [("k", i) for i in range(1_000)]
                dup_right = [("k", i) for i in range(1_000)]
                print("join result:", bj)
                print("rows out of a join on one duplicated key, 1,000 x 1,000:", len(sort_merge_join(dup_left, dup_right)))
            '''),
            untested('''
                from pyspark.sql import functions as F

                enriched = orders.join(F.broadcast(products), "product_id", "left")   # force a broadcast hash join
                enriched.explain()                                                   # look for BroadcastHashJoin in the plan
            ''', 'PySpark', SPARK_NOTE),
            mistakes('Broadcasting a table that is small on disk but large in memory after decompression.', 'Ignoring duplicate join keys that multiply rows.'),
            refs(SPARK_TUNING, ('Spark SQL join strategy hints', 'https://spark.apache.org/docs/latest/sql-ref-syntax-qry-select-hints.html'))),

        chapter('sketches', 'Probabilistic Data Structures', 'Expert',
            p('Sketches answer a question approximately in small, fixed memory, and most of them **merge**: sketches built on separate partitions combine into the sketch of the whole. That makes them natural for distributed and streaming systems. Use exact computation when the answer feeds money, compliance or anything that must reconcile exactly.'),
            py('''
                import hashlib, math, random

                def h64(x, seed=0):
                    return int.from_bytes(hashlib.blake2b(f"{seed}:{x}".encode(), digest_size=8).digest(), "big")

                class Bloom:
                    def __init__(self, m_bits, k):
                        self.m, self.k, self.bits = m_bits, k, bytearray(m_bits // 8 + 1)
                    def _pos(self, x):
                        a, b = h64(x, 1), h64(x, 2)
                        return [(a + i * b) % self.m for i in range(self.k)]      # double hashing
                    def add(self, x):
                        for p in self._pos(x):
                            self.bits[p // 8] |= 1 << (p % 8)
                    def __contains__(self, x):
                        return all(self.bits[p // 8] >> (p % 8) & 1 for p in self._pos(x))

                n, m, k = 10_000, 100_000, 7
                bf = Bloom(m, k)
                for i in range(n):
                    bf.add(f"event-{i}")
                assert all(f"event-{i}" in bf for i in range(n))                  # never a false negative
                fp = sum(f"other-{i}" in bf for i in range(20_000)) / 20_000
                print(f"Bloom filter {m // 8 // 1024} KiB for {n:,} ids: false positive rate {fp:.2%} (theory {(1 - math.exp(-k * n / m)) ** k:.2%})")

                class HLL:
                    def __init__(self, p=10):
                        self.p, self.m, self.reg = p, 1 << p, [0] * (1 << p)
                    def add(self, x):
                        v = h64(x)
                        idx, rest = v >> (64 - self.p), v & ((1 << (64 - self.p)) - 1)
                        rank = (64 - self.p) - rest.bit_length() + 1
                        self.reg[idx] = max(self.reg[idx], rank)
                    def merge(self, other):
                        self.reg = [max(a, b) for a, b in zip(self.reg, other.reg)]
                    def count(self):
                        alpha = 0.7213 / (1 + 1.079 / self.m)
                        est = alpha * self.m ** 2 / sum(2.0 ** -r for r in self.reg)
                        zeros = self.reg.count(0)
                        if est <= 2.5 * self.m and zeros:
                            est = self.m * math.log(self.m / zeros)                     # small-range correction
                        return est

                a, b = HLL(), HLL()
                for i in range(60_000):
                    a.add(f"user-{i}")
                for i in range(40_000, 100_000):
                    b.add(f"user-{i}")
                a.merge(b)                                                             # union of two partitions
                est = a.count()
                print(f"HyperLogLog, {a.m} registers (~{a.m * 6 // 8} bytes): {est:,.0f} distinct users estimated, "
                      f"true 100,000, error {abs(est - 100_000) / 1000:.1f}% (typical 1.04/sqrt(m) = {104 / math.sqrt(a.m):.1f}%)")

                class CountMin:
                    def __init__(self, width, depth):
                        self.w, self.d = width, depth
                        self.t = [[0] * width for _ in range(depth)]
                    def add(self, x, c=1):
                        for r in range(self.d):
                            self.t[r][h64(x, r) % self.w] += c
                    def estimate(self, x):
                        return min(self.t[r][h64(x, r) % self.w] for r in range(self.d))

                rng = random.Random(5)
                stream = rng.choices([f"page-{i}" for i in range(5_000)], [1 / (i + 1) for i in range(5_000)], k=100_000)
                cms, exact = CountMin(2_000, 5), {}
                for x in stream:
                    cms.add(x); exact[x] = exact.get(x, 0) + 1
                over = [cms.estimate(x) - c for x, c in exact.items()]
                assert min(over) >= 0                                                 # never underestimates
                print(f"Count-Min 2,000 x 5 counters: page-0 exact {exact['page-0']:,}, estimate {cms.estimate('page-0'):,}; "
                      f"worst overestimate {max(over)} (bound about e/width x N = {math.e / 2000 * len(stream):.0f})")
            '''),
            h3('Cuckoo filter: membership with deletes'),
            p('A Bloom filter cannot delete: clearing a bit may erase other items. A **Cuckoo filter** stores a short **fingerprint** of each item in one of two buckets. The second bucket is computed from the first and the fingerprint alone (`i XOR hash(fp)`), so an entry can be moved during an insert, or deleted, without the original item. When both buckets are full, an insert evicts a resident to its other bucket, like cuckoo hashing.'),
            py('''
                import hashlib, random

                def h64(s):
                    return int.from_bytes(hashlib.blake2b(s.encode(), digest_size=8).digest(), "big")

                class CuckooFilter:
                    """Buckets of 4 slots holding 8-bit fingerprints; each item has two candidate buckets."""
                    def __init__(self, n_buckets, slots=4, max_kicks=500, seed=1):
                        assert n_buckets & (n_buckets - 1) == 0, "a power of two keeps the XOR trick symmetric"
                        self.b, self.slots, self.max_kicks = n_buckets, slots, max_kicks
                        self.t = [[] for _ in range(n_buckets)]
                        self.rng = random.Random(seed)
                    def _fp_and_buckets(self, x):
                        v = h64(x)
                        fp = (v >> 56) or 1                                     # 8-bit fingerprint, never 0
                        i1 = v % self.b
                        return fp, i1, self._alt(i1, fp)
                    def _alt(self, i, fp):
                        return (i ^ h64(str(fp))) % self.b                      # partial-key cuckoo: needs only i and fp
                    def add(self, x):
                        fp, i1, i2 = self._fp_and_buckets(x)
                        for i in (i1, i2):
                            if len(self.t[i]) < self.slots:
                                self.t[i].append(fp); return True
                        i = self.rng.choice((i1, i2))
                        for _ in range(self.max_kicks):                         # evict a resident and move it to its other bucket
                            j = self.rng.randrange(len(self.t[i]))
                            fp, self.t[i][j] = self.t[i][j], fp
                            i = self._alt(i, fp)
                            if len(self.t[i]) < self.slots:
                                self.t[i].append(fp); return True
                        return False                                            # table too full (a real filter would resize)
                    def __contains__(self, x):
                        fp, i1, i2 = self._fp_and_buckets(x)
                        return fp in self.t[i1] or fp in self.t[i2]
                    def remove(self, x):                                        # only safe for items that were really added
                        fp, i1, i2 = self._fp_and_buckets(x)
                        for i in (i1, i2):
                            if fp in self.t[i]:
                                self.t[i].remove(fp); return True
                        return False

                cf = CuckooFilter(1024)                                         # 4,096 slots
                ids = [f"order-{i}" for i in range(3_500)]
                assert all(cf.add(x) for x in ids)
                assert all(x in cf for x in ids)                                # no false negatives
                for x in ids[:1_000]:
                    assert cf.remove(x)
                assert all(x in cf for x in ids[1_000:])                        # deleting never hides the others
                others = [f"refund-{i}" for i in range(20_000)]
                fp_rate = sum(x in cf for x in others) / len(others)
                print(f"after 3,500 adds and 1,000 deletes: load {sum(map(len, cf.t)) / 4096:.0%}, false positives {fp_rate:.2%} "
                      f"(bound about 2·4/256 = {8 / 256:.1%} when full)")
                assert fp_rate < 0.04

                full = CuckooFilter(1024)
                added = 0
                while full.add(f"x-{added}"):
                    added += 1
                print(f"first failed insert at {added / 4096:.1%} load")
                assert added / 4096 > 0.85
            '''),
            p('Deleting an item that was never added can remove another item\N{RIGHT SINGLE QUOTATION MARK}s fingerprint, causing a false negative, so only delete what you know you inserted. The same item can be added at most 2 × slots times. False positives grow with load: about 2 × slots / 2^(fingerprint bits).'),
            h3('MinHash: how similar are two sets?'),
            p('For a random hash function, the chance that two sets have the same minimum hash equals their **Jaccard similarity** |A ∩ B| / |A ∪ B|. Keep k minimum hashes per set (the **signature**) and count matching positions. Signatures are small, fixed-size and mergeable, so near-duplicate tables, documents or customer lists can be compared without comparing the full sets. **Locality-sensitive hashing** splits the signature into bands so that only pairs sharing a band are compared.'),
            py('''
                import hashlib, random

                P = (1 << 61) - 1                                               # a Mersenne prime for the hash family

                def base_hash(x):
                    return int.from_bytes(hashlib.blake2b(str(x).encode(), digest_size=8).digest(), "big")

                rng = random.Random(7)
                K = 256
                FAMILY = [(rng.randrange(1, P), rng.randrange(P)) for _ in range(K)]   # K independent-ish hash functions

                def signature(items):
                    hs = [base_hash(x) for x in items]
                    return [min((a * h + b) % P for h in hs) for a, b in FAMILY]

                def estimate(s1, s2):
                    return sum(x == y for x, y in zip(s1, s2)) / len(s1)       # P(min-hashes equal) = Jaccard similarity

                # Two customer tables that share 600 of their ids
                a = set(range(0, 1_000))
                b = set(range(400, 1_400))
                true_j = len(a & b) / len(a | b)
                sa, sb = signature(a), signature(b)
                est = estimate(sa, sb)
                print(f"true Jaccard {true_j:.3f}, MinHash estimate with {K} hashes {est:.3f}")
                assert abs(est - true_j) < 0.12                                 # standard error sqrt(J(1-J)/K) is about 0.03

                # Mergeable: the signature of a union is the element-wise minimum
                assert signature(a | b) == [min(x, y) for x, y in zip(sa, sb)]

                # LSH banding: 32 bands of 8 rows make pairs above about 0.65 similarity likely candidates
                bands, rows = 32, 8
                for j in (0.3, 0.5, 0.65, 0.8, 0.9):
                    print(f"similarity {j:.2f}: chance to share at least one band = {1 - (1 - j ** rows) ** bands:.3f}")
            '''),
            tip('Use MinHash plus LSH to find near-duplicate records or overlapping datasets across thousands of tables; confirm the candidate pairs with an exact comparison.'),
            table(('Structure', 'Answers', 'Error', 'Memory', 'Mergeable'),
                  ('Bloom filter', 'Have I seen x?', 'False positives only; rate set by bits per item and k', '~10 bits per item for 1%', 'Yes (bitwise OR, same size and hashes)'),
                  ('Counting Bloom filter', 'Membership with deletes', 'As Bloom; counters can overflow', '~4x a Bloom filter', 'Yes (add counters)'),
                  ('Cuckoo filter', 'Membership with deletes', 'False positives only', 'Often below Bloom at low error rates', 'Not simply'),
                  ('HyperLogLog', 'How many distinct?', 'About 1.04/√m relative standard error', 'm registers of 6 bits', 'Yes (register-wise max)'),
                  ('Count-Min sketch', 'How often did x occur?', 'Overestimates only, by at most εN with probability 1-δ', 'width × depth counters', 'Yes (add tables)'),
                  ('MinHash', 'How similar are two sets?', 'Jaccard estimate error about 1/√k', 'k hash minima per set', 'Yes (element-wise min)'),
                  ('Reservoir sample', 'A uniform sample of fixed size k', 'Exact sampling distribution', 'k items', 'Yes, with weighted merging'),
                  ('t-digest, KLL', 'Quantiles (median, p99)', 'Rank error bounded (KLL) or small at the tails (t-digest)', 'Hundreds to thousands of entries', 'Yes')),
            p('**Reservoir sampling, random sampling and quantile sketches answer different questions.** A reservoir keeps a uniform sample of exactly k items from a stream of unknown length. A Bernoulli sample (`rand() < 0.01`) keeps each row independently, so its size varies, and needs no knowledge of the total. A quantile sketch does not keep a sample at all: it keeps a compressed summary designed to answer "what is the p99?" with a bounded error. Estimating a p99 from a small uniform sample is much less accurate in the tails.'),
            mistakes('Treating a Bloom filter hit as proof that an item exists: a hit can be a false positive; only a miss is certain.', 'Merging sketches built with different sizes or hash seeds.',
                     'Reporting approximate distinct counts in a finance reconciliation.'),
            refs(('Flajolet et al.: HyperLogLog (2007)', 'https://algo.inria.fr/flajolet/Publications/FlFuGaMe07.pdf'),
                 ('Cormode and Muthukrishnan: Count-Min sketch', 'https://dsf.berkeley.edu/cs286/papers/countmin-latin2004.pdf'),
                 ('Apache DataSketches', 'https://datasketches.apache.org/'))),

        chapter('streaming', 'Streaming Windows, Watermarks and Late Data', 'Expert',
            p('A stream is unbounded, so aggregations happen over **windows**: **tumbling** (fixed, non-overlapping), **sliding** (fixed size, overlapping) and **session** (closed after a gap of inactivity). **Event time** is when something happened; **processing time** is when the system saw it. Events arrive late and out of order, so an event-time window can only be finalised once the **watermark**, the system\'s estimate that "no older events will arrive", passes its end. Later events are dropped or sent to a correction path.'),
            p('This differs from the array "sliding window" pattern: there the data is complete and ordered; here it is neither, and state must be bounded and recoverable.'),
            py('''
                from collections import defaultdict

                WINDOW, LATENESS = 60, 30                       # 1-minute tumbling windows, 30 s allowed lateness
                arrivals = [  # (event_time_s, amount) in arrival order: out of order and one very late
                    (5, 10), (62, 5), (30, 7), (65, 1), (58, 2), (118, 4), (125, 3), (70, 8), (40, 9), (190, 6)]
                open_windows, closed, dropped, watermark = defaultdict(int), {}, [], float("-inf")
                for t, amount in arrivals:
                    watermark = max(watermark, t - LATENESS)    # max event time seen minus allowed lateness
                    start = t - t % WINDOW
                    if start + WINDOW <= watermark:
                        dropped.append((t, amount))             # its window is already final
                    else:
                        open_windows[start] += amount
                    for s in [s for s in open_windows if s + WINDOW <= watermark]:
                        closed[s] = open_windows.pop(s)         # emit final result and free its state
                print("final windows:", closed, "| still open:", dict(open_windows), "| dropped as too late:", dropped)
                assert closed == {0: 19, 60: 18} and dropped == [(40, 9)]

                def sessions(times, gap):
                    out, cur = [], []
                    for t in sorted(times):
                        if cur and t - cur[-1] > gap:
                            out.append((cur[0], cur[-1])); cur = []
                        cur.append(t)
                    return out + ([(cur[0], cur[-1])] if cur else [])
                assert sessions([1, 3, 20, 22, 60], gap=10) == [(1, 3), (20, 22), (60, 60)] and sessions([], 5) == []
                print("sessions with a 10 s gap:", sessions([1, 3, 20, 22, 60], gap=10))
            '''),
            h3('Session windows with out-of-order and late events'),
            p('In a stream, a session cannot be cut by sorting: events arrive out of order and a late event can **bridge** two sessions into one. Engines give each event its own window [t, t + gap), merge overlapping windows per key, and emit a session once the watermark passes its end. An event whose window would end before the watermark is dropped, even if it overlaps a session already emitted: emitted results are not reopened.'),
            py('''
                import random

                def sessionize(arrivals, gap, lateness):
                    """Event-time session windows per user with a watermark. Each event opens [t, t + gap);
                    overlapping windows merge; a session is final once its end is at or below the watermark."""
                    open_, closed, dropped, wm = {}, [], [], float("-inf")
                    for user, t in arrivals:
                        wm = max(wm, t - lateness)
                        start, end, n = t, t + gap, 1
                        keep = []
                        for s, e, c in open_.get(user, []):
                            if s < end and start < e:                           # overlaps: merge (one event can bridge two sessions)
                                start, end, n = min(start, s), max(end, e), n + c
                            else:
                                keep.append((s, e, c))
                        if end <= wm:                                           # merged with nothing open and already final
                            dropped.append((user, t))
                        else:
                            keep.append((start, end, n))
                        open_[user] = keep
                        for u in open_:                                         # emit sessions the watermark has passed
                            done = [w for w in open_[u] if w[1] <= wm]
                            closed += [(u, *w) for w in done]
                            open_[u] = [w for w in open_[u] if w[1] > wm]
                    closed += [(u, *w) for u in open_ for w in open_[u]]       # end of input: flush everything
                    return sorted(closed), dropped

                def batch_sessions(events, gap):
                    """Reference answer for complete data: sort per user and split where the gap is at least `gap`."""
                    out = []
                    for u in sorted({u for u, _ in events}):
                        ts = sorted(t for v, t in events if v == u)
                        start = prev = ts[0]; n = 1
                        for t in ts[1:]:
                            if t - prev >= gap:
                                out.append((u, start, prev + gap, n)); start, n = t, 0
                            prev = t; n += 1
                        out.append((u, start, prev + gap, n))
                    return sorted(out)

                GAP = 30
                arrivals = [("ann", 0), ("bob", 5), ("ann", 20), ("ann", 70), ("ann", 45), ("bob", 120), ("ann", 10), ("bob", 30), ("ann", 200)]
                sessions, dropped = sessionize(arrivals, GAP, lateness=40)
                print("sessions (user, start, end, events):", sessions)
                print("dropped as too late:", dropped)
                assert dropped == [("bob", 30)]
                assert ("ann", 0, 100, 5) in sessions                           # 45 arrived late and bridged [0, 50) and [70, 100)

                rng = random.Random(3)                                           # with unlimited lateness, streaming equals batch
                for _ in range(200):
                    evs = [(rng.choice("ab"), rng.randrange(300)) for _ in range(rng.randrange(1, 25))]
                    got, lost = sessionize(evs, GAP, lateness=float("inf"))
                    assert not lost and got == batch_sessions(evs, GAP), evs
                print("200 random shuffled streams match the batch answer when nothing is late")
            '''),
            untested('''
                from pyspark.sql import functions as F

                per_session = (events
                               .withWatermark("event_time", "40 seconds")
                               .groupBy("user", F.session_window("event_time", "30 seconds"))   # Spark 3.2+
                               .agg(F.count("*").alias("events")))
            ''', 'PySpark', SPARK_NOTE),
            h3('Deduplication with bounded state'),
            py('''
                class Deduper:
                    """Drop repeated event ids seen within `ttl` seconds of event time; forget older ids."""
                    def __init__(self, ttl):
                        self.ttl, self.seen = ttl, {}
                    def accept(self, event_id, t):
                        for k in [k for k, ts in self.seen.items() if ts < t - self.ttl]:
                            del self.seen[k]                    # a real engine evicts by timers, not a scan
                        if event_id in self.seen:
                            return False
                        self.seen[event_id] = t
                        return True

                d = Deduper(ttl=600)
                events = [("e1", 0), ("e2", 5), ("e1", 30), ("e3", 700), ("e1", 900)]
                kept = [e for e in events if d.accept(*e)]
                assert kept == [("e1", 0), ("e2", 5), ("e3", 700), ("e1", 900)]
                print("kept:", kept, "| ids in state:", sorted(d.seen))
            '''),
            p('The last `e1` is accepted because its first copy left the state: bounded state trades memory for a dedup horizon. Choose the TTL from how late duplicates can really arrive (producer retries, replays).'),
            untested('''
                from pyspark.sql import functions as F

                per_minute = (events
                              .withWatermark("event_time", "30 seconds")
                              .dropDuplicatesWithinWatermark(["event_id"])        # Spark 3.5+
                              .groupBy(F.window("event_time", "1 minute"))
                              .agg(F.sum("amount").alias("amount")))
            ''', 'PySpark', SPARK_NOTE),
            p('**Exactly-once** in streaming engines means each input affects the state and output once, provided the source can replay and the sink is idempotent or transactional. It does not stop an external side effect, such as an email sent from inside a task, from happening twice on a retry.'),
            refs(('Spark Structured Streaming programming guide', 'https://spark.apache.org/docs/latest/structured-streaming-programming-guide.html'),
                 ('Apache Flink: timely stream processing', 'https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/'))),

        chapter('flow-control', 'Backpressure and Work Stealing', 'Advanced',
            p('Two scheduling problems decide whether a pipeline stays healthy under load. **Backpressure** handles a producer that is faster than its consumer. **Work stealing** handles work that is unevenly split across workers. Both are simulated below in plain Python; the numbers come from the simulation, not from measuring a real system.'),
            h3('Backpressure: what happens when the consumer is slower'),
            p('If events arrive faster than they are processed, they must go somewhere. There are three choices: **buffer** them (memory grows until the process fails), **drop** them (fresh results, lost data), or **slow the producer down** (backpressure: the backlog moves upstream to something that can hold it, such as Kafka). By Little\N{RIGHT SINGLE QUOTATION MARK}s law, waiting time = items waiting / throughput, so any backlog shows up as lag.'),
            py('''
                from collections import deque

                def simulate(produce, consume, capacity, policy, seconds):
                    """One-second ticks. produce(t) = events the source emits at second t; the consumer handles `consume` per second.
                    policy: 'unbounded' (buffer everything in memory), 'drop' (discard what does not fit),
                            'block' (the source keeps what does not fit, as unread Kafka offsets do)."""
                    source, buf = deque(), deque()                              # each entry is the second the event was produced
                    dropped = max_buf = max_lag = done = 0
                    for t in range(seconds):
                        source.extend([t] * produce(t))
                        room = len(source) if policy == "unbounded" else capacity - len(buf)
                        for _ in range(min(room, len(source))):
                            buf.append(source.popleft())
                        if policy == "drop":
                            dropped += len(source); source.clear()
                        for _ in range(min(consume, len(buf))):
                            max_lag = max(max_lag, t - buf.popleft()); done += 1
                        max_buf = max(max_buf, len(buf))
                    return dict(done=done, dropped=dropped, max_in_memory=max_buf, max_lag_s=max_lag, left_at_source=len(source))

                steady = lambda t: 120                                          # the source is 20% faster than the consumer
                results = {pol: simulate(steady, consume=100, capacity=500, policy=pol, seconds=600) for pol in ("unbounded", "drop", "block")}
                for pol, r in results.items():
                    print(f"overload, {pol:>9}: {r}")
                assert results["unbounded"]["max_in_memory"] == 20 * 600                    # memory grows until the process dies
                assert results["drop"]["dropped"] > 0 and results["drop"]["max_lag_s"] <= 5  # fresh but lossy
                assert results["block"]["dropped"] == 0 and results["block"]["max_in_memory"] <= 500
                assert results["block"]["max_lag_s"] == results["unbounded"]["max_lag_s"]   # same lag, but held by the source

                bursty = lambda t: 300 if t % 60 < 10 else 50                   # bursts, but about 92 per second on average
                for cap in (300, 3_000):
                    r = simulate(bursty, consume=100, capacity=cap, policy="block", seconds=600)
                    print(f"bursty, block, buffer {cap:>5}: {r}")
                small, big = (simulate(bursty, 100, c, "block", 600) for c in (300, 3_000))
                assert small["max_lag_s"] == big["max_lag_s"] and small["left_at_source"] == big["left_at_source"] == 0
            '''),
            p('Under sustained overload no buffer size helps: blocking keeps memory flat and moves the lag to the source, where it is visible (consumer lag) and durable, and the fix is more consumers or cheaper processing. For bursts that average below capacity, a small buffer is enough when the source can hold data; a bigger buffer only uses more memory.'),
            table(('System', 'How backpressure works'),
                  ('Kafka consumers', 'Pull-based: a slow consumer simply reads less, and lag accumulates in the retained log'),
                  ('Spark Structured Streaming', 'Each micro-batch reads a bounded range; `maxOffsetsPerTrigger` caps it for Kafka'),
                  ('Flink', 'Credit-based flow control between tasks: a sender transmits only when the receiver has granted buffer credits'),
                  ('Reactive Streams, gRPC streams', 'The subscriber requests n items at a time (demand signalling)')),
            untested('''
                stream = (spark.readStream.format("kafka")
                          .option("kafka.bootstrap.servers", "broker:9092")
                          .option("subscribe", "orders")
                          .option("maxOffsetsPerTrigger", 100000)        # bound each micro-batch
                          .load())
            ''', 'PySpark', SPARK_NOTE),
            h3('Work stealing: balancing uneven tasks'),
            p('Splitting work into equal-sized chunks up front fails when task costs are skewed: one worker gets the heavy chunk and the rest sit idle. A **shared queue** lets every free worker take the next task, but every worker contends for one queue. **Work stealing** gives each worker its own deque: it takes from its own back end (recently added, cache-warm work), and an idle worker steals from the front end of another worker\N{RIGHT SINGLE QUOTATION MARK}s deque, usually the oldest and largest pieces.'),
            py('''
                import heapq, random
                from collections import deque

                def static_split(tasks, workers):
                    """Each worker gets one contiguous chunk up front, as a fixed partitioning does."""
                    size = -(-len(tasks) // workers)
                    return max(sum(tasks[i:i + size]) for i in range(0, len(tasks), size))

                def shared_queue(tasks, workers):
                    """Free workers take the next task from one central queue (how a Spark driver hands out tasks)."""
                    free = [0.0] * workers
                    for d in tasks:
                        heapq.heappush(free, heapq.heappop(free) + d)
                    return max(free)

                def work_stealing(tasks, workers, steal_cost=0.05):
                    """Each worker owns a deque of its chunk and pops from the back; an idle worker steals
                    from the front of the fullest deque, paying a small cost per steal."""
                    size = -(-len(tasks) // workers)
                    deques = [deque(tasks[i * size:(i + 1) * size]) for i in range(workers)]
                    clock, steals = [(0.0, w) for w in range(workers)], 0
                    finish = 0.0
                    while clock:
                        now, w = heapq.heappop(clock)
                        if deques[w]:
                            d = deques[w].pop()
                        else:
                            victim = max(range(workers), key=lambda v: len(deques[v]))
                            if not deques[victim]:
                                finish = max(finish, now); continue          # nothing left anywhere: this worker retires
                            d = deques[victim].popleft() + steal_cost; steals += 1
                        heapq.heappush(clock, (now + d, w))
                    return finish, steals

                rng = random.Random(11)
                # 400 tasks; the first 50 are 20x heavier (one skewed date range, say), so they land on the first chunks
                tasks = [rng.uniform(15, 25) for _ in range(50)] + [rng.uniform(0.5, 1.5) for _ in range(350)]
                W = 8
                total, biggest = sum(tasks), max(tasks)
                lower = max(total / W, biggest)
                static = static_split(tasks, W)
                shared = shared_queue(tasks, W)
                stolen, steals = work_stealing(tasks, W)
                print(f"lower bound {lower:.0f} | static chunks {static:.0f} | shared queue {shared:.0f} | work stealing {stolen:.0f} ({steals} steals)")
                assert stolen < static and shared < static
                assert shared <= total / W + biggest                            # list scheduling bound (Graham)
                assert stolen <= total / W + biggest + 0.05 * steals
            '''),
            p('Any scheme in which a free worker always takes available work finishes within total / workers + the largest task (Graham\N{RIGHT SINGLE QUOTATION MARK}s list-scheduling bound). Static chunks have no such guarantee. Work stealing is used by Java\N{RIGHT SINGLE QUOTATION MARK}s ForkJoinPool, the Go runtime scheduler, Rust\N{RIGHT SINGLE QUOTATION MARK}s Rayon and Tokio, and Intel TBB. Spark does not steal: its driver hands tasks to free executor slots from a shared queue, so the defences against skew are many small tasks, adaptive skew-join splitting and speculative execution of stragglers.'),
            mistakes('Adding an unbounded in-memory queue between stages: it hides overload until the process runs out of memory.',
                     'Dropping events under load without counting them: lost data must be measured and alerted on.',
                     'Using a few large tasks: one heavy task then sets the stage time, and no scheduler can split it.'),
            followups(('Your consumer lag keeps growing. What do you check?', 'Whether input rate exceeds processing rate steadily (scale out, or make processing cheaper) or only in bursts (lag drains on its own); then skew across partitions, since one hot partition caps one consumer.'),
                      ('Why steal from the front of the victim\N{RIGHT SINGLE QUOTATION MARK}s deque?', 'The owner works at the back, so the two rarely contend for the same end, and in divide-and-conquer work the oldest entries are the largest pieces, so one steal moves a lot of work.')),
            refs(('Apache Flink: network stack and credit-based flow control', 'https://flink.apache.org/2019/06/05/a-deep-dive-into-flinks-network-stack/'),
                 ('Spark: Structured Streaming with Kafka', 'https://spark.apache.org/docs/latest/structured-streaming-kafka-integration.html'),
                 ('Blumofe and Leiserson: Scheduling multithreaded computations by work stealing', 'https://dl.acm.org/doi/10.1145/324133.324234'))),

        chapter('reconciliation', 'Reconciliation, Sequence Gaps and Idempotent Processing', 'Advanced',
            p('To compare two copies of a huge table without moving all rows: partition both by a hash of the key into buckets, compute a **checksum per bucket** (count plus an order-independent sum of row hashes), compare the small bucket summaries, and only fetch the rows of buckets that differ. This is the idea behind Merkle trees.'),
            py('''
                import hashlib
                from collections import defaultdict

                def row_hash(row):
                    return int.from_bytes(hashlib.sha256(repr(row).encode()).digest()[:8], "big")

                def bucket_summary(rows, buckets=64):
                    s = defaultdict(lambda: [0, 0])
                    for row in rows:
                        b = row_hash(row[0]) % buckets               # bucket by key
                        s[b][0] += 1
                        s[b][1] = (s[b][1] + row_hash(row)) % (1 << 64)   # order-independent
                    return s

                source = [(i, f"name-{i}", i * 10) for i in range(100_000)]
                target = [r for r in source if r[0] != 4242]                     # one row lost
                target = [(k, n, 0) if k == 777 else (k, n, v) for k, n, v in target]   # one row changed
                target.append((200_000, "ghost", 1))                             # one extra row
                a, b = bucket_summary(source), bucket_summary(target)
                bad = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
                src_rows = {r for r in source if row_hash(r[0]) % 64 in bad}
                tgt_rows = {r for r in target if row_hash(r[0]) % 64 in bad}
                missing = sorted(k for k, *_ in src_rows - tgt_rows if k not in {t[0] for t in tgt_rows})
                extra = sorted(k for k, *_ in tgt_rows - src_rows if k not in {s[0] for s in src_rows})
                changed = sorted({k for k, *_ in src_rows - tgt_rows} - set(missing))
                print(f"{len(bad)} of 64 buckets differ; rows compared {len(src_rows) + len(tgt_rows):,} instead of {len(source) + len(target):,}")
                print("missing:", missing, "| extra:", extra, "| changed:", changed)
                assert (missing, extra, changed) == ([4242], [200000], [777])
            '''),
            h3('Missing sequence numbers'),
            py('''
                def gaps(seqs):
                    """Ranges missing from a sorted or unsorted iterable of integers; duplicates reported separately."""
                    seen, dups = set(), set()
                    for s in seqs:
                        (dups if s in seen else seen).add(s)
                    if not seen:
                        return [], []
                    lo, hi = min(seen), max(seen)
                    out, start = [], None
                    for s in range(lo, hi + 2):
                        if s not in seen and s <= hi:
                            start = s if start is None else start
                        elif start is not None:
                            out.append((start, s - 1)); start = None
                    return out, sorted(dups)

                assert gaps([1, 2, 3, 7, 8, 10, 3]) == ([(4, 6), (9, 9)], [3]) and gaps([]) == ([], [])
                print("missing ranges, duplicates:", gaps([1, 2, 3, 7, 8, 10, 3]))
            '''),
            p('The O(range) scan suits dense sequences; for sparse ones, sort the values and compare neighbours (O(n log n)), or in SQL compare each value with `LEAD(seq)`.'),
            h3('Idempotent upserts and checkpoints'),
            py('''
                class Sink:
                    """Upsert by key, keeping the newest version: replaying a batch changes nothing."""
                    def __init__(self):
                        self.rows, self.checkpoint = {}, -1
                    def apply(self, batch_id, changes):
                        if batch_id <= self.checkpoint:
                            return "skipped (already committed)"
                        for key, version, value in changes:
                            if key not in self.rows or version > self.rows[key][0]:
                                self.rows[key] = (version, value)        # out-of-order older versions lose
                        self.checkpoint = batch_id                       # commit together with the data in real systems
                        return "applied"

                sink = Sink()
                b0 = [("acct-1", 2, "gold"), ("acct-2", 1, "new")]
                b1 = [("acct-1", 1, "silver"), ("acct-2", 3, "closed")]       # acct-1 v1 arrives late
                print(sink.apply(0, b0), "|", sink.apply(1, b1), "|", sink.apply(1, b1))
                assert sink.rows == {"acct-1": (2, "gold"), "acct-2": (3, "closed")}
                print(sink.rows)
            '''),
            p('In Spark and Flink the checkpoint and the output must be committed atomically (for example with a transactional table format such as Delta Lake or Iceberg, or a sink keyed by batch id). Otherwise a crash between writing data and saving the checkpoint duplicates or loses a batch.'),
            mistakes('Comparing two tables row by row over the network.', 'Applying CDC changes in arrival order instead of by version or log position.', 'Saving the checkpoint before the output is durable.'),
            refs(('Delta Lake: idempotent writes', 'https://docs.delta.io/latest/delta-streaming.html#idempotent-table-writes-in-foreachbatch'))),
    ]
