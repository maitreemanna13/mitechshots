"""Eleven mini projects (Platform Internals track). Each reference implementation runs and is tested at build time."""
from dsaref.kit import chapter, p, project


def chapters():
    return [
        chapter('projects-storage', 'Mini Projects: Storage Engines', 'Advanced',
            p('Each project builds a small, working version of something data platforms rely on. Work through the milestones before reading the reference implementation; every implementation here runs and passes its tests when the page is built. They use only the Python standard library.'),
            project('PRJ-01', 'A key-value store that survives crashes', 'Intermediate',
                    'Build a durable key-value store: every change is appended to a write-ahead log before it is applied, the store rebuilds itself by replaying the log, and compaction rewrites the log to just the live keys.',
                    'An append-only log file, replay on start-up, torn-write recovery and log compaction.',
                    'Write-ahead logging, fsync, idempotent replay, atomic rename. The same ideas sit under databases, Kafka and LSM trees.',
                    ['Append `set` and `delete` records as JSON lines; keep a dictionary in memory.', 'On start-up, replay the log to rebuild the dictionary.',
                     'Simulate a crash mid-write; on replay, stop at the torn record and truncate it so later appends are not corrupted.',
                     'Compact: write the live keys to a temporary file, fsync it, and atomically rename it over the log.'],
                    '''
                    import json, os, tempfile

                    class KVStore:
                        def __init__(self, path):
                            self.path, self.data, good, self.replayed = path, {}, 0, 0
                            if os.path.exists(path):
                                with open(path, "rb") as f:
                                    for line in f:
                                        if not line.endswith(b"\\n"):
                                            break                                    # torn final write
                                        try:
                                            rec = json.loads(line)
                                        except ValueError:
                                            break
                                        self._apply(rec)
                                        good += len(line)
                                        self.replayed += 1
                                with open(path, "r+b") as f:
                                    f.truncate(good)                                 # drop the torn tail
                            self.log = open(path, "ab")

                        def _apply(self, rec):
                            if rec["op"] == "set":
                                self.data[rec["k"]] = rec["v"]
                            else:
                                self.data.pop(rec["k"], None)

                        def _write(self, rec):
                            self.log.write((json.dumps(rec) + "\\n").encode())
                            self.log.flush()
                            os.fsync(self.log.fileno())                              # durable before applying
                            self._apply(rec)

                        def set(self, k, v): self._write({"op": "set", "k": k, "v": v})
                        def delete(self, k): self._write({"op": "del", "k": k})
                        def get(self, k): return self.data.get(k)

                        def compact(self):
                            tmp = self.path + ".tmp"
                            with open(tmp, "wb") as f:
                                for k, v in self.data.items():
                                    f.write((json.dumps({"op": "set", "k": k, "v": v}) + "\\n").encode())
                                f.flush()
                                os.fsync(f.fileno())
                            self.log.close()
                            os.replace(tmp, self.path)                               # atomic switch
                            self.log = open(self.path, "ab")

                        def close(self): self.log.close()

                    def records(path):
                        with open(path, "rb") as f:
                            return sum(1 for _ in f)

                    with tempfile.TemporaryDirectory() as d:
                        path = os.path.join(d, "kv.log")
                        db = KVStore(path)
                        for i in range(100):
                            db.set("counter", i)
                        db.set("user:1", {"name": "Ann"})
                        db.delete("user:1")
                        db.set("user:2", {"name": "Bo"})
                        db.close()
                        with open(path, "ab") as f:
                            f.write(b'{"op": "set", "k": "user:3", "v"')            # crash in the middle of a write
                        db = KVStore(path)
                        print(f"replayed {db.replayed} records, torn record dropped; counter={db.get('counter')}, user:2={db.get('user:2')}")
                        before = records(path)
                        db.set("user:4", {"name": "Cy"})                                 # appends cleanly after truncation
                        db.compact()
                        print(f"log: {before + 1} records before compaction, {records(path)} after")
                        db.close()
                        db = KVStore(path)
                        assert (db.get("counter"), db.get("user:1"), db.get("user:3"), db.get("user:4")) == (99, None, None, {"name": "Cy"})
                        db.close()
                    ''',
                    ['Group commit: fsync once per batch of writes and measure the throughput difference.', 'Add checksums per record (zlib.crc32) so corruption in the middle of the log is detected, not only torn tails.',
                     'Turn it into an LSM tree: flush the dictionary to sorted files when it grows (see the B+Tree versus LSM chapter).']),
            project('PRJ-02', 'A search index for log lines', 'Intermediate',
                    'Build an inverted index over log lines that answers "lines containing all of these words" quickly and ranks free-text searches by relevance.',
                    'Tokeniser, postings lists, sorted-list intersection and TF-IDF ranking.',
                    'Hash maps of lists, two-pointer intersection (rarest list first), document frequency. The core of search engines and log tools.',
                    ['Tokenise lines into lower-case words; map each word to the sorted list of line ids that contain it.', 'Answer AND queries by intersecting postings lists, starting with the shortest.',
                     'Rank OR queries with TF-IDF: term frequency in the line times log(lines / lines containing the term).', 'Check the AND query against a brute-force scan on random data.'],
                    '''
                    import math, random, re
                    from collections import Counter, defaultdict

                    def tokens(text):
                        return re.findall(r"[a-z0-9_]+", text.lower())

                    class LogIndex:
                        def __init__(self):
                            self.lines, self.postings = [], defaultdict(list)

                        def add(self, text):
                            line_id = len(self.lines)
                            self.lines.append(text)
                            for term, tf in Counter(tokens(text)).items():
                                self.postings[term].append((line_id, tf))        # ids only grow: lists stay sorted
                            return line_id

                        def all_of(self, *terms):
                            lists = sorted(([i for i, _ in self.postings.get(t, [])] for t in terms), key=len)
                            result = lists[0] if lists else []
                            for other in lists[1:]:
                                i = j = 0
                                merged = []
                                while i < len(result) and j < len(other):
                                    if result[i] == other[j]:
                                        merged.append(result[i]); i += 1; j += 1
                                    elif result[i] < other[j]:
                                        i += 1
                                    else:
                                        j += 1
                                result = merged
                            return result

                        def search(self, query, k=3):
                            scores, n = Counter(), len(self.lines)
                            for term in set(tokens(query)):
                                posting = self.postings.get(term, [])
                                for line_id, tf in posting:
                                    scores[line_id] += tf * math.log(n / len(posting))
                            return [i for i, _ in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:k]]

                    idx = LogIndex()
                    for line in ["ERROR payment timeout order=17", "INFO payment ok order=18", "ERROR db timeout retry",
                                 "WARN payment slow", "ERROR payment timeout timeout order=19"]:
                        idx.add(line)
                    print("error AND payment AND timeout:", idx.all_of("error", "payment", "timeout"))
                    print("ranked 'payment timeout':", [idx.lines[i] for i in idx.search("payment timeout")])
                    assert idx.all_of("error", "payment", "timeout") == [0, 4] and idx.search("payment timeout") == [4, 0, 2]

                    rng, words, big = random.Random(2), [f"w{i}" for i in range(30)], LogIndex()
                    docs = [" ".join(rng.choices(words, k=6)) for _ in range(3_000)]
                    for doc in docs:
                        big.add(doc)
                    for _ in range(50):
                        q = rng.sample(words, 2)
                        assert big.all_of(*q) == [i for i, doc in enumerate(docs) if all(w in tokens(doc) for w in q)]
                    print("AND queries matched a brute-force scan on 3,000 random lines")
                    ''',
                    ['Phrase queries: store positions in the postings and check adjacency.', 'Compress postings with delta encoding of the sorted ids.',
                     'Swap TF-IDF for BM25 and compare rankings; that is the default in many search engines.']),
            project('PRJ-03', 'A tiny columnar file format', 'Advanced',
                    'Store a table by column in row groups, encode columns with dictionaries and run-length encoding, keep min/max statistics, and use them to skip row groups when reading.',
                    'Writer and reader for an in-memory "file" of row groups, with predicate pushdown.',
                    'Dictionary and run-length encoding, the effect of sort order on compression, min/max data skipping. The core ideas of Parquet and ORC.',
                    ['Split rows into row groups; within each, store each column separately.', 'Encode each column as a sorted dictionary plus run-length encoded codes.',
                     'Record min and max per column per row group; skip row groups whose range cannot match a filter.', 'Measure how sorting rows changes the number of runs.'],
                    '''
                    import random

                    def rle(values):
                        runs = []
                        for v in values:
                            if runs and runs[-1][0] == v:
                                runs[-1][1] += 1
                            else:
                                runs.append([v, 1])
                        return runs

                    def write(rows, columns, group_size):
                        groups = []
                        for start in range(0, len(rows), group_size):
                            chunk, cols = rows[start:start + group_size], {}
                            for c in columns:
                                values = [r[c] for r in chunk]
                                dictionary = sorted(set(values))
                                code = {v: i for i, v in enumerate(dictionary)}
                                cols[c] = {"dict": dictionary, "runs": rle([code[v] for v in values]), "min": min(values), "max": max(values)}
                            groups.append(cols)
                        return groups

                    def decode(col):
                        return [col["dict"][code] for code, n in col["runs"] for _ in range(n)]

                    def read(groups, column, lo, hi, want):
                        out, skipped = [], 0
                        for g in groups:
                            if g[column]["max"] < lo or g[column]["min"] > hi:
                                skipped += 1                                          # never decoded
                                continue
                            out += [v for k, v in zip(decode(g[column]), decode(g[want])) if lo <= k <= hi]
                        return out, skipped

                    rng = random.Random(3)
                    rows = [{"day": i // 100, "country": rng.choice(["FR", "UK", "US"]), "amount": rng.randrange(1, 500)} for i in range(10_000)]
                    for label, data in (("arrival order", rows), ("sorted by day, country", sorted(rows, key=lambda r: (r["day"], r["country"])))):
                        f = write(data, ["day", "country", "amount"], group_size=1_000)
                        runs = sum(len(g["country"]["runs"]) for g in f)
                        print(f"{label:>24}: country column stored as {runs:,} runs for 10,000 values")
                    result, skipped = read(f, "day", 40, 42, "amount")
                    expected = [r["amount"] for r in sorted(rows, key=lambda r: (r["day"], r["country"])) if 40 <= r["day"] <= 42]
                    print(f"days 40-42: {len(result)} rows read, {skipped} of {len(f)} row groups skipped by min/max")
                    assert result == expected and skipped == 9
                    ''',
                    ['Write the format to bytes with `struct` and read it back; add a footer with the statistics so a reader can skip without scanning.', 'Fall back to plain encoding when the dictionary is nearly as large as the column (the `amount` column here).',
                     'Add a Bloom filter per row group for equality filters on high-cardinality columns.']),
        ),
        chapter('projects-query-streaming', 'Mini Projects: Query Engines and Streaming', 'Advanced',
            project('PRJ-04', 'A query engine with pipelined operators', 'Advanced',
                    'Build a query engine from operators that pull rows from their children one at a time (the iterator or "Volcano" model), then run a GROUP BY query and see which operators stream and which block.',
                    'Scan, Filter, HashAggregate, TopN and Limit operators as Python generators, with row counters.',
                    'Generators, hash aggregation, Top-N with a heap, pipelining versus blocking operators, early termination.',
                    ['Write each operator as a generator that consumes its child.', 'Count the rows each operator emits.',
                     'Run `SELECT country, SUM(amount) ... WHERE amount > 100 GROUP BY country ORDER BY total DESC LIMIT 2`.', 'Show that `LIMIT 5` over a scan and filter stops the scan early, while an aggregate must read everything.'],
                    '''
                    import heapq, random
                    from collections import Counter

                    stats = Counter()

                    def counted(name, rows):
                        for r in rows:
                            stats[name] += 1
                            yield r

                    def scan(table):
                        return counted("scan", iter(table))

                    def filter_(child, predicate):
                        return counted("filter", (r for r in child if predicate(r)))

                    def hash_aggregate(child, key, column):
                        def run():
                            totals = {}
                            for r in child:                                       # blocking: needs all input
                                totals[r[key]] = totals.get(r[key], 0) + r[column]
                            for k, v in totals.items():
                                yield {key: k, "total": v}
                        return counted("aggregate", run())

                    def top_n(child, n, column):
                        return counted("top_n", iter(heapq.nlargest(n, child, key=lambda r: r[column])))

                    def limit(child, n):
                        def run():
                            for i, r in enumerate(child):
                                if i == n:
                                    return                                        # stops pulling: upstream stops too
                                yield r
                        return counted("limit", run())

                    rng = random.Random(4)
                    table = [{"country": rng.choice(["FR", "UK", "US", "DE"]), "amount": rng.randrange(1, 300)} for _ in range(10_000)]

                    plan = top_n(hash_aggregate(filter_(scan(table), lambda r: r["amount"] > 100), "country", "amount"), 2, "total")
                    result = list(plan)
                    print("result:", result)
                    print("rows out of each operator:", dict(stats))
                    totals = Counter()
                    for r in table:
                        if r["amount"] > 100:
                            totals[r["country"]] += r["amount"]
                    assert [(r["country"], r["total"]) for r in result] == totals.most_common(2)

                    stats.clear()
                    first = list(limit(filter_(scan(table), lambda r: r["amount"] > 100), 5))
                    print("LIMIT 5 without aggregation:", dict(stats))
                    assert len(first) == 5 and stats["scan"] < 20
                    ''',
                    ['Add a hash join operator (build a dictionary from the smaller input, probe with the larger).', 'Process batches of 1,024 rows instead of single rows and measure the speed-up: the idea behind vectorised engines.',
                     'Write a tiny planner that pushes filters below joins.']),
            project('PRJ-05', 'A partitioned log with consumer groups', 'Advanced',
                    'Build a small Kafka-like log: keyed messages go to partitions, a consumer group splits the partitions among its members, and committed offsets decide where a member resumes after a crash.',
                    'Topic with partitions, producer partitioning by key hash, consumer group with assignment, poll and commit.',
                    'Append-only logs, offsets, hashing for partitioning, per-key ordering, at-least-once delivery and why consumers must be idempotent.',
                    ['Partition by a stable hash of the key so one key always lands in one partition.', 'Assign partitions round-robin to group members; reassign when membership changes.',
                     'Poll from the committed offset; commit after processing.', 'Crash a member after processing but before committing, and count the duplicates the next owner reprocesses.'],
                    '''
                    import zlib
                    from collections import Counter

                    class Topic:
                        def __init__(self, partitions):
                            self.logs = [[] for _ in range(partitions)]
                        def produce(self, key, value):
                            p = zlib.crc32(key.encode()) % len(self.logs)            # stable across processes
                            self.logs[p].append((key, value))

                    class Group:
                        def __init__(self, topic, members):
                            self.topic, self.members, self.committed = topic, sorted(members), [0] * len(topic.logs)
                        def assignment(self):
                            return {m: [p for p in range(len(self.topic.logs)) if p % len(self.members) == i] for i, m in enumerate(self.members)}
                        def poll(self, member, max_per_partition):
                            out = []
                            for p in self.assignment()[member]:
                                log, start = self.topic.logs[p], self.committed[p]
                                out += [(p, off, *log[off]) for off in range(start, min(len(log), start + max_per_partition))]
                            return out
                        def commit(self, records):
                            for p, off, *_ in records:
                                self.committed[p] = max(self.committed[p], off + 1)

                    topic = Topic(partitions=4)
                    for i in range(40):
                        topic.produce(f"user{i % 5}", i)
                    group, processed = Group(topic, ["c1", "c2"]), []

                    batch = group.poll("c1", 3); processed += batch; group.commit(batch)
                    batch = group.poll("c2", 3); processed += batch                      # c2 crashes before committing
                    lost_commit = len(batch)
                    group.members = ["c1"]                                                # rebalance: c1 owns everything
                    while batch := group.poll("c1", 3):
                        processed += batch
                        group.commit(batch)

                    seen = Counter((p, off) for p, off, *_ in processed)
                    total = sum(len(log) for log in topic.logs)
                    print(f"{total} messages, {len(processed)} processed, {sum(n - 1 for n in seen.values())} duplicates after the crash")
                    assert len(seen) == total and sum(n - 1 for n in seen.values()) == lost_commit
                    for key in {k for log in topic.logs for k, _ in log}:
                        values = [v for p, off, k, v in sorted(set(processed)) if k == key]
                        assert values == sorted(values)                                  # per-key order kept
                    print("every message processed at least once; each key's messages stayed in order")
                    ''',
                    ['Make the consumer idempotent: keep the last processed offset per partition in the output store, written in the same transaction.', 'Implement the "range" and "sticky" assignment strategies and count partitions moved on each rebalance.',
                     'Add retention: delete old segments, and compaction: keep only the latest value per key.']),
            project('PRJ-06', 'A shard router with consistent hashing', 'Intermediate',
                    'Route keys to cache or database shards with a consistent hash ring, measure balance with and without virtual nodes, and measure how many keys move when a shard is added.',
                    'A hash ring with virtual nodes and binary search lookup, compared with modulo routing.',
                    'Hashing, binary search on a sorted ring, load balance, minimal data movement on resize.',
                    ['Place each node on a ring at several hashed points (virtual nodes).', 'Route a key to the first node point clockwise from its hash (binary search).',
                     'Measure the most loaded node relative to the average, with 1 and 100 virtual nodes.', 'Add a node and count moved keys for the ring and for `hash % N`.'],
                    '''
                    import bisect, hashlib
                    from collections import Counter

                    def h(s):
                        return int.from_bytes(hashlib.md5(s.encode()).digest()[:8], "big")

                    class Ring:
                        def __init__(self, nodes, vnodes):
                            self.points = sorted((h(f"{n}#{i}"), n) for n in nodes for i in range(vnodes))
                            self.hashes = [x for x, _ in self.points]
                        def node(self, key):
                            return self.points[bisect.bisect(self.hashes, h(key)) % len(self.points)][1]

                    keys = [f"user:{i}" for i in range(20_000)]
                    nodes = [f"n{i}" for i in range(5)]
                    imbalance = {}
                    for v in (1, 100):
                        loads = Counter(Ring(nodes, v).node(k) for k in keys)
                        imbalance[v] = max(loads.values()) / (len(keys) / len(nodes))
                        print(f"{v:>3} virtual nodes: busiest node holds {imbalance[v]:.2f}x the average")

                    old, new = Ring(nodes, 100), Ring(nodes + ["n5"], 100)
                    moved = [k for k in keys if old.node(k) != new.node(k)]
                    moved_mod = sum(h(k) % 5 != h(k) % 6 for k in keys)
                    print(f"adding a 6th node moves {len(moved) / len(keys):.1%} of keys on the ring, {moved_mod / len(keys):.1%} with hash % N")
                    assert imbalance[100] < imbalance[1] and len(moved) / len(keys) < 0.25 and moved_mod / len(keys) > 0.7
                    assert all(new.node(k) == "n5" for k in moved)                    # keys only move to the new node
                    ''',
                    ['Replication: return the next two distinct nodes clockwise as replicas.', 'Weighted nodes: give bigger machines more virtual nodes.',
                     'Implement rendezvous hashing and compare movement and lookup cost.']),
        ),
        chapter('projects-pipelines', 'Mini Projects: Pipelines', 'Advanced',
            project('PRJ-07', 'A workflow scheduler simulator', 'Advanced',
                    'Simulate an orchestrator: tasks with dependencies run on a fixed number of workers, failed tasks retry, and the ready queue can prioritise tasks on the critical path.',
                    'A discrete-event simulation with a ready queue, a running heap ordered by finish time, retries and blocked-task reporting.',
                    'Heaps, topological ordering, longest-path priority, event-driven simulation.',
                    ['Track unmet dependencies per task; a task is ready when the count reaches zero.', 'Run ready tasks on free workers; advance time to the next finishing task with a heap.',
                     'Retry failures up to a limit; report tasks that failed and tasks that can never run because of them.', 'Compare first-in-first-out with critical-path priority.'],
                    '''
                    import heapq, itertools
                    from functools import lru_cache

                    TASKS = {"extract_orders": (30, [], 1), "extract_users": (10, [], 0), "extract_events": (20, [], 0),
                             "clean_orders": (20, ["extract_orders"], 0), "sessions": (40, ["extract_events"], 0),
                             "dim_users": (10, ["extract_users"], 0), "fact_sales": (30, ["clean_orders", "dim_users"], 0),
                             "report": (10, ["fact_sales", "sessions"], 0)}            # name: (minutes, deps, failures before success)

                    def simulate(tasks, workers, critical_first, max_retries=2):
                        children = {t: [] for t in tasks}
                        for t, (_, deps, _) in tasks.items():
                            for d in deps:
                                children[d].append(t)
                        @lru_cache(maxsize=None)
                        def remaining(t):
                            return tasks[t][0] + max((remaining(c) for c in children[t]), default=0)
                        order = itertools.count()
                        key = (lambda t: (-remaining(t), t)) if critical_first else (lambda t: (next(order), t))
                        waiting = {t: len(deps) for t, (_, deps, _) in tasks.items()}
                        fails = {t: f for t, (_, _, f) in tasks.items()}
                        attempts, ready, running, now, done, failed = {t: 0 for t in tasks}, [], [], 0, [], []
                        for t in tasks:
                            if waiting[t] == 0:
                                heapq.heappush(ready, key(t))
                        while ready or running:
                            while ready and len(running) < workers:
                                _, t = heapq.heappop(ready)
                                attempts[t] += 1
                                heapq.heappush(running, (now + tasks[t][0], t))
                            now, t = heapq.heappop(running)
                            if fails[t] > 0:
                                fails[t] -= 1
                                if attempts[t] <= max_retries:
                                    heapq.heappush(ready, key(t))
                                else:
                                    failed.append(t)
                                continue
                            done.append((now, t))
                            for c in children[t]:
                                waiting[c] -= 1
                                if waiting[c] == 0:
                                    heapq.heappush(ready, key(c))
                        blocked = sorted(t for t in tasks if waiting[t] > 0)
                        return now, done, failed, blocked

                    for critical_first in (False, True):
                        end, done, failed, blocked = simulate(TASKS, workers=2, critical_first=critical_first)
                        print(f"{'critical path first' if critical_first else 'first in, first out':>20}: finished at {end} min")
                        finish = {t: m for m, t in done}
                        assert len(done) == len(TASKS) and not failed
                        assert all(finish[d] <= finish[t] - TASKS[t][0] for t in TASKS for d in TASKS[t][1])
                    end, done, failed, blocked = simulate({**TASKS, "extract_events": (20, [], 5)}, workers=2, critical_first=True)
                    print("when extract_events keeps failing: failed", failed, "| never ran", blocked)
                    assert failed == ["extract_events"] and blocked == ["report", "sessions"]
                    ''',
                    ['Add pools: at most one task at a time may use the warehouse.', 'Use recorded durations from previous runs and report the predicted finish time and the tasks that threaten the deadline.',
                     'Add exponential backoff between retries and see how it changes the finish time.']),
            project('PRJ-08', 'A streaming data profiler', 'Advanced',
                    'Profile a large file in one pass with bounded memory: per column, the row and null counts, min, max, mean, an approximate distinct count and the most frequent values.',
                    'A column profiler combining Welford\'s mean, HyperLogLog and Space-Saving, checked against exact answers.',
                    'Streaming statistics, probabilistic sketches with known error, bounded memory regardless of input size.',
                    ['Count rows and nulls; track min and max.', 'Track the mean with a running update (Welford\'s method, which also gives the variance).',
                     'Estimate distinct values with HyperLogLog (1,024 registers, about 3% standard error).', 'Track the top values with Space-Saving and compare everything with exact answers.'],
                    '''
                    import hashlib, math, random, statistics
                    from collections import Counter

                    class HyperLogLog:
                        def __init__(self, p=10):
                            self.p, self.m = p, 1 << p
                            self.registers = bytearray(self.m)
                        def add(self, x):
                            h = int.from_bytes(hashlib.blake2b(str(x).encode(), digest_size=8).digest(), "big")
                            idx, rest = h >> (64 - self.p), (h << self.p) & (2**64 - 1)
                            rank = 64 - rest.bit_length() + 1 if rest else 64 - self.p + 1
                            self.registers[idx] = max(self.registers[idx], rank)
                        def estimate(self):
                            raw = 0.7213 / (1 + 1.079 / self.m) * self.m ** 2 / sum(2.0 ** -r for r in self.registers)
                            zeros = self.registers.count(0)
                            return self.m * math.log(self.m / zeros) if raw <= 2.5 * self.m and zeros else raw

                    class ColumnProfile:
                        def __init__(self, k=5):
                            self.rows = self.nulls = self.n = 0
                            self.mean, self.lo, self.hi = 0.0, None, None
                            self.hll, self.top, self.k = HyperLogLog(), {}, k
                        def add(self, v):
                            self.rows += 1
                            if v is None:
                                self.nulls += 1
                                return
                            self.lo = v if self.lo is None else min(self.lo, v)
                            self.hi = v if self.hi is None else max(self.hi, v)
                            if isinstance(v, (int, float)):
                                self.n += 1
                                self.mean += (v - self.mean) / self.n                  # Welford running mean
                            self.hll.add(v)
                            if v in self.top or len(self.top) < self.k:
                                self.top[v] = self.top.get(v, 0) + 1
                            else:                                                      # Space-Saving replacement
                                victim = min(self.top, key=self.top.get)
                                self.top[v] = self.top.pop(victim) + 1

                    rng = random.Random(12)
                    rows = [{"user_id": rng.randrange(60_000), "country": rng.choice(["UK", "FR", "US", "DE", None, "UK"]),
                             "amount": None if rng.random() < 0.02 else round(rng.expovariate(1 / 40), 2)} for _ in range(100_000)]
                    profiles = {c: ColumnProfile() for c in rows[0]}
                    for r in rows:
                        for c, v in r.items():
                            profiles[c].add(v)

                    for c, pr in profiles.items():
                        exact = [r[c] for r in rows if r[c] is not None]
                        est, true = pr.hll.estimate(), len(set(exact))
                        print(f"{c:>8}: nulls {pr.nulls:,}, min {pr.lo}, max {pr.hi}, distinct ~{est:,.0f} (exact {true:,})")
                        assert pr.nulls == len(rows) - len(exact) and (pr.lo, pr.hi) == (min(exact), max(exact))
                        assert abs(est - true) / true < 0.1
                    amounts = [r["amount"] for r in rows if r["amount"] is not None]
                    assert math.isclose(profiles["amount"].mean, statistics.fmean(amounts), rel_tol=1e-9)
                    print("amount mean:", round(profiles["amount"].mean, 2), "| top country:", max(profiles["country"].top, key=profiles["country"].top.get))
                    assert max(profiles["country"].top, key=profiles["country"].top.get) == "UK"
                    ''',
                    ['Add a mergeable quantile sketch (SC-29) for medians and percentiles.', 'Profile partitions in parallel and merge: HyperLogLog merges by taking the max of each register.',
                     'Store profiles per day and alert when a column\'s null rate or distinct count jumps.']),
            project('PRJ-09', 'Change events to a Type 2 dimension', 'Advanced',
                    'Turn a stream of change events (inserts, updates, deletes, some late, duplicated or changing nothing) into a slowly changing dimension with validity ranges and a current flag.',
                    'A builder that groups by key, orders by time, removes duplicates and no-op updates, and closes versions on change or delete.',
                    'Grouping and sorting, deduplication, interval construction, invariant checks (no overlaps, one current row per live key).',
                    ['Group events by key and sort by event time; drop exact duplicates.', 'Reject conflicting events with the same key and time.',
                     'Open a new version only when a tracked attribute changes; close the previous one at the change time.', 'Close the current version on delete; verify no overlaps and at most one current row per key.'],
                    '''
                    from collections import defaultdict

                    def build_scd2(events):
                        by_key = defaultdict(set)
                        for e in events:
                            by_key[e[0]].add(e)                                      # exact duplicates collapse
                        rows = []
                        for key, evs in sorted(by_key.items()):
                            evs = sorted(evs, key=lambda e: e[1])
                            times = [e[1] for e in evs]
                            if len(times) != len(set(times)):
                                raise ValueError(f"conflicting events for {key} at the same time")
                            current = None
                            for _, ts, op, tier, city in evs:
                                if op == "D":
                                    if current:
                                        current["valid_to"], current = ts, None
                                    continue
                                if current and (current["tier"], current["city"]) == (tier, city):
                                    continue                                          # no-op update
                                if current:
                                    current["valid_to"] = ts
                                current = {"key": key, "tier": tier, "city": city, "valid_from": ts, "valid_to": None}
                                rows.append(current)
                        return rows

                    events = [("c1", 1, "I", "basic", "Leeds"), ("c1", 5, "U", "gold", "Leeds"), ("c1", 3, "U", "basic", "Leeds"),
                              ("c1", 5, "U", "gold", "Leeds"), ("c1", 9, "U", "gold", "York"), ("c2", 2, "I", "basic", "Bath"),
                              ("c2", 6, "D", None, None), ("c3", 4, "I", "silver", "Hull")]
                    dim = build_scd2(events)
                    for r in dim:
                        print(r)
                    for key in {r["key"] for r in dim}:
                        versions = [r for r in dim if r["key"] == key]
                        assert sum(r["valid_to"] is None for r in versions) <= 1
                        assert all(a["valid_to"] is not None and a["valid_to"] <= b["valid_from"] for a, b in zip(versions, versions[1:]))
                    assert [(r["key"], r["valid_from"], r["valid_to"]) for r in dim] == [("c1", 1, 5), ("c1", 5, 9), ("c1", 9, None), ("c2", 2, 6), ("c3", 4, None)]
                    try:
                        build_scd2([("c9", 1, "I", "a", "X"), ("c9", 1, "U", "b", "X")])
                    except ValueError as e:
                        print("rejected:", e)
                    ''',
                    ['Make it incremental: merge a new batch into an existing dimension, reopening history when a late event lands between versions.', 'Add surrogate keys and attach them to facts with the as-of join from SC-04.',
                     'Express the same logic as a `MERGE` statement and compare it with this reference on random events.']),
            project('PRJ-10', 'A resumable API ingester', 'Intermediate',
                    'Ingest every record from a paginated API that sometimes rate-limits you, checkpoint progress after each page, survive a crash, and never create duplicates.',
                    'An ingester with retries and backoff, an atomic checkpoint file, and an upserting sink, tested with a fake API.',
                    'Cursor pagination, checkpoints written after the data, idempotent writes, retry with backoff, testing against a fake.',
                    ['Fetch pages by cursor until the API returns no next cursor.', 'Retry rate-limited calls with exponential backoff (simulated time, no sleeping).',
                     'Write the page to the sink, then save the next cursor atomically.', 'Crash between the write and the checkpoint; restart and confirm the result is complete with no duplicates.'],
                    '''
                    import json, os, tempfile

                    class FakeAPI:
                        def __init__(self, n, page, rate_limited_calls):
                            self.items = [{"id": i, "value": i * i} for i in range(n)]
                            self.page, self.limited, self.calls = page, set(rate_limited_calls), 0
                        def get(self, cursor):
                            self.calls += 1
                            if self.calls in self.limited:
                                raise ConnectionRefusedError("429 Too Many Requests")
                            start = int(cursor or 0)
                            end = start + self.page
                            return self.items[start:end], (str(end) if end < len(self.items) else None)

                    class Crash(Exception):
                        pass

                    def ingest(api, state_path, sink, crash_after_page=None):
                        state = {"cursor": None, "done": False}
                        if os.path.exists(state_path):
                            with open(state_path) as f:
                                state = json.load(f)
                        written = waited = pages = 0
                        while not state["done"]:
                            for attempt in range(5):
                                try:
                                    items, nxt = api.get(state["cursor"])
                                    break
                                except ConnectionRefusedError:
                                    waited += 2 ** attempt                              # simulated backoff seconds
                            else:
                                raise RuntimeError("API still refusing after 5 attempts")
                            for item in items:
                                sink[item["id"]] = item                                 # upsert by id
                            written += len(items)
                            if pages == crash_after_page:
                                raise Crash(written)
                            pages += 1
                            state = {"cursor": nxt, "done": nxt is None}
                            with open(state_path + ".tmp", "w") as f:
                                json.dump(state, f)
                            os.replace(state_path + ".tmp", state_path)                # checkpoint after the data
                        return written, waited

                    api, sink = FakeAPI(n=95, page=10, rate_limited_calls={2, 7}), {}
                    with tempfile.TemporaryDirectory() as d:
                        state = os.path.join(d, "state.json")
                        try:
                            ingest(api, state, sink, crash_after_page=3)
                        except Crash as e:
                            first = e.args[0]
                            print(f"crashed after writing {first} rows (page 4 written, not checkpointed)")
                        second, waited = ingest(api, state, sink)
                        print(f"resumed: wrote {second} more rows ({waited} s of simulated backoff); sink holds {len(sink)} unique rows")
                        again, _ = ingest(api, state, sink)
                    assert (first, second, again, len(sink)) == (40, 65, 0, 95) and sink == {i: {"id": i, "value": i * i} for i in range(95)}
                    ''',
                    ['Respect a `Retry-After` value instead of fixed backoff.', 'Ingest incrementally: store the largest `updated_at` seen and request only newer records next run (watch for equal timestamps at the boundary).',
                     'Write each page to a staging table and commit the page and the cursor in one transaction.']),
            project('PRJ-11', 'Real-time transaction monitoring', 'Advanced',
                    'Build a monitor that reads card transactions in event-time order and raises alerts within the same event: too many payments in a minute (velocity), an amount far above what this card usually spends, two payments too far apart to travel between in the time (impossible travel), and duplicates resent by a retrying producer.',
                    'Per-card sliding windows, running statistics, a haversine distance check, bounded deduplication and alert suppression, tested on a synthetic day of traffic with injected fraud patterns.',
                    'Keyed state, sliding windows with a deque, Welford running mean and variance, z-scores on log amounts, TTL-based dedup, integer cents for money. The same state layout carries over to Flink or Spark keyed by card id.',
                    ['Read transactions as (id, card, time, cents, location) and ignore an id seen in the last hour.',
                     'Velocity: keep each card\N{RIGHT SINGLE QUOTATION MARK}s timestamps from the last 60 seconds in a deque; alert above 5.',
                     'Amount: keep the running mean and standard deviation of log(amount) per card; after 20 payments, alert above mean + 4 standard deviations and keep the outlier out of the baseline.',
                     'Impossible travel: compare with the card\N{RIGHT SINGLE QUOTATION MARK}s previous location; alert when the implied speed exceeds 900 km/h over more than 500 km.',
                     'Raise at most one alert per card, rule and hour, then test on generated traffic: every injected case must be caught and normal cards must stay almost silent.'],
                    '''
                    import math, random, statistics
                    from collections import defaultdict, deque

                    def km(a, b):
                        """Great-circle distance in km between (lat, lon) points (haversine)."""
                        (lat1, lon1), (lat2, lon2) = a, b
                        p1, p2 = math.radians(lat1), math.radians(lat2)
                        h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
                        return 2 * 6371 * math.asin(math.sqrt(h))

                    class RunningStats:
                        """Welford's algorithm: mean and standard deviation in O(1) memory, numerically stable."""
                        def __init__(self):
                            self.n, self.mean, self.m2 = 0, 0.0, 0.0
                        def add(self, x):
                            self.n += 1
                            d = x - self.mean
                            self.mean += d / self.n
                            self.m2 += d * (x - self.mean)
                        def std(self):
                            return math.sqrt(self.m2 / self.n) if self.n else 0.0

                    class Monitor:
                        """Per-card rules over an event-time-ordered stream of (txn_id, card, t_seconds, cents, (lat, lon))."""
                        def __init__(self, max_per_minute=5, z=4.0, min_history=20, max_kmh=900, dedup_ttl=3600):
                            self.max_per_minute, self.z, self.min_history = max_per_minute, z, min_history
                            self.max_kmh, self.dedup_ttl = max_kmh, dedup_ttl
                            self.recent = defaultdict(deque)           # card -> times in the last 60 s
                            self.stats = defaultdict(RunningStats)     # card -> stats of log(amount)
                            self.last = {}                             # card -> (time, location)
                            self.seen, self.expiry = {}, deque()       # txn ids remembered for dedup_ttl seconds
                            self.raised, self.alerts, self.duplicates = set(), [], 0

                        def process(self, txn):
                            tid, card, t, cents, loc = txn
                            while self.expiry and self.expiry[0][0] <= t - self.dedup_ttl:
                                self.seen.pop(self.expiry.popleft()[1], None)
                            if tid in self.seen:
                                self.duplicates += 1
                                return []
                            self.seen[tid] = t
                            self.expiry.append((t, tid))

                            rules = []
                            window = self.recent[card]
                            window.append(t)
                            while window[0] <= t - 60:
                                window.popleft()
                            if len(window) > self.max_per_minute:
                                rules.append("velocity")

                            s, x = self.stats[card], math.log(cents)
                            if s.n >= self.min_history and x > s.mean + self.z * max(s.std(), 0.05):
                                rules.append("amount")                 # keep outliers out of the baseline
                            else:
                                s.add(x)

                            if card in self.last:
                                t0, loc0 = self.last[card]
                                dist = km(loc0, loc)
                                if dist > 500 and dist / max(t - t0, 1) * 3600 > self.max_kmh:
                                    rules.append("travel")
                            self.last[card] = (t, loc)

                            new = []
                            for rule in rules:                         # at most one alert per card, rule and hour
                                key = (card, rule, t // 3600)
                                if key not in self.raised:
                                    self.raised.add(key)
                                    new.append((t, card, rule))
                            self.alerts += new
                            return new

                    # Simulated day of card traffic (synthetic data), with three injected fraud patterns and resent duplicates
                    CITIES = {"London": (51.51, -0.13), "Paris": (48.86, 2.35), "New York": (40.71, -74.01), "Mumbai": (19.08, 72.88), "Tokyo": (35.68, 139.69)}
                    rng = random.Random(42)
                    txns, next_id = [], 0
                    def txn(card, t, cents, loc):
                        global next_id
                        next_id += 1
                        txns.append((f"t{next_id}", card, t, cents, loc))
                    home = {}
                    for card in range(200):
                        lat, lon = CITIES[rng.choice(list(CITIES))]
                        home[card] = (lat, lon)
                        typical = rng.uniform(800, 8_000)                          # this card's usual spend in cents
                        for _ in range(rng.randint(30, 70)):
                            jitter = (lat + rng.uniform(-0.1, 0.1), lon + rng.uniform(-0.1, 0.1))
                            txn(card, rng.randrange(86_400), max(1, int(rng.lognormvariate(math.log(typical), 0.3))), jitter)
                    for k in range(8):
                        txn(7, 50_000 + 5 * k, 2_000, home[7])                     # card 7: 8 payments in 40 seconds
                    txn(13, 60_000, 900_000, home[13])                             # card 13: a single huge payment
                    txn(21, 70_000, 3_000, CITIES["London"])                       # card 21: London, then Tokyo 20 minutes later
                    txn(21, 71_200, 3_000, CITIES["Tokyo"])
                    for tid, card, t, cents, loc in rng.sample(txns, 30):          # producer retries: the same id sent again
                        txns.append((tid, card, t + rng.randint(1, 120), cents, loc))
                    txns.sort(key=lambda e: e[2])

                    mon = Monitor()
                    for e in txns:
                        mon.process(e)
                    by_card = defaultdict(set)
                    for _, card, rule in mon.alerts:
                        by_card[card].add(rule)
                    injected = {7: {"velocity"}, 13: {"amount"}, 21: {"travel"}}
                    false_alerts = {c: r for c, r in by_card.items() if c not in injected}
                    print(f"{len(txns):,} events, {mon.duplicates} duplicates ignored, {len(mon.alerts)} alerts")
                    print("injected cases caught:", {c: sorted(by_card[c]) for c in injected})
                    print("alerts on normal cards:", false_alerts)
                    assert all(injected[c] <= by_card[c] for c in injected)
                    assert mon.duplicates == 30 and len(false_alerts) <= 2

                    ws, xs = RunningStats(), [rng.gauss(5, 2) for _ in range(1_000)]
                    for x in xs:
                        ws.add(x)
                    assert math.isclose(ws.mean, statistics.fmean(xs)) and math.isclose(ws.std(), statistics.pstdev(xs))
                    ''',
                    ['Accept events up to two minutes late: buffer by event time and advance a watermark before evaluating windows.',
                     'Expire per-card state for cards idle for 30 days, and bound the alert-suppression set the same way.',
                     'Score with several weak signals combined instead of hard thresholds, and measure precision and recall on labelled history.',
                     'Run it keyed by card id in Flink or Spark Structured Streaming with state in RocksDB, and write alerts idempotently by (card, rule, hour).']),
        ),
    ]
