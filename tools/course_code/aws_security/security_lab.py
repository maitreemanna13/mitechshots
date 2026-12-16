"""Module 11 lab: IAM policy decisions, envelope encryption with KMS on moto, and an unused-permission review."""
import json

from aws_local import clients, mock_aws
import envelope as E
import policy as P

S3 = 'arn:aws:s3:::'
SAFE = {'aws:SecureTransport': 'true', 'aws:RequestedRegion': 'eu-west-2', 's3:x-amz-server-side-encryption': 'aws:kms'}
REQUESTS = [
    ('ingest-role', 's3:PutObject', S3 + 'calder-raw/claims/2026-12-15.jsonl', {}),
    ('ingest-role', 's3:PutObject', S3 + 'calder-raw/claims/2026-12-15.jsonl', {'s3:x-amz-server-side-encryption': 'AES256'}),
    ('ingest-role', 's3:PutObject', S3 + 'calder-raw/claims/2026-12-15.jsonl', {'aws:SecureTransport': 'false'}),
    ('ingest-role', 's3:PutObject', S3 + 'calder-raw/policies/p.jsonl', {}),
    ('ingest-role', 's3:GetObject', S3 + 'calder-raw/claims/2026-12-15.jsonl', {'aws:RequestedRegion': 'us-east-1'}),
    ('ingest-role', 's3:DeleteObject', S3 + 'calder-raw/claims/2026-12-15.jsonl', {}),
    ('analyst-role', 's3:GetObject', S3 + 'calder-raw/claims/2026-12-15.jsonl', {}),
    ('analyst-role', 's3:GetObject', S3 + 'calder-curated/claims/part-0.parquet', {}),
]
ACCESS_LOG = [('ingest-role', 's3:PutObject'), ('ingest-role', 's3:GetObject'), ('ingest-role', 'kms:GenerateDataKey'),
              ('ingest-role', 'kms:Decrypt'), ('analyst-role', 's3:GetObject')] * 30


def part1(iam):
    print('1. Policies checked by the IAM API (moto validates syntax, not authorization)')
    for role, doc in P.IDENTITY.items():
        iam.create_policy(PolicyName=role + '-policy', PolicyDocument=json.dumps(doc))
        print(f'   {role}-policy accepted')
    bad = {'Version': '2012-10-17', 'Statement': [{'Effect': 'Allow', 'Action': 's3:GetObject'}]}
    try:
        iam.create_policy(PolicyName='broken', PolicyDocument=json.dumps(bad))
    except iam.exceptions.MalformedPolicyDocumentException:
        print('   statement without Resource rejected: MalformedPolicyDocument')


def part2():
    print('\n2. Decisions (explicit deny > allow > implicit deny)')
    for role, action, resource, ctx in REQUESTS:
        decision, why = P.decide(role, action, resource, {**SAFE, **ctx})
        extra = ' ' + ', '.join(f'{k}={v}' for k, v in ctx.items()) if ctx else ''
        print(f'   {decision:<5} {role:<12} {action:<15} {resource.removeprefix(S3)}{extra}')
        print(f'         {why}')


def part3(kms_raw):
    print('\n3. Envelope encryption with KMS')
    key = kms_raw.create_key(Description='calder claims')['KeyMetadata']['KeyId']
    kms_raw.enable_key_rotation(KeyId=key)
    rows, ctx = E.records(1000), {'dataset': 'claims', 'day': '2026-12-15'}
    kms = E.Counter(kms_raw)
    blob = E.encrypt_file(kms, key, rows, ctx)
    print(f'   one file, {len(rows)} records: {kms.calls} KMS call, {len(blob["body"]):,} encrypted bytes, '
          f'wrapped data key stored with the file')
    per = E.Counter(kms_raw)
    E.encrypt_per_record(per, key, rows, ctx)
    print(f'   per-record encryption: {per.calls:,} KMS calls for the same data')
    print(f'   at 50 million records a day that is about {50_000_000 / 86400:,.0f} KMS requests a second, '
          f'against about {2000 / 86400:.2f} for 2,000 files a day')
    back = E.decrypt_file(kms_raw, blob, ctx)
    print(f'   decrypt with the right context: {len(back)} records, first {back[0]["claim_id"]}')
    try:
        E.decrypt_file(kms_raw, blob, {'dataset': 'policy', 'day': '2026-12-15'})
    except kms_raw.exceptions.InvalidCiphertextException:
        print('   decrypt with the wrong context: InvalidCiphertextException')
    tampered = dict(blob, body=blob['body'][:-1] + bytes([blob['body'][-1] ^ 1]))
    try:
        E.decrypt_file(kms_raw, tampered, ctx)
    except Exception as err:  # cryptography raises InvalidTag
        print(f'   decrypt after flipping one bit: {type(err).__name__}')
    print(f'   key rotation enabled: {kms_raw.get_key_rotation_status(KeyId=key)["KeyRotationEnabled"]}; '
          f'KMS keeps earlier key material, so older files still decrypt '
          f'(AWS documentation; moto does not rotate material)')


def part4():
    print('\n4. Least privilege: granted but unused in 30 days of access logs')
    for role in P.IDENTITY:
        print(f'   {role:<12} granted {P.granted_actions(role)}; unused {P.unused(role, ACCESS_LOG)}')


if __name__ == '__main__':
    with mock_aws():
        iam, kms = clients('iam', 'kms')
        part1(iam)
        part2()
        part3(kms)
        part4()
