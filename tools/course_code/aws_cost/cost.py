"""FinOps for a data platform: tag compliance (boto3 against moto), cost allocation, commitments, Spot and budgets.

All prices and discounts here are illustrative assumptions, not AWS list prices: check the pricing pages and your
own bill. moto's Resource Groups Tagging API returns only tagged resources (and no Kinesis streams), so the inventory
reads each service's own tag API. moto stores budgets but does not compute spend, so forecasts are done in Python.
"""
from aws_local import REGION

ACCOUNT = '123456789012'
REQUIRED = ('team', 'env')
RESOURCES = [  # (service, name, tags, illustrative monthly cost in USD)
    ('s3', 'calder-raw', {'team': 'claims', 'env': 'prod'}, 3100),
    ('s3', 'calder-curated', {'team': 'analytics', 'env': 'prod'}, 2400),
    ('s3', 'tmp-scratch-7', {}, 900),
    ('dynamodb', 'claims-state', {'team': 'claims', 'env': 'prod'}, 1700),
    ('dynamodb', 'ingest-ledger', {'team': 'platform'}, 300),
    ('kinesis', 'claims-events', {'team': 'claims', 'env': 'prod'}, 1500),
    ('kinesis', 'poc-clicks', {'env': 'dev'}, 650),
]
SHARED = {'NAT gateways': 1200, 'Glue Data Catalog and crawlers': 400, 'Support plan share': 1000}


def create(s3, ddb, kin):
    for svc, name, tags, _ in RESOURCES:
        if svc == 's3':
            s3.create_bucket(Bucket=name, CreateBucketConfiguration={'LocationConstraint': REGION})
            if tags:
                s3.put_bucket_tagging(Bucket=name, Tagging={'TagSet': [{'Key': k, 'Value': v} for k, v in tags.items()]})
        elif svc == 'dynamodb':
            extra = {'Tags': [{'Key': k, 'Value': v} for k, v in tags.items()]} if tags else {}
            ddb.create_table(TableName=name, KeySchema=[{'AttributeName': 'k', 'KeyType': 'HASH'}],
                             AttributeDefinitions=[{'AttributeName': 'k', 'AttributeType': 'S'}],
                             BillingMode='PAY_PER_REQUEST', **extra)
        else:
            kin.create_stream(StreamName=name, ShardCount=1)
            if tags:
                kin.add_tags_to_stream(StreamName=name, Tags=tags)


def inventory(s3, ddb, kin):
    """Every resource with its tags, read from each service (untagged ones included)."""
    out = {}
    for b in s3.list_buckets()['Buckets']:
        try:
            tags = s3.get_bucket_tagging(Bucket=b['Name'])['TagSet']
        except s3.exceptions.ClientError:
            tags = []
        out[b['Name']] = {t['Key']: t['Value'] for t in tags}
    for t in ddb.list_tables()['TableNames']:
        arn = f'arn:aws:dynamodb:{REGION}:{ACCOUNT}:table/{t}'
        out[t] = {x['Key']: x['Value'] for x in ddb.list_tags_of_resource(ResourceArn=arn).get('Tags', [])}
    for s in kin.list_streams()['StreamNames']:
        out[s] = {x['Key']: x['Value'] for x in kin.list_tags_for_stream(StreamName=s)['Tags']}
    return out


def compliance(inv, required=REQUIRED):
    missing = {name: [k for k in required if k not in tags] for name, tags in inv.items()}
    missing = {k: v for k, v in missing.items() if v}
    return 1 - len(missing) / len(inv), missing


def allocate(inv):
    """Direct costs by team tag; untagged to 'unallocated'; shared costs split in proportion to direct costs."""
    direct = {}
    for _, name, _, cost in RESOURCES:
        team = inv.get(name, {}).get('team', 'unallocated')
        direct[team] = direct.get(team, 0) + cost
    allocatable = {t: c for t, c in direct.items() if t != 'unallocated'}
    base, shared = sum(allocatable.values()), sum(SHARED.values())
    total = {t: c + (shared * c / base if t in allocatable else 0) for t, c in direct.items()}
    return direct, total


def hourly_compute(hours=720):
    """On-demand compute spend per hour (USD): steady base, office-hours load, and weekday night batches."""
    out = []
    for h in range(hours):
        day, hour = divmod(h, 24)
        weekday = day % 7 < 5
        u = 40.0
        if weekday and 8 <= hour < 18:
            u += 30
        if weekday and 1 <= hour < 4:
            u += 90
        out.append(u)
    return out


def commitment_cost(usage, commit, discount):
    """commit = USD per hour paid regardless; it covers on-demand usage up to commit / (1 - discount)."""
    covers = commit / (1 - discount)
    return sum(commit + max(0.0, u - covers) * 1.0 for u in usage)


def best_commitment(usage, discount, step=1.0):
    options = [i * step for i in range(int(max(usage)) + 1)]
    return min(options, key=lambda c: commitment_cost(usage, c, discount))


def spot(node_hours, on_demand_rate, discount, rework):
    """Spark on Spot: cheaper per hour, but interrupted work is redone."""
    od = node_hours * on_demand_rate
    sp = node_hours * (1 + rework) * on_demand_rate * (1 - discount)
    return od, sp


def forecast(month_to_date, day, days_in_month=31):
    return month_to_date / day * days_in_month


def create_budget(budgets, limit, threshold):
    budgets.create_budget(AccountId=ACCOUNT, Budget={
        'BudgetName': 'data-platform', 'BudgetLimit': {'Amount': str(limit), 'Unit': 'USD'},
        'TimeUnit': 'MONTHLY', 'BudgetType': 'COST'}, NotificationsWithSubscribers=[{
            'Notification': {'NotificationType': 'FORECASTED', 'ComparisonOperator': 'GREATER_THAN',
                             'Threshold': threshold, 'ThresholdType': 'PERCENTAGE'},
            'Subscribers': [{'SubscriptionType': 'EMAIL', 'Address': 'finops@example.com'}]}])
    b = budgets.describe_budgets(AccountId=ACCOUNT)['Budgets'][0]
    return float(b['BudgetLimit']['Amount'])
