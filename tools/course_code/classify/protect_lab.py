"""Module 13 lab: classify, mask, tokenise and encrypt (AWS KMS in moto; no AWS account is used)."""
from aws_local import clients, mock_aws

import protect as P


def main():
    print(f'1. Classifying {len(P.COLUMNS)} columns against steward labels')
    for label, mode in [('names only', dict(use_values=False)), ('values only', dict(use_names=False)), ('names and values', {})]:
        precision, recall, wrong = P.score(**mode)
        print(f'   {label:<17} precision {precision:6.1%}  recall {recall:6.1%}  wrong: '
              + (', '.join(f'{n} ({g} not {t})' for n, g, t in wrong) or 'none'))

    vault = P.Vault(seed=1)
    row = {'email_addr': 'asha.rao@example.com', 'card_number': '4539578763621486', 'mobile': '+44 7700 900123',
           'balance': '1032.55', 'branch_code': 'B014'}
    labels = {c: P.classify(c, P.COLUMNS[c][0]) for c in row}
    print('\n2. One row as each role sees it')
    for role, pol in P.POLICY.items():
        shown = {c: P.mask(v, pol[labels[c]], vault) for c, v in row.items()}
        print(f'   {role:<19} ' + '  '.join(f'{v}' for v in shown.values()))

    print('\n3. Vault tokens for card numbers')
    t1 = vault.tokenise('4539578763621486')
    print(f'   4539578763621486 -> {t1}  Luhn valid: {P.luhn_ok(t1)}  last four kept: {t1[-4:] == "1486"}')
    print(f'   same card again  -> {vault.tokenise("4539578763621486")}  (deterministic, so joins work)')
    print(f'   detokenise (vault only) -> {vault.detokenise(t1)}')
    print(f'   tokens issued: {len(vault.forward)}; tokens look like card numbers but start with 9 and map to nothing outside the vault')

    print('\n4. Envelope encryption with KMS (moto) and AES-256-GCM')
    with mock_aws():
        kms, = clients('kms')
        key = kms.create_key(Description='retail-pii')['KeyMetadata']['KeyId']
        kms.enable_key_rotation(KeyId=key)
        records = [f'customer {i}: {e}' for i, e in enumerate(['asha.rao@example.com', 'ben.hale@example.org', 'c.okafor@example.com'])]
        wrapped, blobs = P.encrypt_records(kms, key, records)
        print(f'   {len(blobs)} records encrypted with one data key; stored: encrypted data key ({len(wrapped)} bytes) + ciphertexts')
        print(f'   ciphertext sizes: {[len(b) for b in blobs]} bytes (12-byte nonce + data + 16-byte tag)')
        print(f'   rotation enabled: {kms.get_key_rotation_status(KeyId=key)["KeyRotationEnabled"]}')
        print(f'   decrypt: {P.decrypt_records(kms, wrapped, blobs)[0]}')
        kms.disable_key(KeyId=key)
        try:
            P.decrypt_records(kms, wrapped, blobs)
            print('   after disabling the key: decrypt still worked (unexpected)')
        except kms.exceptions.DisabledException:
            print('   after disabling the key: decrypt refused (DisabledException)')
        kms.schedule_key_deletion(KeyId=key, PendingWindowInDays=7)
        state = kms.describe_key(KeyId=key)['KeyMetadata']['KeyState']
        print(f'   deletion scheduled: key state {state}, deleted after 7 days')
        print('   crypto-shredding: once the key is deleted, every copy of the ciphertext, including backups, is unreadable')


if __name__ == '__main__':
    main()
