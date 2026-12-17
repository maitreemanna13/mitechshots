"""Module 13 lab: probabilistic customer matching and effective-dated reference data."""
import math

import match as X


def main():
    recs = X.generate()
    people = len({r['pid'] for r in recs})
    print(f'1. {len(recs)} records from core, cards and web for {people} real customers')
    print('   agreement weights (log2 m/u):', ', '.join(f'{f} {math.log2(m / u):+.1f}' for f, (m, u) in X.FIELDS.items()))

    scored = [(i, j, X.weight(recs[i], recs[j])) for i, j in X.pairs(recs)]
    n = len(recs)
    print(f'   blocking on birth year: {len(scored):,} pairs compared instead of {n * (n - 1) // 2:,}')

    print('\n2. Thresholds: auto-merge at or above upper, clerical review between, reject below')
    print('   upper  lower   auto  false merges  review  missed  precision  recall')
    for upper, lower in [(8, 8), (12, 12), (12, 4), (16, 4), (20, 0)]:
        e = X.evaluate(recs, scored, upper, lower)
        print(f'   {upper:5} {lower:6} {e["auto"]:6} {e["false_merges"]:13} {e["review"]:7} {e["missed"]:7} '
              f'{e["precision"]:10.2%} {e["recall"]:7.2%}')
    e = X.evaluate(recs, scored, 16, 4)
    print(f'   true matching pairs: {e["true_pairs"]}')

    print('\n3. Why blocking on birth year misses some matches')
    by_pid = {}
    for k, r in enumerate(recs):
        by_pid.setdefault(r['pid'], []).append(k)
    cross = sum(1 for ks in by_pid.values() for a in ks for b in ks if a < b and recs[a]['dob'][:4] != recs[b]['dob'][:4])
    print(f'   true pairs in different birth-year blocks: {cross} (never compared)')
    both = [(i, j, X.weight(recs[i], recs[j])) for i, j in X.pairs(recs, ('birth year', 'surname and postcode'))]
    e2 = X.evaluate(recs, both, 16, 4)
    print(f'   second pass on surname and postcode: {len(both):,} pairs, missed {e["missed"]} -> {e2["missed"]}, '
          f'recall {e2["recall"]:.2%}, review {e2["review"]}')

    print('\n4. Effective-dated industry codes')
    for code, as_of in [('K64', '2024-12-31'), ('K64', '2025-06-30'), ('K64.1', '2024-12-31'), ('J62', '2025-06-30')]:
        print(f'   {code:<6} as of {as_of}: label {X.label(code, as_of) or "-"!s:<28} current code {X.current_code(code, as_of)}')
    print('   rerunning a 2024 report must use the 2024 codes; mapping old codes forward is a separate, explicit step')


if __name__ == '__main__':
    main()
