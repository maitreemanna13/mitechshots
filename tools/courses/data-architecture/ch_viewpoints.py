"""Chapter: stakeholder management, viewpoints and views (Module 6).

Original explanations, examples and diagrams. Tested code: tools/course_code/stakeholder_views. Northmoor Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'stakeholders-viewpoints',
    'title': 'Stakeholder Management, Viewpoints and Views',
    'description': 'Find out who cares about an architecture and why, then answer each concern with a view generated from one shared '
                   'model of the data flows.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'TOGAF Standard, 10th Edition, and the vocabulary of ISO/IEC/IEEE 42010. Lab: Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 40,
    'prerequisites': ['Enterprise Architecture Fundamentals (this module). Architecture documentation (Module 5) helps.'],
    'objectives': [
        'Identify stakeholders by what they can decide and what they lose.',
        'Write concerns as questions that can be answered.',
        'Tell a viewpoint from a view.',
        'Generate several views from one model, so that they agree.',
        'Find concerns without a view, and views without a concern.',
    ],
    'why': '<p>Northmoor\'s architect prepared one diagram for everybody. The finance director could not find her report. The data protection officer asked about the United States, which was not on it. Operations asked whom to call at night. Everyone left with the impression that architecture was not about them.</p>'
           '<p>The answer is not a better diagram. It is several small ones, each made for one question, and all drawn from the same facts. In the lab a table with eight data flows produces four views. One of them shows e-mail addresses going to the US without an approval. The big diagram did contain that line. Nobody had seen it.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Solution Architect', 'Business Analyst'],
    'outcomes': ['A stakeholder map with concerns.', 'Four views from one model.', 'A coverage check of concerns and views.'],
    'concepts': {
        'simple': ul(
            '<strong>Stakeholder</strong>: a person or group with an interest in the system, who wins, loses, pays, approves or has to operate it.',
            '<strong>Concern</strong>: what matters to them, best written as a question.',
            '<strong>Viewpoint</strong>: the recipe. Which questions does this kind of picture answer, what may it contain, and for whom?',
            '<strong>View</strong>: the dish. The picture or table for this system, made by that recipe.',
            '<strong>Model</strong>: the facts behind all the views.'),
        'intermediate': '''
<p><strong>Start with people, not with pictures.</strong> Who pays? Who signs? Who has to run it? Whose work changes? Who could stop it? For each, ask what worries them, and write their own words down.</p>
<p><strong>Power and interest</strong> give a first idea of how to work with each group. The finance director has much of both: work closely together. A country head with power and little interest today must be kept satisfied, for silence can turn into a veto. Operations have great interest and little formal power. Keep them informed, and listen,
because they know how it fails.</p>
<p><strong>A concern becomes a question.</strong> "Compliance" is not a concern. "Which personal data leaves the country?" is one. It can be answered, and the answer can be wrong.</p>
<p><strong>One question, one view.</strong> The finance director's view has three source systems and one figure. It leaves out servers, jobs and minutes. Leaving out is most of the work.</p>''',
        'advanced': '''
<p><strong>Generate views from one model.</strong> In the lab each view is a query on the same eight flows. When a German system is added, all the views change: one more source, one more border without approval, and a longest chain of 165 minutes instead of 85. With four hand-drawn pictures, at least one would be forgotten.</p>
<p><strong>A view can show what is missing.</strong> One flow has no owner, so it comes first in the operations view. One transfer has no approval. A picture that is drawn by hand tends to show only what is known. A query can show the gaps just as clearly.</p>
<p><strong>Check coverage in both directions.</strong> The Polish country head asks what will change for their branches, and no view answers. The server inventory exists, and nobody asked for it. The first is a risk for the project. The second is effort to save.</p>
<p><strong>Interests change during the work.</strong> Review the map at every phase. The Polish country head will have high interest in the week when the branches switch over. It is better to meet them before that.</p>''',
        'architect': '''
<p><strong>Conflicting concerns are your real work.</strong> Finance wants all data in one place. Data protection wants as little as possible to leave Poland. Put both on one page with the facts from the model, and look for a design that meets the need behind each wish: balances can travel, names can stay.</p>
<p><strong>Let the stakeholder confirm the view.</strong> Show it and ask: "Is this right, and does it answer your question?" An error found here costs a minute. Record the confirmation with a date. It is your evidence of agreement later.</p>
<p><strong>Use a small set of viewpoints.</strong> ArchiMate, C4 and TOGAF offer many. Choose five or six that your organisation reads, give each a name, a question and an example, and use them in all projects. People learn to read a map they see often.</p>
<p><strong>Do not hide bad news in the wrong view.</strong> If the model shows an unapproved transfer, it belongs in the view of the person who has to decide, before the meeting and not during it.</p>''',
    },
    'diagrams': [
        {'id': 'one-model', 'title': 'One model, four views',
         'caption': 'From the lab. Each view answers one question. A change in the model reaches all of them.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="om-t om-d" class="dg">
<title id="om-t">Views generated from one model</title>
<desc id="om-d">A model with 8 flows feeds four views: sources of a figure for the finance director, personal data across borders for data protection, owners for operations, and longest chain for operations.</desc>
<rect class="dg-acc" x="10" y="70" width="150" height="66" rx="4"/><g class="dg-box"><rect x="230" y="8" width="190" height="42" rx="4"/><rect x="230" y="110" width="190" height="42" rx="4"/><rect x="230" y="161" width="190" height="42" rx="4"/></g><rect class="dg-warn" x="230" y="59" width="190" height="42" rx="4"/>
<g class="dg-txt"><text x="22" y="97">model: 8 flows</text><text x="242" y="34">sources of a figure</text><text x="242" y="85">data across borders</text><text x="242" y="136">owners</text><text x="242" y="187">longest chain</text></g>
<g class="dg-mut"><text x="22" y="119">facts, kept once</text><text x="440" y="34">3 systems</text><text x="440" y="85">1 approval missing</text><text x="440" y="136">1 flow without an owner</text><text x="440" y="187">85 minutes</text></g>
<g class="dg-line"><line x1="160" y1="88" x2="230" y2="29"/><line x1="160" y1="98" x2="230" y2="80"/><line x1="160" y1="108" x2="230" y2="131"/><line x1="160" y1="118" x2="230" y2="182"/></g></svg>'''},
        {'id': 'grid', 'title': 'Power and interest at the start',
         'caption': 'From the lab. A first guess about how to work with people, to be reviewed in each phase.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="gd-t gd-d" class="dg">
<title id="gd-t">Stakeholder grid</title>
<desc id="gd-d">High power and low interest, keep satisfied: Polish country head. High power and high interest, work closely: finance director and data protection officer. Low power and low interest, monitor: nobody yet. Low power and high interest, keep informed: operations lead.</desc>
<rect class="dg-box" x="110" y="10" width="250" height="86" rx="4"/><rect class="dg-acc" x="372" y="10" width="258" height="86" rx="4"/><rect class="dg-box" x="110" y="106" width="250" height="86" rx="4"/><rect class="dg-box" x="372" y="106" width="258" height="86" rx="4"/>
<g class="dg-mut"><text x="122" y="32">keep satisfied</text><text x="384" y="32">work closely with</text><text x="122" y="128">monitor</text><text x="384" y="128">keep informed</text><text x="10" y="56">high power</text><text x="10" y="152">low power</text><text x="185" y="212">low interest</text><text x="455" y="212">high interest</text></g>
<g class="dg-txt"><text x="122" y="62">Polish country head</text><text x="384" y="58">finance director</text><text x="384" y="80">data protection officer</text><text x="384" y="158">operations lead</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Answer four stakeholders from one model of data flows, and check what is missing.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>FLOWS</code> in <code>model.py</code> for one minute. Did you notice the missing approval?',
            '<strong>Run</strong> <code>python views_lab.py</code>. What does each view leave out, and why?',
            '<strong>Write the missing view</strong> for the Polish country head: all flows that start in Poland, with owner and target, in plain words.',
            '<strong>Decide about the server inventory</strong>: who might need it? If nobody does, remove it.',
            '<strong>Add a regulator</strong> as a stakeholder, with two questions. Which can the model already answer, and which facts are missing?',
            '<strong>Place yourself</strong> on the grid for your current project. Is the team treating you accordingly?',
        ],
        'code': [
            tested('model.py: one model and its views', 'stakeholder_views/model.py'),
            tested('views_lab.py', 'stakeholder_views/views_lab.py', 'stakeholder_views/views_lab'),
            tested('test_views.py', 'stakeholder_views/test_views.py'),
        ],
        'verify': ul('The liquidity figure has three source systems.', 'One transfer of personal data has no approval.', 'One concern has no view, and one viewpoint has no concern.', 'The German system changes the chain from 85 to 165 minutes.'),
        'extend': ul('Draw one view as a diagram, generated from the query result (for example in Mermaid or DOT format).', 'Record a confirmation date for each view, and report views whose facts have changed since then.'),
    },
    'scenarios': [
        {'id': 'sc-one-picture', 'title': 'One picture for everybody', 'industry': 'Banking', 'kind': 'Communication', 'context': 'An architect presented a diagram with 120 boxes to eight groups.', 'architecture': 'Data platform in three countries.', 'volume': 'Illustrative.', 'problem': 'No decision was taken in four meetings.', 'symptoms': ul('Questions about the notation.', 'Each group looked for its own part.'),
         'impact': 'Two months lost.', 'investigation': ol('Asked each group for the one question they had come with.'), 'root_cause': 'The picture showed what the architect knew and not what others had asked.', 'mitigation': 'Cancelled the fifth meeting.', 'solution': 'Six small views, one question each, all from the same model. Four decisions were taken in the next two weeks.',
         'steps': ol('Collect questions.', 'Choose or create a viewpoint for each.', 'Leave everything else out.', 'Confirm with one person from the group.'), 'code': tested('Views as queries', 'stakeholder_views/model.py'), 'alternatives': ul('An interactive model that people can filter, for technical readers.'), 'tradeoffs': 'Several views to maintain, unless they are generated.', 'validation': 'The reader can repeat the answer in their own words.',
         'monitoring': 'Decisions taken per meeting.', 'interview': '"The diagram was correct. It just did not answer anybody."'},
        {'id': 'sc-late-veto', 'title': 'The veto in the last week', 'industry': 'Insurance', 'kind': 'Stakeholder analysis', 'context': 'A customer platform was ready to go live.', 'architecture': 'Central customer store with a marketing tool abroad.', 'volume': 'Illustrative.', 'problem': 'Data protection stopped it five days before the date.', 'symptoms': ul('They had been informed once, by e-mail.'), 'impact': 'Three months of delay.',
         'investigation': ol('Read the stakeholder list: the officer was marked "low interest".'), 'root_cause': 'No answer had been taken for no interest. Nobody had asked for their question.', 'mitigation': 'Went live without the export.', 'solution': 'People who can stop the work are asked directly in Phase A, and receive a view that answers their question in each phase.',
         'steps': ol('List who can say no.', 'Ask for their question.', 'Show the view early.', 'Record the answer.'), 'code': snippet('The question of data protection, as a query', '''SELECT source, target, data, country_from, country_to, coalesce(approved, 'MISSING') AS approval
FROM flow
WHERE personal = 1 AND country_from <> country_to;'''),
         'alternatives': ul('A data protection adviser within the team.'), 'tradeoffs': 'An early question may make the design harder.', 'validation': 'Each person with a veto has confirmed a view.', 'monitoring': 'Days since the last contact with each high-power stakeholder.', 'interview': '"We had a low-interest stakeholder with a very high power to stop us."'},
        {'id': 'sc-disagree', 'title': 'Two diagrams, two truths', 'industry': 'Retail', 'kind': 'Consistency', 'context': 'Finance and engineering each had a diagram of the same pipeline.', 'architecture': 'Sales data from seven sources.', 'volume': 'Illustrative.', 'problem': 'Finance signed off five sources, and the pipeline used seven.', 'symptoms': ul('Both diagrams were dated the same month.'), 'impact': 'An audit finding.',
         'investigation': ol('Compared both with the job definitions.'), 'root_cause': 'Each picture was drawn by hand from memory.', 'mitigation': 'Corrected the finance version.', 'solution': 'Flows are recorded once and read from the job definitions where possible. Both views are generated.', 'steps': ol('Choose the source of facts.', 'Generate both.', 'Compare with reality each night.', 'Ask for a new confirmation after a change.'),
         'code': snippet('When did the facts change after somebody signed?', '''SELECT v.name, v.confirmed_by, v.confirmed_on, max(f.changed_on) AS last_change
FROM view_confirmation v
JOIN view_flow vf ON vf.view_name = v.name
JOIN flow f ON f.id = vf.flow_id
GROUP BY v.name, v.confirmed_by, v.confirmed_on
HAVING max(f.changed_on) > v.confirmed_on;'''),
         'alternatives': ul('One owner who draws both by hand, for a very small system.'), 'tradeoffs': 'The model needs care.', 'validation': 'Add a test source: do both views show it?', 'monitoring': 'Views that are older than their facts.', 'interview': '"Two hand-drawn maps of one city, and one was missing a river."'},
    ],
    'questions': [
        Q(1, 'E', 'terms', 'Conceptual', 'What is the difference between a viewpoint and a view?', 'Recipe and dish.', 'A viewpoint defines a kind of picture: its question, readers and contents. A view is the result for one system.', 'You reuse the viewpoint, and make a new view each time.', 'In ISO 42010 the same words are used.', 'Calling every diagram a view.', 'Viewpoint is the recipe, view is the dish.'),
        Q(2, 'E', 'concern', 'Multiple choice', 'Which is the best way to write a concern?', 'Can it be answered?', '"Which personal data leaves the country?"', 'It is a question with an answer that can be checked.', 'None needed.', 'Writing a topic such as "security".', 'A concern is a question.', '#concepts',
          options=['"Compliance"', '"Which personal data leaves the country?"', '"The GDPR"', '"Make it secure"'], answer=1),
        Q(3, 'E', 'stakeholder', 'Conceptual', 'Name five kinds of stakeholder in a data platform.', 'Pay, sign, run, use, stop.', 'For example: the sponsor who pays, the data owner who signs, operations who run it, analysts who use it, and data protection who can stop it.', 'Those who can stop the work are often forgotten.', 'Source system teams and regulators.', 'Listing only users.', 'Who pays, signs, runs, uses and stops?'),
        Q(4, 'E', 'grid', 'Conceptual', 'What do you do with somebody who has much power and little interest?', 'Silence.', 'Keep them satisfied: short, relevant updates, and an early check that nothing will surprise them.', 'Their interest may rise suddenly, with the power to stop you.', 'Ask them for a delegate.', 'Ignoring them because they are quiet.', 'Quiet power needs attention.', '#diagrams'),
        Q(5, 'I', 'leave-out', 'Scenario', 'An engineer complains that the finance director\'s view leaves out all the jobs. How do you answer?', 'For whom?', 'The view answers one question: where does the figure come from? Jobs would hide the answer. They are in the model and in the view for operations.', 'A view is judged by its question.', 'Offer a link to the '
          'more detailed view.', 'Adding "just a few" jobs.', 'Leaving out is the work.', '#concepts'),
        Q(6, 'I', 'sources', 'SQL', 'flow(source, target) holds data flows. List the systems at the very beginning of the chain behind \'liquidity report\'.', 'Walk up, then keep those without an input.',
          "WITH RECURSIVE up(name) AS (\n  SELECT 'liquidity report'\n  UNION\n  SELECT f.source FROM flow f JOIN up ON f.target = up.name)\nSELECT name FROM up\nWHERE name NOT IN (SELECT target FROM flow)\nORDER BY name;", 'Systems that are nobody\'s target are the original sources.', 'Mark sources in a node table.', 'NOT IN with NULL in the target column, which returns nothing.', 'Walk up and keep '
          'the beginnings.', '#lab', output='For the lab: core PL, core UK, treasury.'),
        Q(7, 'I', 'missing', 'Debugging', 'The owners view lists seven flows, but the model has eight. What is the likely cause?', 'NULL.', 'An inner join to a table of owners, or a filter such as owner <> \'\', has dropped the flow without an owner. Use a left join or COALESCE, and show it as NOBODY.', 'The missing row is the important one.', 'Compare the number of rows with '
          'the model in a test.', 'Assuming that the flow was removed.', 'Views must not hide gaps.', '#lab'),
        Q(8, 'I', 'coding', 'Coding', 'concerns is a list of (who, question, viewpoint or None), and viewpoints is a set. Return the unanswered questions and the viewpoints nobody asked for.', 'Two differences.', "def coverage(concerns, viewpoints):\n    asked = {v for _, _, v in concerns}\n    open_questions = [(w, q) for w, q, v in concerns if v not in viewpoints]\n    return open_questions, sorted(viewpoints - asked)",
          'The check runs in both directions: risk on one side, waste on the other.', 'Two anti-joins in SQL.', 'Checking only for missing views.', 'Missing views are risk, unused ones are waste.', '#lab', output="coverage([('cfo', 'why?', None), ('ops', 'who?', 'owners')], {'owners', 'servers'}) returns ([('cfo', 'why?')], ['servers'])."),
        Q(9, 'A', 'conflict', 'Scenario', 'Finance wants all customer data in London. Data protection wants as little as possible to leave Poland. How do you use views to help?', 'Need behind the wish.', 'Show the flows that cross the border and which of them the figure really needs. Balances are necessary, and names are not. Propose keeping identities in Poland and sending a key, and let both '
          'confirm the same view.', 'Facts on one page turn a dispute into a design question.', 'Aggregate in Poland and send totals only.', 'Deciding for the louder side.', 'Find the need behind each wish.', '#concepts'),
        Q(10, 'A', 'set', 'Configuration', 'Define three standard viewpoints for data projects: name, question, readers and what is left out.', 'Few and repeated.', 'For example: Sources of a figure (where does it come from? for finance, without jobs). Data across borders (what leaves? for data protection, without technology). Nightly chain (what runs when, and whom do I '
          'call? for operations, without business rules).', 'Repeated forms are read faster.', 'Take names from ArchiMate or C4 if people know them.', 'Twenty viewpoints nobody remembers.', 'A few maps that people learn to read.', '#concepts'),
        Q(11, 'A', 'confirm', 'Scenario', 'The data owner confirmed a view in March. In June, the flows changed. What should happen?', 'What was confirmed?', 'The confirmation applies to the version of March. Detect the change, send the new view with the difference marked, and ask again. Until then, show the status as "changed since confirmation".', 'A signature belongs to a version.', 'Agree '
          'which small changes need no new confirmation.', 'Treating the old confirmation as still valid.', 'Confirmation has a version.', '#scenarios'),
        Q(12, 'A', 'cycle', 'Debugging', 'The longest chain function never ends after a feed back from the report to the source system was added. Why, and what do you do?', 'A loop.', 'The recursion assumes that there is no cycle. Keep track of the path and stop when a name repeats, and report the loop. Then ask whether the feedback is part of the nightly chain at all.', 'Real '
          'flows can contain loops.', 'Mark feedback flows and leave them out of this view.', 'Raising the recursion limit.', 'State the assumption and test for loops.', '#lab'),
        Q(13, 'X', 'politics', 'Open-ended', 'A director publicly supports your programme and quietly blocks it. How do you find out, and what do you do?', 'Actions and losses.', 'Look at actions: people not released, decisions put off. Ask in private what they would lose, and which condition would make it acceptable. Change the plan where the concern is fair. Otherwise ask the sponsor to decide, with facts '
          'and without blame.', 'Resistance usually protects something.', 'Find a first result that helps their area.', 'Escalating at the first sign.', 'Ask what they would lose.', '#concepts'),
        Q(14, 'X', 'scale', 'Architecture design', 'How would you keep views correct for 3,000 flows that change daily?', 'Read facts, add judgement.', 'Collect flows from lineage and job definitions each night. Keep by hand only what systems do not know: purpose, approval, owner. Generate views, compare them with the last confirmed version, and alert only on changes that matter to the '
          'viewpoint, such as a new border crossing.', 'Nobody can draw 3,000 flows by hand.', 'Cover only critical data sets.', 'Asking the teams to keep a diagram up to date.', 'Generate facts, confirm judgements, alert on what matters.', '#scenarios'),
        Q(15, 'X', 'ai', 'Open-ended', 'A colleague proposes to let a language model write the views from the code. Where does it help, and what do you check?', 'Draft or fact?', 'It can draft explanations in plain words and suggest concerns. The facts (flows, owners, approvals) should come from the model by query. Check every statement against the model, and let the stakeholder confirm. Do not send '
          'confidential flows to a service without approval.', 'A fluent error is harder to notice.', 'Templates filled from queries.', 'Trusting a view because it reads well.', 'Let it explain, not establish, the facts.', '#concepts'),
    ],
    'mistakes': [
        M('One diagram for all', 'It seems efficient.', 'Questions about the notation and no decision.', 'One view per question.', 'A working sketch within a team.'),
        M('Mistaking silence for agreement', 'Everyone is busy.', 'A veto shortly before go-live.', 'Ask directly those who can stop you.', 'None.'),
        M('Drawing views by hand from memory', 'It is quick once.', 'Two pictures disagree.', 'Generate from one model.', 'Early sketches that are thrown away.'),
        M('Topics instead of questions', 'Topics fill a list quickly.', 'A view about "security" that satisfies nobody.', 'Write what they want to know.', 'None.')],
    'decision': {'intro': 'Which view answers the question?', 'rows': [
        ('"Can I trust this figure?"', 'Sources of a figure', 'Few boxes, no technology.'),
        ('"What leaves the country?"', 'Personal data across borders', 'Missing approvals first.'),
        ('"Whom do I call?"', 'Owners', 'Flows without an owner first.'),
        ('"Why is it late?"', 'Longest chain with minutes', 'Only what decides the time.'),
        ('"What changes for my people?"', 'Before and after, for one unit', 'In their words.')]},
    'assessment': {
        'quiz': [
            Z('Terms', 'What does a viewpoint define?', ['The question, readers and contents of a kind of view', 'The finished diagram', 'The database of facts', 'The budget'], 'It is the recipe.'),
            Z('Grid', 'High interest and low power suggests:', ['Keep informed', 'Work closely with', 'Monitor', 'Keep satisfied'], 'And listen, as they often know how it fails.'),
            Z('Lab', 'Which transfer had no approval?', ['E-mail addresses to the campaign tool', 'Customer details from Poland', 'Balances to the report', 'Positions from treasury'], 'From the UK to the US.'),
            Z('Coverage', 'The server inventory was reported because:', ['Nobody had asked for it', 'It was wrong', 'It was missing', 'It was confidential'], 'A view with no concern is waste.'),
            Z('One model', 'What is the main benefit of generating views from one model?', ['They cannot contradict each other', 'They look better', 'They need no stakeholders', 'They are always complete'], 'They can still all be incomplete, if a fact is missing.'),
            Z('Confirmation', 'A stakeholder\'s confirmation applies to:', ['The version they saw', 'All later versions', 'All views', 'The whole project'], 'After a relevant change, ask again.')],
        'assignment': '<p>For a system you know, list at least five stakeholders with power, interest and one question each. Record the data flows once, with the facts needed to answer the questions. Generate at least three views by query, one of which shows something missing, and run the coverage check both ways. Show one view to a '
                      'real reader, and note what they understood.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: concerns as questions 2, one model 2, three generated views with a gap shown 3, coverage check 1, reader\'s feedback 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['People first, pictures second.', 'A concern is a question.', 'Viewpoint: recipe. View: dish.', 'One model, many views.', 'Check coverage both ways.'],
        'terms': [('Stakeholder', 'Has an interest in the system.'), ('Concern', 'What they want to know.'), ('Viewpoint', 'Definition of a kind of view.'), ('View', 'The result for one system.'), ('Coverage', 'Every concern has a view, and every view a concern.')],
        'configs': [('Viewpoint entry', 'name, question, readers, left out', 'Five or six in all'), ('Stakeholder entry', 'power, interest, question, last contact', 'Reviewed each phase'), ('Confirmation', 'who, when, version', 'Expires with a relevant change')],
        'practices': ['Ask for the one question.', 'Show gaps first.', 'Tell bad news before the meeting.'],
        'talking': ['The diagram was correct. It did not answer anybody.', 'Quiet power needs attention.', 'Balances can travel, names can stay.']},
    'references': [
        {'title': 'The TOGAF Standard, 10th Edition (The Open Group)', 'url': 'https://publications.opengroup.org/c220', 'version': '10th Edition', 'note': 'Stakeholder management, architecture views and viewpoints. Free registration may be required.'},
        {'title': 'ISO/IEC 42010 (overview on Wikipedia)', 'url': 'https://en.wikipedia.org/wiki/ISO/IEC_42010', 'version': 'online', 'note': 'An overview of the standard behind the words stakeholder, concern, view and viewpoint.'},
        {'title': 'The C4 model', 'url': 'https://c4model.com/', 'version': 'online', 'note': 'A small set of views for software, at four levels of detail.'}],
}
