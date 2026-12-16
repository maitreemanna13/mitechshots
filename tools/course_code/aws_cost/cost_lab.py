"""Module 11 lab: tag compliance, showback, commitment sizing, Spot and budgets. Prices are illustrative."""
from aws_local import clients, mock_aws
import cost as C


def main():
    with mock_aws():
        s3, ddb, kin, budgets = clients('s3', 'dynamodb', 'kinesis', 'budgets')
        C.create(s3, ddb, kin)
        inv = C.inventory(s3, ddb, kin)

        print('1. Tag compliance (required: team, env), read from each service')
        ratio, missing = C.compliance(inv)
        print(f'   {len(inv)} resources, {ratio:.0%} compliant')
        for name, keys in missing.items():
            print(f'   {name:<15} missing {", ".join(keys)}')

        print('\n2. Showback (illustrative monthly USD)')
        direct, total = C.allocate(inv)
        shared = sum(C.SHARED.values())
        all_cost = sum(c for *_, c in C.RESOURCES) + shared
        for team in sorted(total, key=lambda t: (t == 'unallocated', t)):
            print(f'   {team:<12} direct {direct[team]:>6,}  with shared {total[team]:>8,.0f}')
        print(f'   shared costs {shared:,} split by direct spend; unallocated is '
              f'{direct.get("unallocated", 0) / all_cost:.1%} of {all_cost:,}')
        claims_processed = 1_800_000
        print(f'   unit cost: USD {all_cost / claims_processed * 1000:.2f} per 1,000 claims '
              f'({claims_processed:,} claims this month)')

        print('\n3. Commitment sizing (Savings Plan style, assumption: 30% discount)')
        usage = C.hourly_compute()
        od = sum(usage)
        print(f'   on-demand compute for 30 days: USD {od:,.0f}; hourly min {min(usage):.0f}, max {max(usage):.0f}')
        best = C.best_commitment(usage, 0.30)
        for commit in (0, 14, best, 42, 70):
            cost = C.commitment_cost(usage, commit, 0.30)
            mark = '  <- lowest: covers the 40/h baseline' if commit == best else ''
            print(f'   commit USD {commit:>4.0f}/h: total {cost:>8,.0f}  saving {1 - cost / od:>6.1%}{mark}')

        print('\n4. Spot for Spark batch (assumptions: USD 0.40/node-hour, 65% Spot discount)')
        for rework in (0.05, 0.20, 0.60):
            o, s = C.spot(20_000, 0.40, 0.65, rework)
            print(f'   {rework:.0%} work redone after interruptions: on-demand {o:,.0f}, Spot {s:,.0f} '
                  f'({1 - s / o:.0%} saving)')

        print('\n5. Budget with a forecast alert at 80%')
        limit = C.create_budget(budgets, 20000, 80)
        for day, mtd in [(10, 4500), (10, 6100)]:
            f = C.forecast(mtd, day)
            alert = 'ALERT' if f > 0.8 * limit else 'ok'
            print(f'   day {day}: month to date {mtd:,}, forecast {f:,.0f} of {limit:,.0f} -> {alert}')


if __name__ == '__main__':
    main()
