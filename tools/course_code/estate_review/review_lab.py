"""Review an estate as a data architect would: compare, explain, trace, decide.

    python review_lab.py
"""
from estate import AGREED_SQL, TEAM_SQL, build, disagreements, downstream, flags, rate, who_decides


def main():
    con = build()
    results = {team: flags(con, sql) for team, sql in TEAM_SQL.items()}

    print('== 1. One metric name, three answers ==')
    for team, f in results.items():
        good, n, pct = rate(f)
        print(f'{team:17s} {good:2d} of {n:2d} parcels = {pct}%')

    print('\n== 2. Which parcels explain the difference? ==')
    for parcel, views in disagreements(results).items():
        print(f'{parcel}  ' + '  '.join(f'{t}: {v:8s}' for t, v in views.items()).rstrip())

    print('\n== 3. What depends on each version? ==')
    for node in ('ops.on_time', 'cs.on_time', 'fin.on_time', 'raw.scans'):
        print(f'{node:12s} -> {", ".join(downstream(node))}')

    print('\n== 4. Who should decide? ==')
    for what, args in {
        'rename a column in the depot dashboard': (1, 1),
        'one definition of on-time delivery': (3, 6),
        'store scan times in UTC everywhere': (5, 20),
        'copy customer addresses outside the governed store': (1, 2, True),
    }.items():
        print(f'{what:51s} {who_decides(*args)}')

    print('\n== 5. The agreed definition ==')
    good, n, pct = rate(flags(con, AGREED_SQL))
    print(f'every booked parcel, depot-local day, completed delivery, latest promise: {good} of {n} = {pct}%')


if __name__ == '__main__':
    main()
