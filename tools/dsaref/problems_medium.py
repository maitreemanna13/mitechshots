"""Medium problems, set A (36) for the FAANG Coding track. Original statements; solutions run at build time,
most of them also checked against a brute-force version on random inputs."""
from dsaref.kit import chapter, p, problem
from dsaref.problems_easy import LIST_NODE, TREE_NODE


def chapters():
    return [
        chapter('medium-arrays-strings', 'Problems: Medium Arrays, Strings and Windows', 'Intermediate',
            p('Medium problems are the core of most coding rounds: 20 to 30 minutes each including tests. Where a solution has a simple slow version, the tests below compare the two on hundreds of random inputs, which is the fastest way to find your own bugs too.'),
            problem('ARR-19', 'The widest coolant tray between two racks', 'Medium', 'Two pointers from both ends',
                    'Racks of given heights stand in a row. A tray between racks i and j holds (j − i) × the lower of the two heights. Return the largest amount any tray can hold.', '`[1, 8, 6, 2, 5, 4, 8, 3, 7]` gives 49 (racks 1 and 8: width 7 × height 7).',
                    ['Start with the widest pair.', 'Moving the taller side inwards can never help.'], 'Two pointers at the ends; record the area, then move the shorter side inwards.',
                    '''
                    import random

                    def most_water(heights):
                        i, j, best = 0, len(heights) - 1, 0
                        while i < j:
                            best = max(best, (j - i) * min(heights[i], heights[j]))
                            if heights[i] < heights[j]:
                                i += 1
                            else:
                                j -= 1
                        return best

                    def brute(h):
                        return max(((j - i) * min(h[i], h[j]) for i in range(len(h)) for j in range(i + 1, len(h))), default=0)

                    rng = random.Random(1)
                    assert most_water([1, 8, 6, 2, 5, 4, 8, 3, 7]) == 49 and most_water([1]) == 0
                    assert all(most_water(h) == brute(h) for h in ([rng.randrange(10) for _ in range(rng.randrange(12))] for _ in range(300)))
                    print(most_water([1, 8, 6, 2, 5, 4, 8, 3, 7]))
                    ''', 'O(n) time, O(1) space.', 'Fewer than two racks, equal heights.', 'Every pair: O(n²).'),
            problem('ARR-20', 'The next job order to test', 'Medium', 'Next permutation',
                    'Job orders are tested in lexicographic order. Given the current order, rearrange it in place into the next order; after the last order, wrap to the first (ascending).', '`[1, 2, 3]` becomes `[1, 3, 2]`; `[3, 2, 1]` becomes `[1, 2, 3]`.',
                    ['Find the rightmost position that can still increase.', 'Swap it with the smallest larger value to its right, then make the tail ascending.'],
                    'Scan from the right for the first i with xs[i] < xs[i + 1]; swap xs[i] with the rightmost larger value; reverse the suffix after i.',
                    '''
                    from itertools import permutations

                    def next_order(xs):
                        i = len(xs) - 2
                        while i >= 0 and xs[i] >= xs[i + 1]:
                            i -= 1
                        if i >= 0:
                            j = len(xs) - 1
                            while xs[j] <= xs[i]:
                                j -= 1
                            xs[i], xs[j] = xs[j], xs[i]
                        xs[i + 1:] = reversed(xs[i + 1:])
                        return xs

                    orders = sorted(set(permutations([1, 1, 2, 3])))          # duplicates included
                    current, seen = list(orders[0]), [orders[0]]
                    for _ in range(len(orders) - 1):
                        seen.append(tuple(next_order(current)))
                    assert seen == orders and next_order([3, 2, 1]) == [1, 2, 3] and next_order([]) == []
                    print(next_order([1, 2, 3]), f"| walked all {len(orders)} orders of [1, 1, 2, 3] in sequence")
                    ''', 'O(n) time, O(1) space.', 'Duplicates (use ≥ and ≤ in the scans), the last order, length 0 or 1.', 'Generate all orders and find the next one: O(n!·n).'),
            problem('ARR-21', 'Sort statuses in one pass', 'Medium', 'Three-way partition (Dutch national flag)',
                    'Sort a list of statuses so all "fail" come first, then "warn", then "ok", in one pass and in place.', '`["ok", "fail", "warn", "fail", "ok"]` gives `["fail", "fail", "warn", "ok", "ok"]`.',
                    ['Keep three regions: done-low, unknown, done-high.'], 'Pointers lo, mid, hi: a "fail" swaps to lo, an "ok" swaps to hi (do not advance mid), a "warn" just advances mid.',
                    '''
                    import random

                    RANK = {"fail": 0, "warn": 1, "ok": 2}

                    def sort_statuses(xs):
                        lo, mid, hi = 0, 0, len(xs) - 1
                        while mid <= hi:
                            r = RANK[xs[mid]]
                            if r == 0:
                                xs[lo], xs[mid] = xs[mid], xs[lo]
                                lo, mid = lo + 1, mid + 1
                            elif r == 1:
                                mid += 1
                            else:
                                xs[mid], xs[hi] = xs[hi], xs[mid]
                                hi -= 1                                   # the swapped-in value is unchecked
                        return xs

                    rng = random.Random(2)
                    for _ in range(300):
                        xs = rng.choices(list(RANK), k=rng.randrange(10))
                        assert sort_statuses(list(xs)) == sorted(xs, key=RANK.get)
                    print(sort_statuses(["ok", "fail", "warn", "fail", "ok"]))
                    ''', 'O(n) time, O(1) space.', 'Empty, all one status.', 'Counting sort in two passes; or `sorted(key=...)`: O(n log n).'),
            problem('ARR-22', 'Add a maintenance window to a sorted schedule', 'Medium', 'Interval merging in one pass',
                    'Windows are sorted, non-overlapping and closed `[start, end]`. Insert a new window, merging any it overlaps or touches.', '`[(1, 2), (3, 5), (6, 7), (8, 10), (12, 16)]` plus `(4, 8)` gives `[(1, 2), (3, 10), (12, 16)]`.',
                    ['Three phases: windows entirely before, overlapping, entirely after.'], 'Copy windows ending before the new start, absorb windows starting before the new end, copy the rest.',
                    '''
                    def insert(windows, new):
                        out, (s, e), i = [], new, 0
                        while i < len(windows) and windows[i][1] < s:
                            out.append(windows[i])
                            i += 1
                        while i < len(windows) and windows[i][0] <= e:
                            s, e = min(s, windows[i][0]), max(e, windows[i][1])
                            i += 1
                        return out + [(s, e)] + windows[i:]

                    assert insert([(1, 3), (6, 9)], (2, 5)) == [(1, 5), (6, 9)]
                    assert insert([(1, 2), (3, 5), (6, 7), (8, 10), (12, 16)], (4, 8)) == [(1, 2), (3, 10), (12, 16)]
                    assert insert([], (4, 5)) == [(4, 5)] and insert([(1, 2)], (3, 4)) == [(1, 2), (3, 4)] and insert([(1, 2)], (2, 4)) == [(1, 4)]
                    print(insert([(1, 2), (3, 5), (6, 7), (8, 10), (12, 16)], (4, 8)))
                    ''', 'O(n) time.', 'Empty schedule, new window before all or after all, touching windows.', 'Append and re-run a full merge: O(n log n).'),
            problem('ARR-23', 'Fewest workers for scheduled jobs', 'Medium', 'Min-heap of end times (or sweep line)',
                    'Jobs have half-open time ranges `[start, end)`. Return the minimum number of workers so no worker runs two jobs at once.', '`[(0, 30), (5, 10), (15, 20)]` gives 2.',
                    ['The answer is the maximum number of jobs running at the same moment.'], 'Sort by start; a heap holds end times of running jobs; reuse a worker whose job ended by the new start.',
                    '''
                    import heapq, random

                    def min_workers(jobs):
                        ends = []
                        for start, end in sorted(jobs):
                            if ends and ends[0] <= start:
                                heapq.heapreplace(ends, end)              # reuse the worker that finished first
                            else:
                                heapq.heappush(ends, end)
                        return len(ends)

                    def sweep(jobs):                                       # +1 at a start, -1 at an end; ends sort first
                        level = peak = 0
                        for _, delta in sorted([(s, 1) for s, _ in jobs] + [(e, -1) for _, e in jobs]):
                            level += delta
                            peak = max(peak, level)
                        return peak

                    rng = random.Random(3)
                    assert min_workers([(0, 30), (5, 10), (15, 20)]) == 2 and min_workers([(1, 5), (5, 10)]) == 1 and min_workers([]) == 0
                    for _ in range(300):
                        jobs = [(s, s + rng.randrange(1, 6)) for s in (rng.randrange(20) for _ in range(rng.randrange(8)))]
                        assert min_workers(jobs) == sweep(jobs)
                    print(min_workers([(0, 30), (5, 10), (15, 20)]))
                    ''', 'O(n log n) time, O(n) space.', 'A job ending exactly when another starts needs no extra worker (half-open ranges).', 'For each job, count overlaps with all others: O(n²).'),
            problem('ARR-24', 'Read a rack layout in spiral order', 'Medium', 'Shrinking boundaries',
                    'Return the cells of an m × n grid in clockwise spiral order starting at the top-left.', '`[[1, 2, 3], [4, 5, 6], [7, 8, 9]]` gives `[1, 2, 3, 6, 9, 8, 7, 4, 5]`.',
                    ['Track four boundaries and shrink one after each side.', 'Guard the bottom and left passes for single rows or columns.'],
                    'Walk top row, right column, bottom row (if rows remain), left column (if columns remain), shrinking the boundaries each time.',
                    '''
                    def spiral(grid):
                        out = []
                        top, bottom, left, right = 0, len(grid) - 1, 0, (len(grid[0]) - 1 if grid else -1)
                        while top <= bottom and left <= right:
                            out += [grid[top][c] for c in range(left, right + 1)]
                            top += 1
                            out += [grid[r][right] for r in range(top, bottom + 1)]
                            right -= 1
                            if top <= bottom:
                                out += [grid[bottom][c] for c in range(right, left - 1, -1)]
                                bottom -= 1
                            if left <= right:
                                out += [grid[r][left] for r in range(bottom, top - 1, -1)]
                                left += 1
                        return out

                    assert spiral([[1, 2, 3], [4, 5, 6], [7, 8, 9]]) == [1, 2, 3, 6, 9, 8, 7, 4, 5]
                    assert spiral([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]) == [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]
                    assert spiral([]) == [] and spiral([[1], [2], [3]]) == [1, 2, 3] and spiral([[1, 2]]) == [1, 2]
                    print(spiral([[1, 2, 3], [4, 5, 6], [7, 8, 9]]))
                    ''', 'O(m·n) time.', 'Single row, single column, empty grid: the usual source of duplicated cells.', 'Simulate with direction changes and a visited set: same time, O(m·n) extra space.'),
            problem('ARR-25', 'Rotate a tile grid 90 degrees in place', 'Medium', 'Transpose then reverse',
                    'Rotate an n × n grid 90 degrees clockwise without allocating another grid.', '`[[1, 2, 3], [4, 5, 6], [7, 8, 9]]` becomes `[[7, 4, 1], [8, 5, 2], [9, 6, 3]]`.',
                    ['A clockwise rotation is a transpose followed by reversing each row.'], 'Swap across the main diagonal, then reverse every row.',
                    '''
                    import random

                    def rotate(m):
                        n = len(m)
                        for i in range(n):
                            for j in range(i + 1, n):
                                m[i][j], m[j][i] = m[j][i], m[i][j]
                        for row in m:
                            row.reverse()
                        return m

                    rng = random.Random(4)
                    for n in range(6):
                        grid = [[rng.randrange(100) for _ in range(n)] for _ in range(n)]
                        expected = [list(r) for r in zip(*grid[::-1])]
                        assert rotate([row[:] for row in grid]) == expected
                    print(rotate([[1, 2, 3], [4, 5, 6], [7, 8, 9]]))
                    ''', 'O(n²) time, O(1) extra space.', '0 × 0 and 1 × 1 grids.', '`[list(r) for r in zip(*m[::-1])]` is one line but allocates a new grid.'),
            problem('WIN-06', 'Longest stable status run with k corrections', 'Medium', 'Variable sliding window + counts',
                    'A status string has one letter per minute. You may correct up to k letters. Return the longest window that can be made all the same letter.', '`"AABABBA"` with k = 1 gives 4.',
                    ['A window is fixable if its length minus its most common letter count ≤ k.', 'The best count never needs to decrease for the answer to stay correct.'],
                    'Grow the window; shrink from the left while length − max count > k. Keeping a stale max count only delays shrinking and cannot produce a wrong maximum.',
                    '''
                    import random
                    from collections import Counter

                    def longest_with_k_changes(s, k):
                        counts, left, top, best = Counter(), 0, 0, 0
                        for right, ch in enumerate(s):
                            counts[ch] += 1
                            top = max(top, counts[ch])
                            while right - left + 1 - top > k:
                                counts[s[left]] -= 1
                                left += 1
                            best = max(best, right - left + 1)
                        return best

                    def brute(s, k):
                        return max((j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1)
                                    if (j - i) - max(Counter(s[i:j]).values()) <= k), default=0)

                    rng = random.Random(5)
                    assert longest_with_k_changes("AABABBA", 1) == 4 and longest_with_k_changes("", 2) == 0
                    for _ in range(300):
                        s, k = "".join(rng.choices("ABC", k=rng.randrange(10))), rng.randrange(3)
                        assert longest_with_k_changes(s, k) == brute(s, k)
                    print(longest_with_k_changes("AABABBA", 1))
                    ''', 'O(n) time, O(alphabet) space.', 'k ≥ length, empty string.', 'Check every window: O(n²·alphabet).'),
            problem('WIN-07', 'Windows with exactly these event counts', 'Medium', 'Fixed sliding window + counts',
                    'Return every start index where a window of the log contains exactly the pattern\'s events, in any order.', 'Log `"cbaebabacd"` and pattern `"abc"` give `[0, 6]`.',
                    ['The window length is fixed: the pattern length.', 'Add the new event and remove the one leaving.'], 'Slide a window of size m, maintaining counts; compare with the pattern counts at each step.',
                    '''
                    from collections import Counter

                    def matching_windows(log, pattern):
                        need, have, out, m = Counter(pattern), Counter(), [], len(pattern)
                        for i, ch in enumerate(log):
                            have[ch] += 1
                            if i >= m:
                                gone = log[i - m]
                                have[gone] -= 1
                                if have[gone] == 0:
                                    del have[gone]                         # keep zero counts out of the comparison
                            if have == need:
                                out.append(i - m + 1)
                        return out

                    brute = lambda log, pat: [i for i in range(len(log) - len(pat) + 1) if Counter(log[i:i + len(pat)]) == Counter(pat)]
                    assert matching_windows("cbaebabacd", "abc") == [0, 6] and matching_windows("abab", "ab") == [0, 1, 2]
                    assert matching_windows("aaaa", "ab") == [] == brute("aaaa", "ab") and matching_windows("cbaebabacd", "abc") == brute("cbaebabacd", "abc")
                    print(matching_windows("cbaebabacd", "abc"))
                    ''', 'O(n · alphabet) time (O(n) with a "matched letters" counter).', 'Pattern longer than the log; repeated letters in the pattern.', 'Count every window from scratch: O(n·m).'),
            problem('WIN-08', 'Longest success run if k failures are forgiven', 'Medium', 'Variable sliding window',
                    'Results are 1 (success) or 0 (failure). Up to k failures may be forgiven. Return the longest run that is all successes after forgiving.', '`[1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 0]` with k = 2 gives 6.',
                    ['Keep a window with at most k zeros.'], 'Extend right; while the window has more than k zeros, move left forward.',
                    '''
                    import random

                    def longest_with_k_forgiven(results, k):
                        left = zeros = best = 0
                        for right, ok in enumerate(results):
                            zeros += ok == 0
                            while zeros > k:
                                zeros -= results[left] == 0
                                left += 1
                            best = max(best, right - left + 1)
                        return best

                    brute = lambda r, k: max((j - i for i in range(len(r)) for j in range(i + 1, len(r) + 1) if r[i:j].count(0) <= k), default=0)
                    rng = random.Random(6)
                    assert longest_with_k_forgiven([1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 0], 2) == 6 and longest_with_k_forgiven([0, 0], 0) == 0
                    assert all(longest_with_k_forgiven(r, k) == brute(r, k) for r, k in
                               (([rng.randrange(2) for _ in range(rng.randrange(12))], rng.randrange(3)) for _ in range(300)))
                    print(longest_with_k_forgiven([1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 0], 2))
                    ''', 'O(n) time, O(1) space.', 'k = 0 (the ARR-17 problem), k larger than the number of zeros.', 'Every window: O(n²).'),
            problem('STR-11', 'Expand a compressed template', 'Medium', 'Stack of partial results',
                    'Templates use `k[text]` to repeat text k times, and repeats can nest. Expand the template.', '`"3[a2[c]]"` gives `"accaccacc"`.',
                    ['On "[", save the text so far and the count; on "]", repeat and append to the saved text.', 'Counts can have several digits.'],
                    'One pass with a stack of (text before the bracket, repeat count).',
                    '''
                    def expand(s):
                        stack, num, cur = [], 0, ""
                        for ch in s:
                            if ch.isdigit():
                                num = num * 10 + int(ch)
                            elif ch == "[":
                                stack.append((cur, num))
                                cur, num = "", 0
                            elif ch == "]":
                                before, k = stack.pop()
                                cur = before + cur * k
                            else:
                                cur += ch
                        return cur

                    assert expand("3[a2[c]]") == "accaccacc" and expand("2[ab]3[x]y") == "ababxxxy" and expand("10[z]") == "z" * 10 and expand("") == ""
                    print(expand("3[a2[c]]"))
                    ''', 'O(output length) time.', 'Multi-digit counts, nested brackets, text after the last bracket.', 'Recursive descent parsing: same result, uses the call stack.'),
            problem('STR-12', 'Longest mirrored segment in a code', 'Medium', 'Expand around centres',
                    'Return the longest contiguous palindromic substring.', '`"forgeeksskeegfor"` gives `"geeksskeeg"`.',
                    ['Every palindrome has a centre: a character or a gap between two.', 'There are 2n − 1 centres.'],
                    'Expand outwards from each centre while the ends match; keep the longest.',
                    '''
                    import random

                    def longest_palindrome(s):
                        best = (0, 0)
                        for c in range(2 * len(s) - 1):
                            lo, hi = c // 2, (c + 1) // 2
                            while lo >= 0 and hi < len(s) and s[lo] == s[hi]:
                                lo, hi = lo - 1, hi + 1
                            if hi - lo - 1 > best[1] - best[0]:
                                best = (lo + 1, hi)
                        return s[best[0]:best[1]]

                    def brute_len(s):
                        return max((j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1) if s[i:j] == s[i:j][::-1]), default=0)

                    rng = random.Random(7)
                    assert longest_palindrome("forgeeksskeegfor") == "geeksskeeg" and longest_palindrome("") == ""
                    for _ in range(300):
                        s = "".join(rng.choices("ab", k=rng.randrange(12)))
                        got = longest_palindrome(s)
                        assert got == got[::-1] and got in s and len(got) == brute_len(s)
                    print(longest_palindrome("forgeeksskeegfor"))
                    ''', 'O(n²) time, O(1) space.', 'Even-length palindromes (the gap centres), single characters, empty string.', 'Check every substring: O(n³). Manacher\'s algorithm reaches O(n) but is rarely expected.'),
        ),
        chapter('medium-structures', 'Problems: Medium Stacks, Heaps, Lists and Trees', 'Intermediate',
            problem('STK-06', 'Days until a higher load', 'Medium', 'Monotonic stack',
                    'For each day, return how many days until a strictly higher load, or 0 if none.', '`[73, 74, 75, 71, 69, 72, 76, 73]` gives `[1, 1, 4, 2, 1, 1, 0, 0]`.',
                    ['Days still waiting for a higher load form a decreasing stack.'], 'Keep a stack of indexes with decreasing loads; a higher load resolves every lower index it pops.',
                    '''
                    import random

                    def days_until_higher(loads):
                        out, stack = [0] * len(loads), []
                        for i, x in enumerate(loads):
                            while stack and loads[stack[-1]] < x:
                                j = stack.pop()
                                out[j] = i - j
                            stack.append(i)
                        return out

                    def brute(loads):
                        return [next((j - i for j in range(i + 1, len(loads)) if loads[j] > loads[i]), 0) for i in range(len(loads))]

                    rng = random.Random(8)
                    assert days_until_higher([73, 74, 75, 71, 69, 72, 76, 73]) == [1, 1, 4, 2, 1, 1, 0, 0]
                    assert all(days_until_higher(x) == brute(x) for x in ([rng.randrange(6) for _ in range(rng.randrange(12))] for _ in range(300)))
                    print(days_until_higher([73, 74, 75, 71, 69, 72, 76, 73]))
                    ''', 'O(n) time: each index is pushed and popped once.', 'Equal loads do not count as higher.', 'Scan forward from each day: O(n²).'),
            problem('STK-07', 'Normalise a storage path', 'Medium', 'Stack of path segments',
                    'Simplify an absolute path: collapse repeated slashes, drop ".", and let ".." remove the previous segment (never going above the root).', '`"/data//raw/./2026/../2025/"` gives `"/data/raw/2025"`.',
                    ['Split on "/" and process segments left to right.'], 'Push normal segments, pop on "..", ignore empty and ".".',
                    '''
                    def simplify(path):
                        stack = []
                        for part in path.split("/"):
                            if part in ("", "."):
                                continue
                            if part == "..":
                                if stack:
                                    stack.pop()
                            else:
                                stack.append(part)
                        return "/" + "/".join(stack)

                    assert simplify("/data//raw/./2026/../2025/") == "/data/raw/2025" and simplify("/../") == "/" and simplify("/a/b/../../..") == "/"
                    assert simplify("/a/.../b") == "/a/.../b"                      # "..." is an ordinary name
                    print(simplify("/data//raw/./2026/../2025/"))
                    ''', 'O(n) time and space.', '".." at the root, "..." as a real name, trailing slashes.', 'Repeated string replacement of "/./" and "x/../": easy to get wrong and O(n²).'),
            problem('STK-08', 'Evaluate a quota expression with parentheses', 'Medium', 'Stack of saved totals and signs',
                    'Evaluate an expression with non-negative integers, + and −, spaces and parentheses, without using `eval`.', '`"(1 + (4 + 5 + 2) - 3) + (6 + 8)"` gives 23; `"- (3 + 4)"` gives −7.',
                    ['Inside parentheses, start a fresh total; on ")", combine it with the saved total and sign.'], 'Scan once keeping the running total, the current sign and the number being read; push (total, sign) on "(" and pop on ")".',
                    '''
                    import random

                    def evaluate(expr):
                        total, sign, num, stack = 0, 1, 0, []
                        for ch in expr + "+":                              # sentinel flushes the last number
                            if ch.isdigit():
                                num = num * 10 + int(ch)
                            elif ch in "+-":
                                total += sign * num
                                num, sign = 0, (1 if ch == "+" else -1)
                            elif ch == "(":
                                stack.append((total, sign))
                                total, sign = 0, 1
                            elif ch == ")":
                                total += sign * num
                                num = 0
                                outer_total, outer_sign = stack.pop()
                                total = outer_total + outer_sign * total
                        return total

                    def gen(rng, depth=0):
                        if depth > 2 or rng.random() < 0.4:
                            return str(rng.randrange(30))
                        parts = [gen(rng, depth + 1) for _ in range(rng.randrange(2, 4))]
                        s = parts[0] + "".join(rng.choice(["+", "-", " - ", " + "]) + q for q in parts[1:])
                        return f"({s})" if rng.random() < 0.5 else s

                    rng = random.Random(9)
                    assert evaluate("(1 + (4 + 5 + 2) - 3) + (6 + 8)") == 23 and evaluate("- (3 + 4)") == -7 and evaluate("2-(5-6)") == 3
                    for _ in range(300):
                        e = gen(rng)
                        assert evaluate(e) == eval(e), e                    # eval only checks the generated test cases
                    print(evaluate("(1 + (4 + 5 + 2) - 3) + (6 + 8)"))
                    ''', 'O(n) time, O(depth) space.', 'Leading minus, nested parentheses, multi-digit numbers, spaces.', 'Convert to postfix with the shunting-yard algorithm, then evaluate (STK-05): two passes.'),
            problem('HEP-03', 'The k data centres closest to a user', 'Medium', 'Heap selection',
                    'Given data centre coordinates and a user location, return the names of the k nearest centres, nearest first (ties by name).', 'Centres A (1, 3), B (−2, 2), C (5, −1), user at (0, 0), k = 2 gives `["B", "A"]`.',
                    ['Compare squared distances; no square root is needed.', 'Only k items need to be kept.'], '`heapq.nsmallest` keeps a heap of size k: O(n log k).',
                    '''
                    import heapq, random

                    def k_closest(centres, user, k):
                        ux, uy = user
                        key = lambda c: ((c[1] - ux) ** 2 + (c[2] - uy) ** 2, c[0])
                        return [c[0] for c in heapq.nsmallest(k, centres, key=key)]

                    centres = [("A", 1, 3), ("B", -2, 2), ("C", 5, -1)]
                    assert k_closest(centres, (0, 0), 2) == ["B", "A"] and k_closest([], (0, 0), 3) == []
                    rng = random.Random(10)
                    for _ in range(200):
                        cs = [(f"d{i}", rng.randrange(-9, 10), rng.randrange(-9, 10)) for i in range(rng.randrange(10))]
                        k = rng.randrange(1, 5)
                        assert k_closest(cs, (0, 0), k) == [c[0] for c in sorted(cs, key=lambda c: (c[1] ** 2 + c[2] ** 2, c[0]))[:k]]
                    print(k_closest(centres, (0, 0), 2))
                    ''', 'O(n log k) time, O(k) space.', 'k larger than the number of centres, ties.', 'Sort everything: O(n log n). Quickselect gives O(n) average.',
                    follow=[('"Coordinates are latitude and longitude."', 'Use great-circle (haversine) distance, or a spatial index (geohash, k-d tree) when there are many queries.')]),
            problem('HEP-04', 'Minimum time with a cooldown per job type', 'Medium', 'Greedy counting (checked by simulation)',
                    'Jobs of the same type must be at least n time units apart; each job takes one unit and idle units are allowed. Return the minimum total time.', '`["A", "A", "A", "B", "B", "B"]` with n = 2 gives 8 (A B idle A B idle A B).',
                    ['The most frequent type sets a frame of (count − 1) blocks of size n + 1.', 'Other jobs fill the gaps; if they overflow, no idle time is needed.'],
                    'Answer = max(number of jobs, (top − 1)·(n + 1) + number of types with the top count). A heap-based simulation confirms it.',
                    '''
                    import heapq, random
                    from collections import Counter, deque

                    def min_time(jobs, n):
                        counts = list(Counter(jobs).values())
                        if not counts:
                            return 0
                        top = max(counts)
                        return max(len(jobs), (top - 1) * (n + 1) + counts.count(top))

                    def simulate(jobs, n):                                 # always run the most remaining type that is ready
                        heap = [-c for c in Counter(jobs).values()]
                        heapq.heapify(heap)
                        waiting, time = deque(), 0
                        while heap or waiting:
                            time += 1
                            if heap:
                                left = heapq.heappop(heap) + 1
                                if left:
                                    waiting.append((left, time + n))
                            if waiting and waiting[0][1] == time:
                                heapq.heappush(heap, waiting.popleft()[0])
                        return time

                    rng = random.Random(11)
                    assert min_time(list("AAABBB"), 2) == 8 and min_time(list("AAABBB"), 0) == 6 and min_time([], 3) == 0
                    for _ in range(300):
                        jobs, n = rng.choices("ABCD", k=rng.randrange(12)), rng.randrange(4)
                        assert min_time(jobs, n) == simulate(jobs, n)
                    print(min_time(list("AAABBB"), 2))
                    ''', 'O(n) time for the formula; O(n log k) for the simulation.', 'n = 0, a single type, many types with the top count.', 'Search over schedules: exponential.'),
            problem('HEP-05', 'Interleave tenants so none runs twice in a row', 'Medium', 'Greedy with a max-heap',
                    'Reorder jobs so no two adjacent jobs belong to the same tenant, or return None if impossible.', '`["a", "a", "b"]` gives `["a", "b", "a"]`; `["a", "a", "a", "b"]` gives None.',
                    ['Always place the tenant with the most remaining jobs, but not the one just placed.', 'It is impossible when one tenant has more than ⌈n/2⌉ jobs.'],
                    'Pop the most frequent tenant, place it, and hold it out for one step before pushing it back.',
                    '''
                    import heapq, random
                    from collections import Counter

                    def interleave(jobs):
                        heap = [(-c, t) for t, c in Counter(jobs).items()]
                        heapq.heapify(heap)
                        out, held = [], None
                        while heap:
                            c, t = heapq.heappop(heap)
                            out.append(t)
                            if held:
                                heapq.heappush(heap, held)
                            held = (c + 1, t) if c + 1 < 0 else None
                        return None if held else out

                    rng = random.Random(12)
                    assert interleave(["a", "a", "b"]) == ["a", "b", "a"] and interleave(["a", "a", "a", "b"]) is None and interleave([]) == []
                    for _ in range(300):
                        jobs = rng.choices("abc", weights=[5, 2, 1], k=rng.randrange(10))
                        got, possible = interleave(jobs), (max(Counter(jobs).values(), default=0) <= (len(jobs) + 1) // 2)
                        assert (got is not None) == possible
                        if got is not None:
                            assert Counter(got) == Counter(jobs) and all(a != b for a, b in zip(got, got[1:]))
                    print(interleave(["a", "a", "b"]))
                    ''', 'O(n log k) time.', 'Exactly ⌈n/2⌉ of one tenant is still possible; more is not.', 'Try permutations: O(n!).'),
            problem('LST-05', 'Remove the n-th stage from the end', 'Medium', 'Two pointers with a gap',
                    'Remove the n-th node from the end of a linked list in one pass.', '1 → 2 → 3 → 4 → 5 with n = 2 gives 1 → 2 → 3 → 5.',
                    ['Start a second pointer n steps ahead.', 'A dummy node handles removing the head.'], 'Advance fast n steps from a dummy, then move both until fast is at the last node; slow is just before the target.',
                    LIST_NODE + '''
                    def remove_nth_from_end(head, n):
                        dummy = Node(0, head)
                        fast = slow = dummy
                        for _ in range(n):
                            fast = fast.next
                        while fast.next:
                            fast, slow = fast.next, slow.next
                        slow.next = slow.next.next
                        return dummy.next

                    assert to_list(remove_nth_from_end(build([1, 2, 3, 4, 5]), 2)) == [1, 2, 3, 5]
                    assert to_list(remove_nth_from_end(build([1]), 1)) == [] and to_list(remove_nth_from_end(build([1, 2]), 2)) == [2]
                    print(to_list(remove_nth_from_end(build([1, 2, 3, 4, 5]), 2)))
                    ''', 'O(length) time, O(1) space.', 'Removing the head, a one-node list.', 'Count the length first, then walk again: two passes.'),
            problem('LST-06', 'Where does the redirect loop begin?', 'Medium', 'Floyd cycle detection, phase two',
                    'If following the chain loops, return the node where the loop starts; otherwise None. Use O(1) memory.', '1 → 2 → 3 → 4 → 5 → 6 → back to 3 gives the node 3.',
                    ['After fast and slow meet, the distance from the head to the loop start equals the distance from the meeting point to it (modulo the loop length).'],
                    'Detect the meeting point; restart one pointer at the head and move both one step at a time until they meet again.',
                    LIST_NODE + '''
                    def loop_start(head):
                        slow = fast = head
                        while fast and fast.next:
                            slow, fast = slow.next, fast.next.next
                            if slow is fast:
                                slow = head
                                while slow is not fast:
                                    slow, fast = slow.next, fast.next
                                return slow
                        return None

                    def chain_with_loop(values, back_to):
                        head = build(values)
                        nodes, node = [], head
                        while node:
                            nodes.append(node)
                            node = node.next
                        nodes[-1].next = nodes[back_to]
                        return head

                    assert loop_start(chain_with_loop([1, 2, 3, 4, 5, 6], 2)).val == 3
                    assert loop_start(chain_with_loop([7], 0)).val == 7 and loop_start(build([1, 2, 3])) is None
                    assert all(loop_start(chain_with_loop(list(range(10)), k)).val == k for k in range(10))
                    print(loop_start(chain_with_loop([1, 2, 3, 4, 5, 6], 2)).val)
                    ''', 'O(n) time, O(1) space.', 'Loop back to the head, self-loop, no loop.', 'A set of visited nodes: the first repeat is the start, O(n) memory.'),
            problem('TRE-10', 'The k-th smallest key in an index', 'Medium', 'Iterative in-order traversal',
                    'Return the k-th smallest key in a binary search tree.', 'Keys inserted 5, 3, 6, 2, 4, 1 with k = 3 give 3.',
                    ['In-order traversal of a BST visits keys in sorted order.', 'Stop after k visits.'], 'Iterative in-order with a stack; decrement k on each visit.',
                    TREE_NODE + '''
                    import random

                    def insert(root, v):
                        if root is None:
                            return T(v)
                        if v < root.val:
                            root.left = insert(root.left, v)
                        else:
                            root.right = insert(root.right, v)
                        return root

                    def kth_smallest(root, k):
                        stack, node = [], root
                        while stack or node:
                            while node:
                                stack.append(node)
                                node = node.left
                            node = stack.pop()
                            k -= 1
                            if k == 0:
                                return node.val
                            node = node.right
                        return None

                    root = None
                    for v in (5, 3, 6, 2, 4, 1):
                        root = insert(root, v)
                    assert kth_smallest(root, 3) == 3 and kth_smallest(root, 7) is None
                    rng = random.Random(13)
                    for _ in range(100):
                        vals, root = rng.sample(range(100), rng.randrange(1, 15)), None
                        for v in vals:
                            root = insert(root, v)
                        assert [kth_smallest(root, k) for k in range(1, len(vals) + 1)] == sorted(vals)
                    print(kth_smallest(insert(insert(insert(None, 5), 3), 6), 2))
                    ''', 'O(h + k) time, O(h) space.', 'k larger than the number of keys.', 'Collect all keys in order: O(n) time and space.',
                    follow=[('"k-th smallest is asked very often while keys change."', 'Store subtree sizes in each node; then descend in O(h) per query (an order-statistic tree).')]),
            problem('TRE-11', 'Rebuild a plan tree from two traversals', 'Medium', 'Recursion with an index map',
                    'Given the pre-order and in-order traversals of a binary tree with distinct values, rebuild the tree.', 'Pre-order `[3, 9, 20, 15, 7]` and in-order `[9, 3, 15, 20, 7]` give 3 with left 9 and right 20 (15, 7).',
                    ['The first pre-order value is the root.', 'Its position in the in-order list splits left and right subtrees.'],
                    'Map each value to its in-order index; consume pre-order values in sequence, building the left subtree before the right.',
                    TREE_NODE + '''
                    import random

                    def rebuild(preorder, inorder):
                        pos = {v: i for i, v in enumerate(inorder)}
                        it = iter(preorder)
                        def go(lo, hi):
                            if lo > hi:
                                return None
                            v = next(it)
                            node = T(v)
                            node.left = go(lo, pos[v] - 1)
                            node.right = go(pos[v] + 1, hi)
                            return node
                        return go(0, len(inorder) - 1)

                    pre = lambda n: [] if n is None else [n.val] + pre(n.left) + pre(n.right)
                    ino = lambda n: [] if n is None else ino(n.left) + [n.val] + ino(n.right)
                    post = lambda n: [] if n is None else post(n.left) + post(n.right) + [n.val]

                    def random_tree(rng, values):
                        if not values:
                            return None
                        i = rng.randrange(len(values))
                        return T(values[i], random_tree(rng, values[:i]), random_tree(rng, values[i + 1:]))

                    rng = random.Random(14)
                    for _ in range(200):
                        values = rng.sample(range(100), rng.randrange(12))
                        tree = random_tree(rng, values)
                        again = rebuild(pre(tree), ino(tree))
                        assert pre(again) == pre(tree) and post(again) == post(tree)
                    print(post(rebuild([3, 9, 20, 15, 7], [9, 3, 15, 20, 7])), "(post-order of the rebuilt tree)")
                    ''', 'O(n) time with the index map.', 'Empty tree, a chain (deep recursion), duplicate values (ambiguous: not allowed).', 'Search for the root in the in-order slice each time: O(n²).'),
            problem('TRE-12', 'What a side dashboard sees: the last node on each level', 'Medium', 'Level-order traversal',
                    'Return the value of the rightmost node on each level of a binary tree, top to bottom.', '1 with left 2 (right 5) and right 3 (right 4) gives `[1, 3, 4]`.',
                    ['Process the tree level by level.'], 'BFS by levels; record the last node of each level.',
                    TREE_NODE + '''
                    def right_view(root):
                        out, level = [], ([root] if root else [])
                        while level:
                            out.append(level[-1].val)
                            level = [c for n in level for c in (n.left, n.right) if c]
                        return out

                    assert right_view(T(1, T(2, None, T(5)), T(3, None, T(4)))) == [1, 3, 4]
                    assert right_view(T(1, T(2, T(4)), T(3))) == [1, 3, 4] and right_view(None) == []
                    print(right_view(T(1, T(2, None, T(5)), T(3, None, T(4)))))
                    ''', 'O(n) time, O(width) space.', 'A deeper left subtree shows through on lower levels.', 'DFS visiting right children first, recording the first node seen at each depth: also O(n).'),
            problem('TRE-13', 'Downward paths in a cost tree with an exact total', 'Medium', 'Prefix sums on a tree',
                    'Count the downward paths (starting at any node, ending at any descendant or itself) whose costs sum to the target. Costs may be negative.', 'The tree 10 → (5 → (3 → (3, −2), 2 → 1), −3 → 11) with target 8 has 3 paths.',
                    ['This is "subarray sum equals k" (ARR-03) on every root-to-node path.', 'Undo the prefix count when returning from a node.'],
                    'DFS carrying the running sum; count earlier prefixes equal to running − target, using a Counter that is updated on the way down and restored on the way up.',
                    TREE_NODE + '''
                    import random
                    from collections import Counter

                    def count_paths(root, target):
                        seen = Counter({0: 1})
                        def go(node, running):
                            if node is None:
                                return 0
                            running += node.val
                            total = seen[running - target]
                            seen[running] += 1
                            total += go(node.left, running) + go(node.right, running)
                            seen[running] -= 1                              # leave this branch
                            return total
                        return go(root, 0)

                    def brute(root, target):
                        down = lambda n, rem: 0 if n is None else (n.val == rem) + down(n.left, rem - n.val) + down(n.right, rem - n.val)
                        nodes = lambda n: [] if n is None else [n] + nodes(n.left) + nodes(n.right)
                        return sum(down(n, target) for n in nodes(root))

                    def random_tree(rng, depth):
                        if depth == 0 or rng.random() < 0.25:
                            return None
                        return T(rng.randrange(-3, 4), random_tree(rng, depth - 1), random_tree(rng, depth - 1))

                    tree = T(10, T(5, T(3, T(3), T(-2)), T(2, None, T(1))), T(-3, None, T(11)))
                    assert count_paths(tree, 8) == 3 == brute(tree, 8)
                    rng = random.Random(15)
                    for _ in range(200):
                        t, target = random_tree(rng, 5), rng.randrange(-3, 4)
                        assert count_paths(t, target) == brute(t, target)
                    print(count_paths(tree, 8))
                    ''', 'O(n) time, O(h) for the recursion plus the Counter.', 'Negative costs (no pruning), zero target, single node.', 'Start a downward search at every node: O(n·h), O(n²) for a chain.'),
        ),
        chapter('medium-graphs-search', 'Problems: Medium Graphs, Search and DP', 'Intermediate',
            problem('GRF-07', 'Copy a task graph', 'Medium', 'Graph traversal with an old-to-new map',
                    'Deep-copy a task graph reachable from a start task. The graph can contain shared dependencies and cycles.', 'a → (b, c), b → c, c → a is copied with the same shape and no shared objects.',
                    ['Map each original node to its copy as soon as it is created.', 'The map doubles as the visited set.'], 'Iterative DFS; create copies on first sight and wire edges using the map.',
                    '''
                    class Task:
                        def __init__(self, name):
                            self.name, self.deps = name, []

                    def clone(start):
                        if start is None:
                            return None
                        copies, stack = {start: Task(start.name)}, [start]
                        while stack:
                            node = stack.pop()
                            for d in node.deps:
                                if d not in copies:
                                    copies[d] = Task(d.name)
                                    stack.append(d)
                                copies[node].deps.append(copies[d])
                        return copies[start]

                    def reachable(start):
                        seen, stack = {}, [start]
                        while stack:
                            n = stack.pop()
                            if id(n) not in seen:
                                seen[id(n)] = n
                                stack.extend(n.deps)
                        return seen

                    a, b, c = Task("a"), Task("b"), Task("c")
                    a.deps, b.deps, c.deps = [b, c], [c], [a]
                    copy = clone(a)
                    old, new = reachable(a), reachable(copy)
                    shape = lambda nodes: sorted((n.name, [d.name for d in n.deps]) for n in nodes.values())
                    assert shape(old) == shape(new) and not (old.keys() & new.keys()) and clone(None) is None
                    print(shape(new))
                    ''', 'O(V + E) time and space.', 'Cycles (without the map the copy loops forever), self-dependencies, shared dependencies.', 'Recursive copy without memoisation: duplicates shared nodes and never ends on a cycle.'),
            problem('GRF-08', 'Minutes until a failure spreads to every rack', 'Medium', 'Multi-source BFS',
                    'In a grid, "F" is a failed rack, "O" a healthy rack and "." empty. Each minute, failure spreads to adjacent healthy racks (up, down, left, right). Return the minutes until none are healthy, or −1 if some never fail.', '`["FOO", "OO.", ".OO"]` gives 4.',
                    ['Start the BFS from all failed racks at once.'], 'Queue every "F" at time 0; BFS outward; the last time reached is the answer if every "O" was reached.',
                    '''
                    from collections import deque

                    def minutes_to_spread(grid):
                        rows, cols = len(grid), (len(grid[0]) if grid else 0)
                        queue = deque((r, c, 0) for r in range(rows) for c in range(cols) if grid[r][c] == "F")
                        healthy, seen, minutes = sum(row.count("O") for row in grid), {(r, c) for r, c, _ in queue}, 0
                        while queue:
                            r, c, t = queue.popleft()
                            minutes = max(minutes, t)
                            for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                                if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == "O" and (nr, nc) not in seen:
                                    seen.add((nr, nc))
                                    healthy -= 1
                                    queue.append((nr, nc, t + 1))
                        return minutes if healthy == 0 else -1

                    assert minutes_to_spread(["FOO", "OO.", ".OO"]) == 4 and minutes_to_spread(["FOO", ".OO", "O.O"]) == -1
                    assert minutes_to_spread(["..."]) == 0 and minutes_to_spread(["O"]) == -1 and minutes_to_spread([]) == 0
                    print(minutes_to_spread(["FOO", "OO.", ".OO"]))
                    ''', 'O(rows × cols) time and space.', 'No healthy racks (0), no failed racks with healthy ones (−1), isolated healthy racks.', 'Simulate minute by minute rescanning the grid: O((rows × cols)²).'),
            problem('GRF-09', 'Split services into two zones', 'Medium', 'Graph two-colouring (bipartite check)',
                    'Services with a direct dependency must be in different zones. Return a zone (0 or 1) per service, or None if two zones are not enough.', 'A 4-cycle 0–1–2–3–0 gives `[0, 1, 0, 1]`; a triangle gives None.',
                    ['Colour a node, give its neighbours the other colour.', 'An edge between equal colours means an odd cycle.'], 'DFS from every uncoloured node, alternating colours; a conflict means impossible.',
                    '''
                    def two_zones(n, edges):
                        adj = [[] for _ in range(n)]
                        for a, b in edges:
                            adj[a].append(b)
                            adj[b].append(a)
                        zone = [None] * n
                        for s in range(n):
                            if zone[s] is not None:
                                continue
                            zone[s], stack = 0, [s]
                            while stack:
                                u = stack.pop()
                                for v in adj[u]:
                                    if zone[v] is None:
                                        zone[v] = 1 - zone[u]
                                        stack.append(v)
                                    elif zone[v] == zone[u]:
                                        return None
                        return zone

                    assert two_zones(4, [(0, 1), (1, 2), (2, 3), (3, 0)]) == [0, 1, 0, 1]
                    assert two_zones(3, [(0, 1), (1, 2), (2, 0)]) is None and two_zones(3, []) == [0, 0, 0]
                    print(two_zones(4, [(0, 1), (1, 2), (2, 3), (3, 0)]))
                    ''', 'O(V + E) time.', 'Disconnected graphs (start from every node), self-loops (impossible).', 'Try all 2ⁿ assignments.'),
            problem('GRF-10', 'Convert between currencies through known rates', 'Medium', 'Weighted graph search',
                    'Given some exchange rates, answer conversion queries by chaining rates; return None if no chain exists.', 'GBP→USD 1.25 and USD→JPY 150 give GBP→JPY 187.5 and JPY→GBP 1/187.5.',
                    ['Each rate is an edge both ways (r and 1/r).', 'Multiply rates along a path.'], 'Build the graph, then BFS from the source multiplying rates; any path gives the same answer if the rates are consistent.',
                    '''
                    import math
                    from collections import defaultdict, deque

                    def convert(rates, queries):
                        graph = defaultdict(list)
                        for (a, b), r in rates.items():
                            graph[a].append((b, r))
                            graph[b].append((a, 1 / r))
                        def one(src, dst):
                            if src not in graph or dst not in graph:
                                return None
                            queue, seen = deque([(src, 1.0)]), {src}
                            while queue:
                                node, acc = queue.popleft()
                                if node == dst:
                                    return acc
                                for nxt, r in graph[node]:
                                    if nxt not in seen:
                                        seen.add(nxt)
                                        queue.append((nxt, acc * r))
                            return None
                        return [one(s, d) for s, d in queries]

                    rates = {("GBP", "USD"): 1.25, ("USD", "JPY"): 150.0, ("EUR", "GBP"): 0.85}
                    got = convert(rates, [("GBP", "JPY"), ("JPY", "GBP"), ("EUR", "USD"), ("GBP", "GBP"), ("GBP", "CHF")])
                    expected = [187.5, 1 / 187.5, 1.0625, 1.0, None]
                    assert all((g is None and e is None) or math.isclose(g, e) for g, e in zip(got, expected))
                    print(got)
                    ''', 'O(V + E) per query; union-find with weights answers each query in near O(1).', 'Unknown currencies, a currency to itself, disconnected groups.', 'Try every path with DFS: exponential in the worst case.',
                    follow=[('"These are real money amounts."', 'Use `Decimal` with an agreed rounding rule, and keep the rate chain used for audit.'), ('"Rates disagree (A→B→C ≠ A→C)."', 'That is an arbitrage cycle: detect it with Bellman-Ford on −log(rate).')]),
            problem('GRF-11', 'The cable that creates a loop', 'Medium', 'Union-find',
                    'Cables are added one by one between machines. Return the first cable that connects two machines already connected, or None.', '`[(1, 2), (2, 3), (3, 4), (1, 4), (1, 5)]` gives `(1, 4)`.',
                    ['Two machines already in the same component make a loop.'], 'Union-find with path compression; the first edge whose ends share a root is the answer.',
                    '''
                    def redundant(edges):
                        parent = {}
                        def find(x):
                            parent.setdefault(x, x)
                            while parent[x] != x:
                                parent[x] = parent[parent[x]]
                                x = parent[x]
                            return x
                        for a, b in edges:
                            ra, rb = find(a), find(b)
                            if ra == rb:
                                return (a, b)
                            parent[ra] = rb
                        return None

                    assert redundant([(1, 2), (1, 3), (2, 3)]) == (2, 3) and redundant([(1, 2), (2, 3), (3, 4), (1, 4), (1, 5)]) == (1, 4)
                    assert redundant([(1, 2)]) is None and redundant([(7, 7)]) == (7, 7)
                    print(redundant([(1, 2), (2, 3), (3, 4), (1, 4), (1, 5)]))
                    ''', 'O(E·α(V)) time.', 'Self-loops, duplicate cables.', 'Before each edge, BFS to check connectivity: O(E·(V + E)).'),
            problem('GRF-12', 'Fewest hops across a data hall', 'Medium', 'BFS on a grid with 8 directions',
                    'An n × n floor plan has "0" for free cells and "1" for blocked ones. A robot moves to any of 8 neighbours. Return the number of cells on the shortest path from top-left to bottom-right, or −1.', '`["000", "110", "110"]` gives 4.',
                    ['BFS finds shortest paths in unweighted graphs.', 'Check that start and end are free.'], 'BFS from (0, 0) with distance counting cells, exploring 8 neighbours.',
                    '''
                    from collections import deque

                    def fewest_hops(grid):
                        n = len(grid)
                        if n == 0 or grid[0][0] == "1" or grid[-1][-1] == "1":
                            return -1
                        queue, seen = deque([(0, 0, 1)]), {(0, 0)}
                        while queue:
                            r, c, d = queue.popleft()
                            if (r, c) == (n - 1, n - 1):
                                return d
                            for dr in (-1, 0, 1):
                                for dc in (-1, 0, 1):
                                    nr, nc = r + dr, c + dc
                                    if 0 <= nr < n and 0 <= nc < n and grid[nr][nc] == "0" and (nr, nc) not in seen:
                                        seen.add((nr, nc))
                                        queue.append((nr, nc, d + 1))
                        return -1

                    assert fewest_hops(["01", "10"]) == 2 and fewest_hops(["000", "110", "110"]) == 4
                    assert fewest_hops(["100", "000", "000"]) == -1 and fewest_hops(["0"]) == 1 and fewest_hops(["01", "11"]) == -1
                    print(fewest_hops(["000", "110", "110"]))
                    ''', 'O(n²) time and space.', 'Blocked start or end, 1 × 1 grid.', 'DFS over all paths: exponential.'),
            problem('SRT-07', 'Find an id in a wrapped-around sorted buffer', 'Medium', 'Binary search on a rotated array',
                    'A sorted list of distinct ids was rotated (a ring buffer that wrapped). Return the index of a target id, or −1, in O(log n).', '`[40, 50, 60, 10, 20, 30]` with 20 gives 4.',
                    ['At least one half around the midpoint is sorted.', 'Check whether the target lies in the sorted half.'], 'Binary search; decide which half is sorted, then whether the target is inside its range.',
                    '''
                    def search_rotated(xs, target):
                        lo, hi = 0, len(xs) - 1
                        while lo <= hi:
                            mid = (lo + hi) // 2
                            if xs[mid] == target:
                                return mid
                            if xs[lo] <= xs[mid]:                          # left half sorted
                                if xs[lo] <= target < xs[mid]:
                                    hi = mid - 1
                                else:
                                    lo = mid + 1
                            else:                                          # right half sorted
                                if xs[mid] < target <= xs[hi]:
                                    lo = mid + 1
                                else:
                                    hi = mid - 1
                        return -1

                    base = [10, 20, 30, 40, 50, 60, 70]
                    for k in range(len(base)):
                        xs = base[k:] + base[:k]
                        for t in range(5, 80, 5):
                            assert search_rotated(xs, t) == (xs.index(t) if t in xs else -1)
                    assert search_rotated([], 3) == -1
                    print(search_rotated([40, 50, 60, 10, 20, 30], 20))
                    ''', 'O(log n) time.', 'No rotation, rotation by one, empty list. Duplicates break the O(log n) guarantee.', 'Linear scan: O(n).'),
            problem('SRT-08', 'A local peak in hourly load', 'Medium', 'Binary search on a slope',
                    'Hourly loads have no two equal neighbours. Return the index of any hour higher than its neighbours (the ends only need to beat one neighbour), in O(log n).', '`[1, 2, 1, 3, 5, 6, 4]` gives 5 (or 1).',
                    ['If the next hour is higher, a peak exists to the right.'], 'Binary search: move towards the higher neighbour of the midpoint.',
                    '''
                    import random

                    def find_peak(xs):
                        lo, hi = 0, len(xs) - 1
                        while lo < hi:
                            mid = (lo + hi) // 2
                            if xs[mid] < xs[mid + 1]:
                                lo = mid + 1
                            else:
                                hi = mid
                        return lo

                    def is_peak(xs, i):
                        return (i == 0 or xs[i - 1] < xs[i]) and (i == len(xs) - 1 or xs[i + 1] < xs[i])

                    rng = random.Random(16)
                    for _ in range(300):
                        xs = rng.sample(range(100), rng.randrange(1, 15))       # distinct values
                        assert is_peak(xs, find_peak(xs))
                    print(find_peak([1, 2, 1, 3, 5, 6, 4]))
                    ''', 'O(log n) time.', 'One element, strictly increasing or decreasing lists.', 'Linear scan for the maximum: O(n).'),
            problem('SRT-09', 'Time range of a key in a sorted log', 'Medium', 'Lower and upper bound',
                    'A log is sorted by key. Return the first and last positions of a key, or (−1, −1), in O(log n).', '`[5, 7, 7, 8, 8, 10]` with 8 gives (3, 4).',
                    ['Two binary searches: first position ≥ key and first position > key.'], 'One bound function with a "strict" flag; the last position is the upper bound minus one.',
                    '''
                    import random

                    def bound(xs, key, strict):
                        lo, hi = 0, len(xs)
                        while lo < hi:
                            mid = (lo + hi) // 2
                            if xs[mid] < key or (strict and xs[mid] == key):
                                lo = mid + 1
                            else:
                                hi = mid
                        return lo

                    def key_range(xs, key):
                        first = bound(xs, key, strict=False)
                        if first == len(xs) or xs[first] != key:
                            return (-1, -1)
                        return (first, bound(xs, key, strict=True) - 1)

                    rng = random.Random(17)
                    assert key_range([5, 7, 7, 8, 8, 10], 8) == (3, 4) and key_range([5, 7, 7, 8, 8, 10], 6) == (-1, -1) and key_range([], 1) == (-1, -1)
                    for _ in range(300):
                        xs, k = sorted(rng.choices(range(6), k=rng.randrange(10))), rng.randrange(7)
                        expected = (xs.index(k), len(xs) - 1 - xs[::-1].index(k)) if k in xs else (-1, -1)
                        assert key_range(xs, k) == expected
                    print(key_range([5, 7, 7, 8, 8, 10], 8))
                    ''', 'O(log n) time.', 'Key absent, key at either end, every element equal to the key.', 'Find one match, then scan both ways: O(n) when the key repeats a lot.'),
            problem('DP-10', 'Ways to read a code without separators', 'Medium', '1-D dynamic programming',
                    'A legacy system writes letters as numbers 1–26 with no separators. Count how many letter sequences a digit string could represent.', '`"226"` gives 3 (2 2 6, 22 6, 2 26).',
                    ['Each position extends the count from one digit back and, if valid, from two digits back.', '"0" cannot stand alone.'],
                    'ways[i] = ways[i − 1] if the digit is not 0, plus ways[i − 2] if the last two digits form 10–26. Keep two variables.',
                    '''
                    import random

                    def decode_ways(code):
                        if not code:
                            return 0
                        prev2, prev1 = 1, (0 if code[0] == "0" else 1)
                        for i in range(1, len(code)):
                            cur = (prev1 if code[i] != "0" else 0) + (prev2 if 10 <= int(code[i - 1:i + 1]) <= 26 else 0)
                            prev2, prev1 = prev1, cur
                        return prev1

                    def brute(s):
                        if not s:
                            return 1
                        total = brute(s[1:]) if s[0] != "0" else 0
                        if len(s) >= 2 and 10 <= int(s[:2]) <= 26:
                            total += brute(s[2:])
                        return total

                    rng = random.Random(18)
                    assert decode_ways("12") == 2 and decode_ways("226") == 3 and decode_ways("06") == 0 and decode_ways("11106") == 2
                    assert all(decode_ways(s) == brute(s) for s in ("".join(rng.choices("0123456789", k=rng.randrange(1, 12))) for _ in range(300)))
                    print(decode_ways("226"))
                    ''', 'O(n) time, O(1) space.', 'Leading zero, "30" (invalid pair), "10" and "20" (zero only valid as part of a pair).', 'Plain recursion: O(2ⁿ).'),
            problem('DP-11', 'Can a resumable job reach the end?', 'Medium', 'Greedy reach',
                    'At checkpoint i a job can skip ahead up to steps[i] checkpoints. Starting at checkpoint 0, can it reach the last one?', '`[2, 3, 1, 1, 4]` gives True; `[3, 2, 1, 0, 4]` gives False.',
                    ['Track the furthest checkpoint reachable so far.'], 'Scan left to right; if the current index is beyond the furthest reach, stop with False.',
                    '''
                    import random
                    from collections import deque

                    def can_reach_end(steps):
                        reach = 0
                        for i, s in enumerate(steps):
                            if i > reach:
                                return False
                            reach = max(reach, i + s)
                        return True

                    def brute(steps):                                      # BFS over checkpoints
                        seen, queue = {0}, deque([0])
                        while queue:
                            i = queue.popleft()
                            for j in range(i + 1, min(len(steps), i + steps[i] + 1)):
                                if j not in seen:
                                    seen.add(j)
                                    queue.append(j)
                        return len(steps) - 1 in seen

                    rng = random.Random(19)
                    assert can_reach_end([2, 3, 1, 1, 4]) and not can_reach_end([3, 2, 1, 0, 4]) and can_reach_end([0])
                    assert all(can_reach_end(s) == brute(s) for s in ([rng.randrange(4) for _ in range(rng.randrange(1, 12))] for _ in range(300)))
                    print(can_reach_end([2, 3, 1, 1, 4]), can_reach_end([3, 2, 1, 0, 4]))
                    ''', 'O(n) time, O(1) space.', 'A single checkpoint (already there), zeros.', 'DP or BFS over checkpoints: O(n²) in the worst case.',
                    follow=[('"Return the fewest skips."', 'Greedy by layers: the furthest reach of the current layer starts the next one (a BFS in O(n)).')]),
            problem('DP-12', 'Largest product over consecutive multipliers', 'Medium', 'DP tracking max and min',
                    'Return the largest product of a contiguous, non-empty run of signed integer multipliers.', '`[2, 3, −2, 4]` gives 6; `[−2, 3, −4]` gives 24.',
                    ['A negative number turns the smallest product into the largest.', 'Zero resets both.'], 'Carry the maximum and minimum product ending here; each step chooses among x, max·x and min·x.',
                    '''
                    import random
                    from math import prod

                    def max_product(xs):
                        best = hi = lo = xs[0]
                        for x in xs[1:]:
                            candidates = (x, hi * x, lo * x)
                            hi, lo = max(candidates), min(candidates)
                            best = max(best, hi)
                        return best

                    brute = lambda xs: max(prod(xs[i:j]) for i in range(len(xs)) for j in range(i + 1, len(xs) + 1))
                    rng = random.Random(20)
                    assert max_product([2, 3, -2, 4]) == 6 and max_product([-2, 0, -1]) == 0 and max_product([-2, 3, -4]) == 24 and max_product([-3]) == -3
                    assert all(max_product(xs) == brute(xs) for xs in ([rng.randrange(-4, 5) for _ in range(rng.randrange(1, 10))] for _ in range(300)))
                    print(max_product([2, 3, -2, 4]), max_product([-2, 3, -4]))
                    ''', 'O(n) time, O(1) space.', 'A single negative number, zeros, an even count of negatives.', 'Every subarray product: O(n²).'),
        ),
    ]
