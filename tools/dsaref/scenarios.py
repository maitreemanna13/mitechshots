"""Production data engineering scenarios (Distributed track). Python runs at build time; Spark and SQL are shown as not run."""
from dsaref.kit import chapter, p, scenario

NR = 'needs a Spark cluster or a database, which this site build does not run; it mirrors the tested Python above.'


def chapters():
    from dsaref import scenarios_more
    return _batch1() + scenarios_more.chapters()


def _batch1():
    return [
        chapter('scenarios-batch', 'Production Scenarios: Batch Data', 'Advanced',
            p('Each scenario starts from a business need, picks a structure and algorithm, tests a single-machine version, then explains what changes at scale. The single-machine code is the thing to reason about in an interview; the distributed version is what you would run.'),
            scenario('SC-01', 'Top 10 customers by revenue from 100 million transactions', 'Finance wants the ten highest-revenue customers this quarter.',
                     '100 million rows, about 5 million customers; refunds are negative amounts; ties must be deterministic.',
                     'Hash map customer → total, then a size-k heap.', 'Aggregate first (O(n)), then select Top-K (O(c log k)). Selecting top transactions first would be wrong.',
                     '''
                     import heapq, random
                     from collections import defaultdict

                     def top_customers(rows, k=10):
                         totals = defaultdict(int)                     # integer cents: no float drift
                         for customer, cents in rows:
                             totals[customer] += cents
                         return heapq.nsmallest(k, totals.items(), key=lambda kv: (-kv[1], kv[0]))

                     rng = random.Random(3)
                     rows = [(f"c{rng.randrange(5_000):04d}", rng.randrange(-2_000, 50_000)) for _ in range(200_000)]
                     best = top_customers(rows, 3)
                     single_biggest = max(rows, key=lambda r: r[1])
                     print("top 3 customers:", best)
                     print("customer of the single biggest transaction:", single_biggest[0], "(not the same question)")
                     assert best == sorted(best, key=lambda kv: (-kv[1], kv[0]))
                     ''',
                     'The dictionary of 5 million customers needs a few hundred MB in Python; 100 million rows must be streamed, not loaded.',
                     'Group by customer (partial aggregation before the shuffle, then a shuffle by customer), then a global Top-K that keeps k rows per partition before merging.',
                     'A skewed "unknown customer" key makes one task slow; floating-point sums drift; late refunds change the ranking after publication.',
                     'Exact aggregation costs a shuffle of one row per customer per partition; an approximate heavy-hitter sketch avoids it but cannot be used for financial reporting.',
                     spark=('PySpark', '''
                     from pyspark.sql import functions as F
                     top10 = (tx.groupBy("customer_id").agg(F.sum("amount_cents").alias("revenue"))
                                .orderBy(F.desc("revenue"), "customer_id").limit(10))''', NR),
                     follow=[('How would you make it incremental each day?', 'Keep a daily aggregate table per customer and merge only new partitions into running totals; recompute the Top-K from totals, which is small.')]),
            scenario('SC-02', 'Sort a 100 GB file with 4 GB of RAM', 'A legacy system needs one sorted extract file.',
                     '100 GB of fixed-format records, 4 GB of memory, local disk with room for one extra copy.',
                     'Sorted runs on disk and a min-heap of one record per run.', 'External merge sort: about 32 runs of ~3.2 GB (keeping 20% of memory as headroom), then one k-way merge pass.',
                     '''
                     import heapq, math, os, random, tempfile

                     def plan(data_gb, mem_gb, buffer_mb=64):
                         runs = math.ceil(data_gb / (mem_gb * 0.8))           # leave headroom for the process
                         fan_in = int(mem_gb * 1024 // buffer_mb)              # read buffers that fit in memory at once
                         passes = 1 if runs <= fan_in else math.ceil(math.log(runs, fan_in))
                         return runs, fan_in, passes

                     def external_sort(lines, chunk, workdir):
                         paths = []
                         for i in range(0, len(lines), chunk):
                             p = os.path.join(workdir, f"run{len(paths)}")
                             with open(p, "w") as f:
                                 f.writelines(sorted(lines[i:i + chunk]))
                             paths.append(p)
                         files = [open(p) for p in paths]
                         try:
                             return list(heapq.merge(*files))
                         finally:
                             for f in files:
                                 f.close()

                     runs, fan_in, passes = plan(100, 4)
                     print(f"100 GB with 4 GB RAM: {runs} runs, up to {fan_in} runs merged at once, {passes} merge pass(es)")
                     rng = random.Random(1)
                     lines = [f"{rng.randrange(10**9):010d},row\\n" for _ in range(30_000)]
                     with tempfile.TemporaryDirectory() as d:
                         assert external_sort(lines, 3_000, d) == sorted(lines)
                     print("simulation: 30,000 lines sorted with room for 3,000 at a time")
                     ''',
                     'Python lines are much larger in memory than on disk, so real chunk sizes must be measured; one sorted output file is a single-writer bottleneck.',
                     'Let an engine do it: a global sort samples the key range, range-partitions, sorts each partition (spilling as needed) and writes ordered part files. Ask whether one file is really needed.',
                     'A full disk during run writing, a crash mid-merge (restart from the runs, which are still valid), non-deterministic order for equal keys.',
                     'More, smaller runs mean more merge fan-in and seeks; larger buffers mean fewer runs merged per pass. Unix `sort` with `-S` and `-T` implements this well.',
                     spark=('PySpark', '''
                     df = spark.read.csv("s3://bucket/extract/")
                     df.orderBy("key").write.csv("s3://bucket/sorted/")   # range partitioning + per-partition sort''', NR)),
            scenario('SC-03', 'Find overlapping SCD Type 2 validity intervals', 'Point-in-time joins return two rows for some dates.',
                     'A customer dimension with 50 million versions; each version has valid_from (inclusive) and valid_to (exclusive, or open).',
                     'Rows grouped by business key, sorted by valid_from.', 'Sort per key and compare each version with the previous one: an overlap exists when valid_from < previous valid_to.',
                     '''
                     from datetime import date
                     from itertools import groupby

                     OPEN = date.max
                     versions = [("c1", date(2026, 1, 1), date(2026, 3, 1)), ("c1", date(2026, 2, 15), OPEN),
                                 ("c2", date(2026, 1, 1), date(2026, 2, 1)), ("c2", date(2026, 2, 1), OPEN),
                                 ("c3", date(2026, 1, 1), OPEN), ("c3", date(2026, 5, 1), OPEN)]

                     def problems(rows):
                         out = []
                         for key, grp in groupby(sorted(rows), key=lambda r: r[0]):
                             grp = list(grp)
                             if sum(1 for r in grp if r[2] == OPEN) > 1:
                                 out.append((key, "more than one current version"))
                             for prev, cur in zip(grp, grp[1:]):
                                 if cur[1] < prev[2]:
                                     out.append((key, f"overlap {cur[1]} < {prev[2]}"))
                                 elif cur[1] > prev[2]:
                                     out.append((key, f"gap {prev[2]} to {cur[1]}"))
                         return out

                     found = problems(versions)
                     for f in found:
                         print(*f)
                     assert [k for k, _ in found] == ["c1", "c3", "c3"]
                     ''',
                     'Sorting all versions in memory; with 50 million rows sort within each key in an engine.',
                     'Window functions: `LAG(valid_to) OVER (PARTITION BY key ORDER BY valid_from)`; flag rows where `valid_from < prev_valid_to`. The shuffle is by key.',
                     'Ties on valid_from; NULL valid_to used for open versions in some rows and 9999-12-31 in others; time zones on timestamps.',
                     'Run it as a data quality gate after each load (cheap) rather than repairing after users find duplicates.',
                     spark=('SQL', '''
                     SELECT customer_id, valid_from, prev_to
                     FROM (SELECT customer_id, valid_from,
                                  LAG(valid_to) OVER (PARTITION BY customer_id ORDER BY valid_from) AS prev_to
                           FROM dim_customer) v
                     WHERE valid_from < prev_to;''', NR)),
            scenario('SC-04', 'Attach the right dimension version to historical transactions', 'Revenue by customer tier must use the tier valid on the transaction date.',
                     '500 million transactions, 50 million dimension versions, both sortable by key and time.',
                     'Both inputs sorted by (key, time).', 'A merge (as-of) join: walk both sorted lists once, keeping the latest version that started on or before each transaction. O(n + m) after sorting, instead of a search per row.',
                     '''
                     from datetime import date

                     dims = [("c1", date(2026, 1, 1), "silver"), ("c1", date(2026, 3, 1), "gold"), ("c2", date(2026, 2, 1), "bronze")]
                     txs = [("c1", date(2025, 12, 30), 10), ("c1", date(2026, 2, 1), 20), ("c1", date(2026, 3, 1), 30),
                            ("c2", date(2026, 1, 15), 40), ("c2", date(2026, 6, 1), 50), ("c3", date(2026, 1, 1), 60)]

                     def as_of_join(txs, dims):
                         dims, out, j, current = sorted(dims), [], 0, None
                         for key, day, amount in sorted(txs):
                             while j < len(dims) and (dims[j][0], dims[j][1]) <= (key, day):
                                 current = dims[j]; j += 1
                             tier = current[2] if current and current[0] == key else None   # never borrow another key's version
                             out.append((key, day, amount, tier))
                         return out

                     result = as_of_join(txs, dims)
                     for r in result:
                         print(r)
                     assert [r[3] for r in result] == [None, "silver", "gold", None, "bronze", None]
                     ''',
                     'Both sides sorted in memory; the dimension must also carry valid_to if versions can end without a successor.',
                     'Range-join on key and `valid_from <= tx_date < valid_to` after a shuffle by key; or as-of join features where the engine provides them. Bucketing both tables by key removes the shuffle for repeated runs.',
                     'Transactions before the first version (return NULL, never the latest), overlapping versions (SC-03), late-arriving dimension versions that change past results.',
                     'Storing the surrogate key on the fact at load time avoids the join at query time but must be corrected when dimensions arrive late.'),
            scenario('SC-05', 'Merge 100 sorted data files', 'Daily partition files, each sorted by event time, must become one ordered stream.',
                     '100 files of 2 GB; the process may only hold a few hundred open file handles.',
                     'Min-heap holding the current head of each file.', 'K-way merge, O(N log k); if k exceeds the handle limit, merge in groups first (multi-pass).',
                     '''
                     import heapq, os, random, tempfile

                     def merge_files(paths, max_open):
                         rounds = 0
                         while len(paths) > 1:
                             rounds += 1
                             merged = []
                             for i in range(0, len(paths), max_open):
                                 group, files = paths[i:i + max_open], []
                                 out = group[0] + f".r{rounds}"
                                 try:
                                     files = [open(p) for p in group]
                                     with open(out, "w") as f:
                                         f.writelines(heapq.merge(*files))
                                 finally:
                                     for h in files:
                                         h.close()
                                 merged.append(out)
                             paths = merged
                         return paths[0], rounds

                     rng = random.Random(2)
                     with tempfile.TemporaryDirectory() as d:
                         everything, paths = [], []
                         for i in range(100):
                             rows = sorted(f"{rng.randrange(10**8):09d}\\n" for _ in range(200))
                             everything += rows
                             paths.append(os.path.join(d, f"part{i:03d}"))
                             with open(paths[-1], "w") as f:
                                 f.writelines(rows)
                         final, rounds = merge_files(paths, max_open=16)
                         with open(final) as f:
                             assert f.readlines() == sorted(everything)
                     print(f"100 sorted files merged with at most 16 open at a time in {rounds} rounds")
                     ''',
                     'Every extra round rereads and rewrites all data; tie order across files must be defined (add file index to the key).',
                     'Engines do the same in their shuffle and sort-merge machinery; when the consumer only needs order within a key, avoid the global merge entirely.',
                     'A truncated input file (validate counts and checksums first), a corrupt line in one file stopping the whole merge.',
                     'Raise the file handle limit before adding rounds; buffer reads to reduce seeks.'),
            scenario('SC-06', 'Process a large CSV in constant memory', 'A 40 GB CSV must be validated and summarised on a small VM.',
                     '40 GB, 4 GB RAM, one pass preferred.',
                     'Generators: one row in memory at a time; small dictionaries for the aggregates.', 'Stream, validate and aggregate in one pass; write rejects to a side file.',
                     '''
                     import csv, io, tracemalloc
                     from collections import Counter

                     def rows(n):
                         yield "id,country,amount\\n"
                         for i in range(n):
                             yield f"{i},{'UK' if i % 3 else 'FR'},{'x' if i % 5000 == 0 else i % 100}\\n"

                     def summarise(lines):
                         per_country, rejects = Counter(), 0
                         for row in csv.DictReader(lines):
                             try:
                                 per_country[row["country"]] += int(row["amount"])
                             except ValueError:
                                 rejects += 1
                         return per_country, rejects

                     for n in (20_000, 200_000):
                         tracemalloc.start()
                         totals, rejects = summarise(rows(n))
                         peak = tracemalloc.get_traced_memory()[1]
                         tracemalloc.stop()
                         print(f"{n:>7,} rows: totals {dict(totals)}, rejects {rejects}, peak memory {peak / 1024:.0f} KiB")
                     ''',
                     'Single-threaded parsing at a few hundred thousand rows per second in pure Python; the `csv` module does not validate types.',
                     'Convert to Parquet once with a columnar reader (PyArrow, DuckDB, Spark), then query columns. Split the file by byte ranges at newline boundaries to parallelise.',
                     'Quoted fields with embedded newlines break naive line splitting; encoding errors; a header that changes mid-file.',
                     'Pandas `read_csv(chunksize=...)` is a middle ground; DuckDB can aggregate a 40 GB CSV out of core with SQL.',
                     follow=[('Why did peak memory not grow with the row count?', 'Only one row and a small Counter are alive at any time; the generator never materialises the file.')]),
        ),
        chapter('scenarios-streaming', 'Production Scenarios: Streams and CDC', 'Expert',
            scenario('SC-07', 'Deduplicate billions of events with bounded memory', 'Producers retry, so the same event can arrive several times within minutes.',
                     'Billions of events a day, duplicates arrive within 10 minutes, memory per instance is fixed.',
                     'A time-bounded map of recent ids (exact) or rotating Bloom filters (approximate).', 'Keep ids only for the duplicate horizon; for an approximate variant, two Bloom filters rotated every horizon.',
                     '''
                     import hashlib

                     class RotatingBloom:
                         """Remembers ids for between one and two windows; never forgets within one window."""
                         def __init__(self, bits, k, window):
                             self.bits, self.k, self.window = bits, k, window
                             self.cur, self.old, self.started = bytearray(bits // 8), bytearray(bits // 8), 0
                         def _pos(self, x):
                             d = hashlib.blake2b(x.encode(), digest_size=16).digest()
                             a, b = int.from_bytes(d[:8], "big"), int.from_bytes(d[8:], "big")
                             return [(a + i * b) % self.bits for i in range(self.k)]
                         def _has(self, arr, ps):
                             return all(arr[p // 8] >> (p % 8) & 1 for p in ps)
                         def seen_before(self, event_id, t):
                             if t - self.started >= self.window:
                                 self.old, self.cur, self.started = self.cur, bytearray(self.bits // 8), t
                             ps = self._pos(event_id)
                             hit = self._has(self.cur, ps) or self._has(self.old, ps)
                             for p in ps:
                                 self.cur[p // 8] |= 1 << (p % 8)
                             return hit

                     f = RotatingBloom(bits=1 << 20, k=7, window=600)
                     stream = [(f"e{i}", i // 10) for i in range(50_000)] + [(f"e{i}", 5_000) for i in range(49_900, 50_000)]
                     dropped = sum(f.seen_before(e, t) for e, t in stream)
                     print(f"{len(stream):,} events, {dropped} dropped as duplicates (100 real duplicates), memory {2 * (1 << 20) // 8 // 1024} KiB")
                     assert dropped >= 100
                     ''',
                     'False positives drop a few genuine events: acceptable for clickstream counts, not for payments.',
                     'Partition by event id so each instance sees all copies of an id; keep state in the engine\'s state store with a watermark-based TTL; make the sink idempotent so a missed duplicate does no harm.',
                     'Duplicates later than the horizon pass through; restarts without checkpointed state forget recent ids.',
                     'Exact state costs memory per id; Bloom filters cost a small, tunable false-positive rate.',
                     spark=('PySpark', '''
                     deduped = (events.withWatermark("event_time", "10 minutes")
                                      .dropDuplicatesWithinWatermark(["event_id"]))   # Spark 3.5+''', NR)),
            scenario('SC-08', 'Apply out-of-order CDC updates correctly', 'A replica built from change data capture drifts from the source.',
                     'Change events with a log sequence number (LSN) per row change; arrival order is not guaranteed across partitions; deletes arrive as tombstones.',
                     'Map key → (LSN, value or tombstone).', 'Apply a change only if its LSN is newer than the stored one; keep tombstones until older changes can no longer arrive.',
                     '''
                     def apply(state, changes):
                         for key, lsn, op, value in changes:
                             cur = state.get(key)
                             if cur is None or lsn > cur[0]:
                                 state[key] = (lsn, None if op == "D" else value)
                         return {k: v for k, (_, v) in state.items() if v is not None}

                     changes = [("a1", 3, "U", {"tier": "gold"}), ("a1", 1, "I", {"tier": "basic"}),     # insert arrives late
                                ("a2", 2, "I", {"tier": "silver"}), ("a2", 5, "D", None), ("a2", 4, "U", {"tier": "gold"})]
                     state = {}
                     live = apply(state, changes)
                     print("live rows:", live, "| tombstone kept for a2:", state["a2"])
                     assert live == {"a1": {"tier": "gold"}}
                     assert apply(state, changes) == live                                         # replay is harmless
                     ''',
                     'Tombstones grow forever unless purged after a safe horizon; the state must be durable.',
                     'Use a table format MERGE keyed by primary key with a condition on the sequence column (`WHEN MATCHED AND s.lsn > t.lsn`), deduplicating the batch to the latest LSN per key first.',
                     'Missing LSNs (sequence gaps) mean lost changes: alert on gaps per source partition; primary key updates appear as delete plus insert.',
                     'Ordering by LSN costs a sort or a max per key per batch, but arrival-order application is simply incorrect.',
                     spark=('SQL', '''
                     MERGE INTO accounts t
                     USING (SELECT * FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY id ORDER BY lsn DESC) rn FROM changes) WHERE rn = 1) s
                     ON t.id = s.id
                     WHEN MATCHED AND s.lsn > t.lsn AND s.op = 'D' THEN DELETE
                     WHEN MATCHED AND s.lsn > t.lsn THEN UPDATE SET *
                     WHEN NOT MATCHED AND s.op <> 'D' THEN INSERT *;''', NR)),
            scenario('SC-09', 'Rolling 7-day statistics per account', 'Fraud rules need each account\'s spend over the last 7 days at every transaction.',
                     'Millions of accounts, events in time order per account, a few events per account per day.',
                     'Per-account deque of (time, amount) plus running sum and count.', 'Sliding time window: append the new event, evict events older than 7 days, update sums incrementally. O(1) amortized per event.',
                     '''
                     from collections import defaultdict, deque

                     WINDOW = 7 * 86_400

                     class Rolling:
                         def __init__(self):
                             self.q, self.total = defaultdict(deque), defaultdict(int)
                         def add(self, account, t, cents):
                             q = self.q[account]
                             q.append((t, cents)); self.total[account] += cents
                             while q and q[0][0] <= t - WINDOW:          # (t - 7 days, t]
                                 self.total[account] -= q.popleft()[1]
                             return self.total[account], len(q)

                     r = Rolling()
                     day = 86_400
                     events = [("a", 0, 100), ("a", 2 * day, 50), ("a", 6 * day, 25), ("a", 7 * day, 10), ("b", 7 * day, 999)]
                     out = [r.add(*e) for e in events]
                     print("(sum, count) after each event:", out)
                     assert out[3] == (85, 3) and out[4] == (999, 1)
                     ''',
                     'Out-of-order events break the eviction logic; state for dormant accounts is never freed.',
                     'In SQL: `SUM(amount) OVER (PARTITION BY account ORDER BY ts RANGE BETWEEN INTERVAL 7 DAYS PRECEDING AND CURRENT ROW)` (check your engine\'s range-frame syntax). In streaming: keyed state with a TTL and event-time timers.',
                     'Late events after the window moved; clock and time zone mistakes at the window boundary.',
                     'Exact per-event windows keep every event for 7 days; bucketed windows (hourly sums) use far less state at the cost of boundary precision.'),
            scenario('SC-10', 'Most frequent events in an unbounded stream', 'Show the top pages by views over a live stream.',
                     'Millions of distinct pages, unbounded stream, fixed memory.',
                     'Space-Saving: k counters, each with an error bound.', 'If the item has a counter, increment it; otherwise replace the smallest counter, inheriting its count as the error. Any item with true frequency above N/k is guaranteed to be kept.',
                     '''
                     import random
                     from collections import Counter

                     def space_saving(stream, k):
                         counts, errors = {}, {}
                         for x in stream:
                             if x in counts:
                                 counts[x] += 1
                             elif len(counts) < k:
                                 counts[x], errors[x] = 1, 0
                             else:
                                 victim = min(counts, key=counts.get)          # a heap or stream-summary list makes this O(1)
                                 floor = counts.pop(victim); errors.pop(victim)
                                 counts[x], errors[x] = floor + 1, floor
                         return counts, errors

                     rng = random.Random(4)
                     stream = rng.choices([f"p{i}" for i in range(2_000)], [1 / (i + 1) ** 1.1 for i in range(2_000)], k=60_000)
                     counts, errors = space_saving(stream, 50)
                     exact = Counter(stream)
                     top_est = sorted(counts, key=counts.get, reverse=True)[:5]
                     print("estimated top 5:", top_est, "| exact top 5:", [p for p, _ in exact.most_common(5)])
                     assert all(counts[p] - errors[p] <= exact[p] <= counts[p] for p in counts)     # guaranteed bounds
                     assert set(top_est) == {p for p, _ in exact.most_common(5)}
                     ''',
                     'The min search here is O(k) per eviction; production implementations use a linked bucket structure for O(1).',
                     'Run Space-Saving per partition and merge summaries (they are mergeable with bounded error), or use a Count-Min sketch with a heap of candidates.',
                     'Adversarial or very flat distributions give loose bounds; restarts lose the summary unless checkpointed.',
                     'Exact counts per page need memory for every page; Space-Saving needs k counters and gives guaranteed upper and lower bounds.'),
            scenario('SC-11', 'Sample 1,000 records from a stream of unknown size', 'Data quality checks need a uniform sample of today\'s events.',
                     'Unknown number of events (millions to billions), one pass, fixed memory.',
                     'Reservoir of k items.', 'Reservoir sampling: keep the first k; afterwards replace a random slot with probability k/(i+1).',
                     '''
                     import random
                     from collections import Counter

                     def reservoir(stream, k, rng):
                         sample = []
                         for i, x in enumerate(stream):
                             if i < k:
                                 sample.append(x)
                             else:
                                 j = rng.randrange(i + 1)
                                 if j < k:
                                     sample[j] = x
                         return sample

                     rng = random.Random(7)
                     hits = Counter()
                     for _ in range(2_000):                                       # every item should appear k/n of the time
                         hits.update(reservoir(range(100), 10, rng))
                     share = [hits[i] / 2_000 for i in range(100)]
                     print(f"each of 100 items kept {min(share):.3f} to {max(share):.3f} of the time (expected 0.100)")
                     assert 0.07 < min(share) and max(share) < 0.13 and len(reservoir(range(5), 10, rng)) == 5
                     ''',
                     'One reservoir per process; a sample from each partition is not a uniform sample of the whole unless merged by weight.',
                     'Per partition, keep a reservoir with random keys (assign each row a random number, keep the k smallest); merging partitions is then just taking the k smallest keys overall, which is uniform.',
                     'Non-seeded randomness makes audits irreproducible; seeding every partition with the same seed correlates samples.',
                     'A Bernoulli sample (`rand() < p`) is simpler and parallel but its size varies; a reservoir gives exactly k.',
                     spark=('PySpark', '''
                     from pyspark.sql import functions as F
                     sample = events.withColumn("r", F.rand(seed=42)).orderBy("r").limit(1000)   # k smallest random keys''', NR)),
            scenario('SC-12', 'Incremental aggregation that survives a crash', 'Hourly revenue must update every minute and never double count after a restart.',
                     'Micro-batches of events; the process can be killed at any moment.',
                     'Aggregate state plus the last committed batch id, written together.', 'Process batch → update state → commit state and batch id atomically. On restart, reload the last commit and replay later batches.',
                     '''
                     import json, os, tempfile

                     def run(batches, store, crash_after=None):
                         state = {"batch": -1, "totals": {}}
                         if os.path.exists(store):
                             with open(store) as f:
                                 state = json.load(f)
                         for batch_id, rows in batches:
                             if batch_id <= state["batch"]:
                                 continue                                     # already committed
                             for hour, cents in rows:
                                 state["totals"][hour] = state["totals"].get(hour, 0) + cents
                             if crash_after == batch_id:
                                 raise RuntimeError("killed before commit")
                             tmp = store + ".tmp"
                             with open(tmp, "w") as f:
                                 json.dump({**state, "batch": batch_id}, f)
                             os.replace(tmp, store)                           # atomic rename = commit
                             state["batch"] = batch_id
                         return state["totals"]

                     batches = [(0, [("10:00", 500)]), (1, [("10:00", 250), ("11:00", 100)]), (2, [("11:00", 75)])]
                     with tempfile.TemporaryDirectory() as d:
                         store = os.path.join(d, "state.json")
                         try:
                             run(batches, store, crash_after=1)
                         except RuntimeError as e:
                             print("crash:", e)
                         totals = run(batches, store)
                     print("after restart:", totals)
                     assert totals == {"10:00": 750, "11:00": 175}
                     ''',
                     'State and output in one local file; a real job writes results to a table and must make that write idempotent too.',
                     'Structured Streaming and Flink checkpoint state and source offsets together; the sink must be idempotent (MERGE on key, or overwrite by batch id) or transactional.',
                     'Committing the batch id before the output (data loss on crash) or after without idempotency (double counting).',
                     'Smaller batches mean lower latency and more commit overhead.'),
        ),
        chapter('scenarios-pipelines', 'Production Scenarios: Pipelines, Schemas and Migration', 'Advanced',
            scenario('SC-13', 'Detect schema differences recursively', 'A source silently changed a nested JSON schema and broke downstream jobs.',
                     'Nested schemas with structs and arrays; hundreds of fields.',
                     'Schemas as nested dicts; differences as (path, change) pairs.', 'Walk both schemas together with an explicit stack; report added, removed and type-changed paths.',
                     '''
                     def diff(old, new):
                         out, stack = [], [("", old, new)]
                         while stack:
                             path, a, b = stack.pop()
                             if isinstance(a, dict) and isinstance(b, dict):
                                 for k in sorted(a.keys() | b.keys(), reverse=True):
                                     p = f"{path}.{k}" if path else k
                                     if k not in b:
                                         out.append((p, "removed"))
                                     elif k not in a:
                                         out.append((p, "added"))
                                     else:
                                         stack.append((p, a[k], b[k]))
                             elif isinstance(a, list) and isinstance(b, list):
                                 stack.append((path + "[]", a[0], b[0]))           # arrays described by their element type
                             elif a != b:
                                 out.append((path, f"type {a} -> {b}"))
                         return sorted(out)

                     old = {"id": "long", "user": {"name": "string", "age": "int"}, "items": [{"sku": "string", "qty": "int"}]}
                     new = {"id": "string", "user": {"name": "string"}, "items": [{"sku": "string", "qty": "int", "price": "decimal(10,2)"}]}
                     for change in diff(old, new):
                         print(*change)
                     assert diff(old, old) == []
                     ''',
                     'Treats every type change alike; some are safe widenings (int to long) and some break readers.',
                     'Compare the registered schema (schema registry, table metadata) on every load and classify changes as compatible or breaking before writing; block breaking ones.',
                     'Field renames appear as remove plus add; case-only differences; nullable changes not represented in this simple model.',
                     'Strict gates stop bad data but block legitimate evolution; allow additive changes automatically and require review for the rest.'),
            scenario('SC-14', 'Find heavily skewed partition keys before a join', 'A nightly join takes hours because one task never finishes.',
                     '2 billion rows; the join key has a long tail; a sample is acceptable.',
                     'Counts per key from a sample, or a heavy-hitter sketch.', 'Count keys in a uniform sample, scale up, and flag keys whose estimated share exceeds what one task can handle.',
                     '''
                     import random
                     from collections import Counter

                     rng = random.Random(11)
                     keys = [f"k{i}" for i in range(10_000)]
                     data = rng.choices(keys, [1 / (i + 1) ** 1.3 for i in range(10_000)], k=300_000) + [None] * 40_000
                     sample = [x for x in data if rng.random() < 0.02]
                     counts = Counter(sample)
                     tasks = 200
                     fair_share = len(sample) / tasks
                     hot = [(k, c / len(sample)) for k, c in counts.most_common() if c > 2 * fair_share]
                     print(f"sample {len(sample):,} rows; keys above 2x a task's fair share:")
                     for k, share in hot:
                         print(f"  {k!s:>5}: {share:.1%} of rows")
                     assert hot[0][0] in (None, "k0")
                     ''',
                     'Sampling can miss medium-hot keys; the threshold depends on task count and memory.',
                     'Compute the key histogram with an aggregate (`GROUP BY key ORDER BY count DESC LIMIT 50`) or approximate it; then salt the hot keys, filter NULLs before the join, or let AQE split skewed partitions.',
                     'NULL keys are often the worst offender and never match in an inner join anyway; key distributions change day to day.',
                     'An exact histogram costs a full aggregation; a sample is cheap and usually enough to find the few keys that matter.'),
            scenario('SC-15', 'Rate limiter for an ingestion API', 'Protect a source API from too many requests per client.',
                     'Thousands of clients; limit of N requests per rolling minute each.',
                     'Per-client sliding window counter (two fixed windows, weighted) or token bucket.', 'Token bucket: tokens refill at a steady rate up to a burst size; a request spends a token or is rejected. O(1) memory per client.',
                     '''
                     class TokenBucket:
                         def __init__(self, rate_per_s, burst):
                             self.rate, self.burst, self.tokens, self.last = rate_per_s, burst, burst, 0.0
                         def allow(self, now):
                             self.tokens = min(self.burst, self.tokens + (now - self.last) * self.rate)
                             self.last = now
                             if self.tokens >= 1:
                                 self.tokens -= 1
                                 return True
                             return False

                     b = TokenBucket(rate_per_s=2, burst=5)
                     burst = [b.allow(0.0) for _ in range(8)]                 # 5 allowed immediately
                     later = [b.allow(t) for t in (1.0, 1.0, 1.0)]             # 2 tokens refilled after 1 s
                     print("burst at t=0:", burst, "| at t=1s:", later)
                     assert burst.count(True) == 5 and later == [True, True, False]
                     ''',
                     'In-process state: several API servers each allow the full rate.',
                     'Keep counters in a shared store with atomic increments (for example a Redis-style key per client and window) or route each client to one server by consistent hashing.',
                     'Clock skew between servers; a store outage (fail open or fail closed is a business decision).',
                     'A sliding log is exact but stores every timestamp; fixed windows allow double bursts at boundaries; token bucket allows controlled bursts.'),
            scenario('SC-16', 'Detect missing or duplicated records after a migration', 'A table moved from an on-premises database to a lakehouse must be proven complete.',
                     '3 billion rows; primary key present; source and target in different systems.',
                     'Per-bucket counts and checksums, then key-level comparison of mismatched buckets only.', 'Bucket by hash of key in both systems, compare (count, sum of row hashes); for differing buckets compare key multisets to classify missing, extra and duplicated keys.',
                     '''
                     import hashlib
                     from collections import Counter

                     def bucket(key, n=32):
                         return int(hashlib.md5(str(key).encode()).hexdigest(), 16) % n

                     source = list(range(10_000))
                     target = [k for k in source if k not in (17, 4_321)] + [99, 99, 7_777] + [12_000]

                     def summary(keys):
                         s = Counter()
                         for k in keys:
                             s[bucket(k)] += 1
                         return s

                     a, b = summary(source), summary(target)
                     bad = {x for x in set(a) | set(b) if a[x] != b[x]}
                     cs = Counter(k for k in source if bucket(k) in bad)
                     ct = Counter(k for k in target if bucket(k) in bad)
                     missing = sorted(k for k in cs if k not in ct)
                     extra = sorted(k for k in ct if k not in cs)
                     dups = sorted(k for k in ct if k in cs and ct[k] > cs[k])
                     print(f"{len(bad)} of 32 buckets differ | missing {missing} | extra {extra} | duplicated {dups}")
                     assert (missing, extra, dups) == ([17, 4321], [12000], [99, 7777])
                     ''',
                     'Counts alone miss a duplicate that cancels a missing row in the same bucket, so compare hashes of content too (see the reconciliation chapter).',
                     'Run the bucket summary as one aggregate query in each system (same hash function and key normalisation in both), transfer only the summaries, then drill into differing buckets.',
                     'Different hash or string normalisation between systems (trailing spaces, case, time zones) makes every bucket differ.',
                     'More buckets mean smaller drill-downs but larger summaries; two levels (Merkle-style) scale to billions.'),
            scenario('SC-17', 'Merge overlapping sessions per user', 'Product analytics needs one row per continuous viewing session per user.',
                     'Hundreds of millions of (user, start, end) view events, unsorted.',
                     'Events grouped by user, sorted by start.', 'For each user, merge intervals that overlap or are within a 30-minute gap.',
                     '''
                     from itertools import groupby

                     GAP = 30 * 60

                     def sessions(events):
                         out = []
                         for user, grp in groupby(sorted(events), key=lambda e: e[0]):
                             cur = None
                             for _, s, e in grp:
                                 if cur and s <= cur[2] + GAP:
                                     cur[2] = max(cur[2], e)
                                 else:
                                     if cur:
                                         out.append(tuple(cur))
                                     cur = [user, s, e]
                             out.append(tuple(cur))
                         return out

                     ev = [("u1", 0, 600), ("u1", 1_000, 1_500), ("u1", 5_000, 5_100), ("u2", 100, 200), ("u1", 300, 900)]
                     result = sessions(ev)
                     print(result)
                     assert result == [("u1", 0, 1_500), ("u1", 5_000, 5_100), ("u2", 100, 200)] and sessions([]) == []
                     ''',
                     'Sorting all events at once; one hyperactive user dominates one group.',
                     'Shuffle by user and sort within each partition; in SQL use `LAG(end)` to mark session starts and a running `SUM` of the start flags as the session id.',
                     'Events spanning midnight or partition boundaries; clock skew between devices.',
                     'Gap thresholds are product decisions; store raw events so sessions can be recomputed.',
                     spark=('SQL', '''
                     WITH flagged AS (
                       SELECT user_id, start_ts, end_ts,
                              CASE WHEN start_ts <= MAX(end_ts) OVER (PARTITION BY user_id ORDER BY start_ts
                                       ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) + INTERVAL 30 MINUTES
                                   THEN 0 ELSE 1 END AS is_new
                       FROM views)
                     SELECT user_id, MIN(start_ts) AS session_start, MAX(end_ts) AS session_end
                     FROM (SELECT *, SUM(is_new) OVER (PARTITION BY user_id ORDER BY start_ts) AS session_id FROM flagged) s
                     GROUP BY user_id, session_id;''', NR)),
        ),
    ]
