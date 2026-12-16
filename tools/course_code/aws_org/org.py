"""A multi-account AWS data platform: organisation structure and SCPs with boto3 against moto, SCP evaluation along
the OU path in Python, and a critical-path rollout plan.

moto 5.2.7 creates organisations, nested OUs, accounts and SCPs, attaches FullAWSAccess by default, and returns
attachments through the API. It does not evaluate SCPs, so decide() does, following the documented rule (checked
2026-12-16): at every level from the root to the account an SCP must allow the action, and any matching Deny wins.
Supported here: Action and NotAction with wildcards, Resource wildcards, and StringNotEquals on aws:RequestedRegion.
"""
import json
from fnmatch import fnmatchcase

LAYOUT = {  # OU path -> {account: what runs there}
    ('Security',): {'log-archive': 'organisation CloudTrail, Config and access logs (Object Lock)',
                    'security-tooling': 'GuardDuty, Security Hub, audit queries'},
    ('Infrastructure',): {'network': 'Transit Gateway, endpoints, egress, DNS'},
    ('Workloads', 'Prod'): {'claims-lake-prod': 'S3 lake, Glue catalog, Lake Formation, Kinesis, Spark jobs',
                            'analytics-prod': 'Redshift Serverless, Athena workgroups, BI'},
    ('Workloads', 'NonProd'): {'claims-lake-dev': 'development copies with synthetic data'},
    ('Sandbox',): {'sandbox-data-sci': 'experiments with budgets and limits'},
}

GLOBAL = ['iam:*', 'organizations:*', 'sts:*', 'support:*', 'route53:*', 'cloudfront:*', 'budgets:*']
SCPS = {
    (): {
        'deny-leave-org': [{'Effect': 'Deny', 'Action': 'organizations:LeaveOrganization', 'Resource': '*'}],
        'region-lock': [{'Effect': 'Deny', 'NotAction': GLOBAL, 'Resource': '*',
                         'Condition': {'StringNotEquals': {'aws:RequestedRegion': ['eu-west-2']}}}],
        'protect-audit': [{'Effect': 'Deny', 'Action': ['cloudtrail:StopLogging', 'cloudtrail:DeleteTrail'],
                           'Resource': '*'}],
    },
    ('Security',): {
        'protect-log-archive': [{'Effect': 'Deny', 'Action': ['s3:DeleteObject*', 's3:PutBucketPolicy',
                                                             's3:PutLifecycleConfiguration'],
                                 'Resource': 'arn:aws:s3:::calder-log-archive*'}],
    },
    ('Workloads',): {
        'keep-public-access-blocked': [{'Effect': 'Deny', 'Action': ['s3:PutAccountPublicAccessBlock',
                                                                    's3:DeletePublicAccessBlock'], 'Resource': '*'}],
    },
    ('Sandbox',): {
        'sandbox-limits': [{'Effect': 'Deny', 'Action': ['redshift:CreateCluster', 'savingsplans:*',
                                                        'ec2:PurchaseReservedInstancesOffering', 'directconnect:*'],
                            'Resource': '*'}],
    },
}


def build(org):
    org.create_organization(FeatureSet='ALL')
    root = org.list_roots()['Roots'][0]['Id']
    org.enable_policy_type(RootId=root, PolicyType='SERVICE_CONTROL_POLICY')
    ous, accounts = {(): root}, {}
    for path in LAYOUT:
        for depth in range(1, len(path) + 1):
            p = path[:depth]
            if p not in ous:
                ous[p] = org.create_organizational_unit(ParentId=ous[p[:-1]], Name=p[-1])['OrganizationalUnit']['Id']
    for path, accts in LAYOUT.items():
        for name in accts:
            acc = org.create_account(Email=f'{name}@example.com', AccountName=name)['CreateAccountStatus']['AccountId']
            org.move_account(AccountId=acc, SourceParentId=root, DestinationParentId=ous[path])
            accounts[name] = acc
    for path, policies in SCPS.items():
        for name, statements in policies.items():
            pid = org.create_policy(Name=name, Type='SERVICE_CONTROL_POLICY', Description=name,
                                    Content=json.dumps({'Version': '2012-10-17', 'Statement': statements}))
            org.attach_policy(PolicyId=pid['Policy']['PolicySummary']['Id'], TargetId=ous[path])
    return ous, accounts


def tree(org, parent=None, depth=0):
    """Lines describing the organisation, read back from the API."""
    if parent is None:
        parent = org.list_roots()['Roots'][0]['Id']
        lines = ['Root']
    else:
        lines = []
    for ou in sorted(org.list_organizational_units_for_parent(ParentId=parent)['OrganizationalUnits'],
                     key=lambda o: o['Name']):
        lines.append('  ' * (depth + 1) + f'OU {ou["Name"]}')
        lines += tree(org, ou['Id'], depth + 1)
    for a in sorted(org.list_accounts_for_parent(ParentId=parent)['Accounts'], key=lambda a: a['Name']):
        name = 'management account' if a['Name'] == 'master' else a['Name']  # moto's default name
        lines.append('  ' * (depth + 1) + f'account {name}')
    return lines


def path_to_root(org, account_id):
    """Targets from the root down to the account."""
    out, child = [account_id], account_id
    while True:
        parent = org.list_parents(ChildId=child)['Parents'][0]
        out.append(parent['Id'])
        if parent['Type'] == 'ROOT':
            return list(reversed(out))
        child = parent['Id']


def _list(x):
    return x if isinstance(x, list) else [x]


def _matches(st, action, resource, region):
    if 'Action' in st and not any(fnmatchcase(action, a) for a in _list(st['Action'])):
        return False
    if 'NotAction' in st and any(fnmatchcase(action, a) for a in _list(st['NotAction'])):
        return False
    if not any(fnmatchcase(resource, r) for r in _list(st['Resource'])):
        return False
    for op, pairs in st.get('Condition', {}).items():
        if op != 'StringNotEquals' or set(pairs) != {'aws:RequestedRegion'}:
            raise ValueError(f'condition {op} {list(pairs)} not modelled')
        if region in pairs['aws:RequestedRegion']:
            return False
    return True


def decide(org, account_id, action, resource='*', region='eu-west-2'):
    """Returns (decision, reason) from the SCPs attached along the path."""
    for target in path_to_root(org, account_id):
        allowed = False
        for p in org.list_policies_for_target(TargetId=target, Filter='SERVICE_CONTROL_POLICY')['Policies']:
            doc = json.loads(org.describe_policy(PolicyId=p['Id'])['Policy']['Content'])
            for st in _list(doc['Statement']):
                if _matches(st, action, resource, region):
                    if st['Effect'] == 'Deny':
                        return 'DENY', f'{p["Name"]}'
                    allowed = True
        if not allowed:
            return 'DENY', f'no SCP allows it at {target[:3]}'
    return 'ALLOW', 'allowed at every level'


TASKS = {  # task: (weeks, depends on)
    'organisation and SCPs': (2, []),
    'log archive account': (1, ['organisation and SCPs']),
    'identity (IAM Identity Center)': (2, ['organisation and SCPs']),
    'network account and endpoints': (3, ['organisation and SCPs']),
    'security tooling': (2, ['log archive account']),
    'lake account (S3, Glue, KMS)': (3, ['network account and endpoints', 'log archive account']),
    'Lake Formation governance': (2, ['lake account (S3, Glue, KMS)', 'identity (IAM Identity Center)']),
    'streaming ingestion': (3, ['lake account (S3, Glue, KMS)']),
    'analytics account and BI': (2, ['Lake Formation governance', 'network account and endpoints']),
    'FinOps (tags, budgets, showback)': (1, ['organisation and SCPs']),
    'DR and recovery game day': (2, ['streaming ingestion', 'lake account (S3, Glue, KMS)']),
    'go-live review': (1, ['analytics account and BI', 'DR and recovery game day', 'security tooling',
                           'FinOps (tags, budgets, showback)']),
}


def schedule(tasks=TASKS):
    """Earliest start and finish per task, total duration, and the critical path."""
    finish, start, via = {}, {}, {}

    def ef(t):
        if t not in finish:
            weeks, deps = tasks[t]
            start[t] = max((ef(d) for d in deps), default=0)
            via[t] = max(deps, key=ef) if deps else None
            finish[t] = start[t] + weeks
        return finish[t]

    for t in tasks:
        ef(t)
    end = max(finish, key=finish.get)
    path, t = [], end
    while t:
        path.append(t)
        t = via[t]
    return start, finish, finish[end], list(reversed(path))
