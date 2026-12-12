"""Chapter: ADM Phases B and C, business, data and application architecture (Module 6).

Original explanations, examples and diagrams. Tested code: tools/course_code/is_architecture. Northmoor Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'adm-business-information-systems',
    'title': 'ADM in Depth: Phases B and C, Business, Data and Application Architecture',
    'description': 'Go from business activities to data and application matrices, find ownership conflicts, and prove a canonical '
                   'model with an executable mapping.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'TOGAF Standard, 10th Edition. Lab: Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 50,
    'prerequisites': ['ADM Preliminary Phase and Phase A (this module). Conformed dimensions and keys (Module 1).'],
    'objectives': [
        'Choose the few Phase B results that a data programme needs.',
        'Build an application and data matrix and read its warnings.',
        'Decide whether to start Phase C with data or with applications.',
        'Write source-to-target mappings that can be run and reconciled.',
        'State what a Phase C target must settle before technology is discussed.',
    ],
    'why': '<p>Northmoor\'s liquidity report needs a 70-minute manual fix each morning. The vision said that no tool would remove it. Phases B and C show why. The UK calls an account "closed" on the day the customer asks. Poland waits until the balance is zero. Two business rules, two data '
           'definitions and two applications meet in one workbook.</p>'
           '<p>This is where data architects earn their place in the ADM. The lab has two parts: a matrix that shows ownership problems without reading any code, and a mapping that really loads accounts from two countries into one model and accounts for every row and every penny.</p>',
    'roles': ['Data Architect', 'Business Architect', 'Application Architect', 'Data Engineer'],
    'outcomes': ['A create, read, update, delete matrix with findings.', 'An executable source-to-target mapping.', 'A Phase C target that others can build from.'],
    'concepts': {
        'simple': ul(
            '<strong>Phase B, Business Architecture</strong>: what the business does and wants to do: capabilities, value streams, processes, roles and information.',
            '<strong>Phase C, Information Systems Architectures</strong>: data architecture and application architecture, in either order or together.',
            '<strong>Data entity</strong>: something the business keeps information about, such as an account.',
            '<strong>Matrix</strong>: a table that relates two kinds of thing, for example applications and data entities.',
            '<strong>CRUD</strong>: create, read, update, delete. Who does what to the data?',
            '<strong>System of record</strong>: the agreed source for a fact.'),
        'intermediate': '''
<p><strong>Take from Phase B what the data needs.</strong> A data programme rarely needs every process diagram. It needs the capabilities in scope, the value stream with its waiting points, who owns each decision, and the words people use. For Northmoor the key finding was one sentence: "closed" has two meanings.</p>
<p><strong>In Phase C, describe today and the target,</strong> then compare. Useful data results are a list of entities with owners, a logical model, a matrix of applications and data, and pictures of how data moves, who may see it and how it will migrate. TOGAF lists more. Choose those that answer a stakeholder's question.</p>
<p><strong>The matrix speaks quickly.</strong> In the lab it shows customer created in three applications, accounts and balances in two, a workbook that changes balances it does not own, and an exchange rate that arrives from nowhere on the map. Each line is a conversation to have, found in minutes.</p>''',
        'advanced': '''
<p><strong>Data first or applications first?</strong> The standard allows both. Start with data when several applications must share meaning, as here, or when packages will be replaced but the data will remain. Start with applications when a large package brings its own data model and you must live with it. Then check each against the other.</p>
<p><strong>Make the mapping executable.</strong> A mapping in a spreadsheet is an opinion. In the lab it is data: each target column has a source column and a rule. Running it shows what reading does not. Polish amounts use a decimal comma and a space. Local account number 10001 exists in both countries, so the key must
include the source. A status code 7 has no meaning that anybody recorded.</p>
<p><strong>Reject, count and explain.</strong> The unknown code is not turned into "active". The row is rejected with a reason, and the reconciliation shows it by source and currency. Loaded plus rejected equals source, and the unexplained difference is zero.</p>
<p><strong>Every unmapped column is a decision.</strong> The UK's BRANCH has no target. Perhaps nobody needs it. Perhaps the regulator does. The lab reports it, and someone must answer.</p>''',
        'architect': '''
<p><strong>What Phase C must settle.</strong> Before technology: which entities are shared, what each means, who owns each, which system is the record for each attribute, how records are identified across countries, what quality is required, how long data is kept and who may see it. If these are open in Phase D, the platform choice
will answer them by accident.</p>
<p><strong>Keep the canonical model thin.</strong> Include what is shared: identity, status, currency, balance, dates. Leave local detail in local models, reachable by key. Attempts to model the whole bank have ended many programmes.</p>
<p><strong>Ownership is a Phase B result that Phase C uses.</strong> A data owner is a person in the business with the right to decide. If the matrix shows three creators of customer, the business has to choose, with your evidence in front of it. An architect who chooses alone will be ignored by two of the three.</p>
<p><strong>Show the difference as a rule.</strong> For status, Northmoor kept two attributes: closing requested and closed with zero balance. Neither country was wrong. The model had been too small for the truth.</p>''',
    },
    'diagrams': [
        {'id': 'matrix', 'title': 'Application and data matrix, with warnings',
         'caption': 'From the lab (a selection). C create, R read, U update, D delete. Highlighted cells need a conversation.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="mx-t mx-d" class="dg">
<title id="mx-t">CRUD matrix of applications and data entities</title>
<desc id="mx-d">Customer is created by core UK, core PL and CRM. Account and balance are created by core UK and core PL. The liquidity workbook updates balance although it does not create it.</desc>
<g class="dg-txt"><text x="170" y="22">customer</text><text x="330" y="22">account</text><text x="490" y="22">balance</text><text x="10" y="57">core UK</text><text x="10" y="102">core PL</text><text x="10" y="147">CRM</text><text x="10" y="192">liquidity workbook</text></g>
<g class="dg-warn"><rect x="165" y="32" width="145" height="38" rx="2"/><rect x="165" y="77" width="145" height="38" rx="2"/><rect x="165" y="122" width="145" height="38" rx="2"/><rect x="485" y="167" width="145" height="38" rx="2"/></g>
<g class="dg-box"><rect x="165" y="167" width="145" height="38" rx="2"/><rect x="325" y="32" width="145" height="38" rx="2"/><rect x="325" y="77" width="145" height="38" rx="2"/><rect x="325" y="122" width="145" height="38" rx="2"/><rect x="325" y="167" width="145" height="38" rx="2"/><rect x="485" y="32" width="145" height="38" rx="2"/><rect x="485" y="77" width="145" height="38" rx="2"/><rect x="485" y="122" width="145" height="38" rx="2"/></g>
<g class="dg-txt"><text x="180" y="56">C R U</text><text x="180" y="101">C R U</text><text x="180" y="146">C R U</text><text x="340" y="56">C R U D</text><text x="340" y="101">C R U D</text><text x="500" y="56">C U</text><text x="500" y="101">C U</text><text x="500" y="191">R U</text></g></svg>'''},
        {'id': 'mapping', 'title': 'Two sources, one account model, nothing lost',
         'caption': 'From the lab. Six rows arrive, five are loaded, one is rejected with a reason.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="mp6-t mp6-d" class="dg">
<title id="mp6-t">Source to target mapping with reconciliation</title>
<desc id="mp6-d">Core UK sends three rows with status A or C and balance in pence. Core PL sends three rows with status 1, 0 or 7 and a decimal comma. Rules convert them. Five rows reach the canonical account table and one row with code 7 is rejected. Unexplained difference is zero.</desc>
<g class="dg-box"><rect x="10" y="20" width="160" height="60" rx="4"/><rect x="10" y="105" width="160" height="60" rx="4"/></g><rect class="dg-acc" x="225" y="55" width="130" height="74" rx="4"/><rect class="dg-acc" x="420" y="20" width="210" height="64" rx="4"/><rect class="dg-warn" x="420" y="105" width="210" height="64" rx="4"/>
<g class="dg-txt"><text x="22" y="44">core UK: 3 rows</text><text x="22" y="129">core PL: 3 rows</text><text x="237" y="80">rules</text><text x="432" y="44">account: 5 rows</text><text x="432" y="129">rejected: 1 row</text></g>
<g class="dg-mut"><text x="22" y="66">A, C; 125050</text><text x="22" y="151">1, 0, 7; 4 310,25</text><text x="237" y="102">one per column</text><text x="432" y="66">key: source + number</text><text x="432" y="151">code 7 has no mapping</text></g>
<g class="dg-line"><line x1="170" y1="50" x2="225" y2="80"/><line x1="170" y1="135" x2="225" y2="105"/><line x1="355" y1="80" x2="420" y2="52"/><line x1="355" y1="105" x2="420" y2="135"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Read an ownership matrix, then load two countries into one account model and reconcile it.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>CRUD</code> in <code>matrix.py</code> and mark what worries you. Then run <code>python is_lab.py</code> and compare with section 1.',
            '<strong>Choose one finding</strong> and write the question you would ask, and whom.',
            '<strong>Read the two mappings</strong> in <code>mapping.py</code>. Which differences between the countries would a spreadsheet have hidden?',
            '<strong>Resolve code 7</strong>: invent a meaning, add it, and watch the reconciliation change.',
            '<strong>Look at account 20002</strong>: closed, with a balance of -15.00. Which country\'s rule allows that, and what would you ask?',
            '<strong>Split the status</strong> into "closing requested" and "closed at zero balance" in both mappings. What can no longer be derived from one code?',
        ],
        'code': [
            tested('matrix.py: the application and data matrix', 'is_architecture/matrix.py'),
            tested('mapping.py: executable mappings and reconciliation', 'is_architecture/mapping.py'),
            tested('is_lab.py', 'is_architecture/is_lab.py', 'is_architecture/is_lab'),
            tested('test_is.py', 'is_architecture/test_is.py'),
        ],
        'verify': ul('Five findings in the matrix.', 'BRANCH is the only unmapped column.', 'Five accounts are loaded and one is rejected because of code 7.', 'The unexplained difference is 0 for every source and currency.'),
        'extend': ul('Generate a readable mapping document from <code>MAPPINGS</code>, so that the document cannot disagree with the code.', 'Add a third country with day and month swapped, and a test that would notice.'),
    },
    'scenarios': [
        {'id': 'sc-closed', 'title': 'Two meanings of "closed"', 'industry': 'Banking', 'kind': 'Business rule', 'context': 'A morning report needed manual correction every day.', 'architecture': 'Two core systems feeding a workbook.', 'volume': 'Illustrative.', 'problem': 'Totals differed from the general ledger.', 'symptoms': ul('Negative balances on closed accounts.', 'Corrections made by one expert.'),
         'impact': 'An hour of work each morning, and a dependency on one person.', 'investigation': ol('Listed a week of corrections.', 'Grouped them by reason: 80% concerned account status.'), 'root_cause': 'Each country had its own rule for "closed", and the shared model had only one status.', 'mitigation': 'Wrote the correction rules down.',
         'solution': 'Two attributes in the shared model, agreed by both account owners, and a rule for which one the report uses.', 'steps': ol('Agree the meanings.', 'Extend the model.', 'Change both mappings.', 'Compare with the manual result for ten days.'), 'code': snippet('One code became two facts', '''closing_requested_on   date, empty if not requested
zero_balance_on        date, empty while a balance remains
in_liquidity_report  = zero_balance_on IS NULL''', 'text'),
         'alternatives': ul('One country changes its rule. This is a business project with a much longer timescale.'), 'tradeoffs': 'Users must learn two terms instead of one.', 'validation': 'Ten days with no manual correction.', 'monitoring': 'Number of corrections per day, with a target of zero.', 'interview': '"Neither country was wrong. The model was too small for the truth."'},
        {'id': 'sc-canonical', 'title': 'The model of the whole bank', 'industry': 'Banking', 'kind': 'Model scope', 'context': 'Phase C aimed at a full enterprise model.', 'architecture': '14 countries and 400 applications.', 'volume': 'Illustrative: 1,100 entities.', 'problem': 'After 14 months it was still being reviewed.', 'symptoms': ul('Projects did not wait.', 'Review meetings on 40 attributes a week.'), 'impact': 'No programme used it.',
         'investigation': ol('Counted which entities two or more countries actually exchanged: 23.'), 'root_cause': 'The scope was "everything" instead of "what is shared".', 'mitigation': 'Published those 23 as a draft.', 'solution': 'A thin shared core with keys to local models, extended only when a real exchange needs it.', 'steps': ol('List real exchanges.', 'Model what crosses borders.', 'Prove it with one mapping.', 'Extend on demand.'),
         'code': snippet('Thin core, local detail', '''shared.account    source, local_no, customer_key, currency, balance_minor, status, opened_on
local_uk.account  ACNO, ..., BRANCH, overdraft terms, sort code
join on (source = 'core UK', local_no = ACNO)''', 'text'),
         'alternatives': ul('An industry model as a starting point, reduced to what you need.'), 'tradeoffs': 'Some questions need local data.', 'validation': 'Two countries loaded and reconciled.', 'monitoring': 'Entities in the core that nobody reads.', 'interview': '"We modelled the borders, not the countries."'},
        {'id': 'sc-mapping-doc', 'title': 'A mapping document that nobody ran', 'industry': 'Insurance', 'kind': 'Source-to-target mapping', 'context': 'Analysts delivered 60 pages of mappings.', 'architecture': 'Three policy systems into one model.', 'volume': 'Illustrative.', 'problem': 'The first load rejected 12% of the policies.', 'symptoms': ul('Codes that were not in the document.', 'Dates read with day and month swapped.'), 'impact': 'Eight weeks of delay.',
         'investigation': ol('Grouped the rejects by rule.', 'Profiled the real codes in each source.'), 'root_cause': 'The mappings were written from manuals, and had never met real data.', 'mitigation': 'Added the 20 most frequent codes.', 'solution': 'Mappings as data in the repository, run against a masked sample from the first week, with rejects reported by reason.', 'steps': ol('Profile the source first.', 'Write rules as data.', 'Run daily.', 'Agree rejects with the owner.'),
         'code': tested('Rules that run', 'is_architecture/mapping.py'), 'alternatives': ul('A mapping tool that generates code.'), 'tradeoffs': 'Analysts need help with the format at first.', 'validation': 'Loaded plus rejected equals source, by currency or product.', 'monitoring': 'Rejects by reason, and new codes.', 'interview': '"A mapping is finished when it has run on real data, and every reject has a reason."'},
    ],
    'questions': [
        Q(1, 'E', 'phase', 'Conceptual', 'What does Phase C cover?', 'Two architectures.', 'Data architecture and application architecture, together called information systems architectures.', 'They can be developed in either order.', 'Some teams plan them as C1 and C2.', 'Including servers and networks, which belong to Phase D.', 'Data and applications, before technology.'),
        Q(2, 'E', 'crud', 'Multiple choice', 'A matrix shows an entity that is created in three applications. What does it mean?', 'Is it always an error?', 'There may be three sources of truth, so ownership must be clarified.', 'It is a warning, not a verdict.', 'It can be fine when the applications serve separate populations.', 'Merging the applications at once.', 'Several creators need one owner.', '#lab',
          options=['The entity should be deleted', 'The matrix is wrong', 'Ownership must be clarified', 'Performance will be poor'], answer=2),
        Q(3, 'E', 'record', 'Conceptual', 'What is a system of record?', 'For a fact, not for a company.', 'The agreed authoritative source for a certain piece of data, often decided by attribute.', 'When copies differ, it decides which is right.', 'E-mail from the CRM, legal name from the KYC system.', 'Choosing one system for everything.', 'The agreed source for a fact.'),
        Q(4, 'E', 'owner', 'Conceptual', 'Who should own the definition of account status?', 'Right to decide.', 'A person in the business who is responsible for accounts, supported by the data architect.', 'Definitions affect customers and money.', 'A joint decision by two country owners, with an appeal route.', 'Giving it to the database team.', 'Business owns meaning.', '#concepts'),
        Q(5, 'I', 'key', 'Debugging', 'After loading two countries, one account has disappeared and no error was reported. Where do you look?', 'Local numbers.', 'At the key. Account number 10001 exists in both countries, so a key on the number alone overwrites one with the other. Use source and number.', 'Local identifiers are unique only locally.', 'Issue a shared surrogate key, with a mapping table.',
          'Blaming the extract.', 'Local keys need their source.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', "Convert a Polish amount such as '4 310,25' into minor units (431025) without floating point.", 'Decimal.', "from decimal import Decimal\n\ndef polish_amount(text):\n    return int(Decimal(text.replace('\\u00a0', '').replace(' ', '').replace(',', '.')) * 100)", 'Decimal keeps the exact value. Sources often use a '
          'non-breaking space as well.', 'Locale-aware parsing, if it is installed the same way everywhere.', 'float(...) * 100, which turns 0.29 into 28 after int().', 'Exact types for money, from the first step.', '#lab', output="polish_amount('4 310,25') returns 431025 and polish_amount('0,29') returns 29."),
        Q(7, 'I', 'reject', 'Scenario', 'A colleague suggests mapping unknown status codes to "active" so that nothing is lost. What do you answer?', 'Lost or wrong?', 'That turns a visible gap into invisible wrong data. Reject with a reason, report it by source, and ask the owner for the meaning.', 'Nothing is lost either way, but only one way is honest.', 'Load with '
          'status "unknown", if users can handle it.', 'Choosing the most frequent value.', 'Make the unknown visible.', '#lab'),
        Q(8, 'I', 'first', 'Technology selection', 'When would you start Phase C with applications and not with data?', 'Who brings the model?', 'When a package that is already chosen brings its own data model, or when the question is mainly which systems to keep.', 'You then map the package\'s model to the shared one.', 'Work on both in short steps.', 'Always starting with your own '
          'speciality.', 'Start where the fixed constraint is.', '#concepts'),
        Q(9, 'A', 'sql', 'SQL', 'source_account(source, currency, balance) and account(source, currency, balance) hold the same unit. Show groups where the counts or totals differ, including groups missing on one side.', 'Add with opposite signs.',
          'SELECT source, currency, sum(n) AS row_difference, sum(total) AS money_difference\nFROM (SELECT source, currency, count(*) AS n, sum(balance) AS total FROM source_account GROUP BY source, currency\n      UNION ALL\n      SELECT source, currency, -count(*), -sum(balance) FROM account GROUP BY source, currency) d\nGROUP BY source, currency\nHAVING sum(n) <> 0 OR sum(total) <> 0\nORDER BY source, currency;',
          'Union with opposite signs also finds groups that exist on one side only.', 'FULL OUTER JOIN.', 'Comparing grand totals, where errors can cancel out across currencies.', 'Compare by the group that must match.', '#lab', output='For the lab data: core PL, EUR, 1, 100000 (the rejected row).'),
        Q(10, 'A', 'workbook', 'Scenario', 'The matrix shows a workbook that updates balances it does not create. What does that tell you about Phase B?', 'Why do people do it?', 'That a business rule is being applied by hand outside the systems. Find the rule, its owner and its reason, and then decide where it belongs.', 'Manual changes are often undocumented requirements.', 'Keep a '
          'controlled adjustment process, with approval and a trail.', 'Forbidding the workbook.', 'A manual fix is a requirement in disguise.', '#scenarios'),
        Q(11, 'A', 'unmapped', 'Scenario', 'Forty source columns have no target. How do you handle them?', 'Decide, do not drop.', 'List them with a profile (filled, distinct values, use in reports), propose "not needed", "local only" or "add to the model" for each, and let the owner confirm. Keep raw copies meanwhile.', 'A column left out by accident is found years later, in an audit.', 'Keep all of them in a '
          'local table, reachable by key.', 'Ignoring empty ones without checking history.', 'Every unmapped column gets a decision.', '#lab'),
        Q(12, 'A', 'artifacts', 'Configuration', 'Choose five Phase B and C results for Northmoor\'s liquidity cycle, and say who uses each.', 'Who reads it?', 'For example: value stream with waiting points (treasury), entity list with owners (business owners), application and data matrix (architects), logical model with definitions (engineers), mapping with reconciliation (engineers and audit).', 'Each '
          'result has a reader and a decision.', 'Add a data security view if personal data is involved.', 'Producing every catalogue in the standard.', 'A result without a reader is waste.', '#concepts'),
        Q(13, 'X', 'conflict', 'Architecture design', 'Three applications create customers, and each owner insists on being the source of truth. Design a way forward.', 'By attribute and event.', 'Show the conflicts in real records. Then decide by attribute and by moment: who creates the identity, who may change which attribute, how conflicts are resolved and who sees the result. Support it with a '
          'matched index before you change any application.', 'The question "who is the master?" is too coarse.', 'One creation service used by all three.', 'Declaring a winner.', 'Decide by attribute, prove with rows.', '#concepts'),
        Q(14, 'X', 'ready', 'Open-ended', 'What must be settled in Phase C before you discuss platforms in Phase D?', 'What would a platform decide by accident?', 'Shared entities and meanings, owners, identity across sources, system of record by attribute, quality and retention, access rules, and required freshness and volume.', 'These are the requirements that a platform has to meet.', 'Run Phase D in parallel for '
          'known constraints, such as a fixed cloud provider.', 'Choosing a platform to learn the requirements.', 'Meaning, ownership, identity, quality, access, freshness.', '#concepts'),
        Q(15, 'X', 'agile', 'Architecture design', 'How can Phases B and C be done in weeks for one outcome, without storing up trouble?', 'Thin slice.', 'Limit them to the entities in the dependency closure, prove the model by loading real data from two sources, record open questions with owners, and extend with the next outcome. Keep keys and definitions stable, since others will depend on them.',
          'Running the mapping replaces months of review.', 'Time-box the workshops.', 'A full model first.', 'Model the slice, run it, then widen.', '#scenarios'),
    ],
    'mistakes': [
        M('Modelling before asking the business', 'Systems are easier to read than people.', 'The model repeats old misunderstandings.', 'Take meaning and owners from Phase B.', 'None.'),
        M('Mappings as documents only', 'Spreadsheets are quick to share.', 'Unknown codes in the first load.', 'Rules as data, run on real samples.', 'Very small, one-time loads.'),
        M('Forcing unknown values', 'The load succeeds.', 'Wrong data without a trace.', 'Reject with a reason and reconcile.', 'None.'),
        M('A canonical model of everything', 'It promises to solve all integration.', 'Years of review.', 'Model only what crosses borders.', 'Industry models you are obliged to use.')],
    'decision': {'intro': 'Which Phase B or C result answers the question?', 'rows': [
        ('"Why does this take so long?"', 'Value stream with waiting points', 'Shows delays between teams.'),
        ('"Who decides what closed means?"', 'Entity list with owners', 'Names a person.'),
        ('"Which systems change balances?"', 'Application and data matrix', 'Finds unexpected writers.'),
        ('"Can two countries share one table?"', 'Mapping run on real data', 'Proves it, or shows the gap.'),
        ('"Who may see customer details?"', 'Data security view', 'Links roles with data.')]},
    'assessment': {
        'quiz': [
            Z('Phases', 'Which question belongs to Phase C?', ['Which system is the record for the customer\'s address?', 'Which cloud region do we use?', 'In which order do we migrate?', 'Who sits on the Architecture Board?'], 'It concerns data and applications.'),
            Z('Matrix', 'What was unusual about the liquidity workbook?', ['It updates balances it does not create', 'It creates customers', 'It is never read', 'It deletes accounts'], 'A manual rule is hidden there.'),
            Z('Keys', 'Why does the account key include the source?', ['Local numbers repeat across countries', 'It makes queries faster', 'The regulator asks for it', 'Currencies differ'], 'Number 10001 exists twice.'),
            Z('Rejects', 'What happened to the account with status code 7?', ['It was rejected with a reason', 'It became active', 'It was silently dropped', 'It stopped the load'], 'And the reconciliation accounts for it.'),
            Z('Scope', 'A shared model should contain:', ['What crosses borders between systems', 'Every attribute of every system', 'Only technical keys', 'Only what the largest country has'], 'Local detail stays local.'),
            Z('Order', 'When is it sensible to start Phase C with data?', ['When several applications must share meaning', 'When a package dictates the model', 'Never', 'Only after Phase D'], 'Data outlives the applications.')],
        'assignment': '<p>Take two sources that describe the same thing in different ways, such as two open datasets or two systems you know. Build a small application and data matrix, a shared model of at most eight attributes, and mappings that run. Reject unknown values with reasons, reconcile counts and totals '
                      'by group, and list each unmapped column with a decision.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: matrix and findings 2, thin shared model with definitions 2, running mappings 3, reconciliation and decisions 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['B gives meaning and owners.', 'C covers data and applications, in either order.', 'Several creators, one owner.', 'Run the mapping.', 'Loaded plus rejected equals source.'],
        'terms': [('Phase B', 'Business Architecture.'), ('Phase C', 'Data and application architecture.'), ('CRUD matrix', 'Who creates, reads, updates, deletes.'), ('System of record', 'Agreed source for a fact.'), ('Canonical model', 'A thin shared model between systems.')],
        'configs': [('Shared key', 'source + local number', 'Until a common identity exists'), ('Amounts', 'whole minor units', 'With the currency beside them'), ('Unknown codes', 'reject with a reason', 'Reported by source')],
        'practices': ['Profile sources before mapping.', 'Generate the mapping document from the rules.', 'Give every unmapped column a decision.'],
        'talking': ['Neither country was wrong. The model was too small.', 'A manual fix is a requirement in disguise.', 'We modelled the borders, not the countries.']},
    'references': [
        {'title': 'The TOGAF Standard, 10th Edition (The Open Group)', 'url': 'https://publications.opengroup.org/c220', 'version': '10th Edition', 'note': 'Phases B and C, with catalogues, matrices and diagrams. Free registration may be required.'},
        {'title': 'TOGAF Series Guide: Information Mapping', 'url': 'https://publications.opengroup.org/g190', 'version': 'G190', 'note': 'Describing the information a business uses.'},
        {'title': 'TOGAF Series Guide: Value Streams', 'url': 'https://publications.opengroup.org/g178', 'version': 'G178', 'note': 'A Phase B technique for following value to a stakeholder.'}],
}
