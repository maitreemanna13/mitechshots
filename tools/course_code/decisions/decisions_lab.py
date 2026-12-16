"""Module 11 lab: a BI engine decision with gates, weights, sensitivity, a cost crossover and a decision record.
Scores and prices are illustrative assumptions."""
import matrix as X


def main():
    print('1. Must-have gates')
    passed, rejected = X.gate(X.OPTIONS)
    print(f'   passed: {", ".join(passed)}')
    for name, why in rejected.items():
        print(f'   rejected: {name} (fails: {", ".join(why)})')

    print('\n2. Weighted scores (weights: ' + ', '.join(f'{c} {w:.0%}' for c, w in X.CRITERIA.items()) + ')')
    ranking = X.score(passed)
    for s, name in ranking:
        print(f'   {name:<22} {s:.2f}')
    gap = ranking[0][0] - ranking[1][0]
    verdict = 'too close: decide by measurement' if gap < 0.10 else 'a real but modest lead'
    print(f'   margin between first and second: {gap:.2f} ({verdict})')

    print('\n3. Sensitivity: smallest single weight change that changes the winner')
    flips = {c: X.flip_point(passed, c) for c in X.CRITERIA}
    for c, f in flips.items():
        print(f'   {c:<22} ' + (f'{f[0]:+.2f} -> {f[1]}' if f else 'no change within +/-1.00'))

    print('\n4. Cost crossover (assumptions: USD 5 per TB scanned; 8 RPU at USD 0.375 per RPU-hour)')
    for gb in (0.5, 2, 10):
        for hours in (4, 12):
            q = X.crossover(gb, hours)
            print(f'   {gb:>4} GB a query, warehouse active {hours:>2} h a day: Athena dearer above {q:,.0f} queries a day')
    print(f'   tiny queries: 1 MB scanned is billed as 10 MB -> USD {X.athena_month(1000, 0.001):.2f} a month '
          f'for 1,000 a day')

    print('\n5. Decision record')
    athena, warehouse = X.athena_month(3000, 2), X.serverless_month(10)
    check = (f'Athena about USD {athena:,.0f} a month against Redshift Serverless about USD {warehouse:,.0f} '
             f'(active 10 h a day): similar, so latency and concurrency decide.')
    text = X.record('SQL engine for claims BI', 'About 3,000 dashboard queries a day, 2 GB each, office hours.',
                    passed, rejected, ranking, flips, check)
    for line in text.splitlines():
        print('   ' + line)

    print('\n6. The same method on two more decisions (illustrative scores)')
    for decision, rejected, ranking, verdict in X.run_library():
        print(f'   {decision}')
        for name, why in rejected.items():
            print(f'      rejected: {name} (fails: {", ".join(why)})')
        print('      ' + ', '.join(f'{n} {s:.2f}' for s, n in ranking) + f'  -> {verdict}')


if __name__ == '__main__':
    main()
