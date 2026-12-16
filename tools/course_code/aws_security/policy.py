"""A simplified IAM policy evaluator for one account: explicit deny, then allow, else implicit deny.

Modelled from the AWS policy evaluation logic (documentation checked 2026-12-16), reduced to: service control
policies (SCPs) must allow and must not deny; any explicit Deny in any policy wins; an Allow in an identity policy or
the bucket policy grants access. Not modelled: permission boundaries, session policies, cross-account rules, and
most condition operators (only Bool, StringEquals and StringNotEquals). moto validates policy syntax but does not
evaluate authorization, so this file is the lab's decision engine.
"""
from fnmatch import fnmatchcase

KEY_ARN = 'arn:aws:kms:eu-west-2:123456789012:key/claims-key'

SCP = {'Version': '2012-10-17', 'Statement': [
    {'Sid': 'AllowAll', 'Effect': 'Allow', 'Action': '*', 'Resource': '*'},
    {'Sid': 'DenyOutsideLondon', 'Effect': 'Deny', 'Action': '*', 'Resource': '*',
     'Condition': {'StringNotEquals': {'aws:RequestedRegion': ['eu-west-2']}}}]}

IDENTITY = {
    'ingest-role': {'Version': '2012-10-17', 'Statement': [
        {'Sid': 'WriteClaims', 'Effect': 'Allow', 'Action': 's3:PutObject',
         'Resource': 'arn:aws:s3:::calder-raw/claims/*'},
        {'Sid': 'ReadRaw', 'Effect': 'Allow', 'Action': ['s3:GetObject', 's3:ListBucket'],
         'Resource': ['arn:aws:s3:::calder-raw', 'arn:aws:s3:::calder-raw/*']},
        {'Sid': 'UseKey', 'Effect': 'Allow', 'Action': ['kms:GenerateDataKey', 'kms:Decrypt'], 'Resource': KEY_ARN}]},
    'analyst-role': {'Version': '2012-10-17', 'Statement': [
        {'Sid': 'ReadCurated', 'Effect': 'Allow', 'Action': 's3:GetObject',
         'Resource': 'arn:aws:s3:::calder-curated/*'}]},
}

BUCKET = {'calder-raw': {'Version': '2012-10-17', 'Statement': [
    {'Sid': 'DenyInsecureTransport', 'Effect': 'Deny', 'Principal': '*', 'Action': 's3:*',
     'Resource': ['arn:aws:s3:::calder-raw', 'arn:aws:s3:::calder-raw/*'],
     'Condition': {'Bool': {'aws:SecureTransport': 'false'}}},
    {'Sid': 'DenyUnencryptedPuts', 'Effect': 'Deny', 'Principal': '*', 'Action': 's3:PutObject',
     'Resource': 'arn:aws:s3:::calder-raw/*',
     'Condition': {'StringNotEquals': {'s3:x-amz-server-side-encryption': 'aws:kms'}}}]}}


def _list(x):
    return x if isinstance(x, list) else [x]


def _condition_ok(cond, ctx):
    for op, pairs in (cond or {}).items():
        for key, want in pairs.items():
            want, have = [str(w).lower() for w in _list(want)], str(ctx.get(key, '')).lower()
            if op == 'Bool' and have not in want:
                return False
            if op == 'StringEquals' and have not in want:
                return False
            if op == 'StringNotEquals' and have in want:
                return False
            if op not in ('Bool', 'StringEquals', 'StringNotEquals'):
                raise ValueError(f'operator {op} not modelled')
    return True


def _matching(policy, action, resource, ctx):
    for st in policy['Statement']:
        if (any(fnmatchcase(action, a) for a in _list(st['Action']))
                and any(fnmatchcase(resource, r) for r in _list(st['Resource']))
                and _condition_ok(st.get('Condition'), ctx)):
            yield st


def decide(role, action, resource, ctx):
    """Returns (decision, reason)."""
    bucket = resource.split(':::')[1].split('/')[0] if resource.startswith('arn:aws:s3:::') else None
    scp = list(_matching(SCP, action, resource, ctx))
    for policy, label in [(SCP, 'SCP'), (IDENTITY.get(role, {'Statement': []}), 'identity policy'),
                          (BUCKET.get(bucket, {'Statement': []}), 'bucket policy')]:
        for st in _matching(policy, action, resource, ctx):
            if st['Effect'] == 'Deny':
                return 'DENY', f'explicit deny {st["Sid"]} in {label}'
    if not any(st['Effect'] == 'Allow' for st in scp):
        return 'DENY', 'no SCP allow'
    for policy, label in [(IDENTITY.get(role, {'Statement': []}), 'identity policy'),
                          (BUCKET.get(bucket, {'Statement': []}), 'bucket policy')]:
        for st in _matching(policy, action, resource, ctx):
            if st['Effect'] == 'Allow':
                return 'ALLOW', f'{st["Sid"]} in {label}'
    return 'DENY', 'implicit deny (nothing allows it)'


def granted_actions(role):
    return sorted({a for st in IDENTITY[role]['Statement'] if st['Effect'] == 'Allow' for a in _list(st['Action'])})


def unused(role, log):
    """Allowed actions the role never used in the access log (an input to least-privilege reviews)."""
    used = {action for r, action, *_ in log if r == role}
    return [a for a in granted_actions(role) if a not in used]
