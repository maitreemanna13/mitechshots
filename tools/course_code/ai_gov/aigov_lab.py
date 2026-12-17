"""Module 13 lab: AI inventory and tiers, permission-aware retrieval, and AI-generated data with provenance."""
import aigov as A


def main():
    print('1. AI inventory, risk tiers and required controls (simplified policy, not legal advice)')
    for name, *attrs in A.USE_CASES:
        t = A.tier(*attrs)
        print(f'   {name:<28} {t:<12} controls {len(A.CONTROLS[t])}: {A.CONTROLS[t][0]}{", ..." if len(A.CONTROLS[t]) > 1 else ""}')

    print('\n2. RAG retrieval for "bonus pool and salary bands"')
    q = 'bonus pool and salary bands'
    for user in ('ana', 'hr_lee'):
        print(f'   {user:<7} unfiltered {A.retrieve(q)}  leaked {A.leaks(q, user)}  filtered {A.retrieve(q, user)}')
    q2 = 'which counterparties are under enhanced review'
    print(f'   ana asks "{q2}": unfiltered {A.retrieve(q2)}, leaked {A.leaks(q2, "ana")}, filtered {A.retrieve(q2, "ana")}')
    print('   filter before ranking: a document the user cannot open must never reach the prompt')

    rows = A.extract()
    wrong = sum(r['income'] != r['truth'] for r in rows)
    print(f'\n3. {len(rows)} incomes extracted by {A.MODEL["name"]} {A.MODEL["version"]} ({A.MODEL["prompt"]}): {wrong} wrong')
    for label, kw in [('no gates (accept all)', dict(min_conf=0, lo=0, hi=float('inf'))), ('range check only', dict(min_conf=0)),
                      ('range + confidence 0.8', {})]:
        o = A.outcomes(rows, **kw)
        print(f'   {label:<24} accepted {o["accept"][0]:>3} ({o["accept"][1]} wrong)  review {o["human review"][0]:>3}  '
              f'rejected {o["reject"][0]:>2}')
    o = A.outcomes(rows)
    print(f'   wrong values that pass every gate: {o["accept"][1]} (confident and plausible): sample-check accepted rows')

    accepted = [r for r in rows if A.gate(r) == 'accept']
    print(f'\n4. Downstream: the affordability metric uses {len(accepted)} AI-generated incomes '
          f'({len(accepted) / len(rows):.0%} of applications); provenance travels with every row')
    reviewed = [dict(r, income=r['truth'], provenance={'generated': False, 'confirmed_by': 'underwriter'})
                for r in rows if A.gate(r) == 'human review']
    print(f'   training set for the next model: {len(A.training_set(rows, reviewed))} rows '
          f'(only the {len(reviewed)} confirmed by people; generated values excluded)')


if __name__ == '__main__':
    main()
