"""Column encodings in miniature, with sizes in bytes. Real formats differ in detail (Parquet uses a hybrid of
RLE and bit-packing, delta encodings with blocks, and so on) but the ideas are the same."""
import math
import zlib


def plain_size(values):
    return sum(len(str(v).encode()) + 1 for v in values)


def dictionary(values):
    """Store each distinct value once, then a small integer code per row."""
    dic = {v: i for i, v in enumerate(dict.fromkeys(values))}
    codes = [dic[v] for v in values]
    bits = max(1, math.ceil(math.log2(len(dic)))) if len(dic) > 1 else 1
    size = plain_size(dic) + math.ceil(len(codes) * bits / 8)
    return codes, dic, bits, size


def rle(values):
    """Runs of equal values as (value, count) pairs."""
    runs = []
    for v in values:
        if runs and runs[-1][0] == v:
            runs[-1][1] += 1
        else:
            runs.append([v, 1])
    return [tuple(r) for r in runs]


def rle_size(runs):
    return sum(len(str(v).encode()) + 1 + 4 for v, _ in runs)     # value plus a 4-byte count


def delta(values):
    """First value, then differences between neighbours; sorted ids and timestamps give small differences."""
    return [values[0]] + [b - a for a, b in zip(values, values[1:])]


def bitpacked_size(ints):
    """Pack non-negative integers using just enough bits for the largest one."""
    bits = max(1, max(ints).bit_length())
    return math.ceil(len(ints) * bits / 8), bits


def zlib_size(values):
    return len(zlib.compress('\n'.join(map(str, values)).encode(), 6))
