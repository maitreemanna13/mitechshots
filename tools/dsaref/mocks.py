"""Mock interviews 2-10 for the FAANG Coding track. Original problems; code runs at build time."""
from dsaref.kit import chapter, followups, h3, p, py, refs, table, ul


def mock(n, minutes, title, level, prompt, timeline, code, checks, follows, ref=None):
    blocks = [p(f'**Interviewer:** "{prompt}"'), table(('Minute', 'What a strong candidate does'), *timeline), py(code),
              h3('What the interviewer is checking'), ul(*checks), followups(*follows)]
    if ref:
        blocks.append(refs(ref))
    return chapter(f'mock-{n}', f'Mock Interview {n} ({minutes} minutes): {title}', level, *blocks)


def chapters():
    return [
        mock(2, 45, 'Merge Maintenance Windows', 'Intermediate',
             'Each maintenance window is `(start_minute, end_minute)`. Return the merged windows and the total downtime. Then: how much of that downtime fell inside business hours?',
             [('0-5', 'Clarifies: are ends exclusive? Do touching windows (ends at 230, next starts at 230) merge? Unsorted input? Answer: half-open, touching windows merge, unsorted.'),
              ('5-10', 'Sort by start, then one pass merging into the last output window: O(n log n). Notes that summing raw durations double counts overlaps.'),
              ('10-25', 'Codes the merge and tests empty input, nested windows and touching windows.'),
              ('25-35', 'Part 2: intersect two sorted, non-overlapping lists with two pointers, advancing whichever window ends first: O(n + m).'),
              ('35-45', 'Follow-ups on scale and per-server windows.')],
             '''
             def merge(windows):
                 out = []
                 for start, end in sorted(windows):
                     if out and start <= out[-1][1]:
                         out[-1][1] = max(out[-1][1], end)
                     else:
                         out.append([start, end])
                 return [tuple(w) for w in out]

             def overlap(a, b):
                 """Total overlap of two sorted lists of non-overlapping windows."""
                 i = j = total = 0
                 while i < len(a) and j < len(b):
                     total += max(0, min(a[i][1], b[j][1]) - max(a[i][0], b[j][0]))
                     if a[i][1] < b[j][1]:
                         i += 1
                     else:
                         j += 1
                 return total

             windows = [(60, 120), (100, 150), (200, 230), (230, 240), (10, 20), (65, 70)]
             merged = merge(windows)
             downtime = sum(e - s for s, e in merged)
             business = [(0, 100), (200, 300)]
             print("merged:", merged, "| downtime:", downtime, "| in business hours:", overlap(merged, business))
             assert merged == [(10, 20), (60, 150), (200, 240)] and downtime == 140 and overlap(merged, business) == 90
             assert merge([]) == [] and overlap([], business) == 0
             ''',
             ['Spots that overlapping windows make a naive sum wrong.', 'States the interval convention before coding (half-open, touching merges).',
              'Reuses the sorted, merged output for part 2 instead of comparing every pair (O(n·m)).'],
             [('"There are 10,000 servers, each with its own windows."', 'Group by server and merge each group; in SQL, the gaps-and-islands pattern with `LAG` and a running sum (see SC-17).'),
              ('"Windows arrive as a stream."', 'Keep the merged windows in a sorted structure keyed by start; a new window merges with at most its neighbours plus any it covers.')]),

        mock(3, 45, 'Longest Run of Distinct Pages', 'Intermediate',
             'Given the ordered pages a user visited in one session, return the longest contiguous stretch with no page repeated.',
             [('0-5', 'Clarifies: contiguous, not a subsequence; return the pages, not just the length; ties: the first longest.'),
              ('5-10', 'Brute force: every start, extend until a repeat: O(n²). Better: sliding window with the last index of each page.'),
              ('10-25', 'Codes the window, jumping the start past the previous occurrence only if it is inside the window.'),
              ('25-35', 'Dry-runs a case where the repeated page is before the window start (it must not move the start back).'),
              ('35-45', 'Follow-ups.')],
             '''
             def longest_distinct(pages):
                 last, start, best = {}, 0, (0, 0)
                 for i, page in enumerate(pages):
                     if last.get(page, -1) >= start:
                         start = last[page] + 1
                     last[page] = i
                     if i + 1 - start > best[1] - best[0]:
                         best = (start, i + 1)
                 return pages[best[0]:best[1]]

             visit = ["home", "search", "item", "search", "cart", "pay", "home"]
             print(longest_distinct(visit))
             assert longest_distinct(visit) == ["item", "search", "cart", "pay", "home"]   # old "home" is outside the window
             assert longest_distinct([]) == [] and longest_distinct(["a", "a"]) == ["a"]
             ''',
             ['Uses `last[page] >= start`, not just "page seen before"; the final "home" is the trap.', 'O(n) time and O(distinct pages) space, stated without prompting.',
              'Returns a slice, so the window bounds are tracked, not only the length.'],
             [('"At most k distinct pages instead of none repeated?"', 'Same window with a Counter of pages in the window; shrink from the left while more than k keys have a non-zero count.'),
              ('"Billions of sessions in a table?"', 'The per-session logic is independent: group by session, sort by time and apply it per group (a grouped map in Spark). No global state is needed.')]),

        mock(4, 60, 'Run Pipeline Tasks in Parallel Waves', 'Advanced',
             'Tasks have prerequisites. Part 1: return a valid run order, or report a cycle. Part 2: group the tasks into waves that can run in parallel, where every task runs in the earliest possible wave.',
             [('0-8', 'Clarifies: tasks mentioned only as prerequisites still count; duplicate prerequisites; what to report on a cycle.'),
              ('8-15', 'Chooses Kahn\'s algorithm (in-degree counts and a queue): O(V + E). It also detects cycles: tasks never reaching in-degree 0.'),
              ('15-30', 'Part 1 coded and tested, including a self-dependency.'),
              ('30-45', 'Part 2: processes the ready set one wave at a time; sorts each wave for deterministic output.'),
              ('45-60', 'Discusses scheduling limits and incremental reruns.')],
             '''
             def waves(deps):
                 tasks = set(deps) | {p for ps in deps.values() for p in ps}
                 indegree, children = {t: 0 for t in tasks}, {t: [] for t in tasks}
                 for task, prereqs in deps.items():
                     for p in prereqs:
                         indegree[task] += 1
                         children[p].append(task)
                 out, wave = [], sorted(t for t in tasks if indegree[t] == 0)
                 while wave:
                     out.append(wave)
                     ready = []
                     for t in wave:
                         for c in children[t]:
                             indegree[c] -= 1
                             if indegree[c] == 0:
                                 ready.append(c)
                     wave = sorted(ready)
                 blocked = sorted(t for t in tasks if indegree[t] > 0)
                 if blocked:
                     raise ValueError(f"cannot run (cycle, or depends on one): {blocked}")
                 return out

             deps = {"load": ["clean"], "clean": ["extract_a", "extract_b"], "report": ["load"], "audit": ["extract_b"]}
             plan = waves(deps)
             print("waves:", plan)
             print("one valid order:", [t for w in plan for t in w])
             assert plan == [["extract_a", "extract_b"], ["audit", "clean"], ["load"], ["report"]]
             for bad in ({"a": ["b"], "b": ["a"], "c": ["a"]}, {"a": ["a"]}):
                 try:
                     waves(bad)
                 except ValueError as e:
                     print(e)
             ''',
             ['Includes tasks that only appear as prerequisites.', 'Reports every blocked task, not just "cycle", so the user can find it.',
              'Sees that waves are the BFS levels of Kahn\'s algorithm: no second algorithm is needed.'],
             [('"Only 4 tasks can run at once."', 'Waves no longer fit; use a ready queue and give free slots to the task with the longest remaining path (critical path priority, see SC-19 and SC-22).'),
              ('"Only `clean` changed. What must rerun?"', 'Everything downstream of `clean`: a BFS on the children graph (SC-21), then run that subset in wave order.')],
             ('Python docs: graphlib.TopologicalSorter', 'https://docs.python.org/3/library/graphlib.html')),

        mock(5, 45, 'Configuration Values as of a Time', 'Intermediate',
             'Design a store with `set(key, value, timestamp)` and `get(key, timestamp)`, which returns the value that was current at that time, or None.',
             [('0-5', 'Clarifies: are timestamps increasing per key? (Usually, but not always.) Same timestamp twice? (Later write wins.)'),
              ('5-12', 'Per key, parallel sorted lists of times and values; `get` is a binary search for the last time ≤ t: O(log n).'),
              ('12-30', 'Codes with `bisect_right`, handling out-of-order writes with an insert.'),
              ('30-45', 'Tests before the first write, exact matches and an unknown key; discusses memory and retention.')],
             '''
             import bisect

             class AsOfStore:
                 def __init__(self):
                     self.times, self.values = {}, {}

                 def set(self, key, value, ts):
                     times, values = self.times.setdefault(key, []), self.values.setdefault(key, [])
                     i = bisect.bisect_right(times, ts)            # append in the common case, insert otherwise
                     times.insert(i, ts)
                     values.insert(i, value)

                 def get(self, key, ts):
                     i = bisect.bisect_right(self.times.get(key, []), ts) - 1
                     return self.values[key][i] if i >= 0 else None

             s = AsOfStore()
             s.set("fx_rate", 1.00, 10)
             s.set("fx_rate", 1.20, 20)
             s.set("fx_rate", 1.10, 15)                          # late write
             s.set("fx_rate", 1.25, 20)                          # same time: later write wins
             answers = [s.get("fx_rate", t) for t in (5, 10, 14, 15, 20, 99)]
             print(answers, s.get("unknown", 10))
             assert answers == [None, 1.00, 1.00, 1.10, 1.25, 1.25] and s.get("unknown", 10) is None
             ''',
             ['Uses binary search, not a scan, for `get`.', 'Decides how equal timestamps behave and shows it in a test.',
              'Mentions that `list.insert` is O(n), fine when out-of-order writes are rare.'],
             [('"Millions of keys, years of history."', 'Store it as a table keyed by (key, valid_from) and answer `get` as an as-of join (SC-04); compact old versions by retention policy.'),
              ('"Writes and reads happen concurrently."', 'Use a lock per key, or an append-only log with readers using a snapshot; the as-of semantics make snapshot reads natural.')]),

        mock(6, 60, 'Cache with Least-Recently-Used Eviction and Expiry', 'Advanced',
             'Part 1: a cache with a fixed capacity that evicts the least recently used entry, with O(1) get and put. Part 2: entries also expire a fixed time after they were written.',
             [('0-8', 'Clarifies: does `get` refresh recency? (Yes.) Does `put` on an existing key refresh it? (Yes.) Is time passed in? (Yes, for testing.)'),
              ('8-15', 'Hash map plus a doubly linked list, or Python\'s `OrderedDict` (which is that structure) with `move_to_end` and `popitem(last=False)`.'),
              ('15-30', 'Part 1 coded and tested.'),
              ('30-45', 'Part 2: store the expiry with the value; expired entries are removed lazily on access.'),
              ('45-60', 'Discusses the weakness of lazy expiry and how to fix it.')],
             '''
             from collections import OrderedDict

             class Cache:
                 def __init__(self, capacity, ttl):
                     self.capacity, self.ttl, self.data = capacity, ttl, OrderedDict()

                 def get(self, key, now):
                     item = self.data.get(key)
                     if item is None:
                         return None
                     value, expires = item
                     if now >= expires:
                         del self.data[key]
                         return None
                     self.data.move_to_end(key)                       # most recently used
                     return value

                 def put(self, key, value, now):
                     self.data[key] = (value, now + self.ttl)
                     self.data.move_to_end(key)
                     while len(self.data) > self.capacity:
                         self.data.popitem(last=False)                # least recently used

             c = Cache(capacity=2, ttl=10)
             c.put("a", "A", now=0)
             c.put("b", "B", now=1)
             steps = [c.get("a", now=2)]                              # a is now the most recent
             c.put("c", "C", now=3)                                   # evicts b
             steps += [c.get("b", now=4), c.get("a", now=11), c.get("c", now=12)]
             print(steps)
             assert steps == ["A", None, None, "C"]                   # a expired at 10
             ''',
             ['Knows why both a map and an ordered list are needed (lookup and recency).', 'Uses `>=` for expiry and tests the boundary.',
              'Points out that expired but untouched entries still use capacity.'],
             [('"Expired entries crowd out live ones."', 'Add active expiry: a min-heap of (expires, key) cleaned on every put, skipping stale heap entries whose expiry no longer matches.'),
              ('"Several processes share the cache."', 'Use a shared cache service with built-in TTL and eviction policies; in process, guard the structure with a lock.')],
             ('Python docs: collections.OrderedDict', 'https://docs.python.org/3/library/collections.html#collections.OrderedDict')),

        mock(7, 45, 'Running Median of Request Latencies', 'Advanced',
             'Latencies arrive one at a time. After each one, report the median of everything seen so far.',
             [('0-5', 'Clarifies: even count means the mean of the two middle values; values fit in memory for now.'),
              ('5-12', 'Sorting after every insert is O(n log n) each. Two heaps: a max-heap for the lower half and a min-heap for the upper half, kept balanced: O(log n) per insert, O(1) median.'),
              ('12-30', 'Codes it with negated values for the max-heap.'),
              ('30-45', 'Tests against `statistics.median` on random data at every step.')],
             '''
             import heapq, random, statistics

             class RunningMedian:
                 def __init__(self):
                     self.low, self.high = [], []                     # low is a max-heap via negation

                 def add(self, x):
                     heapq.heappush(self.low, -x)
                     heapq.heappush(self.high, -heapq.heappop(self.low))     # largest of low moves up
                     if len(self.high) > len(self.low):
                         heapq.heappush(self.low, -heapq.heappop(self.high))

                 def median(self):
                     if len(self.low) > len(self.high):
                         return -self.low[0]
                     return (-self.low[0] + self.high[0]) / 2

             rm, seen, rng = RunningMedian(), [], random.Random(6)
             for _ in range(2_000):
                 x = rng.randrange(1, 500)
                 rm.add(x)
                 seen.append(x)
                 assert rm.median() == statistics.median(seen)
             demo = RunningMedian()
             print([(demo.add(x), demo.median())[1] for x in (40, 10, 30, 20, 1000)])
             ''',
             ['Explains the invariant: every value in low ≤ every value in high, and low has the same size or one more.', 'Tests against a trusted implementation rather than one hand example.',
              'Notes the median ignores the 1000 ms outlier, which is why it is reported alongside p95/p99.'],
             [('"Only the last 10,000 requests matter."', 'Sliding-window median: lazy deletion from the heaps with a counter of removed values, or a sorted list with bisect (O(window) insert, but simple).'),
              ('"Billions of requests across servers."', 'Exact medians do not merge; use mergeable quantile sketches per server (SC-29).')]),

        mock(8, 60, 'Regions of Failed Sensors', 'Advanced',
             'A grid marks failed sensors with "#". Part 1: return the size of every connected failed region (up, down, left, right), largest first. Part 2: sensors fail one at a time; report the number of regions after each failure.',
             [('0-8', 'Clarifies: 4-neighbour connectivity; the grid can be empty; a sensor can be reported failed twice.'),
              ('8-25', 'Part 1: BFS from each unvisited failed cell, marking cells when queued: O(rows × cols).'),
              ('25-35', 'Notes that rerunning BFS after every failure in part 2 is O(k × rows × cols).'),
              ('35-55', 'Part 2: union-find; each new failure adds one region and merges with failed neighbours: nearly O(1) per failure.'),
              ('55-60', 'Edge cases: duplicate failures, failures on the border.')],
             '''
             from collections import deque

             def regions(grid):
                 rows, cols = len(grid), len(grid[0]) if grid else 0
                 seen, sizes = set(), []
                 for r in range(rows):
                     for c in range(cols):
                         if grid[r][c] != "#" or (r, c) in seen:
                             continue
                         seen.add((r, c))
                         queue, size = deque([(r, c)]), 0
                         while queue:
                             y, x = queue.popleft()
                             size += 1
                             for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                                 if 0 <= ny < rows and 0 <= nx < cols and grid[ny][nx] == "#" and (ny, nx) not in seen:
                                     seen.add((ny, nx))
                                     queue.append((ny, nx))
                         sizes.append(size)
                 return sorted(sizes, reverse=True)

             def regions_over_time(failures):
                 parent, count, out = {}, 0, []
                 def find(x):
                     while parent[x] != x:
                         parent[x] = parent[parent[x]]
                         x = parent[x]
                     return x
                 for cell in failures:
                     if cell not in parent:
                         parent[cell], count = cell, count + 1
                         y, x = cell
                         for nb in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                             if nb in parent and find(nb) != find(cell):
                                 parent[find(cell)] = find(nb)
                                 count -= 1
                     out.append(count)
                 return out

             grid = ["##..#",
                     "#...#",
                     "..#..",
                     "....#"]
             print("region sizes:", regions(grid))
             timeline = regions_over_time([(0, 0), (0, 2), (0, 1), (2, 2), (1, 2), (0, 1)])
             print("regions after each failure:", timeline)
             assert regions(grid) == [3, 2, 1, 1] and regions([]) == []
             assert timeline == [1, 2, 1, 2, 1, 1]
             ''',
             ['Marks cells as seen when queued, not when popped (avoids queueing a cell twice).', 'Recognises part 2 as dynamic connectivity and switches structure instead of repeating part 1.',
              'Handles a duplicate failure without changing the count.'],
             [('"Sensors can also recover."', 'Union-find cannot split sets; with deletions, recompute affected regions with BFS, or process offline in reverse (recoveries become failures).'),
              ('"The grid is 100,000 × 100,000."', 'Tile it, label regions within each tile, then union labels across tile borders: the same two-phase idea as distributed connected components.')]),

        mock(9, 45, 'Top Server Errors per Hour from Raw Logs', 'Intermediate',
             'Given raw log lines, return for each hour the two most frequent (service, 5xx status) pairs, and count the lines that could not be parsed.',
             [('0-5', 'Asks for the exact line format and what to do with bad lines (count them, never crash).'),
              ('5-10', 'Plan: one regex, a Counter per hour, Top-K per hour with deterministic tie-breaking.'),
              ('10-30', 'Codes and tests with a malformed line and a non-error status.'),
              ('30-45', 'Discusses time zones, volume and alerting.')],
             '''
             import heapq, re
             from collections import Counter, defaultdict

             LINE = re.compile(r"^(\\d{4}-\\d{2}-\\d{2})T(\\d{2}):\\d{2}:\\d{2}Z (\\S+) status=(\\d{3})$")

             def top_errors(lines, k=2):
                 per_hour, bad = defaultdict(Counter), 0
                 for line in lines:
                     m = LINE.match(line.strip())
                     if not m:
                         bad += 1
                         continue
                     day, hour, service, status = m.groups()
                     if status.startswith("5"):
                         per_hour[f"{day} {hour}:00"][(service, status)] += 1
                 top = {h: heapq.nsmallest(k, c.items(), key=lambda kv: (-kv[1], kv[0])) for h, c in sorted(per_hour.items())}
                 return top, bad

             logs = ["2026-12-26T10:01:00Z api status=500", "2026-12-26T10:02:00Z api status=500",
                     "2026-12-26T10:03:00Z db status=503", "2026-12-26T10:04:00Z api status=200",
                     "2026-12-26T11:00:00Z db status=503", "garbage line",
                     "2026-12-26T11:30:00Z api status=502", "2026-12-26T11:31:00Z db status=503"]
             top, bad = top_errors(logs)
             for hour, pairs in top.items():
                 print(hour, pairs)
             print("unparsed lines:", bad)
             assert top["2026-12-26 11:00"] == [(("db", "503"), 2), (("api", "502"), 1)] and bad == 1
             ''',
             ['Counts and reports bad lines instead of failing or silently skipping them.', 'Breaks ties deterministically.',
              'Keeps hour buckets as strings from the timestamp, so no time zone conversion sneaks in.'],
             [('"500 GB of logs a day."', 'Parse once into a table (date, hour, service, status) and aggregate with `GROUP BY` plus a window `ROW_NUMBER()` per hour for the Top-K.'),
              ('"Alert when an hour has twice the usual errors."', 'Compare each hour with a baseline (same hour last week, or a rolling median), not a fixed threshold.')]),

        mock(10, 60, 'Cheapest Way to Merge Many Files', 'Expert',
             'Merging files costs the total size of the files merged. Part 1: merge all files into one, two at a time, at minimum total cost. Part 2: each merge may combine up to k files.',
             [('0-10', 'Works a small example by hand and notices small files should be merged first, because their size is paid again in every later merge.'),
              ('10-25', 'Part 1: repeatedly merge the two smallest with a min-heap (Huffman\'s algorithm): O(n log n).'),
              ('25-45', 'Part 2: k-way Huffman. Merging k smallest every time fails when (n − 1) is not a multiple of (k − 1); pad with zero-size files first.'),
              ('45-60', 'Checks the greedy answer against brute force on small random inputs.')],
             '''
             import heapq, random
             from functools import lru_cache
             from itertools import combinations

             def merge_cost(sizes, k=2):
                 heap = list(sizes) + [0] * ((k - 1 - (len(sizes) - 1) % (k - 1)) % (k - 1) if len(sizes) > 1 else 0)
                 heapq.heapify(heap)
                 total = 0
                 while len(heap) > 1:
                     merged = sum(heapq.heappop(heap) for _ in range(min(k, len(heap))))
                     total += merged
                     heapq.heappush(heap, merged)
                 return total

             def brute(sizes, k):
                 @lru_cache(maxsize=None)
                 def go(files):
                     if len(files) <= 1:
                         return 0
                     best = float("inf")
                     for r in range(2, min(k, len(files)) + 1):
                         for idx in combinations(range(len(files)), r):
                             merged = sum(files[i] for i in idx)
                             rest = tuple(sorted([f for i, f in enumerate(files) if i not in idx] + [merged]))
                             best = min(best, merged + go(rest))
                     return best
                 return go(tuple(sorted(sizes)))

             print("two at a time:", merge_cost([10, 20, 30, 40]), "| up to three at a time:", merge_cost([10, 20, 30, 40], k=3))
             assert merge_cost([10, 20, 30, 40]) == 190 and merge_cost([10, 20, 30, 40], k=3) == 130
             rng = random.Random(10)
             for _ in range(150):
                 sizes, k = [rng.randrange(1, 50) for _ in range(rng.randrange(1, 7))], rng.randrange(2, 5)
                 assert merge_cost(sizes, k) == brute(sizes, k), (sizes, k)
             print("greedy matched brute force on 150 random cases")
             ''',
             ['Explains why greedy works: each file\'s size is paid once per merge level it passes through, so small files should sit deepest.', 'Finds the padding fix for k-way merges, ideally by testing against brute force.',
              'Connects it to real systems: merge passes in external sorting and compaction in LSM trees.'],
             [('"Files must stay in order (only adjacent files can be merged)."', 'Greedy no longer applies; it becomes interval dynamic programming over (i, j) ranges, O(n³) (the matrix-chain style).'),
              ('"Where does this appear in data platforms?"', 'External sort merge passes (SC-02, SC-05) and LSM compaction policies, which trade write amplification against the number of files a read must check.')]),
    ]
