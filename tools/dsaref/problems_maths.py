"""Maths and bit-manipulation problems (6) for the FAANG Coding track. Original statements; every solution runs at
build time and is checked against brute force or an independent reference on many inputs."""
from dsaref.kit import chapter, p, problem


def chapters():
    return [
        chapter('maths-bits-problems', 'Problems: Maths and Bit Manipulation', 'Intermediate',
            p('Maths problems in data engineering are rarely about clever formulas. They are about getting exact answers: schedules that align, '
              'counts that would overflow, money that must add up to the cent, and bitmasks that pack many flags into one integer. '
              'Each solution below is checked against a slow, obviously correct version.'),
            problem('MTH-05', 'When do batch schedules next line up?', 'Easy', 'GCD and LCM',
                    'Several batch jobs start together at minute 0 and then repeat every `intervals[i]` minutes. Return the first minute after 0 at which all of them run together again.',
                    'Jobs every 15, 20 and 6 minutes next run together at minute 60.',
                    ['Two jobs meet at every common multiple of their intervals.', 'lcm(a, b) = a · b / gcd(a, b), and lcm of many values can be folded pairwise.'],
                    'Fold the list with lcm(a, b) = a // gcd(a, b) · b. Dividing before multiplying keeps intermediate values small, which matters in languages with fixed-size integers.',
                    '''
                    import random
                    from functools import reduce
                    from math import gcd

                    def next_alignment(intervals):
                        return reduce(lambda a, b: a // gcd(a, b) * b, intervals, 1)

                    def brute(intervals):
                        t = 1
                        while any(t % i for i in intervals):
                            t += 1
                        return t

                    rng = random.Random(1)
                    for _ in range(300):
                        xs = [rng.randint(1, 12) for _ in range(rng.randint(1, 4))]
                        assert next_alignment(xs) == brute(xs), xs
                    print(next_alignment([15, 20, 6]))
                    ''',
                    'O(k log M) for k intervals with values up to M (each gcd is O(log M)); O(1) extra space.',
                    'A single job (its own interval), an interval of 1, co-prime intervals (the product grows quickly).',
                    'Step through minutes 1, 2, 3, … until every interval divides the minute: O(answer · k).',
                    [('"The jobs start at different offsets."', 'Then you need t ≡ offset (mod interval) for every job: the Chinese remainder theorem, which may have no solution when intervals share factors.'),
                     ('"Is there a built-in?"', '`math.lcm(*intervals)` in Python 3.9+.')]),
            problem('MTH-06', 'Count primes below a shard limit', 'Easy', 'Sieve of Eratosthenes',
                    'Return how many prime numbers are strictly less than n (for example, to pick prime bucket counts for a hash table).',
                    'n = 100 gives 25; n = 2 gives 0.',
                    ['Testing each number separately repeats a lot of work.', 'Every multiple of a prime p, from p² upwards, is composite.'],
                    'Keep a byte array of "maybe prime" flags. For each p up to √n that is still marked, clear p², p² + p, … with one slice assignment. Count the flags left.',
                    '''
                    from math import isqrt

                    def count_primes(n):
                        if n < 3:
                            return 0
                        is_prime = bytearray([1]) * n
                        is_prime[0] = is_prime[1] = 0
                        for p in range(2, isqrt(n - 1) + 1):
                            if is_prime[p]:
                                is_prime[p * p::p] = bytes(len(range(p * p, n, p)))
                        return sum(is_prime)

                    def brute(n):
                        return sum(all(k % d for d in range(2, isqrt(k) + 1)) for k in range(2, n))

                    assert all(count_primes(n) == brute(n) for n in range(400))
                    assert count_primes(1_000_000) == 78_498
                    print(count_primes(100), count_primes(2), count_primes(1_000_000))
                    ''',
                    'O(n log log n) time, O(n) bytes.',
                    'n = 0, 1 and 2 (no primes below), n itself prime (not counted: strictly less), perfect squares near the √n bound.',
                    'Trial division of every k below n by 2..√k: O(n√n).',
                    [('"Primes in a range [lo, hi] where hi is 10¹²."', 'Segmented sieve: sieve primes up to √hi once, then cross off their multiples inside each block of the range.'),
                     ('"Why do hash tables care about primes?"', 'With `h mod m`, a prime m spreads keys whose hashes share a common factor; power-of-two sizes instead rely on mixing the hash bits well.')]),
            problem('MTH-07', 'Count replica placements modulo a prime', 'Medium', 'Modular arithmetic and combinatorics',
                    'Answer many queries "in how many ways can k of n racks be chosen to hold replicas?" modulo 1,000,000,007. Implement modular exponentiation yourself instead of calling the three-argument `pow`.',
                    'choose(5, 2) = 10; choose(1000, 3) = 166,167,000.',
                    ['C(n, k) = n! / (k! (n − k)!). Division is not defined modulo p, but multiplying by an inverse is.', 'For a prime p, a^(p − 2) is the inverse of a (Fermat). Square-and-multiply computes it in O(log p).'],
                    'Precompute factorials up to n_max, then the inverse of the largest factorial with one modular power, and the other inverse factorials backwards (inv[i − 1] = inv[i] · i). Each query is then three multiplications.',
                    '''
                    import math
                    import random

                    MOD = 1_000_000_007

                    def mod_pow(base, exp, mod):
                        result, base = 1 % mod, base % mod
                        while exp:
                            if exp & 1:
                                result = result * base % mod
                            base = base * base % mod
                            exp >>= 1
                        return result

                    class Binomial:
                        def __init__(self, n_max, mod=MOD):
                            self.mod = mod
                            self.fact = [1] * (n_max + 1)
                            for i in range(1, n_max + 1):
                                self.fact[i] = self.fact[i - 1] * i % mod
                            self.inv = [1] * (n_max + 1)
                            self.inv[n_max] = mod_pow(self.fact[n_max], mod - 2, mod)   # Fermat inverse
                            for i in range(n_max, 0, -1):
                                self.inv[i - 1] = self.inv[i] * i % mod
                        def choose(self, n, k):
                            if k < 0 or k > n:
                                return 0
                            return self.fact[n] * self.inv[k] % self.mod * self.inv[n - k] % self.mod

                    rng = random.Random(2)
                    for _ in range(500):
                        b, e, m = rng.randrange(10**9), rng.randrange(10**6), rng.randrange(1, 10**9)
                        assert mod_pow(b, e, m) == pow(b, e, m)
                    c = Binomial(1_000)
                    assert all(c.choose(n, k) == (math.comb(n, k) % MOD if 0 <= k <= n else 0)
                               for n in range(60) for k in range(-1, n + 2))
                    assert c.choose(1_000, 3) == math.comb(1_000, 3) % MOD
                    print(c.choose(5, 2), c.choose(1_000, 3), c.choose(1_000, 500))
                    ''',
                    'O(n_max + log p) set-up, O(1) per query, O(n_max) memory.',
                    'k = 0 or k = n (one way), k > n or k < 0 (zero ways), modulus 1 (everything is 0).',
                    'Compute `math.comb(n, k) % MOD` per query: exact, but the intermediate integers have O(n) digits, so each query costs far more than O(1).',
                    [('"The modulus is not prime."', 'Fermat inverses fail; use the extended Euclidean algorithm when gcd(a, m) = 1, or Pascal\N{RIGHT SINGLE QUOTATION MARK}s triangle for small n, or Lucas plus the Chinese remainder theorem for prime-power factors.'),
                     ('"Why reduce after every multiplication?"', 'In Java or C++ two values below 10⁹ + 7 multiply to below 2⁶³, so reducing each step keeps everything in 64 bits.')]),
            problem('MTH-08', 'Split an invoice into exact cents', 'Medium', 'Integer arithmetic with the largest remainder method',
                    'Split an invoice total, given in whole cents, across cost centres in proportion to positive integer weights. Shares must be whole cents, add up exactly to the total, and each must be within one cent of its exact proportion. Leftover cents go to the largest fractional remainders, ties to the earlier centre.',
                    '10,000 cents across weights [1, 1, 1] gives [3334, 3333, 3333]; rounding each third of 100.00 to cents would give 99.99.',
                    ['Never use floats for money: 0.1 + 0.2 is not 0.3 in binary floating point.', 'Floor each exact share with integer division, then hand out the cents that are left.'],
                    'base_i = total · w_i // W. The leftover total − Σ base_i is less than the number of centres; give one extra cent to the centres with the largest remainders (total · w_i mod W).',
                    '''
                    import random
                    from fractions import Fraction
                    from math import ceil, floor

                    def allocate(total_cents, weights):
                        w_sum = sum(weights)
                        shares = [total_cents * w // w_sum for w in weights]
                        leftover = total_cents - sum(shares)
                        order = sorted(range(len(weights)), key=lambda i: (-(total_cents * weights[i] % w_sum), i))
                        for i in order[:leftover]:
                            shares[i] += 1
                        return shares

                    rng = random.Random(3)
                    for _ in range(2_000):
                        total = rng.randrange(0, 10**7)
                        weights = [rng.randint(1, 50) for _ in range(rng.randint(1, 8))]
                        shares = allocate(total, weights)
                        exact = [Fraction(total * w, sum(weights)) for w in weights]
                        assert sum(shares) == total
                        assert all(floor(e) <= s <= ceil(e) for s, e in zip(shares, exact))
                        got_extra = [e - floor(e) for s, e in zip(shares, exact) if s > floor(e)]
                        no_extra = [e - floor(e) for s, e in zip(shares, exact) if s == floor(e)]
                        assert not got_extra or not no_extra or min(got_extra) >= max(no_extra)
                    print(allocate(10_000, [1, 1, 1]), allocate(999, [5, 3, 2]), round(100.00 / 3, 2) * 3)
                    ''',
                    'O(c log c) for c cost centres (the sort of remainders); O(c) space.',
                    'A total of 0, a single centre (it gets everything), equal remainders (ties), very large totals (Python integers are exact; elsewhere use 64-bit cents).',
                    'Compute each share with floats and round: fast, but shares can sum to one cent more or less than the total.',
                    [('"Allocate a refund (a negative total)."', 'Allocate the absolute value and negate every share, so the rounding rule is the same in both directions.'),
                     ('"Do it in SQL."', 'Compute `FLOOR(total * w / W)` and the remainder per row, then add 1 where `ROW_NUMBER() OVER (ORDER BY remainder DESC, id)` is at most the leftover count. Use DECIMAL or integer cents, never FLOAT.')]),
            problem('MTH-09', 'The two most different feature masks', 'Hard', 'Bitwise trie (greedy from the highest bit)',
                    'Each feature-flag set is stored as a non-negative 31-bit integer mask. Return the largest XOR of any two masks in the list (0 if there are fewer than two).',
                    '`[6, 17, 9, 30, 4]` gives 26: 4 XOR 30 = 0b00100 XOR 0b11110 = 0b11010.',
                    ['A higher bit outweighs all lower bits together, so decide the answer from the top bit down.', 'Store every mask in a binary trie of its bits; for each mask, walk towards the opposite bit whenever that child exists.'],
                    'Insert every mask into a trie keyed by bits from 30 down to 0. For each mask, walk the trie choosing the opposite bit when possible, building the best XOR for that mask; the answer is the maximum.',
                    '''
                    import random

                    def max_xor(masks, bits=31):
                        if len(masks) < 2:
                            return 0
                        root = {}
                        for x in masks:
                            node = root
                            for b in range(bits - 1, -1, -1):
                                node = node.setdefault((x >> b) & 1, {})
                        best = 0
                        for x in masks:
                            node, cur = root, 0
                            for b in range(bits - 1, -1, -1):
                                want = 1 - ((x >> b) & 1)
                                if want in node:
                                    cur |= 1 << b
                                    node = node[want]
                                else:
                                    node = node[1 - want]
                            best = max(best, cur)
                        return best

                    def brute(masks):
                        return max((a ^ b for i, a in enumerate(masks) for b in masks[i + 1:]), default=0)

                    rng = random.Random(4)
                    for _ in range(500):
                        xs = [rng.randrange(1 << rng.choice((3, 8, 31))) for _ in range(rng.randint(0, 30))]
                        assert max_xor(xs) == brute(xs), xs
                    print(max_xor([6, 17, 9, 30, 4]), max_xor([7]), max_xor([5, 5]))
                    ''',
                    'O(n · B) time and space for n masks of B bits.',
                    'Fewer than two masks (0), duplicates (XOR 0), all masks equal, masks that use the top bit.',
                    'XOR every pair: O(n²).',
                    [('"Each query asks for the best XOR with x using only masks ≤ limit."', 'Sort the queries by limit and insert masks into the trie in increasing order while answering them offline.'),
                     ('"Do it without a trie."', 'Build the answer bit by bit: guess the next bit is 1 and check with a set of prefixes whether two prefixes XOR to the guess; O(n · B) as well.')]),
            problem('MTH-10', 'Count booking masks with no back-to-back hours', 'Hard', 'Digit DP on binary representation',
                    'A booking mask sets bit i when hour i is booked, and valid masks never book two adjacent hours (no two adjacent 1 bits). Count the valid masks whose integer value is between 0 and n inclusive.',
                    'n = 5 gives 5 (0, 1, 2, 4 and 5 are valid; 3 = 0b11 is not).',
                    ['x & (x >> 1) is non-zero exactly when x has two adjacent 1 bits, but checking every x up to n is O(n).', 'The number of valid k-bit strings follows the Fibonacci numbers: f(k) = f(k − 1) + f(k − 2).'],
                    'Walk the bits of n from the top. At each 1 bit, count every valid string that puts a 0 there and anything valid below: f(remaining bits). If n itself has two adjacent 1 bits, stop there; otherwise add 1 for n itself.',
                    '''
                    import random

                    def count_valid(n):
                        bits = bin(n)[2:]
                        f = [1, 2]                          # f[k] = valid strings of k bits
                        while len(f) <= len(bits):
                            f.append(f[-1] + f[-2])
                        total, prev = 0, 0
                        for i, bit in enumerate(bits):
                            if bit == "1":
                                total += f[len(bits) - i - 1]   # a 0 here, then any valid suffix
                                if prev:
                                    return total            # n has adjacent 1s: nothing more can match it
                                prev = 1
                            else:
                                prev = 0
                        return total + 1                    # n itself is valid

                    def brute(n):
                        return sum(1 for x in range(n + 1) if x & (x >> 1) == 0)

                    assert all(count_valid(n) == brute(n) for n in range(3_000))
                    rng = random.Random(5)
                    assert all(count_valid(n) == brute(n) for n in (rng.randrange(10**5) for _ in range(20)))
                    print(count_valid(5), count_valid(10**18))
                    ''',
                    'O(log n) time and space.',
                    'n = 0 (one mask: 0), n a power of two, n that itself has adjacent 1 bits, very large n (Python integers are exact).',
                    'Test every x from 0 to n with `x & (x >> 1) == 0`: O(n).',
                    [('"Count masks in a range [lo, hi]."', 'count_valid(hi) − count_valid(lo − 1).'),
                     ('"No three booked hours in a row."', 'Track how many 1 bits end the prefix (0, 1 or 2); the counts follow a tribonacci-style recurrence.')]),
        ),
    ]
