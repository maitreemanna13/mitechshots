"""Turns the Data Architect card into a platform-neutral Enterprise Data Architect card."""
from docmerge import *

def step(n, lead, text):
    return p(f'<strong>{n}. {lead}</strong> {text}')

ROLE_EXTRA = [
 h3('Thinking across the whole enterprise'),
 p('An enterprise data architect is not tied to one product. A large company usually runs several platforms at once: an ERP on Oracle or SAP, a CRM in the cloud, a warehouse on Snowflake or BigQuery, a lakehouse on Databricks, Kafka for events and Power BI or Tableau for reporting. The architect\'s job is to make them work together under one set of rules, and to choose new technology for good reasons rather than habit.'),
 table(['Skill area', 'What to know'], [
  ['Platforms', 'AWS, Azure and Google Cloud data services; Databricks, Snowflake; on-premise databases'],
  ['Architecture styles', 'Warehouse, lake, lakehouse, data mesh, data fabric, federation'],
  ['Integration', 'Batch, CDC, streaming, APIs, replication and virtualisation'],
  ['Governance and security', 'Catalogs, classification, access models, encryption, audit, privacy law'],
  ['Data management', 'Modelling, quality, MDM, metadata, lineage, lifecycle'],
  ['Delivery', 'Cost, migration, vendor selection, roadmaps, stakeholder management'],
 ]),
 h3('Frameworks worth knowing'),
 table(['Framework', 'What it gives you'], [
  ['TOGAF', 'An enterprise architecture method (the ADM cycle), where data architecture is one of four domains'],
  ['Zachman Framework', 'A grid for describing an enterprise from different viewpoints'],
  ['DAMA-DMBOK', 'The body of knowledge for data management, with governance at the centre'],
  ['DCAM (EDM Council)', 'A capability model for assessing data management maturity'],
  ['Cloud well-architected frameworks', 'AWS, Azure and Google Cloud guidance on reliability, security, cost and performance'],
 ]),
 p('You rarely follow a framework rigidly, but interviewers expect you to know them, and they give a shared vocabulary with enterprise architects and auditors.'),
]

PLATFORM_MAP = [
 h3('The same layers on every platform'),
 p('The layers stay the same whichever vendor you choose; only the product names change. This map is the most useful single table for an architect working across clouds.'),
 table(['Layer', 'AWS', 'Azure', 'Google Cloud'], [
  ['Object storage', 'S3', 'ADLS Gen2, OneLake', 'Cloud Storage'],
  ['Warehouse', 'Redshift', 'Fabric Warehouse, Synapse', 'BigQuery'],
  ['Spark and lakehouse', 'EMR, Glue', 'Fabric Spark, Azure Databricks', 'Dataproc'],
  ['Batch integration', 'Glue, AppFlow', 'Data Factory', 'Dataflow, Data Fusion'],
  ['Change data capture', 'DMS', 'Data Factory, Fabric mirroring', 'Datastream'],
  ['Streaming', 'Kinesis, MSK', 'Event Hubs', 'Pub/Sub'],
  ['Orchestration', 'MWAA (Airflow), Step Functions', 'Data Factory', 'Cloud Composer (Airflow)'],
  ['Catalog and governance', 'Glue Data Catalog, Lake Formation, SageMaker Catalog', 'Microsoft Purview', 'Knowledge Catalog (formerly Dataplex)'],
  ['Identity', 'IAM, IAM Identity Center', 'Microsoft Entra ID', 'Cloud IAM'],
  ['Keys and secrets', 'KMS, Secrets Manager', 'Key Vault', 'Cloud KMS, Secret Manager'],
  ['Sensitive data discovery', 'Macie', 'Purview', 'Sensitive Data Protection'],
  ['Audit', 'CloudTrail', 'Azure Monitor, activity logs', 'Cloud Audit Logs'],
  ['BI', 'QuickSight', 'Power BI', 'Looker'],
  ['Machine learning', 'SageMaker', 'Azure Machine Learning', 'Vertex AI'],
 ]),
 p('Databricks and Snowflake run on all three clouds, and Kafka (or Confluent), Airflow, dbt and Tableau run almost anywhere. These cross-cloud tools are often chosen precisely to avoid being tied to one cloud.'),
 note('Cloud product names change often. For example, Google renamed Dataplex to Knowledge Catalog in April 2026, and AWS has moved DataZone into SageMaker. Check current names when writing a design document.'),
]

STYLES = ('styles', 'Architecture Styles', [
 p('Before choosing products, an architect chooses a style: where data is stored, who owns it, and how it is accessed. Most enterprises combine several.'),
 table(['Style', 'Idea', 'Strengths', 'Weaknesses'], [
  ['Data warehouse', 'Structured, modelled data in one SQL engine', 'Fast, trusted reporting; mature tooling', 'Poor for raw, unstructured or ML data'],
  ['Data lake', 'Store everything as files in cheap storage', 'Cheap, flexible, any format', 'Becomes a "data swamp" without governance'],
  ['Lakehouse', 'Lake storage with warehouse features through open table formats', 'One copy for BI and ML; ACID on files', 'Needs discipline in layout and governance'],
  ['Data mesh', 'Domains own and publish their data as products', 'Scales ownership across a large company', 'Needs mature teams and shared standards'],
  ['Data fabric', 'A metadata-driven layer connecting data wherever it lives', 'Unified access and governance across systems', 'Depends on rich metadata; vendor-heavy'],
  ['Federation', 'Query data in place (virtualisation), without copying', 'Fast to deliver, no duplication', 'Slower queries; load on source systems'],
 ]),
 h3('Operational and analytical data'),
 table(['Aspect', 'Operational (OLTP)', 'Analytical (OLAP)'], [
  ['<span style="white-space: nowrap;">Purpose</span>', 'Run the business: place orders', 'Understand the business: revenue trends'],
  ['<span style="white-space: nowrap;">Queries</span>', 'Many small reads and writes', 'Few large scans and aggregations'],
  ['Design', 'Normalised, row-oriented', 'Dimensional or wide, column-oriented'],
  ['<span style="white-space: nowrap;">Examples</span>', 'PostgreSQL, Oracle, SQL Server, DynamoDB', 'Snowflake, BigQuery, Redshift, Databricks SQL'],
 ]),
 p('Keeping them separate protects the order system from heavy reports. Data moves from operational to analytical systems through the integration patterns in the next section.'),
 h3('Open table formats: the key to avoiding lock-in'),
 p('Delta Lake, Apache Iceberg and Apache Hudi add transactions, schema evolution and time travel to Parquet files in your own storage. Because the format is open, several engines can read the same data: Spark, Trino, Snowflake, BigQuery, Athena, Fabric and Databricks all read Iceberg or Delta to some degree. Catalogs that speak the <strong>Iceberg REST</strong> protocol, such as Apache Polaris, Unity Catalog and Snowflake\'s catalog, let engines share one table definition. For an architect, this separates the choice of storage from the choice of engine.'),
 note('Compare the formats in the Delta Lake, Apache Iceberg and Apache Hudi cards. Interoperability features change quickly, so check current support for each engine before committing.'),
])

INTEGRATION = ('integration', 'Data Integration Patterns', [
 p('Moving data between systems is where most enterprise complexity lives. The right pattern depends on how fresh the data must be and how much load the source can take.'),
 table(['Pattern', 'How it works', 'Freshness', 'Use when'], [
  ['Batch ETL', 'Extract, transform on a separate engine, then load', 'Hours', 'Legacy warehouses, heavy cleansing before load'],
  ['Batch ELT', 'Load raw data, transform inside the platform', 'Hours', 'Modern warehouses and lakehouses'],
  ['Change data capture', 'Read the database transaction log for inserts, updates and deletes', 'Seconds to minutes', 'Keeping copies of operational databases in sync'],
  ['Event streaming', 'Applications publish events to a log such as Kafka', 'Seconds', 'Clickstreams, IoT, event-driven systems'],
  ['APIs', 'Call a service for data on request', 'Real time', 'SaaS sources, small lookups'],
  ['Replication and mirroring', 'Copy whole tables or databases continuously', 'Near real time', 'Moving operational data into analytics'],
  ['Virtualisation', 'Query in place across systems', 'Live', 'Quick access without new pipelines'],
  ['Reverse ETL', 'Push analytics results back into business apps', 'Hours', 'Sending scores or segments to a CRM'],
 ]),
 h3('Tools by pattern'),
 table(['Pattern', 'Commercial and cloud', 'Open source'], [
  ['ETL and ELT', 'Informatica, Talend, Fivetran, Matillion, Azure Data Factory, AWS Glue', 'Airbyte, Apache NiFi, Spark, dbt'],
  ['CDC', 'Oracle GoldenGate, Qlik Replicate, AWS DMS, Datastream, Fivetran', 'Debezium with Kafka Connect'],
  ['Streaming', 'Confluent, Amazon MSK and Kinesis, Event Hubs, Pub/Sub', 'Apache Kafka, Apache Flink, Spark Structured Streaming'],
  ['Virtualisation', 'Denodo, Starburst, Dremio', 'Trino, Presto'],
  ['Reverse ETL', 'Hightouch, Census', 'Custom jobs'],
  ['Orchestration', 'Databricks Jobs, Azure Data Factory, Step Functions', 'Apache Airflow, Dagster, Prefect'],
 ]),
 h3('How the retailer combines them'),
 ul(['Orders database to bronze: <strong>CDC</strong>, because orders change and finance needs them within minutes',
     'Website clicks: <strong>event streaming</strong> through Kafka',
     'Supplier prices from a partner: an <strong>API</strong>, pulled hourly',
     'CRM: <strong>batch ELT</strong> through a managed connector each night',
     'Customer churn scores back to the CRM: <strong>reverse ETL</strong>']),
 note('CDC captures deletes, which matters for privacy: when a customer is deleted at the source, the delete flows to the analytics copy. Plain batch snapshots miss deletes unless you compare full extracts.'),
])

CATALOG_MAP = [
 h3('Catalogs on other platforms'),
 table(['Platform', 'Technical catalog', 'Enterprise or business catalog'], [
  ['Databricks', 'Unity Catalog', 'Unity Catalog, or an external catalog'],
  ['Snowflake', 'Snowflake Horizon (built in)', 'Horizon, or an external catalog'],
  ['AWS', 'Glue Data Catalog', 'SageMaker Catalog (formerly DataZone)'],
  ['Azure', 'Fabric and OneLake catalog', 'Microsoft Purview'],
  ['Google Cloud', 'BigQuery metadata', 'Knowledge Catalog (formerly Dataplex)'],
  ['Open source', 'Hive Metastore, Apache Polaris (Iceberg REST)', 'DataHub, OpenMetadata, Amundsen'],
 ]),
 p('The architectural decision is which catalog is the <strong>source of truth</strong> for each kind of metadata. A common answer: each platform\'s own catalog enforces access, and one enterprise catalog collects metadata, glossary and lineage from all of them.'),
]

CLASSIFY_EXTRA = [
 h3('Finding sensitive data automatically'),
 p('In a large estate you cannot tag every column by hand. Discovery tools scan data and suggest classifications, which stewards then confirm.'),
 table(['Platform', 'Discovery tool'], [
  ['AWS', 'Amazon Macie (S3)'],
  ['Azure and multi-cloud', 'Microsoft Purview'],
  ['Google Cloud', 'Sensitive Data Protection'],
  ['Snowflake', 'Built-in data classification'],
  ['Databricks', 'Data classification in Unity Catalog'],
  ['Multi-platform', 'BigID, Collibra, Informatica, Immuta, Privacera'],
 ]),
]

PRIVACY_EXTRA = [
 h3('Erasure on other platforms'),
 p('Every modern platform keeps deleted data for a while to protect against mistakes, so the Delta lesson applies everywhere: a DELETE is only the first step, and the erasure is complete once the recovery copies expire.'),
 table(['Platform', 'Where deleted data survives', 'How it is finally removed'], [
  ['Delta Lake', 'Old versions for time travel', 'VACUUM after the retention period'],
  ['Apache Iceberg', 'Old snapshots', 'Expire snapshots, then remove orphan files'],
  ['Snowflake', 'Time Travel (up to 90 days on Enterprise), then 7 days of Fail-safe', 'Expires automatically; shorten Time Travel on sensitive tables'],
  ['BigQuery', 'Time travel window (up to 7 days), then fail-safe', 'Expires automatically'],
  ['S3, ADLS, GCS', 'Object versions and soft delete, if enabled', 'Lifecycle rules for old versions'],
  ['Backups and exports', 'Snapshots, extracts, test copies', 'Your own retention schedule'],
 ]),
 note('Document these windows in your privacy notice and erasure process, because "deleted" usually means "deleted from live use now, and from recovery copies within a known period".'),
 h3('Data residency and cross-border transfers'),
 p('Many laws care about <strong>where</strong> personal data is stored and processed. GDPR restricts transfers outside the EU unless safeguards are in place, and India\'s DPDP Act lets the government restrict transfers to certain countries. For an architect this becomes concrete: choose cloud regions deliberately, keep EU customers\' personal data in an EU region, and make sure backups, logs, support access and analytics copies follow the same rule. Aggregated or anonymised data can usually move more freely.'),
]

SECURITY_NEUTRAL = [
 h3('Implementation steps on any platform'),
 p('Whatever the vendor, security is implemented in the same order. The Databricks example below and the other platforms after it all follow these steps.'),
 table(['#', 'Step', 'Done when'], [
  ['1', 'Federate identity from one identity provider (Entra ID, Okta, Ping)', 'No local accounts; MFA everywhere'],
  ['2', 'Create role-based groups and service identities', 'People and jobs are in groups, not granted directly'],
  ['3', 'Grant least privilege to groups', 'Every grant has an owner and a reason'],
  ['4', 'Classify and tag sensitive data', 'Personal data columns are tagged'],
  ['5', 'Apply masking and row-level rules, ideally by tag', 'Analysts cannot see raw personal data'],
  ['6', 'Encrypt at rest and in transit, with managed keys where needed', 'Key ownership documented'],
  ['7', 'Isolate the network', 'No public endpoints for data services'],
  ['8', 'Move secrets to a vault', 'No passwords in code or config'],
  ['9', 'Centralise audit logs and alerts', 'You can answer "who read this?" in minutes'],
  ['10', 'Review access regularly', 'Quarterly certification by data owners'],
 ]),
 p('This approach is often called <strong>zero trust</strong>: never trust a request because of where it comes from, verify every identity, and give the least access needed.'),
 h3('Example: implementing it on Databricks'),
]

SECURITY_OTHERS = [
 h3('The same controls on other platforms'),
 p('Here is the email mask and the regional row filter from the Databricks example, on the other major platforms. The pattern is the same everywhere: a policy object, attached to a column or table, deciding per user at query time.'),
 p('<strong>Snowflake</strong> uses masking policies and row access policies, both requiring Enterprise Edition or higher. A masking policy can also be attached to a tag, so every tagged column is masked.'),
 pre('''
CREATE OR REPLACE MASKING POLICY email_mask AS (val STRING) RETURNS STRING ->
  CASE
    WHEN CURRENT_ROLE() IN ('CRM_OWNER') THEN val
    ELSE '*********'
  END;

ALTER TABLE customers MODIFY COLUMN email SET MASKING POLICY email_mask;

CREATE OR REPLACE ROW ACCESS POLICY region_policy
AS (region VARCHAR) RETURNS BOOLEAN ->
  CURRENT_ROLE() = 'SALES_ALL'
  OR (region = 'IN' AND CURRENT_ROLE() = 'SALES_INDIA');

ALTER TABLE sales ADD ROW ACCESS POLICY region_policy ON (region);'''),
 p('<strong>Google BigQuery</strong> uses row access policies that grant rows to principals, and <strong>policy tags</strong> for column-level security and data masking. Data masking is applied on top of row-level security.'),
 pre('''
CREATE ROW ACCESS POLICY india_rows
ON retail.sales
GRANT TO ("group:sales-india@example.com")
FILTER USING (region = "IN");

CREATE ROW ACCESS POLICY all_rows
ON retail.sales
GRANT TO ("group:sales-all@example.com")
FILTER USING (TRUE);'''),
 note('In BigQuery, creating the first row access policy hides all rows from anyone not granted, which is why the second policy gives full access back to the right group.'),
 p('<strong>AWS Lake Formation</strong> controls access to data in S3 through the Glue Data Catalog. <strong>Data filters</strong> provide column, row and cell-level security when granting SELECT, and are enforced in Athena, Redshift Spectrum, EMR and Glue. <strong>LF-Tags</strong> give tag-based access control: a user whose granted tags match a resource\'s tags can access it.'),
 p('<strong>Microsoft</strong> offers controls in several places. Fabric\'s OneLake security defines roles with row-level rules, written as SQL predicates, and column-level rules on Delta tables. Azure SQL and SQL Server provide dynamic data masking and row-level security:'),
 pre('''
-- SQL Server / Azure SQL: mask a column
ALTER TABLE dbo.Customers
  ALTER COLUMN Email ADD MASKED WITH (FUNCTION = 'email()');

-- Row-level security: a predicate function plus a security policy
CREATE FUNCTION security.fn_region(@region NVARCHAR(10))
RETURNS TABLE WITH SCHEMABINDING AS
RETURN SELECT 1 AS allowed
WHERE IS_MEMBER('sales-all') = 1
   OR (@region = 'IN' AND IS_MEMBER('sales-india') = 1);

CREATE SECURITY POLICY security.RegionFilter
  ADD FILTER PREDICATE security.fn_region(Region) ON dbo.Sales
  WITH (STATE = ON);'''),
 p('<strong>PostgreSQL</strong> has row-level security built in:'),
 pre('''
ALTER TABLE sales ENABLE ROW LEVEL SECURITY;

CREATE POLICY region_access ON sales
  USING (region = current_setting('app.region'));'''),
 note('These examples follow each vendor\'s documentation and were not run here. Masking in SQL Server is a display-level control: users with ad hoc query access can sometimes infer values, so combine it with permissions.'),
 h3('Cross-platform security comparison'),
 table(['Control', 'Databricks', 'Snowflake', 'BigQuery', 'AWS', 'Microsoft'], [
  ['Grants', 'Unity Catalog GRANT', 'Roles and GRANT', 'IAM roles', '<span style="white-space: nowrap;">Lake Formation</span>, IAM', 'Workspace roles, SQL GRANT'],
  ['Column masks', 'Column masks', 'Masking policies', 'Policy tags, masking', 'Data filters', 'OneLake CLS, DDM'],
  ['Row filters', 'Row filters', 'Row access policies', 'Row access policies', 'Data filters', 'OneLake RLS, SQL RLS'],
  ['Tag-based policies', 'ABAC with governed tags', 'Tag-based masking', 'Policy tags', 'LF-Tags', 'Purview policies'],
  ['Audit', 'system.access.audit', 'ACCESS_HISTORY', 'Cloud Audit Logs', 'CloudTrail', 'Purview audit, Monitor'],
 ]),
 p('When data lives on several platforms, the risk is <strong>inconsistent rules</strong>: an email masked in Snowflake but visible in a copy on S3. Mitigations are to tag sensitive data consistently everywhere, generate policies from one definition (in code, or with a cross-platform tool such as Immuta or Privacera), and use lineage to find unprotected copies.'),
]

LINEAGE_EXTRA = [
 h3('Lineage on other platforms'),
 table(['Platform', 'Native lineage', 'Notes'], [
  ['Databricks', 'Unity Catalog, automatic', 'System tables keep 395 days'],
  ['Snowflake', 'ACCESS_HISTORY view, plus a lineage graph in Snowsight', 'Column lineage needs Enterprise Edition; 365 days of history'],
  ['Google Cloud', 'Knowledge Catalog data lineage', 'Automatic for BigQuery jobs; kept 30 days; accepts OpenLineage events'],
  ['Azure', 'Microsoft Purview', 'Scans many sources; Databricks via Unity Catalog scans'],
  ['AWS', 'SageMaker Catalog and partner tools', 'Often filled in with OpenLineage-based tools'],
  ['Open-source Spark', 'OpenLineage listener, Spline', 'Sends events to Marquez, DataHub or others'],
  ['dbt', 'Built-in model graph', 'Model-level; dbt platform adds column-level'],
 ]),
 p('In Snowflake, column lineage is recorded in the <code>objects_modified</code> field of ACCESS_HISTORY, and can be flattened into source-to-target pairs:'),
 pre('''
SELECT ah.query_start_time,
       om.value:"objectName"::STRING    AS target_table,
       col.value:"columnName"::STRING   AS target_column,
       src.value:"objectName"::STRING   AS source_table,
       src.value:"columnName"::STRING   AS source_column
FROM snowflake.account_usage.access_history ah,
     LATERAL FLATTEN(ah.objects_modified) om,
     LATERAL FLATTEN(om.value:"columns") col,
     LATERAL FLATTEN(col.value:"directSources") src
WHERE ah.query_start_time >= DATEADD(day, -30, CURRENT_TIMESTAMP());'''),
 note('The Snowflake query follows the structure in Snowflake\'s documentation and was not run here. Retention differs widely between platforms, from 30 days to over a year, so copy lineage into your own store if audits need longer history.'),
]

AI = ('ai', 'Data Architecture for AI', [
 p('AI raises the stakes for everything above. A model trained on personal data, or a chatbot that retrieves documents a user should not see, turns a governance gap into a visible incident.'),
 table(['Component', 'Purpose', 'Examples'], [
  ['Feature store', 'Reusable, consistent features for training and serving', 'Databricks Feature Store, SageMaker Feature Store, Vertex AI Feature Store, Feast'],
  ['Vector database', 'Stores embeddings for semantic search and retrieval', 'pgvector, OpenSearch, Azure AI Search, Mosaic AI Vector Search, Pinecone'],
  ['Model registry', 'Versioned models with lineage to data and code', 'MLflow, SageMaker, Vertex AI, Azure ML'],
  ['Monitoring', 'Drift, quality and safety of predictions', 'Platform monitoring tools, Evidently'],
 ]),
 h3('Governance rules for AI data'),
 ul(['<strong>Permission-aware retrieval:</strong> a retrieval-augmented (RAG) assistant must only return documents the asking user may read; filter by the user\'s permissions at query time, not when building the index',
     '<strong>Redact before embedding:</strong> remove or mask personal data before documents become embeddings, since embeddings are hard to delete selectively',
     '<strong>Lineage from data to model:</strong> record which data version trained each model, so you can retrain after an erasure request or a quality issue',
     '<strong>Purpose and consent:</strong> data collected for orders may not be lawful to use for training without a proper basis',
     '<strong>Regulation:</strong> the EU AI Act sets duties by risk level, phased in from 2025, so classify AI use cases as well as data']),
])

SELECTION = ('selection', 'Choosing Technology and Migrating', [
 h3('How to evaluate a platform'),
 p('Score options against agreed criteria rather than preferences. Weight the criteria first, with stakeholders, then score each option, and record the result in an ADR.'),
 table(['Criterion', 'Questions'], [
  ['Fit', 'Does it meet the non-functional requirements and main use cases?'],
  ['Total cost of ownership', 'Licences, compute, storage, people, training and migration together'],
  ['Openness', 'Open formats and APIs? How hard is it to leave?'],
  ['Security and compliance', 'Certifications, regions, encryption, audit'],
  ['Skills', 'Can the current team use it, or hire for it?'],
  ['Ecosystem', 'Connectors, partners, community'],
  ['Vendor', 'Roadmap, support, financial stability'],
 ]),
 h3('Build, buy or assemble'),
 table(['Option', 'Good when', 'Risk'], [
  ['Buy a managed platform', 'Speed matters and needs are common', 'Cost and lock-in'],
  ['Assemble open source', 'Strong engineering team, unusual needs', 'Operating effort'],
  ['Build custom', 'It is a genuine competitive advantage', 'Maintenance forever'],
 ]),
 h3('Migrating to the cloud'),
 table(['Strategy', 'Meaning', 'Example'], [
  ['Rehost (lift and shift)', 'Move as is to cloud servers', 'Oracle on a cloud VM'],
  ['Replatform', 'Small changes to use managed services', 'Oracle to a managed database service'],
  ['Refactor or re-architect', 'Redesign for the cloud', 'Teradata warehouse to a lakehouse'],
  ['Repurchase', 'Replace with a SaaS product', 'Custom CRM to Salesforce'],
  ['Retire', 'Switch off what nobody uses', 'Old reports found through lineage'],
  ['Retain', 'Keep on premise for now', 'Mainframe with strict constraints'],
 ]),
 p('A warehouse migration usually runs in this order, because each step reduces risk for the next:'),
 step(1, 'Inventory.', 'List tables, jobs, reports and users. Usage logs and lineage show what is actually used, and often a third can be retired.'),
 step(2, 'Design the target.', 'Choose the style, platform and standards, and record them as ADRs.'),
 step(3, 'Move data first.', 'Bulk copy history, then keep it in sync with CDC.'),
 step(4, 'Convert logic.', 'Translate SQL and ETL, starting with a pilot domain. Conversion tools help, but always test the output.'),
 step(5, 'Run in parallel.', 'Run old and new side by side and reconcile results, such as row counts, totals and key reports.'),
 step(6, 'Cut over and decommission.', 'Switch users domain by domain, then turn off the old system so you stop paying for both.'),
])

DR_EXTRA = [
 table(['Platform', 'Recovery features'], [
  ['Databricks', 'Deep clone, cloud storage replication, workspace configuration as code'],
  ['Snowflake', 'Time Travel and Fail-safe, database replication and failover across regions'],
  ['BigQuery', 'Time travel window, cross-region dataset replication'],
  ['Object storage', 'S3 cross-region replication, Azure geo-redundant storage, GCS dual and multi-region buckets'],
  ['Databases', 'Read replicas, point-in-time restore, cross-region replicas'],
 ]),
]

FAQ_EXTRA = [
 ['Warehouse vs lake vs lakehouse?', 'A warehouse holds modelled data in one SQL engine; a lake stores any files cheaply; a lakehouse adds transactions and governance to lake storage with open table formats'],
 ['Data mesh vs data fabric?', 'Mesh is an organisational model, with domains owning data products; fabric is a technology layer that uses metadata to connect and govern data across systems'],
 ['How do you avoid vendor lock-in?', 'Open table formats, open catalogs, standard SQL, infrastructure as code, and keeping data in storage you control'],
 ['ETL vs ELT?', 'ETL transforms before loading; ELT loads raw data and transforms inside the target platform'],
 ['Why use CDC?', 'It streams inserts, updates and deletes from the transaction log with little load on the source, and keeps copies current'],
 ['How do you keep security consistent across Snowflake, Databricks and S3?', 'One classification scheme, the same tags everywhere, policies generated from one definition, central audit, and lineage to find unprotected copies'],
 ['How do you handle data residency?', 'Choose regions per law, keep personal data in-region including backups and logs, and move only aggregated or anonymised data across borders'],
 ['How would you migrate an on-premise warehouse to the cloud?', 'Inventory with usage data, design the target, move data then sync with CDC, convert logic, run in parallel and reconcile, then cut over by domain and decommission'],
 ['How do you choose between cloud platforms?', 'Weighted criteria agreed with stakeholders: fit, total cost, openness, security, skills, ecosystem and vendor, recorded in an ADR'],
 ['What changes for AI workloads?', 'Permission-aware retrieval, redaction before embedding, lineage from data to model, and checking the purpose and consent of training data'],
 ['What is zero trust?', 'Never trusting a request because of its network location: verify every identity and grant least privilege'],
]

def apply(sections):
    out = []
    for sid, title, blocks in sections:
        blocks = list(blocks)
        if sid == 'role':
            blocks += ROLE_EXTRA
        if sid == 'platform':
            i = next(k for k, b in enumerate(blocks) if 'decisions an architect records' in b)
            blocks = blocks[:i] + PLATFORM_MAP + blocks[i:]
            blocks = [b.replace('Lakeflow Connect, Auto Loader, Structured Streaming', 'CDC, batch connectors, streaming (Kafka, Kinesis, Event Hubs)')
                       .replace('Delta tables on cloud storage', 'Open table formats on object storage, or a cloud warehouse')
                       .replace('Spark / Photon, dbt, Lakeflow Declarative Pipelines', 'Spark, SQL warehouses, dbt, stream processors')
                       .replace('BI dashboards, Genie, ML models, Delta Sharing, APIs', 'BI tools, ML models, data sharing, APIs, reverse ETL') for b in blocks]
        if sid == 'metadata':
            blocks += CATALOG_MAP
        if sid == 'classification':
            blocks += CLASSIFY_EXTRA
        if sid == 'privacy':
            blocks += PRIVACY_EXTRA
        if sid == 'security':
            i = next(k for k, b in enumerate(blocks) if 'Implementing it on Databricks, step by step' in b)
            j = next(k for k, b in enumerate(blocks) if '>Without Databricks<' in b)
            blocks = blocks[:i] + SECURITY_NEUTRAL + blocks[i + 1:j] + SECURITY_OTHERS
        if sid == 'lineage':
            i = next(k for k, b in enumerate(blocks) if '>Other lineage tools<' in b)
            blocks = blocks[:i] + LINEAGE_EXTRA + blocks[i:]
        if sid == 'resilience':
            i = next(k for k, b in enumerate(blocks) if 'DEEP CLONE' in b)
            blocks = blocks[:i + 1] + DR_EXTRA + blocks[i + 1:]
        if sid == 'roadmap':
            blocks = [b.replace('Unity Catalog for all tables; identity sync; groups; service principals',
                                'A central catalog per platform (Unity Catalog, Lake Formation, Purview, Horizon); identity sync; groups')
                       .replace('Governed tags; tag personal data; unverified-by-default', 'One tag scheme on every platform; discovery scans; unverified-by-default')
                       .replace('Least-privilege grants; ABAC masks and row filters; secrets', 'Least-privilege grants; tag-based masks and row filters; secrets')
                       .replace('Lineage in Unity Catalog; OpenLineage and a central catalog for other systems', 'Native lineage per platform, OpenLineage for custom jobs, one enterprise catalog')
                       .replace('the lineage system table shows every table it reaches', 'lineage shows every table it reaches, on every platform') for b in blocks]
        if sid == 'faq':
            blocks = [b.replace('</sc-raw-tbody>', ''.join(
                '<sc-raw-tr><sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + q + '</sc-raw-td>'
                '<sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + a + '</sc-raw-td></sc-raw-tr>'
                for q, a in FAQ_EXTRA) + '</sc-raw-tbody>') for b in blocks]
        out.append((sid, title, blocks))
        if sid == 'platform':
            out += [STYLES, INTEGRATION]
        if sid == 'lineage':
            pass
        if sid == 'resilience':
            out += [AI, SELECTION]
    return out
