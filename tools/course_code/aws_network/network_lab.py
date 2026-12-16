"""Module 11 lab: routes, S3 gateway endpoints, security groups and CIDR planning, on moto."""
from aws_local import clients, mock_aws
import network as N

DESTS = [('10.20.10.25', 'another private host'), ('198.51.100.7', 'S3 (demo range)'),
         ('203.0.113.9', 'a public API'), ('10.50.3.4', 'on-premises database')]


def show(table):
    for addr, label in DESTS:
        net, target = N.lookup(table, addr)
        print(f'   {label:<22} {addr:<13} -> {N.kind(target):<20} via {net}')


def main():
    with mock_aws():
        ec2, = clients('ec2')
        net = N.build(ec2)

        print('1. Private subnet routes before the S3 endpoint')
        show(N.routes(ec2, net['route_table']))

        endpoint = N.add_s3_endpoint(ec2, net)
        print(f'\n2. After adding gateway endpoint {endpoint.split("-")[0]}-… for S3')
        show(N.routes(ec2, net['route_table']))

        print('\n3. S3 traffic cost for Spark in the private subnet (assumption: NAT at USD 0.045/GB)')
        for tb in (5, 20, 100):
            print(f'   {tb:>3} TB a month through NAT: USD {N.nat_cost(tb):>8,.0f} processing;  through the endpoint: no processing charge')

        print('\n4. Security groups (rules referenced by group, not by address)')
        sg = net['sg']
        for src, dst, port in [('spark', 'redshift', 5439), ('bastion', 'redshift', 5439), ('spark', 'redshift', 22)]:
            verdict = 'allowed' if N.allowed(ec2, sg[src], sg[dst], port) else 'blocked'
            print(f'   {src:<8} -> {dst} port {port:<5} {verdict}')

    print('\n5. CIDR plan check')
    plan = {'prod VPC': '10.20.0.0/16', 'dev VPC': '10.21.0.0/16', 'analytics VPC': '10.22.0.0/16',
            'on-premises': '10.50.0.0/16', 'partner VPN': '10.21.128.0/17'}
    for name, cidr in plan.items():
        print(f'   {name:<14} {cidr}')
    print(f'   overlaps: {N.overlaps(plan) or "none"}')


if __name__ == '__main__':
    main()
