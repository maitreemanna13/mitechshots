"""Chapter: Cloud networking for data platforms: VPCs, endpoints, NAT, security groups and hybrid links (Module 11).

Original explanations, examples and diagrams. Tested code: tools/course_code/aws_network (boto3 against moto for EC2
networking; routing and security group checks evaluated in Python). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'cloud-networking',
    'title': 'Cloud Networking for Data Platforms: VPCs, Endpoints, NAT, Security Groups and Hybrid Links',
    'description': 'Private subnets, S3 gateway endpoints instead of NAT, security groups by reference, '
                   'CIDR planning and hybrid links for AWS data platforms.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10, boto3 1.34, moto 5.2.7. Behaviour checked against AWS documentation on 2026-12-16; prices are illustrative.',
    'lab_minutes': 40,
    'prerequisites': ['Cloud security: IAM, KMS and secrets (this module).'],
    'objectives': [
        'Lay out a VPC for a data platform with public and private subnets.',
        'Trace a packet\'s route by longest prefix match and see what an S3 gateway endpoint changes.',
        'Estimate the NAT cost of moving lake data and avoid it with endpoints.',
        'Write security group rules that reference groups, not addresses.',
        'Plan CIDR ranges that will not collide with on-premises and partner networks.',
    ],
    'why': '<p>Calder Mutual ran Spark in private subnets reading 20 TB a month from S3. The bill showed a large NAT gateway line nobody expected: all S3 traffic went out through NAT. Months later a partner VPN could not be connected because its address range overlapped the development VPC.</p>'
           '<p>The lab builds the network with boto3 against moto and evaluates routes in Python. Before the endpoint, S3 traffic matches the default route to NAT; after adding an S3 gateway endpoint, the endpoint\'s more specific route wins. At an illustrative USD 0.045 per GB, 20 TB a month through NAT costs about USD 922 in processing alone; the gateway endpoint has no processing charge. A CIDR check finds the partner VPN overlapping the development VPC before anyone signs the contract.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'Network Engineer'],
    'outcomes': ['A VPC layout.', 'An endpoint plan.', 'A CIDR plan.'],
    'concepts': {
        'simple': ul(
            '<strong>VPC</strong>: your private network in a Region, split into subnets in Availability Zones.',
            '<strong>Public and private subnets</strong>: public subnets route to an internet gateway; private ones do not, so data services live there.',
            '<strong>NAT gateway</strong>: lets private resources start connections to the internet; charged per hour and per GB processed.',
            '<strong>VPC endpoints</strong>: private paths to AWS services. Gateway endpoints (S3, DynamoDB) are route-table entries; interface endpoints (PrivateLink) are network interfaces.',
            '<strong>Security groups</strong>: stateful firewalls attached to resources.'),
        'intermediate': '''
<p><strong>Routing is longest prefix match.</strong> A route table maps destinations to targets: the VPC range to <code>local</code>, <code>0.0.0.0/0</code> to NAT, on-premises ranges to a transit gateway or virtual private gateway. The most specific matching route wins. A gateway endpoint adds a route for the S3 prefix list, which is more specific than <code>0.0.0.0/0</code>, so S3 traffic leaves NAT for the endpoint with no change to the application.</p>
<p><strong>Cost of the wrong path.</strong> NAT charges per GB processed. In the lab, 5, 20 and 100 TB a month cost about USD 230, 922 and 4,608 at an assumed USD 0.045 per GB. Gateway endpoints for S3 and DynamoDB have no endpoint charge. Interface endpoints for other services charge per hour and per GB, usually still less than NAT for heavy traffic.</p>
<p><strong>Security groups reference groups.</strong> Allow Redshift port 5439 from the <code>spark</code> group rather than from a subnet range; new Spark nodes are allowed automatically and nothing else is. The lab allows spark on 5439 and blocks the bastion and port 22.</p>''',
        'advanced': '''
<p><strong>Endpoint policies against exfiltration.</strong> An endpoint policy can allow only your organisation\'s buckets, and a bucket policy can require <code>aws:SourceVpce</code> (requests through your endpoint). Together they stop data leaving to a personal bucket and stop your bucket being read from outside your network.</p>
<p><strong>Cross-AZ traffic costs.</strong> Data between Availability Zones is charged in each direction. Keep chatty clusters (Spark shuffles, Kafka replicas) aware of AZ placement, and weigh that against resilience.</p>
<p><strong>Security groups versus network ACLs.</strong> Security groups are stateful and allow-only; network ACLs are stateless, subnet-level and support deny rules. Use security groups for application rules and ACLs sparingly for coarse blocks.</p>''',
        'architect': '''
<p><strong>Plan addresses once.</strong> Allocate non-overlapping ranges per environment and account from an address plan (Amazon VPC IP Address Manager helps), leaving room for growth and for on-premises and partner ranges. Overlaps block peering, transit gateway routing and VPNs, and are painful to fix later.</p>
<p><strong>Hub and spoke.</strong> Transit Gateway connects many VPCs and on-premises links through one hub with route tables per segment. Direct Connect gives private, consistent bandwidth to data centres; Site-to-Site VPN is quicker to set up and a common backup.</p>
<p><strong>Private by default.</strong> Data stores in private subnets, managed services with private endpoints (Redshift, MWAA, OpenSearch), endpoints for S3 and DynamoDB, and the internet reached only through controlled egress.</p>
<p><strong>DNS matters.</strong> Interface endpoints and hybrid setups rely on private DNS and Route 53 Resolver rules; test name resolution from every network that must reach the platform.</p>''',
    },
    'diagrams': [
        {'id': 'vpc', 'title': 'A data platform VPC',
         'caption': 'From the lab: one private route table with local, NAT, transit gateway and S3 endpoint routes.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="vp-t vp-d" class="dg">
<title id="vp-t">VPC layout</title>
<desc id="vp-d">A VPC 10.20.0.0/16 has a public subnet with a NAT gateway and a private subnet with Spark and Redshift. The private route table sends 10.20.0.0/16 locally, the S3 prefix list to a gateway endpoint, 10.50.0.0/16 to a transit gateway towards on-premises, and everything else to NAT and the internet gateway.</desc>
<rect class="dg-box" x="10" y="10" width="440" height="210" rx="8"/><text class="dg-mut" x="20" y="30">VPC 10.20.0.0/16</text>
<rect class="dg-box" x="30" y="44" width="180" height="60" rx="6"/><text class="dg-txt" x="40" y="66">public 10.20.0.0/24</text><text class="dg-mut" x="40" y="86">NAT gateway</text>
<rect class="dg-acc" x="30" y="120" width="400" height="86" rx="6"/><text class="dg-txt" x="40" y="142">private 10.20.10.0/24: Spark, Redshift</text>
<g class="dg-mut"><text x="40" y="162">10.20.0.0/16 → local</text><text x="40" y="178">S3 prefix list → gateway endpoint</text><text x="40" y="194">10.50.0.0/16 → transit gateway · 0.0.0.0/0 → NAT</text></g>
<rect class="dg-box" x="480" y="44" width="150" height="40" rx="6"/><rect class="dg-acc" x="480" y="110" width="150" height="40" rx="6"/><rect class="dg-box" x="480" y="170" width="150" height="40" rx="6"/>
<g class="dg-txt"><text x="490" y="69">internet</text><text x="490" y="135">Amazon S3</text><text x="490" y="195">on-premises</text></g>
<g class="dg-line"><line x1="210" y1="74" x2="480" y2="64"/><line x1="430" y1="150" x2="480" y2="130"/><line x1="430" y1="190" x2="480" y2="190"/></g></svg>'''},
        {'id': 'nat', 'title': 'S3 traffic: NAT or endpoint',
         'caption': 'From the lab, at an assumed USD 0.045 per GB processed by NAT.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="nt-t nt-d" class="dg">
<title id="nt-t">NAT processing cost by monthly volume</title>
<desc id="nt-d">Monthly NAT processing cost for S3 traffic: 5 TB about 230 dollars, 20 TB about 922 dollars, 100 TB about 4,608 dollars. The gateway endpoint has no processing charge.</desc>
<g class="dg-mut"><text x="10" y="40">5 TB</text><text x="10" y="80">20 TB</text><text x="10" y="120">100 TB</text></g>
<rect class="dg-warn" x="80" y="26" width="23" height="20" rx="2"/><rect class="dg-warn" x="80" y="66" width="90" height="20" rx="2"/><rect class="dg-warn" x="80" y="106" width="450" height="20" rx="2"/>
<g class="dg-txt"><text x="110" y="41">USD 230</text><text x="178" y="81">USD 922</text><text x="538" y="121">USD 4,608</text></g>
<text class="dg-mut" x="10" y="156">through the S3 gateway endpoint: no processing charge</text></svg>'''},
    ],
    'lab': {
        'goal': 'Build a VPC with boto3 against moto, trace routes before and after an S3 endpoint, check security groups and a CIDR plan.',
        'setup': '<p>Python 3.10 or later and <code>pip install "moto[ec2]==5.2.7" boto3</code>. No AWS account is used. moto creates the resources but carries no traffic and gives prefix lists no addresses, so routes are evaluated in Python and the S3 prefix list stands in as the documentation range 198.51.100.0/24.</p>',
        'steps': [
            '<strong>Run</strong> <code>python network_lab.py</code>. Why does adding the endpoint change only the S3 line?',
            '<strong>Add</strong> a DynamoDB gateway endpoint and a route check for it.',
            '<strong>Change</strong> the NAT price to your Region\'s list price and recompute.',
            '<strong>Allow</strong> the bastion to reach Redshift on 5439 by group reference, then explain why a CIDR rule would be worse.',
            '<strong>Fix</strong> the CIDR plan so nothing overlaps and there is room for three more VPCs.',
            '<strong>Write</strong> an endpoint policy that allows only buckets in your organisation.',
        ],
        'code': [
            tested('network.py: build, routes, groups and CIDRs', 'aws_network/network.py'),
            tested('aws_local.py: boto3 against moto', 'aws_network/aws_local.py'),
            tested('network_lab.py', 'aws_network/network_lab.py', 'aws_network/network_lab'),
            tested('test_network.py', 'aws_network/test_network.py'),
        ],
        'verify': ul('S3 via NAT before, via endpoint after.', 'About USD 922 a month for 20 TB through NAT.', 'spark allowed on 5439; bastion and port 22 blocked.', 'dev VPC and partner VPN overlap.'),
        'extend': ul('Add a second Availability Zone and estimate cross-AZ shuffle costs.', 'Model a transit gateway route table with separate production and development segments.'),
    },
    'scenarios': [
        {'id': 'sc-nat', 'title': 'The NAT bill for S3 reads', 'industry': 'Insurance', 'kind': 'Cost', 'context': 'Spark in private subnets read the lake.', 'architecture': 'Default route to NAT; no endpoints.', 'volume': '20 TB a month.',
         'problem': 'Unexpected NAT processing charges.', 'symptoms': ul('NAT bytes tracking Spark reads.'), 'impact': 'About USD 922 a month at the assumed price, growing.',
         'investigation': ol('VPC flow logs showed S3 addresses through NAT.'), 'root_cause': 'No S3 gateway endpoint.', 'mitigation': 'None needed beyond the fix.',
         'solution': 'S3 and DynamoDB gateway endpoints on private route tables; endpoint policy limiting buckets.',
         'steps': ol('Add endpoints.', 'Confirm routes.', 'Watch NAT bytes fall.'), 'code': snippet('Gateway endpoint (illustrative CLI)', '''aws ec2 create-vpc-endpoint --vpc-id vpc-0abc \\
  --service-name com.amazonaws.eu-west-2.s3 \\
  --vpc-endpoint-type Gateway --route-table-ids rtb-0priv''', 'bash', 'untested'),
         'alternatives': ul('Interface endpoint for S3 when on-premises needs private access.'), 'tradeoffs': 'Endpoint policies to maintain.', 'validation': 'Route check and NAT metrics.', 'monitoring': 'NAT BytesOutToDestination.',
         'interview': '"Never pay NAT to read your own lake."'},
        {'id': 'sc-cidr', 'title': 'The partner VPN that overlapped', 'industry': 'Insurance', 'kind': 'Address plan', 'context': 'A partner needed a VPN to the analytics VPC.', 'architecture': 'VPCs allocated ad hoc.', 'volume': 'Five networks.',
         'problem': 'The partner range overlapped the development VPC.', 'symptoms': ul('Routing conflicts.'), 'impact': 'Delayed integration.',
         'investigation': ol('Listed all CIDRs.'), 'root_cause': 'No address plan.', 'mitigation': 'NAT between networks as a stopgap.',
         'solution': 'Central address plan (IPAM); new VPCs allocated from pools; overlap checks before connections.',
         'steps': ol('Inventory.', 'Define pools.', 'Re-address dev.'), 'code': snippet('Check', '''overlaps({"dev VPC": "10.21.0.0/16", "partner VPN": "10.21.128.0/17"})
# [('dev VPC', 'partner VPN')]''', 'python'),
         'alternatives': ul('PrivateLink to expose one service without routing.'), 'tradeoffs': 'Re-addressing work.', 'validation': 'No overlaps.', 'monitoring': 'IPAM compliance.',
         'interview': '"Plan addresses before the first VPC."'},
        {'id': 'sc-sg', 'title': 'The warehouse open to the office range', 'industry': 'Retail', 'kind': 'Access', 'context': 'Redshift allowed a wide office CIDR.', 'architecture': 'CIDR-based rules.', 'volume': 'Illustrative.',
         'problem': 'Any machine in the range could reach the database port.', 'symptoms': ul('Connections from unknown hosts.'), 'impact': 'Larger attack surface.',
         'investigation': ol('Reviewed ingress rules.'), 'root_cause': 'Address-based rules.', 'mitigation': 'Narrowed the range.',
         'solution': 'Rules by security group reference; people connect through a managed query service or a bastion group.',
         'steps': ol('Replace CIDR rules.', 'Audit regularly.'), 'code': snippet('Group reference', '''IpPermissions=[{"IpProtocol": "tcp", "FromPort": 5439, "ToPort": 5439,
                "UserIdGroupPairs": [{"GroupId": spark_sg}]}]''', 'python'),
         'alternatives': ul('Redshift Data API without network access.'), 'tradeoffs': 'Group design needed.', 'validation': 'Connection tests.', 'monitoring': 'Config rules for open ports.',
         'interview': '"Allow groups, not addresses."'},
    ],
    'questions': [
        Q(1, 'E', 'private', 'Conceptual', 'Why put data services in private subnets?', 'Exposure.', 'They have no route from the internet; access is only through controlled paths.', 'Private by default.', 'Public with firewalls.', 'Public databases.', 'No inbound internet.'),
        Q(2, 'E', 'gw', 'Multiple choice', 'Which services have gateway endpoints?', 'Two.', 'Amazon S3 and DynamoDB.', 'Free private path.', 'Interface endpoints.', 'Assuming all.', 'S3 and DynamoDB.', '#concepts',
          options=['S3 and DynamoDB', 'All AWS services', 'Redshift and RDS', 'None'], answer=0),
        Q(3, 'E', 'lpm', 'Conceptual', 'Which route wins when several match?', 'Specific.', 'The longest prefix (most specific).', 'Routing rule.', 'Route priority.', 'First listed.', 'Longest prefix.'),
        Q(4, 'E', 'sg', 'Conceptual', 'Security groups versus network ACLs?', 'State.', 'Security groups are stateful, allow-only, per resource; ACLs are stateless, per subnet, with allow and deny.', 'Layering.', 'Only one.', 'Mixing roles.', 'Stateful vs stateless.'),
        Q(5, 'I', 'route', 'Scenario', 'A private table has 10.20.0.0/16 local, 0.0.0.0/0 NAT and 10.50.0.0/16 transit gateway. Where does 10.50.3.4 go?', 'Match.', 'Transit gateway: /16 is more specific than /0.', 'Longest prefix.', 'Static routes.', 'Defaulting to NAT.', 'Transit gateway.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a longest prefix match lookup over (network, target) pairs.', 'ipaddress.', "def lookup(table, address):\n    ip = ipaddress.ip_address(address)\n    matches = [(n, t) for n, t in table if ip in n]\n    return max(matches, key=lambda m: m[0].prefixlen) if matches else (None, 'blackhole')", 'Routing logic.', 'Radix trees.', 'First match.', 'Max prefix length.', '#lab',
          output='S3 demo address -> endpoint after it is added.'),
        Q(7, 'I', 'cost', 'Scenario', 'Estimate NAT processing for 20 TB a month at USD 0.045 per GB.', 'Multiply.', '20 × 1,024 × 0.045 ≈ USD 922 a month, plus hourly charges.', 'Data paths cost.', 'Endpoints.', 'Ignoring NAT.', 'About USD 922.', '#lab'),
        Q(8, 'I', 'exfil', 'Configuration', 'How do you stop data being copied to a personal bucket from your VPC?', 'Endpoint policy.', 'An endpoint policy allowing only organisation buckets (for example via aws:ResourceOrgID) plus egress controls.', 'Data perimeter.', 'Proxy filtering.', 'Trusting IAM alone.', 'Endpoint policy.', '#concepts'),
        Q(9, 'A', 'interface', 'Technology selection', 'Gateway or interface endpoint for S3 when on-premises servers must reach S3 privately?', 'Reachability.', 'Interface endpoint: reachable over Direct Connect or VPN; gateway endpoints only serve the VPC\'s route tables.', 'Hybrid access.', 'Proxy in the VPC.', 'Gateway for on-premises.', 'Interface.', '#concepts'),
        Q(10, 'A', 'az', 'Scenario', 'A Spark cluster spread over three AZs has a high data transfer bill. Why?', 'Cross-AZ.', 'Shuffle traffic between AZs is charged each way; place clusters in one AZ when resilience allows, or accept the cost.', 'Placement.', 'Fewer shuffles.', 'Ignoring transfer.', 'Cross-AZ charges.', '#concepts'),
        Q(11, 'A', 'tgw', 'Architecture design', 'Connect 20 VPCs and a data centre.', 'Hub.', 'Transit Gateway with route tables per segment; Direct Connect with VPN backup; non-overlapping CIDRs.', 'Scalable connectivity.', 'Full mesh peering.', 'Peering everything.', 'Transit Gateway.', '#concepts'),
        Q(12, 'A', 'sourcevpce', 'Configuration', 'How do you make a bucket readable only through your endpoint?', 'Condition.', 'Bucket policy deny unless aws:SourceVpce equals your endpoint (with care for admin access).', 'Perimeter.', 'aws:SourceVpc.', 'Locking out admins.', 'aws:SourceVpce.', '#concepts'),
        Q(13, 'X', 'perimeter', 'Open-ended', 'Design a data perimeter for an AWS lake.', 'Identity, resource, network.', 'Only trusted identities (org conditions), only trusted resources (endpoint policies), only expected networks (SourceVpce), plus SCPs and monitoring.', 'Three axes.', 'Network only.', 'IAM only.', 'Identities, resources, networks.', '#concepts'),
        Q(14, 'X', 'ipam', 'Open-ended', 'How do you plan addresses for a growing organisation?', 'Pools.', 'A central plan with pools per Region and environment, sized for growth, excluding on-premises and partner ranges, enforced through IPAM.', 'No overlaps.', 'Spreadsheets.', 'Ad hoc VPCs.', 'Central pools.', '#lab'),
        Q(15, 'X', 'design', 'Architecture design', 'Design Calder Mutual\'s network for the data platform.', 'Complete.', 'Per-account VPCs from an IPAM plan; private subnets; S3 and DynamoDB gateway endpoints; interface endpoints for other services; group-referenced security groups; Transit Gateway with Direct Connect and VPN backup; endpoint and bucket policies; flow logs.', 'End to end.', 'One flat VPC.', 'NAT for everything.', 'Private, endpoints, planned.', '#lab'),
    ],
    'mistakes': [
        M('S3 through NAT', 'Default route.', 'Large NAT bills.', 'Gateway endpoints.', 'Tiny volumes.'),
        M('Ad hoc CIDRs', 'Quick start.', 'Overlaps block links.', 'Address plan.', 'Isolated sandboxes.'),
        M('CIDR-based database rules', 'Familiar.', 'Wide exposure.', 'Group references.', 'External partners.'),
        M('Ignoring cross-AZ traffic', 'Resilience first.', 'Transfer costs.', 'Measure and place.', 'Critical HA.')],
    'decision': {'intro': 'Which network component for which need?', 'rows': [
        ('Private S3 or DynamoDB access', 'Gateway endpoint', 'No processing charge.'),
        ('Private access to other services', 'Interface endpoint', 'PrivateLink.'),
        ('Outbound internet', 'NAT gateway', 'Controlled egress.'),
        ('Many VPCs and on-premises', 'Transit Gateway', 'Hub and spoke.'),
        ('Dedicated data centre link', 'Direct Connect', 'Consistent bandwidth.')]},
    'assessment': {
        'quiz': [
            Z('Before', 'Path for S3 before the endpoint?', ['NAT gateway', 'Endpoint', 'Transit gateway', 'Local'], 'Default route.'),
            Z('After', 'Why does the endpoint win?', ['More specific route', 'It is newer', 'Priority field', 'DNS'], 'Longest prefix.'),
            Z('Cost', 'NAT processing for 20 TB at USD 0.045/GB?', ['About USD 922', 'About USD 90', 'About USD 9,216', 'Zero'], 'From the lab.'),
            Z('SG', 'Which flow is allowed?', ['spark → redshift 5439', 'bastion → redshift 5439', 'spark → redshift 22', 'None'], 'Group reference.'),
            Z('Overlap', 'Which ranges overlap?', ['dev VPC and partner VPN', 'prod and dev', 'on-premises and prod', 'None'], 'From the lab.'),
            Z('Stub', 'In the lab, what stands in for the S3 prefix list\'s addresses?', ['198.51.100.0/24, a documentation range', 'Real S3 ranges', '0.0.0.0/0', '10.20.0.0/16'], 'moto gives prefix lists no ranges.')],
        'assignment': '<p>For a data platform you know, draw the VPC layout, list every route in the private route tables, prove with the lab that lake traffic avoids NAT, write security group rules by reference for three services, and produce a CIDR plan with an overlap check.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: layout 2, routes 3, groups 2, CIDR plan 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Private subnets for data.', 'Longest prefix match.', 'Gateway endpoints for S3 and DynamoDB.', 'NAT charges per GB.', 'Security groups by reference.', 'Plan CIDRs centrally.'],
        'terms': [('NAT gateway', 'Managed outbound address translation.'), ('Gateway endpoint', 'Route-table path to S3 or DynamoDB.'), ('Interface endpoint', 'PrivateLink network interface for a service.'), ('Transit Gateway', 'Regional network hub.'), ('IPAM', 'VPC IP Address Manager.')],
        'configs': [('VpcEndpointType', 'create_vpc_endpoint', 'Gateway or Interface'), ('UserIdGroupPairs', 'security group rule', 'Reference a group'), ('aws:SourceVpce', 'bucket policy', 'Restrict to endpoint')],
        'practices': ['Endpoints before NAT.', 'Flow logs on.', 'Overlap checks before links.', 'Private endpoints for managed services.'],
        'talking': ['Never pay NAT to read your own lake.', 'Allow groups, not addresses.', 'Plan addresses before the first VPC.']},
    'references': [
        {'title': 'Amazon VPC: gateway endpoints', 'url': 'https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html', 'version': 'current', 'note': 'S3 and DynamoDB.'},
        {'title': 'Amazon VPC: route tables and route priority', 'url': 'https://docs.aws.amazon.com/vpc/latest/userguide/VPC_Route_Tables.html', 'version': 'current', 'note': 'Longest prefix match.'},
        {'title': 'Amazon VPC pricing (NAT gateway)', 'url': 'https://aws.amazon.com/vpc/pricing/', 'version': 'current', 'note': 'Check rates for your Region.'},
        {'title': 'Amazon VPC: security groups', 'url': 'https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html', 'version': 'current', 'note': 'Rules and references.'},
        {'title': 'AWS Transit Gateway', 'url': 'https://docs.aws.amazon.com/vpc/latest/tgw/what-is-transit-gateway.html', 'version': 'current', 'note': 'Hub and spoke.'},
        {'title': 'Building a data perimeter on AWS', 'url': 'https://docs.aws.amazon.com/whitepapers/latest/building-a-data-perimeter-on-aws/building-a-data-perimeter-on-aws.html', 'version': 'current', 'note': 'Identity, resource and network controls.'}],
}
