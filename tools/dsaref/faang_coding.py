"""Track 2: FAANG-style coding. Method, pattern recognition, Python toolkit, an original problem bank and mock interviews.

Problems are original statements of well-known patterns; none is presented as asked by a particular company.
"""
from dsaref.kit import chapter, followups, h3, mistakes, ol, p, problem, py, refs, table, ul

TRACK = {
    'slug': 'faang-coding', 'short': 'FAANG Coding', 'title': 'FAANG', 'accent': 'Coding', 'icon': 'target', 'tone': 'lav',
    'card': 'Pattern recognition, optimised solutions and challenging interview problems.',
    'when': 'use it to practise timed problem solving: learn the method, then work the problems with hints before opening solutions.',
    'desc': 'FAANG-level coding interview preparation for data engineers: a 15-step method, pattern recognition, Python toolkit, tested problems and mock interviews.',
    'lead': 'How strong candidates solve problems they have not seen: a repeatable method, the clues that point to each pattern, and original problems with hints, brute force, optimised solutions and tests. Try each problem before opening its solution.',
}


ORDER = ['method', 'patterns', 'python-toolkit', 'warmups', 'easy-arrays-hashing', 'easy-strings', 'easy-structures', 'arrays-hashing', 'window-pointers', 'search-problems', 'stacks-heaps',
         'backtracking-problems', 'trees-graphs-dp', 'tree-graph-problems', 'dp-problems', 'medium-arrays-strings', 'medium-structures', 'medium-graphs-search', 'medium-arrays-windows-2', 'medium-design-trees', 'medium-graphs-dp-2', 'hard-arrays-strings', 'hard-stacks-heaps-design', 'hard-graphs', 'hard-dp', 'hard-search-graphs', 'maths-bits-problems', 'mock-1'] + [f'mock-{n}' for n in range(2, 11)]


def chapters():
    import re
    from dsaref import faang_more, mocks, problems_easy, problems_hard, problems_hard_b, problems_maths, problems_medium, problems_medium_b
    found = {c['id']: c for c in _core() + faang_more.chapters() + problems_easy.chapters() + problems_medium.chapters() + problems_medium_b.chapters() + problems_hard.chapters() + problems_hard_b.chapters() + problems_maths.chapters() + mocks.chapters()}
    assert sorted(found) == sorted(ORDER), sorted(set(found) ^ set(ORDER))
    ids = re.findall(r'<div class="dsa-prob" id="([^"]+)"', ''.join(c['html'] for c in found.values()))
    assert len(ids) == len(set(ids)), 'duplicate problem ids'
    from dsaref.problem_extras import EXTRAS
    assert set(EXTRAS) <= {i.upper() for i in ids}, sorted(set(EXTRAS) - {i.upper() for i in ids})
    return [found[i] for i in ORDER]


def _core():
    return [
        chapter('method', 'A 15-Step Method for Coding Interviews', 'Beginner',
            ol('**Understand** the problem; restate it in your words.', '**Clarify** assumptions: input types, duplicates, negatives, empty input, sorted or not.',
               '**Constraints**: n up to what? They decide the target complexity (see the table below).', '**Examples**: work a normal case and a tricky one by hand.',
               '**Edge cases**: empty, one element, all equal, very large values.', '**Baseline**: state a brute-force solution, even if slow.',
               '**Analyse** its time and space.', '**Find the bottleneck**: which repeated work can be avoided?',
               '**Choose** a data structure or pattern that removes it.', '**Explain** the optimised idea before coding; get agreement.',
               '**Implement** cleanly with meaningful names.', '**Dry-run** the code on your example, line by line.',
               '**State** final time and space complexity.', '**Discuss alternatives** and trade-offs.',
               '**Scale it**: what changes when data does not fit in memory or arrives as a stream?'),
            table(('Constraint on n', 'Target complexity'), ('n ≤ 20', 'O(2ⁿ) or O(n!) backtracking is acceptable'), ('n ≤ 5,000', 'O(n²)'),
                  ('n ≤ 10⁶', 'O(n log n) or O(n)'), ('n ≥ 10⁸ or a stream', 'O(n) one pass, O(1) or bounded memory')),
            table(('Phase', '45-minute round', '60-minute round'),
                  ('Introductions', '3 min', '5 min'), ('Clarify and examples', '5 min', '7 min'), ('Approach and complexity', '7 min', '8 min'),
                  ('Code', '18 min', '22 min'), ('Test and dry-run', '7 min', '8 min'), ('Follow-ups, scaling, your questions', '5 min', '10 min')),
            mistakes('Coding before agreeing the approach.', 'Silently ignoring edge cases instead of naming them.', 'Stopping at "it works" without complexity and tests.')),

        chapter('patterns', 'Recognising the Pattern', 'Intermediate',
            table(('Problem clue', 'Likely pattern', 'Watch out'),
                  ('Sorted input, find a value or boundary', 'Binary search', 'Duplicates: use lower or upper bound'),
                  ('Contiguous subarray or substring, longest or shortest', 'Sliding window', 'Only when shrinking the window keeps validity monotone'),
                  ('Subarray sum equals k', 'Prefix sum + hash map', 'Sliding window fails with negative numbers'),
                  ('Pair or triplet in sorted data', 'Two pointers', 'Unsorted: sort first (O(n log n)) or use a hash set'),
                  ('Repeated membership checks', 'Hash set or map', 'Memory for very large key sets'),
                  ('Top K, Kth largest', 'Heap of size k, or quickselect', 'Top K of totals needs aggregation first'),
                  ('Next greater or smaller element', 'Monotonic stack', ''),
                  ('Maximum or minimum in every window', 'Monotonic deque', ''),
                  ('Overlapping time ranges', 'Sort by start, merge; or sweep line', 'Inclusive versus exclusive ends'),
                  ('Dependency ordering', 'Topological sort', 'Cycles and missing nodes'),
                  ('Shortest path, unweighted', 'BFS', ''), ('Shortest path, non-negative weights', 'Dijkstra', 'Negative weights need Bellman-Ford'),
                  ('Connected groups, merging sets', 'Union-find or BFS/DFS', ''),
                  ('All combinations, subsets, arrangements', 'Backtracking', 'Prune early; n must be small'),
                  ('Count ways, minimum cost, overlapping subproblems', 'Dynamic programming', 'Greedy may be wrong: test a counterexample'),
                  ('Data larger than memory', 'External sort, partitioning, streaming', ''),
                  ('Approximate distinct count or frequency', 'HyperLogLog, Count-Min sketch', 'Not for exact billing figures'),
                  ('Uniform sample from a stream of unknown size', 'Reservoir sampling', '')),
            p('When two patterns fit, compare their costs on the stated constraints and say why you chose one.')),

        chapter('python-toolkit', 'The Python Toolkit and Its Costs', 'Intermediate',
            table(('Operation', 'Cost', 'Note'),
                  ('`list[i]`, `list.append(x)`', 'O(1), O(1) amortized', ''), ('`list.pop(0)`, `list.insert(0, x)`, `x in list`', 'O(n)', 'Use deque or set'),
                  ('`dict[k]`, `k in dict`, `set.add`', 'O(1) average, O(n) worst', 'Keys must be hashable'),
                  ('`deque.append / appendleft / popleft`', 'O(1)', 'Indexing the middle is O(n)'),
                  ('`heapq.heappush / heappop`', 'O(log n)', '`heapify` is O(n)'), ('`bisect.bisect_left`', 'O(log n)', '`insort` is O(n) because of the shift'),
                  ('`sorted(x)`, `list.sort()`', 'O(n log n)', 'Stable; O(n) on already sorted input'),
                  ('`Counter(iterable)`, `most_common(k)`', 'O(n), O(n log k)', ''), ('`s1 & s2` (set intersection)', 'O(min(len(s1), len(s2)))', '')),
            py('''
                from collections import Counter, defaultdict, deque
                from itertools import accumulate, groupby, islice, pairwise
                from functools import lru_cache
                import bisect, heapq

                orders = [("c1", 30), ("c2", 5), ("c1", 20), ("c3", 50), ("c2", 25)]
                totals = defaultdict(int)
                for customer, amount in orders:
                    totals[customer] += amount
                print("totals:", dict(totals), "| top 2:", heapq.nlargest(2, totals.items(), key=lambda kv: kv[1]))
                print("running sum:", list(accumulate(a for _, a in orders)))
                print("gaps between sorted ids:", [b - a for a, b in pairwise([3, 4, 7, 8, 12])])
                print("runs:", [(k, len(list(g))) for k, g in groupby("aaabccdd")])
                print("first 3 of a generator:", list(islice((x * x for x in range(10**9)), 3)))

                @lru_cache(maxsize=None)
                def ways(n):                       # number of ways to climb n steps by 1 or 2
                    return 1 if n <= 1 else ways(n - 1) + ways(n - 2)
                assert ways(30) == 1346269
                print("ways(30):", ways(30), "| cache:", ways.cache_info().hits, "hits")
            '''),
            refs(('Python time complexity', 'https://wiki.python.org/moin/TimeComplexity'), ('Python docs: collections', 'https://docs.python.org/3/library/collections.html'),
                 ('Python docs: itertools', 'https://docs.python.org/3/library/itertools.html'))),

        chapter('arrays-hashing', 'Problems: Arrays, Strings and Hashing', 'Intermediate',
            problem('ARR-01', 'Two readings that sum to a target', 'Easy', 'Hash map',
                    'Given a list of integer sensor readings and a target, return the indexes of two different readings whose sum is the target, or `None`. Return the pair with the smallest second index.',
                    '`[3, 9, 4, 7]`, target 11 gives `(2, 3)` because 4 + 7 = 11.',
                    ['For each reading, what partner value would you need?', 'Can you remember every value seen so far with its index?'],
                    'One pass with a dictionary from value to index; for each x look up `target - x` before storing x, so an element is never paired with itself.',
                    '''
                    def pair_for_target(nums, target):
                        seen = {}
                        for i, x in enumerate(nums):
                            j = seen.get(target - x)
                            if j is not None:
                                return (j, i)
                            seen.setdefault(x, i)
                        return None

                    assert pair_for_target([3, 9, 4, 7], 11) == (2, 3)
                    assert pair_for_target([5, 5], 10) == (0, 1) and pair_for_target([5], 10) is None
                    assert pair_for_target([], 0) is None and pair_for_target([-2, 7, 4], 2) == (0, 2)
                    print(pair_for_target([3, 9, 4, 7], 11))
                    ''', 'O(n) time, O(n) space.', 'Duplicates, negatives, no answer, empty input.', 'Check every pair: O(n²).',
                    [('The list is sorted. Can you use less memory?', 'Two pointers from both ends: O(n) time, O(1) space.')]),
            problem('ARR-02', 'Three amounts that cancel out', 'Medium', 'Sort + two pointers',
                    'Return every unique triplet of values from a list that sums to zero (for example refunds that cancel charges). Each triplet sorted ascending; no duplicate triplets.',
                    '`[-1, 0, 1, 2, -1, -4]` gives `[[-1, -1, 2], [-1, 0, 1]]`.',
                    ['Sorting makes duplicates adjacent.', 'Fix the first value, then solve a two-sum on the rest with two pointers.'],
                    'Sort; for each index i (skipping equal values), move two pointers inward over the suffix, skipping duplicates after each match.',
                    '''
                    def zero_triplets(nums):
                        nums, out = sorted(nums), []
                        for i in range(len(nums) - 2):
                            if i and nums[i] == nums[i - 1]:
                                continue
                            lo, hi = i + 1, len(nums) - 1
                            while lo < hi:
                                s = nums[i] + nums[lo] + nums[hi]
                                if s < 0:
                                    lo += 1
                                elif s > 0:
                                    hi -= 1
                                else:
                                    out.append([nums[i], nums[lo], nums[hi]])
                                    lo += 1
                                    while lo < hi and nums[lo] == nums[lo - 1]:
                                        lo += 1
                        return out

                    assert zero_triplets([-1, 0, 1, 2, -1, -4]) == [[-1, -1, 2], [-1, 0, 1]]
                    assert zero_triplets([0, 0, 0, 0]) == [[0, 0, 0]] and zero_triplets([1, 2]) == []
                    print(zero_triplets([-1, 0, 1, 2, -1, -4]))
                    ''', 'O(n²) time, O(1) extra space besides the output (O(n) for the sorted copy).', 'All zeros, fewer than three values, many duplicates.', 'Three nested loops plus a set of tuples: O(n³).'),
            problem('ARR-03', 'Subarrays with an exact total', 'Medium', 'Prefix sum + hash map',
                    'Count contiguous runs of daily net flows (which can be negative) whose sum equals k.',
                    '`[1, -1, 2, 1, -2]`, k = 2 gives 3: `[1, -1, 2]`, `[2]` and `[-1, 2, 1]`.',
                    ['A run sum is a difference of two prefix sums.', 'How many earlier prefix sums equal `current - k`?', 'Why does a sliding window fail here?'],
                    'Keep a Counter of prefix sums seen (starting with 0 once). At each position add `count[prefix - k]`. A sliding window fails because negative numbers break the "grow to increase, shrink to decrease" rule.',
                    '''
                    from collections import Counter

                    def count_runs(nums, k):
                        seen, prefix, total = Counter({0: 1}), 0, 0
                        for x in nums:
                            prefix += x
                            total += seen[prefix - k]
                            seen[prefix] += 1
                        return total

                    def brute(nums, k):
                        return sum(sum(nums[i:j]) == k for i in range(len(nums)) for j in range(i + 1, len(nums) + 1))

                    assert count_runs([1, -1, 2, 1, -2], 2) == brute([1, -1, 2, 1, -2], 2) == 3
                    assert count_runs([0, 0, 0], 0) == 6 and count_runs([], 1) == 0
                    import random
                    rng = random.Random(3)
                    for _ in range(200):
                        xs = [rng.randint(-3, 3) for _ in range(rng.randint(0, 12))]
                        assert count_runs(xs, 1) == brute(xs, 1)
                    print(count_runs([1, -1, 2, 1, -2], 2))
                    ''', 'O(n) time, O(n) space.', 'Zeros (many overlapping runs), negatives, empty list.', 'All O(n²) runs with running sums.'),
            problem('ARR-04', 'Product of all other hours', 'Medium', 'Prefix and suffix products',
                    'For each position return the product of all other values, without division, in O(n).',
                    '`[2, 3, 0, 4]` gives `[0, 0, 24, 0]`.',
                    ['Answer = product of everything left × product of everything right.', 'Can you reuse the output array for one of them?'],
                    'Fill the output with prefix products, then sweep from the right with a running suffix product.',
                    '''
                    def product_except_self(nums):
                        out, left = [1] * len(nums), 1
                        for i, x in enumerate(nums):
                            out[i], left = left, left * x
                        right = 1
                        for i in range(len(nums) - 1, -1, -1):
                            out[i] *= right
                            right *= nums[i]
                        return out

                    assert product_except_self([2, 3, 0, 4]) == [0, 0, 24, 0]
                    assert product_except_self([1, 2, 3, 4]) == [24, 12, 8, 6] and product_except_self([5]) == [1]
                    assert product_except_self([0, 0]) == [0, 0]
                    print(product_except_self([1, 2, 3, 4]))
                    ''', 'O(n) time, O(1) extra space besides the output.', 'One zero, two zeros, single element.', 'Division fails with zeros; nested loops are O(n²).'),
            problem('ARR-05', 'Longest streak of consecutive ids', 'Medium', 'Hash set',
                    'Given unsorted integer ids, return the length of the longest run of consecutive values (order in the input does not matter).',
                    '`[100, 4, 200, 1, 3, 2]` gives 4 (1, 2, 3, 4).',
                    ['Sorting gives O(n log n). Can you do O(n)?', 'Only start counting from a value whose predecessor is absent.'],
                    'Put ids in a set; for each value v with `v - 1` not in the set, count upward. Each value is visited at most twice.',
                    '''
                    def longest_streak(ids):
                        s, best = set(ids), 0
                        for v in s:
                            if v - 1 not in s:
                                n = 1
                                while v + n in s:
                                    n += 1
                                best = max(best, n)
                        return best

                    assert longest_streak([100, 4, 200, 1, 3, 2]) == 4
                    assert longest_streak([]) == 0 and longest_streak([7, 7, 7]) == 1 and longest_streak([-1, 0, 1]) == 3
                    print(longest_streak([100, 4, 200, 1, 3, 2]))
                    ''', 'O(n) average time, O(n) space.', 'Duplicates, negatives, empty input.', 'Sort and scan: O(n log n).',
                    [('Ids are 10 billion rows in a table. How?', 'In SQL: the gaps-and-islands trick, `id - ROW_NUMBER() OVER (ORDER BY id)` is constant within a run; group by it.')]),
            problem('ARR-06', 'Group column names that are anagrams', 'Medium', 'Hash map with canonical key',
                    'Group strings that are anagrams of each other. Return groups sorted by first appearance.',
                    '`["eat", "tea", "tan", "ate", "nat", "bat"]` gives `[["eat","tea","ate"], ["tan","nat"], ["bat"]]`.',
                    ['What do all anagrams share?', 'Sorted letters, or a count of 26 letters, make a key.'],
                    'Key each word by its sorted letters (or a letter-count tuple for long words) in a dict of lists; dicts keep insertion order.',
                    '''
                    from collections import defaultdict

                    def group_anagrams(words):
                        groups = defaultdict(list)
                        for w in words:
                            groups["".join(sorted(w))].append(w)
                        return list(groups.values())

                    assert group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"]) == [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]
                    assert group_anagrams([]) == [] and group_anagrams([""]) == [[""]]
                    print(group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"]))
                    ''', 'O(n·m log m) for n words of length m; O(n·m) with letter counts.', 'Empty strings, case and Unicode (normalise first).')),

        chapter('window-pointers', 'Problems: Sliding Window, Two Pointers and Intervals', 'Intermediate',
            problem('WIN-01', 'Longest session id without a repeated character', 'Medium', 'Variable sliding window',
                    'Return the length of the longest substring with no repeated character.',
                    '`"abcabcbb"` gives 3 (`"abc"`); `"pwwkew"` gives 3 (`"wke"`).',
                    ['Grow the window to the right; when a repeat enters, move the left edge.', 'Remember the last index of each character.'],
                    'Track the last index of each character; when the incoming character was seen inside the window, jump the left edge past it.',
                    '''
                    def longest_unique(s):
                        last, left, best = {}, 0, 0
                        for right, ch in enumerate(s):
                            if last.get(ch, -1) >= left:
                                left = last[ch] + 1
                            last[ch] = right
                            best = max(best, right - left + 1)
                        return best

                    for s, want in [("abcabcbb", 3), ("pwwkew", 3), ("", 0), ("bbbb", 1), ("abba", 2)]:
                        assert longest_unique(s) == want, s
                    print(longest_unique("pwwkew"))
                    ''', 'O(n) time, O(min(n, alphabet)) space.', '`"abba"`: the left edge must never move backwards.'),
            problem('WIN-02', 'Smallest log window containing every error code', 'Hard', 'Variable sliding window + counts',
                    'Given a string of log codes and a string of required codes (with multiplicity), return the shortest substring containing all required codes, or `""`.',
                    '`"ADOBECODEBANC"`, required `"ABC"` gives `"BANC"`.',
                    ['Expand right until the window is valid, then shrink left while it stays valid.', 'Track how many required characters are still missing.'],
                    'Counter of needs plus a `missing` total; expand right, and when `missing == 0` shrink from the left recording the best window.',
                    '''
                    from collections import Counter

                    def min_window(s, t):
                        if not t:
                            return ""
                        need, missing, left, best = Counter(t), len(t), 0, (0, float("inf"))
                        for right, ch in enumerate(s):
                            if need[ch] > 0:
                                missing -= 1
                            need[ch] -= 1
                            while missing == 0:
                                if right - left < best[1] - best[0]:
                                    best = (left, right)
                                need[s[left]] += 1
                                if need[s[left]] > 0:
                                    missing += 1
                                left += 1
                        return "" if best[1] == float("inf") else s[best[0]:best[1] + 1]

                    assert min_window("ADOBECODEBANC", "ABC") == "BANC"
                    assert min_window("a", "aa") == "" and min_window("aa", "aa") == "aa" and min_window("", "a") == ""
                    print(min_window("ADOBECODEBANC", "ABC"))
                    ''', 'O(|s| + |t|) time, O(alphabet) space.', 'Required code repeated, no valid window, empty inputs.'),
            problem('WIN-03', 'Maximum in every rolling window', 'Hard', 'Monotonic deque',
                    'Return the maximum of every window of size k over a list of values.',
                    '`[1, 3, -1, -3, 5, 3, 6, 7]`, k = 3 gives `[3, 3, 5, 5, 6, 7]`.',
                    ['A heap works in O(n log n). Can you do O(n)?', 'An index can be discarded once a larger value arrives after it.'],
                    'Deque of indexes with decreasing values; pop smaller values from the back, expired indexes from the front.',
                    '''
                    from collections import deque

                    def window_max(nums, k):
                        if k <= 0:
                            raise ValueError("k must be positive")
                        q, out = deque(), []
                        for i, x in enumerate(nums):
                            while q and nums[q[-1]] <= x:
                                q.pop()
                            q.append(i)
                            if q[0] == i - k:
                                q.popleft()
                            if i >= k - 1:
                                out.append(nums[q[0]])
                        return out

                    assert window_max([1, 3, -1, -3, 5, 3, 6, 7], 3) == [3, 3, 5, 5, 6, 7]
                    assert window_max([4, 2], 5) == [] and window_max([9], 1) == [9]
                    print(window_max([1, 3, -1, -3, 5, 3, 6, 7], 3))
                    ''', 'O(n) time: each index enters and leaves the deque once. O(k) space.', 'k larger than the list, k = 1, invalid k.'),
            problem('WIN-04', 'Merge overlapping maintenance windows', 'Medium', 'Sort + merge intervals',
                    'Merge overlapping closed intervals `[start, end]` and return them sorted. Touching intervals (end == next start) merge.',
                    '`[[1,3],[8,10],[2,6],[15,18]]` gives `[[1,6],[8,10],[15,18]]`.',
                    ['Sort by start.', 'Compare each interval only with the last merged one.'],
                    'Sort by start; extend the last merged interval when the next starts at or before its end, otherwise append.',
                    '''
                    def merge(intervals):
                        out = []
                        for s, e in sorted(intervals):
                            if out and s <= out[-1][1]:
                                out[-1][1] = max(out[-1][1], e)
                            else:
                                out.append([s, e])
                        return out

                    assert merge([[1, 3], [8, 10], [2, 6], [15, 18]]) == [[1, 6], [8, 10], [15, 18]]
                    assert merge([[1, 4], [4, 5]]) == [[1, 5]] and merge([[1, 10], [2, 3]]) == [[1, 10]] and merge([]) == []
                    print(merge([[1, 3], [8, 10], [2, 6], [15, 18]]))
                    ''', 'O(n log n) time, O(n) for the output.', 'Contained intervals, touching ends, unsorted input.',
                    follow=[('How many meeting rooms are needed for these intervals?', 'Sweep line: +1 at each start, -1 at each end (ends before starts at equal times for half-open intervals); the running maximum is the answer.')]),
            problem('WIN-05', 'Rain trapped between storage racks', 'Hard', 'Two pointers',
                    'Given bar heights, compute how much water is trapped after rain.',
                    '`[0,1,0,2,1,0,1,3,2,1,2,1]` gives 6.',
                    ['Water above a bar = min(max to the left, max to the right) - height.', 'The side with the smaller maximum decides; move that pointer.'],
                    'Two pointers with running left and right maxima; process the side whose maximum is smaller, since its water level is known.',
                    '''
                    def trapped(h):
                        lo, hi, lmax, rmax, water = 0, len(h) - 1, 0, 0, 0
                        while lo < hi:
                            if h[lo] < h[hi]:
                                lmax = max(lmax, h[lo]); water += lmax - h[lo]; lo += 1
                            else:
                                rmax = max(rmax, h[hi]); water += rmax - h[hi]; hi -= 1
                        return water

                    assert trapped([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]) == 6 and trapped([4, 2, 0, 3, 2, 5]) == 9
                    assert trapped([]) == 0 and trapped([3]) == 0 and trapped([1, 2, 3]) == 0
                    print(trapped([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]))
                    ''', 'O(n) time, O(1) space.', 'Monotone heights, fewer than three bars.', 'For each bar scan left and right: O(n²); prefix and suffix max arrays: O(n) space.')),

        chapter('stacks-heaps', 'Problems: Stacks, Heaps and Caches', 'Advanced',
            problem('STK-01', 'Largest rectangle in a usage histogram', 'Hard', 'Monotonic stack',
                    'Given bar heights of width 1, return the area of the largest rectangle that fits under the histogram.',
                    '`[2, 1, 5, 6, 2, 3]` gives 10 (heights 5 and 6, width 2).',
                    ['For each bar, how far can it extend left and right?', 'A stack of increasing heights finds the first smaller bar on each side.'],
                    'Keep indexes of increasing heights; when a lower bar arrives, pop and compute the area of each popped bar with its known boundaries. A sentinel 0 flushes the stack at the end.',
                    '''
                    def largest_rectangle(heights):
                        stack, best = [], 0
                        for i, h in enumerate(heights + [0]):
                            while stack and heights[stack[-1]] >= h:
                                top = stack.pop()
                                width = i if not stack else i - stack[-1] - 1
                                best = max(best, heights[top] * width)
                            stack.append(i)
                        return best

                    assert largest_rectangle([2, 1, 5, 6, 2, 3]) == 10 and largest_rectangle([2, 4]) == 4
                    assert largest_rectangle([]) == 0 and largest_rectangle([3, 3, 3]) == 9
                    print(largest_rectangle([2, 1, 5, 6, 2, 3]))
                    ''', 'O(n) time, O(n) space.', 'Equal heights, empty input, a single bar.'),
            problem('HEP-01', 'Top K frequent event types', 'Medium', 'Counting + heap',
                    'Return the k most frequent event types, most frequent first; break ties alphabetically.',
                    '`["view","buy","view","cart","buy","view"]`, k = 2 gives `["view", "buy"]`.',
                    ['Count first, then select.', 'A heap of size k avoids sorting all distinct types.'],
                    'Counter, then `heapq.nsmallest(k, items, key=(-count, type))`; or bucket sort by count for O(n).',
                    '''
                    import heapq
                    from collections import Counter

                    def top_k_frequent(events, k):
                        counts = Counter(events)
                        return [e for e, _ in heapq.nsmallest(k, counts.items(), key=lambda kv: (-kv[1], kv[0]))]

                    assert top_k_frequent(["view", "buy", "view", "cart", "buy", "view"], 2) == ["view", "buy"]
                    assert top_k_frequent(["b", "a"], 1) == ["a"] and top_k_frequent([], 3) == []
                    print(top_k_frequent(["view", "buy", "view", "cart", "buy", "view"], 2))
                    ''', 'O(n + d log k) for d distinct types; O(d) space.', 'Ties, k larger than the number of types.',
                    follow=[('The events are an unbounded stream across 50 machines.', 'Exact: partition by event type so each machine owns its types, count, then merge the local top-k lists. Approximate: Count-Min sketch or Space-Saving per machine, merged.')]),
            problem('HEP-02', 'Merge sorted partition files', 'Hard', 'K-way merge with a heap',
                    'Merge k individually sorted lists into one sorted list, reading each list sequentially.',
                    '`[[1,4,5],[1,3,4],[2,6]]` gives `[1,1,2,3,4,4,5,6]`.',
                    ['Only the head of each list can be the next smallest.', 'Keep the heads in a min-heap with the list index as a tie-breaker.'],
                    'Heap of (value, list index, position); pop the smallest and push the next element of that list.',
                    '''
                    import heapq

                    def merge_k(lists):
                        heap = [(lst[0], i, 0) for i, lst in enumerate(lists) if lst]
                        heapq.heapify(heap)
                        out = []
                        while heap:
                            v, i, j = heapq.heappop(heap)
                            out.append(v)
                            if j + 1 < len(lists[i]):
                                heapq.heappush(heap, (lists[i][j + 1], i, j + 1))
                        return out

                    assert merge_k([[1, 4, 5], [1, 3, 4], [2, 6]]) == [1, 1, 2, 3, 4, 4, 5, 6]
                    assert merge_k([]) == [] and merge_k([[], [1]]) == [1]
                    print(merge_k([[1, 4, 5], [1, 3, 4], [2, 6]]))
                    ''', 'O(N log k) for N total items; O(k) heap space.', 'Empty lists, a single list.'),
            problem('CAC-01', 'LFU cache for query plans', 'Hard', 'Hash maps + ordered buckets',
                    'Design a cache with capacity c: `get(key)` and `put(key, value)` in O(1). When full, evict the least frequently used key; among ties, the least recently used.',
                    'capacity 2: put a, put b, get a, put c evicts b (a was used twice).',
                    ['You need the minimum frequency quickly.', 'Group keys by frequency, each group ordered by recency.'],
                    'Map key to (value, freq); map freq to an OrderedDict of keys; track `min_freq`. On access move the key to freq + 1; on insert min_freq becomes 1.',
                    '''
                    from collections import OrderedDict, defaultdict

                    class LFUCache:
                        def __init__(self, capacity):
                            self.cap, self.vals, self.freq = capacity, {}, {}
                            self.buckets, self.min_freq = defaultdict(OrderedDict), 0

                        def _touch(self, key):
                            f = self.freq[key]
                            del self.buckets[f][key]
                            if not self.buckets[f]:
                                del self.buckets[f]
                                if self.min_freq == f:
                                    self.min_freq = f + 1
                            self.freq[key] = f + 1
                            self.buckets[f + 1][key] = None

                        def get(self, key):
                            if key not in self.vals:
                                return None
                            self._touch(key)
                            return self.vals[key]

                        def put(self, key, value):
                            if self.cap <= 0:
                                return
                            if key in self.vals:
                                self.vals[key] = value
                                self._touch(key)
                                return
                            if len(self.vals) == self.cap:
                                old, _ = self.buckets[self.min_freq].popitem(last=False)
                                if not self.buckets[self.min_freq]:
                                    del self.buckets[self.min_freq]
                                del self.vals[old], self.freq[old]
                            self.vals[key], self.freq[key], self.min_freq = value, 1, 1
                            self.buckets[1][key] = None

                    c = LFUCache(2)
                    c.put("a", 1); c.put("b", 2); c.get("a"); c.put("c", 3)
                    assert c.get("b") is None and c.get("a") == 1 and c.get("c") == 3
                    c.put("d", 4)                        # a has freq 3, c has 2: evict c
                    assert c.get("c") is None and c.get("d") == 4
                    z = LFUCache(0); z.put("x", 1); assert z.get("x") is None
                    print("kept:", sorted(c.vals))
                    ''', 'O(1) per operation; O(c) space.', 'Capacity 0, updating an existing key, ties at the minimum frequency.')),

        chapter('trees-graphs-dp', 'Problems: Trees, Graphs and Dynamic Programming', 'Advanced',
            problem('GRF-01', 'Can every pipeline run? (course schedule)', 'Medium', 'Topological sort',
                    'Given n jobs labelled 0..n-1 and pairs `(job, prerequisite)`, return a valid run order or `[]` if a cycle makes it impossible.',
                    'n = 4, `[(1,0),(2,0),(3,1),(3,2)]` gives `[0, 1, 2, 3]`.',
                    ['Count incoming edges.', 'Start from jobs with none; removing a job may free others.'],
                    "Kahn's algorithm; if fewer than n jobs are output, there is a cycle.",
                    '''
                    from collections import deque

                    def run_order(n, pairs):
                        children, indeg = [[] for _ in range(n)], [0] * n
                        for job, pre in pairs:
                            children[pre].append(job)
                            indeg[job] += 1
                        q = deque(i for i in range(n) if indeg[i] == 0)
                        order = []
                        while q:
                            u = q.popleft(); order.append(u)
                            for v in children[u]:
                                indeg[v] -= 1
                                if indeg[v] == 0:
                                    q.append(v)
                        return order if len(order) == n else []

                    assert run_order(4, [(1, 0), (2, 0), (3, 1), (3, 2)]) == [0, 1, 2, 3]
                    assert run_order(2, [(0, 1), (1, 0)]) == [] and run_order(0, []) == [] and run_order(3, []) == [0, 1, 2]
                    print(run_order(4, [(1, 0), (2, 0), (3, 1), (3, 2)]))
                    ''', 'O(V + E) time and space.', 'Self-loop, disconnected jobs, no jobs.'),
            problem('GRF-02', 'Fewest renames between two table names (word ladder)', 'Hard', 'BFS on an implicit graph',
                    'Change one letter at a time, each intermediate word must be in the dictionary. Return the number of words in the shortest sequence from `begin` to `end`, or 0.',
                    '`hit` to `cog` with `[hot, dot, dog, lot, log, cog]` gives 5 (hit, hot, dot, dog, cog).',
                    ['Shortest path in an unweighted graph means BFS.', 'Neighbours share a pattern like `h*t`; index the dictionary by patterns.'],
                    'Build a map from wildcard patterns to words, then BFS from `begin`, marking words visited when queued.',
                    '''
                    from collections import defaultdict, deque

                    def ladder(begin, end, words):
                        words = set(words)
                        if end not in words:
                            return 0
                        patterns = defaultdict(list)
                        for w in words | {begin}:
                            for i in range(len(w)):
                                patterns[w[:i] + "*" + w[i + 1:]].append(w)
                        q, seen = deque([(begin, 1)]), {begin}
                        while q:
                            w, d = q.popleft()
                            if w == end:
                                return d
                            for i in range(len(w)):
                                for nxt in patterns[w[:i] + "*" + w[i + 1:]]:
                                    if nxt not in seen:
                                        seen.add(nxt); q.append((nxt, d + 1))
                        return 0

                    assert ladder("hit", "cog", ["hot", "dot", "dog", "lot", "log", "cog"]) == 5
                    assert ladder("hit", "cog", ["hot", "dot", "dog", "lot", "log"]) == 0 and ladder("a", "c", ["a", "b", "c"]) == 2
                    print(ladder("hit", "cog", ["hot", "dot", "dog", "lot", "log", "cog"]))
                    ''', 'O(N·L²) for N words of length L (building patterns); O(N·L) space.', 'End word missing, begin equals end.'),
            problem('GRF-03', 'Time for an alert to reach every node (network delay)', 'Medium', 'Dijkstra',
                    'Given directed weighted edges `(u, v, ms)` among nodes 1..n and a source, return the time until all nodes receive a signal, or -1 if some never do.',
                    'edges `[(2,1,1),(2,3,1),(3,4,1)]`, n = 4, source 2 gives 2.',
                    ['The answer is the largest shortest-path distance.', 'Weights are non-negative.'],
                    'Dijkstra from the source; answer is the maximum distance if every node was reached.',
                    '''
                    import heapq
                    from collections import defaultdict

                    def network_delay(edges, n, src):
                        g = defaultdict(list)
                        for u, v, w in edges:
                            g[u].append((v, w))
                        dist, heap = {}, [(0, src)]
                        while heap:
                            d, u = heapq.heappop(heap)
                            if u in dist:
                                continue
                            dist[u] = d
                            for v, w in g[u]:
                                if v not in dist:
                                    heapq.heappush(heap, (d + w, v))
                        return max(dist.values()) if len(dist) == n else -1

                    assert network_delay([(2, 1, 1), (2, 3, 1), (3, 4, 1)], 4, 2) == 2
                    assert network_delay([(1, 2, 1)], 2, 2) == -1 and network_delay([], 1, 1) == 0
                    print(network_delay([(2, 1, 1), (2, 3, 1), (3, 4, 1)], 4, 2))
                    ''', 'O(E log V) time, O(V + E) space.', 'Unreachable nodes, a single node.'),
            problem('TRE-01', 'Serialise and rebuild a schema tree', 'Hard', 'Tree traversal',
                    'Serialise a binary tree to a string and rebuild exactly the same tree from it.',
                    'The tree 1(2, 3(4, 5)) serialises to `1,2,#,#,3,4,#,#,5,#,#`.',
                    ['Preorder alone is ambiguous; record missing children.', 'Rebuild by reading tokens in the same order.'],
                    'Preorder with `#` for empty children; rebuild with an iterator over tokens. Iterative versions avoid recursion limits on deep trees.',
                    '''
                    class Node:
                        def __init__(self, val, left=None, right=None):
                            self.val, self.left, self.right = val, left, right

                    def serialise(root):
                        out, stack = [], [root]
                        while stack:
                            n = stack.pop()
                            if n is None:
                                out.append("#")
                            else:
                                out.append(str(n.val)); stack.append(n.right); stack.append(n.left)
                        return ",".join(out)

                    def rebuild(data):
                        tokens = iter(data.split(","))
                        def build():
                            t = next(tokens)
                            if t == "#":
                                return None
                            return Node(int(t), build(), build())
                        return build()

                    tree = Node(1, Node(2), Node(3, Node(4), Node(5)))
                    s = serialise(tree)
                    assert s == "1,2,#,#,3,4,#,#,5,#,#" and serialise(rebuild(s)) == s
                    assert serialise(None) == "#" and rebuild("#") is None
                    print(s)
                    ''', 'O(n) time and space.', 'Empty tree, negative values, very deep trees (the rebuild shown is recursive; make it iterative for depth beyond about 1,000).'),
            problem('TRE-02', 'Lowest common manager', 'Medium', 'Tree traversal with parent pointers',
                    'Given an org chart as child-to-manager pairs, return the lowest common manager of two employees (an employee counts as their own ancestor).',
                    'With `{b: a, c: a, d: b, e: b}`, LCM of d and e is b; of d and c is a.',
                    ['Collect all ancestors of one employee.', 'Walk up from the other until you hit that set.'],
                    'Put the ancestor chain of x in a set; walk up from y until a member is found.',
                    '''
                    def lowest_common_manager(manager, x, y):
                        chain = set()
                        while x is not None:
                            chain.add(x); x = manager.get(x)
                        while y is not None:
                            if y in chain:
                                return y
                            y = manager.get(y)
                        return None

                    org = {"b": "a", "c": "a", "d": "b", "e": "b"}
                    assert lowest_common_manager(org, "d", "e") == "b" and lowest_common_manager(org, "d", "c") == "a"
                    assert lowest_common_manager(org, "d", "b") == "b" and lowest_common_manager({"x": None}, "x", "q") is None
                    print(lowest_common_manager(org, "d", "c"))
                    ''', 'O(h) time and space for tree height h.', 'One is the ancestor of the other, different trees.'),
            problem('DP-01', 'Split a log line into dictionary words (word break)', 'Medium', '1-D dynamic programming',
                    'Return whether a string can be split into a sequence of dictionary words (words can repeat).',
                    '`"applepenapple"` with `["apple", "pen"]` gives True.',
                    ['ok[i] = can the first i characters be split?', 'ok[i] is true if some ok[j] is true and s[j:i] is a word.'],
                    'Bottom-up boolean table; limit j to the longest word length to save work.',
                    '''
                    def word_break(s, words):
                        words = set(words)
                        longest = max(map(len, words), default=0)
                        ok = [True] + [False] * len(s)
                        for i in range(1, len(s) + 1):
                            ok[i] = any(ok[j] and s[j:i] in words for j in range(max(0, i - longest), i))
                        return ok[-1]

                    assert word_break("applepenapple", ["apple", "pen"]) and not word_break("catsandog", ["cats", "dog", "sand", "and", "cat"])
                    assert word_break("", ["a"]) and not word_break("a", [])
                    print(word_break("applepenapple", ["apple", "pen"]))
                    ''', 'O(n·L) substring checks for maximum word length L; O(n) space.', 'Empty string, empty dictionary.'),
            problem('DP-02', 'Split jobs into two equal-cost halves (partition)', 'Medium', '0/1 knapsack (subset sum)',
                    'Return whether a list of positive job costs can be split into two groups with equal totals.',
                    '`[1, 5, 11, 5]` gives True (11 and 1+5+5).',
                    ['The target is half the total; an odd total is impossible.', 'Which sums are reachable using each job at most once?'],
                    'Track reachable sums; a Python integer used as a bitset makes it fast: `reach |= reach << cost`.',
                    '''
                    def can_partition(costs):
                        total = sum(costs)
                        if total % 2:
                            return False
                        reach = 1                                  # bit s set means sum s is reachable
                        for c in costs:
                            reach |= reach << c
                        return bool(reach >> (total // 2) & 1)

                    assert can_partition([1, 5, 11, 5]) and not can_partition([1, 2, 3, 5])
                    assert can_partition([]) and not can_partition([7])
                    print(can_partition([1, 5, 11, 5]))
                    ''', 'O(n·S) bit operations for total S; O(S) bits.', 'Empty list (two empty groups), odd total.'),
            problem('DP-03', 'Longest common subsequence of two event paths', 'Medium', '2-D dynamic programming',
                    'Return the length of the longest common subsequence of two sequences.',
                    '`"abcde"` and `"ace"` give 3.',
                    ['state: L[i][j] for prefixes of length i and j.', 'Equal last items extend the diagonal; otherwise take the better of dropping one.'],
                    'Two rolling rows give O(min(m, n)) memory.',
                    '''
                    def lcs(a, b):
                        if len(b) > len(a):
                            a, b = b, a
                        prev = [0] * (len(b) + 1)
                        for x in a:
                            cur = [0]
                            for j, y in enumerate(b, 1):
                                cur.append(prev[j - 1] + 1 if x == y else max(prev[j], cur[j - 1]))
                            prev = cur
                        return prev[-1]

                    assert lcs("abcde", "ace") == 3 and lcs("abc", "def") == 0 and lcs("", "a") == 0
                    assert lcs(["home", "search", "cart", "pay"], ["home", "cart", "pay"]) == 3
                    print(lcs("abcde", "ace"))
                    ''', 'O(m·n) time, O(min(m, n)) space.', 'Empty sequences, identical sequences.')),

        chapter('mock-1', 'Mock Interview 1 (45 minutes): Top Customers by Revenue', 'Advanced',
            p('**Interviewer:** "You have a list of transactions `(customer_id, amount)`. Return the 3 customers with the highest total revenue."'),
            table(('Minute', 'What a strong candidate does'),
                  ('0-5', 'Clarifies: amounts can be refunds (negative)? Ties? Is the data in memory? Answer: yes negatives, break ties by id, 10 million rows in memory.'),
                  ('5-10', 'States the trap: Top-K of **totals**, not of individual transactions. Baseline: total per customer with a dict, sort all customers: O(n + c log c).'),
                  ('10-15', 'Optimises the selection: heap of size 3 gives O(n + c log k). Agrees with the interviewer.'),
                  ('15-33', 'Codes, then dry-runs on a small example including a refund and a tie.'),
                  ('33-45', 'Follow-ups: the data is 2 TB in a lake; the data is a stream.')),
            py('''
                import heapq
                from collections import defaultdict

                def top_customers(transactions, k=3):
                    totals = defaultdict(float)
                    for customer, amount in transactions:
                        totals[customer] += amount
                    return heapq.nsmallest(k, totals.items(), key=lambda kv: (-kv[1], kv[0]))

                tx = [("c1", 50), ("c2", 70), ("c1", 30), ("c3", 80), ("c2", -15), ("c4", 80), ("c5", 5)]
                result = top_customers(tx)
                assert result == [("c1", 80.0), ("c3", 80.0), ("c4", 80.0)]       # ties broken by id
                assert max(a for _, a in tx) == 80 and top_customers([]) == []
                print(result)
            '''),
            followups(('"It is 2 TB in Parquet." What changes?', 'Aggregate in the engine: `GROUP BY customer_id` (a shuffle by customer), then a Top-K. Spark plans `orderBy().limit(k)` as a take-ordered operation that keeps k rows per partition before merging.'),
                      ('"Can each partition send its local top 3 to save shuffle?"', 'Only if data is already partitioned by customer. Otherwise a customer\'s revenue is split across partitions and local top-3 of partial sums can miss the true winner. The Distributed track demonstrates this.'),
                      ('"It is a stream with millions of customers."', 'Keep running totals in a keyed state store; for approximate heavy hitters with bounded memory use Space-Saving or Count-Min with a heap.')),
            refs(('Python docs: heapq.nsmallest', 'https://docs.python.org/3/library/heapq.html#heapq.nsmallest'))),
    ]
