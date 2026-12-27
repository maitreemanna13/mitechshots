"""Track 1: Classical DSA. Foundations with tested Python, corrected edge cases and data engineering uses."""
from dsaref.kit import (chapter, complexity, diagram, followups, h3, mistakes, p, py, refs, table, tip, ul, why)

TRACK = {
    'slug': 'classical', 'short': 'Classical DSA', 'title': 'Classical', 'accent': 'DSA', 'icon': 'code', 'tone': 'peach',
    'card': 'Arrays, trees, graphs, recursion, sorting and dynamic programming.',
    'when': 'start here if you need the foundations, or to check the edge cases interviewers probe.',
    'desc': 'Classical data structures and algorithms for data engineers: complexity, hashing, searching, sorting, lists, heaps, graphs, recursion and DP, with tested Python.',
    'lead': 'The foundations, explained once and correctly: what each structure costs, the edge cases that break naive code, and where each idea appears in data systems. Every example below runs when the page is built.',
}

PY_TIME = ('Python time complexity', 'https://wiki.python.org/moin/TimeComplexity')


ORDER = ['complexity', 'arrays', 'strings', 'hashing', 'searching', 'sorting', 'lists-stacks-queues', 'heaps', 'trees', 'graphs',
         'recursion', 'dp-greedy', 'maths-bits', 'complexity-reference']


def chapters():
    from dsaref import classical_more, complexity_ref
    found = {c['id']: c for c in _core() + classical_more.chapters() + complexity_ref.chapters()}
    assert sorted(found) == sorted(ORDER), sorted(set(found) ^ set(ORDER))
    return [found[i] for i in ORDER]


def _core():
    return [
        chapter('complexity', 'Complexity Analysis That Survives Production', 'Beginner',
            p('**Big O** is an upper bound on growth, **Big Omega** a lower bound, and **Big Theta** a tight bound (both at once). '
              'Interviews say "Big O" loosely to mean the tight worst case. Always say which case you mean: best, average or worst.',
              '**Auxiliary space** is the extra memory an algorithm allocates; **total space** includes the input. Merge sort needs O(n) auxiliary space; heap sort needs O(1).'),
            table(('Growth', 'Typical cause', 'n = 1 million, roughly'),
                  ('O(1)', 'Array index, hash lookup (average)', '1 step'),
                  ('O(log n)', 'Binary search, balanced tree, heap push', '20 steps'),
                  ('O(n)', 'One pass', '1 million'),
                  ('O(n log n)', 'Comparison sort, sort-merge join', '20 million'),
                  ('O(n²)', 'All pairs', '1 trillion: not feasible'),
                  ('O(2ⁿ)', 'All subsets', 'only for n up to about 25')),
            h3('Amortized cost: why list.append is O(1)'),
            p('A dynamic array doubles (Python over-allocates by a smaller factor) when it is full. One append may copy every element, but the copies over n appends add up to less than 2n, so the **amortized** cost per append is O(1). Amortized is a guarantee over a sequence, not an average over random inputs.'),
            py('''
                def appends_with_doubling(n):
                    capacity, size, copies = 1, 0, 0
                    for _ in range(n):
                        if size == capacity:
                            copies += size          # move every element to the bigger array
                            capacity *= 2
                        size += 1
                    return copies

                for n in (10, 1_000, 1_000_000):
                    c = appends_with_doubling(n)
                    assert c < 2 * n
                    print(f"{n:>9,} appends -> {c:>9,} copies ({c / n:.2f} per append)")
            '''),
            h3('Recurrences and the master theorem'),
            p('For divide and conquer `T(n) = a·T(n/b) + f(n)`, compare f(n) with n^(log_b a):'),
            table(('Algorithm', 'Recurrence', 'Result'),
                  ('Binary search', 'T(n) = T(n/2) + O(1)', 'O(log n)'),
                  ('Merge sort', 'T(n) = 2T(n/2) + O(n)', 'O(n log n)'),
                  ('Tree traversal', 'T(n) = 2T(n/2) + O(1)', 'O(n)'),
                  ('Naive Fibonacci', 'T(n) = T(n-1) + T(n-2) + O(1)', 'O(φⁿ), about O(1.618ⁿ): not a master theorem case')),
            p('With f(n) = Θ(n^k) and c = log_b a: **case 1**, k < c, the leaves dominate and T(n) = Θ(n^c); **case 2**, k = c, every level costs the same and T(n) = Θ(n^k log n); **case 3**, k > c, the root dominates and T(n) = Θ(n^k) (the general theorem also needs a regularity condition on f, which polynomials meet). '
              'The code applies the rule, then checks it by evaluating each recurrence exactly: if the ratio T(n) / bound settles to a constant as n grows, the bound is tight.'),
            py('''
                import math
                from functools import lru_cache

                def master(a, b, k):
                    """Bound for T(n) = a·T(n/b) + Θ(n^k), basic form of the master theorem."""
                    c = math.log(a, b)                                  # critical exponent: log_b(a)
                    def power(e):
                        return "1" if abs(e) < 1e-9 else "n" if abs(e - 1) < 1e-9 else f"n^{e:.3g}"
                    if abs(k - c) < 1e-9:
                        return ("case 2", (power(k) + " log n").replace("1 log n", "log n"), lambda n: n ** k * math.log2(n))
                    if k < c:
                        return ("case 1", power(c), lambda n: n ** c)
                    return ("case 3", power(k), lambda n: n ** k)

                def expand(a, b, k, n):
                    """Evaluate the recurrence exactly for n a power of b, with T(1) = 1."""
                    @lru_cache(None)
                    def T(m):
                        return 1 if m <= 1 else a * T(m // b) + m ** k
                    return T(n)

                print(f"{'recurrence':<22} {'case':<7} {'bound':<12} T(n)/bound at n = 2^10, 2^15, 2^20")
                for name, a, b, k in (("binary search", 1, 2, 0), ("tree traversal", 2, 2, 0), ("merge sort", 2, 2, 1),
                                      ("Karatsuba", 3, 2, 1), ("Strassen", 7, 2, 2), ("2T(n/2) + n²", 2, 2, 2)):
                    case, bound, g = master(a, b, k)
                    ratios = [expand(a, b, k, 2 ** j) / g(2 ** j) for j in (10, 15, 20)]
                    assert abs(ratios[2] / ratios[1] - 1) < 0.05, (name, ratios)     # settles to a constant: the bound is tight
                    print(f"{name:<22} {case:<7} {bound:<12} " + ", ".join(f"{r:.3f}" for r in ratios))
            '''),
            p('Recurrences that shrink by subtraction, such as T(n) = T(n − 1) + n (selection sort, O(n²)), or that split unevenly, such as quicksort with a bad pivot, are outside the basic theorem: expand them or draw the recursion tree. The Akra-Bazzi method covers uneven splits.'),
            h3('Why the better Big O can lose in production'),
            p('Big O counts operations on one machine with uniform memory. Real cost also comes from **cache locality** (scanning an array is far faster than chasing pointers), **disk I/O** (the external-memory model counts block transfers: sorting N items with memory M in blocks of B costs about (N/B)·log_(M/B)(N/B) transfers), **serialization**, **network transfer** in a shuffle and **memory pressure** that causes spills. A hash join is O(n + m) but spills to disk if the build side does not fit in memory; a sort-merge join is O(n log n) yet streams sorted runs predictably.'),
            table(('Input size', 'Usually fine', 'Think again'),
                  ('Up to 10⁴', 'O(n²)', 'O(2ⁿ) beyond n = 25'),
                  ('Up to 10⁶', 'O(n log n)', 'O(n²)'),
                  ('Up to 10⁸ in memory', 'O(n), streaming', 'O(n log n) with large constants'),
                  ('Larger than RAM', 'External sort, streaming, partitioning', 'Anything that loads it all')),
            mistakes('Quoting O(1) for a hash lookup without saying "average".', 'Forgetting the output size: a join that returns n·m rows cannot be O(n + m).',
                     'Ignoring space: an O(n) dictionary of 2 billion keys does not fit on one executor.'),
            followups(('Is O(n) always faster than O(n log n)?', 'No. Constants, cache behaviour and I/O matter; for small n or sequential access an O(n log n) algorithm can win.'),
                      ('What is the difference between amortized and average case?', 'Amortized bounds the total cost of any sequence of operations; average case assumes a distribution of inputs.')),
            refs(PY_TIME, ('MIT 6.006 Introduction to Algorithms', 'https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/'))),

        chapter('hashing', 'Hash Tables, Collisions and Their Real Costs', 'Intermediate',
            p('A hash table maps a key through a **hash function** to a bucket. Two keys in the same bucket **collide**. **Separate chaining** keeps a list per bucket; **open addressing** (used by CPython dicts) probes other slots. The **load factor** (items ÷ slots) is kept low by **rehashing** into a larger table, which is O(n) once but amortized O(1) per insert.'),
            py('''
                class ChainedMap:
                    """Separate chaining with resize at load factor 0.75."""
                    def __init__(self, slots=8):
                        self.buckets = [[] for _ in range(slots)]
                        self.count = 0
                        self.resizes = 0

                    def _bucket(self, key):
                        return self.buckets[hash(key) % len(self.buckets)]

                    def put(self, key, value):
                        b = self._bucket(key)
                        for i, (k, _) in enumerate(b):
                            if k == key:
                                b[i] = (key, value)
                                return
                        b.append((key, value))
                        self.count += 1
                        if self.count / len(self.buckets) > 0.75:
                            old = [kv for b in self.buckets for kv in b]
                            self.buckets = [[] for _ in range(2 * len(self.buckets))]
                            self.resizes += 1
                            for k, v in old:
                                self._bucket(k).append((k, v))

                    def get(self, key, default=None):
                        return next((v for k, v in self._bucket(key) if k == key), default)

                m = ChainedMap()
                for i in range(1000):
                    m.put(f"cust-{i}", i)
                m.put("cust-7", -7)                       # update, not a new key
                assert m.get("cust-7") == -7 and m.get("nobody") is None and m.count == 1000
                longest = max(len(b) for b in m.buckets)
                print(f"{m.count} keys, {len(m.buckets)} buckets, {m.resizes} resizes, longest chain {longest}")

                class BadKey:                             # every key hashes to the same bucket
                    def __init__(self, v): self.v = v
                    def __hash__(self): return 42
                    def __eq__(self, o): return self.v == o.v
                bad = ChainedMap()
                for i in range(200):
                    bad.put(BadKey(i), i)
                print("all-colliding keys: longest chain", max(len(b) for b in bad.buckets), "-> lookups are O(n)")
            '''),
            table(('Operation', 'Average', 'Worst case'),
                  ('Lookup, insert, delete', 'O(1)', 'O(n) when keys collide'),
                  ('Resize', 'O(n) once, amortized O(1) per insert', 'O(n)'),
                  ('Iterate', 'O(n + slots)', 'O(n + slots)')),
            why('In a cluster, the same idea becomes **hash partitioning**: `partition = hash(key) mod P`. Skewed keys are the distributed version of a long chain: one partition, one executor or one Kafka partition gets far more work than the rest.'),
            ul('**Composite keys**: hash a tuple `(customer_id, day)`, not a concatenated string that can collide (`"1" + "23"` equals `"12" + "3"`).',
               '**Deduplication**: a set of seen keys is O(n) memory; for unbounded streams bound it with a time window or a Bloom filter (see the Distributed track).',
               '**Python details**: string hashes are randomised per process (PYTHONHASHSEED), so never use `hash()` to choose a partition that must be stable across runs; use a fixed hash such as `zlib.crc32` or a cryptographic digest.'),
            py('''
                import zlib
                from collections import Counter

                def stable_partition(key: str, partitions: int) -> int:
                    return zlib.crc32(key.encode()) % partitions          # same answer in every process

                events = [("c1", "2026-01-01"), ("c1", "2026-01-01"), ("c2", "2026-01-01"), ("c1", "2026-01-02")]
                unique = list(dict.fromkeys(events))                       # keeps first-seen order
                assert unique == [("c1", "2026-01-01"), ("c2", "2026-01-01"), ("c1", "2026-01-02")]
                assert stable_partition("c1", 8) == stable_partition("c1", 8)
                print("deduplicated:", unique)
                print("partition sizes for 10,000 keys:", sorted(Counter(stable_partition(f"k{i}", 4) for i in range(10_000)).values()))
            '''),
            mistakes('Using a mutable object (a list) as a key: it is unhashable in Python, and mutating a key breaks any hash table.',
                     'Using built-in `hash()` of strings for partitioning across processes.', 'Assuming O(1) under adversarial or highly skewed keys.'),
            followups(('Why does CPython use open addressing?', 'Compact memory and good cache locality: entries live in one array, and probing touches nearby memory.'),
                      ('How do you deduplicate when the set of keys does not fit in memory?', 'Partition by hash of the key to disk or across machines so each partition fits, then deduplicate each partition; or accept a small error with a Bloom filter.')),
            refs(PY_TIME, ('Python docs: object.__hash__', 'https://docs.python.org/3/reference/datamodel.html#object.__hash__'))),

        chapter('searching', 'Binary Search, Bounds and Point-in-Time Lookups', 'Intermediate',
            p('Binary search needs data sorted by the search key. Learn one template, the **lower bound** (first index with `a[i] >= x`), and derive the rest: upper bound is the first `a[i] > x`; the last occurrence is `upper - 1`; "binary search on the answer" applies the template to a monotone yes/no function.'),
            py('''
                import bisect

                def lower_bound(a, x):
                    lo, hi = 0, len(a)                  # answer is in [lo, hi]; hi = len(a) means "not found"
                    while lo < hi:
                        mid = (lo + hi) // 2
                        if a[mid] < x:
                            lo = mid + 1
                        else:
                            hi = mid
                    return lo

                def first_last(a, x):
                    i, j = bisect.bisect_left(a, x), bisect.bisect_right(a, x)
                    return (i, j - 1) if i < j else (-1, -1)

                def search_rotated(a, x):
                    lo, hi = 0, len(a) - 1
                    while lo <= hi:
                        mid = (lo + hi) // 2
                        if a[mid] == x:
                            return mid
                        if a[lo] <= a[mid]:             # left half sorted
                            if a[lo] <= x < a[mid]:
                                hi = mid - 1
                            else:
                                lo = mid + 1
                        else:                           # right half sorted
                            if a[mid] < x <= a[hi]:
                                lo = mid + 1
                            else:
                                hi = mid - 1
                    return -1

                a = [1, 3, 3, 3, 8]
                for x in (0, 3, 4, 9):
                    assert lower_bound(a, x) == bisect.bisect_left(a, x)
                assert first_last(a, 3) == (1, 3) and first_last(a, 5) == (-1, -1) and first_last([], 1) == (-1, -1)
                assert search_rotated([6, 7, 9, 1, 2, 4], 2) == 4 and search_rotated([6, 7, 9, 1, 2, 4], 5) == -1
                assert search_rotated([], 1) == -1 and search_rotated([5], 5) == 0
                print("lower bounds:", [lower_bound(a, x) for x in (0, 3, 4, 9)], "| first/last of 3:", first_last(a, 3))
            '''),
            h3('SCD Type 2: which version was valid on a date?'),
            p('Each dimension version has `valid_from` (inclusive) and `valid_to` (exclusive, or open). For a sorted list of `valid_from`, `bisect_right(valid_from, d) - 1` is the last version that started on or before d. Three cases must be handled explicitly: a date **before the first version** (the index is -1, and Python would silently return the last element), a date inside a **gap** after a version closed, and the **current** open version.'),
            py('''
                import bisect
                from datetime import date

                versions = [  # (valid_from inclusive, valid_to exclusive or None, attributes)
                    (date(2026, 1, 1), date(2026, 2, 15), {"tier": "silver"}),
                    (date(2026, 2, 15), date(2026, 3, 1), {"tier": "gold"}),
                    (date(2026, 3, 10), None, {"tier": "platinum"}),     # gap from 1 to 9 March
                ]
                starts = [v[0] for v in versions]

                def version_at(day):
                    i = bisect.bisect_right(starts, day) - 1
                    if i < 0:
                        return None                         # before the first version: never versions[-1]
                    start, end, attrs = versions[i]
                    if end is not None and day >= end:
                        return None                         # inside a gap: no valid row
                    return attrs["tier"]

                checks = {date(2025, 12, 31): None, date(2026, 1, 1): "silver", date(2026, 2, 15): "gold",
                          date(2026, 3, 5): None, date(2026, 3, 10): "platinum", date(2030, 1, 1): "platinum"}
                for d, want in checks.items():
                    assert version_at(d) == want, (d, version_at(d), want)
                    print(d, "->", version_at(d))
            '''),
            complexity('O(log n) per lookup after an O(n log n) sort', 'O(1) extra',
                       'Versions of one key are sorted by valid_from and do not overlap. Overlaps are a data quality bug: detect them first (Distributed track, reconciliation).'),
            tip('In SQL engines the same lookup is a range join or an "as-of" join; for many lookups, sort both sides by key and time and merge them in one pass instead of searching per row.'),
            mistakes('`hi = len(a) - 1` with `while lo < hi`: the not-found position len(a) is never returned.', 'Mixing inclusive and exclusive ends of validity ranges.',
                     'Returning `prices[-1]` for a date before the first version.'),
            refs(('Python docs: bisect', 'https://docs.python.org/3/library/bisect.html'))),

        chapter('sorting', 'Sorting: Stability, Memory and Data Larger Than RAM', 'Intermediate',
            table(('Algorithm', 'Best', 'Average', 'Worst', 'Extra space', 'Stable', 'Use it for'),
                  ('Insertion sort', 'O(n)', 'O(n²)', 'O(n²)', 'O(1)', 'Yes', 'Tiny or nearly sorted inputs'),
                  ('Merge sort', 'O(n log n)', 'O(n log n)', 'O(n log n)', 'O(n)', 'Yes', 'Linked lists, external sorting'),
                  ('Quick sort', 'O(n log n)', 'O(n log n)', 'O(n²)', 'O(log n) stack', 'No', 'In-memory arrays, with random pivots'),
                  ('Heap sort', 'O(n log n)', 'O(n log n)', 'O(n log n)', 'O(1)', 'No', 'Guaranteed bound, no extra memory'),
                  ('Counting sort', 'O(n + k)', 'O(n + k)', 'O(n + k)', 'O(n + k)', 'Yes', 'Small integer key range k'),
                  ('Radix sort (LSD)', 'O(d·(n + b))', 'O(d·(n + b))', 'O(d·(n + b))', 'O(n + b)', 'Yes', 'Fixed-width keys'),
                  ('TimSort (Python)', 'O(n)', 'O(n log n)', 'O(n log n)', 'O(n)', 'Yes', 'Real data with existing runs')),
            p('**Stable** means equal keys keep their input order. It lets you sort by several keys in passes: sort by the secondary key, then by the primary key. Python\'s `sorted()` (new list) and `list.sort()` (in place) both use TimSort and are stable. Bubble and selection sort are teaching tools only.'),
            py('''
                rows = [("north", 30), ("south", 10), ("north", 10), ("east", 30)]
                by_amount_then_region = sorted(sorted(rows, key=lambda r: r[0]), key=lambda r: r[1], reverse=True)
                assert by_amount_then_region == [("east", 30), ("north", 30), ("north", 10), ("south", 10)]

                def counting_sort(nums, max_value):
                    counts = [0] * (max_value + 1)
                    for n in nums:
                        counts[n] += 1
                    return [v for v, c in enumerate(counts) for _ in range(c)]

                def radix_sort(nums):                        # non-negative integers, base 10, stable per digit
                    out, exp = list(nums), 1
                    while out and max(out) // exp:
                        buckets = [[] for _ in range(10)]
                        for n in out:
                            buckets[(n // exp) % 10].append(n)
                        out = [n for b in buckets for n in b]
                        exp *= 10
                    return out

                data = [170, 45, 75, 90, 802, 24, 2, 66, 45]
                assert counting_sort([3, 0, 3, 1], 3) == [0, 1, 3, 3] and radix_sort(data) == sorted(data)
                assert radix_sort([]) == [] and radix_sort([0]) == [0]
                print("multi-key stable sort:", by_amount_then_region)
                print("radix:", radix_sort(data))
            '''),
            h3('External merge sort and k-way merge'),
            p('To sort a file larger than memory: read chunks that fit, sort each and write it as a **run**, then **k-way merge** the runs with a min-heap holding one row per run. With M bytes of memory and data of size N there are about N/M runs; one merge pass works if N/M runs fit in memory buffers, otherwise merge in several passes. Spark does the same when a sort or shuffle spills to disk.'),
            py('''
                import heapq, os, random, tempfile

                def external_sort(values, memory_rows, workdir):
                    runs = []
                    for start in range(0, len(values), memory_rows):          # phase 1: sorted runs
                        chunk = sorted(values[start:start + memory_rows])
                        path = os.path.join(workdir, f"run{len(runs)}.txt")
                        with open(path, "w") as f:
                            f.writelines(f"{v}\\n" for v in chunk)
                        runs.append(path)
                    files = [open(p) for p in runs]
                    try:                                                       # phase 2: k-way merge, one row per run in the heap
                        streams = [(int(line) for line in f) for f in files]
                        return list(heapq.merge(*streams)), len(runs)
                    finally:
                        for f in files:
                            f.close()

                rng = random.Random(1)
                data = [rng.randint(0, 10**6) for _ in range(50_000)]
                with tempfile.TemporaryDirectory() as d:
                    result, n_runs = external_sort(data, memory_rows=5_000, workdir=d)
                assert result == sorted(data)
                print(f"sorted {len(data):,} rows with memory for 5,000 rows: {n_runs} runs, one merge pass")
            '''),
            complexity('O(n log n) comparisons; about 2 passes over the data on disk when the runs fit one merge', 'O(memory) in RAM, O(n) on disk',
                       'k-way merge of n rows from k runs is O(n log k).'),
            tip('A global sort in Spark (`orderBy`) samples keys to build range partitions, shuffles, then sorts each partition: an expensive, wide operation. `sortWithinPartitions` only sorts locally. Ask whether you need a total order or just sorted files per partition.'),
            mistakes('Relying on stability of an algorithm that is not stable (heap sort, quick sort).', 'Loading a whole file to sort it when a chunked external sort or the database can do it.'),
            refs(('Python docs: Sorting HOW TO', 'https://docs.python.org/3/howto/sorting.html'), ('Python docs: heapq.merge', 'https://docs.python.org/3/library/heapq.html#heapq.merge'))),

        chapter('lists-stacks-queues', 'Linked Lists, Stacks, Queues and Caches', 'Intermediate',
            table(('Structure', 'Access by position', 'Insert / delete at front', 'Insert / delete at end', 'Insert / delete in the middle'),
                  ('Python list (dynamic array)', 'O(1)', 'O(n)', 'O(1) amortized', 'O(n)'),
                  ('collections.deque', 'O(n) in the middle, O(1) at ends', 'O(1)', 'O(1)', 'O(n)'),
                  ('Singly linked list', 'O(n)', 'O(1)', 'O(1) with a tail pointer; delete at end is O(n)', 'O(1) after a held node; delete needs the previous node'),
                  ('Doubly linked list', 'O(n)', 'O(1)', 'O(1)', 'O(1) for a held node')),
            p('The "O(1) insert and delete" claim for linked lists is true only once you hold the node (and, to delete from a singly linked list, its predecessor). Finding the node is O(n). That is why an LRU cache pairs a **hash map** (find the node in O(1)) with a **doubly linked list** (move or remove it in O(1)).'),
            py('''
                class Node:
                    __slots__ = ("key", "value", "prev", "next")
                    def __init__(self, key=None, value=None):
                        self.key, self.value, self.prev, self.next = key, value, None, None

                class LRUCache:
                    def __init__(self, capacity):
                        if capacity <= 0:
                            raise ValueError("capacity must be positive")
                        self.capacity, self.map = capacity, {}
                        self.head, self.tail = Node(), Node()        # sentinels: no empty-list special cases
                        self.head.next, self.tail.prev = self.tail, self.head

                    def _unlink(self, n):
                        n.prev.next, n.next.prev = n.next, n.prev

                    def _push_front(self, n):
                        n.prev, n.next = self.head, self.head.next
                        self.head.next.prev = n
                        self.head.next = n

                    def get(self, key):
                        n = self.map.get(key)
                        if n is None:
                            return None
                        self._unlink(n); self._push_front(n)
                        return n.value

                    def put(self, key, value):
                        if key in self.map:
                            n = self.map[key]; n.value = value
                            self._unlink(n); self._push_front(n)
                            return
                        if len(self.map) == self.capacity:
                            lru = self.tail.prev
                            self._unlink(lru); del self.map[lru.key]
                        n = self.map[key] = Node(key, value)
                        self._push_front(n)

                cache = LRUCache(2)
                cache.put("orders", "schema-v3"); cache.put("users", "schema-v1")
                cache.get("orders")                    # orders is now most recent
                cache.put("events", "schema-v7")       # evicts users
                assert cache.get("users") is None and cache.get("orders") == "schema-v3" and cache.get("events") == "schema-v7"
                print("cached tables:", list(cache.map))
            '''),
            p('A **circular buffer** keeps the last N items in fixed memory, which suits bounded buffering and rolling metrics. `collections.deque(maxlen=N)` is one. A **monotonic deque** gives a sliding-window maximum in O(n) total.'),
            py('''
                from collections import deque

                def window_max(values, k):
                    q, out = deque(), []                 # indexes; their values decrease from front to back
                    for i, v in enumerate(values):
                        while q and values[q[-1]] <= v:
                            q.pop()
                        q.append(i)
                        if q[0] <= i - k:
                            q.popleft()                  # front fell out of the window
                        if i >= k - 1:
                            out.append(values[q[0]])
                    return out

                latency_ms = [120, 80, 300, 90, 95, 400, 60]
                assert window_max(latency_ms, 3) == [300, 300, 300, 400, 400]
                assert window_max([], 3) == [] and window_max([5], 1) == [5]
                last3 = deque(latency_ms, maxlen=3)
                print("rolling max over 3:", window_max(latency_ms, 3), "| last 3 kept:", list(last3))
            '''),
            h3('Is Kafka a queue?'),
            p('Not in the data structure sense. A Kafka partition is an **append-only, persistent log** on disk. Reading does not remove records; each consumer group tracks its own **offset**, records stay until retention or compaction removes them, and a consumer can rewind. Like a queue, records in one partition are read in order. Unlike a queue, many groups read the same records independently, and there is no ordering across partitions.'),
            mistakes('Using `list.pop(0)` as a queue: O(n) per pop. Use `deque.popleft()`.', 'Calling linked-list delete O(1) without holding the node.',
                     'Describing Kafka as an in-memory queue where consumed messages disappear.'),
            followups(('How would you build an LFU cache?', 'Map key to (value, frequency) and frequency to an ordered set of keys, and track the minimum frequency; get and put are O(1). See the FAANG Coding track.'),
                      ('Why sentinel nodes?', 'They remove the special cases for an empty list and for the first and last node.')),
            refs(('Python docs: collections.deque', 'https://docs.python.org/3/library/collections.html#collections.deque'),
                 ('Apache Kafka documentation: design', 'https://kafka.apache.org/documentation/#design'))),

        chapter('heaps', 'Heaps, Top-K and Running Medians', 'Intermediate',
            p('A binary **min-heap** keeps the smallest item at index 0. Push and pop are O(log n); building a heap from a list with `heapify` is O(n). Python\'s `heapq` is a min-heap; for a max-heap push negated keys.'),
            py('''
                import heapq
                from collections import Counter

                def top_k_largest(nums, k):
                    if k <= 0:
                        return []
                    heap = []                              # min-heap of size k: the root is the k-th largest so far
                    for n in nums:
                        if len(heap) < k:
                            heapq.heappush(heap, n)
                        elif n > heap[0]:
                            heapq.heapreplace(heap, n)
                    return sorted(heap, reverse=True)

                sales = [40, 10, 99, 7, 63, 99, 25]
                assert top_k_largest(sales, 3) == heapq.nlargest(3, sales) == [99, 99, 63]
                assert top_k_largest(sales, 0) == [] and top_k_largest([], 2) == [] and top_k_largest([5], 3) == [5]

                class RunningMedian:
                    def __init__(self):
                        self.low, self.high = [], []       # max-heap (negated) and min-heap; len(low) >= len(high)
                    def add(self, x):
                        heapq.heappush(self.low, -x)
                        heapq.heappush(self.high, -heapq.heappop(self.low))
                        if len(self.high) > len(self.low):
                            heapq.heappush(self.low, -heapq.heappop(self.high))
                    def median(self):
                        if not self.low:
                            raise ValueError("no data")
                        if len(self.low) > len(self.high):
                            return float(-self.low[0])
                        return (-self.low[0] + self.high[0]) / 2

                rm, seen = RunningMedian(), []
                for x in [5, 15, 1, 3, 8]:
                    rm.add(x); seen.append(x)
                    s = sorted(seen); mid = len(s) // 2
                    assert rm.median() == (s[mid] if len(s) % 2 else (s[mid - 1] + s[mid]) / 2)
                print("top 3:", top_k_largest(sales, 3), "| running median:", rm.median())
                print("most frequent events:", Counter(["view", "buy", "view", "login", "view", "buy"]).most_common(2))
            '''),
            complexity('Top-K: O(n log k). Running median: O(log n) per add, O(1) per query.', 'O(k) and O(n)',
                       'For a one-off Top-K of an in-memory list, `heapq.nlargest` or sorting (O(n log n)) is simpler; quickselect gives O(n) average.'),
            why('Top-K by a **total** (top customers by revenue) needs aggregation by key first. The Distributed track shows how taking local Top-K of partial sums on each partition gives a wrong global answer unless data is partitioned by the key.'),
            mistakes('Keeping a max-heap of all n items for Top-K: O(n) memory instead of O(k).', 'Comparing tuples whose second element is not comparable: add a tie-breaker counter.'),
            refs(('Python docs: heapq', 'https://docs.python.org/3/library/heapq.html'))),

        chapter('graphs', 'Graphs: Dependencies, Lineage and Shortest Paths', 'Advanced',
            p('Store sparse graphs as adjacency lists (O(V + E) memory). **BFS** finds shortest paths by edge count; **DFS** explores deeply and detects cycles. A pipeline is a **DAG**: a topological order exists only without cycles.'),
            py('''
                from collections import defaultdict, deque

                def topo_order(deps):
                    """deps: task -> set of prerequisites. Kahn's algorithm with clear errors."""
                    missing = {p for ps in deps.values() for p in ps} - deps.keys()
                    if missing:
                        raise ValueError(f"unknown prerequisites {sorted(missing)}")
                    indegree = {t: len(ps) for t, ps in deps.items()}
                    children = defaultdict(list)
                    for t, ps in deps.items():
                        for p in ps:
                            children[p].append(t)
                    ready = deque(sorted(t for t, d in indegree.items() if d == 0))
                    order = []
                    while ready:
                        t = ready.popleft(); order.append(t)
                        for c in sorted(children[t]):
                            indegree[c] -= 1
                            if indegree[c] == 0:
                                ready.append(c)
                    if len(order) < len(deps):
                        raise ValueError(f"cycle: {' -> '.join(find_cycle(deps))}")
                    return order

                def find_cycle(deps):
                    """Iterative DFS with colours; returns one cycle as a list of tasks."""
                    WHITE, GREY, BLACK = 0, 1, 2
                    colour = {t: WHITE for t in deps}
                    for root in sorted(deps):
                        if colour[root] != WHITE:
                            continue
                        stack, path = [(root, iter(sorted(deps[root])))], [root]
                        colour[root] = GREY
                        while stack:
                            node, it = stack[-1]
                            nxt = next(it, None)
                            if nxt is None:
                                colour[node] = BLACK; stack.pop(); path.pop()
                            elif colour[nxt] == GREY:
                                return path[path.index(nxt):] + [nxt]
                            elif colour[nxt] == WHITE:
                                colour[nxt] = GREY; stack.append((nxt, iter(sorted(deps[nxt])))); path.append(nxt)
                    return []

                def downstream(deps, changed):
                    """Impact analysis: everything that depends on `changed`, by BFS over reversed edges."""
                    children = defaultdict(set)
                    for t, ps in deps.items():
                        for p in ps:
                            children[p].add(t)
                    seen, q = set(), deque([changed])
                    while q:
                        for c in children[q.popleft()]:
                            if c not in seen:
                                seen.add(c); q.append(c)
                    return sorted(seen)

                dag = {"raw_orders": set(), "raw_users": set(), "stg_orders": {"raw_orders"}, "stg_users": {"raw_users"},
                       "fct_sales": {"stg_orders", "stg_users"}, "dash_revenue": {"fct_sales"}}
                print("run order:", topo_order(dag))
                print("affected by raw_users change:", downstream(dag, "raw_users"))
                for bad in ({**dag, "stg_orders": {"raw_orders", "fct_sales"}}, {**dag, "fct_sales": {"stg_orders", "stg_payments"}}):
                    try:
                        topo_order(bad)
                    except ValueError as e:
                        print("rejected:", e)
                assert topo_order({}) == [] and downstream(dag, "dash_revenue") == []
            '''),
            h3('Critical path: the minimum run time of a workflow'),
            p('With unlimited parallel workers, a DAG finishes no sooner than its **longest path** weighted by task durations. Compute it in topological order: `finish[t] = duration[t] + max(finish[p] for p in prerequisites)`.'),
            py('''
                from graphlib import TopologicalSorter        # standard library since Python 3.9

                duration = {"extract": 10, "clean": 5, "dims": 20, "facts": 30, "report": 3}
                deps = {"extract": set(), "clean": {"extract"}, "dims": {"clean"}, "facts": {"clean"}, "report": {"dims", "facts"}}
                finish, via = {}, {}
                for t in TopologicalSorter(deps).static_order():
                    before = max(deps[t], key=lambda p: finish[p], default=None)
                    finish[t] = duration[t] + (finish[before] if before else 0)
                    via[t] = before
                end = max(finish, key=finish.get)
                path = []
                while end:
                    path.append(end); end = via[end]
                assert finish["report"] == 48
                print("critical path:", " -> ".join(reversed(path)), "| minimum minutes:", finish["report"])
            '''),
            h3('Union-find and shortest paths'),
            py('''
                import heapq

                class UnionFind:
                    def __init__(self):
                        self.parent, self.size = {}, {}
                    def find(self, x):
                        if x not in self.parent:
                            self.parent[x], self.size[x] = x, 1
                        root = x
                        while self.parent[root] != root:
                            root = self.parent[root]
                        while self.parent[x] != root:           # full path compression
                            self.parent[x], x = root, self.parent[x]
                        return root
                    def union(self, a, b):
                        ra, rb = self.find(a), self.find(b)
                        if ra == rb:
                            return False
                        if self.size[ra] < self.size[rb]:      # union by size
                            ra, rb = rb, ra
                        self.parent[rb] = ra
                        self.size[ra] += self.size[rb]
                        return True

                def dijkstra(graph, src):
                    if any(w < 0 for edges in graph.values() for _, w in edges):
                        raise ValueError("negative weight: use Bellman-Ford")
                    dist, heap = {src: 0}, [(0, src)]
                    while heap:
                        d, u = heapq.heappop(heap)
                        if d > dist[u]:
                            continue                               # stale entry
                        for v, w in graph.get(u, []):
                            if d + w < dist.get(v, float("inf")):
                                dist[v] = d + w
                                heapq.heappush(heap, (d + w, v))
                    return dist

                uf = UnionFind()
                for a, b in [("crm_1", "web_7"), ("web_7", "app_3"), ("crm_2", "web_9"), ("crm_1", "app_3")]:
                    uf.union(a, b)
                groups = {}
                for rec in ["crm_1", "web_7", "app_3", "crm_2", "web_9", "crm_5"]:
                    groups.setdefault(uf.find(rec), []).append(rec)
                assert sorted(map(len, groups.values())) == [1, 2, 3]
                net = {"A": [("B", 4), ("C", 1)], "C": [("B", 2), ("D", 7)], "B": [("D", 1)]}
                assert dijkstra(net, "A") == {"A": 0, "C": 1, "B": 3, "D": 4}
                print("entity groups:", list(groups.values()), "| distances:", dijkstra(net, "A"))
            '''),
            table(('Algorithm', 'Time', 'Notes'),
                  ('BFS, DFS, topological sort', 'O(V + E)', 'Iterative versions avoid recursion limits'),
                  ('Dijkstra with a binary heap', 'O((V + E) log V)', 'Non-negative weights only'),
                  ('Bellman-Ford', 'O(V·E)', 'Negative weights; detects negative cycles'),
                  ('Union-find', 'O(α(n)) amortized per operation', 'Needs path compression and union by size or rank'),
                  ('Kruskal minimum spanning tree', 'O(E log E)', 'Sort edges, union-find to skip cycles'),
                  ('Strongly connected components (Tarjan, Kosaraju)', 'O(V + E)', 'Find cyclic clusters in a directed graph')),
            p('**Airflow DAGs and Spark DAGs are different things.** An Airflow DAG is a schedule of tasks you define, ordered by dependencies and run by workers. A Spark DAG is the physical plan the engine builds from your transformations; it is split into stages at shuffle boundaries. Both are directed acyclic graphs, but one orchestrates jobs and the other executes a single job.'),
            mistakes('Reporting a missing dependency as a cycle.', 'Recursive DFS on a graph with 100,000 nodes in a chain: Python stops at about 1,000 frames by default.',
                     'Using Dijkstra with negative weights.'),
            refs(('Python docs: graphlib', 'https://docs.python.org/3/library/graphlib.html'),
                 ('Airflow: DAGs', 'https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dags.html'),
                 ('Princeton Algorithms: graphs', 'https://algs4.cs.princeton.edu/40graphs/'))),

        chapter('recursion', 'Recursion Without Stack Overflows', 'Intermediate',
            p('Every recursive call adds a frame to the call stack. CPython limits depth (about 1,000 by default, see `sys.getrecursionlimit()`) and does **not** optimise tail calls, so deep recursion fails with `RecursionError`. For data of unknown depth, such as nested JSON from an API, use an explicit stack.'),
            py('''
                import json, sys

                def flatten(obj, sep="."):
                    """Iterative flatten of nested dicts and lists; safe at any depth."""
                    out, stack = {}, [("", obj)]
                    while stack:
                        prefix, value = stack.pop()
                        if isinstance(value, dict) and value:
                            for k in reversed(list(value)):
                                stack.append((f"{prefix}{sep}{k}" if prefix else str(k), value[k]))
                        elif isinstance(value, list) and value:
                            for i in reversed(range(len(value))):
                                stack.append((f"{prefix}[{i}]", value[i]))
                        else:
                            out[prefix] = value               # scalars, and empty dict or list kept as values
                    return out

                record = {"id": 7, "user": {"name": "Asha", "tags": ["vip", "beta"]}, "meta": {}}
                assert flatten(record) == {"id": 7, "user.name": "Asha", "user.tags[0]": "vip", "user.tags[1]": "beta", "meta": {}}

                deep = {}
                node = deep
                for _ in range(5_000):                       # deeper than the default recursion limit
                    node["child"] = {}
                    node = node["child"]
                node["leaf"] = 1
                flat = flatten(deep)
                assert len(flat) == 1 and list(flat.values()) == [1]
                print(json.dumps(flatten(record)))
                print(f"5,000 levels flattened; recursion limit is {sys.getrecursionlimit()}")
            '''),
            p('Recursion is still the clearest way to express divide and conquer (merge sort, quick sort, tree traversals) and backtracking; keep it where depth is O(log n) or known to be small.'),
            mistakes('Raising the recursion limit as a fix: it can crash the interpreter with a real C stack overflow.', 'Recursing on user-controlled data without a depth bound.'),
            refs(('Python docs: sys.setrecursionlimit', 'https://docs.python.org/3/library/sys.html#sys.setrecursionlimit'))),

        chapter('dp-greedy', 'Dynamic Programming and Greedy Choices', 'Advanced',
            p('Use **dynamic programming** when a problem has **optimal substructure** (the best answer is built from best answers to smaller problems) and **overlapping subproblems** (the same smaller problems recur). Derive it in four steps: define the state, write the transition, set the base cases, choose the order (memoised recursion top-down or a table bottom-up).'),
            py('''
                from bisect import bisect_left

                def edit_distance(a, b):
                    # state: d[i][j] = edits to turn a[:i] into b[:j]; keep two rows for O(min) memory
                    prev = list(range(len(b) + 1))
                    for i in range(1, len(a) + 1):
                        cur = [i] + [0] * len(b)
                        for j in range(1, len(b) + 1):
                            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
                        prev = cur
                    return prev[-1]

                def coin_change(coins, amount):
                    best = [0] + [float("inf")] * amount          # best[x] = fewest coins for x
                    for x in range(1, amount + 1):
                        best[x] = min((best[x - c] + 1 for c in coins if c <= x), default=float("inf"))
                    return best[amount] if best[amount] != float("inf") else -1

                def lis_length(nums):                            # patience sorting, O(n log n)
                    tails = []
                    for n in nums:
                        i = bisect_left(tails, n)
                        tails[i:i + 1] = [n]
                    return len(tails)

                assert edit_distance("customer_id", "custmer_idx") == 2 and edit_distance("", "abc") == 3
                assert coin_change([1, 5, 6, 9], 11) == 2 and coin_change([2], 3) == -1 and coin_change([1], 0) == 0
                assert lis_length([10, 9, 2, 5, 3, 7, 101, 18]) == 4 and lis_length([]) == 0
                print("edit distance:", edit_distance("customer_id", "custmer_idx"), "| coins for 11:", coin_change([1, 5, 6, 9], 11),
                      "| LIS:", lis_length([10, 9, 2, 5, 3, 7, 101, 18]))
            '''),
            p('**Greedy** algorithms make the locally best choice and never revisit it. They are correct only when the problem has the greedy-choice property. Interval scheduling by earliest end time is a classic correct greedy; coin change with coins 1, 5, 6, 9 is a classic wrong one (greedy takes 9+1+1 for 11, DP finds 5+6).'),
            py('''
                def max_non_overlapping(intervals):
                    chosen, end = [], float("-inf")
                    for s, e in sorted(intervals, key=lambda iv: iv[1]):     # earliest finish first
                        if s >= end:
                            chosen.append((s, e)); end = e
                    return chosen

                jobs = [(1, 4), (3, 5), (0, 6), (5, 7), (3, 9), (5, 9), (6, 10), (8, 11)]
                assert len(max_non_overlapping(jobs)) == 3 and max_non_overlapping([]) == []
                print("maintenance windows chosen:", max_non_overlapping(jobs))
            '''),
            p('**Honest mapping to production.** Edit distance is used directly in fuzzy matching of names and column names. Interval greedy appears in scheduling. Most knapsack and partition puzzles are interview exercises in reasoning about state, not things you will code in a pipeline; recognise them as such rather than forcing a data engineering story.'),
            mistakes('Using greedy without a proof or a counterexample check.', 'Memoising on a mutable argument such as a list (unhashable, or wrong if mutated).'),
            refs(('Python docs: functools.cache', 'https://docs.python.org/3/library/functools.html#functools.cache'))),
    ]
