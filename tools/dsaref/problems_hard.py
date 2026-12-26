"""Hard problems, set A (19) for the FAANG Coding track. Original statements; solutions run at build time and are
checked against brute force or a trusted library implementation on random inputs."""
from dsaref.kit import chapter, p, problem


def chapters():
    return [
        chapter('hard-arrays-strings', 'Problems: Hard Arrays, Windows and Strings', 'Advanced',
            p('Hard problems usually combine two ideas (a window plus a heap, sorting plus counting, a parser plus precedence) or need a proof that a greedy choice is safe. Budget 35 to 45 minutes: state the brute force first, then improve it. Every solution below is checked against a brute force or a standard library on random inputs.'),
            problem('ARR-35', 'Smallest unused positive id', 'Hard', 'Cyclic placement in place',
                    'Return the smallest positive integer missing from an unsorted list of ids (which may contain negatives, zeros and duplicates), in O(n) time and O(1) extra space.', '`[3, 4, −1, 1]` gives 2; `[7, 8, 9]` gives 1.',
                    ['The answer is between 1 and n + 1.', 'Put each value v in 1..n at index v − 1 by swapping.'],
                    'Swap values into their home positions (skipping out-of-range values and duplicates); the first index i whose value is not i + 1 gives the answer.',
                    '''
                    import random

                    def smallest_unused(ids):
                        xs, n = list(ids), len(ids)                        # copy: leave the caller's list alone
                        for i in range(n):
                            while 1 <= xs[i] <= n and xs[xs[i] - 1] != xs[i]:
                                j = xs[i] - 1
                                xs[i], xs[j] = xs[j], xs[i]
                        for i in range(n):
                            if xs[i] != i + 1:
                                return i + 1
                        return n + 1

                    def brute(ids):
                        present, k = set(ids), 1
                        while k in present:
                            k += 1
                        return k

                    rng = random.Random(61)
                    assert smallest_unused([3, 4, -1, 1]) == 2 and smallest_unused([7, 8, 9]) == 1 and smallest_unused([]) == 1 and smallest_unused([1, 2, 3]) == 4
                    assert all(smallest_unused(x) == brute(x) for x in ([rng.randrange(-3, 10) for _ in range(rng.randrange(10))] for _ in range(500)))
                    print(smallest_unused([3, 4, -1, 1]))
                    ''', 'O(n) time (each swap places one value permanently), O(1) extra.', 'Duplicates (the `xs[j] != xs[i]` check prevents infinite swapping), all values out of range.', 'Sort then scan: O(n log n); a set: O(n) space.'),
            problem('ARR-36', 'For each day, how many later days had lower load', 'Hard', 'Merge sort with counting',
                    'For every day, count the later days whose load was strictly lower.', '`[5, 2, 6, 1]` gives `[2, 1, 1, 0]`.',
                    ['While merging two sorted halves, the right-half elements already placed before a left element are exactly the smaller later ones.'],
                    'Merge sort over indexes; when a left element is placed, add the number of right elements placed before it.',
                    '''
                    import random

                    def later_lower(loads):
                        counts = [0] * len(loads)
                        def sort(idx):
                            if len(idx) <= 1:
                                return idx
                            mid = len(idx) // 2
                            left, right = sort(idx[:mid]), sort(idx[mid:])
                            merged, j = [], 0
                            for i in left:
                                while j < len(right) and loads[right[j]] < loads[i]:
                                    merged.append(right[j])
                                    j += 1
                                counts[i] += j                             # right elements smaller than loads[i]
                                merged.append(i)
                            return merged + right[j:]
                        sort(list(range(len(loads))))
                        return counts

                    brute = lambda xs: [sum(xs[j] < xs[i] for j in range(i + 1, len(xs))) for i in range(len(xs))]
                    rng = random.Random(62)
                    assert later_lower([5, 2, 6, 1]) == [2, 1, 1, 0] and later_lower([]) == []
                    assert all(later_lower(x) == brute(x) for x in ([rng.randrange(6) for _ in range(rng.randrange(12))] for _ in range(500)))
                    print(later_lower([5, 2, 6, 1]))
                    ''', 'O(n log n) time, O(n) space.', 'Equal loads do not count (strictly lower), empty input.', 'Compare every pair: O(n²). A Fenwick tree over value ranks also gives O(n log n).'),
            problem('ARR-37', 'Windows whose total falls in a budget band', 'Hard', 'Merge sort on prefix sums',
                    'Count contiguous windows whose total lies in [low, high]. Values can be negative.', '`[−2, 5, −1]` with band [−2, 2] gives 3.',
                    ['A window total is prefix[j] − prefix[i] with i < j.', 'During a merge sort of prefix sums, count pairs across the halves with two moving pointers.'],
                    'Sort prefix sums by merge sort; for each left prefix p, two pointers find right prefixes in [p + low, p + high].',
                    '''
                    import heapq, random

                    def count_band(xs, low, high):
                        prefix = [0]
                        for x in xs:
                            prefix.append(prefix[-1] + x)
                        def sort_count(a):
                            if len(a) <= 1:
                                return a, 0
                            mid = len(a) // 2
                            left, cl = sort_count(a[:mid])
                            right, cr = sort_count(a[mid:])
                            count, i, j = cl + cr, 0, 0
                            for p in left:                                 # left is sorted, so i and j only move forward
                                while i < len(right) and right[i] - p < low:
                                    i += 1
                                while j < len(right) and right[j] - p <= high:
                                    j += 1
                                count += j - i
                            return list(heapq.merge(left, right)), count
                        return sort_count(prefix)[1]

                    brute = lambda xs, lo, hi: sum(lo <= sum(xs[i:j]) <= hi for i in range(len(xs)) for j in range(i + 1, len(xs) + 1))
                    rng = random.Random(63)
                    assert count_band([-2, 5, -1], -2, 2) == 3 and count_band([], 0, 0) == 0
                    for _ in range(300):
                        xs = [rng.randrange(-5, 6) for _ in range(rng.randrange(10))]
                        lo = rng.randrange(-5, 5)
                        hi = lo + rng.randrange(6)
                        assert count_band(xs, lo, hi) == brute(xs, lo, hi)
                    print(count_band([-2, 5, -1], -2, 2))
                    ''', 'O(n log n) time.', 'Negative values (so a sliding window does not work), low = high.', 'Every window: O(n²).'),
            problem('WIN-10', 'Rolling median latency over the last k requests', 'Hard', 'Two heaps with lazy deletion',
                    'Return the median of every window of k consecutive latencies.', '`[1, 3, −1, −3, 5, 3, 6, 7]` with k = 3 gives `[1, −1, −1, 3, 5, 6]`.',
                    ['Two heaps give the median of a growing set (Mock 7).', 'Heaps cannot delete from the middle: mark values as deleted and drop them when they reach the top.'],
                    'A max-heap for the lower half and a min-heap for the upper half with sizes counted separately; outgoing values go into a "delayed" map and are pruned when they surface.',
                    '''
                    import heapq, random, statistics
                    from collections import defaultdict

                    def rolling_median(xs, k):
                        lo, hi, delayed = [], [], defaultdict(int)       # lo holds negated values
                        size = {"lo": 0, "hi": 0}
                        def prune(heap, sign):
                            while heap and delayed[sign * heap[0]]:
                                delayed[sign * heap[0]] -= 1
                                heapq.heappop(heap)
                        def balance():
                            if size["lo"] > size["hi"] + 1:
                                heapq.heappush(hi, -heapq.heappop(lo)); size["lo"] -= 1; size["hi"] += 1
                                prune(lo, -1)
                            elif size["lo"] < size["hi"]:
                                heapq.heappush(lo, -heapq.heappop(hi)); size["hi"] -= 1; size["lo"] += 1
                                prune(hi, 1)
                        out = []
                        for i, x in enumerate(xs):
                            if not lo or x <= -lo[0]:
                                heapq.heappush(lo, -x); size["lo"] += 1
                            else:
                                heapq.heappush(hi, x); size["hi"] += 1
                            balance()
                            if i >= k:
                                old = xs[i - k]
                                delayed[old] += 1
                                if old <= -lo[0]:
                                    size["lo"] -= 1
                                    prune(lo, -1)
                                else:
                                    size["hi"] -= 1
                                    prune(hi, 1)
                                balance()
                            if i >= k - 1:
                                out.append(-lo[0] if k % 2 else (-lo[0] + hi[0]) / 2)
                        return out

                    rng = random.Random(64)
                    assert rolling_median([1, 3, -1, -3, 5, 3, 6, 7], 3) == [1, -1, -1, 3, 5, 6]
                    for _ in range(500):
                        xs, k = [rng.randrange(6) for _ in range(rng.randrange(1, 15))], rng.randrange(1, 6)
                        assert rolling_median(xs, k) == [statistics.median(xs[i - k + 1:i + 1]) for i in range(k - 1, len(xs))]
                    print(rolling_median([1, 3, -1, -3, 5, 3, 6, 7], 3))
                    ''', 'O(n log n) time; heaps may hold up to O(n) stale entries in the worst case.', 'Duplicates (deletion is by value, which is safe because equal values are interchangeable), k = 1, even k.', 'Sort each window: O(n·k log k). A sorted list with `bisect.insort` is O(n·k) and often fast enough; a balanced tree or `sortedcontainers` gives O(n log k).'),
            problem('WIN-11', 'Longest stretch where every event type appears at least k times', 'Hard', 'Divide and conquer on a splitting character',
                    'Return the length of the longest contiguous stretch in which every event type that appears does so at least k times.', '`"ababbc"` with k = 2 gives 5 (`"ababb"`).',
                    ['A type occurring fewer than k times in the whole string can never be inside the answer.', 'Split on it and solve each piece.'],
                    'If every type in the string occurs at least k times, the whole string is the answer; otherwise split on a rare type and recurse.',
                    '''
                    import random
                    from collections import Counter

                    def longest_at_least_k(s, k):
                        if len(s) < k:
                            return 0
                        counts = Counter(s)
                        for ch in counts:
                            if counts[ch] < k:
                                return max(longest_at_least_k(part, k) for part in s.split(ch))
                        return len(s)

                    def brute(s, k):
                        return max((j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1)
                                    if min(Counter(s[i:j]).values()) >= k), default=0)

                    rng = random.Random(65)
                    assert longest_at_least_k("ababbc", 2) == 5 and longest_at_least_k("aaabb", 3) == 3 and longest_at_least_k("", 1) == 0
                    assert all(longest_at_least_k(s, k) == brute(s, k) for s, k in
                               (("".join(rng.choices("abc", k=rng.randrange(12))), rng.randrange(1, 4)) for _ in range(400)))
                    print(longest_at_least_k("ababbc", 2))
                    ''', 'O(n · alphabet) time: each recursion level removes at least one type.', 'k = 1 (the whole string), k larger than the string.', 'Count every window: O(n² · alphabet).'),
            problem('STR-18', 'Match table names against a pattern with . and *', 'Hard', '2-D DP (memoised recursion)',
                    'A pattern uses "." for any single character and "x*" for zero or more of the preceding element. Return whether the pattern matches the whole name.', '`"aab"` matches `"c*a*b"`; `"ab"` matches `".*"`.',
                    ['"x*" either matches nothing (skip two pattern characters) or eats one matching character and stays.'],
                    'dp(i, j) = does text[i:] match pattern[j:]; memoise. The star case tries "skip" and "consume one".',
                    '''
                    import random, re
                    from functools import lru_cache

                    def matches(text, pattern):
                        @lru_cache(maxsize=None)
                        def dp(i, j):
                            if j == len(pattern):
                                return i == len(text)
                            first = i < len(text) and pattern[j] in (text[i], ".")
                            if j + 1 < len(pattern) and pattern[j + 1] == "*":
                                return dp(i, j + 2) or (first and dp(i + 1, j))
                            return first and dp(i + 1, j + 1)
                        return dp(0, 0)

                    rng = random.Random(66)
                    assert matches("aab", "c*a*b") and matches("ab", ".*") and not matches("mississippi", "mis*is*p*.")
                    for _ in range(500):
                        pattern = "".join(rng.choice("ab.") + ("*" if rng.random() < 0.4 else "") for _ in range(rng.randrange(5)))
                        text = "".join(rng.choices("ab", k=rng.randrange(6)))
                        assert matches(text, pattern) == bool(re.fullmatch(pattern, text)), (text, pattern)
                    print(matches("aab", "c*a*b"))
                    ''', 'O(n·m) time and space.', 'Empty text or pattern, ".*" matching everything, a star that matches zero characters.', 'Plain recursion without memoisation: exponential on patterns like "a*a*a*…".'),
            problem('STR-19', 'Match file paths with ? and *', 'Hard', 'Greedy with backtracking to the last star',
                    'A glob pattern uses "?" for one character and "*" for any sequence (including empty). Return whether it matches the whole path.', '`"adceb"` matches `"*a*b"`; `"acdcb"` does not match `"a*c?b"`.',
                    ['When a mismatch happens after a "*", let that star absorb one more character and retry.'],
                    'Two pointers; remember the position of the last star and where its match started; on a mismatch, extend the star\'s match by one.',
                    '''
                    import fnmatch, random

                    def glob_match(path, pattern):
                        i = j = 0
                        star, mark = -1, 0
                        while i < len(path):
                            if j < len(pattern) and pattern[j] in ("?", path[i]):
                                i, j = i + 1, j + 1
                            elif j < len(pattern) and pattern[j] == "*":
                                star, mark = j, i
                                j += 1
                            elif star != -1:
                                j, mark = star + 1, mark + 1           # the star absorbs one more character
                                i = mark
                            else:
                                return False
                        while j < len(pattern) and pattern[j] == "*":
                            j += 1
                        return j == len(pattern)

                    rng = random.Random(67)
                    assert glob_match("adceb", "*a*b") and not glob_match("acdcb", "a*c?b") and glob_match("", "*") and not glob_match("", "?")
                    for _ in range(500):
                        pattern = "".join(rng.choices("ab?*", k=rng.randrange(6)))
                        path = "".join(rng.choices("ab", k=rng.randrange(7)))
                        assert glob_match(path, pattern) == fnmatch.fnmatchcase(path, pattern), (path, pattern)
                    print(glob_match("adceb", "*a*b"))
                    ''', 'O(n·m) worst case, usually close to linear; O(1) space.', 'Consecutive stars, trailing stars, empty path.', 'DP over (i, j): O(n·m) time and space; plain recursion is exponential.'),
            problem('STR-20', 'Wrap a log message into fully justified lines', 'Hard', 'Greedy line filling + careful spacing',
                    'Pack words greedily into lines of exactly `width` characters. Spread extra spaces as evenly as possible, with more on the left; the last line and one-word lines are left-aligned and padded on the right.', 'Words "This is an example of text justification." with width 16 give `"This    is    an"`, `"example  of text"`, `"justification.  "`.',
                    ['First decide which words fit on each line, then distribute spaces.', '`divmod(extra spaces, gaps)` gives the base width and how many gaps get one more.'],
                    'Fill each line while the words plus single spaces fit; then pad gaps with base spaces and one extra for the first `remainder` gaps.',
                    '''
                    import random

                    def justify(words, width):
                        lines, i = [], 0
                        while i < len(words):
                            j, length = i, 0
                            while j < len(words) and length + len(words[j]) + (j - i) <= width:
                                length += len(words[j])
                                j += 1
                            gaps = j - i - 1
                            if j == len(words) or gaps == 0:
                                line = " ".join(words[i:j]).ljust(width)
                            else:
                                base, extra = divmod(width - length, gaps)
                                line = "".join(w + " " * (base + (g < extra)) for g, w in enumerate(words[i:j - 1])) + words[j - 1]
                            lines.append(line)
                            i = j
                        return lines

                    out = justify("This is an example of text justification.".split(), 16)
                    assert out == ["This    is    an", "example  of text", "justification.  "]
                    rng = random.Random(68)
                    for _ in range(300):
                        width = rng.randrange(5, 20)
                        words = ["x" * rng.randrange(1, width + 1) for _ in range(rng.randrange(1, 12))]
                        lines = justify(words, width)
                        assert all(len(line) == width for line in lines)
                        assert " ".join(" ".join(lines).split()) == " ".join(words)               # nothing lost or reordered
                        for line in lines[:-1]:
                            gaps = [len(g) for g in line.rstrip().split("x") if g]
                            assert all(a >= b for a, b in zip(gaps, gaps[1:])) and (not gaps or max(gaps) - min(gaps) <= 1)
                    print("\\n".join(f"|{line}|" for line in out))
                    ''', 'O(total characters).', 'A single word per line, the last line, words exactly the width.', 'There is no clever shortcut: the difficulty is the exact rules, so test them as properties.'),
        ),
        chapter('hard-stacks-heaps-design', 'Problems: Hard Stacks, Heaps and Data Structure Design', 'Advanced',
            problem('STK-10', 'Largest rectangle of free rack slots', 'Hard', 'Histogram per row + monotonic stack',
                    'A grid marks free slots with "1". Return the area of the largest all-free rectangle.', '`["10100", "10111", "11111", "10010"]` gives 6.',
                    ['Each row turns the grid into a histogram of free heights above it.', 'Largest rectangle in a histogram is STK-01.'],
                    'Update column heights row by row and run the monotonic-stack histogram algorithm on each row.',
                    '''
                    import random

                    def largest_in_histogram(heights):
                        stack, best = [], 0
                        for i, h in enumerate(heights + [0]):
                            start = i
                            while stack and stack[-1][1] >= h:
                                idx, height = stack.pop()
                                best = max(best, height * (i - idx))
                                start = idx
                            stack.append((start, h))
                        return best

                    def largest_free_rectangle(grid):
                        if not grid:
                            return 0
                        heights, best = [0] * len(grid[0]), 0
                        for row in grid:
                            heights = [h + 1 if ch == "1" else 0 for h, ch in zip(heights, row)]
                            best = max(best, largest_in_histogram(heights))
                        return best

                    def brute(grid):
                        rows, cols, best = len(grid), len(grid[0]), 0
                        for r1 in range(rows):
                            for r2 in range(r1, rows):
                                for c1 in range(cols):
                                    for c2 in range(c1, cols):
                                        if all(grid[r][c] == "1" for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)):
                                            best = max(best, (r2 - r1 + 1) * (c2 - c1 + 1))
                        return best

                    rng = random.Random(69)
                    assert largest_free_rectangle(["10100", "10111", "11111", "10010"]) == 6 and largest_free_rectangle([]) == 0
                    for _ in range(200):
                        cols = rng.randrange(1, 6)
                        g = ["".join(rng.choices("01", weights=[1, 3], k=cols)) for _ in range(rng.randrange(1, 6))]
                        assert largest_free_rectangle(g) == brute(g)
                    print(largest_free_rectangle(["10100", "10111", "11111", "10010"]))
                    ''', 'O(rows × cols) time, O(cols) space.', 'No free slots, one row, one column.', 'Check every rectangle: O(rows² × cols² × area).'),
            problem('STK-11', 'Longest well-formed bracket run in a log', 'Hard', 'Stack of indexes with a base marker',
                    'Return the length of the longest contiguous substring of well-formed brackets.', '`")()())"` gives 4.',
                    ['Keep the index of the last unmatched ")" as a base.', 'After a match, the length is the current index minus the index below on the stack.'],
                    'Stack starts with −1. Push indexes of "("; on ")", pop; if the stack is empty, push this index as the new base, else measure from the new top.',
                    '''
                    import random

                    def longest_valid(s):
                        stack, best = [-1], 0
                        for i, ch in enumerate(s):
                            if ch == "(":
                                stack.append(i)
                            else:
                                stack.pop()
                                if not stack:
                                    stack.append(i)                       # new base after an unmatched ")"
                                else:
                                    best = max(best, i - stack[-1])
                        return best

                    def ok(t):
                        depth = 0
                        for ch in t:
                            depth += 1 if ch == "(" else -1
                            if depth < 0:
                                return False
                        return depth == 0

                    brute = lambda s: max((j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1) if ok(s[i:j])), default=0)
                    rng = random.Random(70)
                    assert longest_valid(")()())") == 4 and longest_valid("(()") == 2 and longest_valid("") == 0
                    assert all(longest_valid(s) == brute(s) for s in ("".join(rng.choices("()", k=rng.randrange(14))) for _ in range(500)))
                    print(longest_valid(")()())"))
                    ''', 'O(n) time, O(n) space.', 'Leading ")", unmatched "(" at the end, nested runs.', 'Check every substring: O(n³). A two-pass counter method uses O(1) space.'),
            problem('STK-12', 'Evaluate a config expression with precedence', 'Hard', 'Recursive descent parser',
                    'Evaluate an expression with integers, + − × ÷ (integer division truncating towards zero), unary minus and parentheses, respecting precedence, without `eval`.', '`"2 + 3 * (4 - 1)"` gives 11; `"14 / 3 * 2"` gives 8.',
                    ['One function per precedence level: expression (+ −), term (× ÷), factor (number, parentheses, unary minus).'],
                    'Tokenise with a regex; a recursive-descent parser evaluates as it parses, left-associatively at each level.',
                    '''
                    import random, re

                    def evaluate(expr):
                        tokens, pos = re.findall(r"\\d+|[-+*/()]", expr), 0
                        def peek():
                            return tokens[pos] if pos < len(tokens) else None
                        def take():
                            nonlocal pos
                            pos += 1
                            return tokens[pos - 1]
                        def expression():
                            value = term()
                            while peek() in ("+", "-"):
                                op, rhs = take(), term()
                                value = value + rhs if op == "+" else value - rhs
                            return value
                        def term():
                            value = factor()
                            while peek() in ("*", "/"):
                                op, rhs = take(), factor()
                                value = value * rhs if op == "*" else int(value / rhs)
                            return value
                        def factor():
                            tok = take()
                            if tok == "(":
                                value = expression()
                                if take() != ")":
                                    raise ValueError("missing )")
                                return value
                            if tok == "-":
                                return -factor()
                            return int(tok)
                        result = expression()
                        if pos != len(tokens):
                            raise ValueError("unexpected token " + tokens[pos])
                        return result

                    def gen(rng, depth=0):
                        if depth > 2 or rng.random() < 0.35:
                            return str(rng.randrange(20))
                        s = gen(rng, depth + 1) + "".join(rng.choice(["+", "-", "*", " * ", " - "]) + gen(rng, depth + 1) for _ in range(rng.randrange(1, 3)))
                        return f"({s})" if rng.random() < 0.5 else s

                    rng = random.Random(71)
                    assert evaluate("2 + 3 * (4 - 1)") == 11 and evaluate("14 / 3 * 2") == 8 and evaluate("-7 / 2") == -3 and evaluate("-(2 + 3) * 2") == -10
                    for _ in range(500):
                        e = gen(rng)
                        assert evaluate(e) == eval(e), e                    # eval only checks the generated test cases
                    print(evaluate("2 + 3 * (4 - 1)"), evaluate("14 / 3 * 2"))
                    ''', 'O(n) time, O(depth) recursion.', 'Unary minus, division truncation (Python\'s `//` floors), unbalanced parentheses, trailing tokens.', 'Shunting-yard to postfix, then evaluate: also O(n) and avoids recursion.'),
            problem('HEP-08', 'Pick k projects to grow capital', 'Hard', 'Two heaps (affordable by profit)',
                    'Each project needs a minimum capital to start (not spent) and adds its profit when done. Starting with some capital, complete at most k projects one after another to maximise final capital.', 'Capital 0, k = 2, projects (cost, profit) (0, 1), (1, 2), (1, 3) gives 4.',
                    ['At each step, the best choice is the most profitable project you can afford now.', 'Unlock projects in order of their required capital.'],
                    'Sort projects by required capital; repeatedly move newly affordable ones into a max-heap by profit and take the top.',
                    '''
                    import heapq, random

                    def max_capital(k, capital, projects):
                        projects, heap, i = sorted(projects), [], 0
                        for _ in range(k):
                            while i < len(projects) and projects[i][0] <= capital:
                                heapq.heappush(heap, -projects[i][1])
                                i += 1
                            if not heap:
                                break
                            capital -= heapq.heappop(heap)
                        return capital

                    def brute(k, capital, projects):
                        best = capital
                        def go(cap, left, used):
                            nonlocal best
                            best = max(best, cap)
                            if left == 0:
                                return
                            for idx, (need, gain) in enumerate(projects):
                                if idx not in used and need <= cap:
                                    go(cap + gain, left - 1, used | {idx})
                        go(capital, k, frozenset())
                        return best

                    rng = random.Random(72)
                    assert max_capital(2, 0, [(0, 1), (1, 2), (1, 3)]) == 4 and max_capital(3, 0, [(1, 5)]) == 0
                    for _ in range(300):
                        projects = [(rng.randrange(6), rng.randrange(5)) for _ in range(rng.randrange(6))]
                        k, cap = rng.randrange(1, 4), rng.randrange(3)
                        assert max_capital(k, cap, projects) == brute(k, cap, projects)
                    print(max_capital(2, 0, [(0, 1), (1, 2), (1, 3)]))
                    ''', 'O(n log n) time.', 'Nothing affordable (stop early), k larger than the number of projects.', 'Search every order of projects: exponential.'),
            problem('HEP-09', 'Shortest time range with an event from every server', 'Hard', 'K-way merge tracking the window',
                    'Each server gives sorted event times. Return the smallest range [a, b] that contains at least one event from every server (smaller width first, then smaller a).', 'Servers `[4, 10, 15, 24, 26]`, `[0, 9, 12, 20]`, `[5, 18, 22, 30]` give (20, 24).',
                    ['Keep one pointer per server; the range is from the smallest to the largest current value.', 'Only advancing the smallest can shrink the range.'],
                    'A heap of the current value from each list plus the current maximum; pop the minimum, record the range, push that list\'s next value; stop when a list runs out.',
                    '''
                    import heapq, random

                    def smallest_range(lists):
                        heap = [(lst[0], i, 0) for i, lst in enumerate(lists)]
                        heapq.heapify(heap)
                        hi = max(lst[0] for lst in lists)
                        best = (heap[0][0], hi)
                        while True:
                            lo, i, j = heapq.heappop(heap)
                            if hi - lo < best[1] - best[0]:
                                best = (lo, hi)
                            if j + 1 == len(lists[i]):
                                return best
                            nxt = lists[i][j + 1]
                            hi = max(hi, nxt)
                            heapq.heappush(heap, (nxt, i, j + 1))

                    def brute(lists):
                        values = sorted({v for lst in lists for v in lst})
                        ok = lambda a, b: all(any(a <= v <= b for v in lst) for lst in lists)
                        return min(((a, b) for a in values for b in values if a <= b and ok(a, b)), key=lambda r: (r[1] - r[0], r[0]))

                    rng = random.Random(73)
                    assert smallest_range([[4, 10, 15, 24, 26], [0, 9, 12, 20], [5, 18, 22, 30]]) == (20, 24)
                    for _ in range(300):
                        lists = [sorted(rng.sample(range(30), rng.randrange(1, 5))) for _ in range(rng.randrange(1, 4))]
                        assert smallest_range(lists) == brute(lists)
                    print(smallest_range([[4, 10, 15, 24, 26], [0, 9, 12, 20], [5, 18, 22, 30]]))
                    ''', 'O(N log k) for N events across k servers.', 'One server (range of width 0), equal values across servers.', 'Try every pair of values as the range: O(N² · N).'),
            problem('HEP-10', 'Earliest time a robot can cross a flooding hall', 'Hard', 'Dijkstra on the minimax path',
                    'Water rises one unit per minute. A robot can move between adjacent cells (4 directions) whose elevation is at most the water level. Return the earliest minute it can get from top-left to bottom-right of an n × n hall.', '`[[0, 2], [1, 3]]` gives 3.',
                    ['The cost of a path is its highest cell.', 'Dijkstra works with "max" in place of "+".'],
                    'A min-heap of (highest elevation on the path so far, cell); the first time the target is popped, that value is the answer.',
                    '''
                    import heapq, random
                    from collections import deque

                    def earliest_crossing(elev):
                        n = len(elev)
                        heap, seen = [(elev[0][0], 0, 0)], {(0, 0)}
                        while heap:
                            t, r, c = heapq.heappop(heap)
                            if (r, c) == (n - 1, n - 1):
                                return t
                            for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                                if 0 <= nr < n and 0 <= nc < n and (nr, nc) not in seen:
                                    seen.add((nr, nc))
                                    heapq.heappush(heap, (max(t, elev[nr][nc]), nr, nc))

                    def brute(elev):                                       # smallest level at which BFS connects the corners
                        n = len(elev)
                        for level in range(max(map(max, elev)) + 1):
                            if elev[0][0] > level:
                                continue
                            seen, q = {(0, 0)}, deque([(0, 0)])
                            while q:
                                r, c = q.popleft()
                                for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                                    if 0 <= nr < n and 0 <= nc < n and (nr, nc) not in seen and elev[nr][nc] <= level:
                                        seen.add((nr, nc))
                                        q.append((nr, nc))
                            if (n - 1, n - 1) in seen:
                                return level

                    rng = random.Random(74)
                    assert earliest_crossing([[0, 2], [1, 3]]) == 3
                    for _ in range(300):
                        n = rng.randrange(1, 6)
                        elev = [[rng.randrange(10) for _ in range(n)] for _ in range(n)]
                        assert earliest_crossing(elev) == brute(elev)
                    print(earliest_crossing([[0, 2], [1, 3]]))
                    ''', 'O(n² log n) time.', 'A 1 × 1 hall (its own elevation), a high start cell.', 'Try every level with BFS: O(levels × n²); binary search on the level gives O(n² log levels).'),
            problem('DSN-04', 'Live counters with O(1) busiest and quietest tenant', 'Hard', 'Hash map + doubly linked list of count buckets',
                    'Design `inc(key)`, `dec(key)` (removing a key that reaches zero), `max_key()` and `min_key()`, all in O(1).', 'inc a, inc b, inc b: max_key → b, min_key → a.',
                    ['Group keys by count into buckets kept in count order.', 'A key moves only to the neighbouring bucket (count ± 1).'],
                    'A doubly linked list of buckets (count, set of keys) with sentinels, plus a map key → bucket. inc/dec move a key to the adjacent bucket, creating or removing buckets as needed.',
                    '''
                    import random
                    from collections import Counter

                    class Bucket:
                        __slots__ = ("count", "keys", "prev", "next")
                        def __init__(self, count):
                            self.count, self.keys, self.prev, self.next = count, set(), None, None

                    class LiveCounter:
                        def __init__(self):
                            self.head, self.tail = Bucket(0), Bucket(float("inf"))
                            self.head.next, self.tail.prev = self.tail, self.head
                            self.where = {}
                        def _insert_after(self, node, count):
                            b = Bucket(count)
                            b.prev, b.next = node, node.next
                            node.next.prev = b
                            node.next = b
                            return b
                        def _drop_if_empty(self, b):
                            if not b.keys:
                                b.prev.next, b.next.prev = b.next, b.prev
                        def inc(self, key):
                            cur = self.where.get(key, self.head)
                            nxt = cur.next if cur.next.count == cur.count + 1 else self._insert_after(cur, cur.count + 1)
                            nxt.keys.add(key)
                            self.where[key] = nxt
                            if cur is not self.head:
                                cur.keys.discard(key)
                                self._drop_if_empty(cur)
                        def dec(self, key):
                            cur = self.where.get(key)
                            if cur is None:
                                return
                            cur.keys.discard(key)
                            if cur.count == 1:
                                del self.where[key]
                            else:
                                prv = cur.prev if cur.prev.count == cur.count - 1 else self._insert_after(cur.prev, cur.count - 1)
                                prv.keys.add(key)
                                self.where[key] = prv
                            self._drop_if_empty(cur)
                        def max_key(self):
                            return next(iter(self.tail.prev.keys)) if self.tail.prev is not self.head else ""
                        def min_key(self):
                            return next(iter(self.head.next.keys)) if self.head.next is not self.tail else ""

                    rng = random.Random(75)
                    lc, truth = LiveCounter(), Counter()
                    for _ in range(3_000):
                        key = rng.choice("abcdef")
                        if rng.random() < 0.6:
                            lc.inc(key); truth[key] += 1
                        else:
                            lc.dec(key)
                            if truth[key]:
                                truth[key] -= 1
                            if not truth[key]:
                                del truth[key]
                        if truth:
                            assert truth[lc.max_key()] == max(truth.values()) and truth[lc.min_key()] == min(truth.values())
                        else:
                            assert lc.max_key() == lc.min_key() == ""
                    demo = LiveCounter()
                    for k in ("a", "b", "b"):
                        demo.inc(k)
                    print(demo.max_key(), demo.min_key())
                    ''', 'O(1) for every operation.', 'dec of a missing key, a key dropping to zero, the only key in a bucket.', 'A Counter plus a scan for max and min: O(n) per query; a heap needs lazy updates and gives O(log n).'),
            problem('DSN-05', 'Peak load over a time range, with corrections', 'Hard', 'Segment tree (iterative, bottom-up)',
                    'Store hourly loads; support `update(i, value)` (a correction) and `query(lo, hi)` returning the maximum over hours lo ≤ i < hi, both in O(log n).', 'Loads `[5, 1, 7, 3]`: query(1, 4) → 7; after update(2, 0), query(1, 4) → 3.',
                    ['A segment tree stores the max of each node\'s range; a point update fixes one root-to-leaf path.', 'The iterative version stores leaves at n..2n−1.'],
                    'Bottom-up segment tree: build parents as max of children; for a query, walk lo and hi up the tree, taking boundary nodes that are fully inside the range.',
                    '''
                    import random

                    class MaxTree:
                        def __init__(self, values):
                            self.n = len(values)
                            self.t = [float("-inf")] * self.n + list(values)
                            for i in range(self.n - 1, 0, -1):
                                self.t[i] = max(self.t[2 * i], self.t[2 * i + 1])
                        def update(self, i, value):
                            i += self.n
                            self.t[i] = value
                            while i > 1:
                                i //= 2
                                self.t[i] = max(self.t[2 * i], self.t[2 * i + 1])
                        def query(self, lo, hi):
                            res, lo, hi = float("-inf"), lo + self.n, hi + self.n
                            while lo < hi:
                                if lo & 1:
                                    res = max(res, self.t[lo]); lo += 1
                                if hi & 1:
                                    hi -= 1; res = max(res, self.t[hi])
                                lo //= 2
                                hi //= 2
                            return res

                    t = MaxTree([5, 1, 7, 3])
                    first = t.query(1, 4)
                    t.update(2, 0)
                    assert (first, t.query(1, 4)) == (7, 3)
                    rng = random.Random(76)
                    for _ in range(100):
                        values = [rng.randrange(100) for _ in range(rng.randrange(1, 20))]
                        tree = MaxTree(values)
                        for _ in range(30):
                            if rng.random() < 0.5:
                                i, v = rng.randrange(len(values)), rng.randrange(100)
                                tree.update(i, v); values[i] = v
                            else:
                                lo = rng.randrange(len(values))
                                hi = rng.randrange(lo + 1, len(values) + 1)
                                assert tree.query(lo, hi) == max(values[lo:hi])
                    print(first, t.query(1, 4))
                    ''', 'Build O(n); update and query O(log n); 2n memory.', 'Any n, not just powers of two (the iterative form handles it); empty ranges return −∞.', 'Scan the range: O(n) per query. A sparse table answers in O(1) but cannot take updates.'),
        ),
        chapter('hard-graphs', 'Problems: Hard Graphs', 'Advanced',
            problem('GRF-18', 'Recover a sort order from sorted codes', 'Hard', 'Topological sort of inferred constraints',
                    'Codes were sorted using an unknown order of their letters. From the sorted list, return a letter order consistent with it, or None if the list is contradictory.', 'Sorted `["wrt", "wrf", "er", "ett", "rftt"]` gives `"wertf"`.',
                    ['Only the first differing letter of adjacent codes tells you anything.', 'A longer code before its own prefix is a contradiction.'],
                    'Build edges from adjacent pairs, then Kahn\'s algorithm (with a heap for a deterministic answer); a cycle means None.',
                    '''
                    import heapq, random

                    def recover_order(codes):
                        letters = {ch for c in codes for ch in c}
                        after, indegree = {ch: set() for ch in letters}, {ch: 0 for ch in letters}
                        for a, b in zip(codes, codes[1:]):
                            for x, y in zip(a, b):
                                if x != y:
                                    if y not in after[x]:
                                        after[x].add(y)
                                        indegree[y] += 1
                                    break
                            else:
                                if len(a) > len(b):
                                    return None                            # "abc" sorted before "ab"
                        ready = [ch for ch in letters if indegree[ch] == 0]
                        heapq.heapify(ready)
                        order = []
                        while ready:
                            ch = heapq.heappop(ready)
                            order.append(ch)
                            for nxt in after[ch]:
                                indegree[nxt] -= 1
                                if indegree[nxt] == 0:
                                    heapq.heappush(ready, nxt)
                        return "".join(order) if len(order) == len(letters) else None

                    assert recover_order(["wrt", "wrf", "er", "ett", "rftt"]) == "wertf"
                    assert recover_order(["z", "x", "z"]) is None and recover_order(["abc", "ab"]) is None
                    rng = random.Random(77)
                    for _ in range(300):
                        hidden = rng.sample("abcde", 5)
                        rank = {ch: i for i, ch in enumerate(hidden)}
                        codes = sorted(("".join(rng.choices(hidden, k=rng.randrange(1, 4))) for _ in range(rng.randrange(1, 8))),
                                       key=lambda c: [rank[ch] for ch in c])
                        order = recover_order(codes)
                        mine = {ch: i for i, ch in enumerate(order)}
                        assert sorted(codes, key=lambda c: [mine[ch] for ch in c]) == codes   # consistent with the data
                    print(recover_order(["wrt", "wrf", "er", "ett", "rftt"]))
                    ''', 'O(total characters + alphabet) time.', 'Prefix ordering contradictions, letters with no constraints (any position), a single code.', 'Try every permutation of the letters: O(alphabet!).'),
            problem('GRF-19', 'Links whose failure splits the network', 'Hard', 'Bridges with discovery times and low-links (Tarjan)',
                    'Return every link that, if it fails, disconnects some machines.', 'Machines 0–3 with links (0, 1), (1, 2), (2, 0), (1, 3) give `[(1, 3)]`.',
                    ['In a DFS tree, a tree edge u → v is a bridge if nothing in v\'s subtree reaches u or above by another edge.', '`low[v]` = earliest discovery time reachable from v\'s subtree.'],
                    'One DFS recording discovery times and low values; a tree edge is a bridge when low[child] > disc[parent]. Skip the parent edge by its index so parallel links are handled.',
                    '''
                    import random

                    def critical_links(n, links):
                        adj = [[] for _ in range(n)]
                        for idx, (a, b) in enumerate(links):
                            adj[a].append((b, idx))
                            adj[b].append((a, idx))
                        disc, low, out, timer = [-1] * n, [0] * n, [], 0
                        def dfs(u, parent_edge):
                            nonlocal timer
                            disc[u] = low[u] = timer
                            timer += 1
                            for v, idx in adj[u]:
                                if idx == parent_edge:
                                    continue
                                if disc[v] == -1:
                                    dfs(v, idx)
                                    low[u] = min(low[u], low[v])
                                    if low[v] > disc[u]:
                                        out.append(tuple(sorted(links[idx])))
                                else:
                                    low[u] = min(low[u], disc[v])
                        for s in range(n):
                            if disc[s] == -1:
                                dfs(s, -1)
                        return sorted(out)

                    def components(n, links):
                        parent = list(range(n))
                        def find(x):
                            while parent[x] != x:
                                parent[x] = parent[parent[x]]
                                x = parent[x]
                            return x
                        for a, b in links:
                            parent[find(a)] = find(b)
                        return len({find(i) for i in range(n)})

                    def brute(n, links):
                        base = components(n, links)
                        return sorted({tuple(sorted(l)) for i, l in enumerate(links) if components(n, links[:i] + links[i + 1:]) > base})

                    assert critical_links(4, [(0, 1), (1, 2), (2, 0), (1, 3)]) == [(1, 3)]
                    assert critical_links(2, [(0, 1), (0, 1)]) == []                 # a parallel link is a backup
                    rng = random.Random(78)
                    for _ in range(300):
                        n = rng.randrange(1, 8)
                        links = [tuple(rng.sample(range(n), 2)) for _ in range(rng.randrange(n * 2))] if n > 1 else []
                        assert critical_links(n, links) == brute(n, links)
                    print(critical_links(4, [(0, 1), (1, 2), (2, 0), (1, 3)]))
                    ''', 'O(V + E) time.', 'Parallel links (not bridges), disconnected networks, a single link. Use an iterative DFS for very large graphs (recursion depth).', 'Remove each link and test connectivity: O(E·(V + E)).'),
            problem('GRF-20', 'Replay a transfer log as one route using every hop', 'Hard', 'Eulerian path (Hierholzer)',
                    'Each hop is a (from, to) transfer between regions, used exactly once. Starting from a given region, return the route that uses every hop; when several exist, return the alphabetically smallest.', 'Hops dub→fra, dub→ams, fra→ams, ams→dub, ams→fra from dub give dub, ams, dub, fra, ams, fra.',
                    ['Greedily taking the smallest next hop can get stuck in a dead end.', 'Hierholzer: walk until stuck, then add the stuck node to the route and backtrack.'],
                    'Adjacency lists sorted so the smallest destination is popped first; iterative DFS appends nodes when they have no unused hops; reverse at the end.',
                    '''
                    import random
                    from collections import defaultdict

                    def replay_route(hops, start):
                        graph = defaultdict(list)
                        for a, b in sorted(hops, reverse=True):            # pop() then gives the smallest
                            graph[a].append(b)
                        route, stack = [], [start]
                        while stack:
                            while graph[stack[-1]]:
                                stack.append(graph[stack[-1]].pop())
                            route.append(stack.pop())
                        return route[::-1]

                    def brute(hops, start):
                        best = None
                        def go(node, remaining, path):
                            nonlocal best
                            if not remaining:
                                if best is None or path < best:
                                    best = path
                                return
                            for i, (a, b) in enumerate(remaining):
                                if a == node:
                                    go(b, remaining[:i] + remaining[i + 1:], path + [b])
                        go(start, list(hops), [start])
                        return best

                    hops = [("dub", "fra"), ("dub", "ams"), ("fra", "ams"), ("ams", "dub"), ("ams", "fra")]
                    assert replay_route(hops, "dub") == ["dub", "ams", "dub", "fra", "ams", "fra"]
                    rng = random.Random(79)
                    for _ in range(200):
                        node, walk = "a", []
                        for _ in range(rng.randrange(1, 7)):                # a random walk guarantees a valid route exists
                            nxt = rng.choice("abcd")
                            walk.append((node, nxt))
                            node = nxt
                        rng.shuffle(walk)
                        assert replay_route(walk, "a") == brute(walk, "a")
                    print(replay_route(hops, "dub"))
                    ''', 'O(E log E) time for sorting, O(E) for the walk.', 'Self-loops, repeated hops, dead ends that must be used last.', 'Backtracking over orders of hops: exponential.'),
        ),
    ]
