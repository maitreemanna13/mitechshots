"""Chapter: DAMA-DMBOK and governance operating models (Module 13).

Original explanations, examples and diagrams. Tested code: tools/course_code/gov_model (Python standard library).
All figures are illustrative assumptions. Harbour Bank is fictional. Technical guidance, not legal advice.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'dmbok-operating-models',
    'title': 'DAMA-DMBOK and Governance Operating Models: Where Decisions Get Made',
    'description': 'Use the DMBOK knowledge areas to assess maturity, then choose a centralised, federated or hybrid '
                   'operating model by modelling where governance decisions queue.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). DAMA-DMBOK second edition framing. Figures are illustrative.',
    'lab_minutes': 35,
    'prerequisites': ['Data architecture fundamentals (Module 5).', 'Data mesh, data products and federated governance (Module 7).'],
    'objectives': [
        'Explain what governance is for and how DMBOK organises data management.',
        'Run a maturity assessment and turn it into a short list of gaps.',
        'Compare centralised, federated and hybrid operating models.',
        'Size a governance function so decisions do not queue.',
        'Separate decision rights from the work of managing data.',
    ],
    'why': '<p>Harbour Bank, a fictional global bank, reports three different numbers for "active customers" to its board. No one owns the definition, there is no central metadata, and nobody can trace a regulatory figure back to its source. The new Chief Data Officer has one year to show progress.</p>'
           '<p>The lab scores the eleven DMBOK knowledge areas across four business units. Metadata is the weakest area (mean 1.5, every unit below target), followed by reference and master data, governance and quality. It then models 130 governance decisions a month. A central office makes people wait 2.79 days, and a federated model has 5.33 days of queue in retail. A hybrid model, with local stewards and a council for the 20% of cross-domain decisions, cuts the mean wait to 1.14 days. With 30% growth the central and federated models overload. The hybrid model does not.</p>',
    'roles': ['Chief Data Officer', 'Data Architect', 'Data Governance Lead', 'Domain Data Owner'],
    'outcomes': ['A maturity assessment with prioritised gaps.', 'A recommended operating model with sizing.', 'A decision-rights summary.'],
    'concepts': {
        'simple': ul(
            '<strong>Data governance</strong> is deciding who may make which decisions about data, and making sure the decisions are followed.',
            '<strong>Data management</strong> is the work itself: modelling, storing, integrating, securing and checking data.',
            '<strong>DAMA-DMBOK</strong> organises data management into eleven knowledge areas, with governance at the centre.',
            '<strong>An operating model</strong> says where decisions are made: centrally, in each domain, or a mix.'),
        'intermediate': '''
<p><strong>The knowledge areas.</strong> DMBOK puts governance in the middle of ten other areas: architecture; modelling and design; storage and operations; security; integration and interoperability; documents and content; reference and master data; warehousing and BI; metadata; and quality. Each needs owners, standards and measures. Governance coordinates them; it does not do all of them.</p>
<p><strong>Maturity assessment.</strong> Score each area from 1 (initial) to 5 (optimised) per business unit, with evidence for each score. The useful output is not the average: it is the weakest unit in each critical area, because one weak unit is enough to break a bank-wide figure. In the lab, metadata is below target everywhere, and reference data, governance and quality are below target in two or three units.</p>
<p><strong>Policies, standards and procedures.</strong> A policy says what must be true ("every critical data element has an owner"). A standard says how ("owners are recorded in the catalogue with a named deputy"). A procedure says the steps. Keep policies short and stable; change standards as tools change.</p>''',
        'advanced': '''
<p><strong>Centralised.</strong> One office decides everything. Standards are consistent, but every decision waits in one queue. In the lab, 130 decisions a month against a capacity of 140 means a mean wait of 2.79 days. With 30% growth the queue never empties.</p>
<p><strong>Federated.</strong> Each domain decides for itself. Queues are shorter for small domains, but retail (40 decisions against 45 capacity) waits 5.33 days. Decisions that cross domains are made by whoever gets there first, so standards conflict: this is how a bank ends up with three definitions of "active customer".</p>
<p><strong>Hybrid.</strong> Domains decide on their own data. A council with cross-domain authority takes the 20% of decisions that affect several domains, and the central office sets policy and shared standards. Mean wait drops to 1.14 days, and it still copes with 30% growth (worst queue 8.16 days). The council must meet often enough: if it meets quarterly, its queue dominates.</p>''',
        'architect': '''
<p><strong>Decision rights are the design.</strong> Write them as a table: decision, who proposes, who decides, who is consulted, how it is escalated. Typical rows: definitions of shared terms (council), domain-only terms (domain owner), classification of a new dataset (steward, checked by security), access to restricted data (owner), retention exceptions (council with legal).</p>
<p><strong>Size it, do not guess.</strong> Count decisions per month from tickets or change requests, measure how many a steward handles, and keep utilisation below about 80%. Queues grow sharply near full utilisation, which is why the overloaded models in the lab fail suddenly, not gradually.</p>
<p><strong>Make governance visible in the platform.</strong> Owners, classifications and approved definitions should live in the catalogue and be enforced by the platform (access policies, quality checks, lineage), not in a document. Later chapters build each piece.</p>
<p><strong>Not legal advice.</strong> Regulations set outcomes; your legal and compliance teams interpret them for your organisation. The architect makes the outcomes achievable and provable.</p>''',
    },
    'diagrams': [
        {'id': 'wheel', 'title': 'DMBOK: governance at the centre',
         'caption': 'Governance coordinates ten other knowledge areas. Lab scores show metadata as the weakest.',
         'svg': '''<svg viewBox="0 0 640 260" role="img" aria-labelledby="wh-t wh-d" class="dg">
<title id="wh-t">DMBOK knowledge areas</title>
<desc id="wh-d">Governance sits in the centre, surrounded by architecture, modelling, storage and operations, security, integration, documents and content, reference and master data, warehousing and BI, metadata and quality. Metadata, reference and master data and quality are highlighted as gaps.</desc>
<rect class="dg-acc" x="250" y="110" width="140" height="40" rx="6"/><text class="dg-txt" x="275" y="135">governance</text>
<rect class="dg-box" x="20" y="20" width="130" height="30"/><text class="dg-txt" x="30" y="40">architecture</text>
<rect class="dg-box" x="170" y="20" width="130" height="30"/><text class="dg-txt" x="180" y="40">modelling</text>
<rect class="dg-box" x="320" y="20" width="150" height="30"/><text class="dg-txt" x="330" y="40">storage and ops</text>
<rect class="dg-box" x="490" y="20" width="130" height="30"/><text class="dg-txt" x="500" y="40">security</text>
<rect class="dg-box" x="20" y="115" width="130" height="30"/><text class="dg-txt" x="30" y="135">integration</text>
<rect class="dg-box" x="490" y="115" width="130" height="30"/><text class="dg-txt" x="500" y="135">documents</text>
<rect class="dg-warn" x="20" y="210" width="150" height="30"/><text class="dg-txt" x="30" y="230">reference, master</text>
<rect class="dg-box" x="190" y="210" width="130" height="30"/><text class="dg-txt" x="200" y="230">warehousing, BI</text>
<rect class="dg-warn" x="340" y="210" width="130" height="30"/><text class="dg-txt" x="350" y="230">metadata 1.5</text>
<rect class="dg-warn" x="490" y="210" width="130" height="30"/><text class="dg-txt" x="500" y="230">quality</text>
<line class="dg-line" x1="320" y1="110" x2="320" y2="50"/><line class="dg-line" x1="320" y1="150" x2="320" y2="210"/>
<line class="dg-line" x1="250" y1="130" x2="150" y2="130"/><line class="dg-line" x1="390" y1="130" x2="490" y2="130"/></svg>'''},
        {'id': 'models', 'title': 'Three operating models',
         'caption': 'From the lab: mean wait per decision and behaviour with 30% growth.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="om-t om-d" class="dg">
<title id="om-t">Operating models compared</title>
<desc id="om-d">Centralised: one queue, mean wait 2.79 days, overloaded with 30% growth. Federated: four domain queues, retail waits 5.33 days, conflicting standards, overloaded with growth. Hybrid: domain stewards plus a cross-domain council, mean wait 1.14 days, worst 8.16 days with growth.</desc>
<rect class="dg-box" x="20" y="20" width="190" height="150"/><rect class="dg-box" x="225" y="20" width="190" height="150"/><rect class="dg-acc" x="430" y="20" width="190" height="150"/>
<g class="dg-txt"><text x="35" y="45">centralised</text><text x="240" y="45">federated</text><text x="445" y="45">hybrid</text></g>
<g class="dg-mut"><text x="35" y="75">one office decides</text><text x="35" y="100">mean wait 2.79 d</text><text x="35" y="125">standards consistent</text><text x="35" y="150">+30%: overloaded</text>
<text x="240" y="75">each domain decides</text><text x="240" y="100">retail waits 5.33 d</text><text x="240" y="125">standards conflict</text><text x="240" y="150">+30%: overloaded</text>
<text x="445" y="75">domains + council</text><text x="445" y="100">mean wait 1.14 d</text><text x="445" y="125">shared standards</text><text x="445" y="150">+30%: worst 8.16 d</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Assess DMBOK maturity across four units and choose an operating model by modelling decision queues.',
        'setup': '<p>Python 3.10 or later; standard library only. Scores and capacities are assumptions to replace with your own evidence.</p>',
        'steps': [
            '<strong>Run</strong> <code>python gov_lab.py</code>. Which gap would you fix first, and why that one?',
            '<strong>Raise</strong> retail\'s metadata score to 3. Does metadata leave the gap list? Why not?',
            '<strong>Set</strong> <code>CROSS_DOMAIN_SHARE</code> to 0.4. Which queue now limits the hybrid model?',
            '<strong>Set</strong> <code>COUNCIL_CAPACITY</code> to 15 (a council that meets rarely). What happens?',
            '<strong>Write</strong> a decision-rights table for five common decisions.',
        ],
        'code': [
            tested('gov.py: maturity and queue model', 'gov_model/gov.py'),
            tested('gov_lab.py', 'gov_model/gov_lab.py', 'gov_model/gov_lab'),
            tested('test_gov.py', 'gov_model/test_gov.py'),
        ],
        'verify': ul('Metadata mean 1.5, below target in all four units.', 'Mean wait: centralised 2.79 days, federated 2.74 (retail 5.33), hybrid 1.14.', 'With 30% growth, centralised and federated overload; hybrid worst queue 8.16 days.'),
        'extend': ul('Add evidence notes to each score and flag scores without evidence.', 'Model a steward who spends only half their time on governance.'),
    },
    'scenarios': [
        {'id': 'sc-central', 'title': 'The central office bottleneck', 'industry': 'Banking', 'kind': 'Operating model', 'context': 'A new data office approves every definition and access request.', 'architecture': 'Central governance team of six.', 'volume': '170 decisions a month.',
         'problem': 'Requests wait weeks.', 'symptoms': ul('Teams bypass the process.', 'Shadow definitions in spreadsheets.'), 'impact': 'Governance seen as a blocker.',
         'investigation': ol('Counted decisions per month.', 'Measured throughput.'), 'root_cause': 'Arrivals above capacity; queue never empties.', 'mitigation': 'Delegated domain-only decisions to stewards.',
         'solution': 'Hybrid model: domains decide on their data; a weekly council takes cross-domain decisions.',
         'steps': ol('Classify decisions.', 'Delegate.', 'Set up council.'), 'code': snippet('Queue', '''wait = arrivals / (capacity * (capacity - arrivals)) * 30   # days''', 'text'),
         'alternatives': ul('Hire more central staff.'), 'tradeoffs': 'Stewards need training.', 'validation': 'Wait time per decision.', 'monitoring': 'Queue length.',
         'interview': '"Queues explode near full utilisation; delegate before they do."'},
        {'id': 'sc-three', 'title': 'Three numbers for one customer count', 'industry': 'Banking', 'kind': 'Definitions', 'context': 'Board pack shows different active-customer counts.', 'architecture': 'Federated reporting.', 'volume': 'Four units.',
         'problem': 'Conflicting definitions.', 'symptoms': ul('Reconciliation meetings every month.'), 'impact': 'Loss of trust.',
         'investigation': ol('Collected definitions.'), 'root_cause': 'Cross-domain term decided locally.', 'mitigation': 'Council agreed one definition.',
         'solution': 'Shared terms owned by the council and published in the glossary.',
         'steps': ol('Find shared terms.', 'Assign owner.', 'Publish.'), 'code': snippet('Rule', '''term used by more than one domain -> council decides''', 'text'),
         'alternatives': ul('Name variants explicitly.'), 'tradeoffs': 'Slower agreement.', 'validation': 'One figure in board pack.', 'monitoring': 'Glossary usage.',
         'interview': '"Shared terms need a shared decision-maker."'},
        {'id': 'sc-score', 'title': 'The average hid the gap', 'industry': 'Banking', 'kind': 'Assessment', 'context': 'Quality averaged 2.5, close to target.', 'architecture': 'Four units.', 'volume': '11 areas.',
         'problem': 'Regulatory figure wrong.', 'symptoms': ul('Risk unit scored 2.'), 'impact': 'Finding from the regulator.',
         'investigation': ol('Looked at the weakest unit.'), 'root_cause': 'One weak unit breaks a bank-wide figure.', 'mitigation': 'Targeted the weakest unit.',
         'solution': 'Report the lowest unit score per critical area, not only the mean.',
         'steps': ol('Score per unit.', 'Report min.', 'Prioritise critical areas.'), 'code': snippet('Gap', '''gap = target - min(unit scores)''', 'text'),
         'alternatives': ul('Weighted scores.'), 'tradeoffs': 'Harsher view.', 'validation': 'Evidence per score.', 'monitoring': 'Quarterly reassessment.',
         'interview': '"The weakest unit sets the quality of a bank-wide number."'},
    ],
    'questions': [
        Q(1, 'E', 'definition', 'Conceptual', 'What is the difference between data governance and data management?', 'Decide versus do.', 'Governance decides who may make which decisions about data and checks they are followed; management is the work of modelling, storing, integrating, securing and checking data.', 'Foundations.', 'Governance as a project.', 'Treating governance as a team that does all the work.', 'Decision rights versus execution.'),
        Q(2, 'E', 'dmbok', 'Multiple choice', 'Which knowledge area sits at the centre of the DMBOK framework?', 'Centre.', 'Data governance; the other ten areas surround it.', 'Framework.', 'Architecture first.', 'Thinking DMBOK is a tool.', 'Governance.', '#concepts',
          options=['Data governance', 'Data architecture', 'Metadata', 'Data quality'], answer=0),
        Q(3, 'E', 'policy', 'Conceptual', 'What is the difference between a policy and a standard?', 'What and how.', 'A policy states what must be true; a standard says how to achieve it. Policies are short and stable; standards change with tools.', 'Structure.', 'Procedures.', 'Long policies full of tool detail.', 'What versus how.'),
        Q(4, 'E', 'models', 'Conceptual', 'Name three governance operating models.', 'Where decisions happen.', 'Centralised (one office), federated (each domain), hybrid (domains plus a cross-domain council and central policy).', 'Options.', 'Ad hoc.', 'Assuming one fits all.', 'Central, federated, hybrid.'),
        Q(5, 'I', 'queue', 'Scenario', 'A central office can make 140 decisions a month and receives 130. Why do people complain?', 'Utilisation.', 'At 93% utilisation the queue is long (mean wait 2.79 days in the lab) and any growth overloads it.', 'Sizing.', 'Prioritise requests.', 'Looking only at average throughput.', 'High utilisation means long waits.', '#lab'),
        Q(6, 'I', 'gap', 'Scenario', 'Quality averages 2.5 against a target of 3. What else do you check?', 'Weakest unit.', 'The lowest unit score; one unit at 2 can break bank-wide figures. Prioritise critical areas by their weakest unit.', 'Assessment.', 'Weighted score.', 'Reporting averages only.', 'Lowest score per area.', '#lab'),
        Q(7, 'I', 'conflict', 'Scenario', 'Why does a federated model risk conflicting definitions?', 'Cross-domain.', 'Terms used by several domains are decided by whichever domain gets there first; nobody has authority over the shared meaning.', 'Design.', 'Naming variants.', 'Assuming domains agree naturally.', 'No owner for shared terms.', '#concepts'),
        Q(8, 'I', 'coding', 'Coding', 'Write a function that returns the mean wait in days for a queue with monthly arrivals and capacity.', 'M/M/1.', "def wait_days(arrivals, capacity):\n    if arrivals >= capacity:\n        return float('inf')\n    return arrivals / (capacity * (capacity - arrivals)) * 30", 'Sizing.', 'Simulation.', 'Forgetting the overload case.', 'rho / (mu - lambda).', '#lab',
          output='wait_days(130, 140) -> 2.79'),
        Q(9, 'A', 'growth', 'Scenario', 'Decisions grow 30%. Which models cope in the lab, and why?', 'Capacity.', 'Only hybrid: central (169 against 140) and retail in federated (52 against 45) overload; hybrid moves 20% of decisions to a council, keeping each queue below capacity.', 'Resilience.', 'Hire stewards.', 'Planning for today\'s volume.', 'Hybrid copes.', '#lab'),
        Q(10, 'A', 'council', 'Scenario', 'The council meets quarterly. What happens to cross-domain decisions?', 'Cadence.', 'Its effective capacity falls and its queue dominates; shared definitions wait months and teams bypass it. Meet weekly or delegate by rule.', 'Cadence.', 'Async approvals.', 'Monthly or quarterly councils.', 'Council becomes the bottleneck.', '#lab'),
        Q(11, 'A', 'rights', 'Configuration', 'Write decision-rights rows for: shared term definition, domain term, access to restricted data.', 'Who decides.', 'Shared term: proposed by steward, decided by council. Domain term: decided by domain owner. Restricted access: decided by data owner, checked by security, logged.', 'Rights.', 'RACI chart.', 'Everyone approves everything.', 'Explicit owner per decision.', '#concepts'),
        Q(12, 'A', 'platform', 'Scenario', 'Governance documents exist but nobody follows them. What changes?', 'Enforce.', 'Put owners, classifications and definitions in the catalogue and enforce them in the platform: access policies, quality checks, lineage.', 'Adoption.', 'Training.', 'Policy without enforcement.', 'Governance in the platform.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Harbour Bank\'s governance operating model.', 'Structure.', 'Hybrid: CDO office sets policy and shared standards; weekly council for cross-domain terms and exceptions; domain owners and stewards for domain data; catalogue as the system of record; sized from decision counts with utilisation below 80%.', 'Synthesis.', 'Federated with guardrails.', 'Org chart without decision rights.', 'Hybrid with sizing.', '#lab'),
        Q(14, 'X', 'measure', 'Open-ended', 'How do you show the board that governance is working?', 'Outcomes.', 'Track outcomes: one figure per key metric, critical data elements with owners and quality scores, lineage coverage, decision wait times, findings closed. Avoid counting documents.', 'Value.', 'Maturity score only.', 'Measuring activity, not outcome.', 'Outcome measures.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools carry a governance operating model on Databricks and AWS?', 'Stack.', 'Unity Catalog for ownership, tags, access and lineage; a business glossary (for example in DataHub or a catalogue tool); a ticketing workflow for decisions; dashboards for measures. Tools support decision rights; they do not define them.', 'Tooling.', 'Spreadsheets.', 'Buying a tool first.', 'Tools follow the model.', '#concepts'),
    ],
    'mistakes': [
        M('Governance as a central bottleneck', 'Control feels safe.', 'Long waits and bypasses.', 'Delegate domain decisions.', 'Very small organisations.'),
        M('Reporting average maturity', 'Simple.', 'Weak units hidden.', 'Report the lowest score per critical area.', 'None.'),
        M('Policies full of tool detail', 'Thoroughness.', 'Policies change every year.', 'Short policies, separate standards.', 'None.'),
        M('Buying a catalogue before defining decision rights', 'Visible progress.', 'Empty catalogue.', 'Define owners and decisions first.', 'Tool needed to pilot.')],
    'decision': {'intro': 'Which operating model?', 'rows': [
        ('Small organisation, few domains', 'Centralised', 'One team can keep up.'),
        ('Strong, autonomous domains, little sharing', 'Federated with shared standards', 'Few cross-domain terms.'),
        ('Many domains sharing key data', 'Hybrid', 'Local speed with shared definitions.'),
        ('Regulated reporting across units', 'Hybrid with strong council', 'One version of key figures.')]},
    'assessment': {
        'quiz': [
            Z('DMBOK', 'How many DMBOK knowledge areas surround governance?', ['10', '5', '11', '7'], 'Eleven in total.'),
            Z('Gap', 'Weakest area in the lab?', ['Metadata', 'Security', 'Storage and operations', 'Modelling'], 'Mean 1.5.'),
            Z('Central', 'Mean wait in the centralised model?', ['2.79 days', '1.14 days', '5.33 days', '0 days'], '130 against 140.'),
            Z('Hybrid', 'Mean wait in the hybrid model?', ['1.14 days', '2.79 days', '2.74 days', '8.16 days'], 'Council takes 20%.'),
            Z('Growth', 'Which model copes with 30% growth?', ['Hybrid', 'Centralised', 'Federated', 'None'], 'Worst queue 8.16 days.'),
            Z('Policy', 'A standard says...', ['How', 'What', 'Who pays', 'When to audit'], 'Policy is what.')],
        'assignment': '<p>For an organisation you know, score the eleven DMBOK areas per unit with evidence, list the top five gaps, count governance decisions per month, and recommend an operating model with a decision-rights table and sizing.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: assessment 3, gap prioritisation 2, operating model and sizing 3, decision rights 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Governance decides; management does.', 'Eleven DMBOK areas, governance central.', 'Report the weakest unit.', 'Hybrid: local decisions plus a council.', 'Size by decisions per month.', 'Enforce in the platform.'],
        'terms': [('Decision rights', 'Who may decide what about data.'), ('Data steward', 'Person who manages data day to day for an owner.'), ('Data owner', 'Accountable for a dataset.'), ('Council', 'Cross-domain decision body.'), ('Maturity', 'How well an area is practised, 1 to 5.')],
        'configs': [('UNITS', 'gov.py', 'Maturity scores'), ('CROSS_DOMAIN_SHARE', 'gov.py', 'Decisions for the council'), ('COUNCIL_CAPACITY', 'gov.py', 'Council throughput')],
        'practices': ['Evidence for every score.', 'Keep utilisation below 80%.', 'Short policies.', 'Decision-rights table.'],
        'talking': ['Governance is decision rights, not documents.', 'The weakest unit sets the quality of a bank-wide number.', 'Queues explode near full utilisation.']},
    'references': [
        {'title': 'DAMA International: DAMA-DMBOK', 'url': 'https://www.dama.org/cpages/body-of-knowledge', 'version': '2nd edition', 'note': 'Knowledge areas.'},
        {'title': 'Databricks: data governance with Unity Catalog', 'url': 'https://docs.databricks.com/aws/en/data-governance/', 'version': 'current', 'note': 'Platform enforcement.'},
        {'title': 'AWS: what is data governance?', 'url': 'https://aws.amazon.com/what-is/data-governance/', 'version': 'current', 'note': 'Overview.'}],
}
