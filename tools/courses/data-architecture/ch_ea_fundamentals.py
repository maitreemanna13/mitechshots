"""Chapter: enterprise architecture fundamentals and the BDAT domains (Module 6).

Original explanations, examples and diagrams. Tested code: tools/course_code/ea_landscape. Northmoor Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'enterprise-architecture-fundamentals',
    'title': 'Enterprise Architecture Fundamentals and the BDAT Domains',
    'description': 'Link business, data, application and technology in one queryable model, and use it to answer impact, ownership '
                   'and duplication questions.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 with SQLite (standard library only). Terms follow the TOGAF Standard, 10th Edition.',
    'lab_minutes': 40,
    'prerequisites': ['Module 5, especially the roles and the conceptual, logical and physical chapters. Recursive CTEs help.'],
    'objectives': [
        'Explain what enterprise architecture is for, without naming a framework.',
        'Describe the four BDAT domains and how they depend on each other.',
        'Trace a technology change up to the business activities it affects.',
        'Find data held by several applications, and data held by none.',
        'Judge when an enterprise model is worth keeping.',
    ],
    'why': '<p>A database version loses vendor support. The infrastructure team knows which servers run it. The question that matters is different: which parts of the bank stop working, '
           'and who must be told? Answering it takes a chain from technology to applications, to data, to business activities. In most companies the links of '
           'that chain are in different heads.</p>'
           '<p>Enterprise architecture keeps the chain in one place. This module follows Northmoor, a fictional bank that operates in the UK and Poland, from here to '
           'a full case study. You start by building its landscape as a small database and asking it the questions a chief information officer asks.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Solution Architect', 'Senior Data Engineer'],
    'outcomes': ['A four-layer landscape you can query.', 'Impact analysis from technology to business.', 'A clear argument for a small, maintained model.'],
    'concepts': {
        'simple': ul(
            '<strong>Enterprise</strong>: any group of organisations with common goals. It can be a whole bank, one division or a joint programme.',
            '<strong>Enterprise architecture (EA)</strong>: how the parts of that enterprise fit together, where they should go, and the rules for getting there.',
            '<strong>Business architecture</strong>: what the enterprise does, for whom, and how it is organised.',
            '<strong>Data architecture</strong>: the data it needs, its meaning, structure, ownership and movement.',
            '<strong>Application architecture</strong>: the systems that create and use that data.',
            '<strong>Technology architecture</strong>: the platforms those systems run on. Together the four are called <strong>BDAT</strong>.'),
        'intermediate': '''
<p><strong>The domains form a chain of needs.</strong> "Report liquidity" needs the liquidity position. That is held in a workbook, which reads the treasury application and two core banking systems, and sits on a file share. Follow the chain down to
learn what a business activity depends on. Follow it up to learn who suffers when something fails.</p>
<p><strong>The lab asks both ways.</strong> Oracle 11 looks like a technical matter. The query shows that it supports Poland's core system and the loan system, and through them all four business activities in the
model. The file share affects only one, but that one is a report to the regulator.</p>
<p><strong>Gaps are as useful as links.</strong> The model contains complaint data, and no application holds it. Either the model is incomplete, or complaints are kept in somebody's mailbox. Both answers are worth knowing.</p>''',
        'advanced': '''
<p><strong>Data is the layer where applications meet.</strong> Customer is held by three applications. At model level that is one line. At row level the lab finds nine records for four known people, one record that cannot be matched at all, and two people
with conflicting e-mail addresses. This is why a data architect belongs in the EA conversation: the cost of a messy application landscape shows up in the data.</p>
<p><strong>Choose the grain with care.</strong> The model holds "core PL", not its 900 tables. Detailed lineage belongs in a catalogue that reads it automatically. The EA model stores what people decide about: systems, owners, life cycle and the important dependencies.</p>
<p><strong>Give each fact a source.</strong> Applications come from the service register, technology from the asset inventory, data from the catalogue. The EA model joins them. If architects type everything by hand, it is out of date before they finish.</p>''',
        'architect': '''
<p><strong>EA exists to improve decisions.</strong> Test any EA work with one question: which decision will be better because of this? Good candidates are which systems to retire, where to invest, what a merger will cost, and which change to do first. "A complete repository" is
not a decision.</p>
<p><strong>TOGAF is one option.</strong> It offers a method (the ADM), a content framework and advice on running an architecture function. It is widely known, so it gives people shared words. It does not tell you which database to choose, and it expects you to tailor it. The rest
of this module shows how much to keep.</p>
<p><strong>Use separate levels of ambition.</strong> The TOGAF Standard separates strategic, segment and capability architectures. A strategic view covers the whole bank thinly. A segment covers one area, such as risk and finance. A capability architecture is detailed enough to build from. Most data
platform work lives in the last two, and should be able to point to the first.</p>
<p><strong>Keep it small enough to be true.</strong> A hundred applications with owners, dates and correct links beat a thousand objects that nobody trusts.</p>''',
    },
    'diagrams': [
        {'id': 'chain', 'title': 'One chain through the four domains',
         'caption': 'From the lab, simplified: the workbook also reads the treasury application. Read upwards for impact, and downwards for dependencies.',
         'svg': '''<svg viewBox="0 0 640 240" role="img" aria-labelledby="ec-t ec-d" class="dg">
<title id="ec-t">Business, data, application and technology</title>
<desc id="ec-d">Business: report liquidity needs the data liquidity position, held by the application liquidity workbook, which reads core UK and core PL and sits on a file share. Core PL runs on Oracle 11 and core UK on the mainframe.</desc>
<g class="dg-txt"><text x="10" y="32">business</text><text x="10" y="92">data</text><text x="10" y="152">application</text><text x="10" y="212">technology</text></g>
<rect class="dg-acc" x="300" y="10" width="160" height="38" rx="4"/><rect class="dg-acc" x="300" y="70" width="160" height="38" rx="4"/><g class="dg-box"><rect x="120" y="130" width="140" height="38" rx="4"/><rect x="300" y="130" width="160" height="38" rx="4"/><rect x="490" y="130" width="140" height="38" rx="4"/><rect x="120" y="190" width="140" height="38" rx="4"/><rect x="300" y="190" width="160" height="38" rx="4"/></g><rect class="dg-warn" x="490" y="190" width="140" height="38" rx="4"/>
<g class="dg-txt"><text x="312" y="34">report liquidity</text><text x="312" y="94">liquidity position</text><text x="132" y="154">core UK</text><text x="312" y="154">liquidity workbook</text><text x="502" y="154">core PL</text><text x="132" y="214">mainframe</text><text x="312" y="214">file share</text><text x="502" y="214">Oracle 11</text></g>
<g class="dg-line"><line x1="380" y1="48" x2="380" y2="70"/><line x1="380" y1="108" x2="380" y2="130"/><line x1="260" y1="149" x2="300" y2="149"/><line x1="460" y1="149" x2="490" y2="149"/><line x1="190" y1="168" x2="190" y2="190"/><line x1="380" y1="168" x2="380" y2="190"/><line x1="560" y1="168" x2="560" y2="190"/></g></svg>'''},
        {'id': 'customer', 'title': 'One line in the model, nine rows in reality',
         'caption': 'From the lab. Matching on the know-your-customer (KYC) reference shows what three applications really hold.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="cu-t cu-d" class="dg">
<title id="cu-t">Customer records in three applications</title>
<desc id="cu-d">Core UK has 3 records, core PL 2 and CRM 4. Together 9 records describe 4 people with a KYC reference, one record has none, and 2 people have conflicting e-mail addresses.</desc>
<g class="dg-box"><rect x="10" y="10" width="150" height="40" rx="4"/><rect x="10" y="62" width="150" height="40" rx="4"/><rect x="10" y="114" width="150" height="40" rx="4"/></g><rect class="dg-acc" x="240" y="50" width="150" height="64" rx="4"/><g class="dg-warn"><rect x="460" y="22" width="170" height="52" rx="4"/><rect x="460" y="92" width="170" height="52" rx="4"/></g>
<g class="dg-txt"><text x="22" y="35">core UK: 3</text><text x="22" y="87">core PL: 2</text><text x="22" y="139">CRM: 4</text><text x="252" y="78">9 records</text><text x="472" y="44">2 conflicts</text><text x="472" y="114">1 unmatched</text></g>
<g class="dg-mut"><text x="252" y="100">4 known people</text><text x="472" y="64">different e-mails</text><text x="472" y="134">no KYC reference</text></g>
<g class="dg-line"><line x1="160" y1="30" x2="240" y2="70"/><line x1="160" y1="82" x2="240" y2="82"/><line x1="160" y1="134" x2="240" y2="96"/><line x1="390" y1="74" x2="460" y2="50"/><line x1="390" y1="92" x2="460" y2="116"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Build a four-layer landscape and answer impact, duplication and gap questions with SQL.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>USES</code> in <code>landscape.py</code> and trace by hand what "report liquidity" depends on.',
            '<strong>Predict</strong> which business activities Oracle 11 affects, then run <code>python landscape_lab.py</code>.',
            '<strong>Explain the recursive query</strong> in <code>affected</code>. Why does a cycle not make it run for ever?',
            '<strong>Resolve the complaint gap</strong>: add an application that holds complaints, and the missing link from "answer complaints".',
            '<strong>Add an owner and an end-of-support year</strong> to each technology. Which business activity is most at risk in 2027?',
            '<strong>Write one sentence</strong> for the CIO about Oracle 11 that contains no technical words.',
        ],
        'code': [
            tested('landscape.py: the model and its questions', 'ea_landscape/landscape.py'),
            tested('landscape_lab.py', 'ea_landscape/landscape_lab.py', 'ea_landscape/landscape_lab'),
            tested('test_landscape.py', 'ea_landscape/test_landscape.py'),
        ],
        'verify': ul('Oracle 11 affects all four business activities.', 'The file share affects only liquidity reporting.', 'Complaint data has no application.', 'Nine customer records describe four known people.'),
        'extend': ul('Add a status to each application (invest, keep, retire) and list business activities that depend on something to be retired.', 'Load the technology layer from a CSV export of an asset inventory.'),
    },
    'scenarios': [
        {'id': 'sc-upgrade', 'title': 'A database upgrade that was really a regulatory risk', 'industry': 'Banking', 'kind': 'Impact analysis', 'context': 'Support for a database version was due to end in nine months.', 'architecture': 'Two core systems, a loan system and a reporting workbook.', 'volume': 'Illustrative.',
         'problem': 'The upgrade had been given low priority as "technical housekeeping".', 'symptoms': ul('No business sponsor.', 'Moved to the next quarter three times.'), 'impact': 'The regulatory report was at risk without anyone knowing.', 'investigation': ol('Traced dependencies upwards.', 'Checked the chain with the treasury team.'),
         'root_cause': 'The dependency between the database and the report was known only to one person.', 'mitigation': 'Bought extended support for six months.', 'solution': 'The upgrade was presented as protection of liquidity reporting, with the CFO as its sponsor.', 'steps': ol('Trace.', 'Confirm with users.', 'Restate the case in business terms.', 'Agree a date.'),
         'code': tested('The upward trace', 'ea_landscape/landscape.py'), 'alternatives': ul('Move the report to other sources first.'), 'tradeoffs': 'The model needs an owner and regular checks.', 'validation': 'People who run the report confirm the chain.', 'monitoring': 'Technologies within 18 months of the end of support, with the activities they carry.',
         'interview': '"I changed the subject from a database version to the report that depends on it."'},
        {'id': 'sc-repository', 'title': 'Four thousand objects that nobody trusted', 'industry': 'Insurance', 'kind': 'Model scope', 'context': 'An EA team had filled a repository for three years.', 'architecture': 'A commercial EA tool with manual entry.', 'volume': 'Illustrative: 4,000 objects.', 'problem': 'Projects made their own lists.', 'symptoms': ul('Retired systems still shown as active.', 'No owner for most entries.'),
         'impact': 'A merger assessment started from nothing.', 'investigation': ol('Sampled 50 entries and checked them: 21 were wrong.', 'Asked which decisions had used the tool: two.'), 'root_cause': 'The aim was completeness, not decisions.', 'mitigation': 'Froze new entries.', 'solution': 'Cut to 180 applications with owner, status and key dependencies, filled from existing registers and checked each quarter.',
         'steps': ol('List the decisions to support.', 'Keep only what they need.', 'Import from registers.', 'Ask owners to confirm quarterly.'), 'code': snippet('A freshness check for the model', '''SELECT owner, count(*) AS entries,
       sum(CASE WHEN confirmed_on < date('now', '-100 days') THEN 1 ELSE 0 END) AS out_of_date
FROM application GROUP BY owner HAVING out_of_date > 0 ORDER BY out_of_date DESC;'''),
         'alternatives': ul('A spreadsheet, for fewer than about 50 systems.'), 'tradeoffs': 'Some questions need a fresh look outside the model.', 'validation': 'Sample 20 entries each quarter.', 'monitoring': 'Share of entries confirmed in the last 100 days.', 'interview': '"We deleted 95% of the repository, and people started using it."'},
        {'id': 'sc-merger', 'title': 'How many customers did we buy?', 'industry': 'Banking', 'kind': 'Data across applications', 'context': 'A bank bought a competitor and announced the combined number of customers.', 'architecture': 'Two core systems and two CRMs.', 'volume': 'Illustrative.', 'problem': 'The announced figure was the sum of the two lists.', 'symptoms': ul('Customers received two welcome letters.'),
         'impact': 'The figure had to be corrected.', 'investigation': ol('Matched a sample on the KYC reference.', 'Measured overlap and unmatched records.'), 'root_cause': 'Four records systems were treated as one population.', 'mitigation': 'Held back further mailings.', 'solution': 'A matched customer index before any combined reporting. Module 1 covers the matching itself.',
         'steps': ol('Choose the matching keys.', 'Publish overlap and uncertainty.', 'Name an owner for the index.'), 'code': snippet('Count people, records and unknowns separately', '''SELECT count(*) AS records, count(DISTINCT kyc_ref) AS known_people,
       sum(CASE WHEN kyc_ref IS NULL THEN 1 ELSE 0 END) AS without_reference
FROM customer;'''),
         'alternatives': ul('Report two separate figures until matching is ready.'), 'tradeoffs': 'A correct figure takes longer.', 'validation': 'Review a random sample of matches by hand.', 'monitoring': 'Unmatched records per week.', 'interview': '"The architecture said one entity. The rows said nine records for four people."'},
    ],
    'questions': [
        Q(1, 'E', 'bdat', 'Conceptual', 'What do the letters BDAT stand for?', 'Four domains.', 'Business, data, application and technology architecture.', 'They are the four domains in the TOGAF Standard.', 'Security is usually treated as a concern across all four.', 'Treating data as a part of technology.', 'Business, data, application, technology.'),
        Q(2, 'E', 'domains', 'Multiple choice', 'In which domain do you decide that "account" has one agreed definition and owner?', 'Meaning and ownership.', 'Data architecture.', 'It covers meaning, structure and ownership of data.', 'Business architecture provides the owner\'s role.', 'Choosing technology because accounts are in a database.', 'Meaning and ownership of data belong to data architecture.', '#concepts',
          options=['Technology architecture', 'Application architecture', 'Data architecture', 'None of them'], answer=2),
        Q(3, 'E', 'enterprise', 'Conceptual', 'Does "enterprise" always mean the whole company?', 'Common goals.', 'No. It is any group of organisations with common goals: a division, a programme or several companies together.', 'The scope is a choice to be made and written down.', 'None needed.', 'Assuming that EA must cover everything.', 'You choose the enterprise.'),
        Q(4, 'E', 'impact', 'Conceptual', 'In the lab, why does a file share matter to the regulator?', 'Follow the chain.', 'The liquidity workbook sits on it, and the report to the regulator is made from the workbook.', 'A small component can carry an important activity.', 'Move the calculation into a governed pipeline.', 'Judging importance by size or cost.', 'Importance comes from what depends on it.', '#diagrams'),
        Q(5, 'I', 'recursive', 'SQL', 'Table uses(item, needs) holds dependencies. List everything that depends, directly or not, on \'Oracle 11\'.', 'Recursive CTE with UNION.',
          "WITH RECURSIVE up(name) AS (\n  SELECT 'Oracle 11'\n  UNION\n  SELECT u.item FROM uses u JOIN up ON u.needs = up.name)\nSELECT name FROM up WHERE name <> 'Oracle 11' ORDER BY name;", 'UNION, unlike UNION ALL, drops rows already found, so a cycle ends.', 'A graph database for very large models.', 'Using UNION ALL on data that may contain cycles.', 'UNION makes the recursion stop.', '#lab',
          output='For the lab: account, answer complaints, core PL, customer, lend money, liquidity position, liquidity workbook, loan, loan system, open account, report liquidity.'),
        Q(6, 'I', 'gap', 'Debugging', 'A data entity in the model has no application. Name two explanations and what you do next.', 'Model or reality?', 'The model is incomplete, or the data lives outside the managed systems, for example in mailboxes. Ask the business owner where they look when they need it.', 'Both need a correction, in different places.', 'Check file shares and mailboxes for that process.', 'Deleting the entity to '
          'tidy the model.', 'A gap is a question to the owner.', '#lab'),
        Q(7, 'I', 'grain', 'Scenario', 'Somebody proposes loading all 40,000 table names into the EA model. What do you say?', 'Which decision?', 'No. Keep systems, main data entities and key dependencies there, and link to the catalogue for tables. Detail changes daily and would hide what matters.', 'Each tool should hold the grain its users decide on.', 'Load only critical tables.', 'Equating more detail with more truth.', 'Decide at system level, look up tables '
          'in the catalogue.', '#concepts'),
        Q(8, 'I', 'levels', 'Conceptual', 'What is the difference between a strategic, a segment and a capability architecture?', 'Width and depth.', 'Strategic covers the whole enterprise thinly, segment covers one area in more detail, and capability is detailed enough to plan and build a specific change.', 'Width and depth are traded against each other.', 'The names differ in other frameworks.', 'Writing all three in full.', 'Wide and thin, to '
          'narrow and deep.', '#concepts'),
        Q(9, 'A', 'sources', 'Architecture design', 'How would you keep the application and technology layers correct with little manual work?', 'Who already knows?', 'Import applications from the service register and technology from the asset inventory, match them on stable ids, and ask owners to confirm only the links and the status.', 'Reuse facts that others already maintain.', 'Derive dependencies from network or lineage data.', 'A yearly survey.', 'Import facts, confirm '
          'judgements.', '#concepts'),
        Q(10, 'A', 'language', 'Scenario', 'Rewrite for a chief financial officer: "Oracle 11 is out of support and must be upgraded."', 'What could they lose?', 'For example: "From September, a fault in one system could stop our daily liquidity report and new accounts in Poland, with no supplier able to repair it. Removing that risk takes four months and needs a sponsor."', 'It names activities, a date and a decision.', 'Add '
          'the cost of doing nothing.', 'Explaining version numbers.', 'Activity, risk, date, decision.', '#scenarios'),
        Q(11, 'A', 'duplicates', 'Scenario', 'The model shows customer in three applications. Is that a problem?', 'Not always.', 'Not by itself: applications need local copies. It is a problem when there is no agreed source for each attribute, no shared key, or no process to correct differences.', 'Copies are normal, and unmanaged copies cost money.', 'A customer index with rules for each attribute.', 'Ordering all to merge '
          'into one system.', 'Managed copies are fine, unmanaged ones are not.', '#lab'),
        Q(12, 'A', 'coding', 'Coding', 'Given links as (item, needs) pairs and the items of the business layer, write a function that returns business items with no dependency at all.', 'Set difference.', 'def unsupported(business, links):\n    items = {item for item, _ in links}\n    return sorted(b for b in business if b not in items)', 'An activity with no links is either manual or not modelled yet.', 'An anti-join in SQL.', 'Assuming that such '
          'activities are unimportant.', 'No link means manual or unknown.', '#lab', output="unsupported(['lend money', 'audit branches'], [('lend money', 'loan')]) returns ['audit branches']."),
        Q(13, 'X', 'value', 'Open-ended', 'A new CIO asks why the bank needs an enterprise architecture team. Answer in five sentences.', 'Decisions, not diagrams.', 'Name three decisions it improved, with a result: a retired system, an avoided duplicate, a risk found early. Say what it costs, and which decision it supports next.', 'The value is in better and faster decisions.', 'Offer a three-month trial '
          'on one decision.', 'Describing the framework.', 'Show decisions changed, not documents made.', '#concepts'),
        Q(14, 'X', 'security', 'Architecture design', 'Where does security fit in BDAT?', 'One box or all?', 'In all four: roles and duties in business, classification and access in data, authentication in applications, and network and encryption in technology. Keep one owner for the overall view.', 'A separate fifth domain is often ignored by the other four.', 'A security view drawn from the same model.', 'Placing it '
          'in technology only.', 'Security crosses every domain.', '#concepts'),
        Q(15, 'X', 'choose', 'Technology selection', 'An organisation of 60 people with 12 systems asks for TOGAF. What do you advise?', 'Size of the need.', 'Take the ideas and leave the ceremony: one page with systems, data, owners and risks, a few principles, and decision records. Revisit this when several teams change shared systems at the same time.', 'Method should '
          'match the cost of coordination.', 'Use TOGAF words if partners use them.', 'A full framework for 12 systems.', 'Use as much method as the coordination needs.', '#decision'),
    ],
    'mistakes': [
        M('Modelling everything', 'Completeness feels professional.', 'Entries are wrong and nobody notices.', 'Start from decisions, keep it small.', 'Regulated inventories that must be complete.'),
        M('Starting with technology', 'It is the layer with the best data.', 'Business leaders stop listening.', 'Link every technology to an activity.', 'Pure infrastructure decisions.'),
        M('Treating data as part of applications', 'Data lives in them.', 'Each system defines customer by itself.', 'Keep data as its own domain with owners.', 'None.'),
        M('Typing facts by hand', 'No register is perfect.', 'The model ages from the first day.', 'Import facts, confirm judgements.', 'Very small landscapes.')],
    'decision': {'intro': 'What should you use to answer the question?', 'rows': [
        ('"What stops if this platform fails?"', 'Landscape, traced upwards', 'Ends at business activities.'),
        ('"What does this report need?"', 'Landscape downwards, then lineage', 'Systems first, tables second.'),
        ('"Which column feeds this figure?"', 'Catalogue lineage', 'Too detailed for EA.'),
        ('"Where should we invest?"', 'Capability map with the landscape', 'Shows need and support together.'),
        ('"How do we change it?"', 'The ADM', 'Covered in the next chapters.')]},
    'assessment': {
        'quiz': [
            Z('Domains', 'Which order follows the chain from need to platform?', ['Business, data, application, technology', 'Technology, data, business, application', 'Data, technology, application, business', 'Application, business, technology, data'], 'Each needs the next.'),
            Z('Impact', 'To find who is affected by a failing server, you follow the links:', ['Upwards to business activities', 'Downwards to networks', 'Only to applications', 'To the oldest system'], 'Impact is felt at the top.'),
            Z('Gaps', 'In the lab, which data has no application?', ['Complaint', 'Loan', 'Account', 'Customer'], 'It may live in a mailbox.'),
            Z('Rows', 'Nine customer records in three applications described how many known people?', ['Four', 'Nine', 'Three', 'Five'], 'Four distinct KYC references, and one record without any.'),
            Z('Grain', 'Where should column-level lineage be kept?', ['In the data catalogue', 'In the EA model', 'In the strategy paper', 'Nowhere'], 'It changes too often for an EA model.'),
            Z('Purpose', 'The best test of EA work is:', ['Which decision does it improve?', 'How many objects does it hold?', 'Is it drawn in a standard notation?', 'Has it been approved?'], 'No decision, no value.')],
        'assignment': '<p>Model a small enterprise you know with at least three business activities, five data entities, five applications and three technologies. Store it in tables, write the upward trace, and find one gap and one duplication. Then write a half-page for a manager '
                      'about the most important risk, with no technical terms.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: model with correct links 3, working queries 3, gap and duplication 2, text for a manager 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['EA improves decisions.', 'Business needs data, held by applications, on technology.', 'Trace up for impact.', 'Gaps are questions.', 'Small and true beats complete.'],
        'terms': [('EA', 'Enterprise architecture.'), ('BDAT', 'Business, data, application, technology.'), ('Landscape', 'The enterprise\'s systems and their links.'), ('Segment architecture', 'One area, medium depth.'), ('Impact analysis', 'What depends on this, directly or not?')],
        'configs': [('Model size', 'what owners can confirm quarterly', 'A practical limit'), ('Recursion', 'UNION, not UNION ALL', 'Stops at cycles'), ('Entry fields', 'owner, status, confirmed on', 'The minimum for trust')],
        'practices': ['Import facts and confirm judgements.', 'Explain risks as business activities.', 'Delete entries that nobody uses.'],
        'talking': ['I changed the subject from a database version to the report.', 'One line in the model, nine rows in reality.', 'We deleted 95% of the repository, and people started using it.']},
    'references': [
        {'title': 'The TOGAF Standard, 10th Edition (The Open Group)', 'url': 'https://publications.opengroup.org/c220', 'version': '10th Edition', 'note': 'Definitions, architecture domains and levels. Free registration may be required.'},
        {'title': 'TOGAF Series Guide: A Practitioners\' Approach to Developing Enterprise Architecture', 'url': 'https://publications.opengroup.org/g186', 'version': 'G186', 'note': 'What EA is used for, and how the ADM supports it.'},
        {'title': 'SFIA 9: Enterprise and business architecture', 'url': 'https://sfia-online.org/en/sfia-9/skills/enterprise-and-business-architecture', 'version': '9', 'note': 'The skill and its levels of responsibility.'}],
}
