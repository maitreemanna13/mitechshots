"""Track 1, part 2: arrays and prefix sums, strings, trees and indexes, maths and bits. Merged into classical.chapters()."""
from dsaref.kit import chapter, complexity, followups, h3, mistakes, p, py, refs, table, tip, ul, why


def chapters():
    return [
        chapter('arrays', 'Arrays, Prefix Sums and Difference Arrays', 'Beginner',
            p('Arrays give O(1) access by index and sequential, cache-friendly scans. Three techniques turn repeated O(n) work into O(1): a **prefix sum** answers any range sum after one pass, a **difference array** applies many range updates in O(1) each, and **Kadane\'s algorithm** finds the best contiguous run in one pass.'),
            py('''
                from itertools import accumulate

                daily = [120, -30, 45, 80, -60, 10, 95]                 # net daily cash flow
                prefix = [0, *accumulate(daily)]                         # prefix[i] = sum of daily[:i]

                def range_sum(i, j):                                     # inclusive i..j in O(1)
                    return prefix[j + 1] - prefix[i]

                def apply_ranges(n, updates):
                    diff = [0] * (n + 1)
                    for lo, hi, delta in updates:                        # O(1) per update
                        diff[lo] += delta
                        diff[hi + 1] -= delta
                    return list(accumulate(diff))[:n]                    # one pass to materialise

                def best_run(nums):                                      # Kadane: best sum ending here vs overall
                    if not nums:
                        raise ValueError("empty input")
                    best = cur = nums[0]
                    for x in nums[1:]:
                        cur = max(x, cur + x)
                        best = max(best, cur)
                    return best

                assert range_sum(1, 3) == 95 and range_sum(0, 6) == sum(daily)
                assert apply_ranges(5, [(0, 2, 10), (1, 4, 5)]) == [10, 15, 15, 5, 5]
                assert best_run(daily) == 260 and best_run([2, -9, 4, -1, 3]) == 6 and best_run([-3, -1, -2]) == -1
                print("sum of days 1..3:", range_sum(1, 3), "| seats booked per day:", apply_ranges(5, [(0, 2, 10), (1, 4, 5)]),
                      "| best run:", best_run(daily))
            '''),
            h3('Matrices and sparse data'),
            p('A 2-D prefix sum answers any rectangle sum in O(1): `S[r][c]` holds the sum above and left, and a rectangle is four lookups. When most cells are zero (user × product interactions), store only non-zero entries: a dictionary of coordinates, or compressed sparse row (CSR) arrays.'),
            py('''
                grid = [[3, 0, 1], [2, 5, 0], [1, 2, 4]]
                R, C = len(grid), len(grid[0])
                S = [[0] * (C + 1) for _ in range(R + 1)]
                for r in range(R):
                    for c in range(C):
                        S[r + 1][c + 1] = grid[r][c] + S[r][c + 1] + S[r + 1][c] - S[r][c]

                def rect(r1, c1, r2, c2):
                    return S[r2 + 1][c2 + 1] - S[r1][c2 + 1] - S[r2 + 1][c1] + S[r1][c1]

                sparse = {(r, c): v for r, row in enumerate(grid) for c, v in enumerate(row) if v}
                assert rect(1, 1, 2, 2) == 11 and rect(0, 0, 2, 2) == 18
                print("rectangle (1,1)-(2,2):", rect(1, 1, 2, 2), "| non-zero cells stored:", len(sparse), "of", R * C)
            '''),
            complexity('Prefix sums: O(n) build, O(1) query. Difference array: O(1) per update, O(n) to materialise. Kadane: O(n).', 'O(n) extra',
                       'Values fit in memory; for streams keep only the running total.'),
            why('Running totals, cumulative revenue and "sessions active per minute" are prefix sums and difference arrays; SQL writes them as `SUM(x) OVER (ORDER BY t)`.'),
            mistakes('Using a sliding window for "best sum" when values can be negative; use Kadane or prefix sums.', 'Off-by-one errors: keep a leading 0 in the prefix array.')),

        chapter('strings', 'Strings and Pattern Matching', 'Intermediate',
            p('Python strings are immutable: building one with `+=` in a loop can copy repeatedly, so collect pieces in a list and `"".join` them. For searching, `in` and `str.find` are fast in practice. The classical algorithms matter when you search many patterns, stream text, or are asked to explain guarantees: **KMP** never re-reads text characters (O(n + m) worst case), and **Rabin-Karp** compares rolling hashes (O(n + m) expected), which extends to finding many patterns or duplicate substrings.'),
            py('''
                def kmp_search(text, pattern):
                    if not pattern:
                        return list(range(len(text) + 1))
                    fail = [0] * len(pattern)                      # longest proper prefix that is also a suffix
                    k = 0
                    for i in range(1, len(pattern)):
                        while k and pattern[i] != pattern[k]:
                            k = fail[k - 1]
                        if pattern[i] == pattern[k]:
                            k += 1
                        fail[i] = k
                    hits, k = [], 0
                    for i, ch in enumerate(text):
                        while k and ch != pattern[k]:
                            k = fail[k - 1]
                        if ch == pattern[k]:
                            k += 1
                        if k == len(pattern):
                            hits.append(i - k + 1)
                            k = fail[k - 1]
                    return hits

                def rabin_karp(text, pattern, base=256, mod=1_000_000_007):
                    m = len(pattern)
                    if m == 0 or m > len(text):
                        return [] if m else list(range(len(text) + 1))
                    high = pow(base, m - 1, mod)
                    ph = th = 0
                    for a, b in zip(pattern, text):
                        ph, th = (ph * base + ord(a)) % mod, (th * base + ord(b)) % mod
                    hits = []
                    for i in range(len(text) - m + 1):
                        if ph == th and text[i:i + m] == pattern:   # verify: equal hashes can collide
                            hits.append(i)
                        if i + m < len(text):
                            th = ((th - ord(text[i]) * high) * base + ord(text[i + m])) % mod
                    return hits

                log = "ERROR db timeout; WARN retry; ERROR db timeout; ERRORERROR"
                want = [i for i in range(len(log)) if log.startswith("ERROR", i)]
                assert kmp_search(log, "ERROR") == rabin_karp(log, "ERROR") == want
                assert kmp_search("aaaa", "aa") == [0, 1, 2] and rabin_karp("ab", "abc") == []
                print("ERROR found at:", kmp_search(log, "ERROR"))
                print("fast join:", "-".join(str(i) for i in range(5)), "| counts:", {c: log.count(c) for c in ("ERROR", "WARN")})
            '''),
            table(('Task', 'Tool', 'Cost'),
                  ('Substring present?', '`in`, `str.find`', 'Fast in practice'), ('Many fixed patterns at once', 'Aho-Corasick, or a regex alternation', 'O(n + matches)'),
                  ('Character frequency, anagrams', '`Counter`, 26-slot array', 'O(n)'), ('Log line parsing', '`str.split`, `re` with precompiled patterns', 'O(n)'),
                  ('Fuzzy match of names', 'Edit distance (Classical DP chapter)', 'O(n·m)')),
            mistakes('Concatenating in a loop instead of `join`.', 'Trusting a rolling hash match without comparing the strings.',
                     'Comparing strings without normalising case, whitespace and Unicode (`unicodedata.normalize`).'),
            refs(('Python docs: str methods', 'https://docs.python.org/3/library/stdtypes.html#string-methods'), ('Python docs: re', 'https://docs.python.org/3/library/re.html'))),

        chapter('trees', 'Trees: BSTs, Tries, Segment and Fenwick Trees', 'Advanced',
            p('A **binary search tree** keeps left < node < right, so search is O(height). Unbalanced inserts in sorted order make it a linked list (height n); **balanced** trees (AVL, red-black) keep height O(log n) by rotations. Databases use the wide, shallow **B+Tree** instead (Platform Internals track). Traversals: in-order gives sorted keys, pre-order serialises structure, level-order (BFS) goes layer by layer.'),
            py('''
                from collections import deque

                class Node:
                    def __init__(self, key):
                        self.key, self.left, self.right = key, None, None

                def insert(root, key):                         # iterative: no recursion limit
                    new = Node(key)
                    if root is None:
                        return new
                    cur = root
                    while True:
                        side = "left" if key < cur.key else "right"
                        nxt = getattr(cur, side)
                        if nxt is None:
                            setattr(cur, side, new)
                            return root
                        cur = nxt

                def height(root):
                    h, level = 0, [root] if root else []
                    while level:
                        h += 1
                        level = [c for n in level for c in (n.left, n.right) if c]
                    return h

                def in_order(root):
                    out, stack, cur = [], [], root
                    while stack or cur:
                        while cur:
                            stack.append(cur); cur = cur.left
                        cur = stack.pop(); out.append(cur.key); cur = cur.right
                    return out

                balanced = None
                for k in [50, 30, 70, 20, 40, 60, 80]:
                    balanced = insert(balanced, k)
                skewed = None
                for k in range(1, 1001):
                    skewed = insert(skewed, k)
                assert in_order(balanced) == [20, 30, 40, 50, 60, 70, 80]
                print("height, random-order inserts of 7 keys:", height(balanced), "| sorted inserts of 1,000 keys:", height(skewed))
            '''),
            h3('Trie: prefix search'),
            py('''
                class Trie:
                    def __init__(self):
                        self.root = {}
                    def add(self, word):
                        node = self.root
                        for ch in word:
                            node = node.setdefault(ch, {})
                        node["$"] = True
                    def starts_with(self, prefix):
                        node = self.root
                        for ch in prefix:
                            if ch not in node:
                                return []
                            node = node[ch]
                        out, stack = [], [(node, prefix)]
                        while stack:
                            n, word = stack.pop()
                            if "$" in n:
                                out.append(word)
                            stack.extend((child, word + ch) for ch, child in n.items() if ch != "$")
                        return sorted(out)

                t = Trie()
                for name in ["sales_daily", "sales_monthly", "salary", "users", "sales"]:
                    t.add(name)
                assert t.starts_with("sales") == ["sales", "sales_daily", "sales_monthly"] and t.starts_with("x") == []
                print("tables starting with 'sal':", t.starts_with("sal"))
            '''),
            h3('Range queries with updates: Fenwick and segment trees'),
            p('A prefix-sum array answers range sums in O(1) but an update costs O(n). A **Fenwick tree** (binary indexed tree) does both in O(log n) with a plain array. A **segment tree** does the same for any associative operation (min, max, sum) and supports range updates with lazy propagation.'),
            py('''
                class Fenwick:
                    def __init__(self, n):
                        self.t = [0] * (n + 1)
                    def add(self, i, delta):                      # 0-based index
                        i += 1
                        while i < len(self.t):
                            self.t[i] += delta; i += i & -i
                    def prefix(self, i):                          # sum of [0, i]
                        i += 1; s = 0
                        while i:
                            s += self.t[i]; i -= i & -i
                        return s
                    def range(self, lo, hi):
                        return self.prefix(hi) - (self.prefix(lo - 1) if lo else 0)

                class MinSegTree:
                    def __init__(self, values):
                        self.n = len(values)
                        self.t = [float("inf")] * (2 * self.n)
                        self.t[self.n:] = values
                        for i in range(self.n - 1, 0, -1):
                            self.t[i] = min(self.t[2 * i], self.t[2 * i + 1])
                    def update(self, i, v):
                        i += self.n; self.t[i] = v
                        while i > 1:
                            i //= 2; self.t[i] = min(self.t[2 * i], self.t[2 * i + 1])
                    def query(self, lo, hi):                      # min of [lo, hi)
                        res, lo, hi = float("inf"), lo + self.n, hi + self.n
                        while lo < hi:
                            if lo & 1: res = min(res, self.t[lo]); lo += 1
                            if hi & 1: hi -= 1; res = min(res, self.t[hi])
                            lo //= 2; hi //= 2
                        return res

                sales = [5, 3, 8, 6, 1, 4]
                f, seg = Fenwick(len(sales)), MinSegTree(sales)
                for i, v in enumerate(sales):
                    f.add(i, v)
                f.add(2, 10); sales[2] += 10; seg.update(2, sales[2])     # a late correction
                assert f.range(1, 3) == sum(sales[1:4]) and seg.query(0, 4) == min(sales[0:4])
                print("sum days 1..3 after correction:", f.range(1, 3), "| min of days 0..3:", seg.query(0, 4))
            '''),
            table(('Structure', 'Query', 'Update', 'Use'),
                  ('Prefix-sum array', 'O(1)', 'O(n)', 'Static data'), ('Fenwick tree', 'O(log n)', 'O(log n)', 'Sums with point updates'),
                  ('Segment tree', 'O(log n)', 'O(log n)', 'Min, max, sum; range updates with lazy propagation'),
                  ('Interval tree', 'O(log n + k)', 'O(log n)', 'Which intervals overlap a point or range?'),
                  ('Trie', 'O(prefix length + results)', 'O(word length)', 'Autocomplete, prefix routing'),
                  ('Merkle tree', 'O(log n) to locate a difference', 'O(log n)', 'Compare replicas by hashes of ranges (Cassandra repair, Git)')),
            mistakes('Recursive tree code on degenerate (sorted-insert) trees: O(n) depth.', 'Forgetting that a BST\'s guarantees depend on balance.'),
            refs(('Princeton Algorithms: balanced search trees', 'https://algs4.cs.princeton.edu/33balanced/'))),

        chapter('maths-bits', 'Maths, Bits and Numeric Precision', 'Intermediate',
            py('''
                from math import gcd, comb

                def lcm(a, b):
                    return a // gcd(a, b) * b

                def primes_upto(n):                              # sieve of Eratosthenes, O(n log log n)
                    if n < 2:
                        return []
                    is_p = bytearray([1]) * (n + 1)
                    is_p[0] = is_p[1] = 0
                    for i in range(2, int(n ** 0.5) + 1):
                        if is_p[i]:
                            is_p[i * i::i] = bytes(len(range(i * i, n + 1, i)))
                    return [i for i, v in enumerate(is_p) if v]

                assert lcm(15, 20) == 60 and primes_upto(30) == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29] and primes_upto(1) == []
                print("jobs every 15 and 20 min coincide every", lcm(15, 20), "min | primes to 30:", primes_upto(30))
                print("ways to choose 3 of 10 partitions:", comb(10, 3), "| -7 % 3 in Python:", -7 % 3, "(non-negative for a positive divisor)")
            '''),
            h3('Bit manipulation and bitmaps'),
            py('''
                READ, WRITE, ADMIN = 1 << 0, 1 << 1, 1 << 2
                role = READ | WRITE
                assert role & WRITE and not role & ADMIN
                role &= ~WRITE                                   # clear a flag

                def is_power_of_two(x):
                    return x > 0 and x & (x - 1) == 0

                def single(nums):                                # every value twice except one: XOR cancels pairs
                    r = 0
                    for n in nums:
                        r ^= n
                    return r

                assert is_power_of_two(1024) and not is_power_of_two(0) and single([4, 1, 2, 1, 2]) == 4
                print("role after clearing WRITE:", bin(role), "| set bits in 0b1011:", bin(0b1011).count("1"),
                      "| 1 << 40 =", 1 << 40)
            '''),
            p('Python integers never overflow, but Java, Scala, Spark SQL and database integer types do. A sum of 32-bit amounts can wrap or raise an error; Spark with ANSI mode raises on overflow instead of wrapping. Hash partitioning uses `hash mod n`; note that in Java and Scala the `%` of a negative hash is negative, so engines use a non-negative modulo.'),
            h3('Floating point versus decimal'),
            py('''
                from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP
                import math

                print("0.1 + 0.2 == 0.3 ?", 0.1 + 0.2 == 0.3, "| value:", repr(0.1 + 0.2))
                amounts = [0.1] * 10
                print("float sum of ten 0.1:", sum(amounts), "| math.fsum:", math.fsum(amounts))
                total = sum(Decimal("0.10") for _ in range(10))
                assert total == Decimal("1.00")
                price = Decimal("2.665")
                print("Decimal sum:", total, "| round 2.665 half-up:", price.quantize(Decimal("0.01"), ROUND_HALF_UP),
                      "| half-even (banker's):", price.quantize(Decimal("0.01"), ROUND_HALF_EVEN), "| float round(2.665, 2):", round(2.665, 2))
            '''),
            p('Store money as `DECIMAL(p, s)` in tables and `Decimal` in Python (or integer cents), choose the rounding rule the business specifies, and round once at the defined step. Floats are fine for measurements and statistics where small relative error is acceptable.'),
            mistakes('Comparing floats with `==`; use `math.isclose` or decimals.', 'Constructing `Decimal(0.1)` from a float (it keeps the float error); use `Decimal("0.1")`.',
                     'Summing currency in float across billions of rows.'),
            refs(('Python docs: decimal', 'https://docs.python.org/3/library/decimal.html'), ('Python docs: floating point arithmetic', 'https://docs.python.org/3/tutorial/floatingpoint.html'))),
    ]
