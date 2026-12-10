"""Chapter: Data Vault 2.0: hubs, links, satellites and business vault (Module 1, Advanced SQL and Enterprise
Data Modelling).

Written from the public descriptions of Data Vault 2.0 and general practice; explanations, SQL, examples and
diagrams are original. Lab code: tools/course_code/data_vault, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'data-vault-2',
    'title': 'Data Vault 2.0: Hubs, Links, Satellites and Business Vault',
    'description': 'Model an auditable, insert-only integration layer: hubs, links, satellites, hash keys, '
                   'hashdiffs, PIT tables and a business vault.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Standard SQL. Lab tested with Python 3.10 and its bundled SQLite 3.40 (window functions need '
                'SQLite 3.25 or later).',
    'lab_minutes': 70,
    'prerequisites': [
        'Dimensional modelling, conformed keys and slowly changing dimensions (previous chapters).',
        'Window functions and correlated subqueries.',
    ],
    'objectives': [
        'Explain what hubs, links and satellites hold and why the model separates them.',
        'Compute hash keys and hashdiffs correctly: normalisation, delimiters, NULL handling.',
        'Write insert-only loads that are idempotent and can run in any order.',
        'Build a point-in-time (PIT) table with ghost records, a business vault rule and an information mart.',
        'Decide when Data Vault is worth its complexity and when a dimensional model alone is enough.',
    ],
    'why': '<p>Large organisations integrate dozens of source systems that change often: new sources are added, '
           'old ones are replaced, attributes appear and disappear. A dimensional model is built for querying, and '
           'reshaping it every time a source changes is expensive. Data Vault is a modelling approach for the '
           'integration layer underneath: it records everything every source said, when it said it, in a structure '
           'that grows by adding tables rather than altering them.</p>'
           '<p>It is common in banking, insurance and the public sector, where auditability ("show me exactly what '
           'the core system said on 2 March") matters. It is also often adopted without need. This chapter builds a '
           'small vault end to end so you can judge both its strengths and its cost.</p>',
    'roles': ['Data Architect', 'Senior Data Engineer', 'Data Modeller', 'Analytics Engineer'],
    'outcomes': [
        'A raw vault with two hubs, a link and three satellites loaded from two sources over three days.',
        'Proof that every load is idempotent and order-independent.',
        'A PIT table, a business vault tier rule and a daily customer mart built with equi-joins.',
    ],
    'concepts': {
        'simple': '''
<p>Data Vault splits data into three kinds of table:</p>
<ul>
<li><strong>Hub:</strong> the list of business keys for one core business concept (customer numbers, account
numbers), each recorded once, with when it was first seen and from which source.</li>
<li><strong>Link:</strong> a relationship between hubs (this customer holds this account), recorded once.</li>
<li><strong>Satellite:</strong> the descriptive attributes of a hub or link (name, segment, city; account status),
with a new row each time they change. Satellites carry the history.</li>
</ul>
<p>Rows are only ever inserted. Nothing is updated or deleted in the raw vault, so it is a complete, auditable
record of what each source delivered.</p>
<p>Business-facing tables (stars, wide tables) are built on top, in <strong>information marts</strong>. Business
rules that derive new values live in a <strong>business vault</strong> between the two.</p>''',
        'intermediate': '''
<p><strong>Hash keys.</strong> Data Vault 2.0 uses a hash of the normalised business key as the hub's primary key
(the lab uses MD5 of the trimmed, upper-cased key). A link's key is the hash of its hubs' business keys joined with
a delimiter. Because a key can be computed from the source row alone, hubs, links and satellites can be loaded in
parallel, with no lookups between them.</p>
<p><strong>Normalise before hashing.</strong> In the lab the CRM sends <code>' c001 '</code>; trimming and
upper-casing make it hash to the same value as the core system's <code>C001</code>, so the hub has one row. Use a
delimiter between parts: without one, keys <code>('AB','C')</code> and <code>('A','BC')</code> hash identically
(the lab prints <code>True</code> for that collision).</p>
<p><strong>Hashdiff.</strong> A satellite row stores a hash of its descriptive columns. The load compares the staged
hashdiff with the latest earlier row for the key and inserts only when they differ. Ben's unchanged record arrives
three times and is stored once.</p>
<p><strong>Standard columns.</strong> Every table carries <code>load_dts</code> (when the vault received it) and
<code>record_source</code>. Load date is system time: when the data arrived, not when the business event happened.
</p>''',
        'advanced': '''
<p><strong>Idempotent, order-independent loads.</strong> Each statement inserts only what is missing: hubs and links
by key, satellites by (key, load date) and changed hashdiff. The lab re-runs older batches after newer ones and
loads satellites before hubs; the vault is identical every time. Referential checks (no orphan satellite rows or
link ends) run after loading instead of as foreign keys, which would force an order.</p>
<p><strong>Replay of an older batch.</strong> A first version of the lab compared staged rows with the latest row
overall. Replaying the 2 March batch after 3 March then tried to insert Asha's Leeds row again and failed on the
primary key. Comparing with the latest row <em>earlier than</em> the staged load date, and skipping existing
(key, load date) pairs, fixes it. Every Data Vault loader needs this rule.</p>
<p><strong>PIT tables.</strong> Querying "the state on date D" across several satellites needs a "latest row on or
before D" subquery per satellite, which is slow and hard to write. A point-in-time table stores, per hub key and
snapshot date, the load date of the matching row in each satellite. Marts then use plain equi-joins. When a
satellite has no row yet (Chen has no CRM email), the PIT points at a <strong>ghost record</strong> so inner joins
do not drop the customer.</p>
<p><strong>Bridge tables</strong> do the same for paths across several links. <strong>Effectivity
satellites</strong> on links record when a relationship started and ended (an account moving between customers),
because a link row, once inserted, is never removed.</p>
<p><strong>Hash choice.</strong> MD5 and SHA-1 are common because they are fast and available in every engine;
SHA-256 has a lower collision probability at a larger key size. These are not used for security here, only for
identity. Whatever you choose, use it everywhere, document the normalisation, and monitor for collisions (two
business keys with one hash).</p>''',
        'architect': '''
<p><strong>Where Data Vault fits.</strong> It is an integration and history layer, not a reporting layer. Users
should query information marts (often dimensional) built from it. A typical stack: landing, staging with hashes,
raw vault, business vault, marts.</p>
<p><strong>When it pays off:</strong> many sources for the same concepts; sources that change or are replaced;
strict audit requirements; several teams loading in parallel. <strong>When it does not:</strong> one or two stable
sources, a small team, or a lakehouse where a bronze layer with full history already gives auditability. In those
cases a well-designed dimensional model with Type 2 history is simpler.</p>
<p><strong>Costs to plan for:</strong> many more tables (three in the lab become six vault tables plus PIT,
business vault and mart), more joins, PIT and bridge maintenance, and a modelling skill set the team must hold.
Automation is normal: templates or tools generate the load SQL from metadata. Open-source dbt packages such as
AutomateDV do this for dbt projects.</p>
<p><strong>Raw versus business vault.</strong> Keep the raw vault free of business rules, so it can always be
re-derived from sources and audited. Put derived logic (the lab's Premier tier) in the business vault, where it is
versioned and recomputable. Then a rule change does not require reloading the raw vault.</p>
<p><strong>Privacy.</strong> Insert-only history conflicts with erasure requests. Split personal attributes into
their own satellites so they can be deleted or nulled under a documented, audited procedure, without touching the
rest.</p>''',
    },
    'diagrams': [
        {
            'id': 'hub-link-sat',
            'title': 'The lab\'s raw vault',
            'caption': 'Two hubs, one link and three satellites. Satellites hang off hubs and carry history; the '
                       'CRM satellite comes from a second source.',
            'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="hl-t hl-d" class="dg">
<title id="hl-t">Hubs, link and satellites in the lab</title>
<desc id="hl-d">Hub customer and hub account are joined by link customer account. Sat customer core and sat customer CRM attach to hub customer. Sat account core attaches to hub account.</desc>
<g class="dg-line"><line x1="170" y1="115" x2="250" y2="115"/><line x1="390" y1="115" x2="470" y2="115"/><line x1="100" y1="95" x2="100" y2="60"/><line x1="100" y1="135" x2="100" y2="170"/><line x1="540" y1="95" x2="540" y2="60"/></g>
<rect class="dg-acc" x="30" y="95" width="140" height="40" rx="4"/><text class="dg-txt" x="100" y="120" text-anchor="middle">hub_customer</text>
<rect class="dg-warn" x="250" y="95" width="140" height="40" rx="4"/><text class="dg-txt" x="320" y="112" text-anchor="middle">link_customer_</text><text class="dg-txt" x="320" y="128" text-anchor="middle">account</text>
<rect class="dg-acc" x="470" y="95" width="140" height="40" rx="4"/><text class="dg-txt" x="540" y="120" text-anchor="middle">hub_account</text>
<rect class="dg-box" x="20" y="20" width="160" height="40" rx="4"/><text class="dg-txt" x="100" y="38" text-anchor="middle">sat_customer_core</text><text class="dg-mut" x="100" y="53" text-anchor="middle">name, segment, city</text>
<rect class="dg-box" x="20" y="170" width="160" height="40" rx="4"/><text class="dg-txt" x="100" y="188" text-anchor="middle">sat_customer_crm</text><text class="dg-mut" x="100" y="203" text-anchor="middle">email (CRM source)</text>
<rect class="dg-box" x="460" y="20" width="160" height="40" rx="4"/><text class="dg-txt" x="540" y="38" text-anchor="middle">sat_account_core</text><text class="dg-mut" x="540" y="53" text-anchor="middle">status</text>
<text class="dg-mut" x="250" y="180">Hubs: keys. Links: relationships.</text><text class="dg-mut" x="250" y="198">Satellites: attributes and history.</text>
</svg>''',
        },
        {
            'id': 'parallel-load',
            'title': 'Hashes computed once in staging; targets load independently',
            'caption': 'Because every key is a hash of business keys, no load waits for another table\'s '
                       'surrogate key. The lab loads them in shuffled orders and gets the same vault.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="pl-t pl-d" class="dg">
<title id="pl-t">Parallel insert-only loading</title>
<desc id="pl-d">Sources core and CRM feed staging, which adds hash keys and hashdiffs. Staging feeds hubs, links and satellites in parallel. Checks for orphans and duplicates run after loading.</desc>
<rect class="dg-box" x="20" y="40" width="100" height="36" rx="4"/><text class="dg-txt" x="70" y="63" text-anchor="middle">core</text>
<rect class="dg-box" x="20" y="120" width="100" height="36" rx="4"/><text class="dg-txt" x="70" y="143" text-anchor="middle">CRM</text>
<rect class="dg-acc" x="170" y="70" width="140" height="56" rx="4"/><text class="dg-txt" x="240" y="94" text-anchor="middle">staging</text><text class="dg-mut" x="240" y="112" text-anchor="middle">hash keys, hashdiffs</text>
<rect class="dg-box" x="370" y="20" width="120" height="34" rx="4"/><text class="dg-txt" x="430" y="42" text-anchor="middle">hubs</text>
<rect class="dg-box" x="370" y="80" width="120" height="34" rx="4"/><text class="dg-txt" x="430" y="102" text-anchor="middle">links</text>
<rect class="dg-box" x="370" y="140" width="120" height="34" rx="4"/><text class="dg-txt" x="430" y="162" text-anchor="middle">satellites</text>
<rect class="dg-warn" x="530" y="70" width="95" height="56" rx="4"/><text class="dg-txt" x="577" y="94" text-anchor="middle">checks</text><text class="dg-mut" x="577" y="112" text-anchor="middle">orphans = 0</text>
<g class="dg-line"><line x1="120" y1="58" x2="170" y2="90"/><line x1="120" y1="138" x2="170" y2="108"/><line x1="310" y1="98" x2="370" y2="37"/><line x1="310" y1="98" x2="370" y2="97"/><line x1="310" y1="98" x2="370" y2="157"/><line x1="490" y1="37" x2="530" y2="90"/><line x1="490" y1="97" x2="530" y2="98"/><line x1="490" y1="157" x2="530" y2="108"/></g>
</svg>''',
        },
        {
            'id': 'pit-mart',
            'title': 'From satellites to a mart through a PIT table',
            'caption': 'The PIT records which satellite row was current for each customer on each snapshot date. '
                       'Chen has no CRM row, so the PIT points at the ghost record.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="pm-t pm-d" class="dg">
<title id="pm-t">Point-in-time table feeding a mart</title>
<desc id="pm-d">PIT row for C001 on 2 March points to the core satellite row loaded 2 March and the CRM row loaded 2 March. PIT row for C003 on 3 March points to the core row loaded 2 March and the ghost CRM row dated 1900-01-01. The mart joins on these keys with equi-joins.</desc>
<rect class="dg-acc" x="20" y="20" width="300" height="70" rx="4"/>
<g class="dg-txt"><text x="30" y="40">pit_customer</text></g>
<g class="dg-mut"><text x="30" y="60">C001, 03-02: core 03-02, crm 03-02</text><text x="30" y="78">C003, 03-03: core 03-02, crm ghost</text></g>
<rect class="dg-box" x="360" y="20" width="260" height="70" rx="4"/>
<g class="dg-txt"><text x="370" y="40">dim_customer_daily</text></g>
<g class="dg-mut"><text x="370" y="60">C001 03-02 Affluent Leeds Premier</text><text x="370" y="78">C003 03-03 Mass Hull (unknown)</text></g>
<line class="dg-line" x1="320" y1="55" x2="360" y2="55"/>
<rect class="dg-warn" x="20" y="120" width="300" height="50" rx="4"/><text class="dg-txt" x="30" y="140">bv_sat_customer_tier</text><text class="dg-mut" x="30" y="160">Premier = Affluent and 2+ open accounts</text>
<line class="dg-line" x1="320" y1="145" x2="400" y2="90"/>
<text class="dg-mut" x="360" y="150">All joins are equality joins on</text><text class="dg-mut" x="360" y="168">(key, load_dts) from the PIT.</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Build a raw vault from two sources over three load dates, prove the loads are idempotent and '
                'order-independent, then build a PIT table, a business vault rule and a daily customer mart.',
        'setup': '<p>Python 3.9 or later; nothing to install. All SQL is in <code>dv_lab.py</code> as plain '
                 'statements. Customers, accounts and email addresses are invented.</p>',
        'steps': [
            '<strong>Read BATCHES.</strong> 1 March: two customers, two accounts. 2 March: Asha becomes Affluent '
            'and opens A101, Ben closes A200, Chen arrives, the CRM sends emails (one key as <code>\' c001 \'</code>). '
            '3 March: Asha moves to London and changes email.',
            '<strong>Read the hashing functions</strong>: normalise, join with a delimiter, MD5.',
            '<strong>Read LOADS.</strong> Each statement inserts only what is missing. Note the two satellite '
            'conditions: no row for (key, load date), and a hashdiff different from the latest earlier row.',
            '<strong>Run it.</strong> <code>python dv_lab.py</code>. Read the row counts after each load: Ben\'s '
            'unchanged record does not add satellite rows.',
            '<strong>Idempotency and order.</strong> Older batches are replayed and the loads run in reverse order; '
            'both print <code>True</code>.',
            '<strong>Checks and mart.</strong> Read the four checks and the daily mart: Asha\'s tier becomes Premier '
            'on 2 March; Chen\'s email is the ghost value.',
            '<strong>Run the tests.</strong> <code>python -m unittest test_dv.py</code>.',
        ],
        'code': [
            {'title': 'dv_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'data_vault/dv_lab.py',
             'output': 'data_vault/dv_lab'},
            {'title': 'test_dv.py', 'lang': 'python', 'status': 'tested', 'file': 'data_vault/test_dv.py'},
        ],
        'verify': '''<ul>
<li>The three spellings of C001 give one hash; the undelimited collision prints True, the delimited one False.</li>
<li>Final counts: hub_customer 3, hub_account 4, link 4, sat_customer_core 5, sat_customer_crm 3,
sat_account_core 5.</li>
<li>Replay and reversed order both print True; all four checks are 0.</li>
<li>Mart: 8 rows; C001 Premier on 2 and 3 March; C002 has 0 open accounts from 2 March.</li>
</ul>''',
        'extend': '''<ul>
<li>Add an effectivity satellite on the link and move A101 from C001 to C002 on 4 March. How many link rows exist
afterwards, and how does the business vault count open accounts?</li>
<li>Change the hash to SHA-256 and confirm every test still passes.</li>
<li>Send Ben's city as NULL in a new batch. Does the hashdiff change? Should a NULL and an empty string be
treated the same?</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-core-replacement',
            'title': 'Replacing a core banking system without rebuilding the warehouse',
            'industry': 'Banking',
            'kind': 'Migration',
            'context': 'A bank is replacing its core banking platform over eighteen months; both run in parallel '
                       'during migration.',
            'architecture': 'Raw vault with customer and account hubs, satellites per source system, dimensional '
                            'marts on top.',
            'volume': 'Illustrative: millions of customers and accounts, two sources for the same keys.',
            'problem': 'Reports must stay continuous while accounts move from the old platform to the new one.',
            'symptoms': '<ul><li>Account numbers are kept, but attribute names and codes differ between platforms.'
                        '</li></ul>',
            'impact': 'Without a plan, every mart would need rework at cut-over.',
            'investigation': '<ol><li>Confirm business keys are shared.</li><li>Map attributes per source.</li></ol>',
            'root_cause': 'Two sources describe the same business keys differently during a long transition.',
            'mitigation': 'Add a new satellite per new-platform table; hubs and links are unchanged.',
            'solution': 'Load both platforms into their own satellites on the same hubs; in the business vault, '
                        'a rule picks the authoritative source per account by migration date; marts read the '
                        'business vault.',
            'steps': '<ol><li>Add new-platform satellites.</li><li>Write the source-priority rule.</li><li>Switch '
                     'marts to the business vault view.</li><li>Retire old satellites from the rule after cut-over.'
                     '</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Source-priority rule in the business vault',
                     'src': '''CREATE VIEW bv_account_status AS
SELECT a.account_hk,
       CASE WHEN m.migrated_on IS NOT NULL THEN n.status ELSE o.status END AS status
FROM hub_account a
LEFT JOIN migration_log m        ON m.account_hk = a.account_hk
LEFT JOIN sat_account_new_cur n  ON n.account_hk = a.account_hk
LEFT JOIN sat_account_old_cur o  ON o.account_hk = a.account_hk;'''},
            'alternatives': '<ul><li>Rebuild the dimensional model at cut-over.</li></ul>',
            'tradeoffs': 'Extra satellites and a rule to maintain, in exchange for no disruption to marts.',
            'validation': 'Account counts and balances reconcile across platforms daily during migration.',
            'monitoring': 'Accounts present in both or neither platform.',
            'interview': '"Hubs and links stayed; we added satellites for the new platform and a business vault '
                         'rule choosing the source per account, so marts never changed."',
        },
        {
            'id': 'sc-hash-mismatch',
            'title': 'Two hub rows for the same customer',
            'industry': 'Insurance',
            'kind': 'Data quality incident',
            'context': 'An insurer loads policyholders from a policy system and a claims system.',
            'architecture': 'Two loaders written by different teams compute hub hash keys.',
            'volume': 'Illustrative: hundreds of thousands of policyholders.',
            'problem': 'Claims could not be matched to policies for some customers.',
            'symptoms': '<ul><li>Hub has two rows whose business keys differ only in case or leading zeros.</li>'
                        '</ul>',
            'impact': 'Claims ratios understated for affected customers.',
            'investigation': '<ol><li>Group hub rows by normalised key; find duplicates.</li><li>Compare the two '
                             'loaders\' hash functions.</li></ol>',
            'root_cause': 'One loader trimmed and upper-cased keys before hashing; the other did not.',
            'mitigation': 'Map the duplicate hash keys with a same-as link.',
            'solution': 'One shared hashing function (or macro) for all loaders, with documented normalisation; a '
                        'blocking check for hub rows whose normalised keys collide.',
            'steps': '<ol><li>Publish a shared hash macro.</li><li>Reload affected hubs.</li><li>Add the check.'
                     '</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Detect keys that differ only by format',
                     'src': '''SELECT UPPER(TRIM(customer_bk)) AS norm_key, COUNT(*) AS hub_rows
FROM hub_customer
GROUP BY UPPER(TRIM(customer_bk))
HAVING COUNT(*) > 1;'''},
            'alternatives': '<ul><li>Same-as links permanently, if formats are genuinely different keys.</li></ul>',
            'tradeoffs': 'A shared function constrains teams but prevents silent splits.',
            'validation': 'The check returns 0 after reload.',
            'monitoring': 'The check runs on every load.',
            'interview': '"Two loaders normalised differently, so one customer had two hash keys. We centralised the '
                         'hash function and made the duplicate check blocking."',
        },
        {
            'id': 'sc-vault-overkill',
            'title': 'A vault nobody could query',
            'industry': 'Retail',
            'kind': 'Architecture review',
            'context': 'A mid-sized retailer built a Data Vault over three stable sources; analysts queried it '
                       'directly.',
            'architecture': 'Raw vault only; no PIT tables or marts.',
            'volume': 'Illustrative: tens of millions of sales lines.',
            'problem': 'Simple questions needed ten-table joins; results disagreed between analysts.',
            'symptoms': '<ul><li>Hand-written "latest satellite row" subqueries, each slightly different.</li></ul>',
            'impact': 'Low trust and slow delivery.',
            'investigation': '<ol><li>Review sources and change rate.</li><li>Collect common queries.</li></ol>',
            'root_cause': 'The integration layer was used as a reporting layer, and the vault itself was more than '
                          'the source landscape required.',
            'mitigation': 'Build marts for the top questions.',
            'solution': 'For this landscape, replace the vault with a dimensional model with Type 2 history over a '
                        'bronze layer kept for audit; analysts query only marts.',
            'steps': '<ol><li>Design the star.</li><li>Backfill from the vault.</li><li>Decommission the vault.'
                     '</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'The kind of query analysts had to write',
                     'src': '''SELECT h.product_bk, s.category
FROM hub_product h
JOIN sat_product s ON s.product_hk = h.product_hk
WHERE s.load_dts = (SELECT MAX(x.load_dts) FROM sat_product x
                    WHERE x.product_hk = h.product_hk AND x.load_dts <= :as_of);'''},
            'alternatives': '<ul><li>Keep the vault but add PIT tables and marts.</li></ul>',
            'tradeoffs': 'Less flexibility for future sources; much simpler operations now.',
            'validation': 'Mart totals equal the vault-derived figures.',
            'monitoring': 'Query patterns: nobody queries raw tables.',
            'interview': '"The vault solved a problem they did not have. With three stable sources, a star with '
                         'Type 2 history and a bronze audit layer was enough."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['structure'], 'format': 'Conceptual',
         'q': 'What does each of a hub, a link and a satellite store?',
         'hint': 'Keys, relationships, attributes.',
         'solution': 'A hub stores the unique business keys of one concept; a link stores relationships between hub '
                     'keys; a satellite stores descriptive attributes of a hub or link with a row per change.',
         'why': 'Separating them lets each change independently.', 'alternatives': 'Dimensional tables combine them.',
         'mistakes': 'Putting attributes on a hub.', 'interview': 'Keys, relationships, history.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['insert-only'], 'format': 'Multiple choice',
         'q': 'Which operations does a raw vault loader perform?',
         'options': ['INSERT, UPDATE and DELETE', 'INSERT only', 'UPDATE only', 'MERGE with delete'], 'answer': 1,
         'hint': 'Auditability.', 'solution': 'Inserts only; history is never changed.',
         'why': 'The raw vault is a record of what sources delivered.', 'alternatives': 'Governed erasure for '
                                                                                         'privacy.',
         'mistakes': 'Updating satellite rows in place.', 'interview': 'Insert-only.', 'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['hashing'], 'format': 'Conceptual',
         'q': 'Why are business keys trimmed and upper-cased before hashing?',
         'hint': 'The lab\'s CRM key.',
         'solution': 'So that the same business key from different sources (\' c001 \' and \'C001\') produces the '
                     'same hash and the hub has one row for it.',
         'why': 'Hashes of different strings differ.', 'alternatives': 'Source-specific cleansing before staging.',
         'mistakes': 'Different normalisation in different loaders.', 'interview': 'Normalise, then hash.',
         'related': ['#scenarios']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['hashdiff'], 'format': 'Conceptual',
         'q': 'What is a hashdiff and why is it used?',
         'hint': 'Change detection.',
         'solution': 'A hash of a satellite row\'s descriptive columns. Comparing it with the latest earlier row '
                     'detects change with one comparison instead of one per column.',
         'why': 'Unchanged records are not stored again.', 'alternatives': 'Column-by-column NULL-safe comparison.',
         'mistakes': 'Including load_dts in the hashdiff, so every row looks changed.',
         'interview': 'One hash per row of attributes, compared with the previous row.', 'related': ['#lab']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['current-state'], 'format': 'SQL',
         'q': 'Using the lab vault, return each customer\'s current segment and city with the load date of the '
              'row.',
         'hint': 'Latest satellite row per hub key.',
         'solution': '''SELECT h.customer_bk, s.segment, s.city, s.load_dts
FROM hub_customer h
JOIN sat_customer_core s ON s.customer_hk = h.customer_hk
WHERE s.load_dts = (SELECT MAX(x.load_dts) FROM sat_customer_core x
                    WHERE x.customer_hk = s.customer_hk)
ORDER BY h.customer_bk;''',
         'output': '''customer_bk  segment   city    load_dts
-----------  --------  ------  ----------
C001         Affluent  London  2026-03-03
C002         Mass      York    2026-03-01
C003         Mass      Hull    2026-03-02''',
         'why': 'Ben\'s row is from 1 March because his record never changed.',
         'alternatives': 'ROW_NUMBER over load_dts descending; or a PIT for the latest snapshot.',
         'mistakes': 'Expecting every customer to have a row for the latest load date.',
         'interview': 'Latest row per key; unchanged records are not re-stored.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['hashing'], 'format': 'Debugging',
         'q': 'Two different links, (customer AB, account C) and (customer A, account BC), have the same hash '
              'key. Why?',
         'hint': 'Concatenation.',
         'solution': 'The parts were concatenated without a delimiter, so both became \'ABC\'. Join parts with a '
                     'delimiter that cannot appear in keys (the lab uses ||).',
         'why': 'The input strings were identical.', 'alternatives': 'Fixed-width padding of each part.',
         'mistakes': 'Choosing a delimiter that appears in data.', 'interview': 'Always delimit hash inputs.',
         'related': ['#lab']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['point-in-time'], 'format': 'SQL',
         'q': 'Return each customer\'s accounts and their status as of 2026-03-01 from the lab vault.',
         'hint': 'Link plus the latest satellite row on or before the date.',
         'solution': '''SELECT h.customer_bk, a.account_bk, s.status, s.load_dts
FROM link_customer_account l
JOIN hub_customer h ON h.customer_hk = l.customer_hk
JOIN hub_account a  ON a.account_hk  = l.account_hk
JOIN sat_account_core s ON s.account_hk = l.account_hk
WHERE s.load_dts = (SELECT MAX(x.load_dts) FROM sat_account_core x
                    WHERE x.account_hk = s.account_hk AND x.load_dts <= '2026-03-01')
ORDER BY h.customer_bk, a.account_bk;''',
         'output': '''customer_bk  account_bk  status  load_dts
-----------  ----------  ------  ----------
C001         A100        Open    2026-03-01
C002         A200        Open    2026-03-01''',
         'why': 'Accounts first loaded later have no satellite row on or before 1 March, so they drop out.',
         'alternatives': 'A PIT or bridge table for repeated queries.',
         'mistakes': 'Using the latest row overall, which shows A200 as Closed.',
         'interview': 'Point-in-time means latest row on or before the date, per satellite.',
         'related': ['advanced-sql-data-modelling/slowly-changing-dimensions']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['idempotency'], 'format': 'Debugging',
         'q': 'Replaying an older batch fails with a primary key violation on a satellite. What is wrong with the '
              'load?',
         'hint': 'Which row is the staged row compared with?',
         'solution': 'It compares the staged hashdiff with the latest row overall instead of the latest row before '
                     'the staged load date, and does not skip (key, load date) pairs that already exist. The lab\'s '
                     'first version had exactly this bug.',
         'why': 'The older staged row differs from the newest row, so it looks like a change.',
         'alternatives': 'Reject batches older than the latest load (but replays then need special handling).',
         'mistakes': 'Fixing it with INSERT OR IGNORE, which hides real conflicts.',
         'interview': 'Compare with the latest earlier row and skip existing keys.', 'related': ['#concepts']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['pit'], 'format': 'Architecture design',
         'q': 'Why build a PIT table, and what is a ghost record for?',
         'hint': 'Equi-joins.',
         'solution': 'A PIT stores, per key and snapshot date, the load date of the matching row in each '
                     'satellite, so marts use equi-joins instead of correlated "latest on or before" subqueries. A '
                     'ghost record is a placeholder satellite row that the PIT points to when a key has no row yet, '
                     'so inner joins keep the key.',
         'why': 'Simpler, faster, consistent mart queries.', 'alternatives': 'Outer joins with COALESCE.',
         'mistakes': 'Inner joins without ghosts, silently dropping keys.', 'interview': 'PIT for equi-joins; ghost '
                                                                                        'to keep inner joins complete.',
         'related': ['#diagrams']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['business-vault'], 'format': 'Scenario',
         'q': 'Where should the rule "Premier = Affluent with two or more open accounts" live, and why?',
         'hint': 'Raw versus business vault.',
         'solution': 'In the business vault, as a derived satellite or view. The raw vault holds only what sources '
                     'delivered, so it stays auditable; the rule can change and be recomputed without reloading.',
         'why': 'Separation of source facts from business interpretation.',
         'alternatives': 'In the mart, if only one mart uses it.', 'mistakes': 'Writing derived values into raw '
                                                                               'satellites.',
         'interview': 'Rules go in the business vault.', 'related': ['#lab']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['links'], 'format': 'Scenario',
         'q': 'An account moves from one customer to another. What happens to the link, and how do you know the '
              'old relationship ended?',
         'hint': 'Links are insert-only.',
         'solution': 'A new link row is inserted for the new pair; the old row remains. An effectivity satellite on '
                     'the link records start and end dates, so queries can tell which relationship was active.',
         'why': 'Link rows record that a relationship existed, not that it still does.',
         'alternatives': 'Driving-key logic in the business vault.', 'mistakes': 'Deleting the old link row.',
         'interview': 'Effectivity satellites track when links are active.', 'related': ['#lab']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['hashing'], 'format': 'Technology selection',
         'q': 'MD5, SHA-1 or SHA-256 for hash keys?',
         'hint': 'Identity, not security.',
         'solution': 'Any works if used consistently. MD5 is fast, 128 bits, widely available; SHA-256 has a much '
                     'lower collision probability but larger keys. Choose by volume and engine support, document '
                     'it, and monitor for collisions.',
         'why': 'The hash is an identifier.', 'alternatives': 'Natural business keys (Data Vault 2.0 also allows '
                                                              'them in some platforms).',
         'mistakes': 'Mixing algorithms between loaders.', 'interview': 'Consistency matters more than the '
                                                                        'algorithm.',
         'related': ['advanced-sql-data-modelling/conformed-dimensions-keys']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['selection'], 'format': 'Architecture design',
         'q': 'A team of four with three stable sources proposes Data Vault. Advise them.',
         'hint': 'Cost against benefit.',
         'solution': 'Probably not. The benefits (absorbing many changing sources, parallel loading by many teams, '
                     'strict audit) are small here, while the cost (more tables, PIT and bridge maintenance, '
                     'specialist skills, automation) is fixed. A dimensional model with Type 2 history over a bronze '
                     'layer that keeps raw history gives auditability more simply. Revisit if sources multiply.',
         'why': 'Architecture should match the problem.', 'alternatives': 'A small vault for one volatile domain only.',
         'mistakes': 'Adopting a method for its reputation.', 'interview': 'Vault for many changing sources and audit; '
                                                                           'otherwise a star.',
         'related': ['#scenarios']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['privacy'], 'format': 'Open-ended',
         'q': 'How do you honour an erasure request in an insert-only vault?',
         'hint': 'Satellite design.',
         'solution': 'Keep personal attributes in their own satellites, separate from non-personal ones. On a valid '
                     'request, delete or null those rows under a documented, logged procedure; keep hubs (business '
                     'keys may need pseudonymising too) and non-personal history. Record the erasure itself.',
         'why': 'Legal obligations override the insert-only convention.',
         'alternatives': 'Encrypt personal data per subject and destroy the key.',
         'mistakes': 'Mixing personal and non-personal attributes in one satellite.',
         'interview': 'Split personal satellites so they can be erased cleanly.', 'related': ['#concepts']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['lakehouse'], 'format': 'Technology selection',
         'q': 'How does Data Vault relate to a medallion (bronze, silver, gold) lakehouse?',
         'hint': 'Layers and purposes.',
         'solution': 'They can combine: bronze holds raw source data, a raw vault can form part of silver as the '
                     'integrated, historised layer, and gold holds marts. Many lakehouses instead use '
                     'conformed silver tables with Type 2 history, which is simpler when sources are few.',
         'why': 'Medallion names layers; Data Vault is a modelling method for one of them.',
         'alternatives': 'Silver as conformed Type 2 tables.', 'mistakes': 'Treating the two as competitors.',
         'interview': 'Medallion is layering; Data Vault is a modelling choice inside it.',
         'related': ['advanced-sql-data-modelling/temporal-bitemporal-late-data']},
    ],
    'mistakes': [
        {'title': 'Inconsistent hashing between loaders', 'why': 'One business key gets two hub rows.',
         'detect': 'Group hubs by normalised key.', 'instead': 'One shared hash function with documented '
                                                               'normalisation.',
         'caveat': 'None.'},
        {'title': 'Business rules in the raw vault', 'why': 'Loses auditability; rule changes need reloads.',
         'detect': 'Derived columns in raw satellites.', 'instead': 'Business vault.',
         'caveat': 'Simple technical standardisation (trimming) is acceptable in staging.'},
        {'title': 'Users querying the raw vault', 'why': 'Complex, inconsistent queries.',
         'detect': 'Ad hoc "latest row" subqueries in reports.', 'instead': 'PIT tables and marts.',
         'caveat': 'Engineers investigating data may query it directly.'},
        {'title': 'Replay-unsafe satellite loads', 'why': 'Re-runs fail or duplicate.',
         'detect': 'Primary key errors on replay.', 'instead': 'Compare with the latest earlier row; skip existing '
                                                               'keys.',
         'caveat': 'None.'},
        {'title': 'Vault for a simple landscape', 'why': 'Cost without benefit.',
         'detect': 'Few, stable sources and one team.', 'instead': 'Dimensional model with history.',
         'caveat': 'Regulatory audit may still justify it.'},
    ],
    'decision': {
        'intro': 'Choose the integration model by source landscape and audit needs.',
        'rows': [
            ('Many sources for the same concepts, changing often', 'Data Vault', 'Absorbs change by adding tables.'),
            ('Strict audit of what each source said when', 'Data Vault raw layer', 'Insert-only with record source.'),
            ('Few stable sources, small team', 'Dimensional with Type 2', 'Simpler to build and query.'),
            ('Lakehouse with raw history in bronze', 'Conformed silver plus gold marts', 'Bronze already audits.'),
            ('Users need fast, simple queries', 'Marts on top of any of these', 'Never the raw vault.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'Where does history of descriptive attributes live?', 'options': ['Hub', 'Link', 'Satellite',
                                                                                    'PIT'],
             'answer': 2, 'explain': 'Satellites record each change.', 'topic': 'Structure'},
            {'q': 'In the lab, how many hub_customer rows exist after the CRM sends \' c001 \'?',
             'options': ['2', '3', '4', '5'], 'answer': 1, 'explain': 'Normalisation maps it to C001.',
             'topic': 'Hashing'},
            {'q': 'Why can hubs, links and satellites load in parallel?',
             'options': ['Foreign keys', 'Keys are hashes computable from source rows', 'They are small',
                         'Sequences'], 'answer': 1, 'explain': 'No lookups between targets.', 'topic': 'Loading'},
            {'q': 'How many sat_customer_core rows does Ben have after three loads?',
             'options': ['0', '1', '2', '3'], 'answer': 1, 'explain': 'His record never changed.',
             'topic': 'Hashdiff'},
            {'q': 'A ghost record exists to:', 'options': ['Hide deleted rows', 'Keep inner joins from dropping keys '
                                                           'with no satellite row', 'Store errors', 'Speed hashing'],
             'answer': 1, 'explain': 'The PIT points to it.', 'topic': 'PIT'},
            {'q': 'Business rules belong in:', 'options': ['Raw vault', 'Business vault', 'Staging', 'Hubs'],
             'answer': 1, 'explain': 'Raw stays auditable.', 'topic': 'Layers'},
        ],
        'assignment': '<p>Extend the lab with a product hub, a customer-product link with an effectivity satellite, '
                      'and a product satellite from a second source. Load four batches including a relationship '
                      'that ends and a replay. Build a PIT and a mart showing each customer\'s active products per '
                      'day, and write a one-page note on whether this landscape justifies Data Vault.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: model 2, idempotent loads 3, effectivity handling 2, '
                   'PIT and mart 2, recommendation 1. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Hubs: keys. Links: relationships. Satellites: attributes and history.',
                  'Normalise and delimit before hashing.', 'Hashdiff compared with the latest earlier row.',
                  'Insert-only, idempotent, order-independent.', 'PIT plus ghost records for equi-joins.',
                  'Rules in the business vault; users query marts.'],
        'terms': [('Hub', 'Unique business keys of a concept.'), ('Link', 'Relationship between hub keys.'),
                  ('Satellite', 'Descriptive attributes with history.'), ('Hashdiff', 'Hash of a satellite row\'s '
                  'attributes.'), ('PIT', 'Point-in-time table of satellite load dates per key and date.'),
                  ('Ghost record', 'Placeholder satellite row for keys with no data yet.'),
                  ('Effectivity satellite', 'Start and end of a link relationship.')],
        'configs': [('Hash input', 'UPPER(TRIM(key)) joined with ||', 'Every loader'),
                    ('load_dts', 'Arrival time in the vault', 'Every table'),
                    ('record_source', 'Source system name', 'Every table'),
                    ('Ghost key', 'All zeros, load date 1900-01-01', 'PIT and satellites')],
        'practices': ['One shared hashing macro.', 'Referential checks after load.', 'Separate personal '
                      'satellites.', 'Generate load SQL from metadata.'],
        'talking': ['Data Vault is an integration layer, not a reporting layer.', 'It pays off with many changing '
                    'sources and audit needs.', 'Loads must be replay-safe.'],
    },
    'references': [
        {'title': 'Data Vault Alliance', 'url': 'https://datavaultalliance.com/',
         'version': 'Current', 'note': 'Organisation founded by the method\'s creator, Dan Linstedt.'},
        {'title': 'AutomateDV documentation', 'url': 'https://automate-dv.readthedocs.io/en/latest/',
         'version': 'Current', 'note': 'Open-source dbt package that generates Data Vault 2.0 loads.'},
        {'title': 'Python documentation: hashlib', 'url': 'https://docs.python.org/3/library/hashlib.html',
         'version': 'Python 3', 'note': 'MD5 and SHA functions used in the lab.'},
        {'title': 'SQLite documentation: Window functions', 'url': 'https://www.sqlite.org/windowfunctions.html',
         'version': 'SQLite 3.25+', 'note': 'LAG used in the checks.'},
    ],
}
