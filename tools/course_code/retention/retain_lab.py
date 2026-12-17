"""Module 13 lab: retention sweep, erasure across copies, and privacy by design."""
import retain as R


def main():
    rows = R.generate()
    print(f'1. Retention schedule applied to {len(rows):,} records on {R.TODAY}')
    for cls, (trigger, days) in R.SCHEDULE.items():
        n = sum(1 for r in rows if r['class'] == cls)
        print(f'   {cls:<18} keep {days:>5} days after {trigger:<18} records {n:>5}')
    s = R.sweep(rows)
    od = sorted(s['overdue_days'])
    print(f'   keep {s["keep"]:,}, delete now {s["delete"]:,}, on legal hold {s["held"]}')
    print(f'   overdue: median {od[len(od) // 2]} days, worst {od[-1]} days (no sweep has ever run)')
    by = {}
    for r in rows:
        d = R.due(r)
        if d and d <= R.TODAY and r['customer'] not in R.LEGAL_HOLDS:
            by[r['class']] = by.get(r['class'], 0) + 1
    print('   to delete by class: ' + ', '.join(f'{k} {v}' for k, v in sorted(by.items(), key=lambda kv: -kv[1])))

    print(f'\n2. Erasure request, design A: identifiers copied everywhere (limit {R.RESPONSE_LIMIT} days)')
    days, worst, detail = R.erasure(R.COPIES_A)
    for name, d in detail:
        print(f'   {name:<24} gone after {d:>3} days')
    print(f'   complete after {days} days (slowest: {worst}): {"within" if days <= R.RESPONSE_LIMIT else "OVER"} the limit')

    print('\n3. Design B: tokenise identifiers at ingestion; only the token vault holds them')
    days_b, worst_b, detail_b = R.erasure(R.COPIES_B)
    print(f'   copies holding direct identifiers: {len(detail)} in A, {len(detail_b)} in B')
    print(f'   complete after {days_b} day(s) (delete the vault entry; every other copy holds only an unlinkable token)')
    print('   whether that counts as erasure for tokens left in other copies is for your privacy team to confirm')


if __name__ == '__main__':
    main()
