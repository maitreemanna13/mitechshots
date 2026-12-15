"""Three levels of reconciliation: the loader's own balance, totals per day, and a fingerprint of the rows,
followed by a key-level drill-down for the days that differ."""
import hashlib


def balanced(read, written, rejected):
    return read == written + rejected


def fingerprint(rows):
    """Order-independent: sum of per-row hashes, so two systems can compute it separately."""
    total = 0
    for key, amount in rows:
        total += int.from_bytes(hashlib.sha256(f'{key}|{amount}'.encode()).digest()[:8], 'big')
    return total % 2 ** 64


def totals(rows):
    return len(rows), sum(a for _, a in rows)


def drill(src, tgt):
    s, found = dict(src), []
    seen = {}
    for k, a in tgt:
        seen[k] = seen.get(k, 0) + 1
    for k in sorted(set(s) | set(seen)):
        if k not in seen:
            found.append(f'{k} missing in target')
        elif k not in s:
            found.append(f'{k} not in source')
        else:
            if seen[k] > 1:
                found.append(f'{k} appears {seen[k]} times')
            ta = next(a for kk, a in tgt if kk == k)
            if ta != s[k]:
                found.append(f'{k} amount {s[k]} at source, {ta} in target')
    return found
