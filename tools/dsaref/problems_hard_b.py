"""Hard problems, set B (19) for the FAANG Coding track. Original statements; solutions run at build time and are
checked against brute force (or an independent formulation) on random inputs."""
from dsaref.kit import chapter, p, problem


def chapters():
    return [
        chapter('hard-dp', 'Problems: Hard Dynamic Programming', 'Advanced',
            p('Hard DP problems differ from Medium ones mainly in the state: an interval (which element goes last), two strings at once, or an inverted question ("with m moves, how much can I cover?"). Write the recurrence in words before code, then check it against an exhaustive search on small inputs, exactly as the tests below do.'),
            problem('DP-18', 'Decommission servers in the most valuable order', 'Hard', 'Interval DP (choose the last one removed)',
                    'Servers stand in a row with load values. Removing a server earns left × own × right, using its current neighbours (1 beyond the ends). Return the maximum total over all removal orders.', '`[3, 1, 5, 8]` gives 167.',
                    ['Choosing the first removal splits nothing cleanly: its neighbours change.', 'Choose the LAST server removed in an interval instead: its neighbours are then the interval boundaries.'],
                    'Pad with 1 at both ends. dp[l][r] = best for servers strictly between l and r = max over k of dp[l][k] + dp[k][r] + a[l]·a[k]·a[r]. Fill by increasing gap.',
                    '''
                    import random
                    from itertools import permutations

                    def best_removal(loads):
                        a = [1] + list(loads) + [1]
                        n = len(a)
                        dp = [[0] * n for _ in range(n)]
                        for gap in range(2, n):
                            for l in range(n - gap):
                                r = l + gap
                                dp[l][r] = max(dp[l][k] + dp[k][r] + a[l] * a[k] * a[r] for k in range(l + 1, r))
                        return dp[0][n - 1]

                    def brute(loads):
                        best = 0
                        for order in permutations(range(len(loads))):
                            alive, total = list(range(len(loads))), 0
                            for i in order:
                                p = alive.index(i)
                                left = loads[alive[p - 1]] if p > 0 else 1
                                right = loads[alive[p + 1]] if p + 1 < len(alive) else 1
                                total += left * loads[i] * right
                                alive.pop(p)
                            best = max(best, total)
                        return best

                    rng = random.Random(81)
                    assert best_removal([3, 1, 5, 8]) == 167 and best_removal([]) == 0
                    assert all(best_removal(x) == brute(x) for x in ([rng.randrange(6) for _ in range(rng.randrange(7))] for _ in range(150)))
                    print(best_removal([3, 1, 5, 8]))
                    ''', 'O(n³) time, O(n²) space.', 'Zeros, a single server, empty input.', 'Every removal order: O(n! · n).'),
            problem('DP-19', 'Count the ways a pattern appears as a subsequence of a log', 'Hard', '1-D DP over the pattern',
                    'Count the distinct index choices that spell the pattern as a subsequence of the log string.', 'Log `"rabbbit"`, pattern `"rabbit"` gives 3.',
                    ['dp[j] = ways to form the first j pattern characters so far.', 'Iterate j backwards so each log character is used at most once per way.'],
                    'For each log character, for j from the end down: if pattern[j−1] matches, dp[j] += dp[j−1].',
                    '''
                    import random
                    from itertools import combinations

                    def count_ways(log, pattern):
                        dp = [1] + [0] * len(pattern)
                        for ch in log:
                            for j in range(len(pattern), 0, -1):
                                if pattern[j - 1] == ch:
                                    dp[j] += dp[j - 1]
                        return dp[-1]

                    brute = lambda s, t: sum("".join(s[i] for i in c) == t for c in combinations(range(len(s)), len(t)))
                    rng = random.Random(82)
                    assert count_ways("rabbbit", "rabbit") == 3 and count_ways("babgbag", "bag") == 5 and count_ways("abc", "") == 1
                    for _ in range(400):
                        s = "".join(rng.choices("ab", k=rng.randrange(10)))
                        t = "".join(rng.choices("ab", k=rng.randrange(4)))
                        assert count_ways(s, t) == brute(s, t)
                    print(count_ways("rabbbit", "rabbit"))
                    ''', 'O(n·m) time, O(m) space.', 'Empty pattern (one way), pattern longer than the log (zero), large counts (Python ints do not overflow; other languages need 64-bit or modulo).', 'Every index combination: O(C(n, m)).'),
            problem('DP-20', 'Is a merged stream an interleaving of two sources?', 'Hard', '2-D DP (rolled to 1-D)',
                    'Return whether string c can be formed by interleaving a and b while keeping each one\'s internal order.', 'a = `"aabcc"`, b = `"dbbca"`, c = `"aadbbcbcac"` → True; c = `"aadbbbaccc"` → False.',
                    ['Greedy fails when both sources offer the same character.', 'dp[i][j] = can the first i of a and first j of b form the first i + j of c.'],
                    'dp[i][j] = (dp[i−1][j] and a[i−1] = c[i+j−1]) or (dp[i][j−1] and b[j−1] = c[i+j−1]); keep one row.',
                    '''
                    import random

                    def is_interleaving(a, b, c):
                        if len(a) + len(b) != len(c):
                            return False
                        dp = [True] + [False] * len(b)
                        for j in range(1, len(b) + 1):
                            dp[j] = dp[j - 1] and b[j - 1] == c[j - 1]
                        for i in range(1, len(a) + 1):
                            dp[0] = dp[0] and a[i - 1] == c[i - 1]
                            for j in range(1, len(b) + 1):
                                dp[j] = (dp[j] and a[i - 1] == c[i + j - 1]) or (dp[j - 1] and b[j - 1] == c[i + j - 1])
                        return dp[-1]

                    def brute(a, b, c):                                    # plain recursion, exponential
                        if not c:
                            return not a and not b
                        return (bool(a) and a[0] == c[0] and brute(a[1:], b, c[1:])) or (bool(b) and b[0] == c[0] and brute(a, b[1:], c[1:]))

                    rng = random.Random(83)
                    assert is_interleaving("aabcc", "dbbca", "aadbbcbcac") and not is_interleaving("aabcc", "dbbca", "aadbbbaccc")
                    for _ in range(500):
                        a, b = "".join(rng.choices("ab", k=rng.randrange(5))), "".join(rng.choices("ab", k=rng.randrange(5)))
                        if rng.random() < 0.5:                             # a true interleaving
                            xs, ys, c = list(a), list(b), ""
                            while xs or ys:
                                src = xs if xs and (not ys or rng.random() < 0.5) else ys
                                c += src.pop(0)
                        else:
                            c = "".join(rng.choices("ab", k=len(a) + len(b)))
                        assert is_interleaving(a, b, c) == brute(a, b, c)
                    print(is_interleaving("aabcc", "dbbca", "aadbbcbcac"))
                    ''', 'O(n·m) time, O(m) space.', 'Length mismatch (answer immediately), empty sources.', 'Recursion without memoisation: exponential when both sources share characters.'),
            problem('DP-21', 'Fewest cuts so every chunk is a palindrome', 'Hard', 'Palindrome table + 1-D DP',
                    'Return the minimum number of cuts so that every piece of the string is a palindrome.', '`"aab"` gives 1 (`"aa" | "b"`).',
                    ['cuts[j] = min cuts for s[0..j].', 'If s[i..j] is a palindrome, cuts[j] ≤ cuts[i−1] + 1 (or 0 when i = 0).'],
                    'Fill pal[i][j] column by column (s[i] = s[j] and the inside is a palindrome) and update cuts[j] in the same loop.',
                    '''
                    import random

                    def min_cuts(s):
                        n = len(s)
                        if n == 0:
                            return 0
                        pal = [[False] * n for _ in range(n)]
                        cuts = [0] * n
                        for j in range(n):
                            best = j                                       # cut between every character
                            for i in range(j + 1):
                                if s[i] == s[j] and (j - i < 2 or pal[i + 1][j - 1]):
                                    pal[i][j] = True
                                    best = 0 if i == 0 else min(best, cuts[i - 1] + 1)
                            cuts[j] = best
                        return cuts[-1]

                    def brute(s):                                          # every set of cut positions
                        n, best = len(s), max(len(s) - 1, 0)
                        for mask in range(1 << max(n - 1, 0)):
                            parts, start = [], 0
                            for i in range(n - 1):
                                if mask >> i & 1:
                                    parts.append(s[start:i + 1])
                                    start = i + 1
                            parts.append(s[start:])
                            if all(x == x[::-1] for x in parts):
                                best = min(best, len(parts) - 1)
                        return best

                    rng = random.Random(84)
                    assert min_cuts("aab") == 1 and min_cuts("abba") == 0 and min_cuts("") == 0 and min_cuts("abc") == 2
                    assert all(min_cuts(s) == brute(s) for s in ("".join(rng.choices("ab", k=rng.randrange(11))) for _ in range(400)))
                    print(min_cuts("aab"))
                    ''', 'O(n²) time and space.', 'Already a palindrome (0), all distinct characters (n − 1).', 'Every cut set: O(2ⁿ · n).'),
            problem('DP-22', 'Pick non-overlapping batch jobs for the most value', 'Hard', 'Sort by end + binary search + DP',
                    'Each job has a start, an end and a value. Jobs may not overlap (one may start exactly when another ends). Return the maximum total value.', 'Jobs (1, 3, 50), (2, 4, 10), (3, 5, 40), (3, 6, 70) give 120.',
                    ['Sort by end time.', 'For job i: skip it, or take it plus the best answer among jobs ending by its start (binary search).'],
                    'dp[i+1] = max(dp[i], dp[k] + value_i) where k = number of earlier-ending jobs with end ≤ start_i.',
                    '''
                    import bisect, random

                    def best_schedule(jobs):
                        jobs = sorted(jobs, key=lambda j: j[1])
                        ends = [j[1] for j in jobs]
                        dp = [0] * (len(jobs) + 1)
                        for i, (start, end, value) in enumerate(jobs):
                            k = bisect.bisect_right(ends, start, 0, i)
                            dp[i + 1] = max(dp[i], dp[k] + value)
                        return dp[-1]

                    def brute(jobs):
                        best = 0
                        for mask in range(1 << len(jobs)):
                            pick = [j for i, j in enumerate(jobs) if mask >> i & 1]
                            if all(a[1] <= b[0] or b[1] <= a[0] for x, a in enumerate(pick) for b in pick[x + 1:]):
                                best = max(best, sum(j[2] for j in pick))
                        return best

                    rng = random.Random(85)
                    assert best_schedule([(1, 3, 50), (2, 4, 10), (3, 5, 40), (3, 6, 70)]) == 120 and best_schedule([]) == 0
                    for _ in range(300):
                        jobs = []
                        for _ in range(rng.randrange(9)):
                            s = rng.randrange(10)
                            jobs.append((s, s + rng.randrange(1, 5), rng.randrange(1, 20)))
                        assert best_schedule(jobs) == brute(jobs)
                    print(best_schedule([(1, 3, 50), (2, 4, 10), (3, 5, 40), (3, 6, 70)]))
                    ''', 'O(n log n) time.', 'Back-to-back jobs (allowed), identical jobs, one huge job versus many small ones.', 'Every subset: O(2ⁿ · n²).'),
            problem('DP-23', 'Find a crash threshold with k disposable test rigs', 'Hard', 'Inverted DP: floors covered by m moves',
                    'A batch size between 1 and n crashes the system above some unknown threshold, destroying the test rig; below it, the rig survives and can be reused. With k rigs, return the minimum number of test runs that always finds the threshold.', 'k = 2, n = 100 gives 14.',
                    ['The direct DP min over x of 1 + max(break, survive) is O(k·n²).', 'Ask instead: with m runs and e rigs, how many sizes can be covered? f(m, e) = f(m−1, e−1) + f(m−1, e) + 1.'],
                    'Increase m until f(m, k) ≥ n, updating f in place from high e to low.',
                    '''
                    import random
                    from functools import lru_cache

                    def min_runs(k, n):
                        covered, m = [0] * (k + 1), 0
                        while covered[k] < n:
                            m += 1
                            for e in range(k, 0, -1):
                                covered[e] = covered[e - 1] + covered[e] + 1   # it crashes: below; it survives: above
                        return m

                    @lru_cache(maxsize=None)
                    def brute(k, n):
                        if n == 0:
                            return 0
                        if k == 1:
                            return n
                        return min(1 + max(brute(k - 1, x - 1), brute(k, n - x)) for x in range(1, n + 1))

                    assert min_runs(2, 100) == 14 and min_runs(1, 7) == 7 and min_runs(3, 14) == 4
                    assert all(min_runs(k, n) == brute(k, n) for k in range(1, 5) for n in range(0, 60))
                    print(min_runs(2, 100))
                    ''', 'O(k · answer) time, which is at most O(k log n) once k ≥ log n; O(k) space.', 'One rig (linear search), n = 0, more rigs than log₂(n) (binary search is optimal).', 'Direct minimax DP: O(k·n²), or O(k·n log n) with binary search on x.'),
            problem('DP-24', 'Nest the most container images inside each other', 'Hard', 'Sort + longest increasing subsequence',
                    'Each item has (width, height). An item fits inside another only if both dimensions are strictly smaller. Return the longest nesting chain.', '`(5, 4), (6, 4), (6, 7), (2, 3)` gives 3.',
                    ['Sort by width ascending and, for equal widths, height DESCENDING.', 'Then the answer is the strictly increasing subsequence of heights.'],
                    'After the sort, equal widths cannot chain because their heights decrease; patience sorting with `bisect_left` gives the LIS in O(n log n).',
                    '''
                    import bisect, random

                    def deepest_nesting(items):
                        tails = []
                        for _, h in sorted(items, key=lambda x: (x[0], -x[1])):
                            i = bisect.bisect_left(tails, h)
                            if i == len(tails):
                                tails.append(h)
                            else:
                                tails[i] = h
                        return len(tails)

                    def brute(items):                                      # O(n^2) DP
                        items = sorted(items)
                        best = [1] * len(items)
                        for i in range(len(items)):
                            for j in range(i):
                                if items[j][0] < items[i][0] and items[j][1] < items[i][1]:
                                    best[i] = max(best[i], best[j] + 1)
                        return max(best, default=0)

                    rng = random.Random(86)
                    assert deepest_nesting([(5, 4), (6, 4), (6, 7), (2, 3)]) == 3 and deepest_nesting([]) == 0
                    assert all(deepest_nesting(x) == brute(x) for x in ([(rng.randrange(1, 6), rng.randrange(1, 6)) for _ in range(rng.randrange(12))] for _ in range(500)))
                    print(deepest_nesting([(5, 4), (6, 4), (6, 7), (2, 3)]))
                    ''', 'O(n log n) time.', 'Equal widths (the descending-height trick), duplicates, all identical.', 'O(n²) DP over sorted items.'),
            problem('DP-25', 'Trade compute credits with at most k round trips', 'Hard', 'State machine DP (buy/sell per transaction)',
                    'Given daily prices, make at most k buy-then-sell round trips (holding at most one unit at a time). Return the maximum profit.', 'Prices `[3, 2, 6, 5, 0, 3]`, k = 2 gives 7.',
                    ['Track, for each t ≤ k, the best cash after the t-th buy and after the t-th sell.', 'buy[t] = max(buy[t], sell[t−1] − price); sell[t] = max(sell[t], buy[t] + price).'],
                    'One pass over prices with 2k running values.',
                    '''
                    import random
                    from functools import lru_cache

                    def max_profit(prices, k):
                        buy, sell = [float("-inf")] * (k + 1), [0] * (k + 1)
                        for price in prices:
                            for t in range(1, k + 1):
                                buy[t] = max(buy[t], sell[t - 1] - price)
                                sell[t] = max(sell[t], buy[t] + price)
                        return sell[k]

                    def brute(prices, k):                                  # search over (day, holding, trips left)
                        @lru_cache(maxsize=None)
                        def go(i, holding, left):
                            if i == len(prices):
                                return 0
                            best = go(i + 1, holding, left)
                            if holding:
                                best = max(best, prices[i] + go(i + 1, False, left))
                            elif left:
                                best = max(best, -prices[i] + go(i + 1, True, left - 1))
                            return best
                        return go(0, False, k)

                    rng = random.Random(87)
                    assert max_profit([3, 2, 6, 5, 0, 3], 2) == 7 and max_profit([5, 4, 3], 2) == 0 and max_profit([1, 9], 0) == 0
                    for _ in range(500):
                        prices, k = [rng.randrange(10) for _ in range(rng.randrange(10))], rng.randrange(4)
                        assert max_profit(prices, k) == brute(prices, k)
                    print(max_profit([3, 2, 6, 5, 0, 3], 2))
                    ''', 'O(n·k) time, O(k) space.', 'k = 0, falling prices (0), k ≥ n/2 (then it is the unlimited case: sum every rise).', 'Try every set of buy and sell days: exponential.'),
            problem('DP-26', 'Longest strictly rising path through a metrics grid', 'Hard', 'DFS with memoisation (DAG longest path)',
                    'Moving up, down, left or right, return the length of the longest path whose values strictly increase.', '`[[9, 9, 4], [6, 6, 8], [2, 1, 1]]` gives 4 (1 → 2 → 6 → 9).',
                    ['Strictly increasing moves cannot loop, so the grid is a DAG.', 'The longest path starting at a cell does not depend on how you got there: memoise it.'],
                    'best(cell) = 1 + max(best(neighbour)) over larger neighbours; answer = max over cells.',
                    '''
                    import random
                    from functools import lru_cache

                    def longest_rising(grid):
                        if not grid:
                            return 0
                        R, C = len(grid), len(grid[0])
                        @lru_cache(maxsize=None)
                        def best(r, c):
                            return 1 + max((best(nr, nc) for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
                                            if 0 <= nr < R and 0 <= nc < C and grid[nr][nc] > grid[r][c]), default=0)
                        return max(best(r, c) for r in range(R) for c in range(C))

                    def brute(grid):                                       # explore every rising path, no memo
                        R, C = len(grid), len(grid[0])
                        def walk(r, c):
                            return 1 + max((walk(nr, nc) for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
                                            if 0 <= nr < R and 0 <= nc < C and grid[nr][nc] > grid[r][c]), default=0)
                        return max(walk(r, c) for r in range(R) for c in range(C))

                    rng = random.Random(88)
                    assert longest_rising([[9, 9, 4], [6, 6, 8], [2, 1, 1]]) == 4 and longest_rising([]) == 0
                    for _ in range(200):
                        g = [[rng.randrange(8) for _ in range(rng.randrange(1, 5))]]
                        g += [[rng.randrange(8) for _ in g[0]] for _ in range(rng.randrange(4))]
                        assert longest_rising(g) == brute(g)
                    print(longest_rising([[9, 9, 4], [6, 6, 8], [2, 1, 1]]))
                    ''', 'O(R·C) time and space.', 'All equal (answer 1), one row, recursion depth on large grids (use a topological order by value instead).', 'DFS without memo: exponential paths in the worst case.'),
            problem('DP-27', 'Every way to split a run-together key into dictionary words', 'Hard', 'Memoised recursion returning all splits',
                    'Return every sentence formed by splitting the string into dictionary words, sorted.', '`"catsanddog"` with {cat, cats, and, sand, dog} gives `["cat sand dog", "cats and dog"]`.',
                    ['Word Break (yes/no) is DP-08 style; here you must build the answers.', 'Memoise "all splits of the suffix starting at i".'],
                    'go(i) = for each dictionary word matching at i, prefix it to every split of go(j). Output can be exponential, so memoisation mainly prevents re-solving dead ends.',
                    '''
                    import random
                    from functools import lru_cache

                    def all_splits(s, words):
                        words = set(words)
                        @lru_cache(maxsize=None)
                        def go(i):
                            if i == len(s):
                                return ((),)
                            out = []
                            for j in range(i + 1, len(s) + 1):
                                if s[i:j] in words:
                                    out.extend((s[i:j],) + rest for rest in go(j))
                            return tuple(out)
                        return sorted(" ".join(parts) for parts in go(0))

                    def brute(s, words):                                   # every set of cut positions
                        out = []
                        for mask in range(1 << (len(s) - 1)):
                            parts, start = [], 0
                            for i in range(len(s) - 1):
                                if mask >> i & 1:
                                    parts.append(s[start:i + 1])
                                    start = i + 1
                            parts.append(s[start:])
                            if all(x in words for x in parts):
                                out.append(" ".join(parts))
                        return sorted(out)

                    assert all_splits("catsanddog", ["cat", "cats", "and", "sand", "dog"]) == ["cat sand dog", "cats and dog"]
                    assert all_splits("catsandog", ["cat", "cats", "and", "sand", "dog"]) == []
                    rng = random.Random(89)
                    for _ in range(300):
                        words = {"".join(rng.choices("ab", k=rng.randrange(1, 4))) for _ in range(rng.randrange(1, 6))}
                        s = "".join(rng.choices("ab", k=rng.randrange(1, 10)))
                        assert all_splits(s, words) == brute(s, words)
                    print(all_splits("catsanddog", ["cat", "cats", "and", "sand", "dog"]))
                    ''', 'Output-sensitive: O(n² + total output length) with memoisation; the output itself can be exponential.', 'No split exists (empty list), a word used many times, overlapping words.', 'Try every cut set: O(2ⁿ · n).'),
            problem('STR-21', 'Shortest log window containing a sequence of events in order', 'Hard', 'Forward scan then backward shrink',
                    'Return the shortest substring of the log that contains the pattern as a subsequence (the leftmost one if tied), or "" if none exists.', 'Log `"abcdebdde"`, pattern `"bde"` gives `"bcde"`.',
                    ['Scan forward until the whole pattern is matched: that fixes an end.', 'From that end, match the pattern backwards to find the latest possible start.'],
                    'Repeat: forward to the end of a match, backward to its tightest start, record it, then restart one after that start.',
                    '''
                    import random

                    def shortest_window(log, pattern):
                        best_len, best_start, i = float("inf"), 0, 0
                        while i < len(log):
                            j = 0
                            while i < len(log):                            # forward: complete the pattern
                                if log[i] == pattern[j]:
                                    j += 1
                                    if j == len(pattern):
                                        break
                                i += 1
                            if i == len(log):
                                break
                            end, j = i, len(pattern) - 1
                            while j >= 0:                                  # backward: tightest start for this end
                                if log[i] == pattern[j]:
                                    j -= 1
                                i -= 1
                            i += 1
                            if end - i + 1 < best_len:
                                best_len, best_start = end - i + 1, i
                            i += 1
                        return "" if best_len == float("inf") else log[best_start:best_start + best_len]

                    def is_subseq(t, w):
                        it = iter(w)
                        return all(ch in it for ch in t)

                    def brute(s, t):
                        for length in range(len(t), len(s) + 1):
                            for start in range(len(s) - length + 1):
                                if is_subseq(t, s[start:start + length]):
                                    return s[start:start + length]
                        return ""

                    rng = random.Random(90)
                    assert shortest_window("abcdebdde", "bde") == "bcde" and shortest_window("abc", "d") == ""
                    for _ in range(500):
                        s = "".join(rng.choices("abc", k=rng.randrange(12)))
                        t = "".join(rng.choices("abc", k=rng.randrange(1, 4)))
                        assert shortest_window(s, t) == brute(s, t), (s, t)
                    print(shortest_window("abcdebdde", "bde"))
                    ''', 'O(n·m) worst case, O(1) extra space.', 'No match, a pattern of one character, repeated characters in the pattern.', 'Check every window: O(n² · n). A next-occurrence table gives O(n·m) with simpler reasoning.'),
        ),
        chapter('hard-search-graphs', 'Problems: Hard Search, Backtracking and Graphs', 'Advanced',
            problem('GRF-21', 'Group services that call each other in cycles', 'Hard', 'Strongly connected components (Kosaraju)',
                    'Given directed "calls" edges, return the groups of services in which every service can reach every other (each group sorted, groups sorted).', 'Edges 0→1, 1→2, 2→0, 2→3 on 4 services give `[[0, 1, 2], [3]]`.',
                    ['Pass 1: DFS and record finish order.', 'Pass 2: on the reversed graph, start from the latest finisher; each search collects one component.'],
                    'Kosaraju with iterative DFS (no recursion limit): finish order on the graph, then flood-fill the reversed graph in reverse finish order.',
                    '''
                    import random
                    from collections import deque

                    def call_cycles(n, edges):
                        g, rg = [[] for _ in range(n)], [[] for _ in range(n)]
                        for a, b in edges:
                            g[a].append(b)
                            rg[b].append(a)
                        seen, order = [False] * n, []
                        for s in range(n):
                            if seen[s]:
                                continue
                            seen[s] = True
                            stack = [(s, iter(g[s]))]
                            while stack:
                                u, it = stack[-1]
                                for v in it:
                                    if not seen[v]:
                                        seen[v] = True
                                        stack.append((v, iter(g[v])))
                                        break
                                else:
                                    order.append(u)                        # u is finished
                                    stack.pop()
                        comp, groups = [-1] * n, []
                        for s in reversed(order):
                            if comp[s] != -1:
                                continue
                            comp[s], members, stack = len(groups), [s], [s]
                            while stack:
                                for v in rg[stack.pop()]:
                                    if comp[v] == -1:
                                        comp[v] = comp[s]
                                        members.append(v)
                                        stack.append(v)
                            groups.append(sorted(members))
                        return sorted(groups)

                    def brute(n, edges):
                        adj = [[] for _ in range(n)]
                        for a, b in edges:
                            adj[a].append(b)
                        def reach(s):
                            seen, q = {s}, deque([s])
                            while q:
                                for v in adj[q.popleft()]:
                                    if v not in seen:
                                        seen.add(v)
                                        q.append(v)
                            return seen
                        r = [reach(i) for i in range(n)]
                        groups = {tuple(j for j in range(n) if j in r[i] and i in r[j]) for i in range(n)}
                        return sorted(list(g) for g in groups)

                    assert call_cycles(4, [(0, 1), (1, 2), (2, 0), (2, 3)]) == [[0, 1, 2], [3]]
                    rng = random.Random(91)
                    for _ in range(300):
                        n = rng.randrange(1, 9)
                        edges = [(rng.randrange(n), rng.randrange(n)) for _ in range(rng.randrange(2 * n))]
                        assert call_cycles(n, edges) == brute(n, edges)
                    print(call_cycles(4, [(0, 1), (1, 2), (2, 0), (2, 3)]))
                    ''', 'O(V + E) time.', 'Self-loops, isolated services (their own group), deep chains (why the DFS is iterative).', 'Reachability from every node: O(V·(V + E)). Tarjan finds the same groups in one pass.'),
            problem('GRF-22', 'Shortest tour that touches every node', 'Hard', 'BFS over (node, visited-set bitmask)',
                    'In a connected undirected graph of up to about 12 nodes, return the length of the shortest walk that visits every node at least once. You may start and end anywhere and revisit nodes and edges.', 'Star graph with centre 0 and leaves 1, 2, 3 gives 4.',
                    ['The state is not just the node: it is (node, set of visited nodes).', 'Start BFS from every node at once.'],
                    'Multi-source BFS over states (node, mask); the first time the mask is full, the distance is the answer.',
                    '''
                    import random
                    from collections import deque
                    from itertools import permutations

                    def shortest_tour(adj):
                        n = len(adj)
                        if n <= 1:
                            return 0
                        full = (1 << n) - 1
                        q = deque((i, 1 << i, 0) for i in range(n))
                        seen = {(i, 1 << i) for i in range(n)}
                        while q:
                            u, mask, d = q.popleft()
                            for v in adj[u]:
                                nm = mask | 1 << v
                                if nm == full:
                                    return d + 1
                                if (v, nm) not in seen:
                                    seen.add((v, nm))
                                    q.append((v, nm, d + 1))

                    def brute(adj):                                        # best order of first visits
                        n = len(adj)
                        dist = []
                        for s in range(n):
                            d, q = {s: 0}, deque([s])
                            while q:
                                u = q.popleft()
                                for v in adj[u]:
                                    if v not in d:
                                        d[v] = d[u] + 1
                                        q.append(v)
                            dist.append(d)
                        return min(sum(dist[a][b] for a, b in zip(order, order[1:])) for order in permutations(range(n)))

                    rng = random.Random(92)
                    assert shortest_tour([[1, 2, 3], [0], [0], [0]]) == 4 and shortest_tour([[]]) == 0
                    for _ in range(150):
                        n = rng.randrange(1, 7)
                        edges = {(rng.randrange(i), i) for i in range(1, n)}                 # a random tree keeps it connected
                        edges |= {tuple(sorted(rng.sample(range(n), 2))) for _ in range(rng.randrange(n))} if n > 1 else set()
                        adj = [[] for _ in range(n)]
                        for a, b in edges:
                            adj[a].append(b)
                            adj[b].append(a)
                        assert shortest_tour(adj) == brute(adj)
                    print(shortest_tour([[1, 2, 3], [0], [0], [0]]))
                    ''', 'O(2ⁿ · n · degree) time, O(2ⁿ · n) states.', 'A single node (0), a path graph (n − 1), n beyond about 16 (the state space explodes).', 'Try every visiting order with BFS distances: O(n! · n).'),
            problem('GRF-23', 'Fewest firewall rules to remove to reach the target zone', 'Hard', '0-1 BFS with a deque',
                    'A grid has open cells (0) and blocked cells (1). Moving into a blocked cell costs one removal; moving into an open cell is free. Return the minimum removals to go from the top-left to the bottom-right corner.', '`[[0, 1, 1], [1, 1, 0], [1, 1, 0]]` gives 2.',
                    ['Edge weights are only 0 or 1.', 'Push 0-cost moves to the front of a deque and 1-cost moves to the back: it behaves like Dijkstra without a heap.'],
                    'Deque-based BFS with a distance table; relax a neighbour only if the new cost is smaller.',
                    '''
                    import heapq, random
                    from collections import deque

                    def min_removals(grid):
                        R, C = len(grid), len(grid[0])
                        INF = float("inf")
                        dist = [[INF] * C for _ in range(R)]
                        dist[0][0] = grid[0][0]
                        dq = deque([(0, 0)])
                        while dq:
                            r, c = dq.popleft()
                            for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                                if 0 <= nr < R and 0 <= nc < C:
                                    nd = dist[r][c] + grid[nr][nc]
                                    if nd < dist[nr][nc]:
                                        dist[nr][nc] = nd
                                        (dq.append if grid[nr][nc] else dq.appendleft)((nr, nc))
                        return dist[R - 1][C - 1]

                    def dijkstra(grid):
                        R, C = len(grid), len(grid[0])
                        best, heap = {}, [(grid[0][0], 0, 0)]
                        while heap:
                            d, r, c = heapq.heappop(heap)
                            if (r, c) in best:
                                continue
                            best[(r, c)] = d
                            for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                                if 0 <= nr < R and 0 <= nc < C and (nr, nc) not in best:
                                    heapq.heappush(heap, (d + grid[nr][nc], nr, nc))
                        return best[(R - 1, C - 1)]

                    rng = random.Random(93)
                    assert min_removals([[0, 1, 1], [1, 1, 0], [1, 1, 0]]) == 2 and min_removals([[0]]) == 0
                    for _ in range(300):
                        R, C = rng.randrange(1, 7), rng.randrange(1, 7)
                        g = [[rng.randrange(2) for _ in range(C)] for _ in range(R)]
                        assert min_removals(g) == dijkstra(g)
                    print(min_removals([[0, 1, 1], [1, 1, 0], [1, 1, 0]]))
                    ''', 'O(R·C) time: each cell is improved at most a few times.', 'A blocked start cell (counted), a 1 × 1 grid, an open path (0).', 'Dijkstra with a heap: O(R·C log(R·C)).'),
            problem('GRF-24', 'Fewest moves to restore a 2 × 3 tile board', 'Hard', 'BFS over board states',
                    'Tiles 1–5 and a blank (0) sit on a 2 × 3 board; a move slides a tile next to the blank into it. Return the fewest moves to reach `[[1, 2, 3], [4, 5, 0]]`, or −1 if impossible.', '`[[1, 2, 3], [4, 0, 5]]` gives 1; `[[4, 1, 2], [5, 0, 3]]` gives 5; `[[1, 2, 3], [5, 4, 0]]` gives −1.',
                    ['There are only 720 boards: BFS over all of them is cheap.', 'Encode a board as a tuple; precompute which positions neighbour each blank position.'],
                    'BFS from the start state; return the depth when the goal is popped, or −1 when the queue empties (half of all boards cannot reach the goal).',
                    '''
                    import random
                    from collections import deque

                    GOAL = (1, 2, 3, 4, 5, 0)
                    NEXT = {0: (1, 3), 1: (0, 2, 4), 2: (1, 5), 3: (0, 4), 4: (1, 3, 5), 5: (2, 4)}

                    def moves(state):
                        z = state.index(0)
                        for nz in NEXT[z]:
                            t = list(state)
                            t[z], t[nz] = t[nz], t[z]
                            yield tuple(t)

                    def fewest_moves(board):
                        start = tuple(v for row in board for v in row)
                        q, seen = deque([(start, 0)]), {start}
                        while q:
                            state, d = q.popleft()
                            if state == GOAL:
                                return d
                            for nxt in moves(state):
                                if nxt not in seen:
                                    seen.add(nxt)
                                    q.append((nxt, d + 1))
                        return -1

                    assert fewest_moves([[1, 2, 3], [4, 0, 5]]) == 1 and fewest_moves([[4, 1, 2], [5, 0, 3]]) == 5
                    assert fewest_moves([[1, 2, 3], [5, 4, 0]]) == -1
                    reachable, q = {GOAL}, deque([GOAL])                   # exactly half of the 720 boards are solvable
                    while q:
                        for nxt in moves(q.popleft()):
                            if nxt not in reachable:
                                reachable.add(nxt)
                                q.append(nxt)
                    assert len(reachable) == 360
                    rng = random.Random(94)
                    for _ in range(100):
                        state, steps = GOAL, rng.randrange(25)
                        for _ in range(steps):
                            state = rng.choice(list(moves(state)))
                        d = fewest_moves([list(state[:3]), list(state[3:])])
                        assert d <= steps and d % 2 == steps % 2           # the blank alternates colours like a chessboard
                    print(fewest_moves([[4, 1, 2], [5, 0, 3]]))
                    ''', 'O(states × moves) = O(720 · 3) here; in general O(V + E) of the state graph.', 'Already solved (0), unsolvable boards (−1, decided by permutation parity), bigger boards (use A* with a Manhattan-distance heuristic).', 'Depth-limited DFS: explores the same states many times.'),
            problem('TRE-19', 'K-th ancestor in a dataset lineage tree', 'Hard', 'Binary lifting',
                    'Each dataset has one parent (the root has −1). Answer many queries "what is the k-th ancestor of node v?" (−1 if it does not exist) in O(log n) each.', 'Parents `[−1, 0, 0, 1, 1, 2, 2]`: kth(3, 1) = 1, kth(5, 2) = 0, kth(6, 3) = −1.',
                    ['Store the 2ʲ-th ancestor of every node: up[j][v] = up[j−1][up[j−1][v]].', 'Decompose k into powers of two.'],
                    'Build log n tables; for a query, jump by 2ʲ for every set bit j of k, stopping at −1.',
                    '''
                    import random

                    class Lineage:
                        def __init__(self, parent):
                            n = len(parent)
                            self.up = [list(parent)]
                            for _ in range(1, max(1, n.bit_length())):
                                prev = self.up[-1]
                                self.up.append([-1 if prev[v] == -1 else prev[prev[v]] for v in range(n)])
                        def kth(self, node, k):
                            if k >= len(self.up[0]):                       # deeper than any path in the tree
                                return -1
                            j = 0
                            while k and node != -1:
                                if k & 1:
                                    node = self.up[j][node]
                                k >>= 1
                                j += 1
                            return node

                    def walk(parent, node, k):
                        while k and node != -1:
                            node, k = parent[node], k - 1
                        return node

                    tree = Lineage([-1, 0, 0, 1, 1, 2, 2])
                    assert (tree.kth(3, 1), tree.kth(5, 2), tree.kth(6, 3), tree.kth(4, 0)) == (1, 0, -1, 4)
                    rng = random.Random(95)
                    for _ in range(100):
                        n = rng.randrange(1, 40)
                        parent = [-1] + [rng.randrange(i) for i in range(1, n)]
                        t = Lineage(parent)
                        for _ in range(30):
                            v, k = rng.randrange(n), rng.randrange(n + 3)
                            assert t.kth(v, k) == walk(parent, v, k)
                    print(tree.kth(3, 1), tree.kth(5, 2), tree.kth(6, 3))
                    ''', 'O(n log n) build, O(log n) per query.', 'k = 0 (the node itself), k beyond the root, a chain-shaped tree (where walking is O(n)).', 'Walk up one parent at a time: O(depth) per query. The same table also gives lowest common ancestors in O(log n).'),
            problem('REC-06', 'Fill a 9 × 9 constraint grid', 'Hard', 'Backtracking with the most-constrained-cell heuristic',
                    'Fill the empty cells (0) of a 9 × 9 grid so each row, column and 3 × 3 box contains 1–9 exactly once. Return the filled grid, or None if impossible.', 'A grid with about 50 blanks is solved in milliseconds when you always fill the cell with the fewest candidates first.',
                    ['Keep sets of used digits per row, column and box.', 'Always branch on the empty cell with the fewest candidates: it fails fast.'],
                    'Recursive backtracking: choose the most constrained cell, try each candidate, undo on failure. Reject invalid givens up front.',
                    '''
                    import random

                    DIGITS = set(range(1, 10))

                    def solve(grid):
                        g = [row[:] for row in grid]
                        rows, cols, boxes = [set() for _ in range(9)], [set() for _ in range(9)], [set() for _ in range(9)]
                        empty = []
                        for r in range(9):
                            for c in range(9):
                                v, b = g[r][c], r // 3 * 3 + c // 3
                                if v:
                                    if v in rows[r] or v in cols[c] or v in boxes[b]:
                                        return None                        # contradictory givens
                                    rows[r].add(v); cols[c].add(v); boxes[b].add(v)
                                else:
                                    empty.append((r, c))
                        def go():
                            if not empty:
                                return True
                            best = None
                            for idx, (r, c) in enumerate(empty):
                                cand = DIGITS - rows[r] - cols[c] - boxes[r // 3 * 3 + c // 3]
                                if not cand:
                                    return False
                                if best is None or len(cand) < len(best[1]):
                                    best = (idx, cand)
                            idx, cand = best
                            r, c = empty.pop(idx)
                            b = r // 3 * 3 + c // 3
                            for v in sorted(cand):
                                g[r][c] = v
                                rows[r].add(v); cols[c].add(v); boxes[b].add(v)
                                if go():
                                    return True
                                rows[r].discard(v); cols[c].discard(v); boxes[b].discard(v)
                            g[r][c] = 0
                            empty.insert(idx, (r, c))
                            return False
                        return g if go() else None

                    def valid(g):
                        units = [g[r] for r in range(9)] + [[g[r][c] for r in range(9)] for c in range(9)]
                        units += [[g[r][c] for r in range(br, br + 3) for c in range(bc, bc + 3)] for br in (0, 3, 6) for bc in (0, 3, 6)]
                        return all(sorted(u) == list(range(1, 10)) for u in units)

                    rng = random.Random(96)
                    for _ in range(15):
                        digits = rng.sample(range(1, 10), 9)                # a shuffled valid grid, then blanks
                        full = [[digits[(3 * (r % 3) + r // 3 + c) % 9] for c in range(9)] for r in range(9)]
                        puzzle = [[0 if rng.random() < 0.6 else v for v in row] for row in full]
                        out = solve(puzzle)
                        assert out and valid(out) and all(puzzle[r][c] in (0, out[r][c]) for r in range(9) for c in range(9))
                    bad = [[0] * 9 for _ in range(9)]
                    bad[0][0] = bad[0][5] = 7
                    assert solve(bad) is None
                    print("blanks filled:", sum(v == 0 for row in puzzle for v in row))
                    ''', 'Exponential in the worst case; the heuristic keeps typical puzzles to a few hundred steps.', 'Contradictory givens, puzzles with many solutions (returns one), an empty grid.', 'Fill cells in reading order without the heuristic: correct but can take orders of magnitude longer.'),
            problem('REC-07', 'Find every catalogue term hidden in a letter grid', 'Hard', 'Trie + DFS from each cell',
                    'Words are formed from adjacent cells (up, down, left, right), using each cell at most once per word. Return which of the given terms appear, sorted.', 'Grid rows `oaan`, `etae`, `ihkr`, `iflv` with terms oath, pea, eat, rain give `["eat", "oath"]`.',
                    ['Searching each word separately repeats work for shared prefixes.', 'Walk the grid and a trie together: stop as soon as the path is not a prefix of any term.'],
                    'Build a trie of the terms; DFS from every cell following trie children, recording terms at end markers.',
                    '''
                    import random

                    def find_terms(grid, terms):
                        trie = {}
                        for w in terms:
                            node = trie
                            for ch in w:
                                node = node.setdefault(ch, {})
                            node["$"] = w
                        R, C, found = len(grid), len(grid[0]), set()
                        def dfs(r, c, node, used):
                            nxt = node.get(grid[r][c])
                            if nxt is None:
                                return                                     # no term continues this way
                            if "$" in nxt:
                                found.add(nxt["$"])
                            used.add((r, c))
                            for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                                if 0 <= nr < R and 0 <= nc < C and (nr, nc) not in used:
                                    dfs(nr, nc, nxt, used)
                            used.discard((r, c))
                        for r in range(R):
                            for c in range(C):
                                dfs(r, c, trie, set())
                        return sorted(found)

                    def exists(grid, w):                                   # one word at a time
                        R, C = len(grid), len(grid[0])
                        def go(r, c, i, used):
                            if grid[r][c] != w[i]:
                                return False
                            if i == len(w) - 1:
                                return True
                            used = used | {(r, c)}
                            return any(go(nr, nc, i + 1, used) for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))
                                       if 0 <= nr < R and 0 <= nc < C and (nr, nc) not in used)
                        return any(go(r, c, 0, frozenset()) for r in range(R) for c in range(C))

                    grid = ["oaan", "etae", "ihkr", "iflv"]
                    assert find_terms(grid, ["oath", "pea", "eat", "rain"]) == ["eat", "oath"]
                    rng = random.Random(97)
                    for _ in range(200):
                        g = ["".join(rng.choices("ab", k=3)) for _ in range(3)]
                        terms = {"".join(rng.choices("ab", k=rng.randrange(1, 7))) for _ in range(6)}
                        assert find_terms(g, terms) == sorted(w for w in terms if exists(g, w))
                    print(find_terms(grid, ["oath", "pea", "eat", "rain"]))
                    ''', 'O(R·C·4·3^(L−1)) in the worst case for longest term length L; the trie prunes most paths in practice.', 'A term needing a cell twice (not allowed), duplicate terms, single-letter terms.', 'Search each term separately: repeats shared prefixes, O(terms × R·C·3^L).'),
            problem('SRT-10', 'Split ordered partitions across m workers to minimise the busiest', 'Hard', 'Binary search on the answer + greedy check',
                    'Partition sizes must be assigned to m workers as consecutive runs (order kept, every worker gets at least one). Minimise the largest total any worker gets.', 'Sizes `[7, 2, 5, 10, 8]` with m = 2 gives 18.',
                    ['For a candidate limit L, a greedy pass tells you how many workers are needed.', 'Feasibility is monotone in L, so binary search between max(sizes) and sum(sizes).'],
                    'Binary search the smallest limit whose greedy split uses at most m workers (fewer is fine: any run can be split further without raising the maximum).',
                    '''
                    import random
                    from itertools import combinations

                    def min_busiest(sizes, m):
                        def workers_needed(limit):
                            count, current = 1, 0
                            for s in sizes:
                                if current + s > limit:
                                    count, current = count + 1, s
                                else:
                                    current += s
                            return count
                        lo, hi = max(sizes), sum(sizes)
                        while lo < hi:
                            mid = (lo + hi) // 2
                            if workers_needed(mid) <= m:
                                hi = mid
                            else:
                                lo = mid + 1
                        return lo

                    def brute(sizes, m):
                        n, best = len(sizes), float("inf")
                        for cuts in combinations(range(1, n), m - 1):
                            bounds = (0,) + cuts + (n,)
                            best = min(best, max(sum(sizes[a:b]) for a, b in zip(bounds, bounds[1:])))
                        return best

                    rng = random.Random(98)
                    assert min_busiest([7, 2, 5, 10, 8], 2) == 18 and min_busiest([1, 2, 3, 4, 5], 2) == 9 and min_busiest([4], 1) == 4
                    for _ in range(400):
                        sizes = [rng.randrange(10) for _ in range(rng.randrange(1, 9))]
                        m = rng.randrange(1, len(sizes) + 1)
                        assert min_busiest(sizes, m) == brute(sizes, m)
                    print(min_busiest([7, 2, 5, 10, 8], 2))
                    ''', 'O(n log(sum)) time, O(1) space.', 'm = 1 (the sum), m = n (the maximum), zero-sized partitions.', 'Every set of cut positions: O(C(n, m)). A DP over (prefix, workers) is O(n²·m).'),
        ),
    ]
