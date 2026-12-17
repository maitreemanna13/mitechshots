"""Module 13 lab: RBAC role explosion, ABAC policies compiled to SQL, and verification."""
import policy as P


def main():
    roles = P.rbac_roles()
    print(f'1. RBAC: {len(P.REGIONS)} regions x {len(P.LINES)} lines x {len(P.CLEARANCE)} clearances = {len(roles)} roles '
          f'(e.g. {roles[0]}, {roles[-1]})')
    print(f'   adding one region adds {len(P.LINES) * len(P.CLEARANCE)} roles; tom alone needs '
          f'{len(P.USERS["tom"]["regions"]) * len(P.USERS["tom"]["lines"])} role grants')
    print('   ABAC: 3 policies over user attributes and column tags, whatever the number of regions')

    db = P.connect()
    print('\n2. Generated SQL for each user (row filter in WHERE, masks in SELECT)')
    for u in P.USERS:
        print(f'   {u:<9} {P.view_sql(u)}')

    print('\n3. What each user sees')
    for u in P.USERS:
        rows = db.execute(f'SELECT account_id, region, balance, customer_name, email FROM v_{u}').fetchall()
        print(f'   {u:<9} rows {len(rows)}: ' + '; '.join(f'{r[0]} {r[1]} {r[2]} {r[3]} {r[4]}' for r in rows[:2])
              + (' ...' if len(rows) > 2 else ''))

    bad = P.check(db)
    print(f'\n4. Verification against {len(P.EXPECTED)} expected decisions: {len(bad)} mismatches')
    for (u, acc, col), exp, got in bad:
        print(f'   {u} account {acc} {col}: expected {"visible" if exp else "hidden"}, got {"visible" if got else "hidden"}')

    print('\n5. Access review: who can read PII in clear?')
    for col in ('email', 'customer_name'):
        print(f'   {col:<14} ' + ', '.join(f'{u} ({n} rows)' for u, n in P.who_sees(db, col).items()))
    print('   lena reads every row but no PII: her clearance is confidential and her purpose is risk')

    P.USERS['tom']['purpose'] = 'servicing'
    P.USERS['tom']['clearance'] = 'pii'
    db = P.connect()
    print('\n6. tom moves to servicing with pii clearance: one attribute change, no new roles')
    print(f'   email readers now: {", ".join(P.who_sees(db, "email"))}; changes flagged by the expected matrix: {len(P.check(db))}')
    for (u, acc, col), exp, got in P.check(db):
        print(f'   {u} account {acc} {col}: now {"visible" if got else "hidden"}; the access review must approve or revert')


if __name__ == '__main__':
    main()
