"""Medium problems, set B (35) for the FAANG Coding track. Original statements; solutions run at build time,
most of them also checked against a brute-force version on random inputs."""
import textwrap

from dsaref.kit import chapter, p, problem
from dsaref.problems_easy import TREE_NODE

RANDOM_TREE = TREE_NODE + textwrap.indent('''
import random

def random_tree(rng, depth, lo=-3, hi=4):
    if depth == 0 or rng.random() < 0.25:
        return None
    return T(rng.randrange(lo, hi), random_tree(rng, depth - 1, lo, hi), random_tree(rng, depth - 1, lo, hi))
''', ' ' * 20)


def chapters():
    return [
        chapter('medium-arrays-windows-2', 'Problems: More Medium Arrays, Strings and Windows', 'Intermediate',
            problem('ARR-26', 'Billing periods whose total is a multiple of k', 'Medium', 'Prefix sums modulo k',
                    'Count the contiguous runs of billing amounts whose total is divisible by k. Amounts may be negative.', '`[4, 5, 0, −2, −3, 1]` with k = 5 gives 7.',
                    ['Two prefix sums with the same remainder bound a divisible run.', 'Python\'s `%` already returns a non-negative remainder.'],
                    'Count prefix remainders in a Counter (starting with remainder 0 once); each new prefix adds the number of earlier equal remainders.',
                    '''
                    import random
                    from collections import Counter

                    def count_divisible(amounts, k):
                        seen, running, count = Counter({0: 1}), 0, 0
                        for a in amounts:
                            running = (running + a) % k
                            count += seen[running]
                            seen[running] += 1
                        return count

                    brute = lambda xs, k: sum(sum(xs[i:j]) % k == 0 for i in range(len(xs)) for j in range(i + 1, len(xs) + 1))
                    rng = random.Random(21)
                    assert count_divisible([4, 5, 0, -2, -3, 1], 5) == 7
                    assert all(count_divisible(xs, k) == brute(xs, k) for xs, k in
                               (([rng.randrange(-5, 6) for _ in range(rng.randrange(10))], rng.randrange(1, 6)) for _ in range(300)))
                    print(count_divisible([4, 5, 0, -2, -3, 1], 5))
                    ''', 'O(n) time, O(k) space.', 'Negative amounts (other languages need `((x % k) + k) % k`), k = 1.', 'Every subarray: O(n²).'),
            problem('ARR-27', 'Longest window with equal successes and failures', 'Medium', 'Prefix balance + first-seen index',
                    'Results are 1 or 0. Return the length of the longest contiguous window with as many 1s as 0s.', '`[0, 0, 1, 0, 1, 1, 1]` gives 6.',
                    ['Count +1 for success and −1 for failure.', 'Equal running balances at two indexes mean a balanced window between them.'],
                    'Store the first index of each running balance (balance 0 at index −1); the answer is the widest gap between equal balances.',
                    '''
                    import random

                    def longest_balanced(results):
                        first, running, best = {0: -1}, 0, 0
                        for i, r in enumerate(results):
                            running += 1 if r else -1
                            if running in first:
                                best = max(best, i - first[running])
                            else:
                                first[running] = i
                        return best

                    brute = lambda r: max((j - i for i in range(len(r)) for j in range(i + 1, len(r) + 1) if 2 * sum(r[i:j]) == j - i), default=0)
                    rng = random.Random(22)
                    assert longest_balanced([0, 0, 1, 0, 1, 1, 1]) == 6 and longest_balanced([1, 1]) == 0
                    assert all(longest_balanced(r) == brute(r) for r in ([rng.randrange(2) for _ in range(rng.randrange(12))] for _ in range(300)))
                    print(longest_balanced([0, 0, 1, 0, 1, 1, 1]))
                    ''', 'O(n) time, O(n) space.', 'No balanced window, the whole list balanced.', 'Every window: O(n²).'),
            problem('ARR-28', 'The duplicated batch id, without extra memory', 'Medium', 'Cycle detection on index links',
                    'A list of n + 1 ids uses values 1..n, and exactly one value repeats (possibly several times). Find it without modifying the list and with O(1) extra memory.', '`[1, 3, 4, 2, 2]` gives 2.',
                    ['Treat each value as a pointer to an index: i → ids[i].', 'The repeated value is where two pointers lead into the same node: the start of a cycle.'],
                    'Floyd\'s cycle detection on the sequence 0, ids[0], ids[ids[0]], …; the cycle start is the duplicate.',
                    '''
                    import random

                    def find_duplicate(ids):
                        slow = fast = ids[0]
                        while True:
                            slow, fast = ids[slow], ids[ids[fast]]
                            if slow == fast:
                                break
                        slow = ids[0]
                        while slow != fast:
                            slow, fast = ids[slow], ids[fast]
                        return slow

                    rng = random.Random(23)
                    assert find_duplicate([1, 3, 4, 2, 2]) == 2 and find_duplicate([3, 1, 3, 4, 2]) == 3 and find_duplicate([1, 1]) == 1
                    for _ in range(300):
                        n = rng.randrange(1, 12)
                        dup = rng.randrange(1, n + 1)
                        values = list(range(1, n + 1)) + [dup]
                        for i in rng.sample(range(len(values)), rng.randrange(len(values))):
                            if values[i] != dup and values.count(values[i]) == 1 and rng.random() < 0.3:
                                values[i] = dup                            # the duplicate may appear many times
                        rng.shuffle(values)
                        assert find_duplicate(values) == dup
                    print(find_duplicate([1, 3, 4, 2, 2]))
                    ''', 'O(n) time, O(1) space, input unchanged.', 'The duplicate appearing many times; n = 1.', 'Sort (modifies or copies) or a set (O(n) memory).'),
            problem('ARR-29', 'Blank out rows and columns of failed sensors', 'Medium', 'Use the first row and column as markers',
                    'In a grid of readings, 0 marks a failed sensor. Set every row and column containing a 0 to 0, in place, with O(1) extra memory.', '`[[1, 1, 1], [1, 0, 1], [1, 1, 1]]` gives `[[1, 0, 1], [0, 0, 0], [1, 0, 1]]`.',
                    ['Changing cells as you scan creates false zeros.', 'The first row and column can store the marks, once you remember whether they had zeros themselves.'],
                    'Record whether row 0 and column 0 contain zeros; mark zero rows and columns in row 0 and column 0; clear the inner grid from the marks; finally clear row 0 and column 0 if needed.',
                    '''
                    import random

                    def blank_failed(grid):
                        rows, cols = len(grid), (len(grid[0]) if grid else 0)
                        first_row = rows > 0 and any(grid[0][c] == 0 for c in range(cols))
                        first_col = cols > 0 and any(grid[r][0] == 0 for r in range(rows))
                        for r in range(1, rows):
                            for c in range(1, cols):
                                if grid[r][c] == 0:
                                    grid[r][0] = grid[0][c] = 0
                        for r in range(1, rows):
                            for c in range(1, cols):
                                if grid[r][0] == 0 or grid[0][c] == 0:
                                    grid[r][c] = 0
                        if first_row:
                            grid[0] = [0] * cols
                        if first_col:
                            for r in range(rows):
                                grid[r][0] = 0
                        return grid

                    def brute(grid):
                        zr = {r for r, row in enumerate(grid) for v in row if v == 0}
                        zc = {c for row in grid for c, v in enumerate(row) if v == 0}
                        return [[0 if r in zr or c in zc else v for c, v in enumerate(row)] for r, row in enumerate(grid)]

                    rng = random.Random(24)
                    assert blank_failed([[1, 1, 1], [1, 0, 1], [1, 1, 1]]) == [[1, 0, 1], [0, 0, 0], [1, 0, 1]]
                    for _ in range(300):
                        g = [[rng.choice([0, 1, 2, 3, 4]) for _ in range(rng.randrange(1, 5))]]
                        g += [[rng.choice([0, 1, 2, 3, 4]) for _ in g[0]] for _ in range(rng.randrange(4))]
                        assert blank_failed([row[:] for row in g]) == brute(g)
                    print(blank_failed([[1, 1, 1], [1, 0, 1], [1, 1, 1]]))
                    ''', 'O(rows × cols) time, O(1) extra space.', 'Zeros in the first row or column, a single row or column.', 'Collect zero rows and columns in sets: O(rows + cols) memory, simpler and usually fine.'),
            problem('ARR-30', 'Where to start a circular delivery route', 'Medium', 'Greedy with a running tank',
                    'Depots on a loop provide fuel[i] and the leg to the next depot costs cost[i]. Return a starting depot from which the whole loop can be driven, or −1.', 'fuel `[1, 2, 3, 4, 5]`, cost `[3, 4, 5, 1, 2]` gives 3.',
                    ['If total fuel is less than total cost, no start works.', 'If the tank goes negative after depot i, no depot from the current start to i can be the answer.'],
                    'One pass: keep the tank from the current candidate; when it goes negative, the next depot becomes the candidate.',
                    '''
                    import random

                    def start_depot(fuel, cost):
                        if sum(fuel) < sum(cost):
                            return -1
                        tank, start = 0, 0
                        for i, (f, c) in enumerate(zip(fuel, cost)):
                            tank += f - c
                            if tank < 0:
                                start, tank = i + 1, 0
                        return start

                    def works(fuel, cost, s):
                        tank = 0
                        for k in range(len(fuel)):
                            i = (s + k) % len(fuel)
                            tank += fuel[i] - cost[i]
                            if tank < 0:
                                return False
                        return True

                    rng = random.Random(25)
                    assert start_depot([1, 2, 3, 4, 5], [3, 4, 5, 1, 2]) == 3 and start_depot([2, 3, 4], [3, 4, 3]) == -1
                    for _ in range(300):
                        n = rng.randrange(1, 8)
                        fuel, cost = [rng.randrange(5) for _ in range(n)], [rng.randrange(5) for _ in range(n)]
                        s = start_depot(fuel, cost)
                        assert (s == -1) == (not any(works(fuel, cost, t) for t in range(n)))
                        assert s == -1 or works(fuel, cost, s)
                    print(start_depot([1, 2, 3, 4, 5], [3, 4, 5, 1, 2]))
                    ''', 'O(n) time, O(1) space.', 'Several valid starts (any is accepted), a single depot.', 'Simulate from every start: O(n²).'),
            problem('ARR-31', 'Shortest traffic burst reaching a threshold', 'Medium', 'Variable sliding window (positive values)',
                    'Request counts per second are positive. Return the length of the shortest contiguous run whose total is at least the threshold, or 0.', '`[2, 3, 1, 2, 4, 3]` with threshold 7 gives 2.',
                    ['With positive values, shrinking from the left always lowers the total.'], 'Grow the window; while the total reaches the threshold, record the length and shrink.',
                    '''
                    import random

                    def shortest_burst(traffic, threshold):
                        left = total = 0
                        best = float("inf")
                        for right, x in enumerate(traffic):
                            total += x
                            while total >= threshold:
                                best = min(best, right - left + 1)
                                total -= traffic[left]
                                left += 1
                        return 0 if best == float("inf") else best

                    brute = lambda t, th: min((j - i for i in range(len(t)) for j in range(i + 1, len(t) + 1) if sum(t[i:j]) >= th), default=0)
                    rng = random.Random(26)
                    assert shortest_burst([2, 3, 1, 2, 4, 3], 7) == 2 and shortest_burst([1, 1], 5) == 0
                    assert all(shortest_burst(t, th) == brute(t, th) for t, th in
                               (([rng.randrange(1, 6) for _ in range(rng.randrange(10))], rng.randrange(1, 15)) for _ in range(300)))
                    print(shortest_burst([2, 3, 1, 2, 4, 3], 7))
                    ''', 'O(n) time, O(1) space.', 'Unreachable threshold (0); negative values break the window logic (use prefix sums with a monotonic deque).', 'Every window: O(n²); binary search on prefix sums: O(n log n).'),
            problem('ARR-32', 'Split a log so each tenant appears in one part', 'Medium', 'Greedy with last occurrence',
                    'A log is a string of tenant letters. Split it into as many contiguous parts as possible so each tenant appears in only one part; return the part sizes.', '`"ababcbacadefegdehijhklij"` gives `[9, 7, 8]`.',
                    ['A part cannot end before the last occurrence of any tenant inside it.'], 'Record each tenant\'s last index; extend the current part\'s end to the furthest last index seen; cut when the scan reaches it.',
                    '''
                    import random

                    def split_by_tenant(log):
                        last = {t: i for i, t in enumerate(log)}
                        sizes, start, end = [], 0, 0
                        for i, t in enumerate(log):
                            end = max(end, last[t])
                            if i == end:
                                sizes.append(i - start + 1)
                                start = i + 1
                        return sizes

                    def brute_parts(log):                                  # a cut is allowed where no tenant spans it
                        return (1 + sum(not (set(log[:i]) & set(log[i:])) for i in range(1, len(log)))) if log else 0

                    rng = random.Random(27)
                    assert split_by_tenant("ababcbacadefegdehijhklij") == [9, 7, 8] and split_by_tenant("") == []
                    for _ in range(300):
                        log = "".join(rng.choices("abcde", k=rng.randrange(12)))
                        sizes = split_by_tenant(log)
                        assert sum(sizes) == len(log) and len(sizes) == brute_parts(log)
                    print(split_by_tenant("ababcbacadefegdehijhklij"))
                    ''', 'O(n) time, O(alphabet) space.', 'One tenant (one part), all distinct (n parts).', 'Try every set of cuts: exponential.'),
            problem('ARR-33', 'Fewest jobs to cancel so none overlap', 'Medium', 'Greedy by earliest end',
                    'Jobs have half-open ranges. Return the minimum number to cancel so the rest do not overlap.', '`[(1, 2), (2, 3), (3, 4), (1, 3)]` gives 1.',
                    ['Keeping the job that ends first leaves the most room.'], 'Sort by end; keep a job if it starts at or after the last kept end; otherwise cancel it.',
                    '''
                    import random
                    from itertools import combinations

                    def fewest_cancellations(jobs):
                        kept_end, cancelled = float("-inf"), 0
                        for s, e in sorted(jobs, key=lambda j: j[1]):
                            if s >= kept_end:
                                kept_end = e
                            else:
                                cancelled += 1
                        return cancelled

                    def brute(jobs):
                        for keep in range(len(jobs), -1, -1):
                            for combo in combinations(sorted(jobs), keep):
                                if all(a[1] <= b[0] for a, b in zip(combo, combo[1:])):
                                    return len(jobs) - keep

                    rng = random.Random(28)
                    assert fewest_cancellations([(1, 2), (2, 3), (3, 4), (1, 3)]) == 1 and fewest_cancellations([(1, 2)] * 3) == 2
                    for _ in range(200):
                        jobs = [(s, s + rng.randrange(1, 4)) for s in (rng.randrange(8) for _ in range(rng.randrange(8)))]
                        assert fewest_cancellations(jobs) == brute(jobs)
                    print(fewest_cancellations([(1, 2), (2, 3), (3, 4), (1, 3)]))
                    ''', 'O(n log n) time.', 'Identical jobs, touching jobs (allowed with half-open ranges).', 'Try every subset: O(2ⁿ).'),
            problem('ARR-34', 'Windows whose combined multiplier stays under a cap', 'Medium', 'Variable sliding window (product)',
                    'Multipliers are positive integers. Count contiguous windows whose product is strictly less than the cap.', '`[10, 5, 2, 6]` with cap 100 gives 8.',
                    ['With positive values, a window that is too big only gets bigger to the right.', 'Each right end adds (right − left + 1) new windows.'],
                    'Maintain the product of the window; shrink from the left while it reaches the cap; add the window length.',
                    '''
                    import random
                    from math import prod

                    def count_under_cap(xs, cap):
                        if cap <= 1:
                            return 0
                        product, left, count = 1, 0, 0
                        for right, x in enumerate(xs):
                            product *= x
                            while product >= cap:
                                product //= xs[left]                       # exact: xs[left] divides the product
                                left += 1
                            count += right - left + 1
                        return count

                    brute = lambda xs, cap: sum(prod(xs[i:j]) < cap for i in range(len(xs)) for j in range(i + 1, len(xs) + 1))
                    rng = random.Random(29)
                    assert count_under_cap([10, 5, 2, 6], 100) == 8 and count_under_cap([1, 2, 3], 0) == 0
                    assert all(count_under_cap(xs, cap) == brute(xs, cap) for xs, cap in
                               (([rng.randrange(1, 8) for _ in range(rng.randrange(10))], rng.randrange(0, 60)) for _ in range(300)))
                    print(count_under_cap([10, 5, 2, 6], 100))
                    ''', 'O(n) time, O(1) space.', 'cap ≤ 1 (nothing qualifies), multipliers of 1.', 'Every window: O(n²).'),
            problem('WIN-09', 'Longest stretch with at most k event types', 'Medium', 'Variable sliding window + counts',
                    'Return the length of the longest contiguous stretch of events containing at most k distinct event types.', '`"eceba"` with k = 2 gives 3 (`"ece"`).',
                    ['Shrink until the number of distinct keys in the window is ≤ k.'], 'Counter of the window; delete keys that reach zero so `len(counts)` is the distinct count.',
                    '''
                    import random
                    from collections import Counter

                    def longest_k_types(events, k):
                        counts, left, best = Counter(), 0, 0
                        for right, e in enumerate(events):
                            counts[e] += 1
                            while len(counts) > k:
                                counts[events[left]] -= 1
                                if counts[events[left]] == 0:
                                    del counts[events[left]]
                                left += 1
                            best = max(best, right - left + 1)
                        return best

                    brute = lambda s, k: max((j - i for i in range(len(s)) for j in range(i + 1, len(s) + 1) if len(set(s[i:j])) <= k), default=0)
                    rng = random.Random(30)
                    assert longest_k_types("eceba", 2) == 3 and longest_k_types("aa", 0) == 0
                    assert all(longest_k_types(s, k) == brute(s, k) for s, k in
                               (("".join(rng.choices("abcd", k=rng.randrange(12))), rng.randrange(4)) for _ in range(300)))
                    print(longest_k_types("eceba", 2))
                    ''', 'O(n) time, O(k) space.', 'k = 0, k at least the number of types.', 'Every window with a set: O(n²).'),
            problem('STR-14', 'Balanced template with optional brackets', 'Medium', 'Greedy range of open counts',
                    'A template has "(", ")" and "*", where "*" may be "(", ")" or nothing. Return whether it can be balanced.', '`"(*))"` gives True; `")*("` gives False.',
                    ['Track the lowest and highest possible number of open brackets.', 'If the highest drops below zero, fail; never let the lowest go below zero.'],
                    'One pass maintaining [lo, hi]; "*" widens the range by one in each direction; at the end lo must be 0.',
                    '''
                    import random
                    from itertools import product

                    def can_balance(s):
                        lo = hi = 0
                        for ch in s:
                            if ch == "(":
                                lo, hi = lo + 1, hi + 1
                            elif ch == ")":
                                lo, hi = lo - 1, hi - 1
                            else:
                                lo, hi = lo - 1, hi + 1
                            if hi < 0:
                                return False
                            lo = max(lo, 0)
                        return lo == 0

                    def balanced(s):
                        depth = 0
                        for ch in s:
                            depth += 1 if ch == "(" else -1
                            if depth < 0:
                                return False
                        return depth == 0

                    def brute(s):
                        stars = [i for i, ch in enumerate(s) if ch == "*"]
                        for choice in product(["(", ")", ""], repeat=len(stars)):
                            t = list(s)
                            for i, c in zip(stars, choice):
                                t[i] = c
                            if balanced("".join(t)):
                                return True
                        return False

                    rng = random.Random(31)
                    assert can_balance("(*))") and not can_balance(")*(") and can_balance("")
                    assert all(can_balance(s) == brute(s) for s in ("".join(rng.choices("()*", k=rng.randrange(9))) for _ in range(300)))
                    print(can_balance("(*))"), can_balance(")*("))
                    ''', 'O(n) time, O(1) space.', 'Only stars, empty string, a closing bracket first.', 'Try every replacement of the stars: O(3ᵏ·n).'),
            problem('STR-15', 'Count mirrored segments in a code', 'Medium', 'Expand around centres',
                    'Count all palindromic substrings (by position, so repeats count separately).', '`"aaa"` gives 6.',
                    ['Every palindrome has one of 2n − 1 centres.'], 'Expand from each centre, counting each successful expansion.',
                    '''
                    import random

                    def count_palindromes(s):
                        total = 0
                        for c in range(2 * len(s) - 1):
                            lo, hi = c // 2, (c + 1) // 2
                            while lo >= 0 and hi < len(s) and s[lo] == s[hi]:
                                total += 1
                                lo, hi = lo - 1, hi + 1
                        return total

                    brute = lambda s: sum(s[i:j] == s[i:j][::-1] for i in range(len(s)) for j in range(i + 1, len(s) + 1))
                    rng = random.Random(32)
                    assert count_palindromes("aaa") == 6 and count_palindromes("abc") == 3 and count_palindromes("") == 0
                    assert all(count_palindromes(s) == brute(s) for s in ("".join(rng.choices("ab", k=rng.randrange(12))) for _ in range(300)))
                    print(count_palindromes("aaa"))
                    ''', 'O(n²) time, O(1) space.', 'Empty string, all equal characters (the worst case).', 'Check every substring: O(n³).'),
            problem('STR-16', 'Serialise a list of column names safely', 'Medium', 'Length-prefixed encoding',
                    'Encode a list of strings into one string and decode it back exactly. Names may contain any character, including commas, colons and digits.', '`["id", "a:b", "", "3x"]` survives a round trip.',
                    ['Delimiters fail when the data can contain the delimiter.', 'Write each length before the string.'], 'Encode each item as `length:text`; decode by reading the number up to ":" and then exactly that many characters.',
                    '''
                    import random

                    def encode(items):
                        return "".join(f"{len(s)}:{s}" for s in items)

                    def decode(blob):
                        out, i = [], 0
                        while i < len(blob):
                            j = blob.index(":", i)
                            n = int(blob[i:j])
                            out.append(blob[j + 1:j + 1 + n])
                            i = j + 1 + n
                        return out

                    rng = random.Random(33)
                    items = ["id", "a:b", "", "3x", "naïve, value"]
                    assert decode(encode(items)) == items and decode(encode([])) == []
                    for _ in range(300):
                        sample = ["".join(rng.choices(":,1a é\\n", k=rng.randrange(5))) for _ in range(rng.randrange(5))]
                        assert decode(encode(sample)) == sample
                    print(encode(items))
                    ''', 'O(total length) time.', 'Empty strings, an empty list, delimiter characters inside names.', '`",".join(items)`: breaks as soon as a name contains a comma; escaping works but is easy to get wrong.'),
            problem('STR-17', 'Multiply two large amounts stored as text', 'Medium', 'Grade-school multiplication',
                    'Multiply two non-negative integers given as decimal strings without converting the whole strings to numbers.', '`"123"` × `"45"` gives `"5535"`.',
                    ['Digit i of a and digit j of b contribute to position i + j + 1 of the result.'], 'Accumulate digit products into an array of length len(a) + len(b), carrying as you go; strip leading zeros.',
                    '''
                    import random

                    def multiply(a, b):
                        if a == "0" or b == "0":
                            return "0"
                        out = [0] * (len(a) + len(b))
                        for i in range(len(a) - 1, -1, -1):
                            for j in range(len(b) - 1, -1, -1):
                                total = (ord(a[i]) - 48) * (ord(b[j]) - 48) + out[i + j + 1]
                                out[i + j + 1] = total % 10
                                out[i + j] += total // 10
                        return "".join(map(str, out)).lstrip("0") or "0"

                    rng = random.Random(34)
                    assert multiply("123", "45") == "5535" and multiply("0", "999") == "0" and multiply("99", "99") == "9801"
                    for _ in range(300):
                        a, b = str(rng.randrange(10 ** rng.randrange(1, 25))), str(rng.randrange(10 ** rng.randrange(1, 25)))
                        assert multiply(a, b) == str(int(a) * int(b))
                    print(multiply("123", "45"))
                    ''', 'O(n·m) time.', 'Zeros, single digits, results with no carry into the top position.', 'Repeated addition: O(value) — far too slow. Karatsuba is faster for very long numbers.'),
        ),
        chapter('medium-design-trees', 'Problems: Medium Heaps, Data Structure Design and Trees', 'Intermediate',
            problem('HEP-06', 'k-th smallest latency across sorted server lists', 'Medium', 'K-way merge with a heap',
                    'Each server reports its latencies sorted ascending. Return the k-th smallest latency overall.', 'Lists `[1, 5, 9]`, `[2, 6]`, `[3, 4, 10]` with k = 5 gives 5.',
                    ['The smallest remaining value is at the head of one list.'], 'A heap of list heads; pop k − 1 times, pushing the next element of the popped list.',
                    '''
                    import heapq, random

                    def kth_smallest(lists, k):
                        heap = [(lst[0], i, 0) for i, lst in enumerate(lists) if lst]
                        heapq.heapify(heap)
                        for _ in range(k - 1):
                            _, i, j = heapq.heappop(heap)
                            if j + 1 < len(lists[i]):
                                heapq.heappush(heap, (lists[i][j + 1], i, j + 1))
                        return heap[0][0]

                    rng = random.Random(35)
                    assert kth_smallest([[1, 5, 9], [2, 6], [3, 4, 10]], 5) == 5
                    for _ in range(300):
                        lists = [sorted(rng.choices(range(50), k=rng.randrange(6))) for _ in range(rng.randrange(1, 5))]
                        flat = sorted(x for lst in lists for x in lst)
                        if flat:
                            k = rng.randrange(1, len(flat) + 1)
                            assert kth_smallest(lists, k) == flat[k - 1]
                    print(kth_smallest([[1, 5, 9], [2, 6], [3, 4, 10]], 5))
                    ''', 'O(m + k log m) for m lists.', 'Empty lists, k equal to the total count.', 'Merge everything and index: O(N log N) or O(N log m).',
                    follow=[('"The lists live on different machines."', 'Binary search on the value: ask each server how many latencies are ≤ x (a binary search locally) and adjust x.')]),
            problem('HEP-07', 'Group versions into runs of consecutive numbers', 'Medium', 'Greedy from the smallest',
                    'Return whether a multiset of version numbers can be split into groups of exactly `size` consecutive versions, each used once.', '`[1, 2, 3, 6, 2, 3, 4, 7, 8]` with size 3 gives True (1-2-3, 2-3-4, 6-7-8).',
                    ['The smallest remaining version must start a group.'], 'Count versions; in ascending order, each version with c remaining copies starts c groups and consumes c of each following version.',
                    '''
                    import random
                    from collections import Counter

                    def group_runs(versions, size):
                        if len(versions) % size:
                            return False
                        counts = Counter(versions)
                        for v in sorted(counts):
                            c = counts[v]
                            if c:
                                for w in range(v, v + size):
                                    if counts[w] < c:
                                        return False
                                    counts[w] -= c
                        return True

                    def brute(vs, size):                                   # search: try to remove one run at a time
                        if not vs:
                            return True
                        vs = sorted(vs)
                        rest = list(vs)
                        for w in range(vs[0], vs[0] + size):
                            if w not in rest:
                                return False
                            rest.remove(w)
                        return brute(rest, size)

                    rng = random.Random(36)
                    assert group_runs([1, 2, 3, 6, 2, 3, 4, 7, 8], 3) and not group_runs([1, 2, 3, 4, 5], 4) and group_runs([], 2)
                    assert all(group_runs(vs, s) == brute(vs, s) for vs, s in
                               ((rng.choices(range(6), k=rng.randrange(0, 10, 1)), rng.randrange(1, 4)) for _ in range(300)) if len(vs) % s == 0)
                    print(group_runs([1, 2, 3, 6, 2, 3, 4, 7, 8], 3))
                    ''', 'O(n log n) time for sorting the distinct values.', 'Length not divisible by size, size 1, duplicates.', 'Backtracking over all groupings: exponential.'),
            problem('DSN-01', 'A settings array with snapshots', 'Medium', 'Per-index version lists + binary search',
                    'Design an array of n settings with `set(i, value)`, `snap()` returning a snapshot id, and `get(i, snap_id)` returning the value at that snapshot. Memory must grow with the number of changes, not n × snapshots.', 'set(0, 5), snap() → 0, set(0, 6), get(0, 0) → 5.',
                    ['Store, per index, the snapshot ids where it changed and the values.', 'A get is a binary search in that index\'s history.'],
                    'Per index keep parallel lists of snapshot ids and values; overwrite when setting twice within the same snapshot; `get` uses `bisect_right`.',
                    '''
                    import bisect, random

                    class SnapshotArray:
                        def __init__(self, n):
                            self.ids = [[-1] for _ in range(n)]
                            self.vals = [[0] for _ in range(n)]
                            self.snap_id = 0
                        def set(self, i, value):
                            if self.ids[i][-1] == self.snap_id:
                                self.vals[i][-1] = value
                            else:
                                self.ids[i].append(self.snap_id)
                                self.vals[i].append(value)
                        def snap(self):
                            self.snap_id += 1
                            return self.snap_id - 1
                        def get(self, i, snap_id):
                            return self.vals[i][bisect.bisect_right(self.ids[i], snap_id) - 1]

                    rng = random.Random(37)
                    for _ in range(50):
                        n = rng.randrange(1, 5)
                        arr, current, copies = SnapshotArray(n), [0] * n, []
                        for _ in range(40):
                            op = rng.random()
                            if op < 0.6:
                                i, v = rng.randrange(n), rng.randrange(100)
                                arr.set(i, v)
                                current[i] = v
                            elif op < 0.8:
                                assert arr.snap() == len(copies)
                                copies.append(list(current))
                            elif copies:
                                s, i = rng.randrange(len(copies)), rng.randrange(n)
                                assert arr.get(i, s) == copies[s][i]
                    a = SnapshotArray(3)
                    a.set(0, 5); s0 = a.snap(); a.set(0, 6)
                    print(a.get(0, s0), a.get(1, s0))
                    ''', 'set O(1), snap O(1), get O(log changes).', 'Several sets within one snapshot, reading an index never set (initial value).', 'Copy the whole array on every snap: O(n) per snap and O(n × snaps) memory.'),
            problem('DSN-02', 'Sample a random active session in O(1)', 'Medium', 'Array + index map',
                    'Design a set of session ids with `add`, `remove` and `sample` (a uniformly random member), all O(1) on average.', 'add 1, add 2, remove 1, sample → 2.',
                    ['A list gives O(1) random access; a dict gives O(1) lookup.', 'Remove by swapping with the last element.'],
                    'Keep a list of items and a dict item → index. To remove, move the last item into the removed slot and pop.',
                    '''
                    import random
                    from collections import Counter

                    class RandomSet:
                        def __init__(self, rng):
                            self.items, self.pos, self.rng = [], {}, rng
                        def add(self, x):
                            if x in self.pos:
                                return False
                            self.pos[x] = len(self.items)
                            self.items.append(x)
                            return True
                        def remove(self, x):
                            if x not in self.pos:
                                return False
                            i, last = self.pos[x], self.items[-1]
                            self.items[i], self.pos[last] = last, i
                            self.items.pop()
                            del self.pos[x]
                            return True
                        def sample(self):
                            return self.items[self.rng.randrange(len(self.items))]

                    rng = random.Random(38)
                    rs, truth = RandomSet(rng), set()
                    for _ in range(2_000):
                        x = rng.randrange(20)
                        if rng.random() < 0.5:
                            assert rs.add(x) == (x not in truth); truth.add(x)
                        else:
                            assert rs.remove(x) == (x in truth); truth.discard(x)
                        assert set(rs.items) == truth and all(rs.items[rs.pos[k]] == k for k in truth)
                    rs = RandomSet(rng)
                    for x in ("s1", "s2", "s3"):
                        rs.add(x)
                    counts = Counter(rs.sample() for _ in range(30_000))
                    print({k: round(v / 30_000, 3) for k, v in sorted(counts.items())})
                    assert all(0.31 < v / 30_000 < 0.36 for v in counts.values())
                    ''', 'O(1) average for every operation.', 'Removing the last item, adding duplicates, sampling an empty set.', 'A set alone: sampling needs O(n) (`random.choice(list(s))`).'),
            problem('DSN-03', 'A fixed-size ring buffer for metrics', 'Medium', 'Circular array',
                    'Design a buffer of fixed capacity: `push` adds a reading (overwriting the oldest when full), `pop` removes the oldest, and `items` lists them oldest first.', 'Capacity 3: push 1, 2, 3, 4 gives items `[2, 3, 4]`.',
                    ['Keep a head index and a size; the tail is (head + size) mod capacity.'], 'A preallocated list with head and size; when full, writing the tail overwrites the head, which then advances.',
                    '''
                    import random
                    from collections import deque

                    class RingBuffer:
                        def __init__(self, capacity):
                            self.buf, self.head, self.size = [None] * capacity, 0, 0
                        def push(self, x):
                            cap = len(self.buf)
                            self.buf[(self.head + self.size) % cap] = x
                            if self.size == cap:
                                self.head = (self.head + 1) % cap      # oldest overwritten
                            else:
                                self.size += 1
                        def pop(self):
                            if not self.size:
                                raise IndexError("empty buffer")
                            x = self.buf[self.head]
                            self.head, self.size = (self.head + 1) % len(self.buf), self.size - 1
                            return x
                        def items(self):
                            return [self.buf[(self.head + i) % len(self.buf)] for i in range(self.size)]

                    rng = random.Random(39)
                    for _ in range(100):
                        cap = rng.randrange(1, 6)
                        ring, ref = RingBuffer(cap), deque(maxlen=cap)
                        for step in range(30):
                            if rng.random() < 0.7 or not ref:
                                ring.push(step); ref.append(step)
                            else:
                                assert ring.pop() == ref.popleft()
                            assert ring.items() == list(ref)
                    r = RingBuffer(3)
                    for x in (1, 2, 3, 4):
                        r.push(x)
                    print(r.items())
                    ''', 'O(1) per push and pop, fixed memory.', 'Capacity 1, popping when empty, wrapping around many times.', '`collections.deque(maxlen=n)` does this in Python; the exercise is the index arithmetic used in lower-level code and in shared-memory buffers.'),
            problem('STK-09', 'Drop k digits to get the smallest id', 'Medium', 'Monotonic stack',
                    'Remove exactly k digits from a numeric string to make the smallest possible number (without leading zeros).', '`"1432219"` with k = 3 gives `"1219"`.',
                    ['A digit followed by a smaller digit should be removed first.', 'Keep the kept digits non-decreasing.'],
                    'Push digits; while the top is larger than the current digit and removals remain, pop. Remove any remaining k from the end; strip leading zeros.',
                    '''
                    import random
                    from itertools import combinations

                    def smallest_after_removing(digits, k):
                        stack = []
                        for d in digits:
                            while k and stack and stack[-1] > d:
                                stack.pop()
                                k -= 1
                            stack.append(d)
                        if k:
                            stack = stack[:-k]
                        return "".join(stack).lstrip("0") or "0"

                    def brute(digits, k):
                        keep = len(digits) - k
                        return str(min(int("".join(c)) for c in combinations(digits, keep))) if keep else "0"

                    rng = random.Random(40)
                    assert smallest_after_removing("1432219", 3) == "1219" and smallest_after_removing("10200", 1) == "200" and smallest_after_removing("10", 2) == "0"
                    for _ in range(300):
                        s = "".join(rng.choices("0123456789", k=rng.randrange(1, 9)))
                        k = rng.randrange(len(s) + 1)
                        assert smallest_after_removing(s, k) == brute(s, k)
                    print(smallest_after_removing("1432219", 3))
                    ''', 'O(n) time.', 'Removing every digit, leading zeros after removal, non-decreasing input (remove from the end).', 'Try every combination of kept digits: O(C(n, k)).'),
            problem('TRE-14', 'Longest path in a tree network', 'Medium', 'Post-order heights',
                    'Return the number of edges on the longest path between any two nodes of a binary tree (it need not pass through the root).', '1 with left 2 (4, 5) and right 3 gives 3 (4 → 2 → 1 → 3).',
                    ['The longest path through a node is left height + right height.'], 'One post-order pass returning heights and updating the best sum.',
                    RANDOM_TREE + '''
                    def diameter(root):
                        best = 0
                        def height(n):
                            nonlocal best
                            if n is None:
                                return 0
                            l, r = height(n.left), height(n.right)
                            best = max(best, l + r)
                            return 1 + max(l, r)
                        height(root)
                        return best

                    def brute(root):
                        h = lambda n: 0 if n is None else 1 + max(h(n.left), h(n.right))
                        nodes = lambda n: [] if n is None else [n] + nodes(n.left) + nodes(n.right)
                        return max((h(n.left) + h(n.right) for n in nodes(root)), default=0)

                    assert diameter(T(1, T(2, T(4), T(5)), T(3))) == 3 and diameter(None) == 0
                    rng = random.Random(41)
                    assert all(diameter(t) == brute(t) for t in (random_tree(rng, 6) for _ in range(200)))
                    print(diameter(T(1, T(2, T(4), T(5)), T(3))))
                    ''', 'O(n) time, O(h) stack.', 'Path entirely inside one subtree, a single node (0).', 'Compute heights separately at every node: O(n²) worst case.'),
            problem('TRE-15', 'Is the index tree height-balanced?', 'Medium', 'Post-order with early failure',
                    'Return whether, at every node, the heights of the two subtrees differ by at most one.', 'A chain of three nodes gives False; a full tree gives True.',
                    ['Compute heights bottom-up and signal failure with −1.'], 'One post-order pass; any unbalanced subtree returns −1 and propagates.',
                    RANDOM_TREE + '''
                    def balanced(root):
                        def check(n):
                            if n is None:
                                return 0
                            l, r = check(n.left), check(n.right)
                            if l < 0 or r < 0 or abs(l - r) > 1:
                                return -1
                            return 1 + max(l, r)
                        return check(root) >= 0

                    def brute(n):
                        h = lambda x: 0 if x is None else 1 + max(h(x.left), h(x.right))
                        return n is None or (abs(h(n.left) - h(n.right)) <= 1 and brute(n.left) and brute(n.right))

                    assert not balanced(T(1, T(2, T(3)))) and balanced(T(1, T(2), T(3))) and balanced(None)
                    rng = random.Random(42)
                    assert all(balanced(t) == brute(t) for t in (random_tree(rng, 6) for _ in range(300)))
                    print(balanced(T(1, T(2), T(3))), balanced(T(1, T(2, T(3)))))
                    ''', 'O(n) time.', 'Empty tree, imbalance deep inside a subtree even though the root looks balanced.', 'Check heights at every node separately: O(n²).'),
            problem('TRE-16', 'Delete a key from a search tree', 'Medium', 'BST deletion with in-order successor',
                    'Delete a key from a binary search tree and return the root; the result must still be a valid BST.', 'Deleting 3 from 5 (3 (2, 4), 6 (−, 7)) gives 5 (4 (2), 6 (−, 7)).',
                    ['Leaf: remove. One child: replace with the child. Two children: copy the in-order successor, then delete it from the right subtree.'],
                    'Recursive search; handle the three cases at the matching node.',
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

                    def delete(root, key):
                        if root is None:
                            return None
                        if key < root.val:
                            root.left = delete(root.left, key)
                        elif key > root.val:
                            root.right = delete(root.right, key)
                        else:
                            if root.left is None:
                                return root.right
                            if root.right is None:
                                return root.left
                            succ = root.right
                            while succ.left:
                                succ = succ.left
                            root.val = succ.val
                            root.right = delete(root.right, succ.val)
                        return root

                    inorder = lambda n: [] if n is None else inorder(n.left) + [n.val] + inorder(n.right)
                    rng = random.Random(43)
                    for _ in range(200):
                        values, root = rng.sample(range(40), rng.randrange(12)), None
                        for v in values:
                            root = insert(root, v)
                        alive = set(values)
                        for key in rng.sample(range(40), 8):
                            root = delete(root, key)
                            alive.discard(key)
                            assert inorder(root) == sorted(alive)               # still a BST with the right keys
                    root = None
                    for v in (5, 3, 6, 2, 4, 7):
                        root = insert(root, v)
                    print(inorder(delete(root, 3)))
                    ''', 'O(h) time.', 'Deleting the root, a missing key, a node with two children.', 'Rebuild the tree from the remaining keys: O(n log n).'),
            problem('TRE-17', 'Flatten a plan tree into a pre-order chain', 'Medium', 'In-place rewiring (Morris-style)',
                    'Rewire a binary tree in place so every node\'s right pointer is the next node in pre-order and every left pointer is empty.', '1 (2 (3, 4), 5 (−, 6)) becomes 1 → 2 → 3 → 4 → 5 → 6.',
                    ['The left subtree goes between a node and its right subtree.', 'Attach the old right subtree to the rightmost node of the left subtree.'],
                    'Walk down the right pointers; whenever a node has a left child, splice the left subtree in, attaching the old right subtree to its rightmost node.',
                    RANDOM_TREE + '''
                    def flatten(root):
                        node = root
                        while node:
                            if node.left:
                                tail = node.left
                                while tail.right:
                                    tail = tail.right
                                tail.right, node.right, node.left = node.right, node.left, None
                            node = node.right
                        return root

                    preorder = lambda n: [] if n is None else [n.val] + preorder(n.left) + preorder(n.right)

                    def chain(n):
                        out = []
                        while n:
                            assert n.left is None
                            out.append(n.val)
                            n = n.right
                        return out

                    assert chain(flatten(T(1, T(2, T(3), T(4)), T(5, None, T(6))))) == [1, 2, 3, 4, 5, 6] and flatten(None) is None
                    rng = random.Random(44)
                    for _ in range(200):
                        t = random_tree(rng, 6)
                        expected = preorder(t)
                        assert chain(flatten(t)) == expected
                    print(chain(flatten(T(1, T(2, T(3), T(4)), T(5, None, T(6))))))
                    ''', 'O(n) time (each edge is walked a constant number of times), O(1) extra space.', 'Only left children, only right children, empty tree.', 'Collect the pre-order list, then relink: O(n) extra space.'),
            problem('TRE-18', 'Autocomplete column names', 'Medium', 'Trie with prefix counts',
                    'Build a structure over column names that answers: how many names start with a prefix, and the first few names (alphabetically) with that prefix.', 'Names order_id, order_ts, orders, owner: prefix "order" has 3, first two are order_id, order_ts.',
                    ['Each trie node can count the names passing through it.', 'A depth-first walk in sorted order lists completions alphabetically.'],
                    'Insert names into a trie storing pass-through counts and end markers; answer counts at the prefix node and walk it for completions.',
                    '''
                    import random

                    class Node:
                        __slots__ = ("kids", "count", "end")
                        def __init__(self):
                            self.kids, self.count, self.end = {}, 0, 0

                    class Trie:
                        def __init__(self):
                            self.root = Node()
                        def add(self, word):
                            node = self.root
                            node.count += 1
                            for ch in word:
                                node = node.kids.setdefault(ch, Node())
                                node.count += 1
                            node.end += 1
                        def _find(self, prefix):
                            node = self.root
                            for ch in prefix:
                                node = node.kids.get(ch)
                                if node is None:
                                    return None
                            return node
                        def count_prefix(self, prefix):
                            node = self._find(prefix)
                            return node.count if node else 0
                        def complete(self, prefix, limit):
                            node, out = self._find(prefix), []
                            def walk(n, path):
                                if len(out) >= limit:
                                    return
                                if n.end:
                                    out.append(path)
                                for ch in sorted(n.kids):
                                    walk(n.kids[ch], path + ch)
                            if node:
                                walk(node, prefix)
                            return out

                    t = Trie()
                    for name in ("order_id", "order_ts", "orders", "owner"):
                        t.add(name)
                    assert t.count_prefix("order") == 3 and t.complete("order", 2) == ["order_id", "order_ts"] and t.count_prefix("x") == 0
                    rng = random.Random(45)
                    words = ["".join(rng.choices("abc", k=rng.randrange(1, 5))) for _ in range(200)]
                    t = Trie()
                    for w in words:
                        t.add(w)
                    for _ in range(200):
                        prefix = "".join(rng.choices("abc", k=rng.randrange(3)))
                        assert t.count_prefix(prefix) == sum(w.startswith(prefix) for w in words)
                        assert t.complete(prefix, 4) == sorted({w for w in words if w.startswith(prefix)})[:4]
                    print(t.count_prefix("a"), t.complete("ab", 3))
                    ''', 'Insert and count: O(length). Completion: O(length + nodes visited).', 'Duplicate names (counted twice, listed once), empty prefix, a prefix that is itself a name.', 'Scan all names for each query: O(N·length).'),
        ),
        chapter('medium-graphs-dp-2', 'Problems: More Medium Graphs and DP', 'Intermediate',
            problem('GRF-13', 'Fewest dial turns to reach a config code', 'Medium', 'BFS on a state space',
                    'A 4-digit dial starts at "0000"; each turn moves one digit up or down by one (wrapping 9↔0). Some codes are forbidden. Return the fewest turns to reach the target, or −1.', 'Target "0202" with forbidden `["0201", "0101", "0102", "1212", "2002"]` gives 6.',
                    ['Each code is a node with 8 neighbours.', 'BFS gives the fewest turns.'], 'BFS from "0000", skipping forbidden and seen codes.',
                    '''
                    import random
                    from collections import deque

                    def fewest_turns(target, forbidden):
                        forbidden = set(forbidden)
                        if "0000" in forbidden:
                            return -1
                        queue, seen = deque([("0000", 0)]), {"0000"}
                        while queue:
                            code, d = queue.popleft()
                            if code == target:
                                return d
                            for i in range(4):
                                for step in (1, -1):
                                    nxt = code[:i] + str((int(code[i]) + step) % 10) + code[i + 1:]
                                    if nxt not in seen and nxt not in forbidden:
                                        seen.add(nxt)
                                        queue.append((nxt, d + 1))
                        return -1

                    assert fewest_turns("0202", ["0201", "0101", "0102", "1212", "2002"]) == 6
                    assert fewest_turns("8888", ["0001", "0010", "0100", "1000", "0009", "0090", "0900", "9000"]) == -1
                    rng = random.Random(46)
                    for _ in range(20):                                    # with nothing forbidden the answer has a closed form
                        t = "".join(rng.choices("0123456789", k=4))
                        assert fewest_turns(t, []) == sum(min(int(d), 10 - int(d)) for d in t)
                    print(fewest_turns("0202", ["0201", "0101", "0102", "1212", "2002"]))
                    ''', 'O(10⁴ × 8) in the worst case: every code once.', 'Start forbidden, target forbidden, target "0000".', 'DFS without depth limits: may not find the shortest.'),
            problem('GRF-14', 'Best root server for a tree network', 'Medium', 'Peel leaves layer by layer',
                    'Servers and links form a tree. Return every server that, used as the root, gives the smallest tree height.', '6 servers with edges (3,0), (3,1), (3,2), (3,4), (5,4) give `[3, 4]`.',
                    ['The best roots are the centre of the longest path: one or two nodes.', 'Repeatedly removing all leaves converges on the centre.'],
                    'Topological peeling: remove the current leaves, find new leaves, until at most two nodes remain.',
                    '''
                    import random
                    from collections import deque

                    def best_roots(n, edges):
                        if n <= 2:
                            return list(range(n))
                        adj = [set() for _ in range(n)]
                        for a, b in edges:
                            adj[a].add(b)
                            adj[b].add(a)
                        leaves, remaining = [i for i in range(n) if len(adj[i]) == 1], n
                        while remaining > 2:
                            remaining -= len(leaves)
                            new = []
                            for leaf in leaves:
                                nb = adj[leaf].pop()
                                adj[nb].discard(leaf)
                                if len(adj[nb]) == 1:
                                    new.append(nb)
                            leaves = new
                        return sorted(leaves)

                    def brute(n, edges):
                        adj = [[] for _ in range(n)]
                        for a, b in edges:
                            adj[a].append(b)
                            adj[b].append(a)
                        def height(root):
                            dist, q = {root: 0}, deque([root])
                            while q:
                                u = q.popleft()
                                for v in adj[u]:
                                    if v not in dist:
                                        dist[v] = dist[u] + 1
                                        q.append(v)
                            return max(dist.values())
                        hs = [height(r) for r in range(n)]
                        return [r for r in range(n) if hs[r] == min(hs)]

                    assert best_roots(6, [(3, 0), (3, 1), (3, 2), (3, 4), (5, 4)]) == [3, 4] and best_roots(1, []) == [0]
                    rng = random.Random(47)
                    for _ in range(200):
                        n = rng.randrange(1, 12)
                        edges = [(i, rng.randrange(i)) for i in range(1, n)]          # a random tree
                        assert best_roots(n, edges) == brute(n, edges)
                    print(best_roots(6, [(3, 0), (3, 1), (3, 2), (3, 4), (5, 4)]))
                    ''', 'O(n) time.', 'One or two nodes, a star, a path (two centres for even length).', 'BFS from every node: O(n²).'),
            problem('GRF-15', 'Cheapest transfer route with limited hops', 'Medium', 'Bellman-Ford with a round limit',
                    'Links between regions have transfer costs. Return the cheapest cost from source to destination using at most k intermediate regions, or −1.', 'Links (0→1, 100), (1→2, 100), (0→2, 500): k = 1 gives 200, k = 0 gives 500.',
                    ['At most k stops means at most k + 1 links.', 'Relax all links k + 1 times, from a copy of the previous round so a round adds only one link.'],
                    'Bellman-Ford limited to k + 1 rounds, each round reading the previous round\'s costs.',
                    '''
                    import random

                    def cheapest(n, links, src, dst, k):
                        cost = [float("inf")] * n
                        cost[src] = 0
                        for _ in range(k + 1):
                            nxt = cost[:]                                  # read only the previous round
                            for a, b, c in links:
                                if cost[a] + c < nxt[b]:
                                    nxt[b] = cost[a] + c
                            cost = nxt
                        return -1 if cost[dst] == float("inf") else cost[dst]

                    def brute(n, links, src, dst, k):
                        best = float("inf")
                        def walk(node, spent, edges_used):
                            nonlocal best
                            if node == dst:
                                best = min(best, spent)
                            if edges_used == k + 1:
                                return
                            for a, b, c in links:
                                if a == node:
                                    walk(b, spent + c, edges_used + 1)
                        walk(src, 0, 0)
                        return -1 if best == float("inf") else best

                    links = [(0, 1, 100), (1, 2, 100), (0, 2, 500)]
                    assert cheapest(3, links, 0, 2, 1) == 200 and cheapest(3, links, 0, 2, 0) == 500
                    rng = random.Random(48)
                    for _ in range(200):
                        n = rng.randrange(2, 6)
                        ls = [(rng.randrange(n), rng.randrange(n), rng.randrange(1, 10)) for _ in range(rng.randrange(8))]
                        src, dst, k = rng.randrange(n), rng.randrange(n), rng.randrange(3)
                        assert cheapest(n, ls, src, dst, k) == brute(n, ls, src, dst, k)
                    print(cheapest(3, links, 0, 2, 1), cheapest(3, links, 0, 2, 0))
                    ''', 'O(k·E) time, O(n) space.', 'Source equals destination (0), unreachable destination, parallel links.', 'Enumerate all walks up to k + 1 links: exponential. Plain Dijkstra ignores the hop limit.'),
            problem('GRF-16', 'Cells that drain to both edges', 'Medium', 'Reverse multi-source search',
                    'On a height grid, water flows to an adjacent cell of equal or lower height. Return the cells from which water can reach both the top-or-left edge and the bottom-or-right edge.', 'In a 5 × 5 example, 7 cells qualify (see the output).',
                    ['Searching from every cell is slow.', 'Search uphill from each edge instead and intersect.'], 'Two searches starting from the edge cells, moving to neighbours that are at least as high; intersect the visited sets.',
                    '''
                    import random

                    def both_edges(h):
                        rows, cols = len(h), (len(h[0]) if h else 0)
                        def climb(starts):
                            seen, stack = set(starts), list(starts)
                            while stack:
                                r, c = stack.pop()
                                for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                                    if 0 <= nr < rows and 0 <= nc < cols and (nr, nc) not in seen and h[nr][nc] >= h[r][c]:
                                        seen.add((nr, nc))
                                        stack.append((nr, nc))
                            return seen
                        top_left = climb([(0, c) for c in range(cols)] + [(r, 0) for r in range(rows)])
                        bottom_right = climb([(rows - 1, c) for c in range(cols)] + [(r, cols - 1) for r in range(rows)])
                        return sorted(top_left & bottom_right)

                    def brute(h):
                        rows, cols = len(h), len(h[0])
                        out = []
                        for r in range(rows):
                            for c in range(cols):
                                seen, stack, a, b = {(r, c)}, [(r, c)], False, False
                                while stack:
                                    y, x = stack.pop()
                                    a |= y == 0 or x == 0
                                    b |= y == rows - 1 or x == cols - 1
                                    for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                                        if 0 <= ny < rows and 0 <= nx < cols and (ny, nx) not in seen and h[ny][nx] <= h[y][x]:
                                            seen.add((ny, nx))
                                            stack.append((ny, nx))
                                if a and b:
                                    out.append((r, c))
                        return out

                    grid = [[1, 2, 2, 3, 5], [3, 2, 3, 4, 4], [2, 4, 5, 3, 1], [6, 7, 1, 4, 5], [5, 1, 1, 2, 4]]
                    print(both_edges(grid))
                    assert both_edges(grid) == brute(grid) and both_edges([]) == []
                    rng = random.Random(49)
                    for _ in range(200):
                        g = [[rng.randrange(4) for _ in range(rng.randrange(1, 5))]]
                        g += [[rng.randrange(4) for _ in g[0]] for _ in range(rng.randrange(4))]
                        assert both_edges(g) == brute(g)
                    ''', 'O(rows × cols) time.', 'Single row or column (every cell touches both edges), flat terrain.', 'Search downhill from every cell: O((rows × cols)²).'),
            problem('GRF-17', 'Capture fully enclosed regions', 'Medium', 'Mark from the border',
                    'In a grid of "X" and "O", flip every region of "O" that does not touch the border to "X".', '`["XXXX", "XOOX", "XXOX", "XOXX"]` gives `["XXXX", "XXXX", "XXXX", "XOXX"]`.',
                    ['Regions touching the border survive.', 'Mark them first, then flip everything else.'], 'DFS from every border "O" marking safe cells; then flip unmarked "O" cells.',
                    '''
                    import random
                    from collections import deque

                    def capture(grid):
                        g = [list(row) for row in grid]
                        rows, cols = len(g), (len(g[0]) if g else 0)
                        safe = set()
                        stack = [(r, c) for r in range(rows) for c in range(cols)
                                 if (r in (0, rows - 1) or c in (0, cols - 1)) and g[r][c] == "O"]
                        safe.update(stack)
                        while stack:
                            r, c = stack.pop()
                            for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                                if 0 <= nr < rows and 0 <= nc < cols and g[nr][nc] == "O" and (nr, nc) not in safe:
                                    safe.add((nr, nc))
                                    stack.append((nr, nc))
                        return ["".join("X" if ch == "O" and (r, c) not in safe else ch for c, ch in enumerate(row)) for r, row in enumerate(g)]

                    def brute(grid):
                        rows, cols, out = len(grid), len(grid[0]), [list(r) for r in grid]
                        seen = set()
                        for r in range(rows):
                            for c in range(cols):
                                if grid[r][c] == "O" and (r, c) not in seen:
                                    region, q = [], deque([(r, c)])
                                    seen.add((r, c))
                                    while q:
                                        y, x = q.popleft()
                                        region.append((y, x))
                                        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                                            if 0 <= ny < rows and 0 <= nx < cols and grid[ny][nx] == "O" and (ny, nx) not in seen:
                                                seen.add((ny, nx))
                                                q.append((ny, nx))
                                    if not any(y in (0, rows - 1) or x in (0, cols - 1) for y, x in region):
                                        for y, x in region:
                                            out[y][x] = "X"
                        return ["".join(r) for r in out]

                    assert capture(["XXXX", "XOOX", "XXOX", "XOXX"]) == ["XXXX", "XXXX", "XXXX", "XOXX"] and capture([]) == []
                    rng = random.Random(50)
                    for _ in range(300):
                        cols = rng.randrange(1, 6)
                        g = ["".join(rng.choices("XO", k=cols)) for _ in range(rng.randrange(1, 6))]
                        assert capture(g) == brute(g)
                    print(capture(["XXXX", "XOOX", "XXOX", "XOXX"]))
                    ''', 'O(rows × cols) time.', 'All "O", grids of one row or column (everything touches the border).', 'For each region, search to see if it reaches the border: also linear if regions are visited once, but easier to get wrong.'),
            problem('DP-13', 'Cheapest route across a cost grid', 'Medium', '2-D DP in one row',
                    'Move from the top-left to the bottom-right of a cost grid, only right or down. Return the minimum total cost (including both ends).', '`[[1, 3, 1], [1, 5, 1], [4, 2, 1]]` gives 7.',
                    ['The best cost to a cell comes from above or from the left.'], 'One row of DP values updated left to right: dp[c] = cost + min(dp[c] (above), dp[c − 1] (left)).',
                    '''
                    import random
                    from functools import lru_cache

                    def cheapest_route(cost):
                        cols = len(cost[0])
                        dp = [float("inf")] * cols
                        dp[0] = 0
                        for row in cost:
                            for c in range(cols):
                                dp[c] = row[c] + (min(dp[c], dp[c - 1]) if c else dp[c])
                        return dp[-1]

                    def brute(cost):
                        rows, cols = len(cost), len(cost[0])
                        @lru_cache(maxsize=None)
                        def go(r, c):
                            if r == rows - 1 and c == cols - 1:
                                return cost[r][c]
                            options = []
                            if r + 1 < rows:
                                options.append(go(r + 1, c))
                            if c + 1 < cols:
                                options.append(go(r, c + 1))
                            return cost[r][c] + min(options)
                        return go(0, 0)

                    assert cheapest_route([[1, 3, 1], [1, 5, 1], [4, 2, 1]]) == 7
                    rng = random.Random(51)
                    for _ in range(200):
                        cols = rng.randrange(1, 6)
                        g = [[rng.randrange(10) for _ in range(cols)] for _ in range(rng.randrange(1, 6))]
                        assert cheapest_route(g) == brute(g)
                    print(cheapest_route([[1, 3, 1], [1, 5, 1], [4, 2, 1]]))
                    ''', 'O(rows × cols) time, O(cols) space.', 'One row or one column, zero costs.', 'Enumerate all paths: O(C(rows + cols, rows)).'),
            problem('DP-14', 'Longest mirrored subsequence of a code', 'Medium', 'Interval DP',
                    'Return the length of the longest subsequence (not necessarily contiguous) that reads the same backwards.', '`"bbbab"` gives 4 (`"bbbb"`).',
                    ['Matching ends add 2 to the inside answer.', 'Otherwise drop one end.'], 'dp[i][j] for the substring i..j, filled from short to long (i descending).',
                    '''
                    import random
                    from itertools import combinations

                    def longest_pal_subseq(s):
                        n = len(s)
                        if n == 0:
                            return 0
                        dp = [[0] * n for _ in range(n)]
                        for i in range(n - 1, -1, -1):
                            dp[i][i] = 1
                            for j in range(i + 1, n):
                                dp[i][j] = dp[i + 1][j - 1] + 2 if s[i] == s[j] else max(dp[i + 1][j], dp[i][j - 1])
                        return dp[0][n - 1]

                    def brute(s):
                        for k in range(len(s), 0, -1):
                            if any(c == c[::-1] for c in combinations(s, k)):
                                return k
                        return 0

                    rng = random.Random(52)
                    assert longest_pal_subseq("bbbab") == 4 and longest_pal_subseq("cbbd") == 2 and longest_pal_subseq("") == 0
                    assert all(longest_pal_subseq(s) == brute(s) for s in ("".join(rng.choices("abc", k=rng.randrange(10))) for _ in range(200)))
                    print(longest_pal_subseq("bbbab"))
                    ''', 'O(n²) time and space (O(n) space with two rows).', 'Empty string, all distinct characters (1).', 'Check every subsequence: O(2ⁿ·n). Equivalent to the LCS of the string and its reverse (DP-03).'),
            problem('DP-15', 'Signs that reach a target balance', 'Medium', 'DP over reachable sums',
                    'Put + or − in front of each amount. Count the sign assignments whose total equals the target.', '`[1, 1, 1, 1, 1]` with target 3 gives 5.',
                    ['Track how many ways reach each running total.'], 'A Counter of running totals; each amount doubles the states (±).',
                    '''
                    import random
                    from collections import Counter
                    from itertools import product

                    def sign_ways(amounts, target):
                        ways = Counter({0: 1})
                        for a in amounts:
                            nxt = Counter()
                            for total, w in ways.items():
                                nxt[total + a] += w
                                nxt[total - a] += w
                            ways = nxt
                        return ways[target]

                    brute = lambda xs, t: sum(sum(s * x for s, x in zip(signs, xs)) == t for signs in product((1, -1), repeat=len(xs)))
                    rng = random.Random(53)
                    assert sign_ways([1, 1, 1, 1, 1], 3) == 5 and sign_ways([], 0) == 1 and sign_ways([0], 0) == 2
                    assert all(sign_ways(xs, t) == brute(xs, t) for xs, t in
                               (([rng.randrange(4) for _ in range(rng.randrange(9))], rng.randrange(-5, 6)) for _ in range(200)))
                    print(sign_ways([1, 1, 1, 1, 1], 3))
                    ''', 'O(n × range of sums) time.', 'Zeros (each doubles the count), unreachable targets, an empty list (one way to reach 0).', 'Try all 2ⁿ sign patterns. The subset-sum reformulation (P = (total + target)/2) also works.'),
            problem('DP-16', 'Trading with a cooldown day', 'Medium', 'State machine DP',
                    'Given daily prices, make as many buy-then-sell trades as you like, holding at most one unit, but after selling you must wait one day before buying. Return the maximum profit.', '`[1, 2, 3, 0, 2]` gives 3 (buy, sell, cooldown, buy, sell).',
                    ['Three states each day: holding, just sold, resting.'], 'Update hold, sold and rest from the previous day\'s values.',
                    '''
                    import random
                    from functools import lru_cache

                    def max_profit_cooldown(prices):
                        hold, sold, rest = float("-inf"), 0, 0
                        for p in prices:
                            hold, sold, rest = max(hold, rest - p), hold + p, max(rest, sold)
                        return max(sold, rest)

                    def brute(prices):
                        @lru_cache(maxsize=None)
                        def go(i, holding):
                            if i >= len(prices):
                                return 0
                            best = go(i + 1, holding)
                            if holding:
                                best = max(best, prices[i] + go(i + 2, False))   # sell, skip tomorrow
                            else:
                                best = max(best, -prices[i] + go(i + 1, True))
                            return best
                        return go(0, False)

                    rng = random.Random(54)
                    assert max_profit_cooldown([1, 2, 3, 0, 2]) == 3 and max_profit_cooldown([]) == 0 and max_profit_cooldown([5, 4]) == 0
                    assert all(max_profit_cooldown(p) == brute(tuple(p)) for p in ([rng.randrange(10) for _ in range(rng.randrange(10))] for _ in range(300)))
                    print(max_profit_cooldown([1, 2, 3, 0, 2]))
                    ''', 'O(n) time, O(1) space.', 'Falling prices (0), empty list.', 'Try every set of trades: exponential.'),
            problem('DP-17', 'Largest square block of free rack slots', 'Medium', '2-D DP on squares',
                    'A grid marks free slots with "1". Return the area of the largest all-free square.', '`["10100", "10111", "11111", "10010"]` gives 4.',
                    ['A square ending at (r, c) is limited by the squares ending above, left and diagonally.'], 'dp = 1 + min(up, left, up-left) for free cells; track the largest side.',
                    '''
                    import random

                    def largest_free_square(grid):
                        rows, cols = len(grid), (len(grid[0]) if grid else 0)
                        dp = [[0] * (cols + 1) for _ in range(rows + 1)]
                        best = 0
                        for r in range(rows):
                            for c in range(cols):
                                if grid[r][c] == "1":
                                    dp[r + 1][c + 1] = 1 + min(dp[r][c + 1], dp[r + 1][c], dp[r][c])
                                    best = max(best, dp[r + 1][c + 1])
                        return best * best

                    def brute(grid):
                        rows, cols, best = len(grid), len(grid[0]), 0
                        for r in range(rows):
                            for c in range(cols):
                                k = 1
                                while r + k <= rows and c + k <= cols and all(grid[y][x] == "1" for y in range(r, r + k) for x in range(c, c + k)):
                                    best = max(best, k)
                                    k += 1
                        return best * best

                    assert largest_free_square(["10100", "10111", "11111", "10010"]) == 4 and largest_free_square([]) == 0
                    rng = random.Random(55)
                    for _ in range(300):
                        cols = rng.randrange(1, 6)
                        g = ["".join(rng.choices("01", weights=[1, 3], k=cols)) for _ in range(rng.randrange(1, 6))]
                        assert largest_free_square(g) == brute(g)
                    print(largest_free_square(["10100", "10111", "11111", "10010"]))
                    ''', 'O(rows × cols) time and space (one row suffices).', 'No free slots (0), a single row.', 'Check every top-left corner and size: O((rows × cols)·min(rows, cols)²).'),
        ),
    ]
