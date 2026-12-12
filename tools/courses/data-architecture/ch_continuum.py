"""Chapter: Enterprise Continuum, Architecture Repository and capability framework (Module 6).

Original explanations, examples and diagrams. Tested code: tools/course_code/continuum_layers. Northmoor Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'continuum-repository-capability',
    'title': 'Enterprise Continuum, Architecture Repository and Capability Framework',
    'description': 'Turn generic, industry and company standards into one resolved pipeline standard, build a repository people reuse, '
                   'and run a small architecture team.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'TOGAF Standard, 10th Edition. Lab: Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 45,
    'prerequisites': ['Content Framework and Building Blocks (this module). Principles and reference architectures (Module 5).'],
    'objectives': [
        'Explain the Enterprise Continuum as a range from generic to specific.',
        'Combine standards from several layers and show who set each rule.',
        'Refuse a local rule that loosens a shared one.',
        'Organise a repository so that people find and trust its content.',
        'Describe what an architecture team needs to work: skills, rights, processes and measures.',
    ],
    'why': '<p>Every organisation solves the same data problems several times. Northmoor had four ways to copy changes out of Oracle, and each was designed from a blank page. The cause was not pride. Nobody could find the others, or tell which of them were still good.</p>'
           '<p>The Enterprise Continuum and the Architecture Repository are TOGAF\'s answer. The names are heavy and the ideas are simple: know how general a solution is, keep it where people look, and say whether it is still valid. In the lab the continuum becomes something a pipeline can be checked against.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Platform Lead', 'Head of Architecture'],
    'outcomes': ['A resolved standard in which each rule has a source.', 'A searchable repository with states and review dates.', 'A one-page design for an architecture team.'],
    'concepts': {
        'simple': ul(
            '<strong>Enterprise Continuum</strong>: a way to sort architectures and solutions from the most generic to the most specific.',
            '<strong>Foundation</strong>: true for everyone, such as "a rerun gives the same result".',
            '<strong>Common systems</strong>: true for a kind of system, such as a lakehouse.',
            '<strong>Industry</strong>: true for a sector, such as banking.',
            '<strong>Organisation-specific</strong>: true for Northmoor.',
            '<strong>Architecture Repository</strong>: the place where all of this is kept.',
            '<strong>Architecture capability</strong>: the people, roles, skills, processes and rights that make architecture happen.'),
        'intermediate': '''
<p><strong>Move from left to right.</strong> Look for something specific first. If there is nothing, take the closest more general thing and adapt it. What you make may later help others, and then it moves back to the left as a more general version.</p>
<p><strong>The continuum has two sides.</strong> The Architecture Continuum holds descriptions, models and standards. The Solutions Continuum holds the real things that implement them. They relate like the architecture and solution building blocks of the last chapter.</p>
<p><strong>What is in the repository?</strong> The current and target landscapes, the standards library, a reference library with patterns and templates, records of governance decisions, architecture requirements, the solutions in use, and the method and the metamodel you have agreed on. For a data platform, a Git repository and a catalogue can hold all of it.</p>''',
        'advanced': '''
<p><strong>Layers that can be calculated.</strong> In the lab each layer sets a few rules. The result for a Northmoor pipeline has five rules, and each names the layer that set it. Ten years of retention comes from the organisation, because the industry's seven was not enough. At most five retries is simply good practice.</p>
<p><strong>A lower layer may tighten, never loosen.</strong> A project asks for four-hour freshness, five years of retention and CSV files. The first is stricter and is accepted. The other two are refused, with the name of the layer to talk to. This turns "that is not allowed" into "organisation requires 10, please talk to them".</p>
<p><strong>Silence is not consent.</strong> The sample pipeline does not mention its freshness. The check reports this, since an unstated value usually means that nobody has thought about it.</p>
<p><strong>Reuse needs three facts.</strong> What does it cover, is it approved, and how old is it? The search offers only approved assets, the best match first. A retired file copy and a draft do not appear. For four needs it finds three in one asset, and reports "masking" as new work, perhaps the next shared asset.</p>''',
        'architect': '''
<p><strong>Design the architecture team like a service.</strong> TOGAF calls this the architecture capability. Decide who it serves, what it decides and what it only advises on, which skills it needs, how it is funded, and how people reach it. Five good people with a clear right to decide three things beat a department with opinions on everything.</p>
<p><strong>Typical parts.</strong> A sponsor, a small board, a lead architect, domain architects who also work in delivery teams, a repository owner, and a light process for requests, reviews and exceptions. Professional skill levels can follow a published scheme such as SFIA.</p>
<p><strong>Measure use, not content.</strong> Helpful measures: time from a question to a useful answer, share of new pipelines that start from a shared asset, exceptions that keep coming back (a standard may be wrong), and assets beyond their review date. "Number of documents" measures nothing.</p>
<p><strong>Plan for leaving.</strong> Every asset needs an owner and a way out of the repository. In the lab, the table format standard from 2022 is still approved and has not been reviewed for four years. Either somebody confirms it, or it should lose its status.</p>''',
    },
    'diagrams': [
        {'id': 'layers', 'title': 'Four layers, one standard',
         'caption': 'From the lab. The boxes show what each layer sets. The last one has the values that apply.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="ly-t ly-d" class="dg">
<title id="ly-t">Pipeline standard from generic to specific</title>
<desc id="ly-d">Foundation: at most 5 retries, rerun check. Common systems: Delta or Iceberg, declared schema. Industry: 7 years retention, totals reconcile. Organisation: 10 years, Delta only, 24 hours. A project asking for 5 years is refused.</desc>
<g class="dg-box"><rect x="10" y="20" width="140" height="84" rx="4"/><rect x="170" y="20" width="140" height="84" rx="4"/><rect x="330" y="20" width="140" height="84" rx="4"/></g><rect class="dg-acc" x="490" y="20" width="140" height="84" rx="4"/><rect class="dg-warn" x="330" y="134" width="300" height="44" rx="4"/>
<g class="dg-txt"><text x="20" y="42">foundation</text><text x="180" y="42">common systems</text><text x="340" y="42">industry</text><text x="500" y="42">organisation</text><text x="342" y="161">project: 5 years, refused</text></g>
<g class="dg-mut"><text x="20" y="64">5 retries at most</text><text x="20" y="84">rerun check</text><text x="180" y="64">Delta or Iceberg</text><text x="180" y="84">declared schema</text><text x="340" y="64">keep 7 years</text><text x="340" y="84">totals reconcile</text><text x="500" y="64">keep 10 years</text><text x="500" y="84">Delta, 24 hours</text><text x="10" y="126">generic</text><text x="575" y="122">specific</text></g>
<g class="dg-line"><line x1="150" y1="62" x2="170" y2="62"/><line x1="310" y1="62" x2="330" y2="62"/><line x1="470" y1="62" x2="490" y2="62"/><line x1="560" y1="104" x2="560" y2="134"/></g></svg>'''},
        {'id': 'search', 'title': 'What a search should answer',
         'caption': 'From the lab, for four needs: change capture, Oracle, history and masking.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="se-t se-d" class="dg">
<title id="se-t">Result of a reuse search</title>
<desc id="se-d">Northmoor change capture for Oracle covers 3 of 4 needs, a generic change capture pattern covers 2, and the bank account model 1. Masking is covered by nothing. The retired nightly file copy and the draft streaming joins are not offered.</desc>
<rect class="dg-acc" x="10" y="14" width="390" height="36" rx="4"/><g class="dg-box"><rect x="10" y="60" width="390" height="36" rx="4"/><rect x="10" y="106" width="390" height="36" rx="4"/></g><rect class="dg-warn" x="430" y="14" width="200" height="56" rx="4"/><rect class="dg-box" x="430" y="86" width="200" height="56" rx="4" stroke-dasharray="4 4"/>
<g class="dg-txt"><text x="22" y="37">change capture for Oracle</text><text x="22" y="83">change capture to history table</text><text x="22" y="129">bank account model</text><text x="442" y="37">masking</text><text x="442" y="109">not offered</text></g>
<g class="dg-mut"><text x="300" y="37">3 of 4 needs</text><text x="300" y="83">2 of 4</text><text x="300" y="129">1 of 4</text><text x="442" y="59">new work</text><text x="442" y="131">one retired, one draft</text><text x="10" y="172">more specific assets come first when they cover the same number of needs</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Resolve a layered standard, check a pipeline and a project against it, and search for reuse.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>LAYERS</code> in <code>layers.py</code>. Work out the resolved standard by hand.',
            '<strong>Run</strong> <code>python continuum_lab.py</code> and compare. Who would you talk to about the retention rule?',
            '<strong>Add a rule</strong> "owner stated" to the right layer. Which layer is right, and why?',
            '<strong>Change the order</strong> of two layers. Which rule shows first that the order matters?',
            '<strong>Add a masking pattern</strong> to <code>repository.py</code> as a draft, then approve it. When does it appear?',
            '<strong>Decide</strong> about the standard from 2022: confirm, change or retire? List the facts you would need.',
        ],
        'code': [
            tested('layers.py: from generic to specific rules', 'continuum_layers/layers.py'),
            tested('repository.py: find, trust and retire', 'continuum_layers/repository.py'),
            tested('continuum_lab.py', 'continuum_layers/continuum_lab.py', 'continuum_layers/continuum_lab'),
            tested('test_layers.py', 'continuum_layers/test_layers.py'),
        ],
        'verify': ul('Five rules, each with its layer.', 'Two settings of the project are refused and one is accepted.', 'The sample pipeline has two open points.', 'Masking is covered by nothing.'),
        'extend': ul('Let an approved, dated exception pass the check, and report it when it expires.', 'Run the check on the configuration files of a real project.'),
    },
    'scenarios': [
        {'id': 'sc-four-ways', 'title': 'Four ways to read one database', 'industry': 'Banking', 'kind': 'Reuse', 'context': 'Four teams copied changes from the same Oracle database.', 'architecture': 'One core system with four extract tools.', 'volume': 'Illustrative.', 'problem': 'A change to the database broke three of them.', 'symptoms': ul('Four contracts and four on-call rotas.', 'Different numbers of rows on the same day.'),
         'impact': 'High load on the core system and a week of repairs.', 'investigation': ol('Interviewed the teams: none had known of the others.'), 'root_cause': 'There was no place to look, and no habit of looking.', 'mitigation': 'One shared notice before database changes.', 'solution': 'The best of the four became the shared pattern, with an owner. New requests start with a search.',
         'steps': ol('Compare the four against one contract.', 'Choose and name an owner.', 'Publish with an example that runs.', 'Move the others at their next change.'), 'code': tested('Search, gaps and stale assets', 'continuum_layers/repository.py'), 'alternatives': ul('A shared feed run by the source team.'), 'tradeoffs': 'The owner needs time to support others.', 'validation': 'A new team is running within a day.',
         'monitoring': 'Share of new pipelines that start from a shared asset.', 'interview': '"They had not refused to reuse. They could not find it."'},
        {'id': 'sc-local-rule', 'title': 'A local exception to a legal rule', 'industry': 'Healthcare', 'kind': 'Standards', 'context': 'A project set retention to two years to save storage.', 'architecture': 'Shared pipeline templates with local settings.', 'volume': 'Illustrative.', 'problem': 'The law required ten years.', 'symptoms': ul('Noticed in an audit, after a clean-up job had run.'), 'impact': 'Data had to be restored from backups.',
         'investigation': ol('Found the override in a configuration file.', 'Asked who could have noticed.'), 'root_cause': 'Local settings could replace any shared rule without notice.', 'mitigation': 'Stopped the clean-up job.', 'solution': 'Rules have a direction. Local values may be stricter. A looser one is refused when the project is built, with the name of the rule\'s owner.',
         'steps': ol('Give each rule a direction.', 'Record the layer and the owner.', 'Check in the build.', 'Offer a dated exception route.'), 'code': tested('Tighten, never loosen', 'continuum_layers/layers.py'), 'alternatives': ul('Keep legal rules outside project configuration altogether.'), 'tradeoffs': 'A few rules, such as cost against retention, have no simple direction.', 'validation': 'Try to loosen each rule in a test.',
         'monitoring': 'Refused settings per rule. Many refusals may mean the rule is wrong.', 'interview': '"The configuration allowed what the law did not."'},
        {'id': 'sc-ivory', 'title': 'An architecture team nobody called', 'industry': 'Manufacturing', 'kind': 'Architecture capability', 'context': 'A central team of twelve wrote standards for two years.', 'architecture': '40 delivery teams.', 'volume': 'Illustrative.', 'problem': 'Projects went ahead without them.', 'symptoms': ul('Standards quoted only in audits.', 'Answers took three weeks.'), 'impact': 'The team was about to be closed.',
         'investigation': ol('Asked ten teams what they had needed last month.', 'Measured the time to an answer.'), 'root_cause': 'The team was organised around documents and not around requests.', 'mitigation': 'Open office hours twice a week.', 'solution': 'Half of the architects joined delivery teams for half of their time. The board kept three decisions, and all others were advice with an answer within two days.',
         'steps': ol('List the requests.', 'Agree rights to decide.', 'Place people with the teams.', 'Publish answer times.'), 'code': snippet('An architecture team on one page', '''Serves        40 delivery teams and the platform group
Decides       shared identifiers, data crossing borders, new platforms
Advises       everything else, answer within two working days
People        1 lead, 5 domain architects (half their time in teams), 1 repository owner
Keeps         12 standards, each reviewed every two years
Measured by   answer time, reuse of shared assets, repeated exceptions''', 'text'),
         'alternatives': ul('A network of senior engineers without a central team.'), 'tradeoffs': 'Less time for long studies.', 'validation': 'Ask the same ten teams after six months.', 'monitoring': 'Requests per month. Silence is a warning.', 'interview': '"We stopped counting documents and started timing answers."'},
    ],
    'questions': [
        Q(1, 'E', 'continuum', 'Conceptual', 'What does the Enterprise Continuum describe?', 'Generic to specific.', 'How architectures and solutions range from generic ones that fit everyone to ones that are specific to one organisation.', 'It helps you to find the closest thing to reuse.', 'None needed.', 'Thinking that it is a tool or a storage place.', 'A range, from general to specific.'),
        Q(2, 'E', 'layer', 'Multiple choice', '"Transactions must be kept for seven years" comes from a banking rule. Which layer is it in?', 'Who does it apply to?', 'Industry.', 'It applies to a sector, and not to all or only to one bank.', 'A bank may set a longer time in its own layer.', 'Placing it at the organisation, which hides where it comes from.', 'Place a rule where it is true.', '#concepts',
          options=['Foundation', 'Common systems', 'Industry', 'Organisation-specific'], answer=2),
        Q(3, 'E', 'repository', 'Conceptual', 'Name four kinds of content in an Architecture Repository.', 'Landscape, standards...', 'For example: current and target landscapes, standards, reference patterns and templates, and records of decisions and exceptions.', 'Together they answer what we have, what is allowed, what helps and what was decided.', 'Requirements and solutions in use.', 'Only diagrams.', 'Have, must, may reuse, decided.'),
        Q(4, 'E', 'capability', 'Conceptual', 'What is meant by "architecture capability"?', 'The ability to do it.', 'The people, skills, roles, rights, processes and tools that let an organisation do architecture.', 'Documents alone change nothing.', 'It can be spread over teams.', 'Equating it with a department.', 'The ability, not the department.'),
        Q(5, 'I', 'tighten', 'Scenario', 'The organisation sets freshness to 24 hours. A project sets 4 hours, and another 48. What happens to each?', 'Which is stricter?', 'Four hours is stricter and is accepted. 48 is looser and is refused, and the team is sent to the owner of the rule.', 'The promise to others is still kept in the first case only.', 'A dated exception for the second.', 'Refusing every '
          'difference.', 'Stricter is fine, looser needs a decision.', '#lab'),
        Q(6, 'I', 'silence', 'Debugging', 'A pipeline passes the standards check although it has no freshness setting at all. What is wrong with the check?', 'Missing is not equal to fine.', 'It tests only the values that are present. It should report rules that are not stated.', 'An unstated value usually means nobody has decided.', 'Fill in a default, and report that it is '
          'a default.', 'Assuming the shared value applies by itself.', 'Report silence.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'layers is an ordered list of (name, {rule: number}), where smaller is stricter. Return {rule: (value, layer)} with the strictest value.', 'Compare with what you have.', "def strictest(layers):\n    out = {}\n    for name, rules in layers:\n        for rule, value in rules.items():\n            if rule not in out or value < out[rule][0]:\n                out[rule] = (value, name)\n    return out",
          'A looser value never replaces a stricter one, and the source stays visible.', 'Collect the looser values to report them.', 'dict.update, which lets the last layer win.', 'Keep the strictest, with its source.', '#lab', output="strictest([('a', {'hours': 24}), ('b', {'hours': 4}), ('c', {'hours': 48})]) returns {'hours': (4, 'b')}."),
        Q(8, 'I', 'states', 'Conceptual', 'Why does the lab\'s search not offer drafts and retired assets?', 'Trust.', 'A draft may change and a retired asset has known problems. Offering them would make people doubt all results.', 'Search results are read as recommendations.', 'Show drafts on request, clearly marked.', 'Deleting retired assets, which loses the reason why.', 'Only '
          'offer what you stand behind.', '#lab'),
        Q(9, 'A', 'sql', 'SQL', 'asset(name, state, reviewed) and covers(name, need). For the needs in wanted(need), list those that no approved asset covers.', 'Anti-join.', "SELECT w.need\nFROM wanted w\nWHERE NOT EXISTS (\n  SELECT 1 FROM covers c JOIN asset a ON a.name = c.name\n  WHERE c.need = w.need AND a.state = 'approved')\nORDER BY w.need;", 'The state belongs '
          'inside the subquery, so a need covered only by a draft counts as uncovered.', 'LEFT JOIN with a check for NULL.', 'Filtering on the state after an outer join.', 'What is missing is the next work item.', '#lab', output='For the lab data and needs: masking.'),
        Q(10, 'A', 'exceptions', 'Scenario', 'The same standard has had 14 exceptions in a year. What do you conclude?', 'Who is wrong?', 'Probably the standard, or the way it can be met. Look at the reasons, then change the rule, add an approved variant or offer better support.', 'Repeated exceptions are feedback.', 'Keep the rule if the exceptions have one cause that is about to disappear.', 'Being '
          'stricter with teams.', 'Many exceptions question the rule.', '#concepts'),
        Q(11, 'A', 'generalise', 'Architecture design', 'A team built good masking for its own customer table. How do you turn it into a shared asset?', 'Move left.', 'Find a second user, separate what is general from what is local, write the contract and a running example, name an owner, review it and publish it with its limits.', 'An asset is proven by a second use.', 'Publish it '
          'as it is, as an example, until somebody needs it.', 'Generalising for imagined needs.', 'Generalise with the second user, not before.', '#concepts'),
        Q(12, 'A', 'tools', 'Technology selection', 'Where would you keep the repository for a data platform: in an EA tool, a wiki or Git?', 'Who changes it, and how?', 'Standards and patterns that are checked or run belong in Git next to code. Landscape data belongs in a register or catalogue. Use one page as the entrance. Buy an EA tool only when many people need '
          'to query complex relations.', 'Content stays alive where people already work.', 'An EA tool fed automatically.', 'Choosing a tool before knowing the questions.', 'Keep content where the work is.', '#concepts'),
        Q(13, 'X', 'conflict', 'Architecture design', 'Two rules meet: privacy says to delete after two years, and banking says to keep for seven. "Stricter wins" does not help. What do you do?', 'Different data, different purpose.', 'Separate the data by purpose. Transactions needed as legal evidence are kept for seven years, with restricted access. Marketing data goes after '
          'two. Let legal confirm the basis for each, and record a retention rule per data class.', 'Both rules can be right for different purposes.', 'Remove the identifying parts after two years, if the law accepts that.', 'Choosing the longer time to be safe.', 'Split by purpose, then apply each rule.', '#scenarios'),
        Q(14, 'X', 'measure', 'Open-ended', 'You are asked for three measures of an architecture team\'s success. Which do you choose, and how could each be abused?', 'Every measure can be gamed.', 'Answer time (quick but poor answers), share of new pipelines based on shared assets (forced reuse), and repeated exceptions (people stop asking). Combine them with a short survey of '
          'the teams.', 'A measure with a counterweight is safer.', 'Follow three real projects from request to delivery.', 'Counting documents and reviews.', 'Measure service, and watch for side effects.', '#concepts'),
        Q(15, 'X', 'size', 'Open-ended', 'How would the repository and the architecture capability differ between a company with 5 data teams and one with 150?', 'Cost of coordination.', 'Five teams: a Git folder, ten standards, one part-time architect and a weekly conversation. 150: domain architects, layered standards with a calculation as in the lab, automated checks, a searchable '
          'catalogue and clear rights to decide. In both, few rules and quick answers.', 'Formality pays only when talking no longer works.', 'Grow one step at a time, after a real problem.', 'Copying the large model.', 'Formality follows the number of teams.', '#decision'),
    ],
    'mistakes': [
        M('A repository without states', 'Publishing is the visible step.', 'People copy a retired pattern.', 'Draft, approved, retired, with a review date.', 'None.'),
        M('Overrides without direction', 'Flexibility is popular.', 'Legal rules disappear in a file.', 'Tighten freely, loosen by decision.', 'Rules that are only defaults, marked as such.'),
        M('Generalising too early', 'It might be useful one day.', 'Settings nobody uses.', 'Wait for the second user.', 'Interfaces that are hard to change later.'),
        M('An architecture team that only writes', 'Writing is measurable.', 'Nobody calls.', 'Work with teams, time the answers.', 'A short phase at the start.')],
    'decision': {'intro': 'Where does a rule or asset belong?', 'rows': [
        ('True for any pipeline', 'Foundation', 'For example, safe reruns.'),
        ('True for a kind of platform', 'Common systems', 'For example, open table formats.'),
        ('Set by a sector or a law', 'Industry', 'The source stays visible.'),
        ('A choice of this company', 'Organisation', 'Can be changed by its owner.'),
        ('Needed by one project only', 'Keep it in the project', 'Move it when a second user appears.')]},
    'assessment': {
        'quiz': [
            Z('Continuum', 'Which order is from generic to specific?', ['Foundation, common systems, industry, organisation', 'Organisation, industry, foundation, common systems', 'Industry, foundation, organisation, common systems', 'Common systems, organisation, foundation, industry'], 'From left to right.'),
            Z('Layers', 'Why is retention 10 years and not 7 in the resolved standard?', ['The organisation set a stricter value', 'The industry asked for 10', 'It is the default', 'The project asked for it'], 'A lower layer may tighten a rule.'),
            Z('Refusal', 'Which request of the project was accepted?', ['Freshness of 4 hours', 'CSV files', 'Retention of 5 years', 'None'], 'It is stricter than 24 hours.'),
            Z('Search', 'Why was the nightly file copy not offered?', ['It is retired', 'It covers no need', 'It is too specific', 'It has no name'], 'It covers Oracle, but nobody should start from it.'),
            Z('Exceptions', 'A standard with many exceptions is mainly a sign of:', ['A rule that may not fit', 'Bad teams', 'Good governance', 'Too few reviews'], 'Look at the reasons first.'),
            Z('Capability', 'Which measure says most about an architecture team\'s usefulness?', ['Time to a useful answer', 'Number of documents', 'Number of diagrams', 'Size of the board'], 'Measure the service.')],
        'assignment': '<p>Write a layered standard for a kind of pipeline you know, with at least six rules in three layers, each with a direction and an owner. Resolve it and check two pipelines against it. Then build a repository of at least eight assets with states, review dates and needs, and show one search, one gap '
                      'and one stale asset. Finish with a one-page description of the team that would look after it.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: layered rules with owners 3, checks with useful messages 3, repository with search, gap and stale asset 2, team page 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Generic to specific.', 'Tighten, never loosen.', 'Show who set each rule.', 'Offer only approved assets.', 'Measure answers, not documents.'],
        'terms': [('Enterprise Continuum', 'From generic to specific.'), ('Architecture Repository', 'Landscape, standards, patterns, decisions.'), ('Standards library', 'Rules that apply.'), ('Reference library', 'Patterns and templates to reuse.'), ('Architecture capability', 'People, rights, skills, processes.')],
        'configs': [('Rule fields', 'value, direction, layer, owner', 'So a refusal can explain itself'), ('Asset fields', 'state, reviewed, needs, owner', 'The minimum for trust'), ('Review age', '3 years at most', 'Northmoor\'s choice')],
        'practices': ['Search before you build.', 'Report values that are not stated.', 'Generalise with the second user.'],
        'talking': ['They could not find it.', 'The configuration allowed what the law did not.', 'We stopped counting documents and started timing answers.']},
    'references': [
        {'title': 'The TOGAF Standard, 10th Edition (The Open Group)', 'url': 'https://publications.opengroup.org/c220', 'version': '10th Edition', 'note': 'Enterprise Continuum, Architecture Repository and architecture capability. Free registration may be required.'},
        {'title': 'The TOGAF Leader\'s Guide to Establishing and Evolving an EA Capability', 'url': 'https://publications.opengroup.org/g184', 'version': 'G184', 'note': 'How to set up and improve an architecture team.'},
        {'title': 'TOGAF Series Guide: Architecture Maturity Models', 'url': 'https://publications.opengroup.org/g203', 'version': 'G203', 'note': 'Assessing where the architecture practice stands.'}],
}
