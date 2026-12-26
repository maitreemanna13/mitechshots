"""Track 2, part 2: more original problems. Merged into faang_coding.chapters()."""
from dsaref.kit import chapter, p, problem


def chapters():
    return [
        chapter('warmups', 'Problems: Warm-ups (Easy)', 'Beginner',
            p('Short problems that test fundamentals. In an interview, solve them quickly and spend the saved time on edge cases and follow-ups.'),
            problem('ARR-07', 'Same characters, different order', 'Easy', 'Counting',
                    'Return whether two strings are anagrams (same characters with the same counts).', '`"listen"` and `"silent"` give True.',
                    ['Compare counts, not order.'], 'Compare `Counter` objects; for lowercase ASCII a 26-slot array works too.',
                    '''
                    from collections import Counter

                    def is_anagram(a, b):
                        return len(a) == len(b) and Counter(a) == Counter(b)

                    assert is_anagram("listen", "silent") and not is_anagram("rat", "car") and is_anagram("", "")
                    print(is_anagram("listen", "silent"))
                    ''', 'O(n) time, O(alphabet) space.', 'Different lengths, empty strings, Unicode normalisation.', 'Sort both: O(n log n).'),
            problem('ARR-08', 'Best day to buy and sell', 'Easy', 'One pass with running minimum',
                    'Given daily prices, return the maximum profit from one buy followed by one later sell, or 0.', '`[7, 1, 5, 3, 6, 4]` gives 5.',
                    ['Track the cheapest price so far.'], 'At each day the best sale is price minus the minimum before it.',
                    '''
                    def max_profit(prices):
                        low, best = float("inf"), 0
                        for p in prices:
                            low = min(low, p)
                            best = max(best, p - low)
                        return best

                    assert max_profit([7, 1, 5, 3, 6, 4]) == 5 and max_profit([7, 6, 4]) == 0 and max_profit([]) == 0
                    print(max_profit([7, 1, 5, 3, 6, 4]))
                    ''', 'O(n) time, O(1) space.', 'Falling prices, empty list.', 'All pairs: O(n²).'),
            problem('ARR-09', 'Push empty readings to the end', 'Easy', 'Two pointers in place',
                    'Move all zeros to the end of a list in place, keeping the order of the other values.', '`[0, 1, 0, 3, 12]` becomes `[1, 3, 12, 0, 0]`.',
                    ['A write pointer marks where the next non-zero goes.'], 'Copy non-zeros forward with a write index, then fill the rest with zeros.',
                    '''
                    def move_zeros(nums):
                        w = 0
                        for x in nums:
                            if x != 0:
                                nums[w] = x; w += 1
                        nums[w:] = [0] * (len(nums) - w)
                        return nums

                    assert move_zeros([0, 1, 0, 3, 12]) == [1, 3, 12, 0, 0] and move_zeros([]) == [] and move_zeros([0]) == [0]
                    print(move_zeros([0, 1, 0, 3, 12]))
                    ''', 'O(n) time, O(1) extra space.', 'All zeros, no zeros.'),
            problem('STK-02', 'Balanced brackets in a SQL expression', 'Easy', 'Stack',
                    'Return whether every bracket `()[]{}` is closed in the right order; ignore other characters.', '`"SUM((a+b)*[c])"` gives True; `"(]"` gives False.',
                    ['The most recent open bracket must close first.'], 'Push opening brackets; on a closing bracket the top must match.',
                    '''
                    def balanced(s):
                        pairs, stack = {")": "(", "]": "[", "}": "{"}, []
                        for ch in s:
                            if ch in "([{":
                                stack.append(ch)
                            elif ch in pairs:
                                if not stack or stack.pop() != pairs[ch]:
                                    return False
                        return not stack

                    assert balanced("SUM((a+b)*[c])") and not balanced("(]") and not balanced("((") and balanced("")
                    print(balanced("SUM((a+b)*[c])"))
                    ''', 'O(n) time, O(n) space.', 'Unclosed openers, a closer with an empty stack.'),
            problem('STK-03', 'Stack with constant-time minimum', 'Easy', 'Auxiliary stack',
                    'Design a stack with push, pop, top and get_min, all O(1).', 'push 5, push 2, push 7: min 2; pop twice: min 5.',
                    ['Store the minimum alongside each element.'], 'Each entry is (value, minimum up to here).',
                    '''
                    class MinStack:
                        def __init__(self):
                            self.items = []
                        def push(self, x):
                            self.items.append((x, min(x, self.items[-1][1]) if self.items else x))
                        def pop(self):
                            return self.items.pop()[0]
                        def top(self):
                            return self.items[-1][0]
                        def get_min(self):
                            return self.items[-1][1]

                    s = MinStack()
                    for x in (5, 2, 7):
                        s.push(x)
                    assert s.get_min() == 2 and s.pop() == 7 and s.pop() == 2 and s.get_min() == 5
                    print("min after pops:", s.get_min())
                    ''', 'O(1) per operation, O(n) space.', 'Duplicate minimums, popping an empty stack (raises IndexError).'),
            problem('MTH-01', 'The missing batch number', 'Easy', 'Arithmetic or XOR',
                    'A list holds n distinct numbers from 0..n with one missing. Return it.', '`[3, 0, 1]` gives 2.',
                    ['What should the total be?'], 'Expected sum n(n+1)/2 minus the actual sum (XOR avoids overflow in fixed-width languages).',
                    '''
                    def missing(nums):
                        n = len(nums)
                        return n * (n + 1) // 2 - sum(nums)

                    assert missing([3, 0, 1]) == 2 and missing([0]) == 1 and missing([1]) == 0
                    print(missing([3, 0, 1]))
                    ''', 'O(n) time, O(1) space.', 'Missing 0 or missing n.'),
            problem('MTH-02', 'Count set bits for every id', 'Easy', 'Bit DP',
                    'Return a list where entry i is the number of 1 bits in i, for i from 0 to n.', 'n = 5 gives `[0, 1, 1, 2, 1, 2]`.',
                    ['i >> 1 has already been computed.'], '`bits[i] = bits[i >> 1] + (i & 1)`.',
                    '''
                    def count_bits(n):
                        bits = [0] * (n + 1)
                        for i in range(1, n + 1):
                            bits[i] = bits[i >> 1] + (i & 1)
                        return bits

                    assert count_bits(5) == [0, 1, 1, 2, 1, 2] and count_bits(0) == [0]
                    assert all(b == bin(i).count("1") for i, b in enumerate(count_bits(1000)))
                    print(count_bits(5))
                    ''', 'O(n) time and space.', 'n = 0.')),

        chapter('search-problems', 'Problems: Binary Search and Selection', 'Intermediate',
            problem('SRT-01', 'First failing pipeline run', 'Easy', 'Lower bound',
                    'Runs 1..n are ordered; from some run on, every run fails. Given `fails(i)`, find the first failing run with few calls.', 'n = 10, failures start at 7: return 7.',
                    ['The predicate is monotone: false...false, true...true.'], 'Lower-bound binary search on the predicate.',
                    '''
                    def first_failure(n, fails):
                        lo, hi = 1, n + 1                       # n + 1 means "none fail"
                        while lo < hi:
                            mid = (lo + hi) // 2
                            if fails(mid):
                                hi = mid
                            else:
                                lo = mid + 1
                        return lo if lo <= n else None

                    calls = []
                    def fails(i):
                        calls.append(i)
                        return i >= 7
                    assert first_failure(10, fails) == 7 and len(calls) <= 4
                    assert first_failure(5, lambda i: False) is None and first_failure(1, lambda i: True) == 1
                    print("first failure: 7 found with", len(calls), "checks")
                    ''', 'O(log n) calls, O(1) space.', 'No failures, everything fails.'),
            problem('SRT-02', 'Smallest daily capacity to ship on time', 'Medium', 'Binary search on the answer',
                    'Packages with weights must ship in order within d days; each day ships a prefix of what remains up to a capacity. Return the least capacity that works.',
                    '`[1..10]`, d = 5 gives 15.',
                    ['If capacity c works, any larger one works.', 'Bounds: max weight to total weight.'],
                    'Binary search capacity; a greedy simulation checks feasibility in O(n).',
                    '''
                    def least_capacity(weights, days):
                        def ok(cap):
                            used, load = 1, 0
                            for w in weights:
                                if load + w > cap:
                                    used, load = used + 1, 0
                                load += w
                            return used <= days
                        lo, hi = max(weights), sum(weights)
                        while lo < hi:
                            mid = (lo + hi) // 2
                            if ok(mid):
                                hi = mid
                            else:
                                lo = mid + 1
                        return lo

                    assert least_capacity(list(range(1, 11)), 5) == 15 and least_capacity([3, 2, 2, 4, 1, 4], 3) == 6
                    assert least_capacity([7], 1) == 7
                    print(least_capacity(list(range(1, 11)), 5))
                    ''', 'O(n log(sum)) time, O(1) space.', 'One package, days ≥ number of packages (answer is the max weight).'),
            problem('SRT-03', 'K-th largest file size', 'Medium', 'Quickselect or heap',
                    'Return the k-th largest value in an unsorted list (k = 1 is the maximum).', '`[3, 2, 1, 5, 6, 4]`, k = 2 gives 5.',
                    ['A heap of size k gives O(n log k).', 'Quickselect partitions around a pivot and recurses into one side only.'],
                    'Randomised quickselect with three-way partitioning (handles duplicates): O(n) on average.',
                    '''
                    import random

                    def kth_largest(nums, k, rng=random.Random(0)):
                        if not 1 <= k <= len(nums):
                            raise ValueError("k out of range")
                        items = list(nums)
                        while True:
                            pivot = rng.choice(items)
                            bigger = [x for x in items if x > pivot]
                            equal = sum(1 for x in items if x == pivot)
                            if k <= len(bigger):
                                items = bigger
                            elif k <= len(bigger) + equal:
                                return pivot
                            else:
                                k -= len(bigger) + equal
                                items = [x for x in items if x < pivot]

                    assert kth_largest([3, 2, 1, 5, 6, 4], 2) == 5 and kth_largest([3, 2, 3, 1, 2, 4, 5, 5, 6], 4) == 4
                    assert kth_largest([1], 1) == 1
                    print(kth_largest([3, 2, 1, 5, 6, 4], 2))
                    ''', 'O(n) average, O(n²) worst case; O(n) extra space in this list-based version.', 'Duplicates, k out of range.',
                    'Sort: O(n log n).', [('Which would you use on 10⁹ values streaming from disk?', 'A min-heap of size k: one pass, O(k) memory; quickselect needs random access.')]),
            problem('SRT-04', 'Median of two sorted partitions', 'Hard', 'Binary search on a partition',
                    'Given two sorted lists, return the median of all values in O(log(min(m, n))).', '`[1, 3]` and `[2]` give 2.0; `[1, 2]` and `[3, 4]` give 2.5.',
                    ['Cut both lists so the left halves together hold half the values.', 'A cut is valid when every left value ≤ every right value; binary search the cut in the shorter list.'],
                    'Binary search i in the shorter list; j = half - i in the other; compare the four border values, using ±infinity past the ends.',
                    '''
                    def median_two(a, b):
                        if len(a) > len(b):
                            a, b = b, a
                        m, n = len(a), len(b)
                        if m + n == 0:
                            raise ValueError("no values")
                        half = (m + n + 1) // 2
                        lo, hi = 0, m
                        inf = float("inf")
                        while True:
                            i = (lo + hi) // 2
                            j = half - i
                            a_left = a[i - 1] if i else -inf
                            a_right = a[i] if i < m else inf
                            b_left = b[j - 1] if j else -inf
                            b_right = b[j] if j < n else inf
                            if a_left <= b_right and b_left <= a_right:
                                left = max(a_left, b_left)
                                return float(left) if (m + n) % 2 else (left + min(a_right, b_right)) / 2
                            if a_left > b_right:
                                hi = i - 1
                            else:
                                lo = i + 1

                    import random, statistics
                    rng = random.Random(8)
                    for _ in range(300):
                        a = sorted(rng.randint(0, 20) for _ in range(rng.randint(0, 6)))
                        b = sorted(rng.randint(0, 20) for _ in range(rng.randint(1, 6)))
                        assert median_two(a, b) == statistics.median(a + b)
                    print(median_two([1, 3], [2]), median_two([1, 2], [3, 4]))
                    ''', 'O(log(min(m, n))) time, O(1) space.', 'One list empty, all values in one list smaller than the other, duplicates.',
                    'Merge then pick the middle: O(m + n).')),

        chapter('backtracking-problems', 'Problems: Recursion and Backtracking', 'Intermediate',
            p('Backtracking builds candidates step by step and abandons a branch as soon as it cannot succeed. The template: choose, recurse, un-choose. The output is exponential, so these problems have small n; the skill is pruning and avoiding duplicates.'),
            problem('REC-01', 'Every subset of feature flags', 'Medium', 'Backtracking',
                    'Return all subsets of a list of distinct items.', '`[a, b, c]` gives 8 subsets.',
                    ['Each item is either in or out.'], 'Recurse on index i: skip it or take it; or iterate over bitmasks 0..2ⁿ-1.',
                    '''
                    def subsets(items):
                        out, cur = [], []
                        def go(i):
                            if i == len(items):
                                out.append(cur[:]); return
                            go(i + 1)                          # leave items[i] out
                            cur.append(items[i]); go(i + 1); cur.pop()   # take it, then undo
                        go(0)
                        return out

                    res = subsets(["a", "b", "c"])
                    assert len(res) == 8 and [] in res and ["a", "b", "c"] in res and subsets([]) == [[]]
                    print(res)
                    ''', 'O(n·2ⁿ) time and output.', 'Empty input.'),
            problem('REC-02', 'All orders of three jobs', 'Medium', 'Backtracking with a used set',
                    'Return all permutations of a list that may contain duplicates, without repeating a permutation.', '`[1, 1, 2]` gives `[[1,1,2],[1,2,1],[2,1,1]]`.',
                    ['Sort first so equal values are adjacent.', 'Skip a value equal to the previous one if the previous one is not used in this branch.'],
                    'Sort, track used positions, and skip duplicates at the same depth.',
                    '''
                    def unique_perms(nums):
                        nums, out, cur, used = sorted(nums), [], [], [False] * len(nums)
                        def go():
                            if len(cur) == len(nums):
                                out.append(cur[:]); return
                            for i, x in enumerate(nums):
                                if used[i] or (i and x == nums[i - 1] and not used[i - 1]):
                                    continue
                                used[i] = True; cur.append(x); go(); cur.pop(); used[i] = False
                        go()
                        return out

                    assert unique_perms([1, 1, 2]) == [[1, 1, 2], [1, 2, 1], [2, 1, 1]]
                    assert len(unique_perms([1, 2, 3])) == 6 and unique_perms([]) == [[]]
                    print(unique_perms([1, 1, 2]))
                    ''', 'O(n·n!) worst case.', 'All equal values (one result).'),
            problem('REC-03', 'Combinations of node sizes that hit a target', 'Medium', 'Backtracking with pruning',
                    'Given distinct positive sizes, return every combination (sizes reusable, order ignored) summing to a target.', '`[2, 3, 6, 7]`, target 7 gives `[[2,2,3],[7]]`.',
                    ['Only move forward through the sizes to avoid reordered duplicates.', 'Stop when the remainder goes negative.'],
                    'Sort; recurse with a start index and remaining total; break the loop once a size exceeds the remainder.',
                    '''
                    def combos(sizes, target):
                        sizes, out, cur = sorted(sizes), [], []
                        def go(start, rem):
                            if rem == 0:
                                out.append(cur[:]); return
                            for i in range(start, len(sizes)):
                                if sizes[i] > rem:
                                    break                        # sorted: nothing later fits either
                                cur.append(sizes[i]); go(i, rem - sizes[i]); cur.pop()
                        go(0, target)
                        return out

                    assert combos([2, 3, 6, 7], 7) == [[2, 2, 3], [7]] and combos([2], 1) == [] and combos([3], 0) == [[]]
                    print(combos([2, 3, 5], 8))
                    ''', 'Exponential in target / smallest size; pruning cuts most branches.', 'Target 0, no solution.'),
            problem('REC-04', 'Place n non-attacking queens', 'Hard', 'Backtracking with sets',
                    'Count the ways to place n queens on an n×n board so none attack each other.', 'n = 8 gives 92.',
                    ['One queen per row.', 'Track used columns and both diagonals (r - c and r + c).'],
                    'Row by row; keep three sets for O(1) conflict checks.',
                    '''
                    def n_queens(n):
                        cols, d1, d2 = set(), set(), set()
                        def place(r):
                            if r == n:
                                return 1
                            total = 0
                            for c in range(n):
                                if c in cols or r - c in d1 or r + c in d2:
                                    continue
                                cols.add(c); d1.add(r - c); d2.add(r + c)
                                total += place(r + 1)
                                cols.remove(c); d1.remove(r - c); d2.remove(r + c)
                            return total
                        return place(0)

                    assert [n_queens(n) for n in range(1, 9)] == [1, 0, 0, 2, 10, 4, 40, 92]
                    print("solutions for n = 8:", n_queens(8))
                    ''', 'Below O(n!) thanks to pruning; O(n) space.', 'n = 2 and 3 have no solution.'),
            problem('REC-05', 'Generate valid bracket strings', 'Medium', 'Backtracking with counts',
                    'Return all balanced strings of n pairs of brackets.', 'n = 3 gives 5 strings.',
                    ['Add "(" while opens < n; add ")" while closes < opens.'], 'The two counters keep every prefix valid, so no string needs checking at the end.',
                    '''
                    def brackets(n):
                        out = []
                        def go(s, opens, closes):
                            if len(s) == 2 * n:
                                out.append(s); return
                            if opens < n:
                                go(s + "(", opens + 1, closes)
                            if closes < opens:
                                go(s + ")", opens, closes + 1)
                        go("", 0, 0)
                        return out

                    assert brackets(3) == ["((()))", "(()())", "(())()", "()(())", "()()()"] and brackets(0) == [""]
                    assert [len(brackets(n)) for n in range(1, 7)] == [1, 2, 5, 14, 42, 132]     # Catalan numbers
                    print(brackets(3))
                    ''', 'O(Catalan(n)·n).', 'n = 0.')),

        chapter('tree-graph-problems', 'Problems: More Trees and Graphs', 'Advanced',
            problem('TRE-03', 'Best path through a cost tree', 'Hard', 'Post-order DFS',
                    'Each node has a value (possibly negative). A path goes between any two nodes along edges. Return the maximum path sum.', 'Tree -10(9, 20(15, 7)) gives 42 (15 + 20 + 7).',
                    ['At each node: best downward path = value + max(0, best child path).', 'A path through the node uses both sides; update a global best.'],
                    'Post-order traversal returning the best downward gain, clamped at 0, while tracking the best two-sided path.',
                    '''
                    class N:
                        def __init__(self, v, l=None, r=None):
                            self.v, self.l, self.r = v, l, r

                    def max_path(root):
                        best, gain, stack = float("-inf"), {None: 0}, [(root, False)]
                        while stack:                                   # iterative post-order
                            node, seen = stack.pop()
                            if node is None:
                                continue
                            if not seen:
                                stack += [(node, True), (node.r, False), (node.l, False)]
                            else:
                                left, right = max(gain[node.l], 0), max(gain[node.r], 0)
                                best = max(best, node.v + left + right)
                                gain[node] = node.v + max(left, right)
                        return best

                    assert max_path(N(-10, N(9), N(20, N(15), N(7)))) == 42
                    assert max_path(N(-3)) == -3 and max_path(N(2, N(-1), N(3))) == 5
                    print(max_path(N(-10, N(9), N(20, N(15), N(7)))))
                    ''', 'O(n) time, O(n) space.', 'All negative values (answer is the largest single node).'),
            problem('TRE-04', 'Is this index tree a valid BST?', 'Medium', 'DFS with bounds',
                    'Return whether a binary tree satisfies left < node < right for every subtree (not just children).', '5(1, 4(3, 6)) is not valid: 4 is in the right subtree of 5.',
                    ['Checking only children misses deeper violations.', 'Pass down an allowed (low, high) range.'],
                    'DFS carrying open bounds; or check that the in-order traversal is strictly increasing.',
                    '''
                    class N:
                        def __init__(self, v, l=None, r=None):
                            self.v, self.l, self.r = v, l, r

                    def valid_bst(root):
                        stack = [(root, float("-inf"), float("inf"))]
                        while stack:
                            n, lo, hi = stack.pop()
                            if n is None:
                                continue
                            if not lo < n.v < hi:
                                return False
                            stack += [(n.l, lo, n.v), (n.r, n.v, hi)]
                        return True

                    assert valid_bst(N(2, N(1), N(3))) and not valid_bst(N(5, N(1), N(4, N(3), N(6))))
                    assert not valid_bst(N(5, N(4), N(6, N(3), N(7)))) and valid_bst(None) and not valid_bst(N(1, N(1)))
                    print(valid_bst(N(2, N(1), N(3))))
                    ''', 'O(n) time, O(h) space.', 'Duplicates (invalid under strict ordering), deep violations.'),
            problem('TRE-05', 'Lineage by level', 'Medium', 'BFS',
                    'Return the node values of a tree level by level.', '3(9, 20(15, 7)) gives `[[3], [9, 20], [15, 7]]`.',
                    ['Process the queue one level at a time.'], 'BFS; the queue length at the start of each level is the level size.',
                    '''
                    from collections import deque

                    class N:
                        def __init__(self, v, kids=()):
                            self.v, self.kids = v, list(kids)

                    def levels(root):
                        out, q = [], deque([root] if root else [])
                        while q:
                            out.append([n.v for n in q])
                            for _ in range(len(q)):
                                q.extend(q.popleft().kids)
                        return out

                    assert levels(N(3, [N(9), N(20, [N(15), N(7)])])) == [[3], [9, 20], [15, 7]] and levels(None) == []
                    print(levels(N("raw", [N("stg_a"), N("stg_b", [N("mart")])])))
                    ''', 'O(n) time and space.', 'Empty tree; works for any number of children.'),
            problem('GRF-04', 'How many isolated clusters?', 'Medium', 'Union-find',
                    'Given n servers and undirected links, return the number of connected groups.', 'n = 5, links `[(0,1),(1,2),(3,4)]` gives 2.',
                    ['Each union that merges two groups reduces the count by one.'], 'Union-find with path halving and union by size; start with n groups.',
                    '''
                    def groups(n, links):
                        parent, size, count = list(range(n)), [1] * n, n
                        def find(x):
                            while parent[x] != x:
                                parent[x] = parent[parent[x]]; x = parent[x]
                            return x
                        for a, b in links:
                            ra, rb = find(a), find(b)
                            if ra != rb:
                                if size[ra] < size[rb]:
                                    ra, rb = rb, ra
                                parent[rb] = ra; size[ra] += size[rb]; count -= 1
                        return count

                    assert groups(5, [(0, 1), (1, 2), (3, 4)]) == 2 and groups(3, []) == 3 and groups(2, [(0, 1), (1, 0)]) == 1
                    print(groups(5, [(0, 1), (1, 2), (3, 4)]))
                    ''', 'O((n + e)·α(n)) time, O(n) space.', 'Duplicate links, self-links, no links.', 'BFS or DFS over an adjacency list is also O(n + e).'),
            problem('GRF-05', 'Count land regions on a sensor grid', 'Medium', 'Grid BFS',
                    'Given a grid of "1" (land) and "0" (water), count islands of horizontally or vertically connected land.',
                    'A 4×5 grid with three separate land blocks gives 3.',
                    ['Each unvisited land cell starts a new island.', 'Flood-fill it so it is not counted again.'],
                    'Scan cells; BFS from each unvisited land cell, marking visited cells.',
                    '''
                    from collections import deque

                    def islands(grid):
                        rows, cols = len(grid), len(grid[0]) if grid else 0
                        seen, count = set(), 0
                        for r in range(rows):
                            for c in range(cols):
                                if grid[r][c] == "1" and (r, c) not in seen:
                                    count += 1
                                    q = deque([(r, c)]); seen.add((r, c))
                                    while q:
                                        y, x = q.popleft()
                                        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                                            if 0 <= ny < rows and 0 <= nx < cols and grid[ny][nx] == "1" and (ny, nx) not in seen:
                                                seen.add((ny, nx)); q.append((ny, nx))
                        return count

                    g = ["11000", "11000", "00100", "00011"]
                    assert islands(g) == 3 and islands([]) == 0 and islands(["0"]) == 0 and islands(["1"]) == 1
                    print(islands(g))
                    ''', 'O(rows·cols) time and space.', 'Empty grid, diagonal neighbours (not connected).'),
            problem('GRF-06', 'Cheapest way to connect all data centres', 'Hard', 'Minimum spanning tree (Kruskal)',
                    'Given n sites and candidate links with costs, return the minimum total cost to connect all sites, or -1 if impossible.',
                    '4 sites, links `[(0,1,1),(1,2,4),(0,2,3),(2,3,2)]` gives 6.',
                    ['Take the cheapest links first, skipping any that would form a cycle.', 'Union-find detects cycles.'],
                    "Kruskal's algorithm: sort edges by cost, union endpoints when they are in different groups, stop at n - 1 edges.",
                    '''
                    def connect_cost(n, links):
                        parent = list(range(n))
                        def find(x):
                            while parent[x] != x:
                                parent[x] = parent[parent[x]]; x = parent[x]
                            return x
                        total = used = 0
                        for a, b, cost in sorted(links, key=lambda e: e[2]):
                            ra, rb = find(a), find(b)
                            if ra != rb:
                                parent[ra] = rb; total += cost; used += 1
                        return total if used == n - 1 else -1

                    assert connect_cost(4, [(0, 1, 1), (1, 2, 4), (0, 2, 3), (2, 3, 2)]) == 6
                    assert connect_cost(3, [(0, 1, 5)]) == -1 and connect_cost(1, []) == 0
                    print(connect_cost(4, [(0, 1, 1), (1, 2, 4), (0, 2, 3), (2, 3, 2)]))
                    ''', 'O(E log E) time, O(n) space.', 'Disconnected sites, a single site.', "Prim's algorithm with a heap: O(E log V).")),

        chapter('dp-problems', 'Problems: More Dynamic Programming', 'Advanced',
            problem('DP-04', 'Fewest coins for a payout', 'Medium', 'Unbounded knapsack',
                    'Return the fewest coins (unlimited of each denomination) that make the amount, or -1.', '`[1, 2, 5]`, 11 gives 3.',
                    ['best[x] = 1 + min(best[x - c]).', 'Why does greedy fail for `[1, 3, 4]` and 6?'],
                    'Bottom-up table over amounts 0..amount.',
                    '''
                    def fewest_coins(coins, amount):
                        INF = amount + 1
                        best = [0] + [INF] * amount
                        for x in range(1, amount + 1):
                            for c in coins:
                                if c <= x and best[x - c] + 1 < best[x]:
                                    best[x] = best[x - c] + 1
                        return best[amount] if best[amount] < INF else -1

                    assert fewest_coins([1, 2, 5], 11) == 3 and fewest_coins([1, 3, 4], 6) == 2 and fewest_coins([2], 3) == -1
                    assert fewest_coins([7], 0) == 0
                    print(fewest_coins([1, 2, 5], 11), "| greedy would use 3 coins for 6 with [1, 3, 4] (4+1+1), DP uses", fewest_coins([1, 3, 4], 6))
                    ''', 'O(amount·coins) time, O(amount) space.', 'Amount 0, impossible amounts.'),
            problem('DP-05', 'Number of ways to make a payout', 'Medium', 'Counting DP',
                    'Count the combinations (order ignored) of coins that make the amount.', '`[1, 2, 5]`, 5 gives 4.',
                    ['Loop over coins in the outer loop so each combination is counted once.'], '`ways[x] += ways[x - c]` with coins outer, amounts inner.',
                    '''
                    def ways(coins, amount):
                        w = [1] + [0] * amount
                        for c in coins:
                            for x in range(c, amount + 1):
                                w[x] += w[x - c]
                        return w[amount]

                    assert ways([1, 2, 5], 5) == 4 and ways([2], 3) == 0 and ways([3], 0) == 1
                    print(ways([1, 2, 5], 5))
                    ''', 'O(amount·coins) time, O(amount) space.', 'Swapping the loops counts ordered sequences instead (a common bug).'),
            problem('DP-06', 'Pick non-adjacent maintenance slots', 'Easy', '1-D DP',
                    'Each slot has a value; you cannot take two adjacent slots. Return the maximum total.', '`[2, 7, 9, 3, 1]` gives 12 (2 + 9 + 1).',
                    ['best(i) = max(best(i-1), best(i-2) + v[i]).'], 'Two rolling variables.',
                    '''
                    def best_slots(values):
                        take = skip = 0
                        for v in values:
                            take, skip = skip + v, max(take, skip)
                        return max(take, skip)

                    assert best_slots([2, 7, 9, 3, 1]) == 12 and best_slots([]) == 0 and best_slots([5]) == 5
                    print(best_slots([2, 7, 9, 3, 1]))
                    ''', 'O(n) time, O(1) space.', 'Empty, single slot.'),
            problem('DP-07', 'Grid paths around blocked cells', 'Medium', '2-D DP',
                    'Count paths from the top-left to the bottom-right of a grid moving only right or down, avoiding blocked cells ("#").', 'A 3×3 grid with the centre blocked gives 2.',
                    ['paths(r, c) = paths(r-1, c) + paths(r, c-1), or 0 if blocked.'], 'One row of counts, updated left to right.',
                    '''
                    def paths(grid):
                        if not grid or grid[0][0] == "#":
                            return 0
                        row = [0] * len(grid[0])
                        row[0] = 1
                        for r in grid:
                            for c, cell in enumerate(r):
                                if cell == "#":
                                    row[c] = 0
                                elif c:
                                    row[c] += row[c - 1]
                        return row[-1]

                    assert paths(["...", ".#.", "..."]) == 2 and paths(["..", ".."]) == 2 and paths(["#"]) == 0
                    assert paths(["." * 10] * 10) == 48620
                    print(paths(["...", ".#.", "..."]))
                    ''', 'O(rows·cols) time, O(cols) space.', 'Blocked start or end, a single cell.'),
            problem('DP-08', 'Longest rising streak of daily metrics (not necessarily consecutive)', 'Medium', 'Patience sorting',
                    'Return the length of the longest strictly increasing subsequence.', '`[10, 9, 2, 5, 3, 7, 101, 18]` gives 4.',
                    ['O(n²): best ending at each index.', 'O(n log n): keep the smallest possible tail for each length and binary search it.'],
                    '`tails[k]` is the smallest tail of an increasing subsequence of length k + 1; replace with `bisect_left`.',
                    '''
                    from bisect import bisect_left

                    def lis(nums):
                        tails = []
                        for x in nums:
                            i = bisect_left(tails, x)
                            if i == len(tails):
                                tails.append(x)
                            else:
                                tails[i] = x
                        return len(tails)

                    def lis_quadratic(nums):
                        best = [1] * len(nums)
                        for i in range(len(nums)):
                            for j in range(i):
                                if nums[j] < nums[i]:
                                    best[i] = max(best[i], best[j] + 1)
                        return max(best, default=0)

                    import random
                    rng = random.Random(1)
                    for _ in range(200):
                        xs = [rng.randint(0, 9) for _ in range(rng.randint(0, 12))]
                        assert lis(xs) == lis_quadratic(xs)
                    print(lis([10, 9, 2, 5, 3, 7, 101, 18]))
                    ''', 'O(n log n) time, O(n) space.', 'Duplicates (strictly increasing ignores them), empty input.', 'O(n²) DP shown as the checker.'),
            problem('DP-09', 'Edits between two column names', 'Medium', 'Edit distance',
                    'Return the minimum inserts, deletes and substitutions to turn one string into another.', '`"horse"` to `"ros"` gives 3.',
                    ['d[i][j] for prefixes; three moves into each cell.'], 'Two rolling rows.',
                    '''
                    def edits(a, b):
                        prev = list(range(len(b) + 1))
                        for i, x in enumerate(a, 1):
                            cur = [i]
                            for j, y in enumerate(b, 1):
                                cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
                            prev = cur
                        return prev[-1]

                    assert edits("horse", "ros") == 3 and edits("intention", "execution") == 5 and edits("", "") == 0
                    print(edits("cust_id", "customer_id"))
                    ''', 'O(m·n) time, O(n) space.', 'Empty strings.')),
    ]
