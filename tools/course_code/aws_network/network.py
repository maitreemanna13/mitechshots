"""A data platform VPC built with boto3 against moto, with routing, security groups and CIDR checks evaluated in Python.

moto creates VPCs, subnets, route tables, NAT gateways, gateway endpoints and security groups, and returns them through
the API. It does not carry traffic, and its prefix lists have no address ranges. So:
- route lookup (longest prefix match) is done in Python on the route tables moto returns;
- the S3 prefix list is given an illustrative documentation range (198.51.100.0/24), not real S3 addresses;
- security group checks are done in Python on the rules moto returns.
Assumption for costs: NAT gateway data processing at USD 0.045 per GB (an illustrative list price; check the
pricing page for your Region). Gateway endpoints for S3 have no data processing charge (AWS documentation, 2026-12-16).
"""
import ipaddress

VPC_CIDR = '10.20.0.0/16'
S3_DEMO_RANGE = '198.51.100.0/24'  # stands in for the S3 prefix list's ranges
ONPREM_CIDR = '10.50.0.0/16'
NAT_PER_GB = 0.045


def build(ec2):
    vpc = ec2.create_vpc(CidrBlock=VPC_CIDR)['Vpc']['VpcId']
    public = ec2.create_subnet(VpcId=vpc, CidrBlock='10.20.0.0/24', AvailabilityZone='eu-west-2a')['Subnet']['SubnetId']
    private = ec2.create_subnet(VpcId=vpc, CidrBlock='10.20.10.0/24',
                                AvailabilityZone='eu-west-2a')['Subnet']['SubnetId']
    igw = ec2.create_internet_gateway()['InternetGateway']['InternetGatewayId']
    ec2.attach_internet_gateway(InternetGatewayId=igw, VpcId=vpc)
    nat = ec2.create_nat_gateway(SubnetId=public, AllocationId=ec2.allocate_address(Domain='vpc')['AllocationId'])
    nat = nat['NatGateway']['NatGatewayId']
    rt = ec2.create_route_table(VpcId=vpc)['RouteTable']['RouteTableId']
    ec2.associate_route_table(RouteTableId=rt, SubnetId=private)
    ec2.create_route(RouteTableId=rt, DestinationCidrBlock='0.0.0.0/0', NatGatewayId=nat)
    tgw = ec2.create_transit_gateway(Description='to on-premises')['TransitGateway']['TransitGatewayId']
    ec2.create_route(RouteTableId=rt, DestinationCidrBlock=ONPREM_CIDR, TransitGatewayId=tgw)
    sgs = {name: ec2.create_security_group(GroupName=name, Description=name, VpcId=vpc)['GroupId']
           for name in ('spark', 'redshift', 'bastion')}
    ec2.authorize_security_group_ingress(GroupId=sgs['redshift'], IpPermissions=[
        {'IpProtocol': 'tcp', 'FromPort': 5439, 'ToPort': 5439, 'UserIdGroupPairs': [{'GroupId': sgs['spark']}]}])
    return {'vpc': vpc, 'private': private, 'route_table': rt, 'nat': nat, 'tgw': tgw, 'sg': sgs}


def add_s3_endpoint(ec2, net):
    ep = ec2.create_vpc_endpoint(VpcId=net['vpc'], ServiceName='com.amazonaws.eu-west-2.s3',
                                 VpcEndpointType='Gateway', RouteTableIds=[net['route_table']])
    return ep['VpcEndpoint']['VpcEndpointId']


def routes(ec2, route_table):
    """(network, target) pairs read from moto. Prefix-list routes get the demo range."""
    out = []
    for r in ec2.describe_route_tables(RouteTableIds=[route_table])['RouteTables'][0]['Routes']:
        target = next(r[k] for k in ('NatGatewayId', 'TransitGatewayId', 'GatewayId') if k in r)
        dest = r.get('DestinationCidrBlock') or S3_DEMO_RANGE
        out.append((ipaddress.ip_network(dest), target))
    return out


def lookup(table, address):
    """Longest prefix match, as VPC routing does."""
    ip = ipaddress.ip_address(address)
    matches = [(net, target) for net, target in table if ip in net]
    return max(matches, key=lambda m: m[0].prefixlen) if matches else (None, 'blackhole')


def kind(target):
    return {'local': 'inside the VPC', 'nat': 'NAT gateway', 'vpce': 'S3 gateway endpoint',
            'tgw': 'transit gateway'}[target.split('-')[0]]


def allowed(ec2, src_group, dst_group, port):
    """Does dst_group's ingress allow src_group on this TCP port?"""
    sg = ec2.describe_security_groups(GroupIds=[dst_group])['SecurityGroups'][0]
    for p in sg['IpPermissions']:
        if p.get('IpProtocol') == 'tcp' and p['FromPort'] <= port <= p['ToPort']:
            if any(g['GroupId'] == src_group for g in p.get('UserIdGroupPairs', [])):
                return True
    return False


def nat_cost(tb_per_month):
    return tb_per_month * 1024 * NAT_PER_GB


def overlaps(cidrs):
    nets = {name: ipaddress.ip_network(c) for name, c in cidrs.items()}
    names = list(nets)
    return [(a, b) for i, a in enumerate(names) for b in names[i + 1:] if nets[a].overlaps(nets[b])]
