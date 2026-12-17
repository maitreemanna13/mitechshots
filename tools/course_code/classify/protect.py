"""Classification, masking, tokenisation and envelope encryption.

1. A scanner classifies columns from their names and sample values, and is measured against steward labels.
2. Masking policies decide what each role sees for each classification.
3. Vault tokens keep joins working and keep card numbers in a valid format (last four digits, Luhn check digit).
4. Envelope encryption (AWS KMS in moto, AES-GCM from the cryptography package) with crypto-shredding.
All data is invented; card numbers are generated test numbers.
"""
import hashlib
import hmac
import re
import secrets

# ---------------------------------------------------------------- 1. classification
COLUMNS = {   # column: (sample values, steward label)
    'email_addr': (['asha.rao@example.com', 'ben.hale@example.org', 'c.okafor@example.com'], 'PII'),
    'card_number': (['4539578763621486', '4916338506082832', '4024007198964305'], 'PCI'),
    'ref2': (['4556737586899855', '4485275742308327', '4716461583322103'], 'PCI'),
    'order_id': (['1000000000000001', '1000000000000002', '1000000000000003'], 'INTERNAL'),
    'mobile': (['+44 7700 900123', '+44 7700 900456', '+44 7700 900789'], 'PII'),
    'ni_number': (['QQ123456C', 'QQ654321A', 'QQ112233B'], 'PII'),
    'notes': (['called re fee', 'customer asked for statement', 'email sent to a.n@example.com'], 'PII'),
    'branch_code': (['B014', 'B072', 'B003'], 'INTERNAL'),
    'balance': (['1032.55', '88.10', '15000.00'], 'CONFIDENTIAL'),
    'phone_type': (['mobile', 'landline', 'mobile'], 'INTERNAL'),
}
NAME_RULES = [(r'email', 'PII'), (r'card|pan', 'PCI'), (r'phone|mobile', 'PII'), (r'ni_|nino|ssn', 'PII'),
              (r'balance|amount|salary', 'CONFIDENTIAL')]
VALUE_RULES = [(re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+'), 'PII'), (re.compile(r'\+?\d[\d ]{9,14}\d'), 'PII'),
               (re.compile(r'[A-Z]{2}\d{6}[A-D]'), 'PII')]


def luhn_ok(s):
    digits = [int(c) for c in s if c.isdigit()]
    if len(digits) < 13 or len(digits) != len(s):
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


def classify(name, values, use_names=True, use_values=True):
    if use_values:
        if sum(luhn_ok(v) for v in values) >= 2:
            return 'PCI'
        for rx, label in VALUE_RULES:
            if any(rx.search(v) for v in values) and not all(luhn_ok(v) or v.isdigit() for v in values):
                return label
    if use_names:
        for rx, label in NAME_RULES:
            if re.search(rx, name):
                return label
    return 'INTERNAL'


def score(**mode):
    """Precision and recall for sensitive classes (anything other than INTERNAL) against steward labels."""
    tp = fp = fn = 0
    wrong = []
    for name, (values, truth) in COLUMNS.items():
        got = classify(name, values, **mode)
        if got != 'INTERNAL' and got == truth:
            tp += 1
        else:
            if got != 'INTERNAL':
                fp += 1
            if truth != 'INTERNAL':
                fn += 1
            if got != truth:
                wrong.append((name, got, truth))
    return tp / (tp + fp) if tp + fp else 1.0, tp / (tp + fn), wrong


# ---------------------------------------------------------------- 2. masking
POLICY = {   # role -> classification -> treatment
    'analyst': {'PII': 'hash', 'PCI': 'token', 'CONFIDENTIAL': 'clear', 'INTERNAL': 'clear'},
    'support agent': {'PII': 'partial', 'PCI': 'last4', 'CONFIDENTIAL': 'clear', 'INTERNAL': 'clear'},
    'fraud investigator': {'PII': 'clear', 'PCI': 'clear', 'CONFIDENTIAL': 'clear', 'INTERNAL': 'clear'},
    'marketing': {'PII': 'null', 'PCI': 'null', 'CONFIDENTIAL': 'null', 'INTERNAL': 'clear'},
}
HASH_KEY = b'demo-only-secret-held-in-a-secrets-manager'


def mask(value, treatment, vault=None):
    if treatment == 'clear':
        return value
    if treatment == 'null':
        return None
    if treatment == 'hash':          # keyed hash: joinable, not reversible, not guessable without the key
        return hmac.new(HASH_KEY, value.encode(), hashlib.sha256).hexdigest()[:16]
    if treatment == 'partial':
        return value[:2] + '*' * (len(value) - 4) + value[-2:]
    if treatment == 'last4':
        return '*' * (len(value) - 4) + value[-4:]
    if treatment == 'token':
        return vault.tokenise(value)
    raise ValueError(treatment)


# ---------------------------------------------------------------- 3. tokenisation
class Vault:
    """Vault tokens for card numbers: random, same length, keep the last four digits, pass the Luhn check, and are
    never a real-looking number from the original range (first digit 9 is not issued for payment cards here).
    The same card always gets the same token, so joins still work. Only the vault can reverse a token."""

    def __init__(self, seed=None):
        self.forward, self.back = {}, {}
        self.rng = secrets.SystemRandom() if seed is None else __import__('random').Random(seed)

    def tokenise(self, pan):
        if pan in self.forward:
            return self.forward[pan]
        while True:
            body = '9' + ''.join(str(self.rng.randrange(10)) for _ in range(len(pan) - 5)) + pan[-4:]
            for check in range(10):   # choose one inner digit so the whole token passes Luhn
                t = body[:-5] + str(check) + body[-4:]
                if luhn_ok(t) and t not in self.back:
                    self.forward[pan], self.back[t] = t, pan
                    return t

    def detokenise(self, token):
        return self.back[token]


# ---------------------------------------------------------------- 4. envelope encryption
def encrypt_records(kms, key_id, records):
    """One data key per batch: KMS returns it in plaintext and encrypted; we encrypt locally and keep only the
    encrypted data key next to the data."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    dk = kms.generate_data_key(KeyId=key_id, KeySpec='AES_256')
    aes, out = AESGCM(dk['Plaintext']), []
    for r in records:
        nonce = secrets.token_bytes(12)
        out.append(nonce + aes.encrypt(nonce, r.encode(), None))
    return dk['CiphertextBlob'], out


def decrypt_records(kms, wrapped_key, blobs):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    aes = AESGCM(kms.decrypt(CiphertextBlob=wrapped_key)['Plaintext'])
    return [aes.decrypt(b[:12], b[12:], None).decode() for b in blobs]
