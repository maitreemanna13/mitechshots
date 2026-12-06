"""Card: AWS Services Revision Sheet (cloud track). Compact tables: one-line use + one-line key point per service."""
from docmerge import table, make_page

import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # the repository root (works on any machine)
S = []

def sec(sid, title, rows, head=('AWS service', 'Use', 'Key point')):
    S.append((sid, title, [table(list(head), [[f'<strong>{r[0]}</strong>'] + list(r[1:]) for r in rows])]))

sec('compute', 'Compute', [
 ('EC2', 'Virtual servers', 'Family by bottleneck: m general, c compute, r memory; Graviton = cheaper'),
 ('Lambda', 'Event-driven serverless code', 'Max 15 min, 10 GB memory; glue code, not heavy ETL'),
 ('ECS', 'AWS-native container orchestration', 'Simpler than Kubernetes; runs on EC2 or Fargate'),
 ('EKS', 'Managed Kubernetes', 'For K8s ecosystem and portability; more to operate'),
 ('Fargate', 'Serverless containers', 'Launch type for ECS/EKS, not an orchestrator'),
 ('AWS Batch', 'Large-scale batch jobs', 'Queues containerised jobs on EC2, Spot or Fargate'),
 ('Elastic Beanstalk', 'Simple app deployment (PaaS)', 'Rare for new enterprise platforms'),
 ('Auto Scaling', 'Adjusts capacity to demand', 'Target tracking; mix On-Demand + Spot'),
 ('Elastic Load Balancing', 'Spreads traffic over targets', 'ALB (L7), NLB (L4), Gateway LB (appliances)'),
 ('Lightsail', 'Simple fixed-price servers', 'Small sites only'),
])

sec('storage', 'Storage', [
 ('S3', 'Object storage: lakes, files, backups', 'Strong consistency; classes, lifecycle, versioning, Object Lock'),
 ('S3 Glacier', 'Archive storage classes', 'Instant / Flexible / Deep Archive; minimum storage durations'),
 ('S3 Tables', 'Managed Apache Iceberg tables', 'Auto compaction; queried by Athena, EMR, Redshift'),
 ('S3 Express One Zone', 'Single-AZ low-latency S3', 'Fast analytics/ML; less resilience'),
 ('EBS', 'Block storage for one EC2', 'gp3 default; one AZ; snapshots to S3'),
 ('EFS', 'Shared NFS file system', 'Linux, multi-AZ, auto-scaling'),
 ('FSx', 'Specialised file systems', 'Windows (SMB), Lustre (HPC/ML), NetApp ONTAP, OpenZFS'),
 ('Storage Gateway', 'On-prem access to AWS storage', 'NFS/SMB/iSCSI locally, data in S3'),
 ('AWS Backup', 'Central backup and restore', 'Cross-region copies; Vault Lock = immutable'),
])

sec('data', 'Data Engineering and Analytics', [
 ('AWS Glue', 'Serverless ETL', 'Spark jobs per DPU-hour; no clusters'),
 ('Glue Data Catalog', 'Technical metadata store', 'Shared by Athena, EMR, Redshift Spectrum'),
 ('Glue Crawler', 'Discovers schemas', 'Handy but can create messy tables'),
 ('Glue Data Quality', 'Data quality rules', 'DQDL rules; stop job or route bad rows'),
 ('Glue Job Bookmarks', 'Incremental processing state', 'Commit the job or state is not saved'),
 ('Amazon EMR', 'Spark / Hadoop / Hive at scale', 'Full control; transient clusters + Spot task nodes'),
 ('EMR Serverless', 'Spark without clusters', 'Between Glue and EMR on EC2'),
 ('Amazon Athena', 'Serverless SQL on S3', 'Pay per TB scanned: Parquet + partitions'),
 ('Amazon Redshift', 'Data warehouse', 'RA3 separates storage/compute; dist + sort keys'),
 ('Redshift Spectrum', 'Query S3 from Redshift', 'Join lake data with warehouse tables'),
 ('Redshift Serverless', 'Warehouse without clusters', 'RPU-hours; good for spiky load'),
 ('Zero-ETL', 'Aurora/RDS/DynamoDB → Redshift', 'Replaces CDC pipelines for many cases'),
 ('AWS Lake Formation', 'Data lake permissions', 'Row/column/cell security; LF-Tags'),
 ('OpenSearch Service', 'Search, logs, vector search', 'Also a vector store for RAG'),
 ('Amazon QuickSight', 'BI dashboards', 'SPICE engine; row-level security'),
 ('Amazon MWAA', 'Managed Airflow', 'Complex DAGs, existing Airflow code'),
 ('Amazon DataZone', 'Business catalog and sharing', 'Data products + approvals; in SageMaker Unified Studio'),
 ('SageMaker Unified Studio', 'One studio for data, analytics, AI', 'Next-gen SageMaker; includes the catalog'),
 ('AWS Clean Rooms', 'Joint analytics without sharing raw data', 'Analysis rules limit what partners query'),
 ('AWS Entity Resolution', 'Match and link records', 'Golden-record / MDM building block'),
])

sec('databases', 'Databases', [
 ('Amazon RDS', 'Managed relational DB', 'PostgreSQL, MySQL, MariaDB, Oracle, SQL Server, Db2'),
 ('Amazon Aurora', 'Cloud-native MySQL/PostgreSQL', '6 copies over 3 AZs; 15 replicas; Global Database'),
 ('DynamoDB', 'Serverless key-value / document', 'Design by access pattern; ms latency; Streams'),
 ('DocumentDB', 'MongoDB-compatible', 'API-compatible, not MongoDB: check features'),
 ('ElastiCache', 'In-memory cache', 'Valkey, Redis OSS, Memcached; data can be lost'),
 ('MemoryDB', 'Durable in-memory DB', 'Redis/Valkey API, usable as primary DB'),
 ('Amazon Neptune', 'Graph database', 'Fraud rings, recommendations, identity graphs'),
 ('Amazon Keyspaces', 'Cassandra-compatible', 'Serverless wide-column store'),
 ('Amazon Timestream', 'Time-series DB', 'Timestream for InfluxDB is the current focus'),
 ('RDS Proxy', 'Connection pooling', 'Must-have with Lambda; IAM auth'),
])

sec('streaming', 'Streaming and Messaging', [
 ('Kinesis Data Streams', 'Real-time event stream', 'Shards; ordered per key; replay up to 365 days'),
 ('Amazon Data Firehose', 'Stream delivery to S3/Redshift/etc.', 'Was Kinesis Data Firehose; no code, no replay'),
 ('Managed Service for Apache Flink', 'Stateful stream processing', 'Was Kinesis Data Analytics; windows, exactly-once'),
 ('Amazon MSK', 'Managed Kafka', 'Kafka APIs and ecosystem; Serverless option'),
 ('MSK Connect', 'Managed Kafka Connect', 'Run Debezium CDC or S3 sink connectors'),
 ('Amazon SQS', 'Message queue', 'Standard vs FIFO; visibility timeout; DLQ'),
 ('Amazon SNS', 'Pub/sub notifications', 'Fan-out to SQS, Lambda, email; filter policies'),
 ('Amazon EventBridge', 'Event routing bus', 'Content-based rules; Pipes; Scheduler'),
 ('Amazon MQ', 'ActiveMQ / RabbitMQ', 'For migrating JMS/AMQP apps'),
])

sec('migration', 'Migration and Modernisation', [
 ('AWS DMS', 'Database migration: full load + CDC', 'Needs source logging; DMS Serverless option'),
 ('DMS Schema Conversion', 'Convert schemas between engines', 'Managed successor path to SCT'),
 ('AWS SCT', 'Convert schemas and DB code', 'Desktop tool with assessment report'),
 ('AWS DataSync', 'Online file/object transfer', 'Incremental, verified, scheduled'),
 ('AWS Snowball', 'Offline bulk transfer device', 'When network takes weeks; check availability'),
 ('AWS Transfer Family', 'Managed SFTP/FTPS/FTP/AS2', 'Partner file drops into S3'),
 ('Application Migration Service (MGN)', 'Server lift-and-shift', 'Block replication, test, then cutover'),
 ('AWS Migration Hub', 'Track migrations', 'Progress per application'),
 ('Application Discovery Service', 'Discover servers and dependencies', 'Agent or agentless (vCenter)'),
])

sec('networking', 'Networking', [
 ('Amazon VPC', 'Isolated private network', 'Plan non-overlapping CIDRs first'),
 ('Subnet', 'VPC segment in one AZ', 'Public = route to Internet Gateway'),
 ('Security Group', 'Instance-level firewall', 'Stateful, allow rules only'),
 ('Network ACL', 'Subnet-level firewall', 'Stateless, allow + deny, ordered'),
 ('Internet Gateway', 'Internet access for VPC', 'Also needs public IP + route'),
 ('NAT Gateway', 'Outbound internet for private subnets', 'One per AZ; costly per GB'),
 ('VPC Endpoint', 'Private access to AWS services', 'Gateway (S3, DynamoDB) free; interface paid'),
 ('VPC Peering', 'Connect two VPCs', 'Not transitive'),
 ('AWS PrivateLink', 'Private access to one service', 'Works with overlapping CIDRs'),
 ('Transit Gateway', 'Hub for many VPCs + on-prem', 'Transitive routing; inter-region peering'),
 ('VPC Lattice', 'Service-to-service networking', 'Cross-VPC/account with auth policies'),
 ('Direct Connect', 'Dedicated link to AWS', 'Not encrypted by default; weeks to set up'),
 ('Site-to-Site VPN', 'IPsec tunnel over internet', 'Quick; common DX backup'),
 ('Client VPN', 'Remote user access', 'OpenVPN-based'),
 ('Route 53', 'DNS and traffic routing', 'Weighted, latency, failover, geo policies'),
 ('CloudFront', 'CDN at edge locations', 'Origin access control keeps S3 private'),
 ('API Gateway', 'Manage and secure APIs', 'REST vs HTTP (cheaper) vs WebSocket'),
 ('Application Load Balancer', 'Layer 7 HTTP(S)', 'Path/host routing; WAF'),
 ('Network Load Balancer', 'Layer 4 TCP/UDP/TLS', 'Static IPs, huge throughput'),
 ('Global Accelerator', 'Global anycast entry points', 'Fast regional failover'),
])

sec('security', 'Security, Identity and Compliance', [
 ('IAM', 'Users, roles, policies', 'Use roles; explicit deny wins'),
 ('IAM Identity Center', 'Workforce SSO across accounts', 'Was AWS SSO; Entra ID / Okta'),
 ('AWS STS', 'Temporary credentials', 'AssumeRole, OIDC federation'),
 ('Amazon Cognito', 'App user sign-in', 'User pools + identity pools'),
 ('AWS KMS', 'Encryption keys', 'Envelope encryption; key policies; multi-region keys'),
 ('AWS CloudHSM', 'Dedicated HSM', 'Single-tenant, FIPS 140-3 Level 3'),
 ('Secrets Manager', 'Store + rotate secrets', 'Built-in rotation; per-secret cost'),
 ('Parameter Store', 'Config and parameters', 'Cheaper; no rotation'),
 ('Certificate Manager', 'TLS certificates', 'Free public certs, auto-renew'),
 ('AWS WAF', 'Web app firewall', 'Managed rules, rate limits'),
 ('AWS Shield', 'DDoS protection', 'Standard free; Advanced paid'),
 ('Network Firewall', 'VPC traffic inspection', 'Stateful rules, domain filtering'),
 ('GuardDuty', 'Threat detection', 'ML on CloudTrail, flow and DNS logs'),
 ('Inspector', 'Vulnerability scanning', 'EC2, ECR images, Lambda'),
 ('Macie', 'PII discovery in S3', 'Feeds data classification'),
 ('Security Hub', 'Central security findings', 'Aggregates + CIS checks'),
 ('AWS Artifact', 'Compliance reports', 'SOC, ISO reports; BAA'),
 ('Audit Manager', 'Audit evidence collection', 'Maps to PCI, GDPR frameworks'),
 ('IAM Access Analyzer', 'Find unintended access', 'Also validates policies'),
 ('Firewall Manager', 'Org-wide firewall policies', 'WAF, SGs, Network Firewall'),
 ('Amazon Detective', 'Investigate findings', 'Behaviour graph for root cause'),
])

sec('governance', 'Monitoring, Management and Governance', [
 ('CloudWatch', 'Metrics, logs, alarms', 'Logs Insights; metric filters'),
 ('CloudTrail', 'API activity audit', 'Data events are opt-in'),
 ('AWS Config', 'Config history + compliance', 'Rules with auto-remediation'),
 ('Organizations', 'Manage many accounts', 'OUs, consolidated billing'),
 ('Service Control Policies', 'Max permissions per account', 'Limit only, never grant'),
 ('Control Tower', 'Multi-account landing zone', 'Account factory + guardrails'),
 ('Systems Manager', 'Ops automation', 'Session Manager (no SSH), patching'),
 ('Trusted Advisor', 'Best-practice checks', 'Full checks need Business support'),
 ('Compute Optimizer', 'Right-sizing advice', 'EC2, EBS, Lambda, Fargate'),
 ('Health Dashboard', 'AWS service events', 'Send to EventBridge'),
 ('Service Catalog', 'Approved templates', 'Self-service with guardrails'),
 ('X-Ray', 'Distributed tracing', 'Also OpenTelemetry'),
 ('Managed Grafana', 'Dashboards', 'CloudWatch + Prometheus'),
 ('Managed Prometheus', 'Prometheus metrics', 'Common for EKS'),
 ('Well-Architected Tool', 'Workload reviews', '6 pillars incl. cost, security'),
])

sec('devops', 'DevOps and CI/CD', [
 ('CodeCommit', 'Private Git repos', 'Most teams use GitHub/GitLab instead'),
 ('CodeBuild', 'Build and test', 'buildspec.yml; pay per minute'),
 ('CodeDeploy', 'Automated deployments', 'Blue/green; rollback on alarms'),
 ('CodePipeline', 'CI/CD orchestration', 'Source → build → approve → deploy'),
 ('CodeArtifact', 'Package repository', 'Private PyPI, npm, Maven'),
 ('CloudFormation', 'Declarative IaC', 'Change sets, StackSets, drift detection'),
 ('AWS CDK', 'IaC in Python/TypeScript', 'Synthesises to CloudFormation'),
 ('AWS SAM', 'Serverless app deployment', 'Local testing; Lambda canaries'),
 ('Amazon ECR', 'Container registry', 'Image scanning, lifecycle rules'),
 ('AppConfig', 'Config + feature flags', 'Gradual rollout, auto-rollback'),
 ('Terraform (not AWS)', 'Multi-cloud IaC', 'Most common IaC in AWS shops'),
])

sec('integration', 'Application Integration and Orchestration', [
 ('Step Functions', 'Serverless workflows', 'Retries, Map, .sync for Glue/EMR'),
 ('Amazon MWAA', 'Airflow DAG orchestration', 'Complex time-based pipelines'),
 ('EventBridge Scheduler', 'Cron and one-time schedules', 'Replaces cron servers'),
 ('Amazon AppFlow', 'SaaS ↔ AWS data transfer', 'Salesforce etc. to S3, no code'),
 ('AWS AppSync', 'Managed GraphQL APIs', 'Real-time subscriptions'),
 ('Amazon SES', 'Email sending', 'Transactional and bulk'),
])

sec('ai', 'AI, Machine Learning and Generative AI', [
 ('Amazon Bedrock', 'Managed foundation models', 'Many providers incl. Claude; data not used for training'),
 ('Bedrock Knowledge Bases', 'Managed RAG', 'Chunk, embed, vector store, retrieve'),
 ('Bedrock Guardrails', 'GenAI safety controls', 'Filters, denied topics, PII redaction'),
 ('Bedrock Agents / AgentCore', 'AI agents with tools', 'AgentCore: runtime, memory, identity'),
 ('SageMaker AI', 'Build, train, deploy ML', 'Was SageMaker; endpoints, pipelines'),
 ('Textract', 'Text/tables from documents', 'Invoices, forms, KYC'),
 ('Comprehend', 'NLP', 'Entities, sentiment, PII'),
 ('Rekognition', 'Image/video analysis', 'Labels, faces, moderation'),
 ('Transcribe', 'Speech → text', 'Call analytics'),
 ('Polly', 'Text → speech', 'Neural voices'),
 ('Translate', 'Machine translation', 'Batch and real-time'),
 ('Lex', 'Chatbots / voice bots', 'Powers Amazon Connect bots'),
 ('Kendra', 'Enterprise search', 'Can be a RAG retriever'),
 ('Amazon Q Business', 'GenAI on company data', 'Respects source permissions'),
 ('Amazon Q Developer', 'AI for developers and AWS ops', 'Code, upgrades, troubleshooting'),
])

sec('cost', 'Cost Management', [
 ('Cost Explorer', 'Analyse spend', 'Filter by tags, forecast'),
 ('AWS Budgets', 'Budgets + alerts', 'Budget actions can restrict'),
 ('Pricing Calculator', 'Estimate before building', 'Business cases'),
 ('Cost and Usage Report', 'Detailed billing data', 'Query in S3 with Athena'),
 ('Cost Anomaly Detection', 'Spot unusual spend', 'ML alerts'),
 ('Savings Plans', 'Commit $/hour for discount', 'Compute SP covers EC2, Fargate, Lambda'),
 ('Reserved Instances', 'Commit to capacity', 'Still key for RDS, Redshift, ElastiCache'),
 ('Spot Instances', 'Spare capacity, big discount', '2-min interruption notice'),
])

sec('dr', 'Disaster Recovery and Business Continuity', [
 ('Elastic Disaster Recovery', 'Server DR replication', 'RPO seconds, RTO minutes'),
 ('AWS Backup', 'Central backups', 'Cross-region, Vault Lock'),
 ('S3 Versioning', 'Keep object versions', 'Protects overwrite/delete'),
 ('S3 Cross-Region Replication', 'Async copy to another region', 'Needs versioning; RTC = 15-min SLA'),
 ('S3 Object Lock', 'WORM protection', 'Governance vs compliance mode'),
 ('RDS Multi-AZ', 'HA with auto failover', 'HA, not DR: same region'),
 ('Aurora Global Database', 'Cross-region DB replication', 'Lag usually under 1 second'),
 ('DynamoDB Global Tables', 'Multi-region active-active', 'Last writer wins'),
 ('Route 53 Failover', 'Route to healthy endpoint', 'Health checks + failover records'),
])
S[-1][2].append(table(['DR strategy', 'RPO / RTO', 'Cost'], [
 ['Backup and restore', 'Hours / hours', 'Lowest'], ['Pilot light', 'Minutes / tens of minutes', 'Low'],
 ['Warm standby', 'Seconds–minutes / minutes', 'Medium'], ['Multi-site active-active', '≈0 / ≈0', 'Highest'],
]))

sec('requirement-map', 'Which Service for Which Requirement', [
 ('Serverless ETL', 'Glue', 'EMR Serverless for more control'),
 ('Large-scale Spark', 'EMR', 'Tuning, custom libs, Spot'),
 ('Lightweight event processing', 'Lambda', 'Step Functions to chain steps'),
 ('SQL on data lake', 'Athena', 'Spectrum if joining warehouse data'),
 ('Enterprise data warehouse', 'Redshift', 'Serverless for spiky load'),
 ('Operational DB → analytics, no pipeline', 'Zero-ETL', 'Aurora/RDS/DynamoDB → Redshift'),
 ('Lakehouse tables', 'S3 Tables (Iceberg)', 'Or Iceberg/Delta/Hudi on S3'),
 ('Real-time ingestion', 'Kinesis / MSK', 'MSK when Kafka APIs needed'),
 ('Stream → S3 with no code', 'Data Firehose', 'Parquet conversion, partitioning'),
 ('Real-time stateful processing', 'Managed Flink', 'Windows, exactly-once'),
 ('Database migration + CDC', 'DMS', 'Or Debezium on MSK Connect'),
 ('Online file migration', 'DataSync', 'Incremental, verified'),
 ('Offline bulk migration', 'Snowball', 'Where available'),
 ('Partner SFTP', 'Transfer Family', 'Lands in S3'),
 ('Server lift-and-shift', 'MGN', 'Block replication'),
 ('Technical metadata', 'Glue Data Catalog', 'Shared by all engines'),
 ('Business catalog / sharing', 'DataZone', 'Data products, approvals'),
 ('Data lake access control', 'Lake Formation', 'Row/column/tag security'),
 ('Data quality', 'Glue Data Quality', 'Or Deequ, Great Expectations'),
 ('Airflow orchestration', 'MWAA', 'Complex DAGs'),
 ('Serverless orchestration', 'Step Functions', 'AWS-native'),
 ('Watermark / control table', 'DynamoDB', 'Conditional writes'),
 ('Secrets', 'Secrets Manager', 'Parameter Store for config'),
 ('Encryption keys', 'KMS', 'CloudHSM for dedicated HW'),
 ('Monitoring', 'CloudWatch', 'Metrics, logs, alarms'),
 ('API audit', 'CloudTrail', 'Who did what'),
 ('Config compliance', 'AWS Config', 'Rules + remediation'),
 ('Threat detection', 'GuardDuty', 'No agents'),
 ('Vulnerability scanning', 'Inspector', 'EC2, ECR, Lambda'),
 ('PII discovery', 'Macie', 'S3'),
 ('Central security view', 'Security Hub', 'Aggregates findings'),
 ('Corporate SSO', 'IAM Identity Center', 'Entra ID / Okta'),
 ('Temporary credentials', 'STS', 'AssumeRole'),
 ('Many VPCs + on-prem', 'Transit Gateway', 'Peering does not scale'),
 ('Private service access', 'PrivateLink', 'Overlapping CIDRs OK'),
 ('Dedicated on-prem link', 'Direct Connect', 'VPN as backup'),
 ('Infrastructure as code', 'CloudFormation / CDK', 'Terraform for multi-cloud'),
 ('GenAI and RAG', 'Bedrock + Knowledge Bases', 'Guardrails for safety'),
], head=('Requirement', 'AWS service', 'Alternative / note'))

S.append(('confusable', 'Commonly Confused Pairs', [table(['Pair', 'Difference'], [
 ['Security Group vs NACL', 'SG: stateful, instance, allow only · NACL: stateless, subnet, allow + deny'],
 ['SQS vs SNS vs EventBridge vs Kinesis', 'Queue · push fan-out · event routing · ordered replayable stream'],
 ['Kinesis vs MSK', 'AWS-native shards · Kafka APIs and ecosystem'],
 ['Data Streams vs Firehose', 'Build consumers, replay · managed delivery, no replay'],
 ['Glue vs EMR vs EMR Serverless', 'Serverless ETL · full cluster control · Spark without clusters'],
 ['Athena vs Spectrum vs Redshift', 'SQL on S3 · S3 from Redshift · warehouse storage + compute'],
 ['Glue Catalog vs Lake Formation vs DataZone', 'Metadata · permissions · business catalog + sharing'],
 ['Step Functions vs MWAA', 'Serverless state machines · Airflow DAGs'],
 ['RDS vs Aurora', 'More engines · faster, 6-way storage, Global DB'],
 ['Multi-AZ vs read replica', 'Sync standby for HA · async copy for reads/DR'],
 ['DynamoDB vs DocumentDB', 'Key-value at any scale · MongoDB-compatible documents'],
 ['ElastiCache vs MemoryDB', 'Cache (lossy) · durable primary DB'],
 ['KMS vs CloudHSM', 'Managed multi-tenant · dedicated hardware'],
 ['Secrets Manager vs Parameter Store', 'Rotation · cheaper config'],
 ['CloudWatch vs CloudTrail vs Config', 'Performance · API calls · resource configuration'],
 ['GuardDuty vs Inspector vs Macie', 'Threats · vulnerabilities · sensitive data'],
 ['IAM role vs user', 'Temporary credentials · long-term keys (avoid)'],
 ['SCP vs IAM policy', 'Limits the maximum · grants within it'],
 ['Peering vs TGW vs PrivateLink', '1-to-1, non-transitive · transitive hub · one service privately'],
 ['ALB vs NLB vs API Gateway', 'HTTP routing · L4 throughput · API management'],
 ['ECS vs EKS vs Fargate', 'AWS orchestration · Kubernetes · serverless compute for both'],
 ['DataSync vs Transfer Family vs Storage Gateway vs Snowball', 'Bulk transfer · SFTP endpoint · hybrid access · offline shipping'],
 ['DMS vs MGN', 'Database data · whole servers'],
 ['Savings Plans vs RIs vs Spot', 'Commit spend · commit capacity · no commitment, interruptible'],
])]))

S.append(('numbers', 'Numbers Worth Knowing', [table(['Service', 'Fact'], [
 ['Lambda', '15 min max · 128 MB–10 GB memory'],
 ['S3', '3,500 PUT / 5,500 GET per second per prefix'],
 ['DynamoDB', 'Item max 400 KB'],
 ['Kinesis shard', '1 MB/s or 1,000 rec/s in · 2 MB/s out · retention 24 h–365 days'],
 ['SQS', 'Retention up to 14 days · visibility timeout up to 12 h'],
 ['Spot', '2-minute interruption notice'],
 ['Aurora', '6 copies over 3 AZs · up to 15 replicas'],
 ['S3 RTC', '99.99% of objects replicated within 15 min'],
])]))

S.append(('rapid-fire', 'Rapid-Fire Questions', [table(['Question', 'Answer'], [
 ['Private subnet → S3 without internet?', 'S3 gateway VPC endpoint (free)'],
 ['Cut Athena cost?', 'Parquet, partitions, select fewer columns'],
 ['Glue or EMR for a 5 TB nightly job?', 'EMR/EMR Serverless for control and Spot; Glue for simplicity'],
 ['Cross-account S3 read?', 'Bucket policy or assumed role; Lake Formation grants for tables'],
 ['Encrypt at rest and in transit?', 'KMS everywhere + TLS; deny non-TLS in bucket policy'],
 ['Process each S3 file once?', 'S3 event → SQS → idempotent worker + DLQ'],
 ['Store load watermarks?', 'DynamoDB control table, conditional writes'],
 ['One bad record blocks Kinesis Lambda?', 'Bisect on error + partial batch response + failure destination'],
 ['Secure many accounts?', 'Organizations + SCPs, Identity Center, central CloudTrail + Security Hub'],
 ['RPO vs RTO?', 'Data you can lose · time you can be down'],
])]))

sections = [(i, t, blocks) for i, t, blocks in S]
make_page(ROOT, 'AWS Revision Sheet Reference.html', 'Cloud Platforms', 'AWS Services Revision Sheet',
          'Quick tables of every major AWS service for architect and data engineer interviews: use and key point in one line each, plus confusable pairs, numbers and rapid-fire answers.',
          sections, 'R')
print('written', len(sections), 'sections')
