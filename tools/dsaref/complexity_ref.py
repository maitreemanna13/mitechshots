"""One-page complexity reference for the Classical track: the tables that are otherwise spread across chapters."""
from dsaref.kit import chapter, h3, p, py, table, tip


def chapters():
    return [
        chapter('complexity-reference', 'Complexity Reference: Everything on One Page', 'Intermediate',
            p('The costs from every chapter in one place, for revision and for the last hour before an interview. '
              'Unless a cell says otherwise, times are worst case; "avg" means average case and "amort." means amortized. n is the number of items, k a smaller count (k results, k lists), V and E vertices and edges.'),
            h3('Data structures'),
            table(('Structure', 'Access / search', 'Insert', 'Delete', 'Space', 'Notes'),
                  ('Array, Python list', 'O(1) by index; O(n) search', 'O(1) amort. at the end; O(n) elsewhere', 'O(1) at the end; O(n) elsewhere', 'O(n)', 'Contiguous: the fastest to scan'),
                  ('Sorted array', 'O(log n) binary search', 'O(n) (shifting)', 'O(n)', 'O(n)', 'Ideal when reads far outnumber writes'),
                  ('Linked list', 'O(n)', 'O(1) at a known node', 'O(1) at a known node', 'O(n)', 'Pointer chasing is cache-unfriendly'),
                  ('Deque', 'O(1) at both ends; O(n) in the middle', 'O(1) at the ends', 'O(1) at the ends', 'O(n)', 'Queues, sliding windows, BFS'),
                  ('Hash table (dict, set)', 'O(1) avg, O(n) worst', 'O(1) avg (amort.)', 'O(1) avg', 'O(n)', 'Unordered; keys must be hashable'),
                  ('Balanced BST (AVL, red-black)', 'O(log n)', 'O(log n)', 'O(log n)', 'O(n)', 'Ordered: range queries, floor and ceiling'),
                  ('Binary heap', 'O(1) min; O(n) search', 'O(log n)', 'O(log n) min', 'O(n)', '`heapify` builds one in O(n)'),
                  ('Trie', 'O(L) for a key of length L', 'O(L)', 'O(L)', 'O(total characters)', 'Prefix queries and autocomplete'),
                  ('Union-find', 'Near O(1) amort. (inverse Ackermann)', 'O(1)', 'Not supported', 'O(n)', 'Needs path compression and union by size or rank'),
                  ('Segment tree', 'O(log n) range query', 'O(log n) point update', 'Not applicable', 'O(n)', 'Any associative operation; lazy propagation for range updates'),
                  ('Fenwick tree', 'O(log n) prefix query', 'O(log n) point update', 'Not applicable', 'O(n)', 'Prefix sums with updates; shorter than a segment tree'),
                  ('Skip list', 'O(log n) avg', 'O(log n) avg', 'O(log n) avg', 'O(n) avg', 'Ordered and simple to make concurrent'),
                  ('B+tree (on disk)', 'O(log_B n) page reads', 'O(log_B n)', 'O(log_B n)', 'O(n)', 'B is the fan-out per page, often hundreds'),
                  ('LSM tree', 'O(levels) lookups, helped by Bloom filters', 'O(1) amort. (append, compact later)', 'Tombstone write', 'O(n) plus space amplification', 'Write-optimised: Cassandra, RocksDB')),
            h3('Sorting'),
            table(('Algorithm', 'Best', 'Average', 'Worst', 'Extra space', 'Stable'),
                  ('Insertion sort', 'O(n)', 'O(n²)', 'O(n²)', 'O(1)', 'Yes'),
                  ('Merge sort', 'O(n log n)', 'O(n log n)', 'O(n log n)', 'O(n)', 'Yes'),
                  ('Quicksort (random pivot)', 'O(n log n)', 'O(n log n)', 'O(n²)', 'O(log n) stack', 'No'),
                  ('Heap sort', 'O(n log n)', 'O(n log n)', 'O(n log n)', 'O(1)', 'No'),
                  ('Timsort (Python `sorted`)', 'O(n)', 'O(n log n)', 'O(n log n)', 'O(n)', 'Yes'),
                  ('Counting sort', 'O(n + k)', 'O(n + k)', 'O(n + k)', 'O(n + k)', 'Yes (k = key range)'),
                  ('Radix sort (d digits)', 'O(d·(n + b))', 'O(d·(n + b))', 'O(d·(n + b))', 'O(n + b)', 'Yes (b = base)'),
                  ('External merge sort', 'About 2·(N/B)·passes block transfers', '', '', 'Memory M', 'Yes, if merges are stable')),
            h3('Searching and selection'),
            table(('Technique', 'Time', 'Space', 'Use it for'),
                  ('Binary search, `bisect`', 'O(log n)', 'O(1)', 'Sorted data; also "binary search on the answer"'),
                  ('Quickselect', 'O(n) avg, O(n²) worst', 'O(1)', 'k-th smallest once'),
                  ('Heap of size k', 'O(n log k)', 'O(k)', 'Top-k over a stream'),
                  ('Two pointers', 'O(n)', 'O(1)', 'Sorted pairs, partitioning, merging'),
                  ('Sliding window', 'O(n)', 'O(window state)', 'Contiguous ranges with a monotone condition'),
                  ('Monotonic stack or deque', 'O(n)', 'O(n)', 'Next greater element, window maximum'),
                  ('Prefix sums with a hash map', 'O(n)', 'O(n)', 'Subarray sums, including negatives')),
            h3('Graphs'),
            table(('Algorithm', 'Time', 'Space', 'Notes'),
                  ('BFS, DFS', 'O(V + E)', 'O(V)', 'BFS gives shortest paths when every edge costs the same'),
                  ('Topological sort (Kahn or DFS)', 'O(V + E)', 'O(V)', 'Fails, detectably, when there is a cycle'),
                  ('0-1 BFS', 'O(V + E)', 'O(V)', 'Edge weights 0 or 1, with a deque'),
                  ('Dijkstra with a binary heap', 'O((V + E) log V)', 'O(V)', 'Non-negative weights only'),
                  ('Bellman-Ford', 'O(V·E)', 'O(V)', 'Negative weights; detects negative cycles; hop limits'),
                  ('Floyd-Warshall', 'O(V³)', 'O(V²)', 'All pairs on small dense graphs'),
                  ('A*', 'Depends on the heuristic; O((V + E) log V) worst', 'O(V)', 'Admissible heuristic keeps it optimal'),
                  ('Kruskal', 'O(E log E)', 'O(V)', 'Minimum spanning tree with union-find'),
                  ('Prim with a heap', 'O(E log V)', 'O(V)', 'Prim with an array is O(V²): better for dense graphs'),
                  ('Tarjan bridges, articulation points, SCCs; Kosaraju', 'O(V + E)', 'O(V)', 'Make the DFS iterative on large graphs'),
                  ('Eulerian path (Hierholzer)', 'O(E)', 'O(E)', 'Use every edge exactly once'),
                  ('BFS over (node, bitmask)', 'O(2ⁿ·(V + E))', 'O(2ⁿ·V)', 'Visit-every-node problems, n up to about 16')),
            h3('Strings'),
            table(('Algorithm', 'Time', 'Space', 'Notes'),
                  ('KMP, Z-algorithm', 'O(n + m)', 'O(m) or O(n + m)', 'Exact matching with no worst case blow-up'),
                  ('Rabin-Karp', 'O(n + m) avg, O(n·m) worst', 'O(1)', 'Rolling hash; good for many patterns of one length'),
                  ('Manacher', 'O(n)', 'O(n)', 'All palindromes around every centre'),
                  ('Expand around centres', 'O(n²)', 'O(1)', 'Simpler palindrome approach for n up to a few thousand'),
                  ('Edit distance, LCS', 'O(n·m)', 'O(min(n, m)) for the value', 'Full table needed to recover the alignment'),
                  ('Suffix array (doubling)', 'O(n log n) to O(n log² n)', 'O(n)', 'Many substring queries on one text')),
            h3('Dynamic programming patterns'),
            table(('Pattern', 'States', 'Time', 'Example'),
                  ('1-D linear', 'n', 'O(n)', 'Ways to decode, house robber'),
                  ('0/1 or unbounded knapsack', 'n·W', 'O(n·W) (pseudo-polynomial)', 'Partition, coin change'),
                  ('Two sequences', 'n·m', 'O(n·m)', 'LCS, edit distance, interleaving'),
                  ('LIS with patience sorting', 'n', 'O(n log n)', 'Longest rising streak, nesting'),
                  ('Interval DP', 'n²', 'O(n³)', 'Burst balloons, palindrome partitioning'),
                  ('Bitmask DP', '2ⁿ·n', 'O(2ⁿ·n²)', 'Travelling salesman (Held-Karp)'),
                  ('Digit DP', 'digits × small state', 'O(log n × state)', 'Count numbers up to n with a property'),
                  ('Tree DP', 'n', 'O(n)', 'Diameter, maximum path sum, rerooting')),
            h3('Probabilistic structures'),
            table(('Structure', 'Update', 'Query', 'Memory', 'Error'),
                  ('Bloom filter', 'O(k) hashes', 'O(k)', 'About 9.6 bits per item for 1 %', 'False positives only'),
                  ('Cuckoo filter', 'O(1) amort.', 'O(1)', 'Fingerprint bits per item at about 95 % load', 'False positives only; supports deletes'),
                  ('HyperLogLog', 'O(1)', 'O(m)', 'm registers', 'About 1.04 / √m relative standard error'),
                  ('Count-Min sketch', 'O(d)', 'O(d)', 'w × d counters', 'Overestimates by at most εN with probability 1 − δ'),
                  ('MinHash', 'O(k) per item', 'O(k) per pair', 'k values per set', 'About 1 / √k on the Jaccard estimate'),
                  ('Reservoir sample', 'O(1)', 'O(k)', 'k items', 'Exactly uniform')),
            h3('Distributed operations'),
            table(('Operation', 'Network cost', 'Main risk'),
                  ('Filter, map, projection', 'None (no shuffle)', 'Reading too much: push filters down and prune'),
                  ('Group by with partial aggregation', 'About one row per key per partition', 'Skewed keys send most rows to one task'),
                  ('Distinct, count distinct', 'All distinct keys shuffled', 'Use HyperLogLog when an estimate is enough'),
                  ('Broadcast hash join', 'Small side × number of executors', 'The small side must fit in each executor\N{RIGHT SINGLE QUOTATION MARK}s memory'),
                  ('Shuffle hash or sort-merge join', 'Both sides shuffled once', 'Hot keys: salt them or use adaptive skew handling'),
                  ('Global sort (ORDER BY)', 'Full shuffle by sampled range', 'Bad split points create uneven partitions'),
                  ('Top-k', 'k rows per partition', 'Ties at the boundary need a deterministic tie-break'),
                  ('Window function by key', 'Shuffle by the partition key', 'A partition key with one huge group')),
            h3('Watching growth rates happen'),
            p('Counting comparisons, not measuring time, shows the growth rates directly: when n doubles, an O(n²) algorithm does about 4 times the work and an O(n log n) one a little over twice as much.'),
            py('''
                import heapq, random

                class Counted:
                    comparisons = 0
                    def __init__(self, v):
                        self.v = v
                    def __lt__(self, other):
                        Counted.comparisons += 1
                        return self.v < other.v

                def insertion_sort(xs):
                    xs = list(xs)
                    for i in range(1, len(xs)):
                        j = i
                        while j and xs[j] < xs[j - 1]:
                            xs[j], xs[j - 1] = xs[j - 1], xs[j]
                            j -= 1
                    return xs

                def heap_sort(xs):
                    h = list(xs)
                    heapq.heapify(h)
                    return [heapq.heappop(h) for _ in range(len(h))]

                rng = random.Random(9)
                counts = {}
                for n in (500, 1_000, 2_000):
                    data = [Counted(rng.random()) for _ in range(n)]
                    for name, fn in (("insertion sort", insertion_sort), ("heap sort", heap_sort), ("sorted (Timsort)", sorted)):
                        Counted.comparisons = 0
                        out = fn(data)
                        assert [x.v for x in out] == sorted(x.v for x in data)
                        counts[name, n] = Counted.comparisons
                for name in ("insertion sort", "heap sort", "sorted (Timsort)"):
                    row = [counts[name, n] for n in (500, 1_000, 2_000)]
                    print(f"{name:<17} {row[0]:>9,} {row[1]:>9,} {row[2]:>9,}   growth when n doubles: x{row[2] / row[1]:.2f}")
                assert 3.6 < counts["insertion sort", 2_000] / counts["insertion sort", 1_000] < 4.4
                assert counts["sorted (Timsort)", 2_000] / counts["sorted (Timsort)", 1_000] < 2.4
            '''),
            tip('State the case (worst, average or amortized) and the variables (n, k, V, E) every time you quote a complexity. In a distributed design, quote the shuffle as well as the Big O.', 'In an interview')),
    ]
