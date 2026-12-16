"""Chapter: Case study: a secure multi-account AWS data platform (Module 11).

Original case study, explanations and diagrams. Tested code: tools/course_code/aws_org (boto3 against moto for AWS
Organizations; SCP evaluation and rollout planning in Python). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'multi-account-aws-case-study',
    'title': 'Case Study: A Secure Multi-Account AWS Data Platform for Calder Mutual',
    'description': 'Bringing Module 11 together: account structure, SCP guardrails, data flows across accounts, '
                   'governance, cost and a critical-path rollout plan.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10, boto3 1.34, moto 5.2.7. Behaviour checked against AWS documentation on 2026-12-16.',
    'lab_minutes': 60,
    'prerequisites': ['All earlier chapters of Module 11.'],
    'objectives': [
        'Design an account and OU structure that separates security, network, workloads and experiments.',
        'Write SCP guardrails and prove what they allow and deny in each account.',
        'Trace data from operational databases and streams to governed analytics across accounts.',
        'Combine the module\'s controls for security, cost and resilience into one design.',
        'Plan the rollout and find its critical path.',
    ],
    'why': '<p>Calder Mutual began with one AWS account holding everything: production data, experiments, logs and the network. A data scientist\'s test could reach production buckets, a misconfigured job could stop the audit trail, and the bill had no structure. The board asked for a platform that is secure by construction and can scale to new domains.</p>'
           '<p>This case study builds the target in moto: six OUs (four at the top level) and seven accounts, read back from the Organizations API, with SCPs evaluated along each account\'s path. Production can create buckets in London but not in us-east-1, while global IAM still works. The sandbox cannot create Redshift clusters, nobody can stop CloudTrail, the log archive refuses deletes, and no account can leave the organisation. The rollout takes 14 weeks on a critical path that runs from the organisation through the network, the lake, streaming and a DR game day.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'Head of Data', 'Security Architect'],
    'outcomes': ['An account structure.', 'A guardrail set with tests.', 'A rollout plan.'],
    'concepts': {
        'simple': ul(
            '<strong>Accounts as boundaries</strong>: separate accounts limit the blast radius of mistakes and attacks, and split cost cleanly.',
            '<strong>OUs</strong>: groups of accounts (Security, Infrastructure, Workloads, Sandbox) that share guardrails.',
            '<strong>Management account</strong>: runs the organisation and billing only; no workloads, because SCPs do not restrict it.',
            '<strong>Landing zone</strong>: the baseline (accounts, guardrails, logging, identity) that AWS Control Tower can set up and govern.',
            '<strong>IAM Identity Center</strong>: single sign-on for people into the accounts they need, with permission sets.'),
        'intermediate': '''
<p><strong>The layout.</strong> Security OU: a log archive account (organisation CloudTrail, Config and access logs under Object Lock) and a security tooling account (GuardDuty, Security Hub, audit queries). Infrastructure OU: a network account (Transit Gateway, S3 and DynamoDB endpoints, controlled egress, DNS). Workloads OU, split Prod and NonProd: the claims lake account (S3, Glue Data Catalog, Lake Formation, KMS keys, Kinesis, Spark) and an analytics account (Redshift Serverless, Athena workgroups, BI); development uses synthetic data. Sandbox OU: experiments with budgets and tighter limits.</p>
<p><strong>Guardrails at the root.</strong> Deny leaving the organisation, deny actions outside eu-west-2 except global services (NotAction for IAM, Organizations, STS, Route 53 and others), and deny stopping or deleting CloudTrail. OU-level SCPs add more: the log archive refuses object deletes and policy changes; workloads cannot turn off S3 Block Public Access; the sandbox cannot buy commitments or create provisioned warehouses. The lab evaluates nine requests against this set.</p>''',
        'advanced': '''
<p><strong>Data flows across accounts.</strong> Aurora (claims app) streams changes with DMS, and claim events arrive through Kinesis (aws-streaming-orchestration), both landing in the lake account\'s bronze zone with idempotent processing. Spark builds silver and gold Iceberg tables. Lake Formation tags in the lake account (lake-formation-governance) are shared to the analytics account, which grants its own roles locally. Analysts sign in through Identity Center and query with Athena or Redshift Serverless; the BI engine was chosen with a matrix and a cost check (cloud-decision-matrices).</p>
<p><strong>Controls from each chapter.</strong> Scoped roles, TLS and KMS bucket policies, and envelope encryption (security); private subnets, gateway endpoints and no NAT for lake traffic (networking); freshness SLOs, M-of-N alarms and PII access audit (observability); tags, showback, commitment to the floor and forecast budgets (FinOps); versioning, Object Lock and tiered DR (resilience).</p>
<p><strong>Test the guardrails.</strong> SCPs are code: keep them in version control, test decisions as the lab does (or with the IAM policy simulator in a sandbox organisation), and roll them out to the Sandbox OU before Workloads.</p>''',
        'architect': '''
<p><strong>Accounts per domain as the platform grows.</strong> Each new domain (policies, payments) gets its own lake account in the Workloads OU, sharing through Lake Formation; the catalog and tags stay consistent through the governance ontology. This is the AWS shape of a data mesh with a central platform team.</p>
<p><strong>Plan by critical path.</strong> In the lab the 14-week plan is driven by the organisation, network, lake account, streaming and the DR game day; FinOps and identity have slack. Put the best people on the critical path, and start long-lead items (network approvals, Direct Connect) early.</p>
<p><strong>Risks to manage.</strong> SCPs that block global services; a single shared KMS key; analytics reading production directly instead of through shares; sandbox data that is real; and unowned costs. Each has a control earlier in this module.</p>
<p><strong>Review cadence.</strong> Quarterly Well-Architected follow-ups, game days and access reviews; monthly showback; yearly mapping to other clouds for the exit plan.</p>''',
    },
    'diagrams': [
        {'id': 'accounts', 'title': 'Calder Mutual\'s organisation',
         'caption': 'From the lab: OUs, accounts and what runs where.',
         'svg': '''<svg viewBox="0 0 640 250" role="img" aria-labelledby="ac-t ac-d" class="dg">
<title id="ac-t">Account structure</title>
<desc id="ac-d">The root holds the management account and four OUs. Security contains log-archive and security-tooling. Infrastructure contains network. Workloads contains Prod with claims-lake-prod and analytics-prod, and NonProd with claims-lake-dev. Sandbox contains sandbox-data-sci. Root SCPs deny leaving, other Regions except global services, and stopping CloudTrail.</desc>
<rect class="dg-acc" x="230" y="10" width="180" height="36" rx="6"/><text class="dg-txt" x="240" y="33">root (SCPs: leave, Region, trail)</text>
<rect class="dg-box" x="10" y="70" width="140" height="80" rx="6"/><rect class="dg-box" x="165" y="70" width="140" height="80" rx="6"/><rect class="dg-box" x="320" y="70" width="170" height="160" rx="6"/><rect class="dg-warn" x="505" y="70" width="125" height="80" rx="6"/>
<g class="dg-line"><line x1="320" y1="46" x2="80" y2="70"/><line x1="320" y1="46" x2="235" y2="70"/><line x1="320" y1="46" x2="405" y2="70"/><line x1="320" y1="46" x2="567" y2="70"/></g>
<g class="dg-txt"><text x="20" y="92">Security</text><text x="175" y="92">Infrastructure</text><text x="330" y="92">Workloads</text><text x="515" y="92">Sandbox</text></g>
<g class="dg-mut"><text x="20" y="114">log-archive</text><text x="20" y="132">security-tooling</text><text x="175" y="114">network</text>
<text x="330" y="114">Prod: claims-lake-prod</text><text x="330" y="132">Prod: analytics-prod</text><text x="330" y="156">NonProd: claims-lake-dev</text><text x="330" y="190">no public S3 changes</text>
<text x="515" y="114">sandbox-data-sci</text><text x="515" y="132">no warehouses</text><text x="20" y="168">no deletes in archive</text></g></svg>'''},
        {'id': 'flow', 'title': 'Data flow across accounts',
         'caption': 'Operational data to governed analytics, with each module chapter\'s controls.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="fl-t fl-d" class="dg">
<title id="fl-t">Cross-account data flow</title>
<desc id="fl-d">Aurora changes through DMS and claim events through Kinesis land in the claims lake account, which builds Iceberg tables governed by Lake Formation. Tables are shared to the analytics account, where Athena and Redshift Serverless serve BI. Logs from all accounts go to the log archive; traffic uses the network account's endpoints.</desc>
<rect class="dg-box" x="10" y="40" width="130" height="60" rx="6"/><rect class="dg-acc" x="200" y="40" width="190" height="60" rx="6"/><rect class="dg-box" x="450" y="40" width="180" height="60" rx="6"/>
<g class="dg-line"><line x1="140" y1="70" x2="200" y2="70"/><line x1="390" y1="70" x2="450" y2="70"/></g>
<g class="dg-txt"><text x="20" y="64">Aurora + events</text><text x="210" y="64">claims-lake-prod</text><text x="460" y="64">analytics-prod</text></g>
<g class="dg-mut"><text x="20" y="84">DMS, Kinesis</text><text x="210" y="84">Iceberg, LF tags, KMS</text><text x="460" y="84">Athena, Redshift, BI</text>
<text x="150" y="60">CDC</text><text x="396" y="60">LF share</text>
<text x="10" y="140">all accounts → log-archive (CloudTrail, Object Lock) · network account → endpoints, no NAT for lake traffic</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Build the organisation in moto, evaluate SCP guardrails per account, and plan the rollout by critical path.',
        'setup': '<p>Python 3.10 or later and <code>pip install "moto[organizations]==5.2.7" boto3</code>. No AWS account is used. moto creates the organisation, OUs, accounts and SCP attachments (it names the management account "master"), but does not evaluate SCPs, so <code>org.py</code> does, following AWS\'s documented rules for the operators used.</p>',
        'steps': [
            '<strong>Run</strong> <code>python org_lab.py</code>. For each DENY, which OU level stopped it?',
            '<strong>Add</strong> a policies-domain lake account in Workloads/Prod and test that the same guardrails apply.',
            '<strong>Remove</strong> <code>sts:*</code> from the global exemptions and explain what breaks.',
            '<strong>Add</strong> an SCP to NonProd denying KMS key deletion, and test it.',
            '<strong>Shorten</strong> the network task to 2 weeks. What is the new critical path and total?',
            '<strong>Write</strong> the one-page architecture summary for the board: accounts, flows, controls, cost, plan.',
        ],
        'code': [
            tested('org.py: organisation, SCP evaluation and schedule', 'aws_org/org.py'),
            tested('aws_local.py: boto3 against moto', 'aws_org/aws_local.py'),
            tested('org_lab.py', 'aws_org/org_lab.py', 'aws_org/org_lab'),
            tested('test_org.py', 'aws_org/test_org.py'),
        ],
        'verify': ul('Six OUs (Workloads has Prod and NonProd) and seven accounts plus management.', 'us-east-1 bucket denied; IAM in us-east-1 allowed.', 'Sandbox Redshift, StopLogging, archive delete, public-access change and leaving all denied.', '14 weeks; critical path through network, lake, streaming and DR.'),
        'extend': ul('Model Lake Formation sharing from the lake account to analytics with the governance lab\'s tags.', 'Add per-account budgets and a showback rollup from the cost lab.'),
    },
    'scenarios': [
        {'id': 'sc-single', 'title': 'From one account to many', 'industry': 'Insurance', 'kind': 'Landing zone', 'context': 'Everything in one AWS account.', 'architecture': 'Shared roles and buckets.', 'volume': 'Production and experiments mixed.',
         'problem': 'Experiments could touch production; audit could be stopped.', 'symptoms': ul('Broad roles; no separation.'), 'impact': 'Security and audit risk.',
         'investigation': ol('Mapped who could do what.'), 'root_cause': 'No account boundaries.', 'mitigation': 'Tightened roles.',
         'solution': 'Organisation with Security, Infrastructure, Workloads and Sandbox OUs; SCP guardrails; Identity Center; migration account by account.',
         'steps': ol('Build the landing zone.', 'Move logging first.', 'Move workloads.'), 'code': snippet('Guardrail check', '''decide(org, accounts["sandbox-data-sci"], "cloudtrail:StopLogging")
# ('DENY', 'protect-audit')''', 'python'),
         'alternatives': ul('AWS Control Tower to manage the landing zone.'), 'tradeoffs': 'More accounts to operate.', 'validation': 'Guardrail tests.', 'monitoring': 'Config and Security Hub.',
         'interview': '"Accounts are the strongest boundary AWS gives you."'},
        {'id': 'sc-scp', 'title': 'The Region lock that broke IAM', 'industry': 'Insurance', 'kind': 'Guardrails', 'context': 'A Region-deny SCP without exemptions.', 'architecture': 'Root SCP.', 'volume': 'All accounts.',
         'problem': 'IAM and STS calls failed.', 'symptoms': ul('Deployments failing on role creation.'), 'impact': 'Blocked releases.',
         'investigation': ol('Evaluated requests against the SCP.'), 'root_cause': 'Global services resolve to us-east-1.', 'mitigation': 'Detached the SCP.',
         'solution': 'NotAction exemptions for global services; tests per account; rollout to Sandbox first.',
         'steps': ol('Add exemptions.', 'Test.', 'Stage rollout.'), 'code': snippet('Region lock', '''{"Effect": "Deny", "NotAction": ["iam:*", "organizations:*", "sts:*", "support:*"],
 "Resource": "*",
 "Condition": {"StringNotEquals": {"aws:RequestedRegion": ["eu-west-2"]}}}''', 'json', 'untested'),
         'alternatives': ul('Control Tower Region deny control.'), 'tradeoffs': 'Exemption list to maintain.', 'validation': 'IAM in us-east-1 allowed in tests.', 'monitoring': 'Access denied errors.',
         'interview': '"Test guardrails like code."'},
        {'id': 'sc-plan', 'title': 'The plan that ignored the critical path', 'industry': 'Retail', 'kind': 'Delivery', 'context': 'Teams started analytics before the network was ready.', 'architecture': 'Multi-account rollout.', 'volume': '12 work items.',
         'problem': 'Work blocked waiting for endpoints and the lake.', 'symptoms': ul('Idle teams; slipping dates.'), 'impact': 'Delayed go-live.',
         'investigation': ol('Drew dependencies.'), 'root_cause': 'No critical path.', 'mitigation': 'Re-sequenced.',
         'solution': 'Dependency plan with critical path; best people on critical tasks; long-lead items early.',
         'steps': ol('List tasks and dependencies.', 'Compute critical path.', 'Staff it.'), 'code': snippet('Schedule', '''start, finish, total, critical = schedule()
# 14 weeks; organisation -> network -> lake -> streaming -> DR -> go-live''', 'python'),
         'alternatives': ul('Parallel teams with stubs.'), 'tradeoffs': 'Slack elsewhere.', 'validation': 'Weekly critical-path review.', 'monitoring': 'Milestones.',
         'interview': '"Staff the critical path first."'},
    ],
    'questions': [
        Q(1, 'E', 'acct', 'Conceptual', 'Why use multiple AWS accounts?', 'Boundaries.', 'They limit blast radius, separate duties and environments, and split cost and quotas.', 'Strong isolation.', 'VPCs only.', 'One account with many roles.', 'Isolation.'),
        Q(2, 'E', 'mgmt', 'Multiple choice', 'What should run in the management account?', 'Minimal.', 'Organisation and billing administration only; no workloads, since SCPs do not restrict it.', 'Protect the root.', 'Delegated administrators.', 'Workloads in management.', 'Nothing else.', '#concepts',
          options=['Organisation and billing only', 'The data lake', 'BI tools', 'Sandbox experiments'], answer=0),
        Q(3, 'E', 'archive', 'Conceptual', 'What is the log archive account for?', 'Evidence.', 'Central, protected copies of CloudTrail, Config and access logs that workload accounts cannot alter.', 'Tamper resistance.', 'Security tooling account.', 'Logs in each account only.', 'Protected logs.'),
        Q(4, 'E', 'sandbox', 'Conceptual', 'How should a sandbox OU differ?', 'Limits.', 'Tighter SCPs (no commitments or large warehouses), budgets, synthetic data, and no route to production.', 'Safe experiments.', 'Separate organisation.', 'Real data in sandboxes.', 'Limits and budgets.'),
        Q(5, 'I', 'path', 'Scenario', 'An action is allowed at the root and the account but no SCP allows it at the OU in between. Result?', 'Every level.', 'Denied: an SCP must allow the action at every level from the root to the account.', 'Inheritance.', 'FullAWSAccess at each level.', 'Assuming allow by default.', 'Denied.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write the check for NotAction in an SCP statement.', 'Exclusion.', "if 'NotAction' in st and any(fnmatchcase(action, a) for a in st['NotAction']):\n    return False  # the statement does not apply to this action", 'Exemptions.', 'Action lists.', 'Treating NotAction as allow.', 'Exclude listed actions.', '#lab',
          output='iam:CreateRole in us-east-1 is not denied by the Region lock.'),
        Q(7, 'I', 'share', 'Scenario', 'How does the analytics account read lake tables?', 'Sharing.', 'Lake Formation shares (tag-based) from the lake account; analytics grants its roles locally; data stays in the lake account.', 'No copies.', 'Replication.', 'Cross-account bucket policies for people.', 'LF share.', '#concepts'),
        Q(8, 'I', 'identity', 'Scenario', 'How do people reach accounts?', 'SSO.', 'IAM Identity Center with permission sets per role and account; no IAM users.', 'Central identity.', 'Federation with an IdP.', 'Shared IAM users.', 'Identity Center.', '#concepts'),
        Q(9, 'A', 'critical', 'Scenario', 'Network setup slips two weeks. What happens to go-live?', 'Critical path.', 'It slips two weeks: the network is on the critical path (organisation → network → lake → streaming → DR → go-live).', 'Plan dependencies.', 'Parallel stubs.', 'Ignoring dependencies.', 'Two weeks later.', '#lab'),
        Q(10, 'A', 'domain', 'Architecture design', 'A new payments domain joins. What do you add?', 'Pattern.', 'A payments lake account in Workloads/Prod (and NonProd), inheriting guardrails; its own KMS keys and tags from the ontology; shares to analytics; budgets and owners.', 'Repeatable.', 'Shared lake account.', 'Ad hoc buckets.', 'New domain account.', '#concepts'),
        Q(11, 'A', 'scptest', 'Scenario', 'How do you change SCPs safely?', 'Staged.', 'Version control, tests of expected decisions, apply to Sandbox first, then NonProd, then Prod; watch access-denied errors.', 'Guardrails as code.', 'Policy simulator.', 'Editing in production.', 'Test and stage.', '#scenarios'),
        Q(12, 'A', 'controltower', 'Technology selection', 'Build the landing zone yourself or use Control Tower?', 'Effort.', 'Control Tower sets up and governs accounts, guardrails and logging with less custom work; build your own only for needs it cannot meet.', 'Managed baseline.', 'Custom Terraform.', 'Hand-built accounts.', 'Control Tower usually.', '#concepts'),
        Q(13, 'X', 'board', 'Open-ended', 'Summarise the platform for the board in five points.', 'Outcomes.', 'Isolated accounts; tested guardrails; governed sharing without copies; cost owned per team with unit costs; recovery tested against agreed targets; 14-week plan.', 'Business language.', 'Architecture diagram.', 'Service lists.', 'Outcomes and controls.', '#concepts'),
        Q(14, 'X', 'risks', 'Open-ended', 'What are the main risks in this design and their controls?', 'Risks.', 'Guardrails blocking work (tests, staging); shared keys (per-domain keys); analytics reading production (LF shares only); real data in sandboxes (synthetic data); unowned cost (tags and showback).', 'Risk register.', 'External audit.', 'Ignoring operational risk.', 'Named risks with controls.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design Calder Mutual\'s multi-account data platform end to end.', 'Complete.', 'Organisation with Security, Infrastructure, Workloads (Prod, NonProd) and Sandbox OUs; root and OU SCPs tested; Identity Center; network hub with endpoints; lake account with DMS, Kinesis, Iceberg, Lake Formation, KMS; analytics account via shares; log archive with Object Lock; observability, FinOps and DR controls; 14-week critical-path plan.', 'Everything joined.', 'Single account.', 'Untested guardrails.', 'Accounts, guardrails, flows, controls, plan.', '#lab'),
    ],
    'mistakes': [
        M('Workloads in the management account', 'Convenient.', 'Unrestricted by SCPs.', 'Management for org and billing only.', 'None.'),
        M('Untested SCPs', 'Good intent.', 'Broken deployments.', 'Test and stage.', 'None.'),
        M('Copying data to analytics accounts', 'Simple.', 'Drift and cost.', 'Lake Formation shares.', 'Small extracts.'),
        M('Planning without dependencies', 'Parallel teams.', 'Blocked work.', 'Critical path.', 'Tiny projects.')],
    'decision': {'intro': 'Where does each part of the platform live?', 'rows': [
        ('Audit logs', 'Log archive account', 'Protected evidence.'),
        ('Network hub', 'Network account', 'Shared connectivity.'),
        ('Domain data', 'Domain lake account', 'Ownership.'),
        ('BI and analysis', 'Analytics account', 'Consumers via shares.'),
        ('Experiments', 'Sandbox OU', 'Limits and budgets.')]},
    'assessment': {
        'quiz': [
            Z('OUs', 'Accounts in the lab (besides management)?', ['7', '5', '4', '9'], 'From the tree.'),
            Z('Region', 'CreateBucket in us-east-1 from claims-lake-prod?', ['Denied by region-lock', 'Allowed', 'Denied by sandbox-limits', 'No SCP allows it'], 'Region lock.'),
            Z('IAM', 'iam:CreateRole in us-east-1?', ['Allowed (global exemption)', 'Denied', 'Needs approval', 'Unknown'], 'NotAction.'),
            Z('Dev', 'redshift:CreateCluster in claims-lake-dev?', ['Allowed', 'Denied by sandbox-limits', 'Denied by region-lock', 'Denied at root'], 'Only Sandbox limits it.'),
            Z('Weeks', 'Total rollout duration?', ['14 weeks', '10 weeks', '24 weeks', '6 weeks'], 'Critical path.'),
            Z('Slack', 'Which task is not on the critical path?', ['FinOps', 'Network', 'Streaming', 'DR game day'], 'It has slack.')],
        'assignment': '<p>Design a multi-account platform for an organisation you know: OU tree and accounts with purposes, root and OU SCPs with tested decisions in moto, data flows across accounts with the governance and network controls, cost and DR controls, and a dependency plan with its critical path. Present it as a one-page summary for executives and a technical appendix.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: structure 2, guardrails and tests 3, flows and controls 3, plan 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Accounts are boundaries.', 'Management account: org and billing only.', 'SCPs must allow at every level; any deny wins.', 'Exempt global services from Region locks.', 'Share with Lake Formation, do not copy.', 'Plan by critical path.'],
        'terms': [('OU', 'Organizational unit.'), ('Landing zone', 'Baseline multi-account setup.'), ('Control Tower', 'AWS service for landing zones and controls.'), ('Permission set', 'Identity Center role template.'), ('Critical path', 'Longest dependency chain.')],
        'configs': [('FullAWSAccess', 'Organizations', 'Default allow SCP'), ('NotAction', 'SCP statement', 'Exemptions'), ('aws:RequestedRegion', 'SCP condition', 'Region lock')],
        'practices': ['SCPs in version control with tests.', 'Sandbox-first rollouts.', 'Per-domain accounts and keys.', 'Quarterly reviews.'],
        'talking': ['Accounts are the strongest boundary AWS gives you.', 'Test guardrails like code.', 'Staff the critical path first.']},
    'references': [
        {'title': 'Organizing your AWS environment using multiple accounts (whitepaper)', 'url': 'https://docs.aws.amazon.com/whitepapers/latest/organizing-your-aws-environment/organizing-your-aws-environment.html', 'version': 'current', 'note': 'OU design.'},
        {'title': 'AWS Organizations: SCP evaluation', 'url': 'https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps_evaluation.html', 'version': 'current', 'note': 'Inheritance rules.'},
        {'title': 'AWS Control Tower', 'url': 'https://docs.aws.amazon.com/controltower/latest/userguide/what-is-control-tower.html', 'version': 'current', 'note': 'Landing zones.'},
        {'title': 'AWS Security Reference Architecture', 'url': 'https://docs.aws.amazon.com/prescriptive-guidance/latest/security-reference-architecture/welcome.html', 'version': 'current', 'note': 'Security and log archive accounts.'},
        {'title': 'IAM Identity Center', 'url': 'https://docs.aws.amazon.com/singlesignon/latest/userguide/what-is.html', 'version': 'current', 'note': 'Workforce access.'}],
}
