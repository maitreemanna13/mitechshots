"""Chapter: case study, selecting patterns for 50 business domains (Module 7).

Original case, explanations, examples and diagrams. Tested code: tools/course_code/pattern_selection. Meridale Group is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'pattern-selection-case-study',
    'title': 'Case Study: Selecting Patterns for 50 Business Domains',
    'description': 'Turn the patterns of this module into explicit rules, apply them to 50 domains, find the few templates a platform '
                   'needs, and plan waves.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library only).',
    'lab_minutes': 60,
    'prerequisites': ['All earlier chapters of this module. Architecture decision records (Module 5) helps.'],
    'objectives': [
        'Describe domains by the facts that drive architecture choices.',
        'Write pattern choices as explicit rules that others can read and challenge.',
        'Reduce 50 domain designs to a small set of platform templates.',
        'Test stated requirements, such as "real time", against what readers need.',
        'Plan delivery in waves, with ownership problems handled first.',
    ],
    'why': '<p>Meridale Group has 50 business domains, one data platform team and a board that wants "a modern data architecture" within two years. Some domains have strong engineers, most have none. Six have no named owner, among them pricing and the general ledger, which many other domains read. Ten say they need data "in real time".</p>'
           '<p>This case brings the module together. Medallion, lambda and kappa, events, mesh, contracts, fabric, warehouse patterns, serverless, tenancy, domain-driven design and sharing are all options. The work of an architect is not to pick a favourite, but to decide for each domain with rules that can be explained, and then to find what the platform must offer to serve them all. The lab does this for 50 domains in under a hundred lines.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Head of Data', 'Chief Data Officer'],
    'outcomes': ['A rule set that explains every domain\'s design.', 'A short list of platform templates.', 'A delivery plan that starts where it can succeed.'],
    'concepts': {
        'simple': ul(
            '<strong>Domain facts</strong>: what we know about a domain: how fresh its readers need data, how many other domains read it, its skills, whether it is regulated, whether it shares with partners, and whether it has an owner.',
            '<strong>Selection rule</strong>: a written condition that maps facts to a pattern, for example "regulated domains get a separate workspace".',
            '<strong>Template</strong>: a ready-made combination of patterns that the platform offers, so that domains do not design from scratch.',
            '<strong>Wave</strong>: a group of domains delivered together.',
            '<strong>Blocker</strong>: a problem that must be solved before a domain can start, such as a missing owner.'),
        'intermediate': '''
<p><strong>Five decisions per domain.</strong> How data comes in (batch, change data capture or streaming). Who owns the product (the domain, or the central team on its behalf). Whether a contract is needed (many readers, regulated or shared with partners). How it is isolated (shared platform or separate workspace). How it is shared (internal grants or live shares). Each draws on a chapter of this module.</p>
<p><strong>The result for Meridale.</strong> 24 domains need batch, 16 change data capture, 10 streaming. 4 can own their products now, 40 are served by the central team, 6 are blocked. 10 regulated domains get separate workspaces. 6 share with partners. 25 need a contract. These numbers come from rules applied to facts, not from preference, and anyone can check them.</p>
<p><strong>Ten templates, not fifty designs.</strong> The combinations of ingestion, isolation and sharing fall into 10 templates, and 3 of them cover 35 domains. The platform team builds and supports templates; domains choose one. That is how one platform team can serve 50 domains.</p>''',
        'advanced': '''
<p><strong>Test the requirements.</strong> Ten domains asked for streaming. Asking who reads their data, and how fresh it must be, leaves 3 that need seconds (payments, fraud and stock), 4 for which hourly change data capture is enough, and 3 whose readers look once a day. Streaming is the most expensive pattern to run and support. The question "who reads it, and when?" removed seven streaming pipelines and one template.</p>
<p><strong>Ownership before technology.</strong> Six domains have no owner. Two of them, pricing and the ledger, are read by 9 and 8 other domains. No pattern will fix that. They go into a "fix ownership first" group, and the programme sponsor is asked to name owners within a month. Starting them without an owner would create the most-read products in the company with nobody to answer for them.</p>
<p><strong>Waves follow value and readiness.</strong> Wave 1 holds the 8 domains read by 6 or more others and with owners: orders, stock, CRM, payments and others. They create the shared identifiers and contracts everyone else will use. Wave 2 holds regulated domains and those with some readers. Wave 3 holds the rest. A big-bang start for 50 domains would leave the platform team spread across everything and finishing nothing.</p>''',
        'architect': '''
<p><strong>Rules are a communication tool.</strong> A rule like "contract if read by 4 or more, regulated, or shared with partners" can be challenged in a meeting, changed in one place and applied again in seconds. A slide with 50 hand-made choices cannot. Record the rules as architecture decisions, with the reasons, and keep the facts in a register that domains update.</p>
<p><strong>Watch for false precision.</strong> Thresholds such as "4 readers" are judgements. Run the rules with slightly different thresholds and see which domains change. Those near a threshold deserve a conversation, not a formula.</p>
<p><strong>Keep the pattern list short.</strong> The module described many patterns. Meridale needs a few: a medallion layout on one lakehouse for everyone; batch, change data capture and streaming ingestion templates; contracts for the most-read and regulated products; a shared, multi-tenant platform with separate workspaces for regulated domains; live shares for partners; a small published language for customer, product, store and calendar. Data fabric and virtualisation are used for exploration and migrations, not as the main path. A full mesh is a goal for the four ready domains, not a starting point for all.</p>
<p><strong>Plan to revisit.</strong> Facts change: domains gain engineers, readers change, regulations arrive. Run the rules every quarter on the updated register, and treat moves between templates as normal, not as failures.</p>''',
    },
    'diagrams': [
        {'id': 'funnel', 'title': 'From 50 domains to a platform plan',
         'caption': 'From the lab: facts and rules give a design per domain, a short list of templates, blockers and waves.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="ps-t ps-d" class="dg">
<title id="ps-t">Pattern selection process</title>
<desc id="ps-d">Fifty domains are described by facts. Rules choose ingestion, ownership, contract, isolation and sharing for each. The results are grouped into 10 templates, of which 3 cover 35 domains. Six domains are blocked for lack of an owner. The rest are planned in three waves of 8, 16 and 20 domains.</desc>
<g class="dg-box"><rect x="10" y="20" width="140" height="170" rx="4"/><rect x="175" y="20" width="140" height="170" rx="4"/></g><rect class="dg-acc" x="340" y="20" width="140" height="80" rx="4"/><rect class="dg-warn" x="340" y="110" width="140" height="80" rx="4"/><rect class="dg-acc" x="505" y="20" width="125" height="170" rx="4"/>
<g class="dg-txt"><text x="22" y="44">50 domains</text><text x="187" y="44">5 rules</text><text x="352" y="44">10 templates</text><text x="352" y="134">6 blocked</text><text x="517" y="44">waves</text></g>
<g class="dg-mut"><text x="22" y="72">freshness</text><text x="22" y="94">readers</text><text x="22" y="116">skills</text><text x="22" y="138">regulation</text><text x="22" y="160">partners, owner</text><text x="187" y="72">ingestion</text><text x="187" y="94">ownership</text><text x="187" y="116">contract</text><text x="187" y="138">isolation</text><text x="187" y="160">sharing</text><text x="352" y="70">3 cover 35</text><text x="352" y="90">domains</text><text x="352" y="160">no owner</text><text x="352" y="180">fix first</text><text x="517" y="72">wave 1: 8</text><text x="517" y="98">wave 2: 16</text><text x="517" y="124">wave 3: 20</text></g>
<g class="dg-line"><line x1="150" y1="105" x2="175" y2="105"/><line x1="315" y1="60" x2="340" y2="60"/><line x1="315" y1="150" x2="340" y2="150"/><line x1="480" y1="60" x2="505" y2="60"/></g></svg>'''},
        {'id': 'realtime', 'title': '"We need it in seconds"',
         'caption': 'From the lab: ten domains asked for streaming. Their readers needed it for three.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="rt-t rt-d" class="dg">
<title id="rt-t">Streaming requests after asking the readers</title>
<desc id="rt-d">Ten domains asked for streaming. After asking their readers, 3 still need streaming (payments, fraud and stock), 4 need hourly change data capture (web shop, delivery, pricing and search), and 3 need daily batch (app, marketing and promotions).</desc>
<rect class="dg-warn" x="10" y="20" width="600" height="34" rx="4"/><rect class="dg-warn" x="10" y="80" width="180" height="34" rx="4"/><rect class="dg-box" x="200" y="80" width="240" height="34" rx="4"/><rect class="dg-acc" x="450" y="80" width="160" height="34" rx="4"/>
<g class="dg-txt"><text x="22" y="42">asked for streaming: 10 domains</text><text x="22" y="102">streaming: 3</text><text x="212" y="102">change data capture: 4</text><text x="462" y="102">batch: 3</text></g>
<g class="dg-mut"><text x="22" y="138">payments, fraud, stock</text><text x="212" y="138">web shop, delivery, pricing, search</text><text x="462" y="138">app, marketing, promotions</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Apply explicit selection rules to 50 domains, find the templates and blockers, test real-time claims and plan waves.',
        'setup': '<p>Python 3.10 or later. Nothing to install. The domains and their facts are fictional but typical of a large retailer.</p>',
        'steps': [
            '<strong>Read</strong> <code>domains.py</code>. Which facts would you collect from a real domain, and from whom?',
            '<strong>Read</strong> <code>selector.py</code>. Pick one rule you disagree with and say why.',
            '<strong>Run</strong> <code>python selection_lab.py</code>. Which three templates would you build first?',
            '<strong>Change a threshold</strong>: contracts from 4 readers to 6. How many contracts are left, and which domains drop out?',
            '<strong>Part 4</strong>: write the question you would ask a domain that says it needs data "in real time".',
            '<strong>Write the message</strong> to the programme sponsor about the six blocked domains, in five sentences.',
        ],
        'code': [
            tested('domains.py: 50 domains and their facts', 'pattern_selection/domains.py'),
            tested('selector.py: rules, templates and waves', 'pattern_selection/selector.py'),
            tested('selection_lab.py', 'pattern_selection/selection_lab.py', 'pattern_selection/selection_lab'),
            tested('test_selection.py', 'pattern_selection/test_selection.py'),
        ],
        'verify': ul('Ingestion: 24 batch, 16 CDC, 10 streaming; 25 contracts; 10 separate workspaces.', '10 templates, the three largest covering 35 domains.', 'Six blocked domains, including pricing (read by 9) and ledger (read by 8).', 'Streaming falls from 10 to 3 after asking the readers; waves of 8, 16 and 20.'),
        'extend': ul('Run the rules with every threshold one step higher and lower, and list domains whose design changes.', 'Add a cost estimate per template and give the board a total per wave.'),
    },
    'scenarios': [
        {'id': 'sc-favourite', 'title': 'The architecture chosen in a keynote', 'industry': 'Retail', 'kind': 'Selection method', 'context': 'A new head of data announced a full data mesh for all domains.', 'architecture': 'Planned: every domain owns its products from day one.', 'volume': 'Illustrative.',
         'problem': 'After nine months, four domains had products; the rest waited for engineers they did not have.', 'symptoms': ul('Central team disbanded into domains.', 'Domains without skills produced nothing.'), 'impact': 'Reporting got worse than before.',
         'investigation': ol('Listed skills per domain: few had any.'), 'root_cause': 'One pattern was chosen for all, without looking at the facts of each domain.', 'mitigation': 'Re-formed a central team to serve domains without skills.',
         'solution': 'Selection rules per domain: domain-owned products where skills and readers justify it, central service elsewhere, reviewed each quarter.',
         'steps': ol('Collect facts per domain.', 'Write rules.', 'Apply and review with domains.', 'Revisit quarterly.'), 'code': tested('Ownership rule', 'pattern_selection/selector.py'),
         'alternatives': ul('A central platform with a mesh pilot.'), 'tradeoffs': 'A mixed model is harder to describe in one slide.', 'validation': 'Products delivered per quarter.', 'monitoring': 'Domains per ownership model.',
         'interview': '"We chose the pattern before we looked at the domains."'},
        {'id': 'sc-realtime', 'title': 'Ten streams, three needed', 'industry': 'Retail', 'kind': 'Requirements', 'context': 'Ten domains asked for real-time data.', 'architecture': 'Planned: streaming for all ten.', 'volume': 'Illustrative.',
         'problem': 'The streaming estimate was larger than the rest of the platform.', 'symptoms': ul('Requirements said "real time" without a number.'), 'impact': 'The budget was at risk.',
         'investigation': ol('Asked each domain who reads its data and how quickly they act on it.'), 'root_cause': '"Real time" was a wish, not a reader\'s need.', 'mitigation': 'Paused the streaming design.',
         'solution': 'Three domains stream. Four use hourly change data capture. Three use daily batch. Each requirement states a number and the reader who needs it.',
         'steps': ol('Ask who reads and when they act.', 'Write freshness as a number.', 'Choose the cheapest pattern that meets it.', 'Review when readers change.'), 'code': tested('Checking claims against readers', 'pattern_selection/selector.py'),
         'alternatives': ul('Micro-batches every few minutes as a middle step.'), 'tradeoffs': 'Some domains feel downgraded.', 'validation': 'Readers confirm the chosen freshness is enough.', 'monitoring': 'Freshness achieved against stated need.',
         'interview': '"Real time was a wish until we asked who acts on it."'},
        {'id': 'sc-owners', 'title': 'The most-read data with no owner', 'industry': 'Retail', 'kind': 'Ownership', 'context': 'Pricing and the ledger had no named data owner.', 'architecture': 'Both read by many other domains.', 'volume': 'Illustrative.',
         'problem': 'Nobody could approve definitions or changes for them.', 'symptoms': ul('Disputes about price history.', 'Ledger extracts changed without notice.'), 'impact': 'Nine and eight domains depended on data nobody answered for.',
         'investigation': ol('Listed domains without owners and how many others read them.'), 'root_cause': 'Ownership had never been assigned for data, only for systems.', 'mitigation': 'The sponsor named interim owners.',
         'solution': 'Blocked domains form their own group, handled before any wave. Owners are named by the sponsor, with time and goals, before design starts.',
         'steps': ol('Find domains without owners.', 'Rank by readers.', 'Escalate to the sponsor.', 'Start only with an owner.'), 'code': snippet('Domains without owners, most read first', '''SELECT d.name, count(r.reader) AS readers
FROM domain d
LEFT JOIN domain_reader r ON r.domain = d.name
WHERE d.owner IS NULL
GROUP BY d.name
ORDER BY readers DESC;'''),
         'alternatives': ul('A central team as owner until the business names one.'), 'tradeoffs': 'Delay for those domains.', 'validation': 'All domains have an owner before their wave.', 'monitoring': 'Domains without owners.',
         'interview': '"No pattern fixes a missing owner."'},
    ],
    'questions': [
        Q(1, 'E', 'facts', 'Conceptual', 'Which facts about a domain drive its architecture choices?', 'Freshness, readers, skills, rules.', 'How fresh its readers need data, how many other domains read it, the skills in the domain, whether it is regulated, whether it shares with partners, and whether it has an owner.', 'Patterns are answers to these facts.', 'Volume and change rate too.', 'Starting from the technology.', 'Facts first, patterns second.'),
        Q(2, 'E', 'templates', 'Multiple choice', 'Why does the platform offer templates instead of designing each domain?', 'Scale.', 'So that one platform team can serve 50 domains with a few well-supported combinations.', 'Few templates cover most domains.', 'None needed.', 'Designing 50 bespoke solutions.', 'Build few, serve many.', '#lab',
          options=['To look modern', 'So that one platform team can serve 50 domains with a few well-supported combinations', 'Because domains cannot choose', 'To avoid contracts'], answer=1),
        Q(3, 'E', 'blocked', 'Conceptual', 'Why are domains without owners handled before any wave?', 'Who answers?', 'Without an owner nobody can approve definitions, changes or quality. Building products for them creates heavily used data with nobody responsible.', 'Ownership is a precondition.', 'An interim owner.', 'Starting and hoping an owner appears.', 'No owner, no start.'),
        Q(4, 'E', 'realtime', 'Conceptual', 'A domain says it needs data in real time. What do you ask?', 'Who acts?', 'Who reads the data, how quickly they act on it, and what it costs them if it is an hour or a day old. Then write freshness as a number.', 'Freshness is a reader\'s need.', 'Offer a cheaper middle step.', 'Accepting "real time" as stated.', 'Ask who acts, and when.', '#lab'),
        Q(5, 'I', 'contract-rule', 'Scenario', 'The contract rule says: read by 4 or more domains, regulated, or shared with partners. A domain read by 3 others asks why it needs no contract. What do you answer?', 'Thresholds are judgements.', 'The rule focuses effort where breakage hurts most. With 3 readers, direct agreement is still manageable. If one of those readers is critical, or the number grows, the domain moves over the line. It may also choose a contract voluntarily.', 'Rules must be explainable and revisable.', 'Weight readers by importance.', 'Defending the number as exact.', 'Explain the purpose of the threshold.', '#concepts'),
        Q(6, 'I', 'sql', 'SQL', 'domain(name, owner) and domain_reader(domain, reader). List domains without an owner, most read first.', 'Left join and count.', 'SELECT d.name, count(r.reader) AS readers\nFROM domain d\nLEFT JOIN domain_reader r ON r.domain = d.name\nWHERE d.owner IS NULL\nGROUP BY d.name\nORDER BY readers DESC;', 'Most-read unowned data is the biggest risk.', 'Add regulated status to the ranking.', 'An inner join, which hides unowned domains with no readers.', 'Rank blockers by impact.', '#scenarios',
          output="With pricing read by 9, ledger by 8 and treasury by 3: ('pricing', 9), ('ledger', 8), ('treasury', 3)."),
        Q(7, 'I', 'coding', 'Coding', 'Write a function that returns a domain\'s ingestion pattern from its claimed freshness and the freshness its readers need, choosing the slower of the two.', 'Order the options.', "ORDER = {'day': 0, 'hour': 1, 'seconds': 2}\n\ndef ingestion(claimed, readers_need):\n    need = min(claimed, readers_need, key=ORDER.get)\n    return {'day': 'batch', 'hour': 'cdc', 'seconds': 'streaming'}[need]", 'Never build faster than any reader needs.', 'Add a minutes level for micro-batches.', 'Taking the claim at face value.', 'The slower of claim and need.', '#lab',
          output="ingestion('seconds', 'hour') returns 'cdc'; ingestion('seconds', 'seconds') returns 'streaming'."),
        Q(8, 'I', 'waves', 'Scenario', 'Why should the most-read domains come in the first wave?', 'Others depend on them.', 'They create the shared identifiers, contracts and products that other domains build on, and they bring the largest benefit early. Their problems also teach the most about the platform.', 'Foundations first.', 'A pilot with a small, keen domain first.', 'Starting with the easiest domains only.', 'Build what others will need.', '#lab'),
        Q(9, 'A', 'sensitivity', 'Architecture design', 'How do you show the board that your selection is not arbitrary?', 'Rules and sensitivity.', 'Show the facts register and the rules, explain each rule\'s purpose, and show what changes when thresholds move one step. Domains near a threshold are discussed individually. Record the rules as architecture decisions.', 'Transparent rules build trust.', 'Have domains confirm their facts.', 'Showing only the result.', 'Facts, rules, sensitivity.', '#concepts'),
        Q(10, 'A', 'short-list', 'Technology selection', 'Which patterns from this module would you make standard for Meridale, and which not?', 'Few, well supported.', 'Standard: one lakehouse with a medallion layout; batch, CDC and streaming templates; contracts for most-read, regulated and partner products; a shared multi-tenant platform with separate workspaces for regulated domains; live shares for partners; a small published language. Not standard: virtualisation as main path (use for exploration and migration), lambda with two code paths, a full mesh for all.', 'Patterns are chosen for the facts.', 'Add domain-owned products as domains become ready.', 'Adopting every pattern.', 'Standardise few, allow exceptions with reasons.', '#concepts'),
        Q(11, 'A', 'mesh-ready', 'Scenario', 'Only 4 of 50 domains qualify for domain-owned products. Is the programme a mesh?', 'Goal, not start.', 'Not yet, and that is fine. Four domains own products, the rest are served centrally on the same platform with the same rules. As domains gain skills and readers, they move. The shared rules, contracts and language are what make that move possible later.', 'A mesh can grow from a central start.', 'Train engineers in domains.', 'Forcing ownership on unready domains.', 'Grow into it.', '#lab'),
        Q(12, 'A', 'templates-count', 'Scenario', '10 templates are needed, but the three largest cover 35 domains. How do you sequence platform work?', 'Pareto.', 'Build and harden the three largest first, matching the first waves. Build the others when the domains that need them reach their wave. Where a template serves one domain, ask whether a near template could serve it instead.', 'Platform effort follows demand.', 'Composable building blocks instead of templates.', 'Building all ten before any domain starts.', 'Build templates in the order domains need them.', '#lab'),
        Q(13, 'X', 'board', 'Open-ended', 'The board asks for "a modern data architecture in two years". How do you respond?', 'Make it concrete.', 'Translate it into outcomes: which questions get answered faster, which risks fall. Show the facts, rules and resulting plan: templates, blockers, waves, cost per wave. Promise wave 1 outcomes in months, and review the rest quarterly. Avoid promising a named pattern for all.', 'Outcomes and a plan beat a label.', 'Pilot one wave before committing.', 'Promising a pattern instead of outcomes.', 'Outcomes, rules, waves.', '#concepts'),
        Q(14, 'X', 'change', 'Architecture design', 'A year later, a new regulation applies to 8 more domains. How does your approach handle it?', 'Facts change, rules apply.', 'Update the facts register, rerun the rules: those domains move to separate workspaces and need contracts. The templates already exist, so the work is migration, planned as a small wave. Record the change and its reason.', 'Rules make change routine.', 'A dedicated compliance wave.', 'Redesigning the architecture.', 'Update facts, rerun, migrate.', '#concepts'),
        Q(15, 'X', 'reflect', 'Open-ended', 'What is the most important lesson of this module, in your own words?', 'Patterns serve facts.', 'Each pattern solves a specific problem at a cost. A good architecture applies each where its problem exists, explains why with rules, keeps the number of variants small, and fixes ownership and language before technology.', 'The skill is selection, not knowledge of names.', 'None needed.', 'Naming a favourite pattern.', 'Right pattern, right place, stated reason.', '#concepts'),
    ],
    'mistakes': [
        M('One pattern for all domains', 'It makes a clear story.', 'Unready domains stall.', 'Rules per domain.', 'Very uniform organisations.'),
        M('Accepting "real time" as stated', 'Domains know their needs.', 'Expensive streams with daily readers.', 'Ask who acts, and when.', 'Fraud and payments.'),
        M('Starting without owners', 'Delay looks bad.', 'Products nobody answers for.', 'Fix ownership first.', 'Interim owners with a date.'),
        M('A bespoke design per domain', 'Each is special.', 'The platform team cannot support 50 designs.', 'A few templates.', 'Real exceptions with reasons.')],
    'decision': {'intro': 'Selection rules used for Meridale.', 'rows': [
        ('Readers need seconds', 'Streaming', 'Otherwise CDC for hourly, batch for daily.'),
        ('Strong skills and read by 4 or more', 'Domain-owned product', 'Otherwise served centrally.'),
        ('Read by 4 or more, regulated, or shared', 'Contract', 'Breakage hurts most.'),
        ('Regulated', 'Separate workspace', 'Stronger isolation.'),
        ('No owner', 'Blocked, fix first', 'No pattern fixes it.')]},
    'assessment': {
        'quiz': [
            Z('Streaming', 'How many domains needed streaming after asking their readers?', ['3', '10', '0', '7'], 'Payments, fraud and stock.'),
            Z('Templates', 'How many templates covered all 50 domains?', ['10', '50', '3', '5'], 'And 3 covered 35.'),
            Z('Blocked', 'Why were pricing and the ledger a special concern among blocked domains?', ['Many other domains read them', 'They were regulated', 'They were too large', 'They used streaming'], 'Read by 9 and 8.'),
            Z('Owned', 'How many domains qualified for domain-owned products?', ['4', '50', '40', '10'], 'Strong skills and enough readers.'),
            Z('Wave 1', 'What qualified a domain for wave 1?', ['Read by 6 or more other domains, with an owner', 'Being regulated', 'Having no readers', 'Asking for streaming'], 'Foundations first.'),
            Z('Method', 'Why write selection as rules rather than choose by hand?', ['Rules can be explained, challenged and rerun', 'Rules are always right', 'It is faster to read', 'Boards prefer code'], 'Transparency and change.')],
        'assignment': '<p>For an organisation you know (or a fictional one with at least 20 domains), build a facts register and write selection rules for ingestion, ownership, contracts, isolation and sharing. Apply them, count templates, list blockers and plan waves. Test at least one requirement against its readers, and show how results change when one threshold moves. Finish with a one-page summary for a board, with outcomes for the first wave.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: facts register 2, explicit rules with reasons 3, templates, blockers and waves 3, sensitivity and board summary 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Facts first, patterns second.', 'Write choices as rules.', 'Few templates serve many domains.', 'Ask who acts, and when.', 'No owner, no start.'],
        'terms': [('Facts register', 'What is known about each domain.'), ('Selection rule', 'Facts mapped to a pattern.'), ('Template', 'A ready-made combination of patterns.'), ('Wave', 'Domains delivered together.'), ('Blocker', 'A precondition not met.')],
        'configs': [('Freshness', 'number and reader per domain', 'Not "real time"'), ('Contract threshold', 'read by 4 or more, regulated, partners', 'Review sensitivity'), ('Wave 1', 'read by 6 or more, owner named', 'Foundations first')],
        'practices': ['Rerun the rules every quarter.', 'Discuss domains near thresholds.', 'Build templates in wave order.'],
        'talking': ['We chose the pattern before we looked at the domains.', 'Real time was a wish until we asked who acts on it.', 'No pattern fixes a missing owner.']},
    'references': [
        {'title': 'Big data architectures (Azure Architecture Center)', 'url': 'https://learn.microsoft.com/en-us/azure/architecture/databases/guide/big-data-architectures', 'version': 'current', 'note': 'An overview of batch, streaming and combined architectures.'},
        {'title': 'Data Mesh Principles and Logical Architecture (Zhamak Dehghani)', 'url': 'https://martinfowler.com/articles/data-mesh-principles.html', 'version': '2020', 'note': 'For judging when domain ownership fits.'},
        {'title': 'Architecture decision records (adr.github.io)', 'url': 'https://adr.github.io/', 'version': 'current', 'note': 'For recording selection rules and their reasons.'}],
}
