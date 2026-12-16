"""Module 11 case study lab: Calder Mutual's multi-account AWS data platform on moto: structure, SCP guardrails,
and a critical-path rollout plan."""
from aws_local import clients, mock_aws
import org as O

REQUESTS = [
    ('claims-lake-prod', 's3:CreateBucket', '*', 'eu-west-2'),
    ('claims-lake-prod', 's3:CreateBucket', '*', 'us-east-1'),
    ('claims-lake-prod', 'iam:CreateRole', '*', 'us-east-1'),
    ('claims-lake-dev', 'redshift:CreateCluster', '*', 'eu-west-2'),
    ('sandbox-data-sci', 'redshift:CreateCluster', '*', 'eu-west-2'),
    ('sandbox-data-sci', 'cloudtrail:StopLogging', '*', 'eu-west-2'),
    ('log-archive', 's3:DeleteObject', 'arn:aws:s3:::calder-log-archive/AWSLogs/1.json.gz', 'eu-west-2'),
    ('analytics-prod', 's3:PutAccountPublicAccessBlock', '*', 'eu-west-2'),
    ('analytics-prod', 'organizations:LeaveOrganization', '*', 'eu-west-2'),
]


def main():
    with mock_aws():
        org, = clients('organizations')
        ous, accounts = O.build(org)

        print('1. Organisation, read back from the Organizations API')
        for line in O.tree(org):
            print('   ' + line)

        print('\n2. What runs where')
        for path, accts in O.LAYOUT.items():
            for name, what in accts.items():
                print(f'   {name:<17} ({"/".join(path)}): {what}')

        print('\n3. Guardrails: SCPs evaluated from the root down to each account')
        for name, action, resource, region in REQUESTS:
            decision, why = O.decide(org, accounts[name], action, resource, region)
            print(f'   {decision:<5} {name:<17} {action:<34} {region:<9} {why}')

    print('\n4. Rollout plan (weeks are estimates)')
    start, finish, total, critical = O.schedule()
    for t in sorted(O.TASKS, key=lambda t: (start[t], t)):
        mark = ' *' if t in critical else ''
        weeks = f'{start[t] + 1}' if finish[t] == start[t] + 1 else f'{start[t] + 1}-{finish[t]}'
        print(f'   week {weeks:<5}  {t}{mark}')
    print(f'   total {total} weeks; * critical path: {" -> ".join(critical)}')


if __name__ == '__main__':
    main()
