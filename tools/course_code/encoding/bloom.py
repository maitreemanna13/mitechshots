"""A Bloom filter: a bit array and k hash functions. 'No' is always right; 'maybe' can be wrong."""
import hashlib
import math


class Bloom:
    def __init__(self, m_bits, k):
        self.m, self.k, self.bits = m_bits, k, bytearray((m_bits + 7) // 8)

    def _positions(self, key):
        d = hashlib.sha256(key.encode()).digest()
        h1, h2 = int.from_bytes(d[:8], 'big'), int.from_bytes(d[8:16], 'big')
        return [(h1 + i * h2) % self.m for i in range(self.k)]      # double hashing

    def add(self, key):
        for p in self._positions(key):
            self.bits[p // 8] |= 1 << (p % 8)

    def might_contain(self, key):
        return all(self.bits[p // 8] >> (p % 8) & 1 for p in self._positions(key))


def expected_fp(m, n, k):
    return (1 - math.exp(-k * n / m)) ** k


def best_k(m, n):
    return max(1, round(m / n * math.log(2)))
