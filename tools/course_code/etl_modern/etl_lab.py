"""Module 12 lab: a cursor-loop job against its set-based, idempotent rewrite."""
import etl as E


def main():
    day1, day2 = E.staging(3000, seed=3), E.staging(1000, seed=4, start_id=3001)
    print('1. Statements sent to the database per batch')
    for job in (E.legacy_cursor, E.modern_set):
        _, counts = E.run(job, [day1, day2])
        print(f'   {job.__name__:<14} day 1 ({len(day1):,} rows): {counts[0]:>5,}   day 2 ({len(day2):,} rows): {counts[1]:>5,}')

    legacy, _ = E.run(E.legacy_cursor, [day1, day2])
    modern, _ = E.run(E.modern_set, [day1, day2])
    a, b = E.balances(legacy), E.balances(modern)
    print(f'\n2. Equivalence after two days: {len(a)} policies each, {len(E.compare(a, b))} differ')

    print('\n3. Day 2 fails after loading and is rerun')
    correct = E.balances(modern)
    for job in (E.legacy_cursor, E.modern_set):
        db, _ = E.run(job, [day1, day2, day2])
        wrong = E.compare(E.balances(db), correct)
        rows = db.execute('SELECT count(*) FROM ledger').fetchone()[0]
        print(f'   {job.__name__:<14} ledger rows {rows:>5,}   policies with a wrong balance: {len(wrong)}')
    p = E.compare(E.balances(E.run(E.legacy_cursor, [day1, day2, day2])[0]), correct)[0]
    before = correct[p][0]
    after = E.balances(E.run(E.legacy_cursor, [day1, day2, day2])[0])[p][0]
    print(f'   example {p}: correct {before:,.2f}, legacy after rerun {after:,.2f}')


if __name__ == '__main__':
    main()
