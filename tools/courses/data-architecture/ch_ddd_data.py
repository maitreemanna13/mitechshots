"""Chapter: domain-driven design for data platforms (Module 7).

Original explanations, examples and diagrams. Tested code: tools/course_code/ddd_data. Meridale Group is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'ddd-for-data',
    'title': 'Domain-Driven Design for Data Platforms',
    'description': 'Use bounded contexts, a shared language, context maps and anti-corruption layers to decide where data boundaries '
                   'and owners belong.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library only). Terms after Eric Evans, Domain-Driven Design.',
    'lab_minutes': 40,
    'prerequisites': ['Data mesh and data contracts (this module). Conformed dimensions (Module 1) helps.'],
    'objectives': [
        'Explain bounded context and ubiquitous language in data terms.',
        'Show why one word can rightly have several definitions, and how to name them.',
        'Find tables that mix contexts and have no clear owner.',
        'Protect a model from a legacy system with an anti-corruption layer.',
        'Use a context map to judge the impact of a change.',
    ],
    'why': '<p>Meridale\'s executive team asked a simple question: how many active customers do we have? Sales said 5, billing said 5, support said 3. It turned out that sales and billing shared only two of their five, so the matching numbers were a coincidence. A meeting agreed on "active anywhere": 8 of 10. No team could use that number for anything.</p>'
           '<p>Domain-driven design was written for software, but its central idea fits data well: a word has a precise meaning only inside a boundary. Draw the boundaries, give each meaning its own name, and translate at the edges. The lab shows the three definitions, a "customer 360" table that speaks for three contexts and is owned by none, a translation layer for legacy codes, and a map that shows where a change in billing will hurt.</p>',
    'roles': ['Data Architect', 'Domain Architect', 'Data Product Owner', 'Analytics Engineer'],
    'outcomes': ['Boundaries that explain ownership.', 'Precise names instead of one overloaded word.', 'Change impact known before a release.'],
    'concepts': {
        'simple': ul(
            '<strong>Domain</strong>: an area of the business, such as sales, billing or support.',
            '<strong>Bounded context</strong>: a boundary inside which every term has one precise meaning and one model.',
            '<strong>Ubiquitous language</strong>: the shared vocabulary of a context, used the same way by business people, code and data.',
            '<strong>Context map</strong>: a picture of contexts and how they depend on each other.',
            '<strong>Anti-corruption layer</strong>: a translation at the edge of a context, so that another model\'s terms do not leak in.'),
        'intermediate': '''
<p><strong>Three correct answers.</strong> Sales counts people who ordered in the last 90 days. Billing counts open accounts that owe money or bought within a year. Support counts people with a ticket in the last 30 days. Each rule is right for its purpose: sales plans promotions, billing chases payments, support plans staff. A single "company definition" would fit none of them.</p>
<p><strong>Name the meanings.</strong> Instead of arguing about "active customer", name the three: recent buyer, billable account, supported customer. Each belongs to its context, has an owner and a definition. A board report can show any of them, under its real name. This is the ubiquitous language at work.</p>
<p><strong>Mixed tables are a symptom.</strong> In the lab, "customer_360" has columns in the language of sales, billing and support. Such tables are useful to read, but when a definition changes nobody knows who should change it. Either give it an owner who reads the three contexts\' products, or split it.</p>''',
        'advanced': '''
<p><strong>Translate at the edge.</strong> The legacy CRM sends "ST=2;CUSTTYP=B1". If those codes are copied into the new sales model, every downstream table learns them, and the legacy system is never really retired. An anti-corruption layer translates them once into the sales language (customer, person) and refuses unknown codes, such as ST=7, instead of passing them on.</p>
<p><strong>Relationships between contexts.</strong> A context map names how each downstream context deals with its upstream. A conformist simply adopts the upstream model. An anti-corruption layer translates it. A published language is a shared, documented format both sides agree on, such as an event schema with a contract. When billing changes its model, the lab shows that sales needs to change only its translation layer, while support and finance reporting, which conform, must change their own models and everything built on them.</p>
<p><strong>Contexts and data products.</strong> A good data product usually sits inside one context and speaks its language. Products that combine contexts are fine, but they are products of their own, with an owner who translates. Conformed dimensions in a warehouse are a deliberate published language for shared things such as calendar and product.</p>''',
        'architect': '''
<p><strong>Find contexts by language, not by organisation chart.</strong> Listen for words that change meaning between groups: customer, order, product, active, revenue. Where a word changes meaning, there is a boundary. Teams often match contexts, but not always; one team may own two contexts, and one context should not be split over two teams.</p>
<p><strong>Use the map to plan change.</strong> Before a large upstream change, the context map shows who conforms and will feel it fully, and who translates and will feel it only at the edge. Critical consumers of unstable upstreams should translate. Consumers of stable, well-designed upstreams can conform and save effort.</p>
<p><strong>Do not force a single enterprise model.</strong> Many data programmes failed by trying to define one model of everything. Agree on a small published language for what must be shared (identifiers, calendar, a few reference lists) and let contexts keep their own models. That is the same lesson as federated governance in the mesh chapter, approached from design.</p>
<p><strong>Keep the glossary alive.</strong> A glossary per context, owned by the context, linked from the catalogue and used in column names. In the lab a simple word check finds mixed tables. On a real platform the same check can run when a table is created.</p>''',
    },
    'diagrams': [
        {'id': 'contexts', 'title': 'One question, three contexts',
         'caption': 'From the lab. Each definition is right inside its boundary. Sales and billing both count 5, but share only P01 and P02.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="dd-t dd-d" class="dg">
<title id="dd-t">Active customer in three bounded contexts</title>
<desc id="dd-d">Sales: ordered in the last 90 days, 5 people. Billing: open account owing money or bought within a year, 5 people. Support: ticket in the last 30 days, 3 people. Only P01 and P02 are active in both sales and billing. Active anywhere gives 8, which no team uses.</desc>
<rect class="dg-acc" x="10" y="15" width="195" height="120" rx="4"/><rect class="dg-acc" x="222" y="15" width="195" height="120" rx="4"/><rect class="dg-acc" x="434" y="15" width="196" height="120" rx="4"/><rect class="dg-warn" x="10" y="150" width="620" height="38" rx="4"/>
<g class="dg-txt"><text x="22" y="40">sales: recent buyer</text><text x="234" y="40">billing: billable</text><text x="446" y="40">support: supported</text><text x="22" y="174">"active anywhere": 8 of 10, a number no team uses</text></g>
<g class="dg-mut"><text x="22" y="66">ordered in 90 days</text><text x="22" y="104">5: P01 P02 P05 P06 P09</text><text x="234" y="66">open account owing money</text><text x="234" y="84">or bought within a year</text><text x="234" y="104">5: P01 P02 P03 P04 P08</text><text x="446" y="66">ticket in 30 days</text><text x="446" y="104">3: P02 P04 P09</text></g></svg>'''},
        {'id': 'map', 'title': 'A context map and the cost of a change',
         'caption': 'From the lab: when billing changes, a translating context changes one layer; conforming contexts change their own models.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="cm-t cm-d" class="dg">
<title id="cm-t">Context map around billing</title>
<desc id="cm-d">Billing is upstream of sales, support and finance reporting. Sales uses an anti-corruption layer and changes only that layer. Support and finance reporting conform and must change their own models. The legacy CRM also feeds sales through an anti-corruption layer. Sales publishes a language that support uses.</desc>
<rect class="dg-box" x="250" y="15" width="140" height="44" rx="4"/><rect class="dg-box" x="10" y="15" width="140" height="44" rx="4"/><rect class="dg-acc" x="10" y="140" width="180" height="54" rx="4"/><rect class="dg-warn" x="230" y="140" width="180" height="54" rx="4"/><rect class="dg-warn" x="450" y="140" width="180" height="54" rx="4"/>
<g class="dg-txt"><text x="262" y="42">billing</text><text x="22" y="42">legacy CRM</text><text x="22" y="164">sales</text><text x="242" y="164">support</text><text x="462" y="164">finance reporting</text></g>
<g class="dg-mut"><text x="22" y="184">translation layer only</text><text x="242" y="184">own model changes</text><text x="462" y="184">own model changes</text><text x="40" y="104">ACL</text><text x="150" y="104">ACL</text><text x="328" y="104">conformist</text><text x="460" y="104">conformist</text><text x="196" y="204">published language</text></g>
<g class="dg-line"><line x1="80" y1="59" x2="80" y2="140"/><line x1="290" y1="59" x2="140" y2="140"/><line x1="320" y1="59" x2="320" y2="140"/><line x1="360" y1="59" x2="520" y2="140"/><line x1="190" y1="167" x2="230" y2="167" stroke-dasharray="4 4"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Compare three correct definitions of one word, find a mixed table, translate legacy codes, and judge a change with a context map.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>contexts.py</code>. Write each definition of "active" as one sentence a manager would accept.',
            '<strong>Run</strong> <code>python ddd_lab.py</code>. Why is "same count, different people" more dangerous than different counts?',
            '<strong>Part 2</strong>: propose an owner for customer_360, or a way to split it.',
            '<strong>Part 3</strong>: add the legacy code ST=4 meaning "blocked". Where do you change it, and where not?',
            '<strong>Part 4</strong>: change support from conformist to anti-corruption layer in the map. What changes in the impact?',
            '<strong>Name the three measures</strong> so that a board report can show all of them without confusion.',
        ],
        'code': [
            tested('contexts.py: definitions, glossary, translation and map', 'ddd_data/contexts.py'),
            tested('ddd_lab.py', 'ddd_data/ddd_lab.py', 'ddd_data/ddd_lab'),
            tested('test_ddd.py', 'ddd_data/test_ddd.py'),
        ],
        'verify': ul('Sales 5, billing 5, support 3; only P01 and P02 in both sales and billing.', 'customer_360 uses the language of all three contexts.', 'Four legacy records translate; ST=7 is refused.', 'A billing change touches one translation layer and two conforming models.'),
        'extend': ul('Check every new table\'s column names against the glossaries when it is created.', 'Draw the context map of your own organisation and mark each relationship.'),
    },
    'scenarios': [
        {'id': 'sc-active', 'title': 'The board\'s active customers', 'industry': 'Retail', 'kind': 'Language', 'context': 'The board asked for one number of active customers.', 'architecture': 'Three departmental reports.', 'volume': 'Illustrative.',
         'problem': 'Three departments gave three numbers.', 'symptoms': ul('Long meetings about which was right.', 'A compromise number nobody used.'), 'impact': 'Decisions were delayed.',
         'investigation': ol('Wrote down each definition and its purpose.', 'Found that each fitted its purpose.'), 'root_cause': 'One word was used for three meanings.', 'mitigation': 'Showed all three with definitions.',
         'solution': 'Three named measures, each owned by its context, in the glossary and the semantic layer. The board report shows the one that fits each question.',
         'steps': ol('List definitions and purposes.', 'Name each meaning.', 'Assign owners.', 'Retire the overloaded word.'), 'code': tested('Three definitions', 'ddd_data/contexts.py'),
         'alternatives': ul('One official definition for external reporting only.'), 'tradeoffs': 'More measures to explain.', 'validation': 'Each department reproduces its number from the named measure.', 'monitoring': 'Use of the old word in new reports.',
         'interview': '"Three right answers to one badly named question."'},
        {'id': 'sc-legacy-codes', 'title': 'The codes that outlived their system', 'industry': 'Telecoms', 'kind': 'Anti-corruption layer', 'context': 'A new customer platform was fed from a legacy CRM.', 'architecture': 'Legacy codes copied into new tables.', 'volume': 'Illustrative.',
         'problem': 'Years after the CRM was replaced, new reports still used its codes.', 'symptoms': ul('Columns such as ST and CUSTTYP in 40 tables.', 'A lookup spreadsheet passed between teams.'), 'impact': 'Every new analyst learned a dead system.',
         'investigation': ol('Traced the codes back to the first load.'), 'root_cause': 'No translation at the edge; the old model leaked into the new one.', 'mitigation': 'Published the lookup as a table.',
         'solution': 'A translation layer converts codes into the new language once. Downstream tables use only the new terms, and unknown codes are refused and reported.',
         'steps': ol('Find legacy terms downstream.', 'Translate at the edge.', 'Refuse unknown codes.', 'Rewrite downstream to the new terms.'), 'code': tested('Translation layer', 'ddd_data/contexts.py'),
         'alternatives': ul('A view that translates, as a first step.'), 'tradeoffs': 'A layer to maintain while the source lives.', 'validation': 'No legacy codes in new tables.', 'monitoring': 'Refused codes per day.',
         'interview': '"The system was switched off. Its language was not."'},
        {'id': 'sc-billing-change', 'title': 'Billing\'s new model', 'industry': 'Utilities', 'kind': 'Context map', 'context': 'Billing split accounts into contracts and payers.', 'architecture': 'Five downstream contexts read billing tables.', 'volume': 'Illustrative.',
         'problem': 'Three downstream teams broke on release day.', 'symptoms': ul('Reports joined on a column that no longer meant the same.'), 'impact': 'Two weeks of fixes.',
         'investigation': ol('Drew the context map afterwards.', 'Found that the broken teams conformed to billing tables, and the unbroken ones translated.'), 'root_cause': 'Critical consumers conformed to an upstream that was about to change.', 'mitigation': 'Temporary views with the old shape.',
         'solution': 'Billing now publishes a documented language (events and a contract). Critical consumers translate at their edge. The context map is reviewed before large releases.',
         'steps': ol('Draw the map.', 'Mark conformists of unstable upstreams.', 'Introduce translation or a published language.', 'Review the map before releases.'), 'code': tested('Change impact from the map', 'ddd_data/contexts.py'),
         'alternatives': ul('Data contracts on billing tables.'), 'tradeoffs': 'Translation layers cost effort.', 'validation': 'Simulate the next billing change.', 'monitoring': 'Conforming consumers per upstream.',
         'interview': '"The map showed who would break before the release did."'},
    ],
    'questions': [
        Q(1, 'E', 'bounded', 'Conceptual', 'What is a bounded context?', 'One meaning inside.', 'A boundary inside which each term has one precise meaning and one model. The same word may mean something else in another context.', 'Precision needs a boundary.', 'None needed.', 'Thinking it is a database or a team.', 'One word, one meaning, inside a boundary.'),
        Q(2, 'E', 'language', 'Multiple choice', 'What is the ubiquitous language of a context?', 'Shared words.', 'The vocabulary that business people, code and data of that context all use in the same way.', 'Misunderstandings start where words differ.', 'None needed.', 'Thinking it must be the same across the company.', 'Say it, code it, name columns with it.', '#concepts',
          options=['A company-wide data dictionary', 'The vocabulary that business people, code and data of that context all use in the same way', 'A programming language', 'The language of the database'], answer=1),
        Q(3, 'E', 'acl', 'Conceptual', 'What does an anti-corruption layer do?', 'At the edge.', 'It translates another model\'s terms into the context\'s own language at the boundary, and refuses what it cannot translate, so that foreign terms do not spread inside.', 'It protects a model from others\' changes and history.', 'None needed.', 'Copying codes and translating later.', 'Translate at the edge.'),
        Q(4, 'E', 'three', 'Conceptual', 'Sales, billing and support each count active customers differently. Which one is wrong?', 'Purpose.', 'None, if each fits its purpose. The mistake is using one word for three meanings. Give each its own name and owner.', 'Definitions serve purposes.', 'None needed.', 'Forcing one definition on all.', 'Name the meanings, do not merge them.', '#lab'),
        Q(5, 'I', 'same-count', 'Scenario', 'Two departments report the same number of active customers. Why might that still be a problem?', 'Same people?', 'The same count can hide different people. In the lab sales and billing both count 5 but share only 2. Compare the members, not only the totals.', 'Equal totals invite false confidence.', 'Show overlaps in a small table.', 'Taking matching totals as proof.', 'Compare who, not how many.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'sales_active(customer_id) and billing_active(customer_id). Return how many are in both, only in sales and only in billing.', 'Full outer join or sets.', "SELECT sum(s.customer_id IS NOT NULL AND b.customer_id IS NOT NULL) AS both_,\n       sum(b.customer_id IS NULL) AS only_sales,\n       sum(s.customer_id IS NULL) AS only_billing\nFROM (SELECT customer_id FROM sales_active\n      UNION SELECT customer_id FROM billing_active) a\nLEFT JOIN sales_active s ON s.customer_id = a.customer_id\nLEFT JOIN billing_active b ON b.customer_id = a.customer_id;", 'Overlap shows whether two definitions are close.', 'EXCEPT and INTERSECT queries.', 'Comparing counts only.', 'Measure the overlap.', '#lab',
          output='For the lab: both 2, only sales 3, only billing 3.'),
        Q(7, 'I', 'coding', 'Coding', 'Write a function that takes a table\'s column names and a glossary {context: set of words} and returns which contexts the table uses.', 'Substring match per context.', "def contexts_in(columns, glossary):\n    found = {}\n    for col in columns:\n        for ctx, words in glossary.items():\n            if any(w in col for w in words):\n                found.setdefault(ctx, []).append(col)\n    return found", 'More than one context hints at unclear ownership.', 'Tag columns in the catalogue instead.', 'Treating shared identifiers such as customer_id as mixing.', 'Words reveal ownership.', '#lab',
          output="contexts_in(['invoice_id', 'open_tickets'], {'billing': {'invoice'}, 'support': {'ticket'}}) returns {'billing': ['invoice_id'], 'support': ['open_tickets']}."),
        Q(8, 'I', 'conformist', 'Conceptual', 'When is it fine for a downstream context to be a conformist?', 'Stable upstream.', 'When the upstream model is stable, well designed and close to what the downstream needs, and the downstream is not critical enough to justify a translation layer. It saves effort, at the cost of feeling every upstream change.', 'Translation has a cost too.', 'Published language from the upstream.', 'Conforming to an upstream that changes often.', 'Conform to the stable, translate the unstable.', '#concepts'),
        Q(9, 'A', 'boundaries', 'Scenario', 'How would you find the bounded contexts of a data platform in an organisation you do not know?', 'Listen to words.', 'Interview groups about their key terms and look for words that change meaning: customer, order, active, revenue. Check reports for differing definitions. Draw boundaries where meanings change, then compare with teams and systems. Validate by asking each group to define its terms.', 'Language reveals boundaries.', 'Event storming workshops.', 'Copying the organisation chart.', 'Where meaning changes, a boundary runs.', '#concepts'),
        Q(10, 'A', 'c360', 'Architecture design', 'A customer 360 table mixes sales, billing and support. Who should own it and how should it be built?', 'Product of its own.', 'Make it a product of its own with an owner who needs it most, such as customer service or marketing. It reads the three contexts\' products through their published interfaces, translates into its own language, and sends errors back to the source owners. It must not be edited by all three.', 'Combination is a context too.', 'Split it into context views and a thin join.', 'Letting each source team add columns.', 'Whoever combines, owns.', '#lab'),
        Q(11, 'A', 'legacy', 'Scenario', 'A legacy system will be replaced in three years. Its codes already appear in 40 tables. What do you do now?', 'Stop the spread.', 'Introduce a translation layer at the edge now, so that new tables use the new language. Rewrite the most used downstream tables to the new terms over time. Refuse unknown codes and report them. When the system is replaced, only the translation changes.', 'Every new table with old codes adds to the cost.', 'A translating view as a first step.', 'Waiting for the replacement.', 'Translate now, retire later.', '#scenarios'),
        Q(12, 'A', 'published', 'Architecture design', 'What is a published language and how does it relate to data contracts?', 'Agreed format.', 'A documented, shared format for exchange between contexts, such as an event schema or a product interface. A data contract is a way to write and enforce it: fields, meaning, quality and change rules.', 'The contract makes the language binding.', 'Conformed dimensions as a published language.', 'Publishing internal tables as the language.', 'Publish a language, enforce it with a contract.', '#concepts'),
        Q(13, 'X', 'enterprise-model', 'Open-ended', 'Your CIO wants one enterprise data model that all systems follow. What do you advise?', 'Small shared core.', 'A single model of everything usually fails: it takes years, fits nobody and breaks with every change. Instead, agree a small published language for what must be shared, such as identifiers, calendar and key reference lists, and let each context model the rest. Use translation at the edges and a glossary per context.', 'Shared core, local models.', 'A conceptual model for communication only.', 'Starting a multi-year modelling programme.', 'Share little, precisely.', '#concepts'),
        Q(14, 'X', 'teams', 'Scenario', 'One context is split across two teams that argue about its model. What do you suggest?', 'One owner per context.', 'Give the context one owner, or split it into two contexts with a clear boundary and an agreed interface between them. A model with two owners drifts apart without anyone deciding.', 'Ownership follows boundaries.', 'A shared owner with a decision rule.', 'Splitting tables between teams without a boundary.', 'One context, one owner.', '#concepts'),
        Q(15, 'X', 'mesh', 'Open-ended', 'How does domain-driven design help a data mesh?', 'Boundaries for products.', 'It gives a method to find domains and their boundaries, so that products sit inside one context and speak its language. Context maps show dependencies between products and their risks. Published languages and translation layers describe how products connect, and the small shared core matches the mesh\'s federated rules.', 'A mesh needs boundaries; DDD finds them.', 'Use team structure only.', 'Creating products that span several contexts without an owner.', 'DDD draws the borders a mesh needs.', '#concepts'),
    ],
    'mistakes': [
        M('One definition for every purpose', 'It looks tidy.', 'A number nobody uses.', 'Name each meaning.', 'Legally required definitions.'),
        M('Copying legacy codes', 'It is quicker.', 'Old terms in new tables for years.', 'Translate at the edge.', 'Temporary staging.'),
        M('Tables with no context', 'Combining is useful.', 'Nobody changes definitions.', 'Give combinations their own owner.', 'Read-only exploration.'),
        M('Conforming to unstable upstreams', 'It is less work.', 'Breaks on their releases.', 'Translate, or ask for a published language.', 'Stable upstreams.')],
    'decision': {'intro': 'How should a downstream context relate to its upstream?', 'rows': [
        ('Stable, well-designed upstream', 'Conform', 'Least effort.'),
        ('Unstable or legacy upstream', 'Anti-corruption layer', 'Change stays at the edge.'),
        ('Many consumers of one upstream', 'Published language with a contract', 'One agreed format.'),
        ('Combination of several contexts', 'A new product with its own owner', 'Someone must translate.'),
        ('Same word, different meanings', 'Separate names in each context', 'No forced merge.')]},
    'assessment': {
        'quiz': [
            Z('Counts', 'How many people were active in both sales and billing?', ['2', '5', '8', '0'], 'Same count, different people.'),
            Z('Anywhere', 'Why was "active anywhere" not useful?', ['No team could use it for its purpose', 'It was too small', 'It was wrong', 'It was secret'], 'It fits no purpose.'),
            Z('Mixed', 'Which table used the language of three contexts?', ['customer_360', 'sales.orders', 'billing.invoices', 'None'], 'Unclear ownership.'),
            Z('ACL', 'What happened to ST=7?', ['It was refused', 'It became lapsed', 'It was copied', 'It became prospect'], 'Unknown codes do not pass.'),
            Z('Map', 'When billing changes, what must sales change?', ['Only its translation layer', 'Its whole model', 'Nothing', 'Billing\'s model'], 'It translates at the edge.'),
            Z('Relationship', 'A critical report depends on an upstream that changes often. How should it relate to it?', ['Through an anti-corruption layer', 'As a conformist', 'By copying its codes', 'By sharing its database'], 'Change then stays at the edge.')],
        'assignment': '<p>Choose a word that causes arguments in an organisation you know. Write each group\'s definition and purpose, build a small dataset, and show the overlap between definitions. Name each meaning and assign an owner. Draw a context map for three contexts, mark each relationship, and describe the impact of one upstream change. Add a translation layer for one legacy or external source.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: definitions and overlap 3, names and owners 2, context map and impact 3, translation layer 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['One word, one meaning, inside a boundary.', 'Name the meanings, do not merge them.', 'Compare who, not only how many.', 'Translate at the edge.', 'Share little, precisely.'],
        'terms': [('Bounded context', 'Boundary of one model and meaning.'), ('Ubiquitous language', 'Shared vocabulary of a context.'), ('Context map', 'Contexts and their relationships.'), ('Anti-corruption layer', 'Translation at the edge.'), ('Conformist', 'Downstream that adopts the upstream model.')],
        'configs': [('Glossary', 'per context, owned by it', 'Linked from the catalogue'), ('Translation', 'at ingestion into the context', 'Refuse unknown codes'), ('Shared core', 'identifiers, calendar, reference lists', 'Published language')],
        'practices': ['Check new tables against glossaries.', 'Review the context map before large releases.', 'Give combined tables an owner.'],
        'talking': ['Three right answers to one badly named question.', 'The system was switched off. Its language was not.', 'The map showed who would break before the release did.']},
    'references': [
        {'title': 'Bounded Context (Martin Fowler)', 'url': 'https://martinfowler.com/bliki/BoundedContext.html', 'version': '2014', 'note': 'A short explanation with a customer example.'},
        {'title': 'Domain-Driven Design Reference (Eric Evans)', 'url': 'https://www.domainlanguage.com/ddd/reference/', 'version': '2015', 'note': 'Definitions of the patterns by their author.'},
        {'title': 'Anti-corruption Layer pattern (Azure Architecture Center)', 'url': 'https://learn.microsoft.com/en-us/azure/architecture/patterns/anti-corruption-layer', 'version': 'current', 'note': 'The pattern in integration terms.'},
        {'title': 'Context mapping (DDD Crew)', 'url': 'https://github.com/ddd-crew/context-mapping', 'version': 'current', 'note': 'The relationship types on one page.'}],
}
