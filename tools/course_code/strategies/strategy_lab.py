"""Module 12 lab: the 7 Rs per workload, then three paths for the claims warehouse over 36 months.
All rules and costs are illustrative assumptions."""
import strategy as S


def main():
    print('1. Strategy per workload (first matching rule wins)')
    counts = {}
    for w in S.WORKLOADS:
        r, why = S.choose(w)
        counts[r] = counts.get(r, 0) + 1
        print(f'   {w["name"]:<24} {r:<11} {why}')
    print('   portfolio: ' + ', '.join(f'{k} {v}' for k, v in sorted(counts.items())))

    print(f'\n2. Claims warehouse: three paths over 36 months (USD k; data centre exit after month '
          f'{S.DC_EXIT_MONTH}, penalty {S.DC_PENALTY_PER_MONTH}k a month after that)')
    for path in S.PLANS:
        c = S.cumulative(path)
        print(f'   {path:<22} off-premises after month {S.on_prem_months(path):>2}; '
              f'cumulative at 12: {c[11]:>6,.0f}  24: {c[23]:>6,.0f}  36: {c[35]:>6,.0f}')
    for a, b, h in [('rehost, then refactor', 'refactor directly', 36), ('rehost, then refactor', 'rehost only', 36),
                    ('rehost, then refactor', 'rehost only', 60)]:
        m = S.breakeven(a, b, h)
        print(f'   "{a}" stays cheaper than "{b}" from month {m}' if m
              else f'   "{a}" never cheaper than "{b}" within {h} months')

    print('\n3. What if the data centre exit moved to month 18?')
    for path in S.PLANS:
        print(f'   {path:<22} cumulative at 36: {S.cumulative(path, exit_month=18)[35]:>6,.0f}')


if __name__ == '__main__':
    main()
