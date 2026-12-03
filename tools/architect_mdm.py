"""Master data management: what it is, how it works, and how it differs from an OLTP database and a warehouse.
Code tested in test_mdm.py (PySpark 3.5)."""
from docmerge import *
from architect_modelling import summary

MDM = ('mdm', 'Master Data Management (MDM)', [
 p('<strong>Master data</strong> is the small set of core business entities that many systems share: <strong>customers, products, suppliers, employees, locations and accounts</strong>. <strong>Master data management (MDM)</strong> is the discipline, process and tooling that creates <strong>one trusted version</strong> of each of those entities, the <strong>golden record</strong>, and keeps every system linked to it.'),
 p('The problem it solves: the same customer exists in the CRM as "Asha Rao", in the web shop as "asha rao" with another city, and in the loyalty app as "A. Rao" with only a phone number. Without MDM, reports count three customers, marketing sends three emails and compliance cannot answer "what do we hold about this person?"'),
 h3('Three kinds of data'),
 table(['Type', 'What it is', 'Examples', 'Changes', 'Managed by'], [
  ['Master data', 'Core entities the business runs on', 'Customer, product, supplier, employee', 'Slowly', 'MDM'],
  ['Reference data', 'Fixed code lists that classify other data', 'Country, currency, status codes, units', 'Rarely', 'Reference data management, often part of MDM'],
  ['Transactional data', 'Events that happen to master data', 'Orders, payments, clicks, shipments', 'Constantly, high volume', 'OLTP applications, then the warehouse'],
 ]),
 h3('MDM vs a regular database vs a data warehouse'),
 table(['', 'Operational database (OLTP)', 'Data warehouse / lakehouse', 'MDM hub'], [
  ['Main purpose', 'Run one application: take orders, store accounts', 'Analyse history across the business', 'Create and govern one trusted version of each core entity'],
  ['Data held', "That application's own records, including transactions", 'Integrated history of transactions and dimensions', 'Master entities only, plus links to every source record'],
  ['Scope', 'One system', 'Many sources, read-only copies', 'Many sources, and it can feed corrections back'],
  ['Duplicates', 'Unaware of the same customer in other systems', 'Inherits duplicates unless someone resolves them', 'Matches and merges duplicates: its core job'],
  ['Key output', 'Rows for the app', 'Facts, dimensions, reports, ML features', 'Golden record, cross-reference (source ID → master ID), hierarchies'],
  ['Data flow', 'Users and apps write to it', 'One way: sources → warehouse → BI', 'Two way: sources → hub → back to sources and to the warehouse'],
  ['History', 'Usually current state only', 'Full history (SCD, snapshots)', 'Current golden record plus an audit trail of every merge and edit'],
  ['Volume', 'High transaction rate', 'Very large: billions of rows', 'Small: millions of entities, not billions of events'],
  ['People', 'App users', 'Analysts, data scientists', 'Data stewards who review matches and approve changes'],
  ['Examples', 'PostgreSQL, Oracle, SQL Server behind an app', 'Snowflake, Databricks, BigQuery, Fabric', 'Informatica MDM, Reltio, SAP MDG, Profisee, Stibo STEP, Semarchy'],
 ]),
 p('The key point: a database <em>stores</em> data for one application and a warehouse <em>analyses</em> data from many, but neither decides <em>which</em> record is the real customer. MDM is the system that decides, and both of the others then use its answer. In the warehouse, the MDM master ID becomes the business key of the conformed <code>dim_customer</code>.'),
 pre('''
  CRM        Web shop     Loyalty app      ERP
   |            |             |             |
   +------------+------+------+-------------+
                       v
              MDM HUB  (match -> merge -> survivorship -> steward review)
              golden records + cross-reference + hierarchies
                       |
         +-------------+--------------+
         v                            v
  back to source apps         data warehouse / lakehouse
  (corrected address,         dim_customer keyed by master_id,
   master ID stamped)         so every fact joins to one customer'''),
 h3('How MDM works: the core steps'),
 table(['Step', 'What happens', 'Example'], [
  ['1. Standardise', 'Clean and normalise values before comparing them', 'Lower-case and trim emails; keep the last 10 digits of phones; parse addresses'],
  ['2. Match', 'Find records that are the same entity, using exact (deterministic) and fuzzy (probabilistic or ML) rules', 'Same email, or same phone, or similar name in the same city'],
  ['3. Merge', 'Group matched records under one master ID', 'CRM-1, WEB-7 and LOY-3 become master CRM-1'],
  ['4. Survivorship', 'Choose the best value of each attribute from the group', 'Name from the most trusted source; email from the most recent update'],
  ['5. Steward review', 'People resolve uncertain matches and conflicts', '"Ravi Kumar" vs "Ravi Kumarr": same person?'],
  ['6. Publish and sync', 'Share golden records and the cross-reference with every consumer', 'APIs or events to apps; tables to the warehouse'],
 ]),
 h3('A tested match, merge and survivorship example'),
 p('Five customer records from three systems. Step 1 standardises the values and gives each source a trust rank:'),
 pre('''
CREATE OR REPLACE TEMP VIEW std AS
SELECT *,
       NULLIF(LOWER(TRIM(email)), '')                         AS email_n,
       RIGHT(REGEXP_REPLACE(phone, '[^0-9]', ''), 10)         AS phone_n,
       CASE source WHEN 'CRM' THEN 1 WHEN 'LOY' THEN 2 ELSE 3 END AS trust
FROM customer_sources;'''),
 p('Steps 2 and 3 match on email, then on phone, so records linked through either one end up under the same master ID:'),
 pre('''
CREATE OR REPLACE TEMP VIEW matched AS
WITH pass1 AS (
  SELECT *, MIN(source_id) OVER (PARTITION BY COALESCE(email_n, source_id)) AS g1
  FROM std),
pass2 AS (
  SELECT *, MIN(g1) OVER (PARTITION BY COALESCE(phone_n, source_id)) AS g2
  FROM pass1)
SELECT *, MIN(g2) OVER (PARTITION BY g1) AS master_id
FROM pass2;'''),
 table(['source_id', 'email (standardised)', 'phone (standardised)', 'master_id'], [
  ['CRM-1', 'asha.rao@mail.com', '9845012345', 'CRM-1'],
  ['WEB-7', 'asha.rao@mail.com (was " ASHA.RAO@MAIL.COM ")', '—', 'CRM-1 (same email)'],
  ['LOY-3', '—', '9845012345 (was "98450-12345")', 'CRM-1 (same phone)'],
  ['CRM-2', 'ravi@mail.com', '9000000001', 'CRM-2'],
  ['WEB-9', 'ravi.k@other.com', '9000000002', 'WEB-9'],
 ]),
 p('Step 4 builds the golden record with <strong>survivorship rules</strong>, one per attribute:'),
 pre('''
SELECT master_id,
       MIN_BY(name, trust)                                                AS name,
       MAX_BY(email_n, CASE WHEN email_n IS NOT NULL THEN updated_at END) AS email,
       MIN_BY(phone_n, CASE WHEN phone_n IS NOT NULL THEN trust END)      AS phone,
       MAX_BY(city, updated_at)                                           AS city,
       COUNT(*)                                                           AS source_records
FROM matched
GROUP BY master_id;'''),
 table(['master_id', 'name', 'email', 'phone', 'city', 'source_records'], [
  ['CRM-1', 'Asha Rao (CRM is most trusted)', 'asha.rao@mail.com', '9845012345', 'Mumbai (latest update)', '3'],
  ['CRM-2', 'Ravi Kumar', 'ravi@mail.com', '9000000001', 'Delhi', '1'],
  ['WEB-9', 'Ravi Kumarr', 'ravi.k@other.com', '9000000002', 'Delhi', '1'],
 ]),
 p('Step 5 sends uncertain pairs to a data steward instead of merging them automatically:'),
 pre('''
SELECT a.master_id AS record_a, b.master_id AS record_b, a.name AS name_a, b.name AS name_b,
       LEVENSHTEIN(LOWER(a.name), LOWER(b.name)) AS name_distance
FROM matched a JOIN matched b
  ON a.master_id < b.master_id AND a.city = b.city
WHERE LEVENSHTEIN(LOWER(a.name), LOWER(b.name)) <= 2;'''),
 note('Tested on PySpark 3.5: five source records became three golden records, and one pair (CRM-2 and WEB-9, "Ravi Kumar" vs "Ravi Kumarr", distance 1) went to the review queue. The two-pass match is a teaching simplification: real MDM tools and libraries such as Splink or Zingg use blocking, weighted probabilistic scores and graph connected components, so chains of links of any length are merged.'),
 h3('The cross-reference table'),
 p('MDM never throws the source IDs away. A <strong>cross-reference</strong> (xref) table maps every source record to its master ID, which is what lets the warehouse, the apps and auditors trace any golden record back to where it came from:'),
 table(['master_id', 'source', 'source_id'], [
  ['CRM-1', 'CRM', 'CRM-1'], ['CRM-1', 'LOY', 'LOY-3'], ['CRM-1', 'WEB', 'WEB-7'], ['CRM-2', 'CRM', 'CRM-2'], ['WEB-9', 'WEB', 'WEB-9'],
 ]),
 h3('MDM implementation styles'),
 table(['Style', 'How it works', 'Golden record lives', 'When to use it'], [
  ['Registry', 'Hub stores only match links and IDs; data stays in the sources', 'Assembled on read', 'Quick start, read-only analytics, least disruption'],
  ['Consolidation', 'Hub copies and merges source data; sources are not updated', 'In the hub, for analytics', 'Better reporting and a single customer view in the warehouse'],
  ['Coexistence', 'Hub merges data and syncs corrections back to sources', 'In the hub and the sources', 'Several systems keep editing, but should agree'],
  ['Centralised (transaction hub)', 'Master data is created and edited only in the hub', 'In the hub only', 'Strict control, such as product or supplier onboarding'],
 ]),
 h3('Tools'),
 table(['Category', 'Examples'], [
  ['Enterprise MDM platforms', 'Informatica MDM (IDMC), Reltio, SAP Master Data Governance, Profisee (integrates with Microsoft Purview and Fabric), Stibo Systems STEP, Semarchy, TIBCO EBX'],
  ['Customer data platforms with identity resolution', 'Segment, mParticle, Salesforce Data Cloud: identity stitching for marketing, lighter on governance'],
  ['Open-source entity resolution on Spark', 'Splink (probabilistic record linkage), Zingg (ML-based matching), often run on Databricks'],
  ['Cloud services', 'AWS Entity Resolution'],
 ]),
 h3('Common challenges'),
 table(['Challenge', 'How to handle it'], [
  ['Over-matching: two people merged into one', 'Conservative automatic thresholds, steward review for the grey zone, and an unmerge capability'],
  ['Under-matching: duplicates remain', 'Better standardisation, more match attributes, fuzzy and ML matching'],
  ['No business ownership', 'Named data owners and stewards per domain; MDM is a governance programme, not just a tool'],
  ['Trying to master everything at once', 'Start with one domain, usually customer or product, and a few critical attributes'],
  ['Privacy', 'Golden records concentrate personal data: classify, mask and apply consent and deletion across the xref'],
  ['Keeping sources in sync', 'Event-driven updates and stamping the master ID back into source systems'],
 ]),
 h3('Interview-ready summary'),
 summary([
  '"MDM, master data management, creates <strong>one trusted golden record</strong> for core shared entities such as customer, product and supplier, which otherwise exist as different, conflicting copies in many systems."',
  '"It works in steps: standardise, match with exact and fuzzy rules, merge under a master ID, apply <strong>survivorship rules</strong> to pick the best value of each attribute, send uncertain matches to data stewards, then publish the golden record and a <strong>cross-reference</strong> of source IDs to master IDs."',
  '"It differs from an operational database, which stores data for one application and does not know about duplicates elsewhere, and from a data warehouse, which integrates high-volume transactions for analysis but does not decide which record is the real customer. MDM handles a small volume of master data, is governed by stewards, and often flows two ways, sending corrections back to source systems."',
  '"The three work together: MDM decides who the customer is, the master ID becomes the business key of the conformed customer dimension, and the warehouse joins every fact to it, so reports count each customer once."',
 ]),
])

def qa(n, q, blocks):
    return [h3(f'Q{n}. {q}')] + blocks

TYPES = [
 h3('Types of MDM'),
 p('"Types of MDM" can mean four different things, so a strong answer names the angle first. The two most often asked are <strong>by domain</strong> and <strong>by usage</strong>.'),
 table(['Classified by', 'Types', 'What it means'], [
  ['<strong>Domain</strong> (which entity is mastered)', 'Customer or party, product, supplier or vendor, employee, location or site, asset, financial (chart of accounts, cost centres), reference data', 'Single-domain MDM masters one entity; <strong>multidomain MDM</strong> masters several on one platform and links them, such as customer ↔ product ↔ location'],
  ['<strong>Usage</strong>', '<strong>Operational</strong>, <strong>analytical</strong>, <strong>collaborative</strong>', 'Operational feeds golden records to live applications in real time; analytical feeds the warehouse and BI; collaborative runs workflows where several teams create and approve master data, such as new product or supplier onboarding'],
  ['<strong>Implementation style</strong>', 'Registry, consolidation, coexistence, centralised', 'Where the golden record lives and whether sources are updated (table above)'],
  ['<strong>Deployment</strong>', 'On-premises, cloud SaaS, hybrid', 'Reltio and Informatica IDMC are cloud-native; SAP MDG often runs with SAP S/4HANA'],
 ]),
 table(['Domain', 'Typical attributes', 'Main consumers'], [
  ['Customer / party', 'Name, identifiers, addresses, contacts, consent, segment, household', 'CRM, marketing, service, risk, analytics'],
  ['Product', 'SKU, description, category, attributes, pricing, packaging', 'E-commerce, ERP, supply chain (often with a PIM tool)'],
  ['Supplier / vendor', 'Legal name, tax ID, bank details, certifications, risk rating', 'Procurement, payables, compliance'],
  ['Employee', 'Person, role, org unit, manager, location', 'HR, IT access, payroll'],
  ['Location', 'Sites, stores, warehouses, geocodes', 'Logistics, sales territories'],
  ['Asset', 'Equipment, serial numbers, maintenance hierarchy', 'Operations, maintenance'],
  ['Financial', 'Chart of accounts, legal entities, cost centres', 'Finance, consolidation, regulatory reporting'],
 ]),
]

HIST_MERGE = '''
MERGE INTO golden_customer_hist t
USING (
  -- every incoming record, keyed so it meets its current row
  SELECT u.master_id AS merge_key, u.* FROM golden_updates u
  UNION ALL
  -- changed records again with a NULL key, so they fall through to INSERT
  SELECT NULL AS merge_key, u.*
  FROM golden_updates u
  JOIN golden_customer_hist h
    ON h.master_id = u.master_id AND h.is_current
   AND h.attr_hash <> sha2(concat_ws('|', u.name, u.email, u.city), 256)
) s
ON t.master_id = s.merge_key AND t.is_current
WHEN MATCHED AND t.attr_hash <> sha2(concat_ws('|', s.name, s.email, s.city), 256) THEN
  UPDATE SET valid_to = CAST(s.changed_at AS TIMESTAMP), is_current = false
WHEN NOT MATCHED THEN
  INSERT (master_id, name, email, city, attr_hash, valid_from, valid_to, is_current)
  VALUES (s.master_id, s.name, s.email, s.city,
          sha2(concat_ws('|', s.name, s.email, s.city), 256),
          CAST(s.changed_at AS TIMESTAMP), NULL, true);'''

FOLLOWUPS = [h3('Follow-up interview questions'),
 p('Interviewers rarely stop at "what is MDM?". These are the follow-ups that usually come next, with answers at the depth a senior or architect role expects.')] + \
 qa(1, 'What is the difference between MDM and data governance?', [
  p('<strong>Data governance</strong> is the framework for <em>all</em> data: policies, standards, roles (owners, stewards), decision rights and quality rules. <strong>MDM</strong> is one programme that <em>applies</em> that framework to master data, with its own processes and tools.'),
  table(['', 'Data governance', 'MDM'], [
   ['Scope', 'All data: master, transactional, analytical, AI', 'Master and reference data only'],
   ['Output', 'Policies, glossary, ownership, quality standards, access rules', 'Golden records, cross-reference, hierarchies'],
   ['Nature', 'Organisational: people and decisions', 'Operational: processes and a platform'],
   ['Tools', 'Collibra, Purview, Unity Catalog, Alation', 'Informatica MDM, Reltio, SAP MDG, Profisee'],
  ]),
  p('They depend on each other: governance decides who owns customer data, which attributes are critical and which source is trusted; MDM enforces those decisions in its match and survivorship rules. MDM without governance becomes an expensive duplicate-matching tool that nobody trusts.'),
 ]) + qa(2, 'What is a golden record?', [
  p('The <strong>golden record</strong> (also "best version of truth") is the single, most accurate version of an entity, built by matching records from several sources and choosing the best value for each attribute. It usually does <em>not</em> equal any one source record: in the example above, Asha\'s golden record takes the name from the CRM, the email from the web shop and the latest city.'),
  ul(['A stable <strong>master ID</strong> that never changes, even when sources do',
      'Best attribute values, each with <strong>lineage</strong>: which source supplied it and when',
      'Links to every contributing source record (the cross-reference)',
      'Status and history: active, merged, retired; versions over time',
      'Relationships and hierarchies: household, parent company, product family']),
 ]) + qa(3, 'What is the difference between MDM and a Customer 360 platform?', [
  p('MDM answers <strong>"who is this customer?"</strong>: a governed, high-precision identity with core attributes. A <strong>Customer 360</strong> answers <strong>"everything about this customer"</strong>: the identity plus orders, payments, service cases, marketing interactions, web behaviour and scores, usually for front-office users.'),
  table(['', 'MDM', 'Customer 360 / CDP'], [
   ['Focus', 'Identity and core attributes', 'Full profile: identity + transactions + interactions + behaviour'],
   ['Matching', 'High precision, steward-reviewed; false merges are costly', 'Often probabilistic identity stitching of cookies and devices, tolerant of some error'],
   ['Users', 'Operational systems, data teams, compliance', 'Sales, service, marketing'],
   ['Governance', 'Strong: owners, stewards, audit', 'Lighter, driven by activation needs'],
   ['Examples', 'Informatica MDM, Reltio, SAP MDG', 'Salesforce Data Cloud, Segment, Adobe Real-Time CDP'],
  ]),
  p('Best practice: build the Customer 360 <strong>on top of</strong> MDM. The master ID is the spine that every transaction and interaction is attached to. A 360 without MDM shows three half-profiles of the same person.'),
 ]) + qa(4, 'What are matching and survivorship rules?', [
  p('<strong>Matching rules</strong> decide whether two records are the same entity. <strong>Survivorship rules</strong> decide which value wins for each attribute once they are matched.'),
  table(['Matching approach', 'How it works', 'Example'], [
   ['Deterministic', 'Exact match on standardised strong identifiers', 'Same tax ID, LEI, passport number or verified email'],
   ['Probabilistic', 'Weighted score across many attributes (Fellegi-Sunter model); fuzzy measures such as Jaro-Winkler, edit distance, phonetic codes', 'Name 0.92 similar + same date of birth + same postcode → score 0.95'],
   ['ML-based', 'A model trained on steward decisions predicts match probability', 'Zingg, Reltio and Informatica use ML matching'],
  ]),
  p('Scores fall into three bands: <strong>auto-merge</strong> above an upper threshold, <strong>steward review</strong> in the grey zone, <strong>no match</strong> below. <strong>Blocking</strong> compares only records sharing a cheap key, such as postcode or the first letters of a surname, to avoid comparing every record with every other.'),
  table(['Survivorship rule', 'Picks', 'Typical use'], [
   ['Source trust', 'Value from the most trusted source for that attribute', 'Legal name from the KYC system'],
   ['Most recent', 'Latest updated value', 'Email, phone, address'],
   ['Most complete', 'Longest or most populated value', 'Full name over an initial'],
   ['Most frequent', 'Value most sources agree on', 'Date of birth'],
   ['Validated', 'Value that passed external verification', 'Postal-verified address'],
   ['Steward override', 'A human decision, which always wins', 'Resolved conflicts'],
  ]),
  p('Two golden rules: never let a NULL overwrite a real value, and define survivorship <em>per attribute</em>, not per record.'),
 ]) + qa(5, 'What is the difference between registry and consolidation MDM?', [
  table(['', 'Registry', 'Consolidation'], [
   ['Stores', 'Only IDs, match links and the cross-reference', 'A physical copy of the cleansed, merged golden records'],
   ['Golden view', 'Assembled at read time from the sources (virtual)', 'Pre-built and stored in the hub'],
   ['Source systems', 'Untouched', 'Untouched: corrections do not flow back'],
   ['Data quality', 'Sources stay as they are; view is only as good as runtime rules', 'Cleansed and enriched in the hub'],
   ['Performance', 'Depends on calls to every source', 'Fast reads from the hub'],
   ['Effort and risk', 'Lowest; quickest to start', 'Moderate'],
   ['Best for', 'Quick single view, many systems you cannot change, data that must stay in place', 'Analytics, reporting and a trusted dim_customer in the warehouse'],
  ]),
  p('Both are read-only towards the sources. If sources must also be corrected, move to <strong>coexistence</strong>; if all creation must be controlled, move to <strong>centralised</strong>. Many companies start with registry or consolidation and evolve.'),
 ]) + qa(6, 'How do you handle conflicting customer records from different systems?', [
  ul(['<strong>Standardise first</strong>: many "conflicts" are formatting, such as "+91 98450 12345" vs "98450-12345"',
      '<strong>Agree source trust per attribute</strong> with the data owners: KYC system for legal name and date of birth, billing for address, CRM for contact preferences',
      '<strong>Apply survivorship rules</strong>, recording which source won each attribute and why',
      '<strong>Route true conflicts to stewards</strong>: two trusted sources with different dates of birth should not be auto-resolved',
      '<strong>Keep everything</strong>: losing values stay in history and the cross-reference, so decisions can be audited and reversed',
      '<strong>Support unmerge</strong>: a wrong merge must be undoable, with facts re-pointed to the right master IDs',
      '<strong>Fix at source</strong>: in coexistence style, send corrections back so the conflict does not return tomorrow',
      '<strong>Measure</strong>: duplicate rate, false-merge rate, steward backlog and time to resolve']),
 ]) + qa(7, 'How do you maintain historical changes in master data?', [
  p('Master data needs three kinds of history: <strong>attribute history</strong> (Asha moved from Pune to Mumbai), <strong>identity history</strong> (records merged or unmerged) and an <strong>audit trail</strong> (who changed what, and which steward approved it).'),
  p('Attribute history is usually kept as <strong>SCD Type 2</strong> on the golden record. This Delta Lake MERGE closes the old version and inserts the new one in one atomic step:'),
  pre(HIST_MERGE),
  table(['master_id', 'city', 'valid_from', 'valid_to', 'is_current'], [
   ['CRM-1', 'Pune', '2026-01-10', '2026-09-01', 'false'],
   ['CRM-1', 'Mumbai', '2026-09-01', 'NULL', 'true'],
   ['CRM-2', 'Delhi', '2026-02-01', 'NULL', 'true (unchanged, untouched)'],
   ['CRM-7', 'Chennai', '2026-09-01', 'NULL', 'true (new customer)'],
  ]),
  note('Tested on PySpark 3.5 with Delta Lake 3.2: 1 row updated, 2 inserted. Re-running the same batch changed nothing, because the attribute hash detects that nothing changed. Asking for CRM-1\'s city on 2026-05-01 returned Pune.'),
  ul(['<strong>Identity history</strong>: keep the cross-reference with valid_from and valid_to too, so a merge or unmerge on a date can be replayed and old reports reproduced',
      '<strong>Audit trail</strong>: an append-only change log of every edit, merge and steward decision with user and reason',
      '<strong>Bitemporal history</strong> for regulated industries: <em>valid time</em> (when it was true in the real world) and <em>system time</em> (when we recorded it), so you can answer "what did we know on 31 March?"',
      'Do not rely on Delta time travel for business history: VACUUM and retention settings remove old versions']),
 ]) + qa(8, 'What is the difference between MDM and a data warehouse?', [
  p('A <strong>data warehouse</strong> integrates large volumes of transactional history from many systems for <em>analysis</em>. It is one-way and read-only towards the sources, and it inherits whatever duplicates arrive. <strong>MDM</strong> manages a small volume of core entities to <em>resolve and govern identity</em>: it matches, merges and applies survivorship, involves human stewards, and can push corrections back to operational systems in real time.'),
  p('They are complementary, not alternatives: MDM produces the master ID and golden attributes; the warehouse uses them as the business key and attributes of conformed dimensions such as <code>dim_customer</code>, then adds the facts. The full comparison is in the table at the top of this section.'),
 ]) + qa(9, 'How do you integrate MDM with Kafka and a lakehouse?', [
  pre('''
SOURCES                     KAFKA                        MDM HUB
CRM, core banking,   CDC   crm.customer.cdc      --->   match, merge,
web, loyalty   ----------> web.customer.cdc             survivorship,
(Debezium, GoldenGate)     loyalty.customer.cdc         stewardship
                                                             |
                           mdm.customer.golden   <-----------+  compacted topic,
                           mdm.customer.xref     <-----------+  key = master_id
                              |            |
               +--------------+            +--------------------+
               v                                                v
     operational apps update                LAKEHOUSE (Structured Streaming)
     their local copies                     bronze: raw golden and xref events
                                            silver: golden_customer_hist (SCD2 MERGE)
                                                    xref_hist
                                            gold:   dim_customer, Customer 360'''),
  ul(['<strong>Inbound</strong>: change data capture (Debezium, Oracle GoldenGate, Qlik) streams every source change into one topic per source, so MDM sees changes in seconds instead of nightly files',
      '<strong>Outbound</strong>: the hub publishes golden-record events to a <strong>log-compacted</strong> topic keyed by master_id, so the topic always holds the latest state of every customer and new consumers can rebuild from it. Merges and unmerges go to a separate xref topic',
      '<strong>Ordering</strong>: keying by master_id puts all events for one customer in one partition, which keeps them in order',
      '<strong>Contracts</strong>: Avro or Protobuf schemas in a schema registry, with compatibility rules, so producers cannot break consumers',
      '<strong>Lakehouse</strong>: Spark Structured Streaming reads the topics into bronze, then each micro-batch runs the SCD2 MERGE above in <code>foreachBatch</code>; the checkpoint plus an idempotent MERGE gives exactly-once results in Delta',
      '<strong>Merges in facts</strong>: store source IDs in facts and resolve master IDs through the cross-reference when building gold, so a later merge or unmerge re-points history without rewriting fact tables']),
  pre('''
def upsert_golden(batch_df, batch_id):
    batch_df.createOrReplaceTempView("golden_updates")
    batch_df.sparkSession.sql(HIST_MERGE_SQL)      # the SCD2 MERGE shown above

(spark.readStream.format("kafka")
   .option("kafka.bootstrap.servers", "broker:9092")
   .option("subscribe", "mdm.customer.golden")
   .load()
   .select(F.from_json(F.col("value").cast("string"), golden_schema).alias("e"))
   .select("e.*")
   .writeStream
   .foreachBatch(upsert_golden)
   .option("checkpointLocation", "/chk/golden_customer_hist")
   .start())'''),
  note('The MERGE inside foreachBatch is the one tested above. The Kafka reader follows the standard Spark Structured Streaming API but was not run here, as it needs a broker. If one batch can hold several events for the same master_id, keep only the latest per key before the MERGE.'),
 ]) + qa(10, 'How would you implement MDM for customer and counterparty data in a global bank?', [
  p('Start with why the bank needs it: <strong>regulation and risk</strong>. Credit exposure must be aggregated per counterparty and per group (BCBS 239, large-exposure rules), KYC and anti-money-laundering rules require knowing the customer and its beneficial owners, and sanctions screening needs one reliable identity. A false merge in a bank is not a marketing nuisance: it can misstate risk or leak one client\'s data to another.'),
  table(['Design area', 'What I would do'], [
   ['Data model', 'A <strong>party model</strong>: one party (person or legal entity) with many roles (customer, counterparty, guarantor, issuer, beneficial owner) and relationships, rather than separate customer and counterparty silos'],
   ['Identifiers', 'Deterministic matching on strong IDs: <strong>LEI</strong> (ISO 17442, 20 characters), SWIFT BIC, company registration and tax numbers; national IDs for individuals, tokenised'],
   ['Hierarchies', 'Legal-entity hierarchy with direct and ultimate parent, enriched from GLEIF Level 2 "who owns whom" data and vendors such as Dun & Bradstreet or Moody\'s Orbis, so exposure rolls up to the group'],
   ['Matching', 'Deterministic first, then probabilistic on name and address with legal-suffix normalisation (Ltd, Limited, GmbH) and transliteration of non-Latin scripts; conservative auto-merge thresholds and four-eyes steward approval'],
   ['<span style="white-space: nowrap;">Survivorship</span>', 'KYC system authoritative for legal identity and date of birth; GLEIF for legal name and parent; CRM for contact preferences; steward overrides audited'],
   ['Style', '<strong>Centralised or coexistence</strong> for counterparty onboarding, run as a collaborative KYC workflow; <strong>consolidation</strong> first for retail customers across many legacy core systems'],
   ['Data residency', 'Regional hubs where law requires local storage (for example EU GDPR transfer rules, India\'s RBI payment-data localisation, China\'s PIPL), with a global index holding only pseudonymised keys and links'],
   ['History', 'Bitemporal history and a full audit trail, kept for the regulatory retention period'],
   ['Integration', 'CDC from core banking, cards, lending and trading into Kafka; golden and xref events back to them; a lakehouse for risk aggregation, regulatory reporting and Customer 360'],
   ['Screening', 'Sanctions and PEP screening (OFAC, UN, EU lists) runs on the golden record and its owners, re-run on every change'],
   ['Security', 'PII encrypted and tokenised, attribute-level access by role and region, consent tracked'],
   ['Governance', 'A client data office with owners per domain, critical data elements, data quality KPIs (duplicate rate, false-merge rate, LEI coverage, KYC completeness) and BCBS 239 evidence'],
  ]),
  p('<strong>Roadmap</strong>: (1) legal-entity counterparty master for risk, with the highest regulatory value; (2) hierarchies and beneficial ownership; (3) retail customer master region by region; (4) real-time operational sync and Customer 360. Each phase ships golden records that a regulator-facing report actually uses.'),
 ])

FAQ_MDM = [
 ['What is a golden record?', 'The single best version of an entity, built by matching source records and choosing the best value per attribute, with a stable master ID and lineage'],
 ['What is the difference between MDM and data governance?', 'Governance sets policies, ownership and standards for all data; MDM applies them to master data to produce governed golden records'],
 ['What are the types of MDM?', 'By domain (customer, product, supplier, employee, location, asset, financial), by usage (operational, analytical, collaborative) and by style (registry, consolidation, coexistence, centralised)'],
 ['What is MDM?', 'Master data management: the process and tools that create one trusted golden record for core entities such as customer and product across all systems'],
 ['How is MDM different from a data warehouse?', 'A warehouse integrates high-volume transactional history for analysis; MDM resolves and governs a small set of core entities and can sync corrections back to source systems. The warehouse uses MDM master IDs as dimension keys'],
 ['What is survivorship in MDM?', 'Rules that choose the best value of each attribute from matched records, such as the most trusted source, the most recent update or the most complete value'],
 ['What are the MDM implementation styles?', 'Registry, consolidation, coexistence and centralised (transaction hub), from least to most intrusive'],
]

def apply(sections):
    out = []
    for sid, title, blocks in sections:
        if sid == 'faq':
            blocks = [b.replace('</sc-raw-tbody>', ''.join(
                '<sc-raw-tr><sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + q + '</sc-raw-td>'
                '<sc-raw-td style="padding: 9px 14px; border-top: 1px solid #ecc8d4;">' + a + '</sc-raw-td></sc-raw-tr>'
                for q, a in FAQ_MDM) + '</sc-raw-tbody>') for b in blocks]
        out.append((sid, title, blocks))
        if sid == 'dq-kpis':
            blocks = list(MDM[2])
            i = blocks.index(h3('Interview-ready summary'))
            blocks = blocks[:i] + TYPES + blocks[i:] + FOLLOWUPS
            out.append((MDM[0], MDM[1], blocks))
    return out
