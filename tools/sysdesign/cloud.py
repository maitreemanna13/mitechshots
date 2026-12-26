"""System Design track 6: Cloud Architecture (modules 35 to 37)."""
from sysdesign.kit import (chapter, concept, p, h3, h4, ul, ol, table, defs, tip, why, warn, answer, mistakes, followups, refs,
                           see, link, py, untested, arch, diagram, pros_cons)

TRACK = {
    'title': 'Cloud', 'accent': 'Architecture',
    'lead': 'Choosing cloud services by trade-off rather than by name: AWS architecture decisions, equivalent capabilities across AWS, '
            'Azure, Google Cloud, Databricks and Snowflake, and how to deploy services and data platforms safely.',
    'desc': 'Cloud architecture for system design: EC2 vs ECS vs EKS vs Lambda, RDS vs Aurora vs DynamoDB, Kinesis vs MSK vs SQS, Glue vs '
            'EMR vs Databricks, multi-cloud service mapping, lock-in and egress, Terraform, blue-green and canary deployments.',
    'when': 'once the patterns are familiar, to map them onto real services. The AWS and Databricks certification courses go deeper on each service.',
}

AWSDOC = 'https://docs.aws.amazon.com/'


def aws():
    return chapter('sd-cloud-aws', 'AWS Architecture Decisions', 'Intermediate',
        p('Service details change often; the decisions below rest on stable trade-offs. Confirm limits and features in the current AWS '
          'documentation before relying on them.'),
        h3('Compute'),
        table(('Service', 'You manage', 'Choose when', 'Avoid when'),
              ('EC2', 'Instances, OS, scaling', 'Full control, special hardware, licensed software, steady load', 'You do not want to patch servers'),
              ('ECS (on Fargate or EC2)', 'Containers and task definitions', 'Containerised services without Kubernetes complexity', 'You need the Kubernetes ecosystem'),
              ('EKS', 'Kubernetes workloads (control plane managed)', 'Teams already on Kubernetes; portability; complex scheduling (Spark on Kubernetes)', 'A small team with few services'),
              ('Lambda', 'Functions only', 'Event-driven glue, spiky or low traffic, short tasks (up to 15 minutes)', 'Long-running work, steady high load, latency-critical paths sensitive to cold starts')),
        h3('Entry points and networking'),
        table(('Service', 'Role', 'Notes'),
              ('API Gateway', 'Managed API front door: auth, throttling, request validation', 'REST and HTTP API types differ in features and price; WebSocket APIs available'),
              ('Application Load Balancer', 'Layer 7 routing to targets (EC2, ECS, EKS, Lambda)', 'Path and host routing, authentication integration'),
              ('Network Load Balancer', 'Layer 4, very high throughput, static IPs', 'TCP/UDP services, PrivateLink endpoints'),
              ('CloudFront', 'CDN and edge', 'Caching, TLS, origin shielding, edge functions'),
              ('Route 53', 'DNS with health checks and routing policies', 'Latency, weighted, geolocation and failover routing')),
        h3('Storage and databases'),
        table(('Need', 'Service', 'Trade-off'),
              ('Objects, data lake, backups', 'S3', 'Strong read-after-write consistency; lifecycle classes; request-rate guidance per prefix'),
              ('Block volumes for one instance', 'EBS', 'Low latency; tied to one AZ'),
              ('Shared POSIX file system', 'EFS (or FSx for specific file systems)', 'Shared across instances and AZs; higher cost per GB than S3'),
              ('Relational OLTP', 'RDS (PostgreSQL, MySQL, others) or Aurora', 'Aurora separates compute from a distributed storage layer replicated across three AZs, with fast replicas and failover; RDS is simpler and cheaper for smaller workloads'),
              ('Key-value at any scale', 'DynamoDB', 'Predictable latency, serverless; design for access patterns; transactions limited in scope'),
              ('In-memory cache', 'ElastiCache (Redis OSS / Valkey, Memcached) or MemoryDB', 'MemoryDB adds durability for Redis-compatible primary storage'),
              ('Warehouse', 'Redshift (provisioned or serverless)', 'Columnar MPP; distribution and sort keys matter on provisioned clusters'),
              ('SQL on the lake', 'Athena', 'Serverless, pay per data scanned: partitioning and columnar formats cut cost')),
        h3('Data processing, streaming and integration'),
        table(('Need', 'Service', 'Choose when'),
              ('Serverless Spark ETL', 'Glue', 'Moderate ETL, catalogue integration, minimal operations'),
              ('Managed Hadoop/Spark clusters', 'EMR (on EC2, EKS or Serverless)', 'Large or long-running Spark, custom configuration, cost control with spot'),
              ('Ordered streams with replay', 'Kinesis Data Streams or MSK', 'Kinesis for AWS-native simplicity; MSK when you need the Kafka API and ecosystem'),
              ('Queues and fan-out', 'SQS and SNS', 'Work queues, decoupling, fan-out notifications'),
              ('Event routing', 'EventBridge', 'Routing events between services and SaaS by rules; schedules'),
              ('Database migration and CDC', 'DMS', 'Full load and ongoing replication between databases or into S3/Kinesis'),
              ('Workflows', 'Step Functions', 'Orchestrating services with retries, branching and human steps')),
        h3('Security and operations'),
        table(('Service', 'Use'),
              ('IAM', 'Roles for workloads, least-privilege policies, permission boundaries; SCPs in AWS Organizations for guardrails'),
              ('KMS', 'Customer managed keys, key policies, envelope encryption; every use is logged'),
              ('Secrets Manager', 'Secrets with rotation; Parameter Store for configuration'),
              ('CloudWatch', 'Metrics, logs, alarms, dashboards'),
              ('CloudTrail', 'Audit log of API calls across accounts')),
        h3('AWS-native alternatives to a Databricks-based platform'),
        table(('Capability', 'Databricks-based', 'AWS-native alternative', 'Consideration'),
              ('Batch Spark', 'Jobs on Databricks compute', 'EMR or Glue', 'Operations effort versus platform features'),
              ('Streaming', 'Structured Streaming, Lakeflow declarative pipelines', 'Managed Service for Apache Flink, Glue streaming, EMR', 'Team skills; latency needs'),
              ('Table format and catalogue', 'Delta Lake, Unity Catalog', 'Iceberg on S3, Glue Data Catalog, Lake Formation (S3 Tables for managed Iceberg)', 'Governance features and engine compatibility'),
              ('SQL analytics', 'Databricks SQL warehouses', 'Redshift, Athena', 'Concurrency, cost model'),
              ('ML', 'MLflow, Model Serving, Vector Search', 'SageMaker, Bedrock, OpenSearch vector search', 'Integration with the rest of the platform'),
              ('Orchestration', 'Databricks Workflows', 'Step Functions, MWAA', 'Where most tasks run')),
        arch('An AWS-native serverless data platform: event-driven ingestion, Iceberg tables on S3, governed SQL access',
             ('Ingestion', 'Applications ~> Kinesis Data Streams ~> Firehose: buffer, convert to Parquet ~> S3 bronze\nRDS / on-prem DBs ~> DMS: CDC ~> S3 bronze'),
             ('Processing', 'EventBridge schedule -> Step Functions -> Glue or EMR Serverless: bronze to silver to gold -> Iceberg tables in S3'),
             ('Governance and serving', 'Iceberg tables in S3 -> Glue Data Catalog + Lake Formation -> Athena / Redshift Spectrum -> QuickSight and APIs')),
        answer('I choose AWS services by trade-off: Lambda for event-driven glue, ECS or EKS for services depending on Kubernetes needs, '
               'Aurora or RDS for relational data, DynamoDB for key-based scale, S3 with Iceberg or Delta for the lake, Kinesis or MSK for '
               'streams, SQS and SNS for decoupling, Glue or EMR or Databricks for Spark depending on scale and operations appetite, and IAM '
               'roles, KMS and CloudTrail throughout.'),
        followups(('Glue, EMR or Databricks for a new platform?', 'Glue for modest serverless ETL with minimal operations; EMR for large, '
                   'cost-sensitive Spark with custom control; Databricks when a unified lakehouse platform (governance, SQL, ML, streaming) '
                   'and productivity justify its cost. Compare on a real workload.'),
                  ('Aurora or DynamoDB for an order service?', 'Aurora if orders need relational queries and multi-row transactions; '
                   'DynamoDB if access is by known keys at very high scale with single-item or small transactions.')),
        see(('aws', 'AWS guide'), ('aws-sa', 'AWS Solutions Architect Associate course'), ('aws-sap', 'AWS Solutions Architect Professional course'),
            ('glue', 'AWS Glue guide'), ('emr', 'Amazon EMR guide'), ('redshift', 'Amazon Redshift guide'), ('lambda', 'AWS Lambda guide')),
        refs(('AWS Well-Architected Framework', 'https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html'),
             ('AWS Architecture Center', 'https://aws.amazon.com/architecture/'), ('Amazon Aurora: how storage works', AWSDOC + 'AmazonRDS/latest/AuroraUserGuide/Aurora.Overview.StorageReliability.html'),
             ('AWS Lambda quotas', AWSDOC + 'lambda/latest/dg/gettingstarted-limits.html')),
    )


def multicloud():
    return chapter('sd-cloud-multi', 'Multi-Cloud Architecture', 'Advanced',
        h3('Equivalent capabilities'),
        table(('Capability', 'AWS', 'Microsoft Azure', 'Google Cloud', 'Databricks', 'Snowflake'),
              ('Virtual machines', 'EC2', 'Virtual Machines', 'Compute Engine', 'Clusters on the cloud\'s VMs', 'Managed (virtual warehouses)'),
              ('Containers / Kubernetes', 'ECS, EKS', 'Container Apps, AKS', 'Cloud Run, GKE', '—', 'Snowpark Container Services'),
              ('Functions', 'Lambda', 'Functions', 'Cloud Run functions', '—', '—'),
              ('Object storage', 'S3', 'Blob Storage / ADLS Gen2', 'Cloud Storage', 'Uses the cloud\'s object storage', 'Internal stages; external tables on object storage'),
              ('Relational database', 'RDS, Aurora', 'Azure SQL, Database for PostgreSQL', 'Cloud SQL, AlloyDB, Spanner', 'Lakebase (managed PostgreSQL)', 'Hybrid tables'),
              ('Key-value / document', 'DynamoDB', 'Cosmos DB', 'Firestore, Bigtable', '—', '—'),
              ('Messaging', 'SQS, SNS, EventBridge', 'Service Bus, Event Grid', 'Pub/Sub', '—', '—'),
              ('Streaming', 'Kinesis, MSK', 'Event Hubs (Kafka API)', 'Pub/Sub, Managed Kafka', 'Structured Streaming', 'Snowpipe Streaming, dynamic tables'),
              ('Batch processing', 'Glue, EMR', 'Synapse Spark, Fabric, HDInsight', 'Dataproc, Dataflow', 'Jobs on Spark', 'Snowpark, tasks'),
              ('Warehouse / SQL analytics', 'Redshift, Athena', 'Synapse, Fabric warehouse', 'BigQuery', 'SQL warehouses', 'Virtual warehouses'),
              ('Orchestration', 'Step Functions, MWAA', 'Data Factory, Logic Apps', 'Cloud Composer, Workflows', 'Workflows (Lakeflow Jobs)', 'Tasks'),
              ('Identity and access', 'IAM', 'Entra ID, Azure RBAC', 'Cloud IAM', 'Workspace and Unity Catalog permissions', 'Roles (RBAC)'),
              ('Governance / catalogue', 'Glue Data Catalog, Lake Formation, DataZone', 'Microsoft Purview', 'Dataplex', 'Unity Catalog', 'Horizon'),
              ('Monitoring', 'CloudWatch', 'Azure Monitor', 'Cloud Monitoring and Logging', 'System tables, metrics', 'Account usage views'),
              ('AI / ML', 'SageMaker, Bedrock', 'Azure ML, Azure OpenAI / AI Foundry', 'Vertex AI', 'Mosaic AI, Model Serving', 'Cortex')),
        p('Equivalent does not mean identical: consistency guarantees, limits, pricing models and operational behaviour differ. Map '
          'capabilities, then test the specific behaviour your design depends on.'),
        h3('Portability, lock-in and egress'),
        table(('Concern', 'What it means', 'Mitigation'),
              ('Vendor lock-in', 'Cost and effort to leave a provider', 'Open formats (Parquet, Iceberg, Delta), open APIs (Kafka, PostgreSQL, Kubernetes), infrastructure as code; accept lock-in where the managed service is worth it'),
              ('Interoperability', 'Systems on different clouds sharing data', 'Open table formats with a shared catalogue, Delta Sharing or Iceberg REST catalogues, federation'),
              ('Data egress', 'Providers charge for data leaving their network or region', 'Process data where it lives; replicate once rather than query across clouds; budget transfer costs explicitly'),
              ('Operational complexity', 'Two sets of IAM, networking, monitoring, skills', 'Standardise tooling (Terraform, OpenTelemetry), central identity federation, platform team'),
              ('Resilience', 'Surviving a provider-wide outage', 'Rarely worth active-active across providers; multi-region within one provider covers most needs')),
        warn('Multi-cloud is a cost, not a default. Common good reasons: acquisitions, regulation or data residency, specific best-of-breed '
             'services, or customer requirements. "Avoiding lock-in" alone rarely pays for duplicated platforms; portability through open '
             'formats and standard interfaces is usually enough.', 'Multi-cloud'),
        answer('I map designs onto capabilities, not product names, and keep data in open formats with standard interfaces so moving or '
               'sharing is possible. I adopt multi-cloud only for concrete reasons (regulation, acquisitions, unique services), process data '
               'where it lives to avoid egress, and standardise identity, infrastructure as code and observability across providers.'),
        followups(('A company has data on AWS and its BI team on Azure. How do you connect them?', 'Share governed tables through an open '
                   'protocol (Delta Sharing, Iceberg REST catalogue) or replicate curated gold data once per day to Azure, rather than '
                   'querying raw data across clouds; account for egress in the design.'),
                  ('How do you design for portability without giving up managed services?', 'Put managed services behind thin interfaces in '
                   'your code, keep data in open formats, define infrastructure as code, and document an exit plan per critical service.')),
        see(('cloud', 'Cloud Data Services guide (GCP, Azure, AWS)'), ('azure', 'Azure guide'), ('databricks', 'Databricks and Delta Lake guide')),
        refs(('Microsoft Azure Architecture Center', 'https://learn.microsoft.com/en-us/azure/architecture/'),
             ('Google Cloud Architecture Framework', 'https://cloud.google.com/architecture/framework'),
             ('Delta Sharing protocol', 'https://github.com/delta-io/delta-sharing/blob/main/PROTOCOL.md'),
             ('Apache Iceberg REST catalog spec', 'https://github.com/apache/iceberg/blob/main/open-api/rest-catalog-open-api.yaml')),
    )


def deployment():
    return chapter('sd-cloud-deploy', 'Infrastructure and Deployment Architecture', 'Advanced',
        defs(('Docker image', 'An immutable package of an application and its dependencies; built once, promoted through environments unchanged.'),
             ('Kubernetes', 'Schedules containers onto nodes, restarts them, scales them and routes traffic (Deployments, Services, Ingress, HPA).'),
             ('Infrastructure as code (IaC)', 'Infrastructure defined in version-controlled code (Terraform, CloudFormation, CDK, Pulumi) and applied through reviews and pipelines.'),
             ('Immutable infrastructure', 'Replace servers or containers instead of changing them in place; configuration drift disappears.'),
             ('GitOps', 'The desired state lives in git; an agent (Argo CD, Flux) continuously makes the cluster match it.'),
             ('Feature flags', 'Turn behaviour on or off at runtime per user or percentage, separating deployment from release.')),
        h3('Release strategies'),
        table(('Strategy', 'How', 'Rollback', 'Cost and risk'),
              ('Rolling', 'Replace instances a few at a time', 'Roll forward or back gradually', 'Cheap; mixed versions run together, so changes must be compatible'),
              ('Blue-green', 'Run the new version alongside, switch traffic at once', 'Switch back instantly', 'Double capacity during the switch; database changes still need compatibility'),
              ('Canary', 'Send a small share of traffic to the new version, compare metrics, then expand', 'Route traffic back', 'Needs good metrics and automated analysis'),
              ('Feature flag', 'Deploy dark, enable for a cohort', 'Turn the flag off', 'Flag debt if not cleaned up')),
        py('''
            import random
            random.seed(8)
            def requests(n, error_rate):
                return sum(random.random() < error_rate for _ in range(n))

            def canary_ok(baseline_err, canary_err, n=5_000, max_ratio=1.5, min_abs=0.002):
                b, c = requests(n, baseline_err), requests(n, canary_err)
                rb, rc = b / n, c / n
                ok = rc <= max(rb * max_ratio, rb + min_abs)
                return f"baseline {rb:.2%}, canary {rc:.2%} -> {'promote' if ok else 'roll back'}"

            print("healthy release: ", canary_ok(0.004, 0.0045))
            print("bad release:     ", canary_ok(0.004, 0.02))
        ''', 'A simplified comparison; production canary analysis uses statistical tests over several metrics (errors, latency, saturation) and minimum sample sizes.'),
        h3('Database and schema changes'),
        p('Use the **expand and contract** pattern so every step is compatible with both the old and new code: add the new column or table '
          '(expand), deploy code that writes both and reads the new, backfill, switch reads, then remove the old (contract) in a later '
          'release. Never couple an irreversible schema change to a code deployment you might need to roll back.'),
        h3('Environments, configuration and secrets'),
        ul('Separate accounts or subscriptions per environment (dev, test, prod) with separate credentials; production data does not flow into dev without masking.',
           'One artefact promoted through environments; only configuration differs, injected at deploy time.',
           'Secrets in a secret manager with automatic rotation; applications fetch them at runtime and reload on rotation.',
           'Drift detection on infrastructure (plan in CI shows any manual changes).'),
        untested('''
            # Terraform: an S3 bucket for a data lake layer, versioned, encrypted with a customer managed key, no public access
            resource "aws_s3_bucket" "silver" {
              bucket = "acme-lake-silver-prod"
            }
            resource "aws_s3_bucket_versioning" "silver" {
              bucket = aws_s3_bucket.silver.id
              versioning_configuration { status = "Enabled" }
            }
            resource "aws_s3_bucket_server_side_encryption_configuration" "silver" {
              bucket = aws_s3_bucket.silver.id
              rule {
                apply_server_side_encryption_by_default {
                  sse_algorithm     = "aws:kms"
                  kms_master_key_id = aws_kms_key.lake.arn
                }
              }
            }
            resource "aws_s3_bucket_public_access_block" "silver" {
              bucket                  = aws_s3_bucket.silver.id
              block_public_acls       = true
              block_public_policy     = true
              ignore_public_acls      = true
              restrict_public_buckets = true
            }
        ''', 'Terraform', 'needs an AWS account and the AWS provider; validate with `terraform validate` and review `terraform plan` before applying.'),
        h3('Deploying a data platform'),
        arch('CI/CD for data pipelines: code and infrastructure tested and promoted through isolated environments',
             ('Source control', 'Pull request -> CI: unit tests, lint, data tests on samples, terraform plan'),
             ('Environments', 'CI -> Dev workspace / account -> Test: integration run on masked data -> Prod: approval gate, deploy jobs and infrastructure')),
        ul('Transformations are code with unit tests (pure functions on small DataFrames) and data tests (expectations on outputs).',
           'Jobs, clusters policies, permissions and catalogues are deployed by IaC (Terraform providers for AWS and Databricks, Databricks Asset Bundles).',
           'Pipelines are versioned; the run audit records the code version, so any output can be traced to the code that produced it.',
           'Rollback means redeploying the previous version and, if data was written, restoring tables to a previous version and replaying.'),
        answer('I build immutable artefacts once and promote them through isolated environments, define infrastructure as code with reviewed '
               'plans, release with canaries or blue-green plus automated metric checks, separate deployment from release with feature flags, '
               'make schema changes with expand and contract, and keep secrets in a manager with rotation. Data platforms get the same '
               'treatment, with data tests and table restore as part of rollback.'),
        followups(('A canary looks healthy but the bug only affects 0.1% of users. How do you catch it?', 'Segment canary metrics by the '
                   'affected dimension (client version, region, tenant), include business metrics, and extend the bake time for risky changes.'),
                  ('How do you roll back a pipeline that already wrote bad data?', 'Redeploy the previous version, restore affected tables to '
                   'the last good version (time travel or backups), replay from bronze, and reconcile.')),
        see(('devops', 'DevOps for Data Engineering guide'), ('k8s', 'Kubernetes guide')),
        refs(('Terraform documentation', 'https://developer.hashicorp.com/terraform/docs'), ('Kubernetes documentation', 'https://kubernetes.io/docs/home/'),
             ("Amazon Builders' Library: Automating safe, hands-off deployments", 'https://aws.amazon.com/builders-library/automating-safe-hands-off-deployments/'),
             ('Martin Fowler: Blue-green deployment', 'https://martinfowler.com/bliki/BlueGreenDeployment.html'),
             ('Databricks Asset Bundles', 'https://docs.databricks.com/aws/en/dev-tools/bundles/')),
    )


def chapters():
    return [aws(), multicloud(), deployment()]
