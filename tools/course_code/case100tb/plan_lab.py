"""Module 12 lab: the 100 TB migration plan from estate to payback."""
import plan as P


def main():
    total = sum(d[1] for d in P.DOMAINS)
    print(f'1. Estate: {total} TB in {len(P.DOMAINS)} domains')
    for name, tb, strategy, deps, change, _ in P.DOMAINS:
        print(f'   {name:<13} {tb:>3} TB  {strategy:<18} changes {change:>3} GB/day  after: {", ".join(deps) or "-"}')

    print(f'\n2. Moving {total} TB over the network (efficiency {P.LINK_EFFICIENCY:.0%}, '
          f'{P.usable_fraction():.0%} of the week usable)')
    for gbps in (1, 10):
        print(f'   {gbps:>2} Gbps: {P.transfer_days(total, gbps):5.1f} days for everything, '
              f'{P.transfer_days(38, gbps):4.1f} days for claims')

    rows = P.waves(1)
    print('\n3. Waves at 1 Gbps, one team (dependency order; weeks from start)')
    for r in rows:
        print(f'   {r["name"]:<13} weeks {r["start"]:5.1f}-{r["end"]:5.1f}  backfill {r["backfill_days"]:4.1f} d, '
              f'catch-up {r["catch_up_days"]:3.1f} d, parallel run {r["parallel_weeks"]} wk')
    build = sum(d[5] for d in P.DOMAINS)
    bytes_weeks = sum(r['backfill_days'] + r['catch_up_days'] for r in rows) / 7
    print(f'   build {build} weeks, parallel runs {sum(r["parallel_weeks"] for r in rows)} weeks, '
          f'moving data {bytes_weeks:.1f} weeks')

    print(f'\n4. Options, including {P.DECOMMISSION_WEEKS} weeks of decommissioning (USD k)')
    print('   option                      weeks  months  extra cost  payback  break-even from start')
    for label, gbps, lanes in [('1 Gbps, one team', 1, 1), ('10 Gbps, one team', 10, 1), ('1 Gbps, two teams', 1, 2)]:
        weeks = P.total_weeks(P.waves(gbps, lanes))
        months, extra, saving, payback = P.economics(weeks, lanes)
        print(f'   {label:<26} {weeks:6.1f} {months:7.1f} {extra:11,.0f} {payback:8.1f} {months + payback:12.1f} months')
    print(f'   (saving after switch-off: {P.LEGACY_MONTHLY - P.NEW_MONTHLY}k a month)')

    print('\n5. CDC check for claims at month-end (change rate 3x normal)')
    try:
        P.catch_up_days(P.transfer_days(38, 1), 400 * 3)
        print(f'   catch-up {P.catch_up_days(P.transfer_days(38, 1), 1200):.1f} days: apply capacity still sufficient')
    except ValueError as e:
        print(f'   {e}')
    try:
        P.catch_up_days(1, 2400)
    except ValueError as e:
        print(f'   at 2,400 GB/day: {e}')


if __name__ == '__main__':
    main()
