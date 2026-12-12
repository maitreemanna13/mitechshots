"""Ask an enterprise architecture model the questions it exists to answer.

    python landscape_lab.py
"""
from landscape import affected, build, checks, customer_overlap


def main():
    con = build()
    print('== 1. Oracle 11 loses vendor support. Who is affected? ==')
    for layer, names in affected(con, 'Oracle 11').items():
        print(f'{layer:12s} {", ".join(names)}')
    print('\n== 2. And if the file share goes? ==')
    for layer, names in affected(con, 'file share').items():
        print(f'{layer:12s} {", ".join(names)}')

    several, homeless, unused = checks(con)
    print('\n== 3. Data held by more than one application ==')
    for item, apps in several:
        print(f'{item:9s} {apps}')
    print(f'data that no application holds: {", ".join(homeless)}')
    print(f'items nothing depends on: {", ".join(unused) or "none"}')

    print('\n== 4. What "customer in three applications" means in rows ==')
    records, people, no_key, conflicts = customer_overlap(con)
    print(f'{records} records, {people} distinct KYC references, {no_key} record without one')
    for kyc_ref, apps, emails in conflicts:
        print(f'{kyc_ref}: in {apps} applications, e-mails {emails}')


if __name__ == '__main__':
    main()
