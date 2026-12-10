"""Chapter: Master data, reference data, semantic layers and data marts (Module 1, Advanced SQL and Enterprise
Data Modelling).

Written from general master data management and metrics-layer practice; explanations, SQL, examples and diagrams
are original. Lab code: tools/course_code/mdm, run by tools/test_course_code.py.
"""

CHAPTER = {
    'slug': 'mdm-reference-semantic-layers',
    'title': 'Master Data, Reference Data, Semantic Layers and Data Marts',
    'description': 'Match and merge customer records into golden records, govern reference codes, and define '
                   'metrics once in a semantic layer that feeds reconciled marts.',
    'level': 'E',
    'version': '1.0',
    'updated': '2026-12-10',
    'reviewed': '2026-12-10',
    'versions': 'Standard SQL. Lab tested with Python 3.10 and its bundled SQLite 3.40. The semantic layer in '
                'the lab is a teaching model, not a product.',
    'lab_minutes': 75,
    'prerequisites': [
        'Conformed dimensions and keys (earlier in this module).',
        'Self-joins and correlated subqueries.',
    ],
    'objectives': [
        'Distinguish master data, reference data and transactional data, and who owns each.',
        'Match source records with deterministic rules, cluster them, and avoid false merges.',
        'Apply survivorship rules to build golden records and a crosswalk from source ids to master ids.',
        'Manage reference code sets with mappings and detect unmapped codes.',
        'Define metrics once in a semantic layer, compile them to SQL, and reconcile marts against them.',
    ],
    'why': '<p>Ask three teams how many customers the company has and you will often get three answers. One counts '
           'CRM records, one counts core banking customer numbers, one counts distinct emails. None is wrong in '
           'its own system, but the business has one set of customers. Master data management (MDM) decides which '
           'records are the same real-world entity; reference data management keeps codes such as countries and '
           'currencies consistent; and a semantic layer makes sure "customers" and "revenue" mean the same thing '
           'in every dashboard.</p>'
           '<p>These are the layers that turn a technically correct warehouse into one the business trusts. In '
           'the lab, the same question returns 7 or 5 depending on who writes the SQL, until the metric is defined '
           'once.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Analytics Engineer', 'Data Governance Lead',
              'Principal Data Engineer'],
    'outcomes': [
        'Eight source records from three systems mastered into five golden records with a crosswalk.',
        'A measured false merge avoided: a name-only rule would merge two different people.',
        'A semantic layer whose metrics feed a departmental mart that reconciles to the facts (320 = 320 = 320).',
    ],
    'concepts': {
        'simple': '''
<ul>
<li><strong>Master data:</strong> the core business entities shared across processes: customers, products,
suppliers, employees, locations. Many systems hold copies; MDM produces one trusted version.</li>
<li><strong>Reference data:</strong> controlled lists of codes used to classify other data: countries, currencies,
industry codes, product categories. Small, slow-changing, often from external standards (ISO 3166 for countries,
ISO 4217 for currencies).</li>
<li><strong>Transactional data:</strong> events that reference master and reference data: orders, payments.</li>
</ul>
<p>A <strong>golden record</strong> is the best combined version of one entity, built from all its source records.
A <strong>crosswalk</strong> maps each source record id to its master id, so facts from any system can be joined to
the golden record.</p>
<p>A <strong>semantic layer</strong> is a single place where business metrics (revenue, active customers) and the
dimensions they can be sliced by are defined. Tools and dashboards ask it for a metric instead of writing their own
SQL. A <strong>data mart</strong> is a subject- or department-focused set of tables built for a group of users.</p>''',
        'intermediate': '''
<p><strong>Matching</strong> finds pairs of records that refer to the same entity. Deterministic rules compare
normalised values: lower-cased trimmed email; name with collapsed spaces plus date of birth plus postcode without
spaces. Probabilistic matching scores similarity across many fields and suits messier data, at the cost of
explainability and tuning.</p>
<p><strong>Clustering.</strong> Matches are transitive in effect: if K1 matches R10 and R10 matches W7, all three
are one customer. The lab uses union-find over the matched pairs. Transitivity also spreads mistakes: one bad pair
can join two large clusters, so weak rules are dangerous.</p>
<p><strong>False merges are worse than missed matches.</strong> Merging two people mixes their data, can expose one
person's details to another, and is hard to undo. Missing a match leaves a duplicate that can be fixed later. In the
lab, a name-only rule merges two different Ben Hales; the name, date of birth and postcode rule does not.</p>
<p><strong>Survivorship</strong> picks each golden attribute: from the most trusted source with a value (name, date
of birth), the most recent value (email), or a mapped and validated value (country). Rules are per attribute and
documented.</p>''',
        'advanced': '''
<p><strong>Reference data mapping.</strong> Sources use different code sets for the same thing: the lab's CRM
sends <code>UK</code>, the web sends <code>GBR</code>, core sends <code>GB</code>. A mapping table from (source,
source code) to the enterprise code resolves them; a check lists codes with no mapping (the web's
<code>XX</code>) so a data steward can act, instead of the row silently losing its country.</p>
<p><strong>Semantic layer mechanics.</strong> The lab defines each metric once (expression and description) with
the dimensions it may use, and compiles requests to SQL. Unknown metrics or dimensions are rejected, which also
means no free text reaches the SQL. Real metric layers add joins between models, time grains, filters, access
control and caching.</p>
<p><strong>Ratios must be computed at the query grain.</strong> Revenue per customer is 64 overall (320 / 5), but
10, 90 and 40 by country. Summing or averaging the per-country values gives a wrong total. A semantic layer stores
the numerator and denominator and divides after aggregation; a mart that stores the ratio cannot be rolled up.</p>
<p><strong>Marts from the semantic layer.</strong> Generating the mart from metric definitions, and reconciling its
total to the metric and to the facts, keeps departmental marts consistent. The lab's mart, metric and fact totals
are all 320.</p>''',
        'architect': '''
<p><strong>MDM styles</strong> (the names vary by vendor and author):</p>
<ul>
<li><strong>Registry:</strong> only the crosswalk is central; golden records are assembled at query time. Least
intrusive.</li>
<li><strong>Consolidation:</strong> golden records are built centrally for analytics; sources are unchanged. The
lab is this style.</li>
<li><strong>Coexistence:</strong> golden records are published back to sources, which may still update locally.</li>
<li><strong>Centralised (transaction hub):</strong> master data is created and changed only in the hub.</li>
</ul>
<p>Most analytics programmes start with consolidation, because it does not require changing operational systems.</p>
<p><strong>Ownership.</strong> MDM is a governance programme with technology, not the reverse. Each entity needs a
business owner, stewards who resolve matches and unmapped codes, and agreed rules. Without them, a tool produces
golden records nobody trusts.</p>
<p><strong>Semantic layer placement.</strong> It can live in a BI tool, a transformation tool or a separate
service. The more tools consume it, the more value it gives; one defined in a single dashboard tool does not stop
another team computing "revenue" differently elsewhere. Govern metric changes like code: review, version, test.</p>
<p><strong>Marts.</strong> Prefer marts built on conformed dimensions and shared metric definitions. Independent
marts built straight from sources are quick at first and diverge later.</p>''',
    },
    'diagrams': [
        {
            'id': 'match-merge',
            'title': 'From source records to golden records',
            'caption': 'Eight records from three systems become five masters. The dashed pair is the false merge '
                       'a name-only rule would make.',
            'svg': '''<svg viewBox="0 0 640 240" role="img" aria-labelledby="mm-t mm-d" class="dg">
<title id="mm-t">Matching, clustering and golden records</title>
<desc id="mm-d">K1, R10 and W7 cluster into M1 Asha Rao by email and by name, date of birth and postcode. K2 and R11 cluster into M2 Ben Hale. R12, a different Ben Hale, stays M4. K3 is M3 and W8 is M5.</desc>
<g class="dg-box"><rect x="20" y="20" width="110" height="28" rx="4"/><rect x="20" y="54" width="110" height="28" rx="4"/><rect x="20" y="88" width="110" height="28" rx="4"/><rect x="20" y="130" width="110" height="28" rx="4"/><rect x="20" y="164" width="110" height="28" rx="4"/><rect x="20" y="198" width="110" height="28" rx="4"/></g>
<g class="dg-txt"><text x="30" y="39">K1 core</text><text x="30" y="73">R10 crm</text><text x="30" y="107">W7 web</text><text x="30" y="149">K2 core</text><text x="30" y="183">R11 crm</text><text x="30" y="217">R12 crm</text></g>
<g class="dg-line"><line x1="130" y1="34" x2="250" y2="64"/><line x1="130" y1="68" x2="250" y2="68"/><line x1="130" y1="102" x2="250" y2="72"/><line x1="130" y1="144" x2="250" y2="160"/><line x1="130" y1="178" x2="250" y2="164"/></g>
<line class="dg-line" x1="130" y1="212" x2="250" y2="213"/>
<line class="dg-line" x1="130" y1="212" x2="250" y2="170" stroke-dasharray="4 3"/>
<text class="dg-mut" x="440" y="210">dashed: the false merge</text><text class="dg-mut" x="440" y="226">a name-only rule makes</text>
<rect class="dg-acc" x="250" y="48" width="170" height="40" rx="4"/><text class="dg-txt" x="260" y="73">M1 Asha Rao</text>
<rect class="dg-acc" x="250" y="142" width="170" height="40" rx="4"/><text class="dg-txt" x="260" y="167">M2 Ben Hale (1985)</text>
<rect class="dg-warn" x="250" y="196" width="170" height="34" rx="4"/><text class="dg-txt" x="260" y="218">M4 Ben Hale (1979)</text>
<g class="dg-mut"><text x="440" y="64">email: latest</text><text x="440" y="80">name, dob: core first</text><text x="440" y="158">country: mapped</text><text x="440" y="174">UK, GBR, GB to GB</text></g>
</svg>''',
        },
        {
            'id': 'semantic-layer',
            'title': 'One definition, many consumers',
            'caption': 'Without a semantic layer the lab\'s two teams answer 7 and 5. With it, every consumer gets 5, '
                       'and the mart reconciles to the facts.',
            'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="sl-t sl-d" class="dg">
<title id="sl-t">Semantic layer between data and consumers</title>
<desc id="sl-d">Facts, crosswalk and golden records feed a semantic layer defining revenue, customers and revenue per customer. A dashboard, a notebook and a generated mart all query the semantic layer. Mart total 320 equals metric total 320 equals fact total 320.</desc>
<rect class="dg-box" x="20" y="70" width="150" height="60" rx="4"/><text class="dg-txt" x="95" y="95" text-anchor="middle">facts, crosswalk,</text><text class="dg-txt" x="95" y="113" text-anchor="middle">golden records</text>
<rect class="dg-acc" x="215" y="50" width="215" height="100" rx="4"/><text class="dg-txt" x="320" y="74" text-anchor="middle">semantic layer</text>
<g class="dg-mut"><text x="320" y="96" text-anchor="middle">revenue = SUM(amount)</text><text x="320" y="114" text-anchor="middle">customers = distinct masters</text><text x="320" y="132" text-anchor="middle">dims: country, customer</text></g>
<rect class="dg-box" x="470" y="20" width="150" height="40" rx="4"/><text class="dg-txt" x="545" y="45" text-anchor="middle">dashboard</text>
<rect class="dg-box" x="470" y="80" width="150" height="40" rx="4"/><text class="dg-txt" x="545" y="105" text-anchor="middle">notebook</text>
<rect class="dg-warn" x="470" y="140" width="150" height="40" rx="4"/><text class="dg-txt" x="545" y="165" text-anchor="middle">country mart</text>
<g class="dg-line"><line x1="170" y1="100" x2="215" y2="100"/><line x1="430" y1="100" x2="470" y2="40"/><line x1="430" y1="100" x2="470" y2="100"/><line x1="430" y1="100" x2="470" y2="160"/></g>
<text class="dg-mut" x="20" y="185">Reconciliation: mart 320 = metric 320 = facts 320.</text>
</svg>''',
        },
        {
            'id': 'ratio-grain',
            'title': 'Why ratios are computed at query time',
            'caption': 'Revenue per customer by country from the lab. Adding or averaging the country ratios does '
                       'not give the overall 64.',
            'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="rg-t rg-d" class="dg">
<title id="rg-t">Non-additive ratio</title>
<desc id="rg-d">GB revenue 270 over 3 customers is 90. IE 40 over 1 is 40. Unmapped 10 over 1 is 10. Overall 320 over 5 is 64. The sum of the ratios is 140 and their average is 46.67; neither is 64.</desc>
<g class="dg-txt"><text x="20" y="30">GB</text><text x="20" y="62">IE</text><text x="20" y="94">(unmapped)</text><text x="20" y="134">overall</text></g>
<rect class="dg-box" x="120" y="14" width="270" height="22" rx="3"/><text class="dg-txt" x="130" y="30">270 / 3 = 90</text>
<rect class="dg-box" x="120" y="46" width="120" height="22" rx="3"/><text class="dg-txt" x="130" y="62">40 / 1 = 40</text>
<rect class="dg-box" x="120" y="78" width="60" height="22" rx="3"/><text class="dg-txt" x="190" y="94">10 / 1 = 10</text>
<rect class="dg-acc" x="120" y="118" width="192" height="22" rx="3"/><text class="dg-txt" x="130" y="134">320 / 5 = 64</text>
<text class="dg-mut" x="410" y="62">Sum of ratios: 140</text><text class="dg-mut" x="410" y="80">Average of ratios: 46.67</text><text class="dg-mut" x="410" y="98">Correct overall: 64</text>
</svg>''',
        },
    ],
    'lab': {
        'goal': 'Master customer records from three systems into golden records with a crosswalk, map reference '
                'codes, and serve metrics from a small semantic layer that generates a reconciled mart.',
        'setup': '<p>Python 3.9 or later; nothing to install. All SQL is in <code>mdm_lab.py</code>. Every person, '
                 'email address and postcode is invented.</p>',
        'steps': [
            '<strong>Read SOURCE_RECORDS.</strong> Note the formatting differences (case, spaces), the missing '
            'values on web records, and the two different people called Ben Hale.',
            '<strong>Read MATCH_RULES and SURVIVE.</strong> Two deterministic rules; per-attribute survivorship.',
            '<strong>Run it.</strong> <code>python mdm_lab.py</code>. Read the matched pairs, the crosswalk and the '
            'name-only comparison.',
            '<strong>Golden records and reference data.</strong> Check which source supplied each attribute; find '
            'the unmapped code.',
            '<strong>Semantic layer.</strong> Compare the two teams\' answers with the metric; read the compiled SQL '
            'and the rejected dimension.',
            '<strong>Reconcile.</strong> Mart, metric and fact totals agree; all four checks are 0.',
            '<strong>Run the tests.</strong> <code>python -m unittest test_mdm.py</code>.',
        ],
        'code': [
            {'title': 'mdm_lab.py', 'lang': 'python', 'status': 'tested', 'file': 'mdm/mdm_lab.py',
             'output': 'mdm/mdm_lab'},
            {'title': 'test_mdm.py', 'lang': 'python', 'status': 'tested', 'file': 'mdm/test_mdm.py'},
        ],
        'verify': '''<ul>
<li>Crosswalk: M1 = K1, R10, W7; M2 = K2, R11; M3 = K3; M4 = R12; M5 = W8. Name-only would give 4 masters.</li>
<li>M1 golden record: Asha Rao, 1990-04-12, LS1 4AB, asha@example.com, GB, from 3 sources.</li>
<li>Unmapped codes: web XX, 1 record.</li>
<li>Team A 7, team B 5, semantic layer 5. By country: (unmapped) 10, GB 270, IE 40.</li>
<li>Reconciliation (320, 320, 320); all checks 0.</li>
</ul>''',
        'extend': '''<ul>
<li>Add a record that shares Asha's email but has a different date of birth. What should happen? Add a rule that
sends such conflicts to a steward queue instead of merging.</li>
<li>Add a <code>segment</code> dimension to the semantic layer, sourced from the golden record.</li>
<li>Replace the hard-coded source priority in SURVIVE with a survivorship table, so stewards can change it without
editing SQL.</li>
</ul>''',
    },
    'scenarios': [
        {
            'id': 'sc-customer-count',
            'title': 'Three customer counts at a board meeting',
            'industry': 'Banking',
            'kind': 'Governance',
            'context': 'A retail bank\'s board pack showed different customer counts from retail, cards and '
                       'digital teams.',
            'architecture': 'Each team counted from its own system: core banking, card platform, online banking '
                            'registrations.',
            'volume': 'Illustrative: millions of customers, many holding several products.',
            'problem': 'No agreed definition of a customer, and no shared identity across systems.',
            'symptoms': '<ul><li>Counts differ by more than the number of single-product customers could explain.'
                        '</li></ul>',
            'impact': 'Loss of trust in reported figures; time spent reconciling.',
            'investigation': '<ol><li>Profile overlaps between systems.</li><li>Collect each team\'s definition.'
                             '</li></ol>',
            'root_cause': 'Counting source records instead of mastered customers; definitions in many places.',
            'mitigation': 'Footnote each figure with its definition.',
            'solution': 'Consolidation-style MDM for customers with a crosswalk; one "customers" metric in the '
                        'semantic layer; board pack built from it.',
            'steps': '<ol><li>Agree match rules with the business owner.</li><li>Build crosswalk and golden records.'
                     '</li><li>Define the metric.</li><li>Retire team-specific counts.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Customers counted through the crosswalk',
                     'src': '''SELECT COUNT(DISTINCT x.master_id) AS customers
FROM product_holding h
JOIN xwalk x ON x.source_system = h.source_system AND x.source_id = h.customer_ref
WHERE h.status = 'Active';'''},
            'alternatives': '<ul><li>Count one system only and state it.</li></ul>',
            'tradeoffs': 'MDM needs stewards and agreed rules; it ends the recurring argument.',
            'validation': 'All teams reproduce the same count from the metric.',
            'monitoring': 'Match rates and steward queue size.',
            'interview': '"Teams were counting source records. We mastered customers with a crosswalk and defined '
                         'one customers metric used by every report."',
        },
        {
            'id': 'sc-false-merge',
            'title': 'Two customers merged by a fuzzy rule',
            'industry': 'Insurance',
            'kind': 'Data quality and privacy incident',
            'context': 'An insurer added a name similarity rule to raise its match rate.',
            'architecture': 'MDM hub publishing golden records to a customer portal.',
            'volume': 'Illustrative: hundreds of thousands of policyholders.',
            'problem': 'A policyholder saw another person\'s policy in the portal.',
            'symptoms': '<ul><li>Clusters with conflicting dates of birth.</li></ul>',
            'impact': 'A personal data incident and loss of trust.',
            'investigation': '<ol><li>Find clusters with conflicting identifying attributes.</li><li>Trace them to the '
                             'new rule.</li></ol>',
            'root_cause': 'A weak rule plus transitive clustering created false merges.',
            'mitigation': 'Disable the rule; split affected clusters.',
            'solution': 'Require a strong identifier or several agreeing attributes; block merges with conflicting '
                        'dates of birth; route borderline matches to stewards; test rules against labelled pairs.',
            'steps': '<ol><li>Add conflict checks.</li><li>Create the steward queue.</li><li>Measure precision on a '
                     'labelled sample before enabling a rule.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Clusters with conflicting dates of birth',
                     'src': '''SELECT x.master_id
FROM xwalk x JOIN src_customer s USING (source_id)
WHERE s.dob IS NOT NULL
GROUP BY x.master_id
HAVING COUNT(DISTINCT s.dob) > 1;'''},
            'alternatives': '<ul><li>Probabilistic matching with a conservative threshold.</li></ul>',
            'tradeoffs': 'Lower match rate; far lower risk.',
            'validation': 'No conflicting clusters; precision measured above the agreed level.',
            'monitoring': 'Conflict check on every run.',
            'interview': '"A fuzzy name rule merged two people. We made merges require agreeing strong attributes, '
                         'blocked conflicts and sent borderline cases to stewards."',
        },
        {
            'id': 'sc-ratio-mart',
            'title': 'A mart that could not be rolled up',
            'industry': 'Retail',
            'kind': 'Design defect',
            'context': 'A regional mart stored average basket value per store per day.',
            'architecture': 'Mart table with precomputed ratios; dashboards averaged them by region.',
            'volume': 'Illustrative: hundreds of stores.',
            'problem': 'Regional average basket values disagreed with finance.',
            'symptoms': '<ul><li>Small stores weigh as much as large ones in the average.</li></ul>',
            'impact': 'Wrong conclusions about regional performance.',
            'investigation': '<ol><li>Recompute from sales and basket counts.</li></ol>',
            'root_cause': 'A ratio stored at one grain and averaged at another.',
            'mitigation': 'Recompute regional figures from components.',
            'solution': 'Store numerator and denominator in the mart; define the ratio in the semantic layer so it '
                        'is computed after aggregation.',
            'steps': '<ol><li>Add sales and basket counts.</li><li>Define the metric.</li><li>Remove the stored '
                     'ratio.</li></ol>',
            'code': {'lang': 'sql', 'status': 'illustrative', 'title': 'Ratio computed after aggregation',
                     'src': '''SELECT region,
       SUM(sales_amount) * 1.0 / SUM(basket_count) AS avg_basket_value
FROM mart_store_day
GROUP BY region;'''},
            'alternatives': '<ul><li>Weighted average of stored ratios (equivalent, easier to get wrong).</li></ul>',
            'tradeoffs': 'Two columns instead of one.',
            'validation': 'Regional values match finance.',
            'monitoring': 'Metric definitions reviewed for non-additive measures.',
            'interview': '"They averaged stored ratios. We stored the components and let the semantic layer divide '
                         'after aggregation."',
        },
    ],
    'questions': [
        {'id': 'q1', 'level': 'Easy', 'tags': ['definitions'], 'format': 'Conceptual',
         'q': 'Distinguish master data, reference data and transactional data with an example of each.',
         'hint': 'Entities, codes, events.',
         'solution': 'Master data: shared business entities such as customers. Reference data: controlled code '
                     'lists such as countries. Transactional data: events such as payments that refer to both.',
         'why': 'They need different ownership and change processes.', 'alternatives': 'Some add metadata as a '
                                                                                      'fourth class.',
         'mistakes': 'Treating reference data as free text.', 'interview': 'Entities, codes, events.',
         'related': ['#concepts']},
        {'id': 'q2', 'level': 'Easy', 'tags': ['crosswalk'], 'format': 'Multiple choice',
         'q': 'What does a crosswalk table hold?',
         'options': ['Golden attributes', 'Source record id to master id', 'Metric definitions', 'Country names'],
         'answer': 1, 'hint': 'Mapping.', 'solution': 'It maps every source id to its master id.',
         'why': 'Facts from any system can then join golden records.', 'alternatives': 'Same-as links in Data '
                                                                                      'Vault.',
         'mistakes': 'Overwriting source ids with master ids in sources.', 'interview': 'Source id to master id.',
         'related': ['#lab']},
        {'id': 'q3', 'level': 'Easy', 'tags': ['matching'], 'format': 'Conceptual',
         'q': 'Why is a false merge usually worse than a missed match?',
         'hint': 'Undoing and privacy.',
         'solution': 'A false merge mixes two entities\' data, can expose one person\'s information to another and '
                     'is hard to undo; a missed match leaves a duplicate that can be merged later.',
         'why': 'Harm is asymmetric.', 'alternatives': 'Steward review for borderline cases.',
         'mistakes': 'Optimising only for match rate.', 'interview': 'Prefer precision over recall for merges.',
         'related': ['#scenarios']},
        {'id': 'q4', 'level': 'Easy', 'tags': ['semantic-layer'], 'format': 'Conceptual',
         'q': 'What problem does a semantic layer solve?',
         'hint': 'Teams A and B in the lab.',
         'solution': 'It defines each metric and its allowed dimensions once, so every consumer gets the same '
                     'number for the same question.',
         'why': 'Hand-written SQL diverges.', 'alternatives': 'Certified datasets per subject.',
         'mistakes': 'A semantic layer used by only one tool.', 'interview': 'Define metrics once, consume '
                                                                             'everywhere.',
         'related': ['#diagrams']},
        {'id': 'q5', 'level': 'Intermediate', 'tags': ['crosswalk'], 'format': 'SQL',
         'q': 'Using the lab, list masters built from more than one source record, with the record count and the '
              'sources involved.',
         'hint': 'Group the crosswalk.',
         'solution': '''SELECT x.master_id, COUNT(*) AS source_records,
       group_concat(DISTINCT s.source) AS sources
FROM xwalk x JOIN src_customer s USING (source_id)
GROUP BY x.master_id
HAVING COUNT(*) > 1
ORDER BY x.master_id;''',
         'output': '''master_id  source_records  sources
---------  --------------  ------------
M1         3               core,crm,web
M2         2               core,crm''',
         'why': 'Only Asha and the 1985 Ben Hale appear in several systems.',
         'alternatives': 'STRING_AGG in PostgreSQL or SQL Server.',
         'mistakes': 'Assuming group_concat order; it is not guaranteed without an ordered subquery.',
         'interview': 'Cluster sizes show where matching happened.', 'related': ['#lab']},
        {'id': 'q6', 'level': 'Intermediate', 'tags': ['golden-record'], 'format': 'SQL',
         'q': 'Show revenue per golden customer, joining transactions recorded against any source id.',
         'hint': 'Through the crosswalk.',
         'solution': '''SELECT g.master_id, g.name, SUM(f.amount) AS revenue
FROM fact_txn f
JOIN xwalk x ON x.source_id = f.source_id
JOIN golden_customer g ON g.master_id = x.master_id
GROUP BY g.master_id, g.name
ORDER BY revenue DESC, g.master_id;''',
         'output': '''master_id  name       revenue
---------  ---------  -------
M1         Asha Rao   180
M2         Ben Hale   70
M3         Chen Li    40
M4         Ben Hale   20
M5         Dana Kerr  10''',
         'why': 'Asha\'s three transactions came from three systems and now add up to 180.',
         'alternatives': 'Store master_id on facts at load time.',
         'mistakes': 'Grouping by name, which merges the two Ben Hales.', 'interview': 'Join facts via the '
                                                                                     'crosswalk; group by master id.',
         'related': ['advanced-sql-data-modelling/conformed-dimensions-keys']},
        {'id': 'q7', 'level': 'Intermediate', 'tags': ['reference-data'], 'format': 'Debugging',
         'q': 'Revenue by country is lower than total revenue. What is the likely reference data cause, and how '
              'do you find it?',
         'hint': 'Unmapped codes.',
         'solution': 'Some source codes have no mapping (the lab\'s XX), so their rows have no country and are '
                     'dropped by an inner join or filtered out. List (source, code) pairs with no mapping and route '
                     'them to a steward; show them as "(unmapped)" in reports.',
         'why': 'Silent loss hides the problem.', 'alternatives': 'Reject records at ingestion.',
         'mistakes': 'Mapping unknown codes to a real country by guess.', 'interview': 'Detect and show unmapped '
                                                                                      'codes.',
         'related': ['#lab']},
        {'id': 'q8', 'level': 'Intermediate', 'tags': ['survivorship'], 'format': 'Scenario',
         'q': 'Choose survivorship rules for name, email and date of birth across core banking, CRM and a web form.',
         'hint': 'Trust versus recency.',
         'solution': 'Name and date of birth: most trusted source with a value (core, which verifies identity). '
                     'Email: most recently updated non-empty value, as customers update it online. Document each '
                     'rule and let stewards override.',
         'why': 'Different attributes are best maintained in different systems.',
         'alternatives': 'Most complete record wins (simpler, coarser).', 'mistakes': 'One rule for all '
                                                                                      'attributes.',
         'interview': 'Survivorship per attribute.', 'related': ['#concepts']},
        {'id': 'q9', 'level': 'Advanced', 'tags': ['ratios'], 'format': 'Debugging',
         'q': 'A dashboard averages per-country revenue per customer and shows 46.67; finance says 64. Who is right?',
         'hint': 'Compute after aggregation.',
         'solution': 'Finance: 320 revenue over 5 customers is 64. Averaging ratios weights each country equally. '
                     'Define the ratio in the semantic layer as SUM(amount) / COUNT(DISTINCT master_id) at the query '
                     'grain.',
         'why': 'Ratios are not additive.', 'alternatives': 'Weighted average by customers.',
         'mistakes': 'Storing ratios in marts.', 'interview': 'Store components; divide last.',
         'related': ['#diagrams']},
        {'id': 'q10', 'level': 'Advanced', 'tags': ['mdm-style'], 'format': 'Technology selection',
         'q': 'Registry, consolidation, coexistence or centralised MDM for an analytics programme that cannot change '
              'operational systems this year?',
         'hint': 'Who changes what.',
         'solution': 'Consolidation: build golden records and a crosswalk centrally for analytics without changing '
                     'sources. Move towards coexistence later if operational systems need the golden data.',
         'why': 'It delivers value without operational change.', 'alternatives': 'Registry if only linking is '
                                                                                 'needed.',
         'mistakes': 'Starting with a centralised hub that requires rewiring every system.',
         'interview': 'Consolidation first.', 'related': ['#concepts']},
        {'id': 'q11', 'level': 'Advanced', 'tags': ['semantic-layer'], 'format': 'Architecture design',
         'q': 'How should changes to a metric definition be governed?',
         'hint': 'Like code.',
         'solution': 'Version metric definitions in source control; review changes with the metric owner; run '
                     'tests comparing old and new results; publish change notes; keep the old definition available '
                     'for reproducing past reports where required.',
         'why': 'A metric change changes every report that uses it.', 'alternatives': 'New metric name for a new '
                                                                                      'meaning.',
         'mistakes': 'Editing a definition in a BI tool without review.', 'interview': 'Metrics as code.',
         'related': ['#scenarios']},
        {'id': 'q12', 'level': 'Advanced', 'tags': ['security'], 'format': 'Debugging',
         'q': 'The semantic layer lets users pass a dimension name that is concatenated into SQL. What is the risk '
              'and the fix?',
         'hint': 'The lab rejects unknown names.',
         'solution': 'SQL injection and access to undefined data. Accept only names that exist in the model and '
                     'generate SQL from the stored definitions; never insert user text into SQL.',
         'why': 'Allow-lists remove the injection path.', 'alternatives': 'Parameterised filters for values.',
         'mistakes': 'Escaping user text instead of validating names.', 'interview': 'Allow-list names; generate '
                                                                                     'SQL from definitions.',
         'related': ['#lab']},
        {'id': 'q13', 'level': 'Expert', 'tags': ['governance'], 'format': 'Architecture design',
         'q': 'Design the operating model for customer MDM in a bank.',
         'hint': 'People, process, technology.',
         'solution': 'Business owner for the customer entity; stewards per domain; documented match and '
                     'survivorship rules approved by the owner; a steward queue for conflicts and unmapped codes with '
                     'service levels; precision measured on labelled samples before rule changes; privacy review of '
                     'merges; crosswalk published as a governed dataset; quality metrics reported monthly.',
         'why': 'MDM fails without ownership.', 'alternatives': 'Federated stewardship by product line.',
         'mistakes': 'Buying a tool first.', 'interview': 'Owner, stewards, rules, queue, metrics.',
         'related': ['#scenarios']},
        {'id': 'q14', 'level': 'Expert', 'tags': ['marts'], 'format': 'Technology selection',
         'q': 'Dependent or independent data marts?',
         'hint': 'Conformance.',
         'solution': 'Dependent marts, built on conformed dimensions, mastered keys and shared metrics, stay '
                     'consistent. Independent marts built from sources are faster at first but each re-implements '
                     'matching and definitions and they diverge. Use independent marts only for short-lived or '
                     'isolated needs.',
         'why': 'Consistency across departments.', 'alternatives': 'A single wide semantic model with no marts.',
         'mistakes': 'Many independent marts with their own customer logic.', 'interview': 'Marts depend on '
                                                                                           'conformed foundations.',
         'related': ['advanced-sql-data-modelling/dimensional-modelling-grain']},
        {'id': 'q15', 'level': 'Expert', 'tags': ['matching'], 'format': 'Open-ended',
         'q': 'When would you move from deterministic to probabilistic matching?',
         'hint': 'Data quality and volume.',
         'solution': 'When deterministic rules miss many true matches because data is inconsistent (typos, '
                     'missing identifiers), and the volume makes manual review impossible. Keep deterministic rules '
                     'for strong identifiers, use probabilistic scores with conservative thresholds, send the middle '
                     'band to stewards, and measure precision and recall on labelled pairs.',
         'why': 'Balance coverage against explainability and risk.', 'alternatives': 'Improve data capture at '
                                                                                   'source.',
         'mistakes': 'Lowering thresholds to raise match rate.', 'interview': 'Deterministic first; probabilistic '
                                                                              'with thresholds and review.',
         'related': ['#concepts']},
    ],
    'mistakes': [
        {'title': 'Counting source records as entities', 'why': 'Duplicates across systems inflate counts.',
         'detect': 'Team counts differ.', 'instead': 'Count master ids via the crosswalk.', 'caveat': 'None.'},
        {'title': 'Weak match rules', 'why': 'False merges spread through clustering.',
         'detect': 'Clusters with conflicting identifying attributes.', 'instead': 'Strong or combined '
                                                                                   'attributes; steward review.',
         'caveat': 'None.'},
        {'title': 'Silently dropping unmapped codes', 'why': 'Totals by code fall short.',
         'detect': 'Sum by code below total.', 'instead': 'Unmapped report and "(unmapped)" bucket.',
         'caveat': 'None.'},
        {'title': 'Stored ratios in marts', 'why': 'Wrong when rolled up.', 'detect': 'Averages of averages.',
         'instead': 'Store components; compute at query grain.', 'caveat': 'Fine for display-only tables.'},
        {'title': 'Metrics defined per dashboard', 'why': 'Numbers diverge.', 'detect': 'Same metric, different '
                                                                                       'values.',
         'instead': 'Semantic layer.', 'caveat': 'Exploratory analysis may define its own, labelled.'},
    ],
    'decision': {
        'intro': 'Choose the mechanism by the inconsistency you need to remove.',
        'rows': [
            ('Same entity in many systems', 'MDM with crosswalk', 'One identity.'),
            ('Different codes for the same thing', 'Reference data mapping', 'One code set.'),
            ('Different numbers for the same metric', 'Semantic layer', 'One definition.'),
            ('Department needs fast, focused data', 'Dependent mart', 'Built on shared foundations.'),
            ('Borderline matches', 'Steward queue', 'Human decision, recorded.'),
        ],
    },
    'assessment': {
        'quiz': [
            {'q': 'How many masters does the lab produce from 8 records?', 'options': ['4', '5', '7', '8'],
             'answer': 1, 'explain': 'Two clusters of 3 and 2 plus three singletons.', 'topic': 'Matching'},
            {'q': 'Why does a name-only rule fail in the lab?',
             'options': ['Case differences', 'Two different people share a name', 'Missing emails',
                         'Postcode format'], 'answer': 1, 'explain': 'It merges R12 with K2 and R11.',
             'topic': 'Matching'},
            {'q': 'Which source code has no mapping?', 'options': ['UK', 'GBR', 'XX', 'IE'], 'answer': 2,
             'explain': 'The web\'s XX.', 'topic': 'Reference data'},
            {'q': 'Team A counts 7 customers because it counts:', 'options': ['Masters', 'Source ids',
                                                                              'Countries', 'Emails'],
             'answer': 1, 'explain': 'Distinct source ids.', 'topic': 'Semantic layer'},
            {'q': 'Overall revenue per customer in the lab is:', 'options': ['46.67', '64', '90', '140'],
             'answer': 1, 'explain': '320 / 5.', 'topic': 'Ratios'},
            {'q': 'A semantic layer should reject:', 'options': ['Known metrics', 'Undefined dimensions',
                                                                 'Grouping', 'Filters'],
             'answer': 1, 'explain': 'Only defined names are compiled.', 'topic': 'Semantic layer'},
        ],
        'assignment': '<p>Master product records from two suppliers and an internal catalogue (at least ten '
                      'records with formatting differences and one same-name, different-product trap). Map their '
                      'category codes to an enterprise list, define three metrics including one ratio in a semantic '
                      'layer, generate a category mart and reconcile it to the facts.</p>',
        'scoring': '<p>Quiz: one point each (6). Assignment: matching without false merges 3, survivorship 2, '
                   'reference mapping 1, semantic layer 2, reconciliation 2. Pass: 4 of 6 and 7 of 10.</p>',
        'pass_mark': 4,
    },
    'revision': {
        'notes': ['Master, reference and transactional data differ in ownership and change.', 'Normalise, match, '
                  'cluster, survive.', 'Avoid false merges; route borderline cases to stewards.', 'Crosswalk maps '
                  'source ids to master ids.', 'Map reference codes; report unmapped ones.', 'Define metrics once; '
                  'compute ratios at query grain.', 'Reconcile marts to metrics and facts.'],
        'terms': [('Golden record', 'Best combined version of an entity.'), ('Crosswalk', 'Source id to master id '
                  'mapping.'), ('Survivorship', 'Rules choosing each golden attribute.'), ('Data steward', 'Person '
                  'who resolves data issues for a domain.'), ('Semantic layer', 'Central metric and dimension '
                  'definitions.'), ('Dependent mart', 'Mart built on shared conformed foundations.')],
        'configs': [('Match rule', 'Normalised email; name + dob + postcode', 'Deterministic matching'),
                    ('Source priority', 'core, crm, web', 'Survivorship'),
                    ('Country code set', 'ISO 3166-1 alpha-2', 'Reference data'),
                    ('Unmapped bucket', '(unmapped)', 'Reports')],
        'practices': ['Measure match precision on labelled pairs.', 'Block merges with conflicting identifiers.',
                      'Version metric definitions.', 'Generate marts from metric definitions.'],
        'talking': ['MDM is governance with technology.', 'Precision before recall for merges.', 'One metric '
                    'definition, many consumers.'],
    },
    'references': [
        {'title': 'ISO 3166 Country codes', 'url': 'https://www.iso.org/iso-3166-country-codes.html',
         'version': 'Current', 'note': 'The standard behind the lab\'s enterprise country codes.'},
        {'title': 'dbt documentation: dbt Semantic Layer',
         'url': 'https://docs.getdbt.com/docs/use-dbt-semantic-layer/dbt-sl', 'version': 'Current',
         'note': 'One implementation of centrally defined metrics.'},
        {'title': 'DAMA International: Body of Knowledge', 'url': 'https://www.dama.org/cpages/body-of-knowledge',
         'version': 'DAMA-DMBOK2', 'note': 'Reference and master data management as knowledge areas.'},
        {'title': 'Kimball Group: Dimensional Modeling Techniques (conformed dimensions, bus architecture)',
         'url': 'https://www.kimballgroup.com/data-warehouse-business-intelligence-resources/kimball-techniques/dimensional-modeling-techniques/',
         'version': 'Current', 'note': 'Dependent marts on conformed dimensions.'},
    ],
}
