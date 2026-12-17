"""Lab: build the 28-day scorecard and compare alerting schemes."""
import score as S


def main():
    runs = S.simulate()
    rows = S.scorecard(runs)
    print(f'Scorecard after 28 days ({S.HOURS} hourly runs per dataset)')
    print(f'   {"dataset":<19} {"tier":>4} {"SLO":>6} {"SLI":>7} {"budget":>7} {"quality":>7} {"trend":>7}  status  owner')
    for r in rows:
        print(f'   {r["dataset"]:<19} {r["tier"]:>4} {r["target"]:>6.1%} {r["sli"]:>7.2%} {r["budget_left"]:>7.0%} '
              f'{r["quality"]:>7.2%} {r["trend"]:>+7.2%}  {r["status"]:<6}  {r["owner"]}')
    print(f'\n   one company-wide average: {S.overall(rows):.2%} -> looks fine, hides the RED tier-1 dataset')
    worst1 = min((r for r in rows if r['tier'] == 1), key=lambda r: r['sli'])
    print(f'   worst tier-1 instead: {worst1["dataset"]} {worst1["sli"]:.2%} against {worst1["target"]:.0%}')

    print('\n2. Alerting on the same 28 days')
    naive = S.alerts_naive(runs)
    print(f'   alert on every bad run: {len(naive)} alerts '
          f'({sum(n == "marketing_extract" for n, _ in naive)} from marketing_extract, which is within its SLO)')
    burn = S.alerts_burn(runs)
    print(f'   burn-rate alerts (page: 12 h burn >= 14.4; ticket: 7-day burn >= 2): {len(burn)}')
    for name, h, kind in burn:
        print(f'      day {h // 24 + 1:>2} {h % 24:02d}:00  {kind:<6} {name}')
    c = next(r for r in rows if r['dataset'] == 'gold.customer_360')
    print(f'   slow burns show on the scorecard as a falling trend and a shrinking budget: gold.customer_360 '
          f'trend {c["trend"]:+.2%}, budget {c["budget_left"]:.0%} left')
    print('   real problems: gold.daily_totals reconciliation (day 22) and gold.customer_360 degradation (from day 15)')


if __name__ == '__main__':
    main()
