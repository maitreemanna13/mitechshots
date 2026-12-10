"""Chapter: Conceptual, logical and physical models; OLTP versus OLAP (Module 1, Advanced SQL and Enterprise Data
Modelling).

Written from widely published relational theory (normal forms) and vendor-neutral modelling practice. All
templates, examples and diagrams are original. Lab code: tools/course_code/model_levels, run by
tools/test_course_code.py (Python standard library and SQLite).
"""

CHAPTER = {
    'slug': 'modelling-levels-oltp-olap',
    'title': 'Conceptual, Logical and Physical Models; OLTP versus OLAP',
    'description': 'Move from business concepts to logical and physical models, normalise for transactions, '
                   'reshape for analytics, and know which decisions belong at each level.',
    'level': 'I',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Vendor-neutral modelling. Lab tested with Python 3.10 and its bundled SQLite 3.40 (foreign keys '
                'enabled with PRAGMA foreign_keys = ON).',
    'lab_minutes': 50,
    'prerequisites': [
        'Basic SQL: tables, primary keys and joins.',
        'Having read or worked with an entity-relationship diagram, even informally.',
    ],
    'objectives': [
        'Explain what a conceptual, a logical and a physical model each decide, and who reviews each.',
        'Express relationships with cardinality and optionality, and resolve many-to-many relationships.',
        'Normalise to third normal form and explain the anomalies normalisation prevents.',
        'Contrast OLTP and OLAP workloads and why they lead to different physical designs.',
        'Derive an analytical (star) model from an operational one without changing the answers.',
    ],
    'why': '<p>Data models are where business meaning becomes structure. A model that confuses "customer" with '
           '"account holder", allows an account without a product, or stores a customer\'s address on every '
           'transaction will produce wrong numbers for as long as it exists, and every downstream team will write '
           'code to work around it.</p>'
           '<p>Separating the levels of modelling is how architects keep the discussion productive: business '
           'stakeholders agree on concepts and rules without arguing about data types, and engineers choose '
           'physical structures without redefining the business. Knowing the difference between transactional '
           '(OLTP) and analytical (OLAP) design is then what lets the same business model serve both a core system '
           'and a reporting platform.</p>',
    'roles': ['Data Modeller', 'Data Architect', 'Senior Data Engineer', 'Analytics Engineer', 'Business Analyst '
              'working with data'],
    'outcomes': [
        'A logical model written as data, a review check that flags an unresolved many-to-many, and generated DDL.',
        'A demonstration that the database enforces the model (orphans, duplicates, missing mandatory values).',
        'A measured update anomaly in a denormalised table, and a star schema that gives identical answers.',
    ],
    'concepts': {
        'simple': '''
<p>A <strong>data model</strong> describes the things an organisation cares about, the facts it records about them
and how they relate. It is built at three levels:</p>
<ul>
<li><strong>Conceptual:</strong> the business concepts and how they relate, in business words. "A customer holds
one or more accounts; an account may be held by several customers." No attributes beyond the essentials, no
technology. Reviewed by business owners.</li>
<li><strong>Logical:</strong> entities, attributes, identifiers and relationships with exact cardinality and
optionality, normalised, still independent of any database product. Reviewed by data architects and analysts.</li>
<li><strong>Physical:</strong> tables, columns, data types, keys, constraints, indexes and partitions for a
specific platform. Reviewed by engineers and DBAs.</li>
</ul>
<p><strong>OLTP</strong> (online transaction processing) systems run the business: many small reads and writes,
each touching a few rows, with strict consistency. <strong>OLAP</strong> (online analytical processing) systems
analyse it: fewer, larger queries that read many rows and aggregate them. The same business model is usually
implemented twice: normalised for OLTP and reshaped for OLAP.</p>''',
        'intermediate': '''
<p><strong>Relationships.</strong> Each relationship has a <em>cardinality</em> (one-to-one, one-to-many,
many-to-many) and an <em>optionality</em> (must a child have a parent? must a parent have a child?). An account
must have a product (mandatory); a customer may have been referred by another customer (optional, and recursive).
Physical designs express these as foreign keys, with NOT NULL for mandatory relationships.</p>
<p><strong>Many-to-many</strong> relationships cannot be implemented directly. They are resolved with an
<em>associative entity</em> (customer_account), which often carries its own attributes: the holder's role, the
date they were added.</p>
<p><strong>Normalisation</strong> removes redundancy so each fact is stored once:</p>
<ul>
<li><strong>1NF:</strong> atomic values, no repeating groups (no "phone1, phone2, phone3" columns).</li>
<li><strong>2NF:</strong> every non-key attribute depends on the whole key (in customer_account, the customer's
name depends only on customer_id, so it does not belong there).</li>
<li><strong>3NF:</strong> no non-key attribute depends on another non-key attribute (a branch's region belongs in
branch, not repeated in every account).</li>
</ul>
<p>Redundancy causes <strong>anomalies</strong>: an update to one copy leaves others stale (the lab shows a
customer with two postcodes), an insert needs unrelated data, a delete loses a fact.</p>''',
        'advanced': '''
<p><strong>Beyond 3NF.</strong> Boyce-Codd normal form (BCNF) requires every determinant to be a candidate key;
it differs from 3NF only when there are overlapping candidate keys. Fourth and fifth normal forms deal with
independent multi-valued facts and join dependencies. In practice, a clean 3NF model with well-chosen identifiers
covers most operational needs; know the higher forms well enough to recognise their symptoms.</p>
<p><strong>OLTP physical design</strong> favours narrow rows, enforced keys and constraints, indexes on access
paths, and short transactions. Row-oriented storage suits it, because each operation reads or writes whole rows.</p>
<p><strong>OLAP physical design</strong> favours denormalised dimensions, facts at a declared grain, columnar
storage (a query reads only the columns it needs, and similar values compress well), partitioning and clustering,
and bulk loading. Constraints are often declared but not enforced, so pipelines must test them instead.</p>
<p><strong>Denormalising safely.</strong> In OLAP, redundancy is accepted because data is written by controlled
pipelines, not by users, and because analytical queries read far more than they write. The anomaly risk does not
disappear; it moves into the pipeline: dimension attributes must be rebuilt consistently when sources change, which
is what slowly changing dimensions manage (see <em>Slowly changing dimensions</em>).</p>
<p><strong>Other analytical models</strong> exist between the operational model and the star: an enterprise
normalised integration layer (often associated with Inmon), Data Vault (see <em>Data Vault 2.0</em>) and wide
denormalised tables for specific uses. They trade flexibility, auditability and ease of use differently.</p>''',
        'architect': '''
<p>The most important decisions are made at the conceptual and logical levels, and they are business decisions:</p>
<ul>
<li><strong>Definitions.</strong> What is a customer: a person, a legal entity, a household, any party holding a
product? Different answers give different counts, and the model must encode one answer per term.</li>
<li><strong>Identity.</strong> How is the same real-world thing recognised across systems? Natural identifiers
(national ID, LEI for legal entities, account numbers) are rarely complete or stable, which is why surrogate keys
and master data exist (see <em>Conformed dimensions, surrogate keys and natural keys</em>).</li>
<li><strong>Rules.</strong> Cardinality and optionality are business rules. "An account has exactly one primary
holder" is a rule the business must confirm; the model enforces it or the pipeline tests it.</li>
</ul>
<p>Keep the logical model as a maintained artefact, not a diagram drawn once. Version it, review changes, and
generate or check physical schemas from it where possible, as the lab does. When OLTP and OLAP models diverge, the
logical model is the reference that explains why both are correct.</p>''',
    },
    'diagrams': [
        {
            'id': 'three-levels',
            'title': 'Three levels of a data model',
            'caption': 'Each level adds decisions and a different reviewer. The conceptual model is agreed with the '
                       'business; the physical model is specific to a platform.',
            'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="tl3-t tl3-d" class="dg">
<title id="tl3-t">Conceptual, logical and physical data models</title>
<desc id="tl3-d">Conceptual: Customer holds Account, many to many, reviewed by business owners. Logical: Customer, CustomerAccount with role, and Account with identifiers, attributes and optionality, reviewed by data architects. Physical: tables customer, customer_account and account with data types, primary and foreign keys and indexes for SQLite or another platform, reviewed by engineers.</desc>
<rect class="dg-box" x="10" y="20" width="195" height="150" rx="8"/>
<text class="dg-txt" x="107" y="44" text-anchor="middle">Conceptual</text>
<text class="dg-mut" x="107" y="76" text-anchor="middle">Customer</text><text class="dg-mut" x="107" y="96" text-anchor="middle">holds (many to many)</text><text class="dg-mut" x="107" y="116" text-anchor="middle">Account</text>
<text class="dg-mut" x="107" y="156" text-anchor="middle">business owners</text>
<rect class="dg-acc" x="222" y="20" width="195" height="150" rx="8"/>
<text class="dg-txt" x="319" y="44" text-anchor="middle">Logical</text>
<text class="dg-mut" x="319" y="70" text-anchor="middle">Customer (customer_id)</text><text class="dg-mut" x="319" y="88" text-anchor="middle">CustomerAccount (role)</text><text class="dg-mut" x="319" y="106" text-anchor="middle">Account (account_id)</text><text class="dg-mut" x="319" y="124" text-anchor="middle">mandatory / optional</text>
<text class="dg-mut" x="319" y="156" text-anchor="middle">data architects</text>
<rect class="dg-warn" x="434" y="20" width="195" height="150" rx="8"/>
<text class="dg-txt" x="531" y="44" text-anchor="middle">Physical</text>
<text class="dg-mut" x="531" y="70" text-anchor="middle">customer_account</text><text class="dg-mut" x="531" y="88" text-anchor="middle">PK (customer_id, account_id)</text><text class="dg-mut" x="531" y="106" text-anchor="middle">FK, NOT NULL, types</text><text class="dg-mut" x="531" y="124" text-anchor="middle">indexes, partitions</text>
<text class="dg-mut" x="531" y="156" text-anchor="middle">engineers, DBAs</text>
<text class="dg-mut" x="10" y="196">Business meaning is fixed in the first two; the third can change with the platform.</text>
</svg>''',
        },
        {
            'id': 'oltp-olap',
            'title': 'The same business, two physical shapes',
            'caption': 'Normalised for transactions (each fact stored once, enforced), reshaped as a star for '
                       'analysis (fewer joins, attributes together). The lab shows both give identical answers.',
            'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="oo-t oo-d" class="dg">
<title id="oo-t">Normalised OLTP schema versus star schema</title>
<desc id="oo-d">Left: six normalised tables, branch, customer, product, account, customer_account and posting, linked by foreign keys. Right: a star with fact_posting in the centre, joined to dim_account, which combines product, branch and primary holder, and dim_date.</desc>
<text class="dg-txt" x="20" y="20">OLTP: normalised</text>
<g class="dg-box"><rect x="20" y="34" width="90" height="28" rx="4"/><rect x="130" y="34" width="90" height="28" rx="4"/><rect x="240" y="34" width="90" height="28" rx="4"/>
<rect x="130" y="100" width="90" height="28" rx="4"/><rect x="20" y="100" width="90" height="28" rx="4"/><rect x="130" y="166" width="90" height="28" rx="4"/></g>
<g class="dg-txt"><text x="65" y="53" text-anchor="middle">branch</text><text x="175" y="53" text-anchor="middle">product</text><text x="285" y="53" text-anchor="middle">customer</text>
<text x="175" y="119" text-anchor="middle">account</text><text x="65" y="119" text-anchor="middle">cust_acct</text><text x="175" y="185" text-anchor="middle">posting</text></g>
<g class="dg-line"><line x1="65" y1="62" x2="160" y2="100"/><line x1="175" y1="62" x2="175" y2="100"/><line x1="285" y1="62" x2="100" y2="100"/><line x1="130" y1="114" x2="110" y2="114"/><line x1="175" y1="128" x2="175" y2="166"/></g>
<text class="dg-txt" x="380" y="20">OLAP: star</text>
<rect class="dg-acc" x="450" y="100" width="110" height="34" rx="4"/><text class="dg-txt" x="505" y="122" text-anchor="middle">fact_posting</text>
<rect class="dg-box" x="380" y="34" width="150" height="40" rx="4"/><text class="dg-txt" x="455" y="52" text-anchor="middle">dim_account</text><text class="dg-mut" x="455" y="68" text-anchor="middle">product, branch, holder</text>
<rect class="dg-box" x="480" y="170" width="120" height="30" rx="4"/><text class="dg-txt" x="540" y="190" text-anchor="middle">dim_date</text>
<g class="dg-line"><line x1="480" y1="100" x2="460" y2="74"/><line x1="520" y1="134" x2="535" y2="170"/></g>
</svg>''',
        },
        {
            'id': 'anomaly',
            'title': 'An update anomaly',
            'caption': 'In the lab\'s denormalised table, Asha\'s postcode is stored on 4 rows. Updating one row '
                       'leaves her with two postcodes. In the normalised model it is one row in customer.',
            'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="an-t an-d" class="dg">
<title id="an-t">Update anomaly in a denormalised table</title>
<desc id="an-d">Four posting rows for customer Asha each carry her postcode. After an update to posting 1 only, posting 1 shows LS2 9ZZ and postings 2, 3 and 5 still show LS1 4AB.</desc>
<g class="dg-mut"><text x="20" y="22">posting</text><text x="110" y="22">customer</text><text x="230" y="22">postcode</text></g>
<rect class="dg-warn" x="14" y="32" width="320" height="26" rx="3"/>
<g class="dg-txt"><text x="20" y="50">1</text><text x="110" y="50">Asha Rao</text><text x="230" y="50">LS2 9ZZ (updated)</text>
<text x="20" y="80">2</text><text x="110" y="80">Asha Rao</text><text x="230" y="80">LS1 4AB</text>
<text x="20" y="108">3</text><text x="110" y="108">Asha Rao</text><text x="230" y="108">LS1 4AB</text>
<text x="20" y="136">5</text><text x="110" y="136">Asha Rao</text><text x="230" y="136">LS1 4AB</text></g>
<rect class="dg-acc" x="380" y="60" width="240" height="56" rx="6"/>
<text class="dg-txt" x="500" y="84" text-anchor="middle">normalised: customer row 1</text>
<text class="dg-txt" x="500" y="104" text-anchor="middle">one postcode, one update</text>
<text class="dg-mut" x="20" y="162">Which postcode is right? The table cannot say.</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Review a logical model, generate and enforce a physical schema from it, see an anomaly that '
                'normalisation prevents, and reshape the data as a star schema without changing any answer.',
        'setup': '<p>Python 3.9 or later; nothing to install. SQLite enforces foreign keys only after '
                 '<code>PRAGMA foreign_keys = ON</code>, which the lab sets: a reminder that a declared constraint is '
                 'not always an enforced one. The bank is invented.</p>',
        'steps': [
            '<strong>Read the logical model</strong> at the top of <code>model_lab.py</code>: five entities and five '
            'relationships, including a many-to-many (customer holds account) and an optional recursive one '
            '(customer referred customer).',
            '<strong>Run it.</strong> <code>python model_lab.py</code>. The review flags the many-to-many; after it is '
            'resolved into <code>CustomerAccount</code>, there are no findings.',
            '<strong>Read the generated DDL.</strong> Mandatory relationships become NOT NULL foreign keys; the '
            'optional recursive one is nullable; the associative table has a composite key.',
            '<strong>See enforcement.</strong> An orphan posting, a duplicate holder and an account with no product '
            'are rejected.',
            '<strong>See the anomaly.</strong> One update to the wide table gives Asha two postcodes.',
            '<strong>Compare OLTP and OLAP.</strong> The star schema gives the same net flow by region and month.',
            '<strong>Run the tests.</strong> <code>python -m unittest test_model.py</code>.',
        ],
        'code': [
            {'title': 'model_lab.py: logical model, review, DDL, enforcement, anomaly and star', 'lang': 'python',
             'status': 'tested', 'file': 'model_levels/model_lab.py', 'output': 'model_levels/model_lab'},
            {'title': 'test_model.py', 'lang': 'python', 'status': 'tested', 'file': 'model_levels/test_model.py'},
        ],
        'verify': '''<ul>
<li>One finding before resolution, none after.</li>
<li><code>customer_account</code> has <code>PRIMARY KEY (customer_id, account_id)</code>;
<code>referred_by_customer_id</code> is nullable.</li>
<li>Three rejected inserts: foreign key, unique and NOT NULL.</li>
<li>Two postcodes for Asha in the wide table after one update.</li>
<li>Normalised and star queries both return North 1400 and -150, South 800 and -200.</li>
</ul>''',
        'extend': '''<ul>
<li>Add an <code>Address</code> entity so a customer can have several addresses with types and validity dates.
Update the model, regenerate the DDL and adjust the loader.</li>
<li>Add a check to <code>check_model</code> that every entity takes part in at least one relationship.</li>
<li>Add a rule "every account has exactly one primary holder" and enforce it with a partial unique index
(<code>CREATE UNIQUE INDEX ... ON customer_account(account_id) WHERE role = 'primary'</code>).</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-customer-count',
            'title': 'Three customer counts in one board pack',
            'industry': 'Retail banking',
            'kind': 'Modelling failure',
            'context': 'A bank\'s board pack shows customer numbers from three teams; they differ substantially.',
            'architecture': 'Retail reporting counts distinct account holders; marketing counts distinct email '
                            'addresses; finance counts customers with a positive balance.',
            'volume': 'Illustrative: a few million accounts, many joint.',
            'problem': 'No one can say which number is right.',
            'symptoms': '<ul><li>Each team\'s SQL is correct for its own definition.</li><li>No conceptual model '
                        'or glossary defines "customer".</li></ul>',
            'impact': 'Board questions the reliability of all reporting.',
            'investigation': '<ol><li>Collect each definition.</li><li>Map them to a conceptual model: party, '
                             'account holder, contact, active customer.</li></ol>',
            'root_cause': 'Several concepts shared one word; the model never separated them.',
            'mitigation': 'Label each figure with its definition in the next board pack.',
            'solution': 'Agree a conceptual model with distinct terms (party, customer, active customer, '
                        'household) and owners; implement them in the logical model and as governed metrics.',
            'steps': '<ol><li>Workshops with business owners.</li><li>Glossary entries with owners.</li><li>Logical '
                     'model update.</li><li>Certified metrics in the semantic layer.</li></ol>',
            'code': {'lang': 'yaml', 'status': 'illustrative', 'title': 'Glossary entries (original template)',
                     'src': '''- term: Customer
  definition: A party holding at least one open product as primary or joint holder.
  owner: Chief Customer Officer
- term: Active customer
  definition: A customer with at least one customer-initiated transaction in the last 90 days.
  owner: Head of Retail Analytics
- term: Contact
  definition: A party we may contact, whether or not they hold a product.
  owner: Head of Marketing'''},
            'alternatives': '<ul><li>Pick one team\'s definition: fast, but hides real distinctions.</li></ul>',
            'tradeoffs': 'More terms add precision but need education and governance.',
            'validation': 'Each board figure maps to one glossary term and one certified metric.',
            'monitoring': 'New reports must reference glossary terms.',
            'interview': '"Three teams used \'customer\' for three concepts. We agreed a conceptual model with '
                         'distinct terms and owners, then implemented each as a governed metric."',
        },
        {
            'id': 'sc-unenforced-fk',
            'title': 'Orphan transactions in a warehouse with declared keys',
            'industry': 'E-commerce',
            'kind': 'Data quality incident',
            'context': 'An online retailer\'s warehouse declares foreign keys between orders and customers.',
            'architecture': 'Cloud warehouse where foreign keys are informational (not enforced); nightly loads.',
            'volume': 'Illustrative: millions of orders a month.',
            'problem': 'Revenue by customer segment is lower than total revenue.',
            'symptoms': '<ul><li>Orders whose customer_id has no customer row.</li><li>Inner joins to the customer '
                        'dimension drop them silently.</li></ul>',
            'impact': 'Segment reports under-state revenue.',
            'investigation': '<ol><li>Anti-join orders to customers: orphans found from a late-arriving customer '
                             'feed.</li><li>Confirm the warehouse does not enforce the declared key.</li></ol>',
            'root_cause': 'Constraints were declared but not enforced, and nothing tested them.',
            'mitigation': 'Map orphans to an "unknown customer" member so revenue is not lost.',
            'solution': 'Test referential integrity in the pipeline after every load; use placeholder dimension '
                        'rows for late-arriving keys and update them when the customer arrives.',
            'steps': '<ol><li>Add relationship tests.</li><li>Add placeholder logic.</li><li>Reconcile totals.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Referential integrity test',
                     'src': '''-- must return 0
SELECT COUNT(*) AS orphan_orders
FROM fact_order f
WHERE NOT EXISTS (SELECT 1 FROM dim_customer d WHERE d.customer_key = f.customer_key);'''},
            'alternatives': '<ul><li>Enforce in a staging database before loading.</li></ul>',
            'tradeoffs': 'Tests add run time; placeholders need later correction.',
            'validation': 'Segment totals equal total revenue.',
            'monitoring': 'Orphan counts per load, alert on any.',
            'interview': '"The warehouse\'s keys were informational, so orphans loaded and inner joins dropped '
                         'them. I added integrity tests per load and placeholder members for late keys."',
        },
        {
            'id': 'sc-reporting-on-oltp',
            'title': 'Reports that slow down the core system',
            'industry': 'Insurance',
            'kind': 'Architecture decision',
            'context': 'An insurer runs management reports directly on its policy administration database.',
            'architecture': 'Normalised OLTP schema with dozens of tables per policy.',
            'volume': 'Illustrative: millions of policies; reports join many tables and scan years.',
            'problem': 'Month-end reports slow down policy servicing for call-centre staff.',
            'symptoms': '<ul><li>Long-running analytical queries holding resources.</li><li>Report SQL with many '
                        'joins, hard to maintain.</li></ul>',
            'impact': 'Customer calls take longer; report logic is duplicated and inconsistent.',
            'investigation': '<ol><li>Identify heavy queries and their tables.</li><li>Group reports by business '
                             'process.</li></ol>',
            'root_cause': 'OLAP workload on an OLTP design and platform.',
            'mitigation': 'Run reports on a read replica.',
            'solution': 'Build an analytical model (facts for premiums, claims, policy snapshots; conformed '
                        'dimensions) loaded by CDC; move reports to it.',
            'steps': '<ol><li>Define facts and grains with the business.</li><li>Build dimensions.</li><li>Migrate '
                     'reports in waves with reconciliation.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Target fact grain statement',
                     'src': '''-- fact_premium: one row per policy, per coverage, per billing period
-- measures: written_premium, earned_premium, tax
-- dimensions: policy, coverage, product, channel, date (billing period start)'''},
            'alternatives': '<ul><li>Replica only: protects OLTP but keeps complex SQL.</li></ul>',
            'tradeoffs': 'An analytical model costs build effort but simplifies every report.',
            'validation': 'Reports reconcile with the OLTP figures for three month-ends.',
            'monitoring': 'OLTP load at month-end; report freshness.',
            'interview': '"Analytical workloads were running on an OLTP design. We built a dimensional model fed '
                         'by CDC and moved reports in reconciled waves."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['levels'], 'format': 'Conceptual',
         'q': 'What does each of the conceptual, logical and physical models decide, and who reviews it?',
         'hint': 'Business, structure, platform.',
         'solution': 'Conceptual: business concepts and relationships, reviewed by business owners. Logical: '
                     'entities, attributes, identifiers, cardinality and optionality, normalised and '
                     'platform-independent, reviewed by data architects. Physical: tables, types, keys, constraints '
                     'and storage for a platform, reviewed by engineers.',
         'why': 'Separating decisions keeps each discussion with the right people.',
         'alternatives': 'Some teams merge logical and physical for a single platform.',
         'mistakes': 'Starting with physical tables and skipping definitions.',
         'interview': 'Conceptual agrees meaning, logical fixes structure, physical fits a platform.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['many-to-many'], 'format': 'Multiple choice',
         'q': 'How is a many-to-many relationship implemented in a relational schema?',
         'options': ['A comma-separated column', 'An associative table with two foreign keys',
                     'Duplicating rows in both tables', 'It cannot be'], 'answer': 1,
         'hint': 'Resolve it.', 'solution': 'An associative table whose key combines both foreign keys.',
         'why': 'Each pairing becomes a row that can carry its own attributes.',
         'alternatives': 'Arrays in some databases, at the cost of constraints and joins.',
         'mistakes': 'Lists in a column, which break 1NF.',
         'interview': 'Many-to-many becomes an associative table.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['oltp', 'olap'], 'format': 'Conceptual',
         'q': 'Give three differences between OLTP and OLAP workloads.',
         'hint': 'Size of operations, read or write, consistency.',
         'solution': 'OLTP: many small operations touching few rows, heavy writes, strict consistency, normalised, '
                     'row storage. OLAP: fewer large queries reading many rows, mostly reads and bulk loads, '
                     'denormalised, columnar storage, aggregation.',
         'why': 'The workload drives the physical design.',
         'alternatives': 'HTAP systems try to serve both.',
         'mistakes': 'Running heavy analytics on the OLTP database.',
         'interview': 'OLTP runs the business with small writes; OLAP analyses it with large reads.',
         'related': ['#scenarios']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['normalisation'], 'format': 'Conceptual',
         'q': 'What is an update anomaly? Use the lab as an example.',
         'hint': 'Several copies of one fact.',
         'solution': 'When a fact is stored in several rows, updating some but not all copies leaves contradictory '
                     'values. In the lab, Asha\'s postcode sat on 4 rows; updating one left two postcodes.',
         'why': 'Normalisation stores each fact once.',
         'alternatives': 'Insert and delete anomalies are the related problems.',
         'mistakes': 'Assuming applications will always update every copy.',
         'interview': 'Redundant copies drift; normalisation removes the copies.', 'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['normal-forms'], 'format': 'Scenario',
         'q': 'A table customer_account(customer_id, account_id, role, customer_name, branch_region) has key '
              '(customer_id, account_id). Which normal forms does it break, and how do you fix it?',
         'hint': 'Which attributes depend on part of the key, or on another non-key attribute?',
         'solution': 'customer_name depends only on customer_id (partial dependency, breaks 2NF); branch_region '
                     'depends on the account\'s branch, not on the key (transitive, breaks 3NF). Move customer_name '
                     'to customer and region to branch, keeping branch_id on account.',
         'why': 'Each attribute should depend on the key, the whole key and nothing but the key.',
         'alternatives': 'Keep the copies in an OLAP dimension deliberately.',
         'mistakes': 'Moving region to account, which is still transitive.',
         'interview': 'Partial dependency breaks 2NF, transitive breaks 3NF; move attributes to their determinant.',
         'related': ['#concepts']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['optionality'], 'format': 'Conceptual',
         'q': 'How do mandatory and optional relationships appear in a physical schema, and why does it matter '
              'for queries?',
         'hint': 'NOT NULL foreign keys.',
         'solution': 'Mandatory: NOT NULL foreign key. Optional: nullable foreign key. Queries joining an '
                     'optional relationship need outer joins, or they drop rows.',
         'why': 'Optionality decides inner versus outer joins.',
         'alternatives': 'A separate associative table for optional relationships.',
         'mistakes': 'Inner-joining optional relationships.',
         'interview': 'Mandatory is NOT NULL; optional is nullable and needs outer joins.',
         'related': ['advanced-sql-data-modelling/complex-joins-subqueries']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['constraints'], 'format': 'Debugging',
         'q': 'Your SQLite test inserted an orphan row even though a foreign key was declared. Why?',
         'hint': 'Declared versus enforced.',
         'solution': 'SQLite enforces foreign keys only when PRAGMA foreign_keys = ON is set on the connection. '
                     'Many warehouses do not enforce foreign keys at all. Declared constraints must be enforced or '
                     'tested.',
         'why': 'Declarations document intent; enforcement or tests guarantee it.',
         'alternatives': 'Pipeline tests for referential integrity.',
         'mistakes': 'Assuming a declared constraint is enforced.',
         'interview': 'I check whether constraints are enforced and test them if not.',
         'related': ['#scenarios']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['columnar'], 'format': 'Conceptual',
         'q': 'Why does columnar storage suit OLAP queries?',
         'hint': 'Which columns does an aggregate read?',
         'solution': 'Analytical queries read a few columns from many rows. Columnar storage reads only those '
                     'columns, and values of one column compress well together; per-column statistics allow '
                     'skipping blocks.',
         'why': 'I/O is proportional to columns read, not row width.',
         'alternatives': 'Row storage for point lookups and writes.',
         'mistakes': 'SELECT * on columnar tables.',
         'interview': 'Columnar reads only needed columns and compresses well.', 'related': ['#concepts']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['bcnf'], 'format': 'Conceptual',
         'q': 'When does a 3NF table fail BCNF? Give an example.',
         'hint': 'Overlapping candidate keys.',
         'solution': 'When a determinant is not a candidate key, which can only happen with overlapping candidate '
                     'keys. Example: (student, course, tutor), where each tutor teaches one course and a student '
                     'has one tutor per course. Keys: (student, course) and (student, tutor); tutor determines '
                     'course but is not a key. Split into (tutor, course) and (student, tutor).',
         'why': 'BCNF removes the remaining redundancy (course repeated per tutor\'s students).',
         'alternatives': 'Stay in 3NF if the split loses an important constraint.',
         'mistakes': 'Treating BCNF as always required.',
         'interview': 'BCNF differs from 3NF only with overlapping candidate keys.', 'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['denormalisation'], 'format': 'Technology selection',
         'q': 'When is denormalisation acceptable, and where does the anomaly risk go?',
         'hint': 'Who writes the data?',
         'solution': 'In analytical stores written by controlled pipelines and read far more than written. The '
                     'risk moves into the pipeline, which must rebuild redundant attributes consistently (for '
                     'example slowly changing dimensions) and test them.',
         'why': 'Controlled writers can maintain copies; users cannot.',
         'alternatives': 'Views or materialised views over normalised data.',
         'mistakes': 'Denormalising OLTP tables for convenience.',
         'interview': 'Denormalise where pipelines write and tests guard; never where users write.',
         'related': ['advanced-sql-data-modelling/slowly-changing-dimensions']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['identity'], 'format': 'Scenario',
         'q': 'Two source systems identify customers differently: one by national ID (often missing), one by '
              'email. How does this affect the logical model?',
         'hint': 'Identity and keys.',
         'solution': 'Model a party with a surrogate identifier, store each source identifier as an attribute or '
                     'in a cross-reference entity with its source and validity, and define matching rules. Do not '
                     'use either natural identifier as the primary key.',
         'why': 'Natural identifiers are incomplete, change, or are shared.',
         'alternatives': 'A master data hub providing the golden identifier.',
         'mistakes': 'Using email as the customer key.',
         'interview': 'Surrogate party key plus a source cross-reference and matching rules.',
         'related': ['advanced-sql-data-modelling/conformed-dimensions-keys',
                     'advanced-sql-data-modelling/mdm-reference-semantic-layers']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['olap-design'], 'format': 'Architecture design',
         'q': 'Outline how you would derive an analytical model from a normalised OLTP schema for policy servicing.',
         'hint': 'Processes become facts.',
         'solution': 'Identify business processes (policy issue, premium billing, claims); for each, declare the '
                     'grain and measures (facts); collect descriptive context into dimensions (policy, product, '
                     'customer, channel, date), conformed across facts; decide history handling; reconcile with OLTP.',
         'why': 'Processes and grain drive dimensional design.',
         'alternatives': 'An integration layer (3NF or Data Vault) before the marts.',
         'mistakes': 'Copying OLTP tables into the warehouse unchanged.',
         'interview': 'Process, grain, facts, conformed dimensions, history, reconciliation.',
         'related': ['advanced-sql-data-modelling/dimensional-modelling-grain']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['governance'], 'format': 'Architecture design',
         'q': 'How would you keep the logical model useful in an organisation with many delivery teams?',
         'hint': 'An artefact, not a drawing.',
         'solution': 'Version it in a repository; tie entities to glossary terms and owners; review changes in '
                     'architecture governance; generate or validate physical schemas and data contracts from it; '
                     'publish it in the catalogue; measure drift between model and implementation.',
         'why': 'A model nobody can check against goes stale.',
         'alternatives': 'Domain-owned models with a shared core (data mesh).',
         'mistakes': 'A one-off diagram in a slide deck.',
         'interview': 'The logical model is versioned, owned and checked against implementations.',
         'related': ['enterprise-architecture-togaf/togaf-adm-enterprise-data-architecture']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['definitions'], 'format': 'Open-ended',
         'q': 'The CFO asks why "number of customers" differs between reports. How do you answer, and what do you '
              'change?',
         'hint': 'Definitions are conceptual decisions.',
         'solution': 'Explain that the reports use different definitions, show each and its count; propose one '
                     'governed definition per term with an owner; implement them in the model and as certified '
                     'metrics; label reports with the term used.',
         'why': 'Different numbers are usually different questions.',
         'alternatives': 'Keep several definitions with distinct names.',
         'mistakes': 'Declaring one report correct without agreeing definitions.',
         'interview': 'Different counts mean different definitions; I make them explicit and governed.',
         'related': ['#scenarios']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['htap'], 'format': 'Technology selection',
         'q': 'A team proposes one database for both transactions and analytics (HTAP) to avoid building a '
              'warehouse. What do you evaluate?',
         'hint': 'Workload isolation, model and history.',
         'solution': 'Workload isolation under peak (analytics must not degrade transactions); whether analytical '
                     'models (history, conformed dimensions, integration of other sources) are still needed; '
                     'governance and access; cost; and operational maturity. HTAP can remove copying, but does not '
                     'remove the need for an analytical model.',
         'why': 'Storage is only one reason for a warehouse.',
         'alternatives': 'Replica plus CDC into a lakehouse.',
         'mistakes': 'Assuming one engine removes modelling work.',
         'interview': 'HTAP removes copies, not models; I test isolation and integration needs.',
         'related': ['#concepts']},
    ],
    'mistakes': [
        {'title': 'Skipping the conceptual model', 'why': 'Definitions are argued in code instead of agreed.',
         'detect': 'Different counts for the same term.', 'instead': 'Agree concepts and owners first.',
         'caveat': 'For a small, well-understood domain, a light conceptual model is enough.'},
        {'title': 'Using natural identifiers as keys', 'why': 'They change, are missing or are reused.',
         'detect': 'Keys that are emails, phone numbers or source-specific codes.',
         'instead': 'Surrogate keys plus source cross-references.',
         'caveat': 'Stable, governed codes (ISO country codes) can be natural keys.'},
        {'title': 'Declared but unenforced constraints', 'why': 'Orphans and duplicates load silently.',
         'detect': 'Integrity tests find violations.', 'instead': 'Enforce or test after every load.',
         'caveat': 'Warehouses may still use declared keys for optimisation; keep them accurate.'},
        {'title': 'Reporting on OLTP schemas', 'why': 'Slow reports and contention with transactions.',
         'detect': 'Heavy analytical queries on the operational database.',
         'instead': 'An analytical model fed by CDC.', 'caveat': 'Small operational reports can stay on OLTP.'},
    ],
    'decision': {
        'intro': 'Which model shape fits which need.',
        'rows': [
            ('Agree meaning with the business', 'Conceptual model and glossary', 'Definitions first.'),
            ('Design a transactional system', 'Normalised logical model, 3NF physical', 'Integrity and writes.'),
            ('Integrate many sources with audit', 'Integration layer (3NF or Data Vault)', 'Flexible and traceable.'),
            ('Serve analysis and BI', 'Dimensional model (stars)', 'Simple queries, consistent metrics.'),
            ('One-off data science extract', 'Wide denormalised table', 'Convenience for a single use.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Which model level includes data types and indexes?',
             'options': ['Conceptual', 'Logical', 'Physical', 'All'], 'answer': 2,
             'explain': 'Platform-specific details are physical.', 'topic': 'Levels'},
            {'q': 'A non-key attribute depending on another non-key attribute breaks:',
             'options': ['1NF', '2NF', '3NF', 'None'], 'answer': 2, 'explain': 'A transitive dependency.',
             'topic': 'Normalisation'},
            {'q': 'In the lab, which insert fails because of NOT NULL?',
             'options': ['Orphan posting', 'Duplicate holder', 'Account without a product', 'None'], 'answer': 2,
             'explain': 'product_code is mandatory.', 'topic': 'Lab'},
            {'q': 'In SQLite, foreign keys are enforced when:',
             'options': ['Always', 'PRAGMA foreign_keys = ON is set', 'Tables are STRICT', 'Never'], 'answer': 1,
             'explain': 'Enforcement is off by default per connection.', 'topic': 'Constraints'},
            {'q': 'Which storage layout suits aggregations over many rows?',
             'options': ['Row-oriented', 'Columnar', 'Key-value', 'Graph'], 'answer': 1,
             'explain': 'Reads only needed columns.', 'topic': 'OLAP'},
            {'q': 'An optional relationship in a query usually needs:',
             'options': ['An inner join', 'An outer join', 'A cross join', 'No join'], 'answer': 1,
             'explain': 'To keep rows without a match.', 'topic': 'Optionality'},
        ],
        'assignment': '<p>Choose a domain you know (or a small insurer: policies, coverages, claims, parties). '
                      'Produce a conceptual model with five glossary terms and owners; a logical model as data in '
                      'the lab\'s format, with cardinality and optionality; generate and run its DDL; and sketch '
                      'one star schema for a named business process with its grain.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: conceptual and glossary 3, logical model 3, DDL runs '
                   'and enforces 2, star and grain 2. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Conceptual = meaning, logical = structure, physical = platform.', 'Cardinality and optionality '
                  'are business rules.', 'Many-to-many becomes an associative table.', '3NF: the key, the whole key, '
                  'nothing but the key.', 'OLTP normalised, OLAP dimensional.', 'Declared is not enforced.'],
        'terms': [('Cardinality', 'How many instances can relate (one, many).'),
                  ('Optionality', 'Whether a relationship is mandatory.'),
                  ('Associative entity', 'Resolves a many-to-many; may carry attributes.'),
                  ('Normal form', 'A rule removing a kind of redundancy (1NF to 5NF, BCNF).'),
                  ('OLTP / OLAP', 'Transactional versus analytical workloads.')],
        'configs': [('PRIMARY KEY', 'Identifier', 'Every table'), ('FOREIGN KEY ... NOT NULL', 'Mandatory '
                    'relationship', 'Child tables'), ('PRAGMA foreign_keys = ON', 'SQLite enforcement', 'Per '
                    'connection'), ('Partial unique index', 'Conditional uniqueness', 'One primary holder')],
        'practices': ['Define terms with owners.', 'Version the logical model.', 'Generate or check DDL from it.',
                      'Test constraints the platform does not enforce.'],
        'talking': ['Most wrong numbers start as unclear definitions.', 'Normalise to write, dimensionalise to '
                    'read.', 'The logical model explains why both physical models are right.'],
    },
    'references': [
        {'title': 'DAMA International: DAMA-DMBOK (Data Modelling and Design)',
         'url': 'https://www.dama.org/cpages/body-of-knowledge', 'version': '2nd Edition',
         'note': 'Modelling levels and practices.'},
        {'title': 'PostgreSQL documentation: Constraints', 'url': 'https://www.postgresql.org/docs/current/ddl-constraints.html',
         'version': 'PostgreSQL 17', 'note': 'Primary, foreign, unique and check constraints.'},
        {'title': 'SQLite documentation: Foreign Key Support', 'url': 'https://www.sqlite.org/foreignkeys.html',
         'version': 'SQLite 3.40', 'note': 'Enabling enforcement with PRAGMA foreign_keys.'},
        {'title': 'Kimball Group: Dimensional Modeling Techniques',
         'url': 'https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/',
         'version': 'Current', 'note': 'Context for the OLAP shape introduced here.'},
    ],
}
