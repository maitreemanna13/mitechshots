"""Check an estate against its principles, then run the reference pipeline that makes them easy to follow.

    python principles_lab.py
"""
from datetime import date

from principles import PRINCIPLES, review, template_use, unused_exceptions
from reference import connect, load, rebuild, rows

SCANS = ['{"scan_id": "S1", "parcel_id": "P1", "event": "collected", "at": 10}',
         '{"scan_id": "S2", "parcel_id": "", "event": "sorted", "at": 12}',
         '{"scan_id": "S3", "parcel_id": "P2", "event": "collec']
CLAIMS_1 = ['{"claim_id": "C1", "parcel_id": "P1", "pence": 2500, "updated": 1}', '{"claim_id": "C2", "parcel_id": "P2", "pence": 900, "updated": 1}']
CLAIMS_2 = ['{"claim_id": "C1", "parcel_id": "P1", "pence": 1800, "updated": 2}', '{"claim_id": "C3", "parcel_id": "P3", "updated": 2}']


def main():
    for today in (date(2026, 7, 1), date(2026, 12, 1)):
        print(f'== Review on {today} ==')
        for name, rid, problem, verdict in review(today):
            print(f'{name:20s} {rid}  {problem:36s} {verdict}')
        print()
    print(f'principles: {", ".join(f"{k} {v[0]}" for k, v in PRINCIPLES.items())}')
    print(f'exceptions that can be closed: {unused_exceptions(date(2026, 12, 1)) or "none"}')

    print('\n== Who uses the current reference template? ==')
    for name, state in template_use().items():
        print(f'{name:20s} {state}')

    print('\n== One reference pipeline, two sources ==')
    con = connect()
    for source, batch, lines in (('scans', 'b1', SCANS), ('claims', 'b1', CLAIMS_1), ('claims', 'b2', CLAIMS_2)):
        good, bad = load(con, source, batch, lines)
        print(f'{source:6s} {batch}: {good} loaded, {bad} quarantined')
    print(f"quarantine: {con.execute('SELECT source, batch, line, reason FROM quarantine').fetchall()}")
    print(f"claims: {rows(con, 'claims')}")

    before = rows(con, 'claims')
    load(con, 'claims', 'b1', CLAIMS_1)
    print(f"P2, rerun of an old batch changes nothing: {rows(con, 'claims') == before}")
    print(f"P3, silver rebuilt from raw is the same:    {rebuild(con, 'claims') == before}")


if __name__ == '__main__':
    main()
