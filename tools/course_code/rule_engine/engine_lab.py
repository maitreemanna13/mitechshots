"""Module 14 lab: one data set, two rule formats (GE-style and SodaCL-style), one engine."""
import engine as E


def show(label, checks, rows):
    print(f'{label}: {len(checks)} checks')
    results = [(c, E.run(c, rows)) for c in checks]
    for c, (ok, obs, bad, sample) in results:
        obs_s = f'{obs:,}' if c.kind == 'row_count' else f'{obs:.2%} pass (needs {c.mostly:.1%})'
        print(f'   {"PASS" if ok else c.severity.upper():<5} {c.name:<45} {obs_s:<26} {len(bad):>3} bad '
              + (f'e.g. {", ".join(sample)}' if sample else ''))
    decision, fails, warns = E.gate(results)
    print(f'   gate: {decision} (failing: {len(fails)}, warnings: {len(warns)})')
    return [ok for _, (ok, *_) in results], decision


def main():
    rows = E.generate()
    print(f'Data: {len(rows):,} transactions\n')
    with open('suite.json') as f:
        ge = E.from_ge(f.read())
    with open('checks.yml') as f:
        soda = E.from_soda(f.read())
    a, da = show('1. GE-style suite (suite.json)', ge, rows)
    print()
    b, db = show('2. SodaCL-style checks (checks.yml)', soda, rows)
    print(f'\n3. Same verdicts from both formats: {a == b and da == db}')

    good, held = E.quarantine(rows, ge)
    print(f'\n4. Quarantine instead of stopping: publish {len(good):,} rows, hold {len(held)} for review')
    print(f'   re-run on published rows: {E.gate([(c, E.run(c, good)) for c in ge])[0]}; '
          f'held rows go to stewards and are re-checked when fixed')
    print('   trade-off: the report goes out on time, but it is incomplete until the held rows are resolved')


if __name__ == '__main__':
    main()
