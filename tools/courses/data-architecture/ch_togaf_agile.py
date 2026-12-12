"""Chapter: TOGAF in agile, cloud-native and AI programmes (Module 6).

Original explanations, examples and diagrams. Tested code: tools/course_code/guardrails_ai. Northmoor Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'togaf-agile-cloud-ai',
    'title': 'TOGAF in Agile, Cloud-Native and AI Programmes',
    'description': 'Replace most approvals with automatic guardrails, keep people for decisions that change the shape, and govern the '
                   'data behind AI models.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'TOGAF Standard, 10th Edition, with its Series Guides on agility. Lab: Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 50,
    'prerequisites': ['Architecture Governance and ADM Phases F, G and H (this module). Slowly changing dimensions (Module 1).'],
    'objectives': [
        'Run the ADM in short cycles next to delivery teams.',
        'Decide which changes a machine, a team, an adviser or a board should decide.',
        'Write guardrails that run on every change.',
        'Apply architecture to data for AI: purpose, knowledge in time, and repeatability.',
        'Recognise a training set that knows the future.',
    ],
    'why': '<p>"We are agile, so we do not need architecture." "We have architecture, so you need approval." Northmoor had heard both in the same week. The first leads to five customer keys. The second leads to six-week queues, and teams that stop asking.</p>'
           '<p>The way out is to sort decisions. Many can be checked by a machine in seconds. Most of the rest belong to the team. A few change the shape of the whole, and those deserve time and people. AI projects make this sorting urgent, since they combine new technology, personal data and results that nobody can easily check.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Platform Engineer', 'ML Engineer', 'Product Owner'],
    'outcomes': ['Guardrails that replace most approvals.', 'A route for each kind of decision.', 'Three checks for every training data set.'],
    'concepts': {
        'simple': ul(
            '<strong>Iteration</strong>: doing a small part completely, then the next. The ADM may be run this way.',
            '<strong>Guardrail</strong>: a rule that is checked automatically on every change.',
            '<strong>Fitness function</strong>: a test that shows whether the architecture still has a property you want.',
            '<strong>Architecture runway</strong>: the decisions and parts that teams will need soon, ready just in time.',
            '<strong>Cloud-native</strong>: built from managed services and described as code.',
            '<strong>Training data</strong>: the examples from which a model learns.'),
        'intermediate': '''
<p><strong>Iteration is built in.</strong> The ADM describes a cycle and allows you to repeat phases and to go back. The TOGAF Series Guides describe its use with agile teams. In practice: a thin vision for the whole, then for each outcome a short round through the phases that matter, close to the team that builds.</p>
<p><strong>Work on two speeds.</strong> Once a quarter, architects and product owners look ahead: which decisions are needed in the next two or three months? In each sprint, the team decides everything else. The runway is the list between the two, and it should be short.</p>
<p><strong>Four routes for a change.</strong> In the lab, five changes of one sprint are sorted. One goes straight through, one needs advice because of a new technology, one is for architecture because it changes a key used by other domains, and two are blocked by a rule until they are repaired. Nobody has had to wait for a meeting on the first one.</p>''',
        'advanced': '''
<p><strong>The cloud makes guardrails possible.</strong> Where regions, storage and access are described as code, a rule can read them before anything is created: personal data stays in two regions, each resource has an owner, storage is not public, and personal data comes with a way to erase it. These rules were on a poster once.</p>
<p><strong>A guardrail can be wrong.</strong> The lab blocks the publishing of branch opening hours because the storage is public. But these are meant to be public. The right reaction is to improve the rule ("public only if the data class is public"), and not to switch it off.</p>
<p><strong>AI needs three data checks.</strong> First, <em>purpose</em>: may these data be used for this? Complaint texts were collected for service, not for credit decisions. A source with no entry is refused as well. Second, <em>knowledge in time</em>: would the value have been known on the day of the decision? Third, <em>repeatability</em>: can we build exactly the same
set again?</p>
<p><strong>The set that knows the future.</strong> In the lab, "high risk means default" is right in 4 of 4 cases with today\'s risk class. Of course it is: the class was raised after the default. With the class known on the day it is right in 2 of 4. The first result would have been celebrated, and would have failed in production.</p>''',
        'architect': '''
<p><strong>Let people decide what machines cannot.</strong> Two questions decide the route: does it affect others, and is it hard to reverse? If both answers are no, the team decides. Publish this rule, and keep to it when a senior person would like an exception.</p>
<p><strong>Place architects in the teams.</strong> Advice works when it arrives on the same day. Half of an architect's time in two teams does more than a weekly board, and it shows where guardrails hurt.</p>
<p><strong>Keep evidence for AI.</strong> For each model version, store the sources and their purpose check, the rule for knowledge in time, a fingerprint of the training set, the evaluation and the person who approved it. For uses with high risk, laws such as the EU AI Act set requirements for data governance, documentation and human oversight. Get legal advice for your case.</p>
<p><strong>History must not be overwritten.</strong> The lab's training set survives new data, because it asks what was known at the time. It does not survive a correction that overwrites the past. Append corrections with their own date. This is bitemporal modelling from Module 1, and here it has a very practical use.</p>''',
    },
    'diagrams': [
        {'id': 'routes', 'title': 'Who decides about a change?',
         'caption': 'From the lab. Machines check first. People are asked only about what is left.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="rt-t rt-d" class="dg">
<title id="rt-t">Routes for five changes</title>
<desc id="rt-d">A change first passes the guardrails. If one fails it is blocked, which happened to two changes. If it affects others or is hard to reverse it goes to architecture, one change. If it uses new technology it needs advice, one change. Otherwise the team decides, one change.</desc>
<rect class="dg-box" x="10" y="80" width="90" height="46" rx="4"/><rect class="dg-acc" x="130" y="80" width="120" height="46" rx="4"/><rect class="dg-box" x="285" y="80" width="125" height="46" rx="4"/><rect class="dg-warn" x="130" y="156" width="120" height="46" rx="4"/><g class="dg-box"><rect x="455" y="10" width="175" height="46" rx="4"/><rect x="455" y="80" width="175" height="46" rx="4"/></g><rect class="dg-acc" x="455" y="150" width="175" height="46" rx="4"/>
<g class="dg-txt"><text x="25" y="108">change</text><text x="142" y="108">guardrails</text><text x="295" y="108">shape or new?</text><text x="142" y="184">blocked: 2</text><text x="467" y="38">architecture: 1</text><text x="467" y="108">advice: 1</text><text x="467" y="178">team: 1</text></g>
<g class="dg-line"><line x1="100" y1="103" x2="130" y2="103"/><line x1="250" y1="103" x2="285" y2="103"/><line x1="190" y1="126" x2="190" y2="156"/><line x1="410" y1="95" x2="455" y2="35"/><line x1="410" y1="103" x2="455" y2="103"/><line x1="410" y1="112" x2="455" y2="172"/></g><g class="dg-mut"><text x="200" y="147">a rule fails</text><text x="350" y="40">affects others</text><text x="352" y="165">neither</text></g></svg>'''},
        {'id': 'future', 'title': 'The risk class that knew the future',
         'caption': 'From the lab, for customer C2. The loan was decided on day 110. Only the class known by then may be used.',
         'svg': '''<svg viewBox="0 0 640 160" role="img" aria-labelledby="fu-t fu-d" class="dg">
<title id="fu-t">Known on the day, and known later</title>
<desc id="fu-d">Customer C2 has risk class medium from day 105. The loan is decided on day 110. The customer defaults later, and the class becomes high on day 150. Using high for training lets the model see the future.</desc>
<g class="dg-line"><line x1="20" y1="80" x2="620" y2="80"/><line x1="230" y1="20" x2="230" y2="120" stroke-dasharray="4 4"/></g>
<rect class="dg-acc" x="150" y="64" width="270" height="32" rx="2"/><rect class="dg-warn" x="422" y="64" width="198" height="32" rx="2"/>
<g class="dg-txt"><text x="245" y="85">class: medium</text><text x="434" y="85">class: high</text><text x="185" y="140">loan decided</text></g><g class="dg-mut"><text x="130" y="54">day 105</text><text x="238" y="34">day 110</text><text x="412" y="54">day 150</text><text x="434" y="120">not known on day 110</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Route the changes of a sprint, and check a training data set for purpose, time and repeatability.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Sort the five changes</strong> in <code>guardrails.py</code> by hand. Then run <code>python agile_lab.py</code> and compare.',
            '<strong>Repair the false alarm</strong>: opening hours should be public. Add a data class and change the rule, so that customer data still may not be.',
            '<strong>Add a guardrail</strong> of your own with a test, for example a cost limit or an end date for test areas.',
            '<strong>Read the two joins</strong> in <code>training.py</code>. Why does the first one look so natural?',
            '<strong>Make corrections safe</strong>: give each risk row the day on which it was written, and let the training set use only rows written by a fixed date. Does the fingerprint survive the correction now?',
            '<strong>Write the record</strong> for this model version: sources, purposes, time rule, fingerprint, evaluation, approval.',
        ],
        'code': [
            tested('guardrails.py: rules and routes', 'guardrails_ai/guardrails.py'),
            tested('training.py: purpose, time and fingerprint', 'guardrails_ai/training.py'),
            tested('agile_lab.py', 'guardrails_ai/agile_lab.py', 'guardrails_ai/agile_lab'),
            tested('test_agile.py', 'guardrails_ai/test_agile.py'),
        ],
        'verify': ul('Of five changes, only one goes to architecture.', 'Two sources are refused for the credit purpose.', 'The simple rule matches 4 of 4 with today\'s class, and 2 of 4 with the class on the day.', 'The fingerprint survives new data, and not an overwritten past.'),
        'extend': ul('Run the guardrails on the output of your own infrastructure code.', 'Express two of the rules in a policy language such as Rego, and compare readability.'),
    },
    'scenarios': [
        {'id': 'sc-queue', 'title': 'Six weeks for a column', 'industry': 'Insurance', 'kind': 'Agile governance', 'context': 'All design changes went to a board that met every two weeks.', 'architecture': 'Cloud platform, 22 teams, infrastructure as code.', 'volume': 'Illustrative.', 'problem': 'The queue was six weeks long.', 'symptoms': ul('Teams collected changes into large batches.', 'Real risks were discussed for four minutes.'),
         'impact': 'Slow delivery and poor reviews at the same time.', 'investigation': ol('Sorted the last 100 decisions: 71 could have been checked by a rule, 20 were local.'), 'root_cause': 'One route for all decisions.', 'mitigation': 'Approved the 20 local ones at once.', 'solution': 'Guardrails in the build, advice on the same day, and a board for the nine that were left.',
         'steps': ol('Sort past decisions.', 'Turn the frequent ones into rules.', 'Publish the routes.', 'Review the rules each quarter.'), 'code': tested('Rules and routes', 'guardrails_ai/guardrails.py'), 'alternatives': ul('Trusted teams decide for themselves, with samples checked afterwards.'), 'tradeoffs': 'Rules need owners and tests like any other code.', 'validation': 'Run the rules on the past 100 decisions.', 'monitoring': 'Waiting time per route, false alarms per rule.',
         'interview': '"The board had spent its time on what a machine could have checked."'},
        {'id': 'sc-leak', 'title': 'The best model the team had ever built', 'industry': 'Banking', 'kind': 'AI data', 'context': 'A credit model predicted default with surprising accuracy.', 'architecture': 'Features from a nightly customer table.', 'volume': 'Illustrative.', 'problem': 'In the pilot it was hardly better than chance.', 'symptoms': ul('One feature explained almost everything.', 'The table had no history.'),
         'impact': 'Five months of work lost.', 'investigation': ol('Asked for each feature: when was this value known?', 'Compared values from the day of decision with today\'s.'), 'root_cause': 'The risk class had been updated after the defaults, and the join used its latest value.', 'mitigation': 'Removed the feature.', 'solution': 'All features come from history tables, joined as of the decision date. A test fails if a value is younger than the decision.',
         'steps': ol('Keep history.', 'Store the day on which a value became known.', 'Join as of the decision.', 'Distrust excellent results.'), 'code': snippet('Test: no value may be younger than the decision', '''SELECT l.id, r.known_from, l.decided
FROM training_row t
JOIN loan l ON l.id = t.loan_id
JOIN risk r ON r.customer = l.customer AND r.known_from = t.risk_known_from
WHERE r.known_from > l.decided;          -- must return no rows'''),
         'alternatives': ul('Collect features at the moment of each decision, from now on.'), 'tradeoffs': 'History tables are larger and joins more complex.', 'validation': 'Train once with each join and compare. A big difference needs an explanation.', 'monitoring': 'Accuracy in production compared with the evaluation.', 'interview': '"It did not predict the future. It had read it."'},
        {'id': 'sc-purpose', 'title': 'Complaints in a credit score', 'industry': 'Banking', 'kind': 'Purpose of data', 'context': 'A team added complaint texts to a credit model, since they improved the result.', 'architecture': 'Shared lakehouse with open access for data scientists.', 'volume': 'Illustrative.', 'problem': 'Customers who had complained received worse offers.', 'symptoms': ul('Noticed by a customer, not by the bank.'), 'impact': 'An inquiry by the authority, and loss of trust.',
         'investigation': ol('Checked the purpose for which the texts had been collected: service.'), 'root_cause': 'Access had been checked, but not purpose.', 'mitigation': 'Withdrew the model.', 'solution': 'Every data set states its permitted purposes. A training job states its own, and starts only if they match.', 'steps': ol('Record purposes with legal and the owner.', 'Declare the purpose of each job.', 'Refuse unknown sources.', 'Store the result with the model.'),
         'code': tested('Purpose, time and repeatability', 'guardrails_ai/training.py'), 'alternatives': ul('Separate areas per purpose.'), 'tradeoffs': 'Some useful data may not be used. That is intended.', 'validation': 'Try to train with a forbidden source.', 'monitoring': 'Refused sources, and models without a stored check.', 'interview': '"They were allowed to see it. They were not allowed to use it for this."'},
    ],
    'questions': [
        Q(1, 'E', 'agile', 'Conceptual', 'Does TOGAF require finishing all architecture before building starts?', 'Iteration.', 'No. The ADM can be repeated in short rounds for one outcome at a time, with a thin vision for the whole.', 'The standard describes iteration and expects tailoring.', 'None needed.', 'Confusing the circle with a waterfall.', 'Thin for the whole, deep for the next outcome.'),
        Q(2, 'E', 'guardrail', 'Multiple choice', 'Which rule is best suited to an automatic guardrail?', 'Can a machine decide it?', '"Personal data stays in two named regions."', 'It is clear, frequent and can be read from code.', 'None needed.', 'Choosing a rule that needs judgement.', 'Clear, frequent, readable from code.', '#concepts',
          options=['"The design is elegant"', '"Personal data stays in two named regions"', '"The business value is high"', '"The name is meaningful"'], answer=1),
        Q(3, 'E', 'leak', 'Conceptual', 'What does it mean that training data "knows the future"?', 'Known when?', 'It contains values that became known only after the moment at which the model would have to decide.', 'The model looks excellent in tests and fails in use.', 'It is also called data leakage.', 'Looking only for the label itself among the features.', 'Use only what was known on the day.', '#diagrams'),
        Q(4, 'E', 'runway', 'Conceptual', 'What is an architecture runway?', 'Just in time.', 'The decisions and shared parts that teams will need within the next months, prepared just before they are needed.', 'It avoids both waiting and early guessing.', 'A list of open decisions with dates.', 'Preparing three years ahead.', 'Ready shortly before it is needed.'),
        Q(5, 'I', 'routes', 'Scenario', 'A team wants to change the format of a customer key that six other teams use. All guardrails pass. Who decides?', 'Who is affected?', 'Architecture, together with the affected teams. The change crosses domains and is hard to reverse.', 'Passing rules does not mean that the shape stays the same.', 'Add a new key beside the old one for '
          'a time.', 'Letting it pass because the build is green.', 'Affects others, or hard to reverse: people decide.', '#lab'),
        Q(6, 'I', 'false', 'Debugging', 'A guardrail blocks public storage, and a team needs to publish opening hours. What do you change?', 'The rule or the team?', 'The rule: allow public storage if the data class is public and an owner is stated. Add a test for both cases.', 'A rule with false alarms will soon be avoided.', 'A dated exception until the rule is '
          'improved.', 'Switching the rule off.', 'Improve the rule, keep the protection.', '#lab'),
        Q(7, 'I', 'asof', 'SQL', 'loan(id, customer, decided) and risk(customer, known_from, class). Return for each loan the class known on the day of decision.', 'Latest row up to the day.', 'SELECT l.id,\n       (SELECT r.class FROM risk r\n        WHERE r.customer = l.customer AND r.known_from <= l.decided\n        ORDER BY r.known_from DESC LIMIT 1) AS class_then\nFROM loan l\nORDER BY l.id;',
          'A loan without a known class stays in the result, with an empty value.', 'ASOF JOIN, where the database has it, or a window function.', 'Joining on the latest row of each customer.', 'As of the decision, not as of today.', '#lab', output='For the lab: L1 low, L2 medium, L3 medium, L4 medium.'),
        Q(8, 'I', 'coding', 'Coding', 'Write a fingerprint for rows that does not depend on their order.', 'Sort first.', 'import hashlib, json\n\ndef fingerprint(rows):\n    text = json.dumps(sorted(rows))\n    return hashlib.sha256(text.encode()).hexdigest()', 'Sorting removes the effect of the order, and the hash is short enough to store with the model.', 'Hash each row and add the hashes, for data that is too large to sort.',
          'Hashing a file whose rows may come in any order.', 'Same rows, same code.', '#lab', output="fingerprint([(1, 'a'), (2, 'b')]) == fingerprint([(2, 'b'), (1, 'a')]) is True."),
        Q(9, 'A', 'too-good', 'Scenario', 'A new model reaches 99% accuracy in evaluation. The old one had 74%. What do you check first?', 'Too good.', 'Whether a feature contains information from after the decision, whether the same customer is in training and test data, and whether the split follows time. Look at the strongest feature and ask when its value was known.', 'A large '
          'jump is more often an error than a discovery.', 'Evaluate on decisions made after training.', 'Celebrating.', 'Ask the best feature for its date.', '#scenarios'),
        Q(10, 'A', 'correct', 'Debugging', 'A training set is rebuilt with the same code and the fingerprint differs, although only newer data was added. What could have happened?', 'Was the past changed?', 'An old row was corrected by overwriting it, or late data with an old date arrived. Store when each row was written, and read the state as of the training date.', 'One date says when '
          'it was true and another when it was known to the system.', 'Table versions, if they are kept long enough.', 'Assuming that new data cannot change old results.', 'Two dates: true since, written on.', '#lab'),
        Q(11, 'A', 'purpose', 'Architecture design', 'How do you make sure that data is used only for permitted purposes?', 'Access is not purpose.', 'Record permitted purposes per data set, approved by the owner and legal. Each job declares its purpose. The platform refuses a mismatch or a missing entry, and logs the decision. Review unusual combinations by hand.', 'A person '
          'may have the right to see data and not the right to use it for a certain goal.', 'Separate areas with separate access for each purpose.', 'Relying on access roles alone.', 'Right to see, and right to use for this.', '#scenarios'),
        Q(12, 'A', 'ratio', 'Scenario', 'After a year, 60% of changes still go to the architecture board. What do you examine?', 'Why do they land there?', 'Sort them by reason. Frequent clear cases become guardrails, local ones go to teams, new technologies that are used often join the approved list. Check also whether the domains are cut so that many changes cross borders.', 'The route shows '
          'where rules or the structure do not fit.', 'Let teams choose the route themselves, with samples.', 'Holding the board more often.', 'A full board points to missing rules or poor borders.', '#concepts'),
        Q(13, 'X', 'ai-evidence', 'Architecture design', 'Which evidence would you store for each version of a credit model, and how is it created?', 'Generated while working.', 'Purpose and source check, rule for knowledge in time with its test, fingerprint and code version, evaluation overall and by group, known limits, approval by a named person, and the start and end of use. The training '
          'pipeline writes all but the approval, and a model without a complete record cannot be deployed.', 'Evidence created afterwards is seldom complete.', 'A model register with required fields.', 'A document written before the audit.', 'No record, no deployment.', '#concepts'),
        Q(14, 'X', 'speed', 'Open-ended', 'A product owner says that architecture only costs time. Show the opposite with facts. Which do you collect?', 'Before and after.', 'Waiting time per route, changes without any meeting, reuse of approved parts, incidents caused by missing decisions, and the cost of one past mistake such as several customer keys. Show honestly where architecture has '
          'slowed them down and what you will change.', 'Trust grows from measured service.', 'Offer to support the next outcome and compare.', 'Arguing with principles.', 'Measure waiting and rework.', '#concepts'),
        Q(15, 'X', 'assistant', 'Architecture design', 'A team wants an assistant that answers questions about bank policies with a language model. Walk it through the routes and checks of this chapter.', 'Guardrails, route, data.', 'Guardrails: region, owner, no public storage, erasure if personal data is stored. Route: new technology, so advice, and architecture if other domains will '
          'depend on it. Data: are the policies approved for this use, which version was valid on the day of the question, and can an answer be traced to its sources? Evaluation with known questions before release, and a person for cases with consequences.', 'New technology goes through the same questions.', 'Begin with a search that shows the original text.', 'A '
          'special process only for AI.', 'Same routes, with extra care for purpose, time and sources.', '#decision'),
    ],
    'mistakes': [
        M('One route for all changes', 'It seems fair.', 'Long queues and shallow reviews.', 'Guardrails, team, advice, architecture.', 'Very small organisations.'),
        M('Switching a guardrail off after a false alarm', 'The release is waiting.', 'Protection disappears for everyone.', 'Improve the rule and add a test.', 'A rule that is plainly harmful.'),
        M('Joining the latest value to past decisions', 'The current table is at hand.', 'Excellent tests, poor use.', 'Join as of the decision.', 'Values that can never change.'),
        M('Checking access and not purpose', 'Access roles already exist.', 'Data is used for something else.', 'Purposes per data set and job.', 'None for personal data.')],
    'decision': {'intro': 'Which route should a change take?', 'rows': [
        ('A clear rule is broken', 'Blocked until repaired', 'Checked before anything is created.'),
        ('Local, reversible, approved parts', 'The team', 'No waiting.'),
        ('A technology that is new here', 'Advice within a day or two', 'One conversation.'),
        ('Affects other domains', 'Architecture with those affected', 'Changes the shape.'),
        ('A model that decides about people', 'Purpose, time and evaluation first', 'Then the normal route.')]},
    'assessment': {
        'quiz': [
            Z('Routes', 'Which change in the lab went to architecture?', ['Changing the shared customer key', 'Adding a column', 'Trying a vector index', 'Publishing opening hours'], 'It affects other domains.'),
            Z('Guardrail', 'What was wrong with the blocked opening hours?', ['The rule did not know that the data is meant to be public', 'They contain personal data', 'They are in the US', 'They are too large'], 'It also had no owner, which was a fair finding.'),
            Z('Future', 'Why did today\'s risk class match all defaults?', ['It had been raised after the defaults', 'It is a perfect feature', 'The sample was too large', 'It was chosen at random'], 'The result was already in the feature.'),
            Z('Purpose', 'Why was "web clicks" refused?', ['It has no entry for permitted purposes', 'It is for fraud only', 'It is too new', 'It is not stored'], 'Unknown means refused.'),
            Z('Repeat', 'When did the fingerprint change for the set "as known"?', ['When a past row was overwritten', 'When new data arrived', 'When the order changed', 'Never'], 'Corrections should be appended.'),
            Z('Agile', 'A good split of effort in an agile programme is:', ['Thin vision for the whole, detail for the next outcome', 'Full detail for three years', 'No vision at all', 'A board for each sprint'], 'Deep only where you build next.')],
        'assignment': '<p>List ten recent changes from a project you know, and sort them into the four routes. Write at least three guardrails with tests, one of which handles a legitimate special case. Then take a small prediction task with dates, build the training set twice (latest value and as of the decision), compare '
                      'the results, and write the record for the correct version.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: changes sorted with reasons 2, guardrails with tests 3, two training sets compared 3, complete record 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['The ADM can run in short rounds.', 'Machines check what is clear.', 'People decide what changes the shape.', 'Purpose, time, repeatability.', 'Distrust excellent results.'],
        'terms': [('Guardrail', 'Rule checked on every change.'), ('Fitness function', 'Test for an architectural property.'), ('Runway', 'Decisions ready just in time.'), ('Leakage', 'Training data that knows the future.'), ('Fingerprint', 'Short code for exactly this data.')],
        'configs': [('Route questions', 'affects others? hard to reverse? new here?', 'After the guardrails'), ('Unknown purpose', 'refused', 'Not allowed by default'), ('Feature rows', 'true since, written on', 'For rebuilding a training set')],
        'practices': ['Run new rules on past decisions first.', 'Ask each feature for its date.', 'Review guardrails every quarter.'],
        'talking': ['It did not predict the future. It had read it.', 'They were allowed to see it, not to use it for this.', 'The board spent its time on what a machine could check.']},
    'references': [
        {'title': 'TOGAF Series Guide: Enabling Enterprise Agility', 'url': 'https://publications.opengroup.org/g20f', 'version': 'G20F', 'note': 'How the standard supports agile organisations. Free registration may be required.'},
        {'title': 'TOGAF Series Guide: Applying the TOGAF ADM using Agile Sprints', 'url': 'https://publications.opengroup.org/g210', 'version': 'G210', 'note': 'The ADM in short cycles.'},
        {'title': 'Architectural fitness function (Thoughtworks Technology Radar)', 'url': 'https://www.thoughtworks.com/en-gb/radar/techniques/architectural-fitness-function', 'version': 'online', 'note': 'Testing architectural properties continuously.'},
        {'title': 'AI Risk Management Framework (NIST)', 'url': 'https://www.nist.gov/itl/ai-risk-management-framework', 'version': '1.0', 'note': 'A voluntary framework for managing AI risks.'},
        {'title': 'Regulation (EU) 2024/1689 (AI Act)', 'url': 'https://eur-lex.europa.eu/eli/reg/2024/1689/oj', 'version': '2024', 'note': 'Article 10 covers data and data governance for high-risk systems.'}],
}
