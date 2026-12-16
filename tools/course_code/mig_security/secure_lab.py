"""Module 12 lab: scan, tokenise, attack and check controls before migrating personal data."""
import secure as S


def main():
    custs = S.customers()
    clms = S.claims(custs)
    print(f'1. PII scan of the customers table ({len(custs)} rows, {len(custs[0])} columns)')
    for col, (kind, share) in S.scan(custs).items():
        print(f'   {col:<13} {kind:<12} {share:.0%} of values')
    print('   not found by patterns: customer_ref and birth_year (identifiers and quasi-identifiers need review by name)')

    before = S.join_count(custs, clms)
    t_custs = S.protect(custs, {'customer_ref', 'email', 'phone', 'card'}, S.token)
    t_clms = S.protect(clms, {'customer_ref'}, S.token)
    after = S.join_count(t_custs, t_clms)
    print(f'\n2. Keyed tokens: claims joining to customers before {before:,}, after {after:,}')
    print(f'   example: {custs[0]["customer_ref"]} -> {t_custs[0]["customer_ref"]}, '
          f'{custs[0]["email"]} -> {t_custs[0]["email"]}')
    rotated = S.protect(clms, {'customer_ref'}, lambda v: S.token(v, b'rotated-demo-key'))
    print(f'   claims tokenised with a different key join {S.join_count(t_custs, rotated):,} rows '
          f'(rotate keys by re-tokenising everything together)')

    refs = sorted({c['customer_ref'] for c in custs})
    space = range(10000, 100000)
    hashed = [S.plain_hash(r) for r in refs]
    tokens = [S.token(r) for r in refs]
    print(f'\n3. Dictionary attack on {len(refs)} distinct 5-digit references ({len(space):,} candidates)')
    print(f'   plain SHA-256: {S.dictionary_attack(hashed, space, S.plain_hash)} recovered')
    print(f'   keyed token, attacker without the key: '
          f'{S.dictionary_attack(tokens, space, lambda v: S.token(v, b"attacker-guess"))} recovered')

    print('\n4. Control checks before migration')
    bad = 0
    for name, fails in S.controls():
        bad += bool(fails)
        print(f'   {name:<17} {"PASS" if not fails else "FAIL: " + "; ".join(fails)}')
    print(f'   {bad} of {len(S.DATASETS)} datasets blocked until fixed')


if __name__ == '__main__':
    main()
