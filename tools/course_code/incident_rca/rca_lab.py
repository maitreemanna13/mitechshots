"""Lab: work a data incident from report to root cause."""
import rca as R


def hm(td):
    h, m = divmod(int(td.total_seconds()) // 60, 60)
    return f'{h} h {m:02d} min'


def main():
    print('Report: "8 December regulatory totals are about 15% too high."')
    print(f'\n1. Severity: impact 1 (regulatory), urgency 1 (resubmission deadline) -> {R.severity(1, 1)}')

    def radius(asset):
        for a in sorted(R.descendants(asset) | {asset}, key=lambda a: (R.ASSETS.get(a, ('?', 9))[1], a)):
            owner, tier = R.ASSETS.get(a, ('?', 9))
            print(f'   tier {tier}  {a:<19} notify {owner}')

    print('\n2. Contain: blast radius from the first asset seen to be wrong (gold.daily_totals)')
    radius('gold.daily_totals')
    print(f'\n3. What changed between last good run ({R.LAST_GOOD:%d %b %H:%M}) and first bad run ({R.FIRST_BAD:%d %b %H:%M})?')
    for t, asset, kind, desc, reason in R.candidates('gold.daily_totals'):
        print(f'   {t:%d %b %H:%M}  {asset:<18} {kind:<7} {desc:<55} {reason}')

    print('\n4. Bisect release r42 by replaying a fixed sample of 7 Dec transactions')
    rows = R.sample()
    expected = R.transform(rows)              # the reconciled total from the pre-release code
    print(f'   expected total (r41): {expected:,.2f} GBP')
    culprit, n, log = R.bisect(rows, expected)
    for c, got, verdict in log:
        print(f'   replay at {c}: {got:,.2f}  {verdict}')
    bad = R.transform(rows, refund_sign=False)
    print(f'   first bad commit: {culprit[0]} "{culprit[1]}" after {n} replays (of {len(R.COMMITS)} commits)')
    print(f'   effect: {bad - expected:+,.2f} GBP ({(bad - expected) / expected:+.1%}): refunds added instead of subtracted')

    print('\n5. Widen: the cause is in silver.txn_fx, so its blast radius is larger')
    radius('silver.txn_fx')
    extra = R.descendants('silver.txn_fx') - R.descendants('gold.daily_totals') - {'gold.daily_totals'}
    print(f'   newly in scope: {sorted(extra)}; not affected: gold.customer_360 (reads silver.cards only)')

    print('\n6. Timeline')
    for t, kind, what in R.TIMELINE:
        print(f'   {t:%d %b %H:%M}  {kind:<8} {what}')
    for k, v in R.durations().items():
        print(f'   {k:<20} {hm(v)}')
    print('   with a reconciliation gate after gold.daily_totals, detection would have been minutes after 02:00 on 8 Dec')


if __name__ == '__main__':
    main()
