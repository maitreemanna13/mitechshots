"""Module 14 lab: profile a day of transactions, score quality dimensions and suggest rules."""
import dqprofile as P


def main():
    rows, ledger = P.generate()
    print(f'1. Profiling {len(rows):,} transactions for {P.DAY.date()}')
    prof = P.profile(rows)
    for col, p in prof.items():
        extra = ''
        if 'values' in p:
            extra = 'values ' + ', '.join(f'{v!r} {c}' for v, c in p['values'])
        elif 'patterns' in p:
            extra = 'patterns ' + ', '.join(f'{v} {c}' for v, c in p['patterns'])
        elif 'outliers' in p:
            extra = f'min {p["min"]:,.2f} median {p["median"]:,.2f} max {p["max"]:,.2f} outliers {p["outliers"]}'
        elif 'min' in p:
            extra = f'{p["min"]:%Y-%m-%d %H:%M} to {p["max"]:%Y-%m-%d %H:%M}' if hasattr(p['min'], 'hour') else f'{p["min"]} to {p["max"]}'
        print(f'   {col:<11} nulls {p["nulls"]:>4}  distinct {p["distinct"]:>6}  {extra}')

    dims, (raw, dedup, true) = P.dimensions(rows, ledger)
    print('\n2. Dimension scores')
    for d, v in dims.items():
        print(f'   {d:<13} {v:7.2%}')
    print(f'   totals: loaded {raw:,.2f}, after removing duplicates {dedup:,.2f}, system of record {true:,.2f}')
    print(f'   duplicates add {raw - dedup:,.2f}; inaccurate amounts add {dedup - true:,.2f} '
          f'({(dedup - true) / true:+.1%}) from {round((1 - dims["accuracy"]) * len(ledger))} rows')

    print('\n3. Suggested rules (a person confirms each one before it is enforced)')
    for r in P.suggest(prof):
        print(f'   - {r}')


if __name__ == '__main__':
    main()
