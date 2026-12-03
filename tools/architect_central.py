"""Centralised enterprise metadata, lineage, governance and security: architecture, metadata types, tools, roadmap,
and Collibra vs DataHub. Tested in govtest/ (DataHub 1.7 file-sink ingestion, openlineage-python 1.55, PySpark 3.5)."""
from docmerge import *
from architect_modelling import summary

def step(n, lead, text):
    return p(f'<strong>{n}. {lead}</strong> {text}')

def nw(x):
    return f'<span style="white-space: nowrap;">{x}</span>'

RECIPE = '''
source:
  type: sqlalchemy              # production: snowflake, unity-catalog, bigquery, kafka, dbt ...
  config:
    platform: sqlite
    connect_uri: "sqlite:///sales.db"
    env: PROD
    domain:
      "urn:li:domain:sales":
        allow: [".*"]

transformers:
  - type: simple_add_dataset_ownership
    config:
      owner_urns: ["urn:li:corpGroup:sales-data-owners"]
  - type: pattern_add_dataset_tags
    config:
      tag_pattern:
        rules:
          ".*customer.*": ["urn:li:tag:pii"]

sink:
  type: file                    # production: datahub-rest with the server URL and a token
  config:
    filename: ./metadata_out.json'''

OPENLINEAGE = '''
from datetime import datetime, timezone
from uuid import uuid4
from openlineage.client import OpenLineageClient
from openlineage.client.event_v2 import RunEvent, RunState, Run, Job, InputDataset, OutputDataset
from openlineage.client.facet_v2 import column_lineage_dataset as cl
from openlineage.client.transport.file import FileConfig, FileTransport

client = OpenLineageClient(transport=FileTransport(FileConfig(log_file_path="lineage_events.jsonl")))
# production: an HTTP transport pointing at DataHub, Marquez or another OpenLineage endpoint

src = dict(namespace="postgres://crm-db:5432", name="sales.public.orders")
revenue = OutputDataset(
    namespace="databricks://prod", name="prod_sales.gold.daily_revenue",
    facets={"columnLineage": cl.ColumnLineageDatasetFacet(fields={
        "revenue": cl.Fields(
            inputFields=[cl.InputField(**src, field="amount")],
            transformationDescription="SUM(amount)", transformationType="AGGREGATION"),
        "order_date": cl.Fields(
            inputFields=[cl.InputField(**src, field="order_ts")],
            transformationDescription="CAST(order_ts AS DATE)", transformationType="TRANSFORMATION"),
    })})

client.emit(RunEvent(
    eventType=RunState.COMPLETE,
    eventTime=datetime.now(timezone.utc).isoformat(),
    run=Run(runId=str(uuid4())),
    job=Job(namespace="custom-python-jobs", name="load_daily_revenue"),
    producer="https://example.com/pipelines",
    inputs=[InputDataset(**src)], outputs=[revenue]))'''

COVERAGE = '''
SELECT domain,
       COUNT(*)                                                                 AS assets,
       ROUND(100 * AVG(CASE WHEN owner          IS NOT NULL THEN 1 ELSE 0 END)) AS owner_pct,
       ROUND(100 * AVG(CASE WHEN description    IS NOT NULL THEN 1 ELSE 0 END)) AS described_pct,
       ROUND(100 * AVG(CASE WHEN classification IS NOT NULL THEN 1 ELSE 0 END)) AS classified_pct,
       ROUND(100 * AVG(CASE WHEN has_lineage     THEN 1 ELSE 0 END))            AS lineage_pct,
       ROUND(100 * AVG(CASE WHEN glossary_linked THEN 1 ELSE 0 END))            AS glossary_pct,
       SUM(CASE WHEN tier = 'gold' AND (owner IS NULL OR classification IS NULL)
                THEN 1 ELSE 0 END)                                              AS gold_gaps
FROM metadata_inventory          -- exported nightly from the catalog's API
GROUP BY domain;'''

CENTRAL = ('central-governance', 'Implementing Centralised Metadata, Lineage, Governance and Security', [
 p('Large companies rarely have one data platform. A bank or retailer may run Databricks for engineering, Snowflake for finance, BigQuery for marketing, Kafka for events, Oracle and SAP as sources and Power BI or Tableau on top. Each platform has its own catalog, permissions and lineage. The goal of a <strong>centralised</strong> design is one place to <em>find</em>, <em>understand</em>, <em>trust</em> and <em>control</em> all of it.'),
 p('The principle that makes it work: <strong>define centrally, enforce natively</strong>. Definitions, ownership, classifications, policies and the lineage graph live in one central metadata platform (the <strong>control plane</strong>). Enforcement stays inside each platform\'s native engine (the <strong>data planes</strong>), because only Unity Catalog can mask a column in Databricks and only Snowflake can mask a column in Snowflake. A central tool that tries to sit in the query path for every platform becomes a bottleneck and a single point of failure.'),
 h3('Reference architecture'),
 pre('''
 DATA PLANES (where data lives and policies are ENFORCED)
 Databricks/UC   Snowflake    BigQuery    Kafka+Registry   Oracle/SAP   Airflow, dbt   Power BI/Tableau
      |              |            |              |              |             |               |
      +------ pull: harvesters / connectors -----+---- push: OpenLineage events, APIs, CI ----+
                                        |
                                        v
 CONTROL PLANE: CENTRAL METADATA PLATFORM (Collibra, DataHub, Purview, Alation, Atlan ...)
   +-----------------+------------------+-----------------+------------------+-----------------+
   | technical       | business         | lineage graph   | governance       | quality and     |
   | metadata        | glossary, owners | job, table,     | classifications, | usage signals   |
   | (schemas)       | domains, CDEs    | column          | policies, terms  | (scores, SLAs)  |
   +-----------------+------------------+-----------------+------------------+-----------------+
                                        |
            +---------------------------+------------------------------+
            v                           v                              v
   SEARCH and DISCOVERY        POLICY SYNC (tags -> native      ACTIVATION: impact analysis,
   portal, data marketplace,   masks, row filters, grants)      alerts, PR checks, AI assistants,
   access requests             in every data plane              audit and compliance reports

 FOUNDATION: identity provider (Entra ID / Okta) + SCIM groups, KMS keys, network controls,
             audit logs -> SIEM (Splunk, Sentinel)'''),
 h3('Types of metadata'),
 p('An earlier section listed the four basic kinds. A centralised platform has to collect and connect more than that:'),
 table(['Type', 'What it describes', 'Examples', 'Main source', 'Main users'], [
  ['<strong>Technical</strong>', 'Structure and storage', 'Schemas, columns, types, partitions, file formats, locations, sizes', 'Platform catalogs, harvesters', 'Engineers'],
  ['<strong>Business</strong>', 'Meaning', 'Glossary terms, definitions, KPIs, domains, owners, stewards, critical data elements', 'People, in the catalog', 'Analysts, business users'],
  ['<strong>Operational</strong>', 'What happened when', 'Job runs, durations, row counts, refresh times, failures, SLAs', 'Orchestrators, pipelines', 'Operations, SRE'],
  ['<strong>Lineage</strong>', 'Where data comes from and goes', 'Job, table and column lineage; transformation logic', 'OpenLineage, Unity Catalog, SQL parsing', 'Engineers, auditors'],
  ['<strong>Governance / policy</strong>', 'Rules that apply', 'Classifications, retention, policies, certifications, data contracts', 'Governance team, catalog', 'Compliance, stewards'],
  ['<strong>Security / access</strong>', 'Who can do what', 'Grants, roles, masks, row filters, access requests, audit logs', 'Platform permissions, IdP', 'Security, auditors'],
  ['<strong>Quality</strong>', 'How trustworthy it is', 'Test results, quality scores, freshness, anomalies, incidents', 'DQ and observability tools', 'Data owners, consumers'],
  ['<strong>Usage / social</strong>', 'How it is used', 'Query counts, top users, popular joins, ratings, comments', 'Query history, catalog', 'Everyone: shows what to trust'],
  ['<strong>Privacy</strong>', 'Personal data and its legal basis', 'PII categories, purpose, consent, data subject location', 'Classifiers, privacy tools', 'DPO, legal'],
  ['<strong>Reference and master</strong>', 'Shared codes and entities', 'Country codes, currencies, master IDs and hierarchies', 'RDM and MDM hubs', 'All systems'],
  ['<strong>AI / ML</strong>', 'Models and their data', 'Model versions, training datasets, features, metrics, model cards, prompts', 'MLflow, feature stores', 'Data scientists, AI governance'],
 ]),
 p('Two more distinctions interviewers like:'),
 ul(['<strong>Passive vs active metadata</strong>: passive metadata is collected and displayed in a catalog. <strong>Active</strong> metadata is used to drive actions automatically: a PII tag that creates a mask, a failed quality check that pauses a pipeline, a schema change that comments on a pull request, an unused table that is flagged for deletion',
     '<strong>Descriptive, structural and administrative</strong>: the classic library-science split (what it is about, how it is organised, how it is managed). It maps loosely onto business, technical and governance metadata']),
 h3('The tools you need, by capability'),
 table(['Capability', 'Native in platforms', 'Enterprise and cross-platform', 'Open source'], [
  ['Central catalog and glossary', 'Unity Catalog, Snowflake Horizon, AWS Glue Data Catalog / SageMaker Catalog, Google Dataplex', 'Collibra, Alation, Atlan, Informatica CDGC, Microsoft Purview', 'DataHub, OpenMetadata, Apache Atlas, Amundsen'],
  ['Lineage capture', 'Unity Catalog lineage, Snowflake ACCESS_HISTORY, Dataplex lineage, Purview scans', 'Collibra technical lineage, Manta (IBM), Informatica', 'OpenLineage + Marquez, Spline (Spark), dbt docs'],
  ['Classification and discovery', 'Unity Catalog data classification, Snowflake classification, Amazon Macie, Google Sensitive Data Protection', 'BigID, Purview, Securiti, OneTrust', 'Presidio (PII detection)'],
  ['Policy enforcement', 'Unity Catalog ABAC and masks, Snowflake tag-based masking and row access policies, Lake Formation LF-Tags, BigQuery policy tags', 'Immuta, Privacera, Collibra Protect', 'Apache Ranger'],
  ['Identity and access', 'Platform roles and groups', 'Entra ID, Okta, SailPoint (access reviews)', 'Keycloak'],
  ['Quality and observability', 'Lakeflow expectations, Databricks data quality monitoring, Snowflake data metric functions', 'Monte Carlo, Anomalo, Collibra DQ, Informatica DQ', 'Great Expectations, Soda Core, dbt tests'],
  ['Schema and contracts', 'Confluent Schema Registry', 'Collibra, DataHub Cloud contracts', 'Open Data Contract Standard, dbt contracts'],
  ['Encryption and secrets', 'AWS KMS, Azure Key Vault, Google Cloud KMS', 'HashiCorp Vault, Thales', 'Vault'],
  ['Audit and monitoring', 'system.access.audit, Snowflake ACCOUNT_USAGE, CloudTrail', 'Splunk, Microsoft Sentinel', 'OpenSearch'],
  ['Privacy and consent', '—', 'OneTrust, Securiti, TrustArc', '—'],
 ]),
 note('You do not need everything in this table. A typical stack is: native catalogs in each platform, <strong>one</strong> central catalog, OpenLineage for custom pipelines, native policy enforcement (or Immuta/Privacera when many platforms need identical policies), a quality tool, and the company\'s existing identity provider and SIEM.'),
 h3('Implementation roadmap'),
 table(['Phase', 'What to do', 'Deliverable'], [
  ['0. Operating model', 'Sponsor, governance council, domain owners and stewards; decide which metadata is mastered where', 'RACI, policies, first 50–200 critical data elements'],
  ['1. Identity foundation', 'One identity provider, SCIM-synced groups, no local users, least privilege by default', 'Groups such as <code>sales-analysts</code> usable in every platform'],
  ['2. Harvest technical metadata', 'Connect the central catalog to every platform; schedule harvesting; define naming and environment rules', 'Searchable inventory of all datasets'],
  ['3. Business context', 'Glossary, domains, owners, certification; link terms to tables and columns', 'Every gold asset has an owner, description and terms'],
  ['4. Classify and tag', 'Automatic classification plus steward review; one tag vocabulary used everywhere', 'PII and confidentiality tags on all sensitive columns'],
  ['5. Enforce security', 'Sync central tags to native tags; ABAC policies use tags, not table names; access requests through the catalog', 'Masking and row filters applied automatically to new tables'],
  ['6. Lineage end to end', 'Native lineage per platform, OpenLineage for Spark, Airflow and custom jobs, BI lineage, stitched with consistent dataset names', 'Column-level lineage from source to dashboard'],
  ['7. Quality and observability', 'Quality results and incidents published to the catalog next to each asset', 'Trust signals visible to every user'],
  ['8. Activate and measure', 'Impact analysis in CI, alerts, marketplace, coverage KPIs, audit reports', 'Governance scorecard per domain'],
 ]),
 h3('Security, step by step'),
 step(1, 'Authenticate centrally.', 'Single sign-on with MFA through the identity provider; service principals with short-lived credentials for pipelines; no shared accounts.'),
 step(2, 'Authorise with groups and attributes.', 'Role-based access control (RBAC) for coarse permissions such as "can use the sales catalog"; attribute-based access control (ABAC) for fine-grained rules such as "mask any column tagged <code>pii</code> unless the user is in <code>pii-readers</code>". ABAC scales because new tables are protected the moment they are tagged.'),
 step(3, 'Flow tags from the centre to the edges.', 'Classification happens once, in the central catalog or by a classifier; tags are synced to Unity Catalog governed tags, Snowflake object tags, Lake Formation LF-Tags and BigQuery policy tags; each platform\'s own policies then enforce them.'),
 step(4, 'Protect the data itself.', 'Encryption at rest with customer-managed keys where required, TLS in transit, private networking, tokenisation of the most sensitive identifiers.'),
 step(5, 'Govern access requests.', 'Users request access from the catalog; the owner approves; the grant is applied automatically and expires; periodic access reviews remove what is no longer needed.'),
 step(6, 'Audit everything.', 'Platform audit logs flow to the SIEM; reports show who accessed which classified data, and lineage shows where it went next.'),
 pre('''
  classifier / steward          central catalog              native platforms
  finds email column    --->    tag: pii=email      --->     UC governed tag    -> ABAC mask policy
                                 (one vocabulary)    --->     Snowflake tag      -> tag-based masking
                                                     --->     LF-Tag / policy tag-> column-level control
  user queries table in any platform  ->  sees ****@mail.com unless in pii-readers'''),
 h3('Tested building blocks'),
 p('<strong>1. Harvesting metadata with DataHub.</strong> An ingestion <em>recipe</em> names a source, optional <em>transformers</em> that add governance metadata on the way in, and a sink. This one assigns a domain and an owner to every table and a <code>pii</code> tag to any table whose name contains "customer":'),
 pre(RECIPE),
 note('Run with <code>datahub ingest -c recipe.yml</code> (acryl-datahub 1.7). It produced 28 metadata events: both tables received the sales domain and the owner group; <code>customer</code> received the pii tag and <code>orders</code> received none. In production the sink is <code>datahub-rest</code>, and the same pattern applies to the Snowflake, Unity Catalog, BigQuery, Kafka and dbt sources.'),
 p('<strong>2. Sending lineage from a custom job with OpenLineage.</strong> Platforms with built-in lineage report it themselves; custom Python or Java jobs should emit OpenLineage events so they appear in the same graph, down to column level:'),
 pre(OPENLINEAGE),
 note('Tested with openlineage-python 1.55: the event recorded <code>revenue ← sales.public.orders.amount (SUM)</code> and <code>order_date ← order_ts (CAST)</code>. DataHub, Marquez and other consumers accept these events over HTTP.'),
 p('<strong>3. Measuring governance coverage.</strong> Export the inventory from the catalog\'s API and track coverage per domain; "gold assets missing an owner or classification" is the number to drive to zero:'),
 pre(COVERAGE),
 table(['domain', 'assets', 'owner %', 'described %', 'classified %', 'lineage %', 'glossary %', 'gold gaps'], [
  ['hr', '2', '50', '50', '50', '100', '50', '0'],
  ['sales', '4', '75', '50', '75', '75', '50', '0'],
 ]),
 note('Tested on PySpark 3.5 with six sample assets. Gold tables are fully covered; the gaps are in silver and bronze, which tells stewards exactly where to work next.'),
 h3('Collibra vs DataHub'),
 p('Both are central metadata platforms, but they come from opposite directions. <strong>Collibra</strong> started as a business governance tool, built around the glossary, stewardship workflows and policies. <strong>DataHub</strong> started as an engineering metadata platform at LinkedIn, built around automated ingestion, lineage and APIs.'),
 table(['', 'Collibra', 'DataHub'], [
  [nw('Type'), 'Commercial SaaS platform', 'Open source (Apache 2.0), created at LinkedIn; managed version DataHub Cloud (formerly Acryl)'],
  [nw('Audience'), 'Governance office, data stewards, business users, compliance', 'Data engineers and platform teams, plus analysts'],
  [nw('Strength'), 'Business glossary, operating model, stewardship and approval workflows, policy management', 'Automated metadata ingestion, lineage, search, APIs and event-driven automation'],
  [nw('Model'), 'Configurable operating model: communities, domains, asset types, attributes, relations', 'Typed entities with aspects (dataset, dashboard, pipeline, glossary term, domain, data product); extensible model'],
  [nw('Ingestion'), 'Edge sites and harvesters, scheduled syncs, many enterprise connectors', 'Python ingestion framework with YAML recipes and dozens of connectors; pull and push (REST, Kafka, SDKs)'],
  [nw('Lineage'), 'Technical lineage via harvesters and SQL parsing; business lineage views', 'Table and column lineage from connectors and SQL parsing; accepts OpenLineage events'],
  [nw('Workflows'), 'Strong, configurable workflow engine: term approval, issue management, access requests', 'Lighter: proposals and approvals; richer workflows and forms in DataHub Cloud'],
  [nw('Quality'), 'Collibra Data Quality and Observability module', 'Assertions and data contracts; integrates results from Great Expectations, dbt tests and others'],
  [nw('Security'), 'Collibra Protect pushes masking and access policies to platforms such as Snowflake and Databricks', 'Governs access to metadata; data enforcement stays in the platforms, driven by tags through integrations and the Actions framework'],
  [nw('APIs'), 'REST APIs, integrations marketplace', 'GraphQL and REST APIs, Python and Java SDKs, Actions framework for automation, full source code'],
  [nw('Hosting'), 'SaaS; Edge component inside your network for private sources', 'Self-hosted (Kubernetes: GMS, Kafka, MySQL or PostgreSQL, Elasticsearch or OpenSearch) or DataHub Cloud'],
  [nw('Cost'), 'Enterprise licence; higher cost, lower engineering effort', 'Free software, but you pay in engineering and infrastructure to run it; or a subscription for DataHub Cloud'],
  [nw('Best fit'), 'Regulated enterprises (banks, insurers, pharma) needing formal stewardship, policies and audit evidence', 'Engineering-led companies wanting automation, openness and lineage at scale, and willing to customise'],
 ]),
 h3('How to choose'),
 ul(['Choose <strong>Collibra</strong> when the main driver is regulation and business ownership: formal glossary approval, stewardship workflows, policy evidence for auditors (BCBS 239, GDPR), and a governance office that will own the tool',
     'Choose <strong>DataHub</strong> when the main driver is engineering productivity: discovery, column-level lineage, impact analysis in CI, metadata as code, and the freedom to extend and automate',
     'Some large companies use <strong>both</strong>: DataHub (or native catalogs) for technical metadata and lineage, synchronised into Collibra for the business glossary and governance workflows. If you do this, decide which tool <em>masters</em> each kind of metadata, so there is no second source of truth',
     'Also on most shortlists: <strong>Microsoft Purview</strong> (Azure and Fabric estates), <strong>Alation</strong> (catalog with strong usage-based curation), <strong>Atlan</strong> (active metadata, modern UI), <strong>Informatica CDGC</strong> (Informatica estates), <strong>OpenMetadata</strong> (open source alternative to DataHub)']),
 h3('Common mistakes'),
 table(['Mistake', 'Result', 'Better approach'], [
  ['Buying a catalog before defining owners', 'An empty catalog nobody maintains', 'Operating model and critical data elements first'],
  ['Two sources of truth for the glossary or tags', 'Conflicting definitions and policies', 'One master per metadata type, synced one way'],
  ['Policies written per table', 'New tables are unprotected', 'ABAC on tags, applied automatically'],
  ['Central tool in the query path of every platform', 'Latency, outages, vendor lock-in', 'Define centrally, enforce natively'],
  ['Lineage only for one platform', 'Impact analysis stops at the platform boundary', 'Native lineage plus OpenLineage, with consistent dataset names'],
  ['Measuring tool adoption, not coverage', 'Looks busy, governs little', 'Coverage KPIs: owners, classification, lineage, certified usage'],
 ]),
 h3('Interview-ready summary'),
 summary([
  '"I design centralised governance as a <strong>control plane</strong> over many <strong>data planes</strong>. One central metadata platform, such as Collibra or DataHub, holds technical, business, lineage, governance, quality and usage metadata for every system. Enforcement stays native: Unity Catalog, Snowflake, Lake Formation and BigQuery apply the masks, row filters and grants. The principle is define centrally, enforce natively."',
  '"The metadata types I collect are technical, business, operational, lineage, governance, security, quality, usage, privacy, reference and master, and AI metadata, and I make it <strong>active</strong>: tags drive masking policies, quality failures pause pipelines and schema changes trigger impact analysis in CI."',
  '"I implement it in phases: operating model and critical data elements; identity with SCIM groups; harvesting from every platform; glossary and owners; classification with one tag vocabulary; ABAC policies on those tags in each platform; end-to-end lineage with native capture plus OpenLineage; quality signals in the catalog; then coverage KPIs per domain."',
  '"For tools, Collibra is a commercial, business-led platform, strongest in glossary, stewardship workflows and policy evidence for regulated firms. DataHub is open source and engineering-led, strongest in automated ingestion, column lineage, APIs and automation. I choose by the main driver, regulation or engineering productivity, and if both are used, I make sure each kind of metadata has exactly one master."',
 ]),
 h3('Follow-up interview questions'),
 h3('Q1. Why do you need a central catalog if Unity Catalog already has a catalog and lineage?'),
 p('Unity Catalog governs what runs on Databricks, very well. It does not see the Oracle sources, the Snowflake finance warehouse, Kafka topics or the Power BI semantic models. A central catalog stitches those together for end-to-end lineage, one glossary and one place to search. Unity Catalog stays the enforcement point and a key metadata <em>source</em> for the central catalog.'),
 h3('Q2. How do you avoid two sources of truth between the central catalog and platform catalogs?'),
 p('Decide mastership per metadata type. Technical metadata is mastered in the platforms and harvested one way into the centre. Business metadata, such as glossary terms, owners and classifications, is mastered in the central catalog and pushed one way out as tags and comments. Never let both sides edit the same field.'),
 h3('Q3. What is active metadata?'),
 p('Metadata that triggers action instead of only being displayed: a pii tag that creates a mask, a failed freshness check that alerts the owner and marks dashboards as stale, a deprecated table that warns its users, a column change that lists downstream impact on the pull request. DataHub\'s Actions framework, Atlan and Collibra workflows are examples.'),
 h3('Q4. How do you make lineage consistent across many platforms?'),
 p('Use native lineage where it exists, OpenLineage for everything you build, and a naming convention for dataset identifiers (platform, instance, database, schema, table), so the same table gets the same name from every producer and the graph joins up. Measure the share of pipelines that emit lineage.'),
 h3('Q5. How do you prove to an auditor that personal data is protected?'),
 p('Show the classification coverage of personal data columns, the tag-based policies that mask them, access-review records, audit logs of who read classified data, and lineage showing every downstream copy is also tagged and masked. A central catalog plus SIEM produces these as repeatable reports rather than one-off spreadsheets.'),
])

FAQ_CENTRAL = [
 ['What does "define centrally, enforce natively" mean?', 'Metadata, classifications and policies are defined once in a central catalog; each platform\'s native engine (Unity Catalog, Snowflake, Lake Formation, BigQuery) enforces them'],
 ['What are the types of metadata?', 'Technical, business, operational, lineage, governance, security, quality, usage, privacy, reference and master, and AI/ML metadata; plus passive vs active'],
 ['What is the difference between Collibra and DataHub?', 'Collibra is commercial and business-led (glossary, stewardship workflows, policies); DataHub is open source and engineering-led (automated ingestion, lineage, APIs, automation)'],
 ['What is active metadata?', 'Metadata that drives automatic actions, such as a tag that applies a mask or a failed check that pauses a pipeline'],
]

def apply(sections):
    out = []
    for sid, title, blocks in sections:
        if sid == 'faq':
            blocks = [b.replace('</sc-raw-tbody>', ''.join(
                '<sc-raw-tr><sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + q + '</sc-raw-td>'
                '<sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + a + '</sc-raw-td></sc-raw-tr>'
                for q, a in FAQ_CENTRAL) + '</sc-raw-tbody>') for b in blocks]
        out.append((sid, title, blocks))
        if sid == 'enterprise-lineage':
            out.append(CENTRAL)
    return out
