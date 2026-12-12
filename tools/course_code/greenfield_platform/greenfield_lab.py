"""Five nights of Larkfield's first release, then the approval pack.

    python greenfield_lab.py
"""
from approval import COSTS, decide, evidence
from platform_model import DAYS, Killed, Platform


def main():
    p = Platform()
    for day, files in DAYS.items():
        note = ''
        try:
            p.run(day, files, die_before='gold' if day == 3 else None)
        except Killed:
            p.run(day, files)
            note = '   (killed before gold, then run again)'
        gold = ', '.join(f'day {d}: {ok}/{n}' for d, n, ok in p.all('SELECT * FROM gold_on_time ORDER BY 1'))
        print(f'night {day}  on time by promised day  {gold}{note}')

    print(f"\nquarantine: {p.all('SELECT source, batch, reason FROM quarantine')}")
    print(f"claim C1 after a correction: {p.all('SELECT pence FROM silver_claims')[0][0]} pence")
    print(f"run log entries that are not ok: {p.all('SELECT * FROM run_log WHERE status <> ?', 'ok')}")

    print(f'\n== Approval pack (monthly cost {sum(COSTS.values()):.1f} thousand pounds) ==')
    checks = evidence(p)
    for i, kind, text, ok in checks:
        print(f"{i} {kind:6s} {text:48s} {'evidence found' if ok else 'NOT SHOWN'}")
    result, why = decide(checks)
    print(f'result: {result}; open: {why}')

    print('\n== A night with mostly bad input ==')
    before = p.all('SELECT * FROM gold_on_time')
    published = p.run(6, {'scans': ['x', 'y', '{"scan_id": "S9", "parcel_id": "P5", "event": "sorted", "at_day": 6}']})
    print(f"published: {published}; {p.all('SELECT status FROM run_log')[-1][0]}; gold unchanged: {p.all('SELECT * FROM gold_on_time') == before}")


if __name__ == '__main__':
    main()
