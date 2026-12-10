"""Chapter: Conformed dimensions, surrogate keys and natural keys (Module 1, Advanced SQL and Enterprise Data
Modelling).

Written from the public Kimball Group technique descriptions and general integration practice; explanations,
examples and diagrams are original. Lab code: tools/course_code/conformed_dims, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'conformed-dimensions-keys',
    'title': 'Conformed Dimensions, Surrogate Keys and Natural Keys',
    'description': 'Make dimensions mean the same thing across facts and sources: key maps, stable surrogate keys, '
                   'matching rules, survivorship, drill-across and the bus matrix.',
    'level': 'A',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Vendor-neutral dimensional modelling. Lab tested with Python 3.10 and its bundled SQLite 3.40 (FULL '
                'OUTER JOIN needs SQLite 3.39 or later).',
    'lab_minutes': 55,
    'prerequisites': [
        'Dimensional modelling and fact table types (previous chapters).',
        'Joins, including FULL OUTER JOIN.',
    ],
    'objectives': [
        'Explain why natural keys alone cannot identify dimension members across sources and over time.',
        'Build a key map from (source system, source key) to stable surrogate keys with a matching rule.',
        'Standardise attributes and apply survivorship rules so a dimension conforms across facts.',
        'Combine facts with drill-across queries that aggregate each fact before joining.',
        'Plan conformance across an enterprise with a bus matrix.',
    ],
    'why': '<p>An organisation that cannot say how many customers hold both a credit card and a loan, or whose card '
           'and lending reports disagree on what a "Gold" customer is, does not have an integrated data platform: '
           'it has several reporting systems that happen to share storage. Conformed dimensions are what make '
           'facts from different processes and source systems combinable.</p>'
           '<p>Keys are at the centre of this. Source systems identify the same customer, product or branch '
           'differently, change their identifiers, and reuse them. Surrogate keys and key maps let the warehouse '
           'assign one stable identity per real-world thing, and keep it stable when sources change.</p>',
    'roles': ['Data Architect', 'Data Modeller', 'Senior Data Engineer', 'Analytics Engineer', 'Master Data '
              'Manager'],
    'outcomes': [
        'A key map that matches customers across two systems and does not renumber on reload.',
        'A conformed customer dimension with standardised tiers and a survivorship rule.',
        'A correct drill-across query, and the wrong one it replaces.',
        'A bus matrix for a bank\'s main business processes.',
    ],
    'concepts': {
        'simple': '''
<p>A <strong>natural key</strong> (or business key) is the identifier a source system uses: a card customer number,
a loan party ID, a product code. A <strong>surrogate key</strong> is an identifier the warehouse assigns, usually
a meaningless integer, used for joins between facts and dimensions.</p>
<p>Why not just use natural keys?</p>
<ul>
<li>Different systems use different natural keys for the same customer.</li>
<li>Natural keys change (re-numbering after a migration) or are reused (an account number recycled years later).</li>
<li>One natural key can need several dimension rows when history is kept (see <em>Slowly changing
dimensions</em>).</li>
</ul>
<p>A <strong>conformed dimension</strong> is one that means the same thing, with the same keys and the same
attribute values, wherever it is used. If card spend and loan balances both use the same conformed customer
dimension, you can put them side by side by customer tier and trust that "Gold" means the same in both.</p>''',
        'intermediate': '''
<p><strong>The key map</strong> is a table from (source system, source key) to surrogate key. Loading a fact means
looking up each source key in the map. The map is what keeps keys stable: a reload looks up existing mappings first
and only assigns new keys to new source keys. In the lab, reloading the map twice changes nothing.</p>
<p><strong>Matching.</strong> To know that card customer CC-01 and loan party LP-9 are the same person, the
warehouse needs a matching rule: here, the same national ID, otherwise the same normalised email. Real matching is
harder (typos, shared emails, missing identifiers) and is often the job of a master data management (MDM) process
(see <em>Master data, reference data, semantic layers and data marts</em>).</p>
<p><strong>Standardisation and survivorship.</strong> "GOLD" and "Gold", "STD" and "Standard" must become one value
set. When two sources disagree about an attribute, a <em>survivorship</em> rule decides which wins (the lab: the loan
system is authoritative for tier). Rules should be written down and owned, not buried in code.</p>
<p><strong>Drill-across.</strong> To combine two facts, aggregate each to the conformed attributes separately, then
join the results on those attributes (a FULL OUTER JOIN keeps values present in only one fact). Joining the facts to
each other row by row fans out and drops non-matching members: in the lab it doubled a loan balance and lost the
Standard tier entirely.</p>''',
        'advanced': '''
<p><strong>Degrees of conformance.</strong> Two dimensions conform if they are identical, or if one is a strict
subset of the other's rows or a roll-up of its attributes (a month dimension conforms with a day dimension if its
attribute values are the same). Shrunken roll-up dimensions are how aggregated facts stay combinable with atomic
ones.</p>
<p><strong>Surrogate key styles.</strong> Sequence keys are compact integers but require a central assignment step
and a persistent key map; they are hard to generate in parallel without coordination. Hash keys (a hash of the
business key, as in Data Vault) are deterministic and can be computed anywhere without lookups, but they are wider,
cannot represent a match between two different source keys by themselves, and need a documented normalisation of
the input (case, trimming, separators) to be stable. Either way, matching across sources is a separate step.</p>
<p><strong>Special members.</strong> Reserve keys for unknown, not applicable and (sometimes) error members, and keep
them stable across environments so tests and reports can refer to them.</p>
<p><strong>Key stability under re-matching.</strong> When matching improves and two customers turn out to be one
(or one to be two), the key map must record a merge or split. Facts already loaded point to the old keys; either
re-point them (and accept restated history) or keep the old keys and add a "survivor" mapping used by reports.
Decide before it happens.</p>''',
        'architect': '''
<p>Conformance is an organisational agreement before it is a technical one. The <strong>bus matrix</strong> (business
processes as rows, dimensions as columns) is the planning tool: each column is a conformed dimension that several
teams must agree on, with an owner, a definition and a data steward. It shows which dimensions to build first (the
ones used by the most processes) and lets independent teams deliver facts incrementally while still integrating.</p>
<p>In a domain-oriented organisation (data mesh), conformed dimensions become shared data products: the customer
domain publishes the conformed customer with stable keys, and other domains use those keys in their facts. The
governance question is the same: who owns the definition, the key and the matching rules.</p>
<p>Three rules that prevent most integration failures:</p>
<ol>
<li>Never use a source system's natural key as the warehouse key; always keep it as an attribute.</li>
<li>Persist the key map and treat it as critical data: back it up, version it, audit changes.</li>
<li>Write matching and survivorship rules down, with owners, and test them with known pairs.</li>
</ol>''',
    },
    'diagrams': [
        {
            'id': 'key-map',
            'title': 'Key map: many source keys, one surrogate key',
            'caption': 'From the lab. Card customer CC-01 and loan party LP-9 share a national ID, so both map to '
                       'customer_key 1. Reloads look up the map first, so keys never change.',
            'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="km-t km-d" class="dg">
<title id="km-t">Key map from source keys to surrogate keys</title>
<desc id="km-d">Card system keys CC-01, CC-02 and CC-03 and loan system keys LP-9, LP-7 and LP-5 map to customer keys 1 to 4. CC-01 and LP-9 map to 1; CC-03 and LP-7 map to 3; CC-02 maps to 2; LP-5 maps to 4.</desc>
<text class="dg-txt" x="20" y="20">card system</text><text class="dg-txt" x="20" y="130">loan system</text><text class="dg-txt" x="470" y="20">customer_key</text>
<g class="dg-box"><rect x="20" y="30" width="90" height="26" rx="4"/><rect x="120" y="30" width="90" height="26" rx="4"/><rect x="220" y="30" width="90" height="26" rx="4"/>
<rect x="20" y="140" width="90" height="26" rx="4"/><rect x="120" y="140" width="90" height="26" rx="4"/><rect x="220" y="140" width="90" height="26" rx="4"/></g>
<g class="dg-txt"><text x="65" y="48" text-anchor="middle">CC-01</text><text x="165" y="48" text-anchor="middle">CC-02</text><text x="265" y="48" text-anchor="middle">CC-03</text>
<text x="65" y="158" text-anchor="middle">LP-9</text><text x="165" y="158" text-anchor="middle">LP-7</text><text x="265" y="158" text-anchor="middle">LP-5</text></g>
<g class="dg-acc"><rect x="470" y="30" width="60" height="26" rx="4"/><rect x="470" y="66" width="60" height="26" rx="4"/><rect x="470" y="102" width="60" height="26" rx="4"/><rect x="470" y="138" width="60" height="26" rx="4"/></g>
<g class="dg-txt"><text x="500" y="48" text-anchor="middle">1</text><text x="500" y="84" text-anchor="middle">2</text><text x="500" y="120" text-anchor="middle">3</text><text x="500" y="156" text-anchor="middle">4</text></g>
<g class="dg-line"><line x1="110" y1="43" x2="470" y2="43"/><line x1="110" y1="153" x2="470" y2="47"/><line x1="210" y1="43" x2="470" y2="79"/>
<line x1="310" y1="43" x2="470" y2="115"/><line x1="210" y1="153" x2="470" y2="119"/><line x1="310" y1="153" x2="470" y2="151"/></g>
<text class="dg-mut" x="20" y="196">Match rule: same national ID, else same normalised email. Existing mappings are never reassigned.</text>
</svg>''',
        },
        {
            'id': 'drill-across',
            'title': 'Drill-across: aggregate each fact, then join on conformed attributes',
            'caption': 'Joining the facts directly fans out and drops members present in only one fact. '
                       'Aggregating first gives one row per tier from each fact, joined with a FULL OUTER JOIN.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="da-t da-d" class="dg">
<title id="da-t">Correct and incorrect ways to combine two facts</title>
<desc id="da-d">Correct: card spend by tier gives Gold 500 and Standard 45; loan balance by tier gives Gold 13000 and Standard 2500; joining on tier gives both rows. Incorrect: joining the facts row by row on customer gives Gold card 500 and loan 22000, with Standard missing.</desc>
<rect class="dg-box" x="10" y="20" width="180" height="56" rx="6"/><text class="dg-txt" x="100" y="42" text-anchor="middle">card spend by tier</text><text class="dg-mut" x="100" y="62" text-anchor="middle">Gold 500, Standard 45</text>
<rect class="dg-box" x="10" y="96" width="180" height="56" rx="6"/><text class="dg-txt" x="100" y="118" text-anchor="middle">loan balance by tier</text><text class="dg-mut" x="100" y="138" text-anchor="middle">Gold 13000, Std 2500</text>
<rect class="dg-acc" x="230" y="56" width="180" height="60" rx="6"/><text class="dg-txt" x="320" y="80" text-anchor="middle">FULL OUTER JOIN</text><text class="dg-mut" x="320" y="100" text-anchor="middle">on tier: 2 correct rows</text>
<g class="dg-line"><line x1="190" y1="48" x2="230" y2="76"/><line x1="190" y1="124" x2="230" y2="96"/></g>
<rect class="dg-warn" x="440" y="56" width="190" height="60" rx="6"/><text class="dg-txt" x="535" y="80" text-anchor="middle">facts joined directly</text><text class="dg-mut" x="535" y="100" text-anchor="middle">Gold 500 / 22000; no Std</text>
<text class="dg-mut" x="10" y="186">Same conformed dimension, two facts at different grains: never join fact to fact.</text>
</svg>''',
        },
        {
            'id': 'bus-matrix',
            'title': 'A bus matrix for a bank',
            'caption': 'Rows are business processes, columns conformed dimensions. Customer, date and product are '
                       'shared by every process, so they are built and governed first.',
            'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="bm-t bm-d" class="dg">
<title id="bm-t">Bus matrix of processes and conformed dimensions</title>
<desc id="bm-d">Card transactions use date, customer, product and merchant. Loan repayments, month-end balances and complaints use date, customer, product and branch.</desc>
<g class="dg-mut"><text x="250" y="20">date</text><text x="320" y="20">customer</text><text x="410" y="20">product</text><text x="490" y="20">branch</text><text x="560" y="20">merchant</text></g>
<g class="dg-txt"><text x="10" y="50">card transactions</text><text x="10" y="84">loan repayments</text><text x="10" y="118">month-end balances</text><text x="10" y="152">complaints</text></g>
<g class="dg-acc">
<rect x="252" y="36" width="24" height="20" rx="3"/><rect x="336" y="36" width="24" height="20" rx="3"/><rect x="420" y="36" width="24" height="20" rx="3"/><rect x="576" y="36" width="24" height="20" rx="3"/>
<rect x="252" y="70" width="24" height="20" rx="3"/><rect x="336" y="70" width="24" height="20" rx="3"/><rect x="420" y="70" width="24" height="20" rx="3"/><rect x="498" y="70" width="24" height="20" rx="3"/>
<rect x="252" y="104" width="24" height="20" rx="3"/><rect x="336" y="104" width="24" height="20" rx="3"/><rect x="420" y="104" width="24" height="20" rx="3"/><rect x="498" y="104" width="24" height="20" rx="3"/>
<rect x="252" y="138" width="24" height="20" rx="3"/><rect x="336" y="138" width="24" height="20" rx="3"/><rect x="420" y="138" width="24" height="20" rx="3"/><rect x="498" y="138" width="24" height="20" rx="3"/>
</g>
<text class="dg-mut" x="10" y="182">Each column needs one owner, one definition and one key map.</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Conform a customer dimension across two invented source systems, keep surrogate keys stable, and '
                'combine two facts correctly with a drill-across query.',
        'setup': '<p>Python 3.9 or later; nothing to install. The FULL OUTER JOIN needs SQLite 3.39 or later (check '
                 'with <code>python -c "import sqlite3; print(sqlite3.sqlite_version)"</code>). All people, emails '
                 'and identifiers are invented; the example.com domain is reserved for examples.</p>',
        'steps': [
            '<strong>Read the sources.</strong> The card system uses email and "GOLD"/"STD"; the loan system uses '
            'national ID and "Gold"/"Standard". Chen\'s email differs in letter case between them.',
            '<strong>Run it.</strong> <code>python conformed_lab.py</code>. Step 1 shows two reports with no tier in '
            'common.',
            '<strong>Key map.</strong> Step 2 matches CC-01 with LP-9 and CC-03 with LP-7; reloading changes '
            'nothing.',
            '<strong>Conformed dimension.</strong> Step 3 standardises tiers (loan system wins) and shows which '
            'customers hold both products.',
            '<strong>Drill-across.</strong> Compare the correct result with the direct fact-to-fact join.',
            '<strong>Keys and bus matrix.</strong> Steps 4 and 5.',
            '<strong>Run the tests.</strong> <code>python -m unittest test_conformed.py</code>.',
        ],
        'code': [
            {'title': 'conformed_lab.py', 'lang': 'python', 'status': 'tested',
             'file': 'conformed_dims/conformed_lab.py', 'output': 'conformed_dims/conformed_lab'},
            {'title': 'test_conformed.py', 'lang': 'python', 'status': 'tested',
             'file': 'conformed_dims/test_conformed.py'},
        ],
        'verify': '''<ul>
<li>Key map: CC-01 and LP-9 to 1; CC-02 to 2; CC-03 and LP-7 to 3; LP-5 to 4; unchanged on reload.</li>
<li>Drill-across: Gold 500.00 and 13000.00; Standard 45.00 and 2500.00.</li>
<li>Direct join: Gold 500 and 22000, Standard missing.</li>
<li>Two customers hold both products. All four tests pass.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a card customer with no national ID and the same email as LP-5. What does the rule do? Is it safe?</li>
<li>Implement a merge: decide that keys 2 and 4 are the same person, record it in a <code>key_merge</code>
table, and make reports use the survivor key.</li>
<li>Add a product dimension with codes from both systems and extend the bus matrix.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-cross-sell',
            'title': 'A cross-sell figure nobody could compute',
            'industry': 'Banking',
            'kind': 'Integration gap',
            'context': 'A bank\'s strategy sets a target for customers holding more than one product.',
            'architecture': 'Separate marts for cards, loans and deposits, each with its own customer dimension '
                            'keyed by the source system\'s natural key.',
            'volume': 'Illustrative: millions of customers across three core systems.',
            'problem': 'The products-per-customer metric cannot be computed.',
            'symptoms': '<ul><li>Three customer dimensions with different keys and tier values.</li><li>Ad-hoc '
                        'matching in spreadsheets gives different answers each quarter.</li></ul>',
            'impact': 'A strategic target cannot be tracked.',
            'investigation': '<ol><li>Profile identifiers available in each system.</li><li>Measure overlap by '
                             'national ID and by email.</li></ol>',
            'root_cause': 'No conformed customer dimension or key map.',
            'mitigation': 'Publish an estimate with stated matching rules.',
            'solution': 'Build a key map with agreed matching rules and stewardship, a conformed customer '
                        'dimension, and re-key all marts to it.',
            'steps': '<ol><li>Agree rules and owner.</li><li>Build key map and dimension.</li><li>Re-key facts '
                     'mart by mart.</li><li>Publish the metric.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Products per customer',
                     'src': '''SELECT products_held, COUNT(*) AS customers
FROM (SELECT d.customer_key, (d.has_card + d.has_loan + d.has_deposit) AS products_held
      FROM dim_customer d) x
GROUP BY products_held ORDER BY products_held;'''},
            'alternatives': '<ul><li>An MDM hub providing the golden record.</li></ul>',
            'tradeoffs': 'A warehouse key map is faster to build; MDM serves operational systems too.',
            'validation': 'Steward review of samples; known-pair tests.',
            'monitoring': 'Match rates per source; unmatched counts.',
            'interview': '"Each mart had its own customer keys. We built a key map with agreed matching rules, a '
                         'conformed customer dimension, and re-keyed the marts so the cross-sell metric existed."',
        },
        {
            'id': 'sc-renumbered',
            'title': 'History broken by a source system migration',
            'industry': 'Retail',
            'kind': 'Production incident',
            'context': 'A retailer migrates its product system; all product codes change.',
            'architecture': 'The warehouse used the source product code as the dimension key.',
            'volume': 'Illustrative: tens of thousands of products, years of sales history.',
            'problem': 'After the migration, year-on-year sales by product show every product as new.',
            'symptoms': '<ul><li>Old facts point to old codes, new facts to new codes.</li></ul>',
            'impact': 'Trading reports useless for comparisons.',
            'investigation': '<ol><li>Obtain the old-to-new mapping from the migration team.</li></ol>',
            'root_cause': 'A natural key used as the warehouse key.',
            'mitigation': 'A temporary mapping view.',
            'solution': 'Introduce surrogate keys and a key map containing both old and new codes for each '
                        'product; re-key history.',
            'steps': '<ol><li>Create the key map.</li><li>Re-key facts.</li><li>Keep both codes as attributes.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Two source keys, one product',
                     'src': '''INSERT INTO product_key_map (source_system, source_key, product_key)
SELECT 'pim_v2', m.new_code, k.product_key
FROM migration_map m
JOIN product_key_map k ON k.source_system = 'pim_v1' AND k.source_key = m.old_code;'''},
            'alternatives': '<ul><li>Rewrite all history to new codes: loses traceability to old documents.</li></ul>',
            'tradeoffs': 'Surrogates add a lookup but isolate the warehouse from source changes.',
            'validation': 'Year-on-year totals equal before and after re-keying.',
            'monitoring': 'Unmapped source keys per load.',
            'interview': '"The warehouse keyed products by source code, so a migration broke history. We added '
                         'surrogate keys and a key map holding old and new codes."',
        },
        {
            'id': 'sc-region-definitions',
            'title': 'Two "region" columns that did not match',
            'industry': 'Insurance',
            'kind': 'Conformance failure',
            'context': 'An insurer compares claims and premiums by region.',
            'architecture': 'Claims mart uses the claims system\'s regions; premium mart uses sales regions.',
            'volume': 'Illustrative: a few hundred branches and postcodes mapped differently.',
            'problem': 'Loss ratios by region are implausible in some regions.',
            'symptoms': '<ul><li>Same region names, different postcode boundaries.</li></ul>',
            'impact': 'Pricing decisions based on misleading loss ratios.',
            'investigation': '<ol><li>Compare region membership by postcode across marts.</li></ol>',
            'root_cause': 'Same name, different definitions: not conformed.',
            'mitigation': 'Show loss ratio only at national level.',
            'solution': 'A conformed geography dimension with one region hierarchy owned by one team; other '
                        'regional views as separately named attributes.',
            'steps': '<ol><li>Agree the hierarchy.</li><li>Build the dimension.</li><li>Re-key both facts.</li></ol>',
            'code': {'lang': 'yaml', 'status': 'illustrative', 'title': 'Conformed attribute definitions',
                     'src': '''dimension: geography
owner: Head of Distribution Data
attributes:
  region:        {definition: "Group operating region (2026 boundaries)", values: 6}
  sales_area:    {definition: "Sales team territory; changes yearly", values: 23}
  claims_office: {definition: "Office handling claims for the postcode", values: 9}'''},
            'alternatives': '<ul><li>Map one region scheme to the other.</li></ul>',
            'tradeoffs': 'One governed hierarchy constrains teams but enables comparison.',
            'validation': 'Each postcode in exactly one region.',
            'monitoring': 'Unmapped postcodes.',
            'interview': '"Two marts used \'region\' with different boundaries. We built a conformed geography '
                         'dimension with one owned hierarchy, and kept other groupings as differently named '
                         'attributes."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['keys'], 'format': 'Conceptual',
         'q': 'What is the difference between a natural key and a surrogate key?',
         'hint': 'Who assigns it?',
         'solution': 'A natural key comes from a source system and has business meaning; a surrogate key is '
                     'assigned by the warehouse, has no meaning, and is used for joins.',
         'why': 'Surrogates isolate the warehouse from source changes and support history.',
         'alternatives': 'Hash keys derived from business keys.', 'mistakes': 'Dropping the natural key.',
         'interview': 'Natural keys from sources, surrogate keys from the warehouse; keep both.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['conformed'], 'format': 'Multiple choice',
         'q': 'Two marts both have a customer dimension with a "tier" attribute. When are they conformed?',
         'options': ['When both have the same column name', 'When keys, attribute values and definitions are the '
                     'same', 'When they are in the same database', 'When both are updated daily'], 'answer': 1,
         'hint': 'Meaning, not names.', 'solution': 'Same keys, same values, same definitions.',
         'why': 'Only then can facts be combined.', 'alternatives': 'Subsets or roll-ups also conform.',
         'mistakes': 'Assuming same names mean same meaning.', 'interview': 'Conformed means identical meaning.',
         'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['key-map'], 'format': 'Conceptual',
         'q': 'What is a key map and why must it be persisted?',
         'hint': 'Stability.',
         'solution': 'A table from (source system, source key) to surrogate key. Persisting it keeps keys stable '
                     'across reloads, so existing facts keep pointing to the right member.',
         'why': 'Regenerating keys would break facts.', 'alternatives': 'Deterministic hash keys.',
         'mistakes': 'Assigning keys with ROW_NUMBER on each load.',
         'interview': 'The key map is the memory of identity.', 'related': ['#lab']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['bus-matrix'], 'format': 'Conceptual',
         'q': 'What does a bus matrix show and how is it used?',
         'hint': 'Processes and dimensions.',
         'solution': 'Business processes against dimensions; marks show which processes use which conformed '
                     'dimensions. It prioritises shared dimensions and plans incremental delivery.',
         'why': 'It makes integration explicit.', 'alternatives': 'A data product dependency map.',
         'mistakes': 'Building process marts without it.', 'interview': 'The bus matrix plans conformance.',
         'related': ['#diagrams']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['drill-across'], 'format': 'SQL',
         'q': 'Using the lab tables, combine card spend and loan balance by tier correctly.',
         'hint': 'Aggregate each fact first.',
         'solution': '''WITH s AS (SELECT d.tier, SUM(f.amount) AS card_spend FROM fact_card_spend f
           JOIN dim_customer d USING (customer_key) GROUP BY d.tier),
     l AS (SELECT d.tier, SUM(f.balance) AS loan_balance FROM fact_loan_balance f
           JOIN dim_customer d USING (customer_key) GROUP BY d.tier)
SELECT COALESCE(s.tier, l.tier) AS tier, COALESCE(card_spend, 0) AS card_spend,
       COALESCE(loan_balance, 0) AS loan_balance
FROM s FULL OUTER JOIN l ON l.tier = s.tier
ORDER BY 1;''',
         'output': '''tier      card_spend  loan_balance
--------  ----------  ------------
Gold             500         13000
Standard          45          2500''',
         'why': 'Each fact is aggregated at its own grain, then joined on conformed attributes.',
         'alternatives': 'UNION ALL of both with zero-filled columns, then GROUP BY tier.',
         'mistakes': 'Joining fact to fact on customer_key.',
         'interview': 'Drill-across: aggregate separately, join on conformed attributes.',
         'related': ['advanced-sql-data-modelling/complex-joins-subqueries']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['survivorship'], 'format': 'Scenario',
         'q': 'The CRM says a customer lives in Leeds, the loan system says York. How should the conformed '
              'dimension decide?',
         'hint': 'A rule with an owner.',
         'solution': 'A documented survivorship rule: for example the most recently verified address wins, or a '
                     'named system is authoritative for address. Record the source of the surviving value.',
         'why': 'Without a rule, results depend on load order.',
         'alternatives': 'Keep both as separate attributes when both are meaningful.',
         'mistakes': 'Last load wins.', 'interview': 'Documented survivorship with lineage.',
         'related': ['advanced-sql-data-modelling/mdm-reference-semantic-layers']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['hash-keys'], 'format': 'Technology selection',
         'q': 'Compare sequence surrogate keys with hash keys.',
         'hint': 'Lookups, width, parallelism.',
         'solution': 'Sequences: compact, need central assignment and a key map, hard to generate in parallel. '
                     'Hashes: deterministic, computed anywhere without lookups, wider, need careful input '
                     'normalisation, and do not by themselves match different source keys.',
         'why': 'Both need a matching step for cross-source identity.',
         'alternatives': 'UUIDs, which are neither compact nor deterministic.',
         'mistakes': 'Assuming hashes remove the need for matching.',
         'interview': 'Sequences are compact, hashes are lookup-free; neither matches identities.',
         'related': ['advanced-sql-data-modelling/data-vault-2']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['special-members'], 'format': 'Configuration',
         'q': 'Which special members should a conformed dimension reserve, and why fix their keys?',
         'hint': 'Unknown, not applicable.',
         'solution': 'Unknown (-1), not applicable (-2), sometimes error (-3). Fixed keys across environments let '
                     'tests, reports and loaders refer to them reliably.',
         'why': 'They keep facts complete and meaning clear.',
         'alternatives': 'NULL foreign keys, which break inner joins.',
         'mistakes': 'Different unknown keys per environment.',
         'interview': 'Fixed reserved members for unknown and not applicable.',
         'related': ['advanced-sql-data-modelling/dimensional-modelling-grain']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['merge'], 'format': 'Architecture design',
         'q': 'Matching improves and two customer keys turn out to be the same person. How do you handle it?',
         'hint': 'Re-point or survive.',
         'solution': 'Record the merge (old key, survivor key, date, reason). Either re-point facts to the '
                     'survivor (restating history, with an audit record) or keep old keys and map to the survivor '
                     'in a view used by reports. Communicate restatements.',
         'why': 'Identity changes affect history.',
         'alternatives': 'Never merge, only link: simpler, but double counts remain.',
         'mistakes': 'Deleting a key that facts use.', 'interview': 'Record merges; re-point or map via survivor.',
         'related': ['#concepts']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['roll-up'], 'format': 'Conceptual',
         'q': 'A monthly aggregate fact uses a month dimension; the atomic fact uses a day dimension. Are they '
              'conformed?',
         'hint': 'Shrunken roll-up.',
         'solution': 'Yes, if the month dimension\'s attributes are a roll-up of the day dimension\'s with '
                     'identical values (month name, fiscal period). Then drill-across by month works.',
         'why': 'Conformance includes consistent roll-ups.',
         'alternatives': 'Derive the month dimension from the day dimension.',
         'mistakes': 'Independently maintained calendars.', 'interview': 'Shrunken roll-ups conform if values match.',
         'related': ['#concepts']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['matching'], 'format': 'Debugging',
         'q': 'After adding email as a matching key, several unrelated customers were merged. What happened?',
         'hint': 'Shared emails.',
         'solution': 'Shared or generic emails (family, business, placeholder addresses) matched different people. '
                     'Exclude known shared values, require a second attribute, add confidence thresholds and '
                     'steward review, and test with known non-matches.',
         'why': 'Matching keys must be unique in reality, not only in format.',
         'alternatives': 'Probabilistic matching with review queues.',
         'mistakes': 'Deterministic matching on one weak attribute.',
         'interview': 'Weak identifiers need second factors and review.', 'related': ['#lab']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['fan-out'], 'format': 'Debugging',
         'q': 'In the lab, the direct fact-to-fact join gives Gold loan balance 22000 instead of 13000. Explain '
              'exactly why.',
         'hint': 'Asha has two card rows.',
         'solution': 'Asha (key 1) has two card spend rows, so her 9000 loan balance is joined twice (18000), plus '
                     'Chen\'s 4000 once: 22000. Standard disappears because Ben has no loan and Dara has no card, '
                     'so the inner joins drop them.',
         'why': 'Facts at different grains multiply; inner joins require presence in both.',
         'alternatives': 'Drill-across.', 'mistakes': 'Fixing with DISTINCT.',
         'interview': 'Fan-out from Asha\'s two card rows and inner-join loss of single-product customers.',
         'related': ['#lab']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['mesh'], 'format': 'Architecture design',
         'q': 'In a data mesh, how do conformed dimensions work across domains?',
         'hint': 'Shared data products.',
         'solution': 'The owning domain (customer) publishes the conformed dimension and key map as a data '
                     'product with a contract (keys, attributes, definitions, freshness, change policy). Other '
                     'domains reference its keys. Federated governance agrees which dimensions are shared and '
                     'their owners.',
         'why': 'Integration still needs shared identity.',
         'alternatives': 'A central team for a few enterprise dimensions.',
         'mistakes': 'Each domain building its own customer.',
         'interview': 'Conformed dimensions become owned, contracted data products.',
         'related': ['advanced-sql-data-modelling/mdm-reference-semantic-layers']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['governance'], 'format': 'Open-ended',
         'q': 'How do you get three business units to agree a conformed product dimension?',
         'hint': 'Ownership, definitions, compromises.',
         'solution': 'Name an owner; collect each unit\'s definitions and needs; agree a core set of conformed '
                     'attributes and keep unit-specific ones as separately named attributes; decide hierarchies; '
                     'publish in the glossary; review changes in governance.',
         'why': 'Agreement on a core is enough for integration.',
         'alternatives': 'Executive mandate, which works faster but builds less buy-in.',
         'mistakes': 'Forcing one unit\'s hierarchy on everyone.',
         'interview': 'Conform the core, name the differences, own the dimension.',
         'related': ['#scenarios']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['keys', 'migration'], 'format': 'Architecture design',
         'q': 'Design the keys for a warehouse that must survive the replacement of every source system within '
              'five years.',
         'hint': 'Never depend on source keys.',
         'solution': 'Surrogate keys for every dimension; persistent, versioned key maps keyed by (source system, '
                     'source key) with validity dates; old and new source keys mapped to the same surrogate during '
                     'migrations; matching rules owned and tested; natural keys kept as attributes.',
         'why': 'The warehouse outlives its sources.',
         'alternatives': 'Hash keys of governed enterprise identifiers, where such identifiers exist.',
         'mistakes': 'Composite source keys as warehouse keys.',
         'interview': 'Surrogates and versioned key maps decouple history from source systems.',
         'related': ['#scenarios']},
    ],
    'mistakes': [
        {'title': 'Source keys as warehouse keys', 'why': 'Source changes break history and integration.',
         'detect': 'Dimension primary keys copied from sources.', 'instead': 'Surrogate keys plus a key map.',
         'caveat': 'Small, stable reference data (ISO codes) may use natural keys.'},
        {'title': 'Regenerating surrogate keys on reload', 'why': 'Facts point to the wrong members.',
         'detect': 'Keys assigned with ROW_NUMBER in each load.', 'instead': 'Persisted key maps.',
         'caveat': 'Deterministic hash keys avoid this by design.'},
        {'title': 'Joining facts to facts', 'why': 'Fan-out and loss of members.',
         'detect': 'Two fact tables in one FROM clause.', 'instead': 'Drill-across.',
         'caveat': 'A dedicated bridge or consolidated fact may be designed for a specific need.'},
        {'title': 'Same names, different meanings', 'why': 'Comparisons look valid but are not.',
         'detect': 'Same attribute name with different value sets or boundaries.',
         'instead': 'One owned definition; rename the others.', 'caveat': 'None.'},
    ],
    'decision': {
        'intro': 'Key and conformance choices.',
        'rows': [
            ('Warehouse join key', 'Surrogate key', 'Stable and independent of sources.'),
            ('Same entity in several sources', 'Key map plus matching rules', 'One identity.'),
            ('Conflicting attributes', 'Documented survivorship', 'Deterministic results.'),
            ('Combining facts', 'Drill-across', 'No fan-out, no lost members.'),
            ('Planning integration', 'Bus matrix', 'Shared dimensions first.'),
            ('Parallel key generation', 'Hash keys with normalised input', 'No central lookup.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'In the lab, which source keys map to customer_key 1?',
             'options': ['CC-01 only', 'CC-01 and LP-9', 'LP-9 and LP-7', 'CC-02 and LP-5'], 'answer': 1,
             'explain': 'Same national ID.', 'topic': 'Lab'},
            {'q': 'A key map is keyed by:',
             'options': ['Surrogate key', '(source system, source key)', 'Email', 'Load date'], 'answer': 1,
             'explain': 'One row per source identity.', 'topic': 'Key map'},
            {'q': 'Drill-across means:',
             'options': ['Joining facts row by row', 'Aggregating each fact and joining on conformed attributes',
                         'Using a snowflake', 'Union of dimensions'], 'answer': 1,
             'explain': 'Each fact at its own grain.', 'topic': 'Drill-across'},
            {'q': 'Which is a weakness of hash keys?',
             'options': ['They need a lookup', 'They cannot match different source keys for one entity by '
                         'themselves', 'They are not deterministic', 'They cannot be indexed'], 'answer': 1,
             'explain': 'Matching is still needed.', 'topic': 'Keys'},
            {'q': 'A survivorship rule decides:',
             'options': ['Which key to use', 'Which source value wins when sources disagree', 'Load order',
                         'Partitioning'], 'answer': 1, 'explain': 'Attribute conflicts.', 'topic': 'Survivorship'},
            {'q': 'The bus matrix rows are:', 'options': ['Dimensions', 'Business processes', 'Source systems',
                                                         'Reports'], 'answer': 1,
             'explain': 'Columns are dimensions.', 'topic': 'Bus matrix'},
        ],
        'assignment': '<p>Add a third source (a deposits system identifying customers by phone number) to the lab: '
                      'extend the matching rule safely, add a deposits fact, update the conformed dimension and '
                      'drill-across, and write tests with known matches and known non-matches. Draw the bus matrix '
                      'for the three processes.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: matching rule 3, dimension and survivorship 2, '
                   'drill-across 2, tests 2, bus matrix 1. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Natural keys are attributes; surrogate keys join.', 'Key maps keep identity stable.',
                  'Conformed = same keys, values and definitions.', 'Survivorship rules are owned and written.',
                  'Drill-across: aggregate each fact, then join.', 'Bus matrix plans conformance.'],
        'terms': [('Natural key', 'Source system identifier.'), ('Surrogate key', 'Warehouse-assigned identifier.'),
                  ('Key map', '(source system, source key) to surrogate key.'),
                  ('Conformed dimension', 'Shared, identical dimension across facts.'),
                  ('Survivorship', 'Rule for which source value wins.'),
                  ('Drill-across', 'Combining facts via conformed attributes.')],
        'configs': [('Unknown member', '-1', 'Missing keys'), ('Not applicable', '-2', 'Inapplicable'),
                    ('Key map PK', '(source_system, source_key)', 'One mapping per source identity'),
                    ('Hash input', 'Normalised business key with system prefix', 'Stable hashes')],
        'practices': ['Persist and back up key maps.', 'Test matching with known pairs.', 'Name conflicting '
                      'definitions differently.', 'Plan with a bus matrix.'],
        'talking': ['Integration is shared identity.', 'Never join fact to fact.', 'Same name is not same meaning.'],
    },
    'references': [
        {'title': 'Kimball Group: Dimensional Modeling Techniques (conformed dimensions, bus matrix, surrogate keys)',
         'url': 'https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/',
         'version': 'Current', 'note': 'Conformance, drill-across and the enterprise bus.'},
        {'title': 'DAMA International: DAMA-DMBOK (Master and Reference Data)',
         'url': 'https://www.dama.org/cpages/body-of-knowledge', 'version': '2nd Edition',
         'note': 'Matching and survivorship in master data management.'},
        {'title': 'SQLite documentation: SELECT (FULL OUTER JOIN)', 'url': 'https://www.sqlite.org/lang_select.html',
         'version': 'SQLite 3.39 and later', 'note': 'Used for drill-across in the lab.'},
        {'title': 'Python documentation: hashlib', 'url': 'https://docs.python.org/3/library/hashlib.html',
         'version': 'Python 3.10', 'note': 'Hash functions used for hash keys.'},
    ],
}
