"""Module 13 case study lab: from three numbers to one, with a reconciliation bridge and a roadmap."""
import truth as T


def main():
    acc = T.generate()
    people = len({a[2] for a in acc})
    multi = sum(1 for p in {a[2] for a in acc} if len({a[0] for a in acc if a[2] == p}) > 1)
    print(f'1. {len(acc):,} accounts for {people:,} people; {multi} people are customers of more than one unit')

    reported, fresh, agreed, steps, final = T.bridge(acc)
    print('\n2. What each unit reports today')
    for u in T.UNITS:
        lag = f', data {T.SNAPSHOT_LAG[u]} days old' if T.SNAPSHOT_LAG[u] else ''
        print(f'   {u:<10} {reported[u]:>5}  ({T.DEFINITIONS[u][0]}{lag})')

    print(f'\n3. Bridge to the agreed number ({T.AGREED[0]}, each person once)')
    running = 0
    for label, v in steps:
        running += v
        delta = f'{v:>7,}' if label.startswith('board') else f'{v:>+7,}'
        print(f'   {label:<56} {delta}   {running:>6,}')
    print(f'   agreed number: {final:,} ({final - steps[0][1]:+,} against the board pack, '
          f'{(final - steps[0][1]) / steps[0][1]:+.1%})')
    assert running == final

    print('\n4. Roadmap in dependency order (one quarter per item)')
    q = T.schedule()
    for name, deps, measure in sorted(T.ROADMAP, key=lambda r: q[r[0]]):
        print(f'   Q{q[name]}  {name:<52} measure: {measure}')
    print(f'   one number in the board pack by Q{max(q.values())}')


if __name__ == '__main__':
    main()
