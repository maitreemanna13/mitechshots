"""Envelope encryption with KMS (boto3 against moto) and AES-256-GCM from the cryptography package.

One KMS GenerateDataKey call per file returns a plaintext data key (used locally, then discarded) and the same key
encrypted under the KMS key (stored with the file). Decrypting needs KMS, the right encryption context, and an
untampered file. moto enforces the encryption context on Decrypt, as KMS does.
"""
import json
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class Counter:
    """Wraps a KMS client and counts calls."""
    def __init__(self, kms):
        self.kms, self.calls = kms, 0

    def __getattr__(self, name):
        fn = getattr(self.kms, name)

        def call(**kw):
            self.calls += 1
            return fn(**kw)
        return call


def records(n=1000):
    return [{'claim_id': f'C{i:05d}', 'amount': 100 + i * 7 % 900, 'ni_number': f'QQ{i * 7919 % 1000000:06d}A'}
            for i in range(1, n + 1)]


def encrypt_file(kms, key_id, rows, context):
    dk = kms.generate_data_key(KeyId=key_id, KeySpec='AES_256', EncryptionContext=context)
    nonce = os.urandom(12)
    body = AESGCM(dk['Plaintext']).encrypt(nonce, json.dumps(rows).encode(), None)
    return {'encrypted_key': dk['CiphertextBlob'], 'nonce': nonce, 'body': body, 'context': context}


def decrypt_file(kms, blob, context):
    key = kms.decrypt(CiphertextBlob=blob['encrypted_key'], EncryptionContext=context)['Plaintext']
    return json.loads(AESGCM(key).decrypt(blob['nonce'], blob['body'], None))


def encrypt_per_record(kms, key_id, rows, context):
    """The anti-pattern: one KMS call per record."""
    return [kms.encrypt(KeyId=key_id, Plaintext=json.dumps(r).encode(), EncryptionContext=context)['CiphertextBlob']
            for r in rows]
