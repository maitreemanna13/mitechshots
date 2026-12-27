"""Production scenarios SC-18 to SC-30. Python runs at build time; Spark and SQL are shown as not run."""
from dsaref.kit import chapter, p, scenario

NR = 'needs a Spark cluster or a database, which this site build does not run; it mirrors the tested Python above.'


def chapters():
    return [
        chapter('scenarios-orchestration', 'Production Scenarios: Orchestration and Reliability', 'Advanced',
            p('These scenarios are about running pipelines rather than computing results: which partitions to rebuild, what bounds the run time, how to retry safely and what breaks when something upstream changes.'),
            scenario('SC-18', 'Reprocess only the partitions touched by late data', 'Daily revenue is published each morning, but events keep arriving for earlier days.',
                     'Partitioned by event date; most events arrive the same day, a few up to a week late; full reloads take hours.',
                     'Set of touched partitions per load; raw events kept by event date.', 'Collect the event dates in each batch, recompute just those partitions from raw data and overwrite them (idempotent). Events later than the allowed lateness go to a separate table for review.',
                     '''
                     from collections import defaultdict
                     from datetime import date

                     LATENESS_DAYS = 2
                     raw, published, too_late = defaultdict(list), {}, []

                     def load(load_day, batch):
                         touched = set()
                         for event_day, cents in batch:
                             if (date.fromisoformat(load_day) - date.fromisoformat(event_day)).days > LATENESS_DAYS:
                                 too_late.append((event_day, cents))
                                 continue
                             raw[event_day].append(cents)
                             touched.add(event_day)
                         for day in sorted(touched):
                             published[day] = sum(raw[day])           # overwrite the whole partition
                         return sorted(touched)

                     print("load 12-01 rebuilt", load("2026-12-01", [("2026-12-01", 100), ("2026-12-01", 50)]))
                     print("load 12-02 rebuilt", load("2026-12-02", [("2026-12-02", 70), ("2026-12-01", 30)]))
                     print("load 12-05 rebuilt", load("2026-12-05", [("2026-12-05", 10), ("2026-12-01", 5), ("2026-12-04", 20)]))
                     print("published:", published, "| held for review:", too_late)
                     assert published == {"2026-12-01": 180, "2026-12-02": 70, "2026-12-04": 20, "2026-12-05": 10}
                     assert too_late == [("2026-12-01", 5)]
                     ''',
                     'Raw events live in memory; a real job reads the touched partitions back from storage.',
                     'Compute the distinct event dates in the incoming batch, then rebuild those partitions with dynamic partition overwrite (or a table-format MERGE). Downstream jobs need the same list, so publish it as part of the run metadata.',
                     'Appending instead of overwriting double counts on reruns; a late event for a closed financial period may need a correction process rather than a silent change.',
                     'A longer lateness window is more complete but rewrites more partitions per run; say in the published numbers how late data is handled.',
                     spark=('PySpark', '''
                     from pyspark.sql import functions as F
                     spark.conf.set("spark.sql.sources.partitionOverwriteMode", "dynamic")
                     touched = [r.event_date for r in batch.select("event_date").distinct().collect()]
                     (raw.where(F.col("event_date").isin(touched))
                         .groupBy("event_date").agg(F.sum("amount_cents").alias("revenue_cents"))
                         .write.mode("overwrite").partitionBy("event_date").parquet("s3://bucket/daily_revenue/"))''', NR)),
            scenario('SC-19', 'Find what bounds a pipeline\'s run time', 'The nightly pipeline misses its 06:00 deadline; the team wants to know which task to optimise.',
                     'A few hundred tasks with dependencies and historical durations; unlimited parallelism assumed.',
                     'Directed acyclic graph; earliest finish time per task.', 'Critical path: process tasks in topological order, finish = start + duration where start is the latest finish among dependencies; follow the latest dependency back from the last task.',
                     '''
                     from graphlib import TopologicalSorter

                     TASKS = {"extract_orders": (20, []), "extract_customers": (5, []),
                              "clean_orders": (15, ["extract_orders"]), "dim_customer": (10, ["extract_customers"]),
                              "fact_sales": (25, ["clean_orders", "dim_customer"]), "report": (5, ["fact_sales"]),
                              "ml_features": (20, ["clean_orders"])}

                     def critical_path(tasks):
                         finish, via = {}, {}
                         for t in TopologicalSorter({k: deps for k, (_, deps) in tasks.items()}).static_order():
                             duration, deps = tasks[t]
                             via[t] = max(deps, key=finish.get, default=None)
                             finish[t] = (finish[via[t]] if via[t] else 0) + duration
                         node, path = max(finish, key=finish.get), []
                         total = finish[node]
                         while node:
                             path.append(node)
                             node = via[node]
                         return total, path[::-1]

                     total, path = critical_path(TASKS)
                     print(f"{total} min (sum of all tasks {sum(d for d, _ in TASKS.values())} min):", " -> ".join(path))
                     faster_dim = critical_path({**TASKS, "dim_customer": (5, ["extract_customers"])})[0]
                     faster_clean = critical_path({**TASKS, "clean_orders": (10, ["extract_orders"])})[0]
                     print(f"dim_customer 5 min faster: {faster_dim} min | clean_orders 5 min faster: {faster_clean} min")
                     assert (total, faster_dim, faster_clean) == (65, 65, 60)
                     ''',
                     'Assumes every ready task starts immediately; real schedulers have pool limits and queueing.',
                     'Pull durations from the orchestrator\'s run history (median or p90 per task) and compute the path daily; the critical path can change as data grows.',
                     'Using one unusually fast or slow run as the duration; hidden dependencies (two tasks sharing a warehouse) that are not edges in the DAG.',
                     'Optimising a task off the critical path does not move the deadline; shortening the path can expose a new one.'),
            scenario('SC-20', 'Retry a flaky sink safely', 'Writes to an external API time out occasionally; messages are redelivered after restarts.',
                     'Thousands of messages per minute; the API allows upserts by key; some failures are permanent.',
                     'Per-message attempt counter, dead-letter list, writes keyed by message id.', 'Retry with exponential backoff and full jitter up to a cap; after the last attempt move the message to a dead-letter queue. Upsert by key so redelivery cannot create duplicates.',
                     '''
                     import random

                     class FlakySink:
                         def __init__(self, failures):
                             self.failures, self.rows, self.calls = dict(failures), {}, 0
                         def write(self, key, value):
                             self.calls += 1
                             if self.failures.get(key, 0) > 0:
                                 self.failures[key] -= 1
                                 raise TimeoutError(key)
                             self.rows[key] = value                       # upsert: same key, same row

                     def deliver(messages, sink, rng, attempts=4, base=0.5, cap=8.0):
                         dead, waited = [], 0.0
                         for key, value in messages:
                             for attempt in range(attempts):
                                 try:
                                     sink.write(key, value)
                                     break
                                 except TimeoutError:
                                     if attempt == attempts - 1:
                                         dead.append(key)
                                     else:
                                         waited += rng.uniform(0, min(cap, base * 2 ** attempt))   # full jitter
                         return dead, waited

                     sink = FlakySink({"m2": 2, "m4": 10})
                     messages = [("m1", 1), ("m2", 2), ("m3", 3), ("m4", 4), ("m2", 2)]          # m2 redelivered
                     dead, waited = deliver(messages, sink, random.Random(0))
                     print(f"rows {sink.rows} | dead letters {dead} | {sink.calls} calls | {waited:.2f} s of backoff")
                     assert sink.rows == {"m1": 1, "m2": 2, "m3": 3} and dead == ["m4"] and sink.calls == 10
                     ''',
                     'Retries block the loop; a real consumer schedules retries without holding up other messages.',
                     'Use the platform\'s retry and dead-letter support (for example a queue\'s redrive policy) and make every sink write idempotent: upsert by key, or keep a table of processed message ids.',
                     'Retrying non-retryable errors (bad request) wastes attempts; retry storms when every client retries in sync (jitter prevents this); dead letters nobody reviews.',
                     'More attempts recover more transient failures but delay detection of permanent ones.'),
            scenario('SC-21', 'Which tables break if a column changes?', 'A source team wants to rename a column and asks what depends on it.',
                     'Thousands of tables, views, models and dashboards with recorded lineage.',
                     'Directed graph: dataset → datasets built from it.', 'Breadth-first search downstream from the changed dataset; topologically order the affected nodes to get a safe rebuild order.',
                     '''
                     from collections import deque
                     from graphlib import TopologicalSorter

                     EDGES = {"raw.orders": ["stg.orders"], "stg.orders": ["fact_sales", "fact_returns"],
                              "raw.customers": ["dim_customer"], "dim_customer": ["fact_sales"],
                              "fact_sales": ["dash.revenue", "ml.churn_features"], "fact_returns": ["dash.returns"],
                              "ml.churn_features": ["ml.churn_model"]}

                     def downstream(start):
                         seen, queue = {start}, deque([start])
                         while queue:
                             for nxt in EDGES.get(queue.popleft(), []):
                                 if nxt not in seen:
                                     seen.add(nxt)
                                     queue.append(nxt)
                         return seen - {start}

                     hit = downstream("dim_customer")
                     parents = {n: [p for p, kids in EDGES.items() if n in kids and p in hit] for n in hit}
                     order = list(TopologicalSorter(parents).static_order())
                     print("affected:", sorted(hit))
                     print("rebuild order:", order, "| dashboards to warn:", sorted(n for n in hit if n.startswith("dash.")))
                     assert hit == {"fact_sales", "dash.revenue", "ml.churn_features", "ml.churn_model"} and order[0] == "fact_sales"
                     ''',
                     'Table-level lineage over-reports: a dashboard that never reads the renamed column is flagged anyway.',
                     'Lineage comes from query logs or a catalog; column-level lineage narrows the answer. Run the impact query in CI when a schema change is proposed.',
                     'Lineage gaps (ad hoc scripts, exports to spreadsheets) make the answer incomplete: treat it as a lower bound.',
                     'Column-level lineage is more precise but expensive to capture for every query.'),
            scenario('SC-22', 'Plan a one-year backfill on a fixed number of workers', 'A logic fix means a year of daily partitions must be recomputed before month end.',
                     '365 daily jobs with estimated run times (month-end days are much larger); 8 workers.',
                     'Min-heap of worker finish times.', 'Longest Processing Time first: sort jobs by descending duration and always give the next job to the least-loaded worker. Guaranteed within 4/3 of the best possible schedule.',
                     '''
                     import heapq, math, random

                     rng = random.Random(9)
                     days = [rng.randrange(5, 20) * (6 if d % 30 == 29 else 1) for d in range(365)]   # minutes

                     def schedule(durations, workers):
                         heap = [0] * workers
                         for d in durations:
                             heapq.heappush(heap, heapq.heappop(heap) + d)
                         return max(heap)

                     lower = max(max(days), math.ceil(sum(days) / 8))
                     in_date_order = schedule(days, 8)
                     lpt = schedule(sorted(days, reverse=True), 8)
                     print(f"total {sum(days)} min on 8 workers | lower bound {lower} | date order {in_date_order} | longest first {lpt}")
                     assert lower <= lpt <= 4 / 3 * lower
                     ''',
                     'Estimates are guesses; the plan should adapt as actual durations come in (the heap version already does when jobs are dispatched as workers free up).',
                     'In an orchestrator, set the pool size to the worker count and submit the longest partitions first (priority weights). Check the source and target can take that many concurrent jobs.',
                     'One very large partition sets the floor (the max(days) term in the lower bound); split it. Backfills competing with daily production runs.',
                     'Running recent days first serves users sooner; longest first finishes the whole backfill sooner.'),
        ),
        chapter('scenarios-quality', 'Production Scenarios: Data Quality and Modelling', 'Advanced',
            scenario('SC-23', 'Link customer records that share an email or phone', 'Marketing needs one profile per person across several source systems.',
                     '200 million records, each with a few identifiers; identifiers chain (A shares a phone with B, B shares an email with C).',
                     'Union-find over record ids.', 'For each identifier, union every record that uses it with the first record seen with it; clusters are the connected components. Ignore identifiers shared by too many records (placeholders like "n/a").',
                     '''
                     from collections import Counter, defaultdict

                     RECORDS = {"r1": {"a@x.com", "+4411"}, "r2": {"+4411", "b@y.com"}, "r3": {"c@z.com", "n/a"},
                                "r4": {"b@y.com"}, "r5": {"c@z.com", "+4499"}, "r6": {"d@w.com", "n/a"}, "r7": {"n/a"}}

                     def clusters(records, max_share):
                         uses = Counter(i for ids in records.values() for i in ids)
                         parent, first = {r: r for r in records}, {}
                         def find(x):
                             while parent[x] != x:
                                 parent[x] = parent[parent[x]]
                                 x = parent[x]
                             return x
                         for r, ids in records.items():
                             for i in ids:
                                 if uses[i] > max_share:
                                     continue
                                 if i in first:
                                     parent[find(r)] = find(first[i])
                                 else:
                                     first[i] = r
                         groups = defaultdict(list)
                         for r in records:
                             groups[find(r)].append(r)
                         return sorted(sorted(g) for g in groups.values())

                     print("no guard: ", clusters(RECORDS, max_share=99))
                     print("guarded:  ", clusters(RECORDS, max_share=2))
                     assert clusters(RECORDS, 2) == [["r1", "r2", "r4"], ["r3", "r5"], ["r6"], ["r7"]]
                     ''',
                     'One dictionary of all identifiers; the share threshold is a crude guard against over-merging.',
                     'Connected components on a graph of records and identifiers (GraphFrames, or iterative min-label propagation in SQL). Normalise identifiers first: lower-case emails, E.164 phone numbers.',
                     'One shared identifier (a family phone, a shop\'s email) merges unrelated people into a giant cluster; check cluster size distribution every run.',
                     'Deterministic rules are explainable; probabilistic matching (names, addresses) finds more links but needs review and thresholds.',
                     spark=('PySpark', '''
                     from graphframes import GraphFrame        # separate package
                     spark.sparkContext.setCheckpointDir("s3://bucket/checkpoints/")
                     # vertices: record ids and identifier values; edges: record -> identifier
                     components = GraphFrame(vertices, edges).connectedComponents()''', NR)),
            scenario('SC-24', 'Find inserts, updates and deletes between two full snapshots', 'A source only provides a full daily extract, but the warehouse wants changes.',
                     '80 million rows per snapshot with a primary key; no change timestamps.',
                     'Map key → hash of the non-key columns.', 'Keys only in today are inserts, only in yesterday are deletes, in both with different hashes are updates. Hash a canonical encoding so NULL and the string "None" differ.',
                     '''
                     import hashlib, json

                     def naive_hash(row):
                         return hashlib.sha256("|".join(str(row[c]) for c in sorted(row)).encode()).hexdigest()

                     def row_hash(row):
                         return hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()

                     old = {1: {"name": "Ann", "city": "Leeds"}, 2: {"name": "Bo", "city": None}, 3: {"name": "Cy", "city": "York"}}
                     new = {1: {"name": "Ann", "city": "Leeds"}, 2: {"name": "Bo", "city": "None"}, 4: {"name": "Di", "city": "Bath"}}

                     def changes(old, new, h):
                         oh, nh = {k: h(v) for k, v in old.items()}, {k: h(v) for k, v in new.items()}
                         return {"insert": sorted(nh.keys() - oh.keys()), "delete": sorted(oh.keys() - nh.keys()),
                                 "update": sorted(k for k in oh.keys() & nh.keys() if oh[k] != nh[k])}

                     print("naive hash:    ", changes(old, new, naive_hash))
                     print("canonical hash:", changes(old, new, row_hash))
                     assert changes(old, new, row_hash) == {"insert": [4], "delete": [3], "update": [2]}
                     assert changes(old, new, naive_hash)["update"] == []        # NULL became "None": missed
                     ''',
                     'Both snapshots\' hashes in memory: 80 million keys need a few GB in Python.',
                     'A full outer join on the key with stored row hashes; only the changed rows are written onward. Store the hash with each snapshot so yesterday is not rehashed.',
                     'Column order or type changes alter every hash (a "full table update" alarm is a useful check); floating-point formatting differences between systems.',
                     'Snapshot diffing costs a full scan per day; ask the source for CDC or an updated-at column when volumes grow.',
                     spark=('SQL', '''
                     SELECT COALESCE(n.id, o.id) AS id,
                            CASE WHEN o.id IS NULL THEN 'insert' WHEN n.id IS NULL THEN 'delete' ELSE 'update' END AS change_type
                     FROM snapshot_today n
                     FULL OUTER JOIN snapshot_yesterday o ON n.id = o.id
                     WHERE o.id IS NULL OR n.id IS NULL OR n.row_hash <> o.row_hash;''', NR)),
            scenario('SC-25', 'Flatten an employee hierarchy', 'HR reporting needs every employee\'s chain of managers and depth.',
                     '300,000 employees; a manager id per row; data errors include cycles and managers who no longer exist.',
                     'Children lists per manager; breadth-first search from the root.', 'BFS from employees with no manager, carrying the path; anything not reached is in a cycle or has a missing manager. O(n) visits.',
                     '''
                     from collections import defaultdict, deque

                     MANAGER = {"ceo": None, "cto": "ceo", "cfo": "ceo", "eng1": "cto", "eng2": "eng1",
                                "acct": "cfo", "x": "y", "y": "x", "temp": "left_company"}

                     children = defaultdict(list)
                     for emp, mgr in MANAGER.items():
                         children[mgr].append(emp)
                     paths, queue = {}, deque((e, (e,)) for e in children[None])
                     while queue:
                         emp, path = queue.popleft()
                         paths[emp] = path
                         queue.extend((c, path + (c,)) for c in children[emp])

                     for emp in ("eng2", "acct"):
                         print(f"{emp}: depth {len(paths[emp]) - 1}, chain {' > '.join(paths[emp])}")
                     unreached = sorted(MANAGER.keys() - paths.keys())
                     print("not reachable from the top (cycle or missing manager):", unreached)
                     assert unreached == ["temp", "x", "y"] and len(paths["eng2"]) == 4
                     ''',
                     'Storing a full path per employee costs O(n × depth) memory; store parent and depth and compute paths on demand if that matters.',
                     'A recursive CTE does the same BFS level by level; add a depth limit so a cycle cannot loop forever. Some warehouses limit recursion depth, so iterating a self-join until no new rows appear is the fallback.',
                     'Cycles from data entry errors; several roots after a reorganisation; a manager change mid-month (use the SCD history from SC-03/SC-04).',
                     'Precomputing a closure table (every ancestor, descendant pair) makes "everyone under X" a simple join at the cost of storage.',
                     spark=('SQL', '''
                     WITH RECURSIVE chain AS (
                       SELECT employee_id, CAST(employee_id AS VARCHAR(2000)) AS path, 0 AS depth
                       FROM employees WHERE manager_id IS NULL
                       UNION ALL
                       SELECT e.employee_id, c.path || ' > ' || e.employee_id, c.depth + 1
                       FROM employees e JOIN chain c ON e.manager_id = c.employee_id
                       WHERE c.depth < 50
                     )
                     SELECT * FROM chain;''', NR)),
            scenario('SC-26', 'Fill gaps in a daily metrics series', 'A dashboard shows misleading lines because days with no sales are missing, not zero.',
                     'Daily metrics per store, some days absent; balances that should carry forward.',
                     'A calendar spine (every day in the range) left-joined to the facts.', 'Generate the spine, fill counts with 0 and carry the last known balance forward. Never interpolate money.',
                     '''
                     from datetime import date, timedelta

                     sales = {"2026-12-01": 5, "2026-12-02": 3, "2026-12-05": 7}
                     balance = {"2026-12-01": 100, "2026-12-04": 80}
                     start, end = date(2026, 12, 1), date(2026, 12, 6)
                     spine = [(start + timedelta(days=d)).isoformat() for d in range((end - start).days + 1)]

                     filled, last = [], None
                     for day in spine:
                         last = balance.get(day, last)
                         filled.append((day, sales.get(day, 0), last))
                     for row in filled:
                         print(row)
                     assert filled[2] == ("2026-12-03", 0, 100) and filled[5] == ("2026-12-06", 0, 80)
                     ''',
                     'A balance before its first known value stays None; decide whether that means zero or unknown.',
                     'Keep a calendar dimension table and cross join it with the entity list (stores) for the spine, then left join facts. Carry forward with `last_value(... IGNORE NULLS)` over a window.',
                     'A cross join of a large calendar with millions of entities explodes: restrict the spine to each entity\'s active date range.',
                     'Filling at query time keeps storage small; materialising the filled table makes dashboards simpler and faster.',
                     spark=('SQL', '''
                     WITH spine AS (SELECT explode(sequence(DATE'2026-12-01', DATE'2026-12-06', INTERVAL 1 DAY)) AS day)
                     SELECT s.day,
                            COALESCE(m.sales, 0) AS sales,
                            last_value(b.balance, true) OVER (ORDER BY s.day ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS balance
                     FROM spine s
                     LEFT JOIN daily_sales m ON m.day = s.day
                     LEFT JOIN balances b ON b.day = s.day;''', NR)),
            scenario('SC-27', 'Compact thousands of small files', 'Queries on a streaming-ingested table slow down as small files pile up.',
                     'Thousands of files of 1–40 MB per partition; target file size 128 MB.',
                     'Bins with remaining capacity.', 'First-fit decreasing bin packing: sort files by size descending and put each into the first output file with room. Close to the minimum number of files.',
                     '''
                     import math, random

                     def plan(sizes, target):
                         bins = []                                        # [remaining MB, [file names]]
                         for name, size in sorted(sizes.items(), key=lambda kv: -kv[1]):
                             for b in bins:
                                 if b[0] >= size:
                                     b[0] -= size
                                     b[1].append(name)
                                     break
                             else:
                                 bins.append([target - size, [name]])
                         return [names for _, names in bins]

                     rng = random.Random(5)
                     sizes = {f"part-{i:04d}": rng.randrange(1, 40) for i in range(400)}
                     groups = plan(sizes, 128)
                     total = sum(sizes.values())
                     print(f"{len(sizes)} files, {total} MB -> {len(groups)} files of at most 128 MB (lower bound {math.ceil(total / 128)})")
                     assert sorted(n for g in groups for n in g) == sorted(sizes)
                     assert all(sum(sizes[n] for n in g) <= 128 for g in groups)
                     ''',
                     'Scanning every bin per file is O(files × bins); fine per partition, which is how compaction runs.',
                     'Table formats provide this (`OPTIMIZE` in Delta Lake, `rewrite_data_files` in Iceberg) and plan bins per partition; schedule it after ingestion, not during heavy writes.',
                     'Compaction conflicting with concurrent writers; rewriting files that are already large (filter them out); forgetting to expire old snapshots so storage doubles.',
                     'Larger targets mean fewer files but less parallelism for small queries; sorting while compacting (clustering) improves data skipping but costs more.'),
        ),
        chapter('scenarios-analytics', 'Production Scenarios: Analytics at Scale', 'Expert',
            scenario('SC-28', 'Conversion funnel with ordered steps', 'Product wants to know how many users go view → cart → purchase within an hour.',
                     'Billions of events; steps must happen in order; each user counted once per step.',
                     'Events grouped by user and sorted by time.', 'For each view, walk forward within the window matching the next expected step; keep the furthest step reached per user.',
                     '''
                     from collections import defaultdict

                     STEPS, WINDOW = ["view", "cart", "purchase"], 3600

                     def funnel(events):
                         by_user = defaultdict(list)
                         for user, t, name in events:
                             by_user[user].append((t, name))
                         reached = [0] * len(STEPS)
                         for evs in by_user.values():
                             evs.sort()
                             best = 0
                             for i, (t0, name) in enumerate(evs):
                                 if name != STEPS[0]:
                                     continue
                                 k = 1
                                 for t, name2 in evs[i + 1:]:
                                     if t - t0 > WINDOW:
                                         break
                                     if k < len(STEPS) and name2 == STEPS[k]:
                                         k += 1
                                 best = max(best, k)
                             for s in range(best):
                                 reached[s] += 1
                         return reached

                     events = [("u1", 0, "view"), ("u1", 100, "cart"), ("u1", 200, "purchase"),
                               ("u2", 0, "view"), ("u2", 50, "purchase"), ("u2", 100, "cart"),      # purchase before cart
                               ("u3", 0, "view"), ("u3", 5000, "cart"), ("u3", 6000, "view"), ("u3", 6100, "cart"),
                               ("u4", 0, "cart"), ("u5", 0, "view")]
                     reached = funnel(events)
                     print(" -> ".join(f"{s}: {n}" for s, n in zip(STEPS, reached)), f"| overall conversion {reached[-1] / reached[0]:.0%}")
                     assert reached == [4, 3, 1]
                     ''',
                     'Restarting the walk at every view is O(events²) per user in the worst case; a single pass per user with state per step is linear.',
                     'Shuffle by user and sort within partitions (a window function or `groupBy` + sorted `collect_list`), then apply the per-user logic; some engines have funnel functions built in.',
                     'Bots with millions of events per user skew one task; time zones and duplicate events inflate steps.',
                     'Strict ordering and windows change the numbers a lot: state the definition next to every funnel chart.'),
            scenario('SC-29', 'p50, p95 and p99 latency over billions of requests', 'An SLO report needs latency percentiles per service per day.',
                     'Billions of request latencies a day across many partitions; exact sorting is too costly.',
                     'Logarithmic histogram (a simplified DDSketch): bucket i holds values in (γ^(i−1), γ^i].', 'Each partition builds a histogram, histograms merge by adding counts, and any quantile is read with a guaranteed relative error α.',
                     '''
                     import math, random
                     from collections import Counter

                     class LogHistogram:
                         def __init__(self, alpha=0.01):
                             self.gamma, self.counts, self.n = (1 + alpha) / (1 - alpha), Counter(), 0
                         def add(self, x):
                             self.counts[math.ceil(math.log(x, self.gamma))] += 1
                             self.n += 1
                         def merge(self, other):
                             self.counts.update(other.counts)
                             self.n += other.n
                             return self
                         def quantile(self, q):
                             k, seen = int(q * (self.n - 1)), 0
                             for i in sorted(self.counts):
                                 seen += self.counts[i]
                                 if seen > k:
                                     return 2 * self.gamma ** i / (self.gamma + 1)

                     rng = random.Random(8)
                     latencies = [rng.lognormvariate(3, 0.8) for _ in range(200_000)]          # milliseconds
                     parts = [LogHistogram() for _ in range(4)]
                     for i, x in enumerate(latencies):
                         parts[i % 4].add(x)
                     merged = parts[0].merge(parts[1]).merge(parts[2]).merge(parts[3])
                     exact = sorted(latencies)
                     for q in (0.5, 0.95, 0.99):
                         est, true = merged.quantile(q), exact[int(q * (len(exact) - 1))]
                         print(f"p{round(q * 100)}: estimate {est:7.2f} ms, exact {true:7.2f} ms, error {abs(est - true) / true:.2%}")
                         assert abs(est - true) / true <= 0.01 + 1e-9
                     print(f"{merged.n:,} values held in {len(merged.counts)} buckets")
                     ''',
                     'Positive values only (latencies are); zero or negative values need separate buckets.',
                     'Build the sketch per partition and merge, which engines do inside approximate percentile functions. Store daily sketches, not daily percentiles, so weekly percentiles can be computed by merging (percentiles themselves cannot be averaged).',
                     'Averaging per-partition p99s gives a wrong answer; too few samples at the tail make p99.9 meaningless whatever the method.',
                     'Smaller α means more buckets; Spark\'s `percentile_approx` uses a different sketch with a rank-error accuracy parameter instead of a relative-value error.',
                     spark=('SQL', '''
                     SELECT service, DATE(ts) AS day,
                            percentile_approx(latency_ms, array(0.5, 0.95, 0.99), 10000) AS p50_p95_p99
                     FROM requests
                     GROUP BY service, DATE(ts);''', NR)),
            scenario('SC-30', 'Join two streams within a time window', 'Attribute ad clicks to the impression that preceded them within 30 minutes.',
                     'Millions of impressions and clicks per hour; a click can only match an impression up to 30 minutes earlier.',
                     'Per-key queues of buffered impressions, evicted by time.', 'Buffer impressions by key; on a click, match the latest buffered impression for that key; evict impressions older than the window so state stays bounded.',
                     '''
                     from collections import defaultdict, deque

                     WINDOW = 1800

                     def join(events):
                         pending, matched, peak = defaultdict(deque), [], 0
                         for t, kind, key in sorted(events):
                             for k in list(pending):                       # engines use timers instead of a full scan
                                 q = pending[k]
                                 while q and q[0] < t - WINDOW:
                                     q.popleft()
                                 if not q:
                                     del pending[k]
                             if kind == "impression":
                                 pending[key].append(t)
                             elif key in pending:
                                 matched.append((key, pending[key][-1], t))
                             peak = max(peak, sum(len(q) for q in pending.values()))
                         return matched, peak

                     events = [(0, "impression", "u1-ad1"), (100, "impression", "u2-ad1"), (500, "click", "u1-ad1"),
                               (1000, "impression", "u1-ad2"), (2000, "click", "u2-ad1"),    # 1,900 s later: too late
                               (2500, "click", "u1-ad2"), (2600, "click", "u3-ad9")]
                     matched, peak = join(events)
                     print("matched (key, impression time, click time):", matched, "| peak buffered impressions:", peak)
                     assert matched == [("u1-ad1", 0, 500), ("u1-ad2", 1000, 2500)] and peak == 3
                     ''',
                     'Assumes events arrive in time order; real streams are out of order, which is what watermarks handle.',
                     'A stream-stream join keyed by the join key, with watermarks on both sides and a time-range condition, so the engine knows when buffered rows can be dropped. Without the time bound the state grows forever.',
                     'Late impressions arriving after their clicks; a watermark set too tight drops real matches, too loose keeps too much state.',
                     'A wider window attributes more clicks but holds more state; last-touch attribution (latest impression) is a business rule, not a technical one.',
                     spark=('PySpark', '''
                     from pyspark.sql import functions as F
                     i = impressions.withWatermark("imp_time", "1 hour").alias("i")
                     c = clicks.withWatermark("click_time", "1 hour").alias("c")
                     joined = i.join(c, F.expr("""
                         c.ad_key = i.ad_key AND c.click_time >= i.imp_time
                         AND c.click_time <= i.imp_time + interval 30 minutes"""))''', NR)),
        ),
    ]
