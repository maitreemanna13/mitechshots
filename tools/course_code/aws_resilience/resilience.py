"""Resilience for a data platform: availability arithmetic, DR strategy choice, and recovery with S3 versioning and
Object Lock (boto3 against moto, which enforces Object Lock on version deletes).

Assumptions, labelled: component availabilities are illustrative, not AWS SLAs; parallel copies are treated as
failing independently (real failures are often correlated); DR strategy costs are illustrative monthly USD.
"""
from aws_local import REGION

MIN_PER_YEAR = 365 * 24 * 60


def series(*avail):
    out = 1.0
    for a in avail:
        out *= a
    return out


def parallel(a, copies):
    return 1 - (1 - a) ** copies


def downtime_minutes(a):
    return (1 - a) * MIN_PER_YEAR


STRATEGIES = [  # name, RTO minutes, RPO minutes, illustrative extra monthly USD
    ('backup and restore', 24 * 60, 24 * 60, 800),
    ('pilot light', 4 * 60, 15, 2500),
    ('warm standby', 30, 1, 9000),
    ('multi-site active/active', 1, 0, 22000),
]
WORKLOADS = [  # name, required RTO minutes, required RPO minutes
    ('raw lake archive', 48 * 60, 24 * 60),
    ('claims warehouse', 4 * 60, 60),
    ('fraud scoring', 60, 5),
    ('claims API', 5, 0),
]


def choose(rto, rpo):
    ok = [s for s in STRATEGIES if s[1] <= rto and s[2] <= rpo]
    return min(ok, key=lambda s: s[3]) if ok else None


BUCKET = 'calder-raw'
DAYS = [f'claims/dt=2026-12-{d:02d}/part-0.jsonl' for d in range(1, 11)]


def setup(s3, lock_days=30):
    s3.create_bucket(Bucket=BUCKET, CreateBucketConfiguration={'LocationConstraint': REGION},
                     ObjectLockEnabledForBucket=True)  # also turns on versioning
    s3.put_object_lock_configuration(Bucket=BUCKET, ObjectLockConfiguration={
        'ObjectLockEnabled': 'Enabled', 'Rule': {'DefaultRetention': {'Mode': 'COMPLIANCE', 'Days': lock_days}}})
    for i, key in enumerate(DAYS):
        s3.put_object(Bucket=BUCKET, Key=key, Body=f'{{"day": {i + 1}, "rows": {1000 + 37 * i}}}'.encode(),
                      Metadata={'job': 'ingest'})


def bad_job(s3):
    """A faulty clean-up: truncates three files and deletes two."""
    for key in DAYS[2:5]:
        s3.put_object(Bucket=BUCKET, Key=key, Body=b'', Metadata={'job': 'cleanup-v2'})
    for key in DAYS[7:9]:
        s3.delete_object(Bucket=BUCKET, Key=key)


def damaged(s3):
    out = []
    for key in DAYS:
        try:
            if s3.head_object(Bucket=BUCKET, Key=key)['ContentLength'] == 0:
                out.append((key, 'truncated'))
        except s3.exceptions.ClientError:
            out.append((key, 'deleted'))
    return out


def try_purge(s3, key):
    """An attacker or a bad script tries to delete every version of a key permanently."""
    denied = 0
    for v in s3.list_object_versions(Bucket=BUCKET, Prefix=key).get('Versions', []):
        try:
            s3.delete_object(Bucket=BUCKET, Key=key, VersionId=v['VersionId'])
        except s3.exceptions.ClientError:
            denied += 1
    return denied


def recover(s3, bad_writer='cleanup-v2'):
    """For each damaged key, copy back the newest version not written by the bad job."""
    restored = []
    for key, _ in damaged(s3):
        versions = s3.list_object_versions(Bucket=BUCKET, Prefix=key).get('Versions', [])
        for v in versions:  # newest first
            meta = s3.head_object(Bucket=BUCKET, Key=key, VersionId=v['VersionId'])['Metadata']
            if meta.get('job') != bad_writer and v['Size'] > 0:
                # On S3, copy_object with a VersionId is the usual way. moto 5.2.7 rejects that copy under
                # Object Lock (it expects a body checksum), so the lab reads the version and writes it back.
                body = s3.get_object(Bucket=BUCKET, Key=key, VersionId=v['VersionId'])['Body'].read()
                s3.put_object(Bucket=BUCKET, Key=key, Body=body, Metadata={'job': 'restore'})
                restored.append(key)
                break
    return restored
