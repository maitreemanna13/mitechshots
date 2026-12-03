import re, sys
from docmerge import *

ROOT = sys.argv[1]

def step(n, lead, text):
    return p(f'<strong>{n}. {lead}</strong> {text}')

def qa(n, question, answer):
    return p(f'<strong>Q{n}. {question}</strong><br>{answer}')

sections = [
 ('role', 'What a Data Architect Does', [
  p('A <strong>data architect</strong> designs how an organisation\'s data is collected, stored, connected, protected and used, so that many teams can build on it safely. Data engineers build pipelines; the architect decides the rules and the structure those pipelines fit into.'),
  table(['Role', 'Main question', 'Typical output'], [
   ['Data engineer', 'How do I move and transform this data?', 'Pipelines, jobs, tables'],
   ['Data modeler', 'How should this data be structured?', 'Logical and physical models'],
   ['Data architect', 'How does all our data fit together, safely, at scale?', 'Platform design, standards, policies, decisions'],
   ['Data governance lead', 'Who owns the data, and which rules apply?', 'Policies, roles, glossary'],
  ]),
  p('This card continues the online retailer from the Data Modelling and dbt cards. The sales mart works. But the company has grown to 40 pipelines and three teams, it now holds customer data from India and Europe, and an auditor has asked a simple question: <em>"Who can see customer emails, and where does that data go?"</em> Nobody can answer it quickly. Answering it properly is the architect\'s job, and each section below solves part of it.'),
  table(['Responsibility', 'Covered in'], [
   ['Overall platform design', 'The platform at a glance'],
   ['Who owns and defines data', 'Data governance, metadata and catalogs'],
   ['Which data is sensitive', 'Data classification'],
   ['Legal duties for personal data', 'Data privacy'],
   ['Who can access what', 'Data security'],
   ['Where data comes from and goes', 'Data lineage'],
   ['Whether the data is right', 'Data quality'],
   ['Recovering from failure, controlling cost', 'Resilience, lifecycle and cost'],
  ]),
 ]),

 ('platform', 'The Platform at a Glance', [
  p('An architect first draws the whole platform, because every later decision has to fit into it. The layers in the middle carry data; the band underneath applies to all of them, which is why governance and security cannot be added to one pipeline at a time.'),
  pre('''
 SOURCES        Orders DB   CRM    ERP    Clickstream (Kafka)   Partner APIs
                    │        │      │          │                    │
 INGESTION      Lakeflow Connect, Auto Loader, Structured Streaming
                    │
 STORAGE        Bronze (raw)  ─►  Silver (clean)  ─►  Gold (business)
                Delta tables on cloud storage
                    │
 PROCESSING     Spark / Photon, dbt, Lakeflow Declarative Pipelines
                    │
 SERVING        BI dashboards, Genie, ML models, Delta Sharing, APIs
 ───────────────────────────────────────────────────────────────────────
 ACROSS ALL     Governance │ Catalog │ Security │ Lineage │ Quality │ Cost'''),
  note('The data movement patterns behind this picture, such as Lambda, Kappa and medallion, are covered in the Data Architecture Patterns card.'),
  h3('The decisions an architect records'),
  p('Big choices should be written down with their reasons, as an <strong>architecture decision record (ADR)</strong>. When someone asks in two years why the company chose Delta over Iceberg, the answer is in the record, not in a person\'s memory.'),
  pre('''
ADR-007: Use Unity Catalog as the single governance layer

Status:   Accepted (2026-03-14)
Context:  Three teams manage access separately; an audit could not
          list who can read customer emails.
Decision: Register every table in Unity Catalog. Grant access to
          groups, never users. Tag personal data with governed tags.
Options:  Per-workspace Hive metastore (rejected: no central audit),
          external catalog only (rejected: no enforcement).
Impact:   All new tables must be Unity Catalog managed tables.
          Existing Hive tables are migrated by June.'''),
  h3('Non-functional requirements'),
  p('Most architecture is driven by requirements that are not features. Agree on these numbers early, because they decide cost and design.'),
  table(['Requirement', 'Question', 'Retailer example'], [
   ['Freshness', 'How old can the data be?', 'Sales by 7 a.m.; stock every 5 minutes'],
   ['Availability', 'How much downtime is acceptable?', '99.5% for dashboards'],
   ['Recovery (RPO)', 'How much data can we lose?', '1 hour'],
   ['Recovery (RTO)', 'How fast must we recover?', '4 hours'],
   ['Retention', 'How long do we keep data?', 'Orders 8 years; logs 90 days'],
   ['Compliance', 'Which laws apply?', 'DPDP Act, GDPR, PCI DSS'],
   ['Scale', 'How big will it get?', '5 TB now, 40 TB in 3 years'],
   ['Cost', 'What is the budget?', 'Cost per team visible each month'],
  ]),
 ]),

 ('governance', 'Data Governance', [
  p('<strong>Data governance</strong> is the set of roles, rules and processes that decide how data is owned, defined, protected and used. Tools enforce it, but governance starts with people: if nobody owns the customer table, no tool can decide who should see it.'),
  h3('The three parts of governance'),
  table(['Part', 'What it covers', 'Retailer example'], [
   ['People', 'Owners, stewards and a governance council', 'The CRM team owns customer data'],
   ['Process', 'How access is requested, how definitions are agreed, how issues are fixed', 'Access requests approved by the owner within 2 days'],
   ['Technology', 'Catalog, access control, lineage, quality and audit tools', 'Unity Catalog, plus a business catalog'],
  ]),
  h3('Roles'),
  table(['Role', 'Responsible for'], [
   ['Data owner', 'A senior business person accountable for a data domain; approves access and rules'],
   ['Data steward', 'Day-to-day definitions, quality rules and metadata for that domain'],
   ['Data custodian', 'The technical team that stores and secures the data'],
   ['Data consumer', 'Uses data within the agreed rules'],
   ['Governance council', 'Sets company-wide policies and settles disputes'],
  ]),
  h3('Operating models'),
  table(['Model', 'How it works', 'Suits'], [
   ['Centralised', 'One team sets and enforces all rules', 'Smaller or highly regulated companies'],
   ['Federated', 'A central team sets standards; domains apply them', 'Most large companies, and data mesh'],
   ['Decentralised', 'Each domain decides alone', 'Rarely works: definitions drift'],
  ]),
  p('Our retailer chooses the federated model. A small central team defines classification levels, naming rules and security standards. The Sales, CRM and Finance domains each own their data and apply those rules.'),
  h3('Policies a company needs'),
  ul(['Data classification policy: the sensitivity levels and how to label data',
      'Access policy: who approves access, and how often it is reviewed',
      'Retention policy: how long each kind of data is kept',
      'Data quality policy: required checks and who fixes failures',
      'Acceptable use policy: what data may be used for, including AI']),
  note('Many companies follow <strong>DAMA-DMBOK</strong>, the Data Management Body of Knowledge, which puts data governance at the centre of ten other knowledge areas, including architecture, modelling, security, quality and metadata.'),
  h3('Governance tools'),
  table(['Tool', 'Type', 'Strengths'], [
   ['<strong>Databricks Unity Catalog</strong>', 'Platform-native governance', 'Enforces access, captures lineage and audit automatically'],
   ['Microsoft Purview', 'Enterprise catalog and compliance', 'Microsoft and Azure estates, classification'],
   ['Collibra', 'Business-focused governance platform', 'Glossary, stewardship workflows, policy management'],
   ['Alation', 'Data catalog', 'Search, collaboration, query-log based usage'],
   ['Atlan', 'Modern active metadata platform', 'Wide connectors, collaboration'],
   ['Informatica CDGC', 'Enterprise data governance and catalog', 'Large estates, data quality and MDM suite'],
   ['DataHub, OpenMetadata', 'Open-source metadata platforms', 'Free, extensible, strong lineage'],
   ['Apache Atlas', 'Open-source, Hadoop era', 'Hive and Hadoop ecosystems'],
   ['AWS Lake Formation, Glue Data Catalog', 'AWS-native', 'Permissions and catalog for AWS data lakes'],
   ['Google Dataplex', 'Google Cloud-native', 'Catalog and governance on Google Cloud'],
  ]),
  p('A common pattern is <strong>two layers</strong>: the platform\'s own catalog, such as Unity Catalog, <em>enforces</em> rules where the data lives, and an enterprise catalog, such as Collibra or Purview, <em>describes</em> data across every system for business users.'),
 ]),

 ('metadata', 'Metadata and Catalogs', [
  p('Governance needs metadata, meaning data about data. Without it, nobody can find a table, trust a definition or tell which column holds an email address.'),
  table(['Kind', 'Examples', 'Who uses it'], [
   ['Technical', 'Schema, data types, location, size', 'Engineers'],
   ['Business', 'Definitions, glossary terms, owners', 'Analysts, business users'],
   ['Operational', 'Last refresh, row counts, job runs', 'Operations, support'],
   ['Governance', 'Classification tags, access rules, retention', 'Security, compliance'],
  ]),
  h3('How Unity Catalog organises data'),
  pre('''
Metastore (one per region)
  └─ Catalog        prod_sales            often one per domain or environment
       └─ Schema    gold
            ├─ Table     fact_order_line
            ├─ View      v_customer_masked
            ├─ Volume    raw_files           non-table files
            ├─ Function  mask_email          UDFs, masks, filters
            └─ Model     churn_model         ML models

Full name: catalog.schema.object -> prod_sales.gold.fact_order_line'''),
  p('Each object can carry the metadata above: a comment for the business definition, an owner, and tags for classification.'),
  pre('''
COMMENT ON TABLE prod_sales.gold.dim_customer IS
  'One row per version of a customer (SCD2). Owner: CRM team.';

ALTER TABLE prod_sales.gold.dim_customer OWNER TO `crm-owners`;

ALTER TABLE prod_sales.gold.dim_customer
  ALTER COLUMN email SET TAGS ('pii' = 'email');'''),
  h3('A business glossary'),
  p('A glossary defines business terms once, such as <strong>Active Customer: placed an order in the last 90 days</strong>, and links each term to the tables and columns that implement it. This is what stops three dashboards from showing three different numbers for the same thing.'),
 ]),

 ('classification', 'Data Classification', [
  p('Before deciding how to protect data, you must know how sensitive it is. Classification gives every dataset, and ideally every column, a label that the rest of the platform can act on.'),
  table(['Level', 'Meaning', 'Retailer example', 'Typical controls'], [
   ['Public', 'Safe to publish', 'Product catalogue', 'None special'],
   ['Internal', 'For employees', 'Daily sales totals', 'Login required'],
   ['Confidential', 'Limited to certain teams', 'Supplier prices, margins', 'Group-based access, audit'],
   ['Restricted', 'Serious harm if leaked', 'Emails, phone numbers, payment data', 'Masking, encryption, strict approval'],
  ]),
  h3('Types of sensitive data'),
  table(['Term', 'Meaning', 'Examples'], [
   ['PII', 'Personally identifiable information', 'Name, email, phone, address'],
   ['Sensitive personal data', 'Higher-risk categories', 'Health, biometrics, religion, finances'],
   ['PHI', 'Protected health information (US HIPAA)', 'Diagnoses, prescriptions'],
   ['PCI data', 'Payment card data', 'Card number, CVV'],
   ['Quasi-identifiers', 'Not identifying alone, but together they can be', 'Postcode + birth date + gender'],
  ]),
  p('Classification only helps if it drives action. In Unity Catalog, a <strong>governed tag</strong> is a tag from an approved list, so it cannot be misspelled, and access policies can use it directly, as the security section shows. Databricks documents a safe default: tag every new object as unverified, block access until it is reviewed, then apply the right tags.'),
 ]),

 ('privacy', 'Data Privacy', [
  p('<strong>Privacy</strong> is about using personal data <em>fairly and lawfully</em>: collecting only what you need, using it only for the stated purpose, and respecting people\'s rights. <strong>Security</strong> is about protecting data from unauthorised access. A perfectly secure system can still break privacy law, for example by keeping data for too long or using it for something nobody agreed to.'),
  h3('Privacy principles'),
  table(['Principle', 'Meaning', 'Architecture decision'], [
   ['Purpose limitation', 'Use data only for the stated purpose', 'Tag tables with their allowed purpose'],
   ['Data minimisation', 'Collect and keep only what is needed', 'Do not copy emails into gold if no report needs them'],
   ['Consent', 'A lawful basis, often consent, for processing', 'Store consent and filter by it'],
   ['Storage limitation', 'Keep data no longer than needed', 'Retention rules, then delete'],
   ['Rights of individuals', 'Access, correction and erasure', 'Be able to find and delete one person\'s data'],
   ['Accountability', 'Prove that you comply', 'Audit logs, lineage, documentation'],
  ]),
  h3('Laws and standards an architect meets'),
  table(['Regulation', 'Where', 'Key points'], [
   ['DPDP Act 2023', 'India', 'Consent, purpose limits and individual rights. The DPDP Rules were notified in November 2025, with most duties applying from May 2027. Penalties reach ₹250 crore'],
   ['GDPR', 'EU', 'Right to erasure; breach notification within 72 hours; fines up to 4% of global turnover'],
   ['CCPA / CPRA', 'California', 'Rights to know, delete, and opt out of sale or sharing'],
   ['HIPAA', 'US healthcare', 'Protects health information'],
   ['PCI DSS', 'Card payments worldwide', 'An industry standard, not a law; strict rules for card data'],
  ]),
  note('This is a summary for architecture planning, not legal advice. Confirm exact obligations and dates with your legal team.'),
  h3('Privacy techniques'),
  table(['Technique', 'What it does', 'Reversible?', 'Use for'], [
   ['Masking', 'Hides part of a value when shown', 'The data is unchanged underneath', 'Showing data to analysts'],
   ['Pseudonymisation', 'Replaces an identifier with a code', 'Yes, with the key or mapping', 'Joining data without revealing who'],
   ['Tokenisation', 'Swaps a value for a random token, kept in a vault', 'Yes, through the vault', 'Card numbers'],
   ['Encryption', 'Scrambles data with a key', 'Yes, with the key', 'Storage and transfer'],
   ['Aggregation', 'Keeps only totals', 'No', 'Reports'],
   ['Anonymisation', 'Removes any way to identify people', 'No, if done properly', 'Sharing and research'],
  ]),
  h3('Tested: hashing is not anonymisation'),
  p('A common mistake is to hash emails with SHA-256 and call the data anonymous. We hashed two emails, then hashed a list of guessed emails and joined the two:'),
  pre('''
from pyspark.sql import functions as F

hashed = customers.select(F.sha2("email", 256).alias("email_hash"), "spend")

guesses = candidate_emails.select(
    "email", F.sha2("email", 256).alias("email_hash"))

hashed.join(guesses, "email_hash").select("email", "spend").show()
# Both customers were re-identified, with their spend.'''),
  p('Anyone with a list of likely emails can reverse a plain hash. A <strong>keyed hash</strong>, mixing in a secret held in a secret store, stopped the attack in our test: 0 matches. The same email still produced the same value, so joins kept working.'),
  pre('''
key = dbutils.secrets.get("privacy", "hash_key")      # never in code
pseudo = F.sha2(F.concat(F.lit(key), F.col("email")), 256)'''),
  note('Under laws such as GDPR, keyed hashes are still personal data, called pseudonymised data, because whoever holds the key can link them back. They lower risk; they do not remove legal duties. A dedicated keyed function such as HMAC is the stronger form of this idea.'),
  h3('Tested: deleting a person from a Delta table'),
  p('Erasure requests are harder in a lakehouse than they look, because Delta keeps old versions for time travel. We deleted customer C200 and checked what remained:'),
  table(['Step', 'Result'], [
   ['<code>DELETE ... WHERE customer_id = \'C200\'</code>', 'The current table has 2 rows'],
   ['Read version 0 with time travel', '<strong>C200\'s email is still readable</strong>'],
   ['<code>VACUUM ... RETAIN 0 HOURS</code>', 'Refused by a safety check, unless it is turned off'],
   ['VACUUM after the old files expire', 'The old data file is deleted'],
   ['Read C200 from version 0 again', 'Fails: the data is gone'],
   ['<code>count()</code> on version 0', '<strong>Still says 3</strong>, from the log\'s statistics, not the files'],
   ['<code>DESCRIBE HISTORY</code>', 'Still shows the DELETE and VACUUM, which is your evidence'],
  ]),
  p('So erasure is a <strong>process</strong>, not a single statement: delete from every table that holds the person, including bronze and any copies, then let VACUUM remove the old files after the retention period. Lineage tells you which tables to check.'),
  pre('''
DELETE FROM prod_sales.silver.customer WHERE customer_id = 'C200';
DELETE FROM prod_sales.gold.dim_customer WHERE customer_id = 'C200';
-- after the retention period (default 7 days), old files are removed
VACUUM prod_sales.silver.customer;
VACUUM prod_sales.gold.dim_customer;'''),
  note('The default retention exists to protect running readers and time travel; do not set it to zero in production. Check your retention settings against the deadline the law gives you. Raw files in bronze, exports and backups also need a deletion plan.'),
 ]),

 ('security', 'Data Security and How to Implement It', [
  p('Security protects data from unauthorised access, change or loss. No single control is enough, so architects use <strong>defence in depth</strong>: several layers, so that one mistake does not expose everything.'),
  table(['Layer', 'Question', 'Controls'], [
   ['Identity', 'Who are you?', 'Single sign-on, MFA, users and groups synced from the identity provider, service principals'],
   ['Access', 'What may you do?', 'Grants to groups, least privilege, ABAC policies'],
   ['Fine-grained', 'Which rows and columns?', 'Row filters, column masks, dynamic views'],
   ['Encryption', 'Can stolen data be read?', 'At rest, in transit (TLS), customer-managed keys'],
   ['Network', 'Where can you connect from?', 'Private connectivity, no public IPs, IP access lists'],
   ['Secrets', 'Where are passwords kept?', 'A secret store, never in code'],
   ['Monitoring', 'What happened?', 'Audit logs, alerts, regular access reviews'],
  ]),
  h3('Implementing it on Databricks, step by step'),
  p('Here is how the retailer answers the auditor\'s question, layer by layer.'),
  step(1, 'Connect identity.', 'Sync users and groups from the identity provider, such as Microsoft Entra ID or Okta, with SCIM. Create groups by role, for example <code>analysts</code>, <code>crm-owners</code> and <code>data-engineers</code>. Production jobs run as <strong>service principals</strong>, not as people.'),
  step(2, 'Grant to groups, with least privilege.', 'Each group gets only what its job needs. Because grants go to groups, moving a person between teams changes their access automatically.'),
  pre('''
GRANT USE CATALOG ON CATALOG prod_sales TO `analysts`;
GRANT USE SCHEMA  ON SCHEMA  prod_sales.gold TO `analysts`;
GRANT SELECT      ON SCHEMA  prod_sales.gold TO `analysts`;

GRANT ALL PRIVILEGES ON SCHEMA prod_sales.silver TO `data-engineers`;

SHOW GRANTS ON TABLE prod_sales.gold.dim_customer;'''),
  step(3, 'Protect sensitive columns.', 'Analysts need customer counts by city, but not emails. A column mask hides the value for everyone outside an approved group, while the table stays the same.'),
  pre('''
CREATE FUNCTION prod_sales.security.mask_email(email STRING)
RETURNS STRING
RETURN CASE
  WHEN is_account_group_member('crm-owners') THEN email
  ELSE concat(left(email, 1), '***@', substring_index(email, '@', -1))
END;

ALTER TABLE prod_sales.gold.dim_customer
  ALTER COLUMN email SET MASK prod_sales.security.mask_email;'''),
  p('The masking expression itself was tested in Spark: <code>asha@example.com</code> became <code>a***@example.com</code>, and a card number became <code>************1111</code>.'),
  step(4, 'Limit rows where needed.', 'Regional teams should see only their region\'s orders. A row filter applies that automatically to every query.'),
  pre('''
CREATE FUNCTION prod_sales.security.region_filter(region STRING)
RETURNS BOOLEAN
RETURN is_account_group_member('sales-all-regions')
    OR (region = 'IN' AND is_account_group_member('sales-india'))
    OR (region = 'EU' AND is_account_group_member('sales-europe'));

ALTER TABLE prod_sales.gold.fact_sales
  SET ROW FILTER prod_sales.security.region_filter ON (region);'''),
  step(5, 'Scale it with tags and ABAC.', 'Writing a mask for each table does not scale to hundreds of tables. <strong>Attribute-based access control</strong> applies one policy to every column carrying a tag, including tables created later. Databricks now recommends ABAC for this, and it became generally available in April 2026.'),
  pre('''
-- tag the column once
ALTER TABLE prod_sales.gold.dim_customer
  ALTER COLUMN email SET TAGS ('pii' = 'email');

-- one policy covers every email column in the schema
CREATE POLICY mask_emails
ON SCHEMA prod_sales.gold
COLUMN MASK prod_sales.security.mask_email
TO `account users`
FOR TABLES
MATCH COLUMNS has_tag_value('pii', 'email') AS email_col
ON COLUMN email_col;'''),
  note('ABAC needs Databricks Runtime 16.4 or above, or serverless compute, and some parts are still in Beta. Row filters and column masks have limits: for example, they cannot be applied to views, and time travel and clones are not supported on tables that use them.'),
  step(6, 'Encrypt and isolate.', 'Data is encrypted at rest and in transit. For stricter control, use customer-managed keys in the cloud key service, so that revoking the key makes the data unreadable. Use private connectivity so traffic does not cross the public internet.'),
  step(7, 'Keep secrets out of code.', 'Store passwords and keys in a secret scope, or in a cloud vault behind it, and read them at runtime.'),
  pre('''
password = dbutils.secrets.get(scope="etl", key="crm_db_password")'''),
  step(8, 'Audit and review.', 'Every access is logged. Query the audit system table to answer the auditor directly, and review grants every quarter.'),
  pre('''
-- Who read the customer table in the last 30 days?
SELECT event_time, user_identity.email, action_name
FROM system.access.audit
WHERE event_date >= current_date() - INTERVAL 30 DAYS
  AND request_params.full_name_arg = 'prod_sales.gold.dim_customer'
ORDER BY event_time DESC;'''),
  note('The Databricks grants, masks, filters, policies and audit queries above follow the Databricks documentation; they need a Unity Catalog workspace and were not run here. Check audit column names in your workspace before relying on the query.'),
  h3('Without Databricks'),
  table(['Need', 'Open source and cloud options'], [
   ['Central permissions', 'Apache Ranger, AWS Lake Formation, cloud IAM'],
   ['Fine-grained access', 'Ranger row and column policies, Lake Formation data filters, views'],
   ['Encryption keys', 'AWS KMS, Azure Key Vault, Google Cloud KMS'],
   ['Secrets', 'HashiCorp Vault, AWS Secrets Manager, Azure Key Vault'],
   ['Discovering sensitive data', 'Amazon Macie, Microsoft Purview, Google Sensitive Data Protection'],
   ['Audit', 'CloudTrail, Azure Monitor, storage access logs'],
  ]),
 ]),

 ('lineage', 'Data Lineage', [
  p('<strong>Data lineage</strong> shows where data comes from, how it is transformed and where it goes. It answers the second half of the auditor\'s question: where does customer email data end up?'),
  table(['Use', 'Question lineage answers'], [
   ['Impact analysis', 'If I change this column, which tables and dashboards break?'],
   ['Root cause', 'This dashboard is wrong; which upstream job caused it?'],
   ['Compliance', 'Where does personal data flow, and which copies must be erased?'],
   ['Trust', 'Is this number built from approved sources?'],
   ['Clean-up', 'Which tables does nothing read any more?'],
  ]),
  h3('Levels of lineage'),
  table(['Level', 'Shows', 'Example'], [
   ['Job or process', 'Which job, notebook or task ran', 'load_fact_order_line ran at 06:00'],
   ['Dataset or table', 'Which tables feed which', 'silver.orders → gold.fact_order_line'],
   ['Column', 'Which columns feed which', 'orders.amount → rpt_daily_sales.revenue'],
  ]),
  h3('How lineage is captured'),
  table(['Method', 'How it works', 'Trade-off'], [
   ['Runtime capture', 'The engine reports what each query read and wrote', 'Accurate; needs support in each engine'],
   ['Parsing SQL or code', 'A scanner reads queries and scripts', 'Covers many systems; misses dynamic code'],
   ['Query logs', 'Reads the warehouse\'s query history', 'No code changes; only SQL'],
   ['Manual registration', 'People add links by hand or API', 'Fills gaps; goes out of date'],
  ]),
  h3('Example: lineage in Databricks'),
  p('Unity Catalog captures lineage automatically for queries run on Databricks through Spark DataFrames or Databricks SQL. Here is what happens when the retailer\'s daily job runs:'),
  step(1, 'The job runs as usual.', 'Nothing in the code mentions lineage.'),
  pre('''
spark.sql("""
  CREATE OR REPLACE TABLE prod_sales.gold.rpt_daily_sales AS
  SELECT f.order_date, c.city, SUM(f.net_amount) AS revenue
  FROM prod_sales.gold.fact_order_line f
  JOIN prod_sales.gold.dim_customer c ON f.customer_sk = c.customer_sk
  GROUP BY f.order_date, c.city
""")'''),
  step(2, 'Unity Catalog records the links.', 'From the query plan it learns that rpt_daily_sales reads fact_order_line and dim_customer, that revenue comes from net_amount, and which job or notebook ran it.'),
  step(3, 'View it in Catalog Explorer.', 'Open the table, choose the <strong>Lineage</strong> tab, then <strong>See Lineage Graph</strong>. Click a column to see its upstream and downstream columns, and filter for the jobs and dashboards that use the table.'),
  step(4, 'Query it with SQL.', 'Lineage is also in system tables, so it can drive reports and automation.'),
  pre('''
-- What reads dim_customer?
SELECT DISTINCT target_table_full_name, entity_type
FROM system.access.table_lineage
WHERE source_table_full_name = 'prod_sales.gold.dim_customer'
  AND event_date >= current_date() - INTERVAL 90 DAYS;

-- Where does the email column flow?
SELECT DISTINCT target_table_full_name, target_column_name
FROM system.access.column_lineage
WHERE source_table_full_name = 'prod_sales.silver.customer'
  AND source_column_name = 'email';'''),
  table(['Unity Catalog lineage facts', ''], [
   ['Captures', 'Tables, views, columns, notebooks, jobs, pipelines, dashboards, models'],
   ['Scope', 'Across all workspaces on one metastore'],
   ['Retention', 'Catalog Explorer keeps it indefinitely (data since September 2024); system tables keep 395 days by default'],
   ['Does not capture', 'RDDs, global temp views, renamed objects, column lineage for path-based tables, column mappings inside UDFs'],
   ['External systems', 'Added manually or by API as external metadata, such as a Kafka topic or a Tableau report'],
  ]),
  note('To get full lineage, register tables in Unity Catalog and refer to them by name, not by path, and avoid RDDs. These rules are worth writing into your coding standards.'),
  h3('Example: lineage outside Databricks with OpenLineage'),
  p('<strong>OpenLineage</strong> is an open standard for lineage events. A Spark listener sends an event when a job starts and finishes, listing the datasets it read and wrote. <strong>Marquez</strong> is its reference server, and DataHub, Purview and others can receive the same events.'),
  pre('''
spark = (SparkSession.builder
  .config("spark.jars.packages",
          "io.openlineage:openlineage-spark_2.12:1.40.1")
  .config("spark.extraListeners",
          "io.openlineage.spark.agent.OpenLineageSparkListener")
  .config("spark.openlineage.transport.type", "http")
  .config("spark.openlineage.transport.url", "http://marquez:5000")
  .config("spark.openlineage.namespace", "retail")
  .getOrCreate())'''),
  p('We ran this on local Spark 3.5, sending events to a file instead of a server. The result was a useful lesson:'),
  table(['Operation', 'What OpenLineage recorded'], [
   ['Writing the raw orders and customers files', 'Each output dataset, with its schema'],
   ['Joining them and writing a Delta table', 'Both inputs, but <strong>no output dataset</strong>'],
   ['Joining them and writing Parquet', 'No lineage event at all'],
  ]),
  p('So lineage coverage depends on the engine version, the command and the table format, and no tool catches everything. <strong>Test lineage capture for your real job types</strong> before promising an auditor complete coverage. We saw the same on Databricks\' list of limitations above.'),
  h3('Other lineage tools'),
  table(['Tool', 'How it gets lineage'], [
   ['dbt', 'Builds a model-level graph from ref() and source(), shown in dbt docs'],
   ['Microsoft Purview', 'Scans sources; Unity Catalog lineage through scans, and Spark through OpenLineage'],
   ['Collibra', 'Technical lineage scanners, including one for Unity Catalog'],
   ['DataHub, OpenMetadata', 'Connectors for databases, Databricks, Kafka and Airflow, plus a Spark listener'],
   ['Marquez', 'Reference store for OpenLineage events'],
   ['Apache Atlas', 'Hooks for Hive and other Hadoop tools'],
   ['Airflow', 'The OpenLineage provider reports what each task reads and writes'],
  ]),
 ]),

 ('enterprise-lineage', 'Building Enterprise Lineage Across Systems', [
  p('Unity Catalog covers what runs on Databricks. A real company also has source databases, APIs, Kafka, other Spark clusters and Airflow, so the architect has to join them into one picture. These seven steps build on each other.'),
  pre('''
 Source DBs    APIs      Kafka       Spark jobs      Airflow DAGs
     │          │          │              │                │
 scanners    manual    schema reg.   OpenLineage    OpenLineage
 (JDBC)      / API     + topics      listener       provider
     └──────────┴──────────┴──────┬───────┴────────────────┘
                                  ▼
                  CENTRAL METADATA PLATFORM
              (Collibra, DataHub, Atlas, Purview)
       technical metadata + glossary + owners + lineage graph
                                  │
              impact analysis • visualisation • audit'''),
  step(1, 'Collect metadata from every source.', 'Each kind of system needs a different collector:'),
  table(['Source', 'How to collect', 'What you get'], [
   ['Source databases', 'Catalog scanners connect over JDBC and read the system catalog', 'Tables, columns, types, keys'],
   ['APIs', 'Register the API and its schema (for example OpenAPI) as a dataset, by hand or API', 'Endpoints and fields'],
   ['Kafka', 'Read topics and the schema registry', 'Topics, message schemas'],
   ['Spark', 'The OpenLineage listener, or Unity Catalog on Databricks', 'Runtime inputs and outputs'],
   ['Airflow', 'The OpenLineage provider (Airflow 2.7+)', 'Task runs and the datasets they touch'],
  ]),
  step(2, 'Capture all three levels.', '<strong>Job-level</strong> lineage says which run produced the data. <strong>Dataset-level</strong> lineage links tables. <strong>Column-level</strong> lineage links fields, which is what you need to trace personal data and judge the impact of a column change.'),
  step(3, 'Use OpenLineage where it fits.', 'Choose the open standard for anything you control, such as Spark and Airflow, so that you are not tied to one vendor. Use native connectors where they are richer, such as Unity Catalog inside Databricks. Keep dataset names consistent: OpenLineage identifies a dataset by namespace and name, so the same table must get the same name from every tool, or the graph splits.'),
  step(4, 'Store it centrally.', 'Send everything to one metadata platform. Collibra is strongest for business governance and stewardship workflows; DataHub is open source with strong lineage and many connectors; Apache Atlas suits Hadoop-based estates. Purview is the natural choice in Microsoft-heavy companies.'),
  step(5, 'Connect technical and business metadata.', 'Link each table and column to a glossary term and an owner. Then the lineage graph can say "the Revenue KPI comes from CRM and Orders data, owned by the Sales domain", not only "table A feeds table B".'),
  step(6, 'Build impact analysis.', 'Walk the graph upstream to find causes and downstream to find what breaks. Run it automatically: when a pull request changes a column, list the affected tables, dashboards and owners, and notify them before merging.'),
  step(7, 'Provide visualisation and audit.', 'Users explore the graph in the catalog. Auditors get evidence: lineage for personal data, access logs, and the history of who changed what. Keep lineage history for as long as your audit period requires.'),
  note('The hard part is rarely the tools. It is coverage, naming and ownership, so measure them: the percentage of tables with an owner, and the percentage of pipelines sending lineage.'),
  h3('Lineage interview questions with answers'),
  qa(1, 'What is the difference between data lineage and data provenance?',
     '<strong>Lineage</strong> is the map of how data flows: which sources, jobs and transformations lead to a dataset, and where it goes next. <strong>Provenance</strong> is the origin and history of specific data: where a record came from, when, from which source version, and every change made to it, often used as evidence. Lineage says "revenue comes from orders through this job"; provenance says "this row came from file orders_0612.csv, loaded at 06:02 by run 8841, and was corrected on 14 June". Delta table history and audit logs provide provenance; lineage graphs provide lineage.'),
  qa(2, 'What is column-level lineage?',
     'It links each column to the source columns and transformation that produce it. For example, <code>rpt_daily_sales.revenue</code> comes from <code>SUM(fact_order_line.net_amount)</code>, which comes from <code>orders.quantity × orders.unit_price</code>. It is needed to trace personal data such as email through every copy, to judge the impact of changing one column, and to explain a metric. Tools build it from the query plan or by parsing SQL. It breaks down inside UDFs and path-based tables, which hide the column mapping.'),
  qa(3, 'How do you capture lineage across 100 Spark pipelines?',
     'Never instrument each pipeline by hand; capture lineage at the platform level so new pipelines are covered automatically. On Databricks, Unity Catalog does this, provided every pipeline uses Unity Catalog tables by name, avoids RDDs, and runs on supported compute. Elsewhere, add the OpenLineage listener once, in the cluster defaults, an init script or a shared job template, with one namespace convention. Then enforce it: a CI check rejects path-based writes and missing table registration, and a coverage report lists pipelines that sent no lineage in the last week. Finally, test each job type: in our test, OpenLineage recorded a Delta write\'s inputs but not its output.'),
  qa(4, 'How do you capture lineage from Kafka to Delta Lake?',
     'A Structured Streaming job reads the topic and writes a bronze Delta table. On Databricks, Unity Catalog records the Delta tables, but a Kafka topic is not a Unity Catalog object, so register it as <strong>external metadata</strong> (system type Kafka, entity type Topic) and link it to the bronze table with the <strong>External Lineage API</strong>, including column mappings. That external lineage shows in Catalog Explorer, but not in the lineage system tables. With OpenLineage, the Spark listener reports the Kafka topic as an input dataset, provided your version supports the source. Also collect topic schemas from the schema registry so the columns can be matched.'),
  qa(5, 'How do you identify downstream impact when a source column changes?',
     'Use column-level lineage to walk downstream from the column, then expand to the jobs, dashboards and owners attached to each result. On Databricks, query <code>system.access.column_lineage</code> repeatedly, starting from the changed column, and join to <code>table_lineage</code> for jobs and dashboards. In dbt, <code>dbt ls --select model+</code> lists downstream models. Automate it in CI so a pull request that drops or renames a column shows the impact list and notifies owners, and use data contracts so breaking changes need agreement first.'),
  pre('''
# Walk downstream from one column, level by level
frontier = {("prod_sales.silver.customer", "email")}
seen = set()
while frontier:
    pairs = " OR ".join(
        f"(source_table_full_name = '{t}' AND source_column_name = '{c}')"
        for t, c in frontier)
    rows = spark.sql(f"""
        SELECT DISTINCT target_table_full_name AS t, target_column_name AS c
        FROM system.access.column_lineage
        WHERE ({pairs}) AND target_table_full_name IS NOT NULL""").collect()
    frontier = {(r.t, r.c) for r in rows} - seen
    seen |= frontier
print(sorted(seen))   # every downstream column that carries email'''),
  qa(6, 'What is the difference between technical lineage and business lineage?',
     '<strong>Technical lineage</strong> is system-level detail: tables, columns, jobs and SQL, for engineers. <strong>Business lineage</strong> is a simplified view in business terms: "the Monthly Revenue KPI is calculated from paid orders in the Order system, owned by Finance", for analysts, auditors and managers. Business lineage is built by linking technical assets to glossary terms and owners, and hiding intermediate steps.'),
  qa(7, 'How does Unity Catalog capture lineage?',
     'Automatically, at runtime. When a query runs on Databricks compute through Spark DataFrames or Databricks SQL, Unity Catalog records which tables and columns were read and written, and which notebook, job, pipeline or dashboard ran it. It aggregates this across all workspaces on the metastore. You see it in Catalog Explorer and query it in <code>system.access.table_lineage</code> and <code>column_lineage</code>, kept 395 days by default. Tables must be registered in Unity Catalog. RDDs, global temp views, renamed objects and path-based column lineage are not captured, and external systems are added through external metadata.'),
  qa(8, 'What is OpenLineage, and how does it integrate with Airflow?',
     'OpenLineage is an open standard for lineage events. Each event describes a <strong>run</strong> of a <strong>job</strong> with its input and output <strong>datasets</strong>, plus extra details called facets, such as schemas or column lineage. Airflow 2.7 and later integrate through the <code>apache-airflow-providers-openlineage</code> package. A listener fires when tasks start, complete or fail, and gets lineage from the operator in this order: a custom extractor, the operator\'s own OpenLineage methods, hook-level lineage, then manual inlets and outlets. You configure a transport, such as HTTP to Marquez or DataHub, or the console for testing. Where the operator supports it, Airflow passes parent run details to Spark, so a task links to the Spark job it launched.'),
  qa(9, 'How would you integrate Collibra with Databricks?',
     'Collibra connects to Unity Catalog through an Edge site or a Collibra Cloud site. You create a Databricks Workspace connection, add the <strong>Technical Lineage for Databricks Unity Catalog</strong> capability, and synchronise manually or on a schedule, then review the ingestion report. It brings in databases, schemas, tables and columns with their lineage, with volumes and notebooks in preview, but not workflows. Use a service principal with only USE CATALOG, USE SCHEMA and SELECT; Collibra recommends a dedicated catalog of lineage views rather than direct access to query history tables. Then link the ingested assets to Collibra\'s glossary terms, owners and policies, so that business users see governed data with lineage.'),
  qa(10, 'How would you maintain lineage across multiple cloud platforms?',
     'Choose one central metadata platform, such as DataHub, Collibra or Purview, and one standard, OpenLineage, for custom pipelines. Harvest native lineage from each platform: Unity Catalog per metastore, which means per region, AWS Glue, and Microsoft Fabric or Purview. Use a single naming convention for datasets, because the graph only joins up when the same dataset has the same identity everywhere. Register shared data, such as Delta Sharing recipients or cross-cloud copies, as explicit links. Run the collectors on a schedule, measure coverage per platform, and keep ownership and glossary terms in the central catalog, so the business view stays the same whichever cloud the data is in.'),
 ]),

 ('quality', 'Data Quality', [
  p('Governed, secure, traceable data is still useless if it is wrong. Data quality is measured on a few standard dimensions:'),
  table(['Dimension', 'Question', 'Example check'], [
   ['Completeness', 'Is anything missing?', 'customer_id is never NULL'],
   ['Validity', 'Does it follow the rules?', 'Email matches a pattern; quantity &gt; 0'],
   ['Uniqueness', 'Are there duplicates?', 'One row per order line'],
   ['Consistency', 'Does it agree across systems?', 'Fact total equals report total'],
   ['Accuracy', 'Does it match reality?', 'Stock matches the warehouse count'],
   ['Timeliness', 'Is it fresh enough?', 'Loaded before 7 a.m.'],
  ]),
  h3('Where to check, and with what'),
  table(['Where', 'Tool', 'Example'], [
   ['In Databricks pipelines', 'Lakeflow Declarative Pipelines expectations', 'Drop rows where amount is negative'],
   ['In dbt', 'Data tests and contracts', 'unique, not_null, relationships'],
   ['In any Spark job', 'Great Expectations, Soda, Deequ', 'A suite of checks after each load'],
   ['On tables over time', 'Lakehouse Monitoring', 'Drift and freshness alerts'],
   ['In the table itself', 'Delta NOT NULL and CHECK constraints', 'Reject bad writes'],
  ]),
  pre('''
-- Lakeflow Declarative Pipelines: rules live with the table
CREATE OR REFRESH STREAMING TABLE silver_orders (
  CONSTRAINT valid_amount EXPECT (amount > 0) ON VIOLATION DROP ROW,
  CONSTRAINT has_customer EXPECT (customer_id IS NOT NULL)
    ON VIOLATION FAIL UPDATE
) AS SELECT * FROM STREAM(bronze_orders);'''),
  h3('Data contracts'),
  p('A <strong>data contract</strong> is an agreement between the producer and consumers of a dataset: its schema, meaning, quality rules, freshness and owner. Breaking changes need notice. The dbt card shows one in practice: a model contract stops a build when a column\'s type changes.'),
  h3('Master data management'),
  p('Customers often exist in several systems under different IDs, such as the CRM, the website and the loyalty app. <strong>Master data management (MDM)</strong> matches those records and creates one trusted <strong>golden record</strong> per customer, product or supplier. Tools include Informatica MDM, Reltio and Profisee, or matching rules built in Spark.'),
 ]),

 ('resilience', 'Resilience, Lifecycle and Cost', [
  h3('Disaster recovery'),
  p('Recovery is designed from the two numbers agreed earlier. <strong>RPO</strong>, the recovery point objective, is how much data you can afford to lose. <strong>RTO</strong>, the recovery time objective, is how long you can be down.'),
  table(['Approach', 'RPO and RTO', 'Cost'], [
   ['Backups restored when needed', 'Hours to days', 'Low'],
   ['Copy data to a second region on a schedule', 'Hours', 'Medium'],
   ['Warm standby in a second region', 'Minutes to an hour', 'High'],
   ['Active in two regions', 'Near zero', 'Highest'],
  ]),
  pre('''
-- A full, independent copy of a Delta table, for backup or another region
CREATE OR REPLACE TABLE dr_sales.gold.fact_order_line
DEEP CLONE prod_sales.gold.fact_order_line;'''),
  note('Delta time travel helps with mistakes such as a bad overwrite, but it is not a backup: the data is in the same storage, and VACUUM removes old versions. Also store infrastructure and jobs as code, so the platform itself can be rebuilt.'),
  h3('Data lifecycle and retention'),
  table(['Stage', 'Retailer rule'], [
   ['Hot', 'Last 13 months of orders in gold for fast queries'],
   ['Warm', 'Older orders in a cheaper storage tier'],
   ['Archive', 'Up to the legal retention period, rarely read'],
   ['Delete', 'After retention ends, or when the law requires it'],
  ]),
  h3('Cost as an architecture concern'),
  ul(['Tag compute and tables by team and project, so every cost has an owner',
      'Report spend from billing data, for example the Databricks <code>system.billing.usage</code> table',
      'Use serverless or autoscaling for uneven workloads, and job compute rather than all-purpose clusters for scheduled work',
      'Set budgets and alerts, and remove tables that lineage shows nothing reads',
      'Review the biggest jobs every month: a few usually cause most of the bill']),
  h3('Sharing data'),
  p('Instead of copying data to partners, <strong>Delta Sharing</strong>, an open protocol, gives them read access to live tables, with the same governance and audit. Data mesh takes the idea further inside a company: each domain publishes <strong>data products</strong>, which are documented, owned and quality-checked datasets that others can use. The Data Architecture Patterns card covers data mesh in more detail.'),
 ]),

 ('roadmap', 'Putting It Together: The Retailer\'s Plan', [
  p('Back to the auditor\'s question. Here is how the architect turns this card into a plan, in an order where each phase makes the next one possible.'),
  table(['Phase', 'Work', 'Answers'], [
   ['1. Foundation', 'Unity Catalog for all tables; identity sync; groups; service principals', 'Where is all our data?'],
   ['2. Ownership', 'Owners and stewards per domain; glossary of key terms', 'Who is responsible?'],
   ['3. Classification', 'Governed tags; tag personal data; unverified-by-default', 'What is sensitive?'],
   ['4. Protection', 'Least-privilege grants; ABAC masks and row filters; secrets', 'Who can see emails?'],
   ['5. Visibility', 'Lineage in Unity Catalog; OpenLineage and a central catalog for other systems', 'Where does email data go?'],
   ['6. Trust', 'Quality checks, contracts, monitoring', 'Is the data right?'],
   ['7. Compliance', 'Retention, erasure process, audit reports, access reviews', 'Can we prove it?'],
  ]),
  p('After phase 5, the auditor\'s question has a one-query answer: the grants and policies show who can see the email column unmasked, and the lineage system table shows every table it reaches. That is the measure of a good data architecture: hard questions get quick, provable answers.'),
 ]),

 ('mistakes', 'Common Mistakes', [
  table(['Mistake', 'What goes wrong', 'Instead'], [
   ['Buying a tool before defining owners', 'An empty catalog nobody maintains', 'Roles and processes first'],
   ['Granting access to individuals', 'Access piles up as people move', 'Grant to groups'],
   ['Treating hashing as anonymisation', 'Emails can be re-identified', 'Keyed hashing, and treat it as personal data'],
   ['Deleting rows and calling it erasure', 'Old versions and copies keep the data', 'DELETE everywhere, then VACUUM'],
   ['Masks written table by table', 'New tables are missed', 'Tags with ABAC policies'],
   ['Path-based tables', 'Weak lineage and governance', 'Register tables, use names'],
   ['Secrets in notebooks', 'Leaks through Git and logs', 'Secret scopes or vaults'],
   ['Assuming lineage is complete', 'Gaps appear in an audit', 'Test capture and measure coverage'],
   ['Time travel as a backup', 'Lost with the storage, or after VACUUM', 'Deep clones or replication'],
   ['No written decisions', 'The same debates repeat', 'Architecture decision records'],
  ]),
 ]),

 ('faq', 'Common Interview Questions', [
  table(['Question', 'Short answer'], [
   ['What does a data architect do?', 'Designs how data is collected, stored, connected, secured and used across the company, and sets the standards teams build on'],
   ['What is data governance?', 'The roles, rules and processes for owning, defining, protecting and using data'],
   ['Data owner vs data steward?', 'The owner is accountable and approves access; the steward maintains definitions and quality day to day'],
   ['Privacy vs security?', 'Security protects data from unauthorised access; privacy makes sure personal data is used lawfully and fairly'],
   ['Masking vs tokenisation vs encryption?', 'Masking hides values when displayed; tokenisation swaps values for tokens kept in a vault; encryption scrambles data with a key'],
   ['Is a hashed email anonymous?', 'No. It can be guessed by hashing likely emails, and even a keyed hash is still pseudonymised personal data'],
   ['How do you handle a right-to-erasure request on Delta?', 'Find every copy through lineage, DELETE from each, then VACUUM after retention so old versions are physically removed'],
   ['RBAC vs ABAC?', 'RBAC grants by role or group; ABAC applies policies based on attributes such as tags, so they scale to new tables'],
   ['How do row filters and column masks work in Unity Catalog?', 'A SQL function attached to a table filters rows or changes a column\'s value per user at query time'],
   ['What is defence in depth?', 'Several security layers, identity, access, encryption, network and monitoring, so one failure does not expose everything'],
   ['What is data lineage used for?', 'Impact analysis, root cause analysis, compliance, trust and finding unused tables'],
   ['What are RPO and RTO?', 'RPO is how much data you can lose; RTO is how long recovery may take'],
   ['Is Delta time travel a backup?', 'No. It lives in the same storage and VACUUM removes old versions; use deep clones or replication'],
   ['What is a data contract?', 'An agreement on a dataset\'s schema, meaning, quality and freshness between producer and consumers'],
   ['What is MDM?', 'Matching records about the same entity across systems into one golden record'],
   ['What is an ADR?', 'An architecture decision record: the context, decision, options and impact, written down'],
   ['How do you make governance scale?', 'Federated ownership, governed tags, ABAC policies, automated lineage and access by group'],
  ]),
 ]),
]

from architect_extra import apply
sections = apply(sections)
from architect_expert import apply as apply_expert
sections = apply_expert(sections)
from architect_impl import apply as apply_impl
sections = apply_impl(sections)
from architect_medallion import apply as apply_medallion
sections = apply_medallion(sections)
from architect_modelling import apply as apply_modelling
sections = apply_modelling(sections)
from architect_mdm import apply as apply_mdm
sections = apply_mdm(sections)
from architect_central import apply as apply_central
sections = apply_central(sections)
from architect_design import apply as apply_design
sections = apply_design(sections)
from architect_project import apply as apply_project
sections = apply_project(sections)
from architect_iceberg_project import apply as apply_iceberg_project
sections = apply_iceberg_project(sections)

CODE = '<code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">'
sections = [(i, t, [b.replace('<code>', CODE) for b in blocks]) for i, t, blocks in sections]
make_page(ROOT, 'Data Architect Reference.html', 'Data Engineering', 'Enterprise Data Architect',
          'Architecture styles, table formats, compatibility, governance, privacy, security and lineage across AWS, Azure, Google Cloud, Snowflake and Databricks, and how to implement lakes, warehouses, lakehouses and data mesh and modernise legacy systems.',
          sections, 'A')
print('written')
