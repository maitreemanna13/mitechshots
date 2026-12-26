"""Easy problems (40) for the FAANG Coding track. Original statements; every solution runs and is tested at build time."""
import textwrap

from dsaref.kit import chapter, p, problem

LIST_NODE = '''
class Node:
    def __init__(self, val, next=None):
        self.val, self.next = val, next

def build(values):
    head = None
    for v in reversed(values):
        head = Node(v, head)
    return head

def to_list(head):
    out = []
    while head:
        out.append(head.val)
        head = head.next
    return out
'''

TREE_NODE = '''
class T:
    def __init__(self, val, left=None, right=None):
        self.val, self.left, self.right = val, left, right
'''

LIST_NODE, TREE_NODE = (textwrap.indent(s, ' ' * 20) for s in (LIST_NODE, TREE_NODE))


def chapters():
    return [
        chapter('easy-arrays-hashing', 'Problems: Easy Arrays and Hashing', 'Beginner',
            p('Easy problems should take 10 to 15 minutes including tests. Use them to practise the habits that matter in harder rounds: state the complexity, name the edge cases, and test before saying "done".'),
            problem('ARR-10', 'First order id seen twice', 'Easy', 'Hash set',
                    'Return the first order id whose second appearance comes earliest in the list, or None if no id repeats.', '`[7, 3, 9, 3, 7]` gives 3: its repeat (position 3) comes before 7\'s (position 4).',
                    ['Walk once and remember what you have seen.'], 'Keep a set; the first id already in the set is the answer.',
                    '''
                    def first_repeat(ids):
                        seen = set()
                        for x in ids:
                            if x in seen:
                                return x
                            seen.add(x)
                        return None

                    assert first_repeat([7, 3, 9, 3, 7]) == 3 and first_repeat([1, 2]) is None and first_repeat([]) is None
                    print(first_repeat([7, 3, 9, 3, 7]))
                    ''', 'O(n) time, O(n) space.', 'No repeats, empty list.', 'Compare every pair: O(n²).'),
            problem('ARR-11', 'Rotate the shard list', 'Easy', 'Reversal in place',
                    'Rotate a list of shard ids to the right by k positions, in place, with O(1) extra space.', '`[1, 2, 3, 4, 5]` rotated by 2 gives `[4, 5, 1, 2, 3]`.',
                    ['k can be larger than the list length.', 'Reversing the whole list and then both parts gives a rotation.'],
                    'Take k modulo n, reverse the whole list, then reverse the first k and the remaining n − k.',
                    '''
                    def rotate(items, k):
                        n = len(items)
                        if n == 0:
                            return items
                        k %= n
                        def rev(i, j):
                            while i < j:
                                items[i], items[j] = items[j], items[i]
                                i, j = i + 1, j - 1
                        rev(0, n - 1)
                        rev(0, k - 1)
                        rev(k, n - 1)
                        return items

                    assert rotate([1, 2, 3, 4, 5], 2) == [4, 5, 1, 2, 3] and rotate([1, 2], 5) == [2, 1] and rotate([], 3) == []
                    print(rotate([1, 2, 3, 4, 5], 2))
                    ''', 'O(n) time, O(1) space.', 'k = 0, k a multiple of n, empty list.', '`items[-k:] + items[:-k]` is clear but uses O(n) extra space.'),
            problem('ARR-12', 'Merge two sorted id lists without duplicates', 'Easy', 'Two pointers',
                    'Two sorted lists of ids may contain repeats. Return one sorted list with each id once.', '`[1, 3, 3, 5]` and `[2, 3, 6]` give `[1, 2, 3, 5, 6]`.',
                    ['Take the smaller head each time.', 'Skip a value equal to the last one written.'], 'Merge with two pointers and only append a value that differs from the last output.',
                    '''
                    def merge_unique(a, b):
                        i = j = 0
                        out = []
                        while i < len(a) or j < len(b):
                            if j == len(b) or (i < len(a) and a[i] <= b[j]):
                                x, i = a[i], i + 1
                            else:
                                x, j = b[j], j + 1
                            if not out or out[-1] != x:
                                out.append(x)
                        return out

                    assert merge_unique([1, 3, 3, 5], [2, 3, 6]) == [1, 2, 3, 5, 6] and merge_unique([], [1, 1]) == [1] and merge_unique([], []) == []
                    print(merge_unique([1, 3, 3, 5], [2, 3, 6]))
                    ''', 'O(n + m) time, O(1) extra space besides the output.', 'One list empty, all values equal.', '`sorted(set(a) | set(b))`: O((n + m) log(n + m)) and ignores that the inputs are sorted.'),
            problem('ARR-13', 'Majority status code', 'Easy', 'Boyer-Moore voting',
                    'Return the HTTP status code that appears in more than half of the responses, or None if no code does.', '`[200, 500, 200, 200, 404]` gives 200.',
                    ['A majority survives if every other value cancels one of its votes.', 'The voting pass finds a candidate; a second pass confirms it.'],
                    'Boyer-Moore: keep a candidate and a counter; matching values add one, others subtract one, and a zero counter takes the next value. Verify with a count.',
                    '''
                    def majority(codes):
                        candidate, count = None, 0
                        for c in codes:
                            if count == 0:
                                candidate = c
                            count += 1 if c == candidate else -1
                        return candidate if codes.count(candidate) > len(codes) // 2 else None

                    assert majority([200, 500, 200, 200, 404]) == 200 and majority([200, 500]) is None and majority([]) is None
                    print(majority([200, 500, 200, 200, 404]))
                    ''', 'O(n) time, O(1) space.', 'Exactly half is not a majority; empty input.', 'Counter of all codes: O(n) time but O(distinct) space.'),
            problem('ARR-14', 'Balance point of a ledger', 'Easy', 'Prefix sums',
                    'Return the first index where the sum of amounts strictly to its left equals the sum strictly to its right, or −1.', '`[1, 7, 3, 6, 5, 6]` gives 3 (1 + 7 + 3 = 5 + 6).',
                    ['Right sum = total − left sum − current value.'], 'One pass keeping the running left sum.',
                    '''
                    def balance_point(amounts):
                        total, left = sum(amounts), 0
                        for i, x in enumerate(amounts):
                            if left == total - left - x:
                                return i
                            left += x
                        return -1

                    assert balance_point([1, 7, 3, 6, 5, 6]) == 3 and balance_point([1, 2, 3]) == -1 and balance_point([2, 1, -1]) == 0
                    print(balance_point([1, 7, 3, 6, 5, 6]))
                    ''', 'O(n) time, O(1) space.', 'Index 0 (empty left side is 0), negative amounts.', 'Sum both sides at every index: O(n²).'),
            problem('ARR-15', 'Sort squared deviations', 'Easy', 'Two pointers from both ends',
                    'Deviations from a target are sorted ascending and may be negative. Return their squares in ascending order in O(n).', '`[-4, -1, 0, 3, 10]` gives `[0, 1, 9, 16, 100]`.',
                    ['The largest square is at one of the two ends.'], 'Fill the output from the back, taking the end with the larger absolute value.',
                    '''
                    def sorted_squares(xs):
                        out, lo, hi = [0] * len(xs), 0, len(xs) - 1
                        for k in range(len(xs) - 1, -1, -1):
                            if abs(xs[lo]) > abs(xs[hi]):
                                out[k], lo = xs[lo] ** 2, lo + 1
                            else:
                                out[k], hi = xs[hi] ** 2, hi - 1
                        return out

                    assert sorted_squares([-4, -1, 0, 3, 10]) == [0, 1, 9, 16, 100] and sorted_squares([]) == [] and sorted_squares([-3, -2]) == [4, 9]
                    print(sorted_squares([-4, -1, 0, 3, 10]))
                    ''', 'O(n) time, O(n) for the output.', 'All negative, all positive, empty.', 'Square then sort: O(n log n).'),
            problem('ARR-16', 'Remove duplicates from a sorted list in place', 'Easy', 'Read and write pointers',
                    'Remove repeated values from a sorted list in place and return the new length.', '`[1, 1, 2, 3, 3, 3]` becomes `[1, 2, 3]`, length 3.',
                    ['A write pointer marks the end of the unique prefix.'], 'Copy a value forward only when it differs from the last kept value; truncate at the end.',
                    '''
                    def dedupe_sorted(xs):
                        w = 0
                        for x in xs:
                            if w == 0 or xs[w - 1] != x:
                                xs[w] = x
                                w += 1
                        del xs[w:]
                        return w

                    xs, ys = [1, 1, 2, 3, 3, 3], []
                    assert dedupe_sorted(xs) == 3 and xs == [1, 2, 3] and dedupe_sorted(ys) == 0
                    print(xs)
                    ''', 'O(n) time, O(1) space.', 'Empty, all the same, no duplicates.', 'Build a new list: O(n) extra space.'),
            problem('ARR-17', 'Longest run of successful jobs', 'Easy', 'Running counter',
                    'Job results are 1 (success) or 0 (failure). Return the length of the longest run of consecutive successes.', '`[1, 1, 0, 1, 1, 1]` gives 3.',
                    ['Reset the current run on a failure.'], 'Track the current run and the best run in one pass.',
                    '''
                    def longest_success(results):
                        best = cur = 0
                        for ok in results:
                            cur = cur + 1 if ok else 0
                            best = max(best, cur)
                        return best

                    assert longest_success([1, 1, 0, 1, 1, 1]) == 3 and longest_success([]) == 0 and longest_success([0, 0]) == 0
                    print(longest_success([1, 1, 0, 1, 1, 1]))
                    ''', 'O(n) time, O(1) space.', 'All failures, all successes, empty.', 'Check every start: O(n²).',
                    follow=[('"You may flip one failure to success."', 'Sliding window allowing at most one zero: the variable-window pattern.')]),
            problem('ARR-18', 'Ids missing from a batch', 'Easy', 'Index marking',
                    'A batch of n records should hold ids 1..n exactly once, but some ids are duplicated and so others are missing. Return the missing ids using O(1) extra space besides the output.', '`[4, 3, 2, 7, 8, 2, 3, 1]` gives `[5, 6]`.',
                    ['Each value points at an index.', 'Mark an index as seen by making its value negative.'],
                    'For each value v, negate the entry at index |v| − 1; indexes still positive at the end were never pointed at.',
                    '''
                    def missing_ids(ids):
                        marks = list(ids)                 # work on a copy so the caller's list is unchanged
                        for x in marks:
                            i = abs(x) - 1
                            if marks[i] > 0:
                                marks[i] = -marks[i]
                        return [i + 1 for i, x in enumerate(marks) if x > 0]

                    assert missing_ids([4, 3, 2, 7, 8, 2, 3, 1]) == [5, 6] and missing_ids([1, 1]) == [2] and missing_ids([1]) == []
                    print(missing_ids([4, 3, 2, 7, 8, 2, 3, 1]))
                    ''', 'O(n) time, O(1) extra (the copy is only to keep the example side-effect free).', 'Nothing missing; every value the same.', 'A set of present ids: O(n) extra space, which is fine in most real code.'),
            problem('HSH-01', 'Same event id within k positions', 'Easy', 'Hash map of last index',
                    'Return whether any event id appears twice with at most k positions between the two occurrences.', '`["a", "b", "c", "a"]` with k = 3 gives True; with k = 2 gives False.',
                    ['Only the most recent position of each id matters.'], 'Remember the last index of each id; check the gap when it reappears.',
                    '''
                    def repeat_within(events, k):
                        last = {}
                        for i, e in enumerate(events):
                            if e in last and i - last[e] <= k:
                                return True
                            last[e] = i
                        return False

                    assert repeat_within(["a", "b", "c", "a"], 3) and not repeat_within(["a", "b", "c", "a"], 2) and not repeat_within([], 1)
                    print(repeat_within(["a", "b", "c", "a"], 3))
                    ''', 'O(n) time, O(distinct) space.', 'k = 0, empty input.', 'Compare each event with the k before it: O(n·k).',
                    follow=[('"Memory must be O(k)."', 'Keep a set of the last k ids as a sliding window, removing the id that falls out.')]),
            problem('HSH-02', 'Users common to two lists, with counts', 'Easy', 'Counter intersection',
                    'Return the multiset intersection of two lists of user ids: each id as many times as it appears in both.', '`[1, 2, 2, 3]` and `[2, 2, 2, 4, 1]` give `[1, 2, 2]`.',
                    ['Count both lists; the minimum count wins.'], '`Counter(a) & Counter(b)` keeps the minimum of each count.',
                    '''
                    from collections import Counter

                    def common(a, b):
                        return sorted((Counter(a) & Counter(b)).elements())

                    assert common([1, 2, 2, 3], [2, 2, 2, 4, 1]) == [1, 2, 2] and common([], [1]) == []
                    print(common([1, 2, 2, 3], [2, 2, 2, 4, 1]))
                    ''', 'O(n + m) time plus sorting the output.', 'One list empty, no overlap.', 'For each item of a, search and remove from b: O(n·m).',
                    follow=[('"Both lists are already sorted."', 'Two pointers, no extra memory.'), ('"One list does not fit in memory."', 'Count the smaller list, then stream the larger one, decrementing counts.')]),
            problem('HSH-03', 'Consistent code renaming', 'Easy', 'Two hash maps',
                    'Two lists of codes have the same length. Return whether one can be turned into the other by a one-to-one renaming of codes.', '`["US", "UK", "US"]` and `["1", "2", "1"]` give True; `["US", "UK"]` and `["1", "1"]` give False.',
                    ['The mapping must be consistent in both directions.'], 'Keep forward and backward maps; any conflict means False.',
                    '''
                    def consistent(a, b):
                        if len(a) != len(b):
                            return False
                        forward, backward = {}, {}
                        for x, y in zip(a, b):
                            if forward.setdefault(x, y) != y or backward.setdefault(y, x) != x:
                                return False
                        return True

                    assert consistent(["US", "UK", "US"], ["1", "2", "1"]) and not consistent(["US", "UK"], ["1", "1"]) and not consistent(["US", "US"], ["1", "2"])
                    print(consistent(["US", "UK", "US"], ["1", "2", "1"]))
                    ''', 'O(n) time, O(distinct) space.', 'Different lengths, empty lists (True).', 'Check every pair of positions: O(n²).'),
            problem('HSH-04', 'Columns present in every daily schema', 'Easy', 'Set intersection',
                    'Given each day\'s list of column names, return the columns present on every day, in the order of the first day\'s schema.', '`[["id", "name", "ts"], ["ts", "id"], ["id", "ts", "x"]]` gives `["id", "ts"]`.',
                    ['Intersect sets, then restore the order.'], 'Intersect the sets of all days; filter the first day\'s list by the result.',
                    '''
                    def common_columns(schemas):
                        if not schemas:
                            return []
                        keep = set(schemas[0])
                        for s in schemas[1:]:
                            keep &= set(s)
                        return [c for c in schemas[0] if c in keep]

                    assert common_columns([["id", "name", "ts"], ["ts", "id"], ["id", "ts", "x"]]) == ["id", "ts"] and common_columns([]) == []
                    print(common_columns([["id", "name", "ts"], ["ts", "id"], ["id", "ts", "x"]]))
                    ''', 'O(total columns) time.', 'No days, a day with no columns, case differences (normalise first).', 'Check each column against every other day\'s list: O(d·c²).'),
            problem('HSH-05', 'Pairs of jobs with the same configuration', 'Easy', 'Counting',
                    'Count the pairs (i, j), i < j, of jobs whose configuration hashes are equal.', '`["a", "b", "a", "a", "b", "c"]` gives 4 (three pairs of a, one of b).',
                    ['A value seen n times forms n·(n − 1)/2 pairs.'], 'Count each value, then sum n·(n − 1)/2.',
                    '''
                    from collections import Counter

                    def same_config_pairs(configs):
                        return sum(n * (n - 1) // 2 for n in Counter(configs).values())

                    assert same_config_pairs(["a", "b", "a", "a", "b", "c"]) == 4 and same_config_pairs([]) == 0
                    print(same_config_pairs(["a", "b", "a", "a", "b", "c"]))
                    ''', 'O(n) time, O(distinct) space.', 'All distinct (0), all equal (n·(n − 1)/2).', 'Check all pairs: O(n²).'),
        ),
        chapter('easy-strings', 'Problems: Easy Strings', 'Beginner',
            problem('STR-01', 'Palindromic id, ignoring punctuation', 'Easy', 'Two pointers',
                    'Return whether an id reads the same forwards and backwards, ignoring case and anything that is not a letter or digit.', '`"A1-b-B1a"` gives True.',
                    ['Skip non-alphanumeric characters from both ends.'], 'Two pointers moving inwards, skipping ignored characters and comparing lower-case letters.',
                    '''
                    def is_palindrome(s):
                        i, j = 0, len(s) - 1
                        while i < j:
                            if not s[i].isalnum():
                                i += 1
                            elif not s[j].isalnum():
                                j -= 1
                            elif s[i].lower() != s[j].lower():
                                return False
                            else:
                                i, j = i + 1, j - 1
                        return True

                    assert is_palindrome("A1-b-B1a") and not is_palindrome("ab-c") and is_palindrome("") and is_palindrome("--")
                    print(is_palindrome("A1-b-B1a"))
                    ''', 'O(n) time, O(1) space.', 'Empty string, only punctuation.', 'Clean into a new string and compare with its reverse: O(n) extra space.'),
            problem('STR-02', 'Reverse the words of a log message', 'Easy', 'Split and join',
                    'Reverse the order of words; collapse repeated spaces and trim the ends.', '`"  disk   full on node7 "` gives `"node7 on full disk"`.',
                    ['`str.split()` with no argument already handles repeated spaces.'], 'Split on whitespace, reverse, join with one space.',
                    '''
                    def reverse_words(message):
                        return " ".join(reversed(message.split()))

                    assert reverse_words("  disk   full on node7 ") == "node7 on full disk" and reverse_words("   ") == ""
                    print(reverse_words("  disk   full on node7 "))
                    ''', 'O(n) time and space.', 'Only spaces, a single word.', 'Manual scanning for word boundaries: same complexity, more code.',
                    follow=[('"Do it in place on a character array."', 'Reverse the whole array, then reverse each word.')]),
            problem('STR-03', 'Longest common path prefix', 'Easy', 'Column-wise comparison',
                    'Return the longest directory path shared by all paths, compared by whole path segments.', '`["/data/sales/2026/01", "/data/sales/2025/12", "/data/salesforce/x"]` gives `"/data"`, not `"/data/sales"`.',
                    ['Comparing characters would match "sales" with "salesforce".'], 'Split into segments and compare position by position across all paths.',
                    '''
                    def common_path(paths):
                        if not paths:
                            return ""
                        parts = [p.strip("/").split("/") for p in paths]
                        prefix = []
                        for segments in zip(*parts):
                            if any(s != segments[0] for s in segments):
                                break
                            prefix.append(segments[0])
                        return "/" + "/".join(prefix)

                    assert common_path(["/data/sales/2026/01", "/data/sales/2025/12", "/data/salesforce/x"]) == "/data"
                    assert common_path(["/data/sales/a", "/data/sales/b"]) == "/data/sales" and common_path(["/a"]) == "/a" and common_path([]) == ""
                    print(common_path(["/data/sales/2026/01", "/data/sales/2025/12", "/data/salesforce/x"]))
                    ''', 'O(total segments) time.', 'One path, no paths, trailing slashes.', '`os.path.commonprefix` compares characters and returns "/data/sales" here, which is wrong; `os.path.commonpath` compares segments.'),
            problem('STR-04', 'First event type that occurs once', 'Easy', 'Counting',
                    'Return the first event type in the list that occurs exactly once, or None.', '`["load", "clean", "load", "report", "clean", "audit"]` gives `"report"`.',
                    ['Count first, then scan in order.'], 'Two passes: count, then return the first item with count 1.',
                    '''
                    from collections import Counter

                    def first_unique(events):
                        counts = Counter(events)
                        return next((e for e in events if counts[e] == 1), None)

                    assert first_unique(["load", "clean", "load", "report", "clean", "audit"]) == "report" and first_unique(["a", "a"]) is None
                    print(first_unique(["load", "clean", "load", "report", "clean", "audit"]))
                    ''', 'O(n) time, O(distinct) space.', 'All repeated, empty.', 'Count each item with `list.count`: O(n²).',
                    follow=[('"Events arrive as a stream; answer at any moment."', 'An ordered dict of items seen once, plus a set of repeated items; the answer is the dict\'s first key.')]),
            problem('STR-05', 'Run-length encode and decode', 'Easy', 'Grouping',
                    'Encode a string of letters as count-then-letter runs, and decode it back. Counts can exceed 9.', '`"aaabcc"` encodes to `"3a1b2c"`.',
                    ['`itertools.groupby` yields runs.', 'When decoding, read digits until a letter.'], 'Encode with groupby; decode by accumulating digit characters into a number.',
                    '''
                    from itertools import groupby

                    def encode(s):
                        return "".join(f"{len(list(g))}{ch}" for ch, g in groupby(s))

                    def decode(s):
                        out, num = [], ""
                        for ch in s:
                            if ch.isdigit():
                                num += ch
                            else:
                                out.append(ch * int(num))
                                num = ""
                        return "".join(out)

                    text = "aaab" + "cc" + "d" * 12
                    assert encode(text) == "3a1b2c12d" and decode(encode(text)) == text and encode("") == ""
                    print(encode(text))
                    ''', 'O(n) time.', 'Empty string; input containing digits cannot be encoded this way (use an escape or a different format).', 'String concatenation in a loop can be O(n²) in some languages; build a list and join.'),
            problem('STR-06', 'Is the funnel inside the session?', 'Easy', 'Two pointers (subsequence)',
                    'Return whether the funnel steps appear in the session in order (not necessarily adjacent).', 'Steps `["view", "cart", "pay"]` in `["view", "search", "cart", "view", "pay"]` gives True.',
                    ['Advance through the session looking for the next step only.'], 'One pointer per list. The iterator form `step in it` consumes the session as it searches.',
                    '''
                    def is_subsequence(steps, session):
                        it = iter(session)
                        return all(step in it for step in steps)

                    assert is_subsequence(["view", "cart", "pay"], ["view", "search", "cart", "view", "pay"])
                    assert not is_subsequence(["cart", "view", "pay"], ["view", "cart", "pay"]) and is_subsequence([], ["x"])
                    print(is_subsequence(["view", "cart", "pay"], ["view", "search", "cart", "view", "pay"]))
                    ''', 'O(n + m) time, O(1) space.', 'Empty funnel (True), repeated steps.', 'Try every combination of positions: exponential.'),
            problem('STR-07', 'Compare two version strings', 'Easy', 'Parse and compare',
                    'Compare dotted version strings numerically: return 1, −1 or 0. Missing parts count as 0 and leading zeros are ignored.', '`"1.10"` versus `"1.9"` gives 1.',
                    ['String comparison says "1.10" < "1.9"; compare numbers.'], 'Split on dots, pad the shorter with zeros, compare integers part by part.',
                    '''
                    from itertools import zip_longest

                    def compare_versions(a, b):
                        for x, y in zip_longest(a.split("."), b.split("."), fillvalue="0"):
                            if int(x) != int(y):
                                return 1 if int(x) > int(y) else -1
                        return 0

                    assert compare_versions("1.10", "1.9") == 1 and compare_versions("2.0.0", "2") == 0 and compare_versions("0.1", "0.01.1") == -1
                    print(compare_versions("1.10", "1.9"))
                    ''', 'O(n) time.', 'Different numbers of parts, leading zeros; pre-release tags like "1.0-rc1" need a richer rule.', 'Compare as floats: wrong for "1.10" vs "1.9" and for three parts.'),
            problem('STR-08', 'Add two large amounts stored as text', 'Easy', 'Digit-by-digit with carry',
                    'Add two non-negative integers given as decimal strings without converting the whole strings to numbers.', '`"999"` + `"1"` gives `"1000"`.',
                    ['Add from the right, carrying 1.'], 'Walk both strings from the end, add digits and the carry, append, and reverse at the end.',
                    '''
                    def add_strings(a, b):
                        i, j, carry, out = len(a) - 1, len(b) - 1, 0, []
                        while i >= 0 or j >= 0 or carry:
                            d = carry + (ord(a[i]) - 48 if i >= 0 else 0) + (ord(b[j]) - 48 if j >= 0 else 0)
                            out.append(chr(48 + d % 10))
                            carry, i, j = d // 10, i - 1, j - 1
                        return "".join(reversed(out)) or "0"

                    assert add_strings("999", "1") == "1000" and add_strings("0", "0") == "0"
                    assert add_strings("123456789012345678901234567890", "1") == "123456789012345678901234567891"
                    print(add_strings("999", "1"))
                    ''', 'O(max(n, m)) time.', 'Different lengths, final carry, empty strings.', 'Python integers are unbounded, so `str(int(a) + int(b))` works; the exercise is for languages with fixed-size integers and for exact decimal handling.'),
            problem('STR-09', 'Can the label be built from the available characters?', 'Easy', 'Counter subtraction',
                    'Return whether a label can be written using each available character at most once.', 'Label `"aab"` from `"baac"` gives True; `"aa"` from `"ab"` gives False.',
                    ['Count what you need and what you have.'], 'Subtract counters; anything left over in the label\'s counts means False.',
                    '''
                    from collections import Counter

                    def can_build(label, available):
                        return not (Counter(label) - Counter(available))

                    assert can_build("aab", "baac") and not can_build("aa", "ab") and can_build("", "")
                    print(can_build("aab", "baac"))
                    ''', 'O(n + m) time.', 'Empty label (True).', 'Remove each character from a list of available characters: O(n·m).'),
            problem('STR-10', 'Spreadsheet column name for a number', 'Easy', 'Base conversion without zero',
                    'Exports to spreadsheets need column letters: 1 is A, 26 is Z, 27 is AA. Convert a number to its column name and back.', '28 gives `"AB"`; 703 gives `"AAA"`.',
                    ['It is base 26, but with digits 1 to 26 instead of 0 to 25.', 'Subtract 1 before each division.'], 'Repeatedly take `divmod(n − 1, 26)`; the reverse is Horner\'s rule.',
                    '''
                    def column_name(n):
                        out = []
                        while n > 0:
                            n, r = divmod(n - 1, 26)
                            out.append(chr(65 + r))
                        return "".join(reversed(out))

                    def column_number(name):
                        n = 0
                        for ch in name:
                            n = n * 26 + ord(ch) - 64
                        return n

                    assert [column_name(i) for i in (1, 26, 27, 28, 52, 703)] == ["A", "Z", "AA", "AB", "AZ", "AAA"]
                    assert all(column_number(column_name(i)) == i for i in range(1, 2000))
                    print(column_name(28), column_number("AAA"))
                    ''', 'O(log n) time.', 'Multiples of 26 (Z, AZ) are where plain base 26 goes wrong.', 'Plain base-26 conversion: produces "A@"-style errors at multiples of 26.'),
        ),
        chapter('easy-structures', 'Problems: Easy Stacks, Queues, Lists, Trees and Search', 'Beginner',
            problem('STK-04', 'Cancel adjacent duplicate toggles', 'Easy', 'Stack',
                    'Two identical adjacent events cancel each other out, and cancellations can cascade. Return what remains.', '`"abbaca"` becomes `"ca"` (bb cancels, then aa).',
                    ['The latest surviving event is the only one a new event can cancel.'], 'Push each event; pop instead when it equals the top.',
                    '''
                    def cancel_pairs(events):
                        stack = []
                        for e in events:
                            if stack and stack[-1] == e:
                                stack.pop()
                            else:
                                stack.append(e)
                        return stack

                    assert cancel_pairs(list("abbaca")) == ["c", "a"] and cancel_pairs([]) == [] and cancel_pairs(list("aa")) == []
                    print("".join(cancel_pairs(list("abbaca"))))
                    ''', 'O(n) time, O(n) space.', 'Everything cancels, nothing cancels.', 'Repeatedly scan and remove pairs: O(n²).'),
            problem('STK-05', 'Evaluate a postfix expression', 'Easy', 'Stack',
                    'Evaluate an expression in reverse Polish notation with +, −, × and integer division that truncates towards zero.', '`["2", "1", "+", "3", "*"]` gives 9.',
                    ['Operands go on a stack; an operator pops two.', 'The second pop is the left operand.'], 'Push numbers; on an operator pop right then left, apply, push the result.',
                    '''
                    def eval_rpn(tokens):
                        ops = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b,
                               "/": lambda a, b: int(a / b)}                       # truncate towards zero
                        stack = []
                        for t in tokens:
                            if t in ops:
                                b, a = stack.pop(), stack.pop()
                                stack.append(ops[t](a, b))
                            else:
                                stack.append(int(t))
                        if len(stack) != 1:
                            raise ValueError("malformed expression")
                        return stack[0]

                    assert eval_rpn(["2", "1", "+", "3", "*"]) == 9 and eval_rpn(["4", "13", "5", "/", "+"]) == 6 and eval_rpn(["7", "-2", "/"]) == -3
                    print(eval_rpn(["2", "1", "+", "3", "*"]))
                    ''', 'O(n) time and space.', 'Negative numbers as tokens ("-2"), division truncation (Python\'s `//` floors instead), malformed input.', 'Convert to infix and evaluate: more work, same result.'),
            problem('QUE-01', 'Requests in the last three seconds', 'Easy', 'Queue (sliding window)',
                    'Requests arrive with increasing timestamps in milliseconds. After each one, return how many arrived in the last 3,000 ms, inclusive.', 'Timestamps 1, 100, 3001, 3002 give 1, 2, 3, 3.',
                    ['Old requests never become relevant again.'], 'Append each timestamp to a deque and pop from the left while it is older than t − 3000.',
                    '''
                    from collections import deque

                    class RecentCounter:
                        def __init__(self, window=3000):
                            self.window, self.q = window, deque()
                        def hit(self, t):
                            self.q.append(t)
                            while self.q[0] < t - self.window:
                                self.q.popleft()
                            return len(self.q)

                    c = RecentCounter()
                    assert [c.hit(t) for t in (1, 100, 3001, 3002)] == [1, 2, 3, 3]
                    print("ok")
                    ''', 'O(1) amortised per request; O(window) memory.', 'Many requests with the same timestamp; boundary inclusive or exclusive.', 'Keep all timestamps and count with a scan: O(n) per request.'),
            problem('QUE-02', 'A queue built from two stacks', 'Easy', 'Two stacks',
                    'Implement a first-in-first-out queue using only two stacks, with amortised O(1) operations.', 'Push 1, 2, 3; pop gives 1; push 4; pops give 2, 3, 4.',
                    ['Reversing a stack once turns it into queue order.'], 'Push onto an inbox; pop from an outbox, refilling it from the inbox only when it is empty.',
                    '''
                    class TwoStackQueue:
                        def __init__(self):
                            self.inbox, self.outbox = [], []
                        def push(self, x):
                            self.inbox.append(x)
                        def pop(self):
                            if not self.outbox:
                                while self.inbox:
                                    self.outbox.append(self.inbox.pop())
                            if not self.outbox:
                                raise IndexError("pop from empty queue")
                            return self.outbox.pop()

                    q = TwoStackQueue()
                    for x in (1, 2, 3):
                        q.push(x)
                    first = q.pop()
                    q.push(4)
                    assert [first, q.pop(), q.pop(), q.pop()] == [1, 2, 3, 4]
                    print("ok")
                    ''', 'Amortised O(1): each element moves from inbox to outbox once.', 'Pop from an empty queue.', 'Move everything back and forth on every operation: O(n) per pop.'),
            problem('LST-01', 'Reverse a chain of pipeline stages', 'Easy', 'Linked list pointer reversal',
                    'Stages are a singly linked list. Reverse it in place and return the new head.', '1 → 2 → 3 becomes 3 → 2 → 1.',
                    ['Keep three references: previous, current, next.'], 'Walk once, pointing each node back to the previous one.',
                    LIST_NODE + '''
                    def reverse(head):
                        prev = None
                        while head:
                            head.next, prev, head = prev, head, head.next
                        return prev

                    assert to_list(reverse(build([1, 2, 3]))) == [3, 2, 1] and reverse(None) is None and to_list(reverse(build([7]))) == [7]
                    print(to_list(reverse(build([1, 2, 3]))))
                    ''', 'O(n) time, O(1) space.', 'Empty list, one node.', 'Copy values to a Python list and rebuild: O(n) extra space.'),
            problem('LST-02', 'Does a redirect chain loop?', 'Easy', 'Fast and slow pointers',
                    'Each table alias points to another alias or to nothing. Return whether following the chain from the head loops forever, using O(1) memory.', '1 → 2 → 3 → 4 → back to 2 gives True.',
                    ['A fast pointer moving two steps meets a slow pointer inside any loop.'], 'Floyd\'s algorithm: advance slow by one and fast by two; meeting means a cycle, reaching the end means none.',
                    LIST_NODE + '''
                    def has_cycle(head):
                        slow = fast = head
                        while fast and fast.next:
                            slow, fast = slow.next, fast.next.next
                            if slow is fast:
                                return True
                        return False

                    looped = build([1, 2, 3, 4])
                    looped.next.next.next.next = looped.next          # 4 points back to 2
                    assert has_cycle(looped) and not has_cycle(build([1, 2, 3])) and not has_cycle(None)
                    print(has_cycle(looped))
                    ''', 'O(n) time, O(1) space.', 'Empty, single node pointing to itself.', 'A set of visited nodes: O(n) space.'),
            problem('LST-03', 'Merge two sorted linked lists', 'Easy', 'Dummy head',
                    'Merge two sorted linked lists into one sorted list by relinking nodes.', '1 → 4 → 9 and 2 → 4 → 10 → 11 give 1 → 2 → 4 → 4 → 9 → 10 → 11.',
                    ['A dummy node avoids special-casing the head.'], 'Keep a tail pointer; attach the smaller head each time; attach the remainder at the end.',
                    LIST_NODE + '''
                    def merge(a, b):
                        dummy = tail = Node(None)
                        while a and b:
                            if a.val <= b.val:
                                tail.next, a = a, a.next
                            else:
                                tail.next, b = b, b.next
                            tail = tail.next
                        tail.next = a or b
                        return dummy.next

                    assert to_list(merge(build([1, 4, 9]), build([2, 4, 10, 11]))) == [1, 2, 4, 4, 9, 10, 11] and merge(None, None) is None
                    print(to_list(merge(build([1, 4, 9]), build([2, 4, 10, 11]))))
                    ''', 'O(n + m) time, O(1) extra space.', 'One or both lists empty.', 'Collect values, sort, rebuild: O((n + m) log(n + m)).'),
            problem('LST-04', 'Middle stage of a chain', 'Easy', 'Fast and slow pointers',
                    'Return the middle node of a linked list in one pass; for an even length, return the second of the two middle nodes.', '1 → 2 → 3 → 4 → 5 gives 3; 1 → 2 → 3 → 4 gives 3.',
                    ['When the fast pointer reaches the end, the slow one is halfway.'], 'Advance slow by one and fast by two until fast runs out.',
                    LIST_NODE + '''
                    def middle(head):
                        slow = fast = head
                        while fast and fast.next:
                            slow, fast = slow.next, fast.next.next
                        return slow

                    assert middle(build([1, 2, 3, 4, 5])).val == 3 and middle(build([1, 2, 3, 4])).val == 3 and middle(None) is None
                    print(middle(build([1, 2, 3, 4, 5])).val)
                    ''', 'O(n) time, O(1) space.', 'Empty list, even length.', 'Count the length, then walk half: two passes.'),
            problem('TRE-06', 'Nesting depth of a JSON schema', 'Easy', 'Recursion on nested data',
                    'Return how many object levels a nested schema has. Lists do not add a level; their elements do.', '`{"id": "int", "user": {"name": "str", "address": {"city": "str"}}}` gives 3.',
                    ['Depth of an object is 1 plus the deepest of its values.'], 'Recurse: dicts add one, lists take the max of their elements, scalars are 0.',
                    '''
                    def depth(schema):
                        if isinstance(schema, dict):
                            return 1 + max((depth(v) for v in schema.values()), default=0)
                        if isinstance(schema, list):
                            return max((depth(v) for v in schema), default=0)
                        return 0

                    schema = {"id": "int", "user": {"name": "str", "address": {"city": "str"}}, "tags": [{"k": "str"}]}
                    assert depth(schema) == 3 and depth({}) == 1 and depth("int") == 0 and depth([[{"a": {}}]]) == 2
                    print(depth(schema))
                    ''', 'O(size of the schema).', 'Empty objects, lists of lists; very deep documents can exceed Python\'s recursion limit, so use an explicit stack.', 'Serialise and count braces: breaks on braces inside strings.'),
            problem('TRE-07', 'Are two query plans identical?', 'Easy', 'Simultaneous recursion',
                    'Query plans are binary trees of operators. Return whether two plans have the same shape and the same operator at every node.', '`join(scan a, filter(scan b))` against itself gives True; swapping the children gives False.',
                    ['Compare roots, then left with left and right with right.'], 'Recursive comparison; two missing nodes are equal, one missing node is not.',
                    TREE_NODE + '''
                    def same(a, b):
                        if a is None or b is None:
                            return a is b
                        return a.val == b.val and same(a.left, b.left) and same(a.right, b.right)

                    plan = lambda: T("join", T("scan a"), T("filter", T("scan b")))
                    swapped = T("join", T("filter", T("scan b")), T("scan a"))
                    assert same(plan(), plan()) and not same(plan(), swapped) and same(None, None)
                    print(same(plan(), plan()))
                    ''', 'O(n) time, O(height) stack.', 'Both empty, one empty.', 'Serialise both (with markers for missing children) and compare strings: same complexity, more memory.'),
            problem('TRE-08', 'Is a tree its own mirror image?', 'Easy', 'Paired recursion',
                    'Return whether a binary tree is symmetric around its centre.', '`1 (2 (3, 4), 2 (4, 3))` gives True.',
                    ['Compare the left subtree with the mirror of the right one.'], 'Recursively check outer pairs (left.left, right.right) and inner pairs (left.right, right.left).',
                    TREE_NODE + '''
                    def symmetric(root):
                        def mirror(a, b):
                            if a is None or b is None:
                                return a is b
                            return a.val == b.val and mirror(a.left, b.right) and mirror(a.right, b.left)
                        return root is None or mirror(root.left, root.right)

                    yes = T(1, T(2, T(3), T(4)), T(2, T(4), T(3)))
                    no = T(1, T(2, None, T(3)), T(2, None, T(3)))
                    assert symmetric(yes) and not symmetric(no) and symmetric(None)
                    print(symmetric(yes))
                    ''', 'O(n) time, O(height) stack.', 'Empty tree, single node, equal values in the wrong shape.', 'Build a mirrored copy and compare: O(n) extra space.'),
            problem('TRE-09', 'A root-to-leaf route with an exact cost', 'Easy', 'DFS with a running remainder',
                    'Each tree node has a cost. Return whether some root-to-leaf path sums exactly to the target.', 'Tree 5 → (4 → 11 → (7, 2)), (8 → (13, 4 → 1)) with target 22 gives True (5 + 4 + 11 + 2).',
                    ['Subtract the node\'s cost as you go down.', 'Only leaves can end a path.'], 'Recurse with the remaining target; at a leaf check it equals the leaf\'s value.',
                    TREE_NODE + '''
                    def has_path_cost(node, target):
                        if node is None:
                            return False
                        if node.left is None and node.right is None:
                            return node.val == target
                        rest = target - node.val
                        return has_path_cost(node.left, rest) or has_path_cost(node.right, rest)

                    tree = T(5, T(4, T(11, T(7), T(2))), T(8, T(13), T(4, None, T(1))))
                    assert has_path_cost(tree, 22) and has_path_cost(tree, 26) and not has_path_cost(tree, 100) and not has_path_cost(None, 0)
                    print(has_path_cost(tree, 22))
                    ''', 'O(n) time, O(height) stack.', 'Empty tree (False, even for target 0), negative costs (no pruning possible).', 'List every path then sum: O(n·height).'),
            problem('SRT-05', 'Where does a new partition boundary go?', 'Easy', 'Binary search (lower bound)',
                    'Given sorted partition boundaries, return the index of a value if present, otherwise the index where it would be inserted to keep the list sorted.', '`[10, 20, 30]` with 25 gives 2.',
                    ['Find the first position whose value is not less than the target.'], 'Binary search on a half-open range `[lo, hi)`; this is `bisect_left`.',
                    '''
                    import bisect

                    def insert_position(xs, target):
                        lo, hi = 0, len(xs)
                        while lo < hi:
                            mid = (lo + hi) // 2
                            if xs[mid] < target:
                                lo = mid + 1
                            else:
                                hi = mid
                        return lo

                    bounds = list(range(0, 50, 5))
                    assert insert_position([10, 20, 30], 20) == 1 and insert_position([10, 20, 30], 25) == 2 and insert_position([], 5) == 0
                    assert all(insert_position(bounds, t) == bisect.bisect_left(bounds, t) for t in range(-3, 55))
                    print(insert_position([10, 20, 30], 25))
                    ''', 'O(log n) time.', 'Empty list, target smaller or larger than everything, duplicates (returns the first).', 'Linear scan: O(n).'),
            problem('SRT-06', 'Largest square grid for n machines', 'Easy', 'Binary search on the answer',
                    'Return the side of the largest square grid that n machines can fill: the integer square root of n, without floating point.', '17 gives 4.',
                    ['The answer is the largest k with k·k ≤ n.', 'That condition is monotonic in k.'], 'Binary search for the last k that satisfies k·k ≤ n, rounding the midpoint up.',
                    '''
                    import math

                    def isqrt(n):
                        lo, hi = 0, n
                        while lo < hi:
                            mid = (lo + hi + 1) // 2                 # round up so the loop always shrinks
                            if mid * mid <= n:
                                lo = mid
                            else:
                                hi = mid - 1
                        return lo

                    assert all(isqrt(n) == math.isqrt(n) for n in range(5_000)) and isqrt(10**18) == 10**9
                    print(isqrt(17))
                    ''', 'O(log n) time.', '0 and 1; large n where `int(n ** 0.5)` can be off by one due to floating point.', 'Try k = 0, 1, 2, …: O(√n).'),
            problem('MTH-03', 'The unmatched transaction id', 'Easy', 'XOR',
                    'Every debit id appears exactly twice (debit and matching credit) except one. Find it in O(n) time and O(1) space.', '`[4, 1, 2, 1, 2]` gives 4.',
                    ['x ^ x = 0 and x ^ 0 = x.'], 'XOR all ids; pairs cancel and the unmatched id remains.',
                    '''
                    from functools import reduce
                    from operator import xor

                    def unmatched(ids):
                        return reduce(xor, ids, 0)

                    assert unmatched([4, 1, 2, 1, 2]) == 4 and unmatched([7]) == 7
                    print(unmatched([4, 1, 2, 1, 2]))
                    ''', 'O(n) time, O(1) space.', 'Only works when every other id appears an even number of times.', 'A Counter: O(n) space.'),
            problem('MTH-04', 'Is the partition count a power of two?', 'Easy', 'Bit trick',
                    'Return whether n is a power of two.', '64 gives True; 0 and 96 give False.',
                    ['A power of two has exactly one bit set.'], '`n & (n − 1)` clears the lowest set bit; it is zero only for powers of two (and zero itself, which must be excluded).',
                    '''
                    def is_power_of_two(n):
                        return n > 0 and n & (n - 1) == 0

                    assert [n for n in range(-2, 70) if is_power_of_two(n)] == [1, 2, 4, 8, 16, 32, 64]
                    print(is_power_of_two(64), is_power_of_two(96))
                    ''', 'O(1).', 'Zero and negative numbers.', 'Divide by 2 while even: O(log n).'),
        ),
    ]
