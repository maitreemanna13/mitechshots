"""Chapter: architecture diagrams and documentation that people use (Module 5).

Original explanations, examples and diagrams. Tested code: tools/course_code/living_docs. Larkfield Parcels is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'architecture-documentation',
    'title': 'Architecture Diagrams and Documentation That People Use',
    'description': 'Draw for a reader, generate what the system already knows, and check the parts people write by hand so that '
                   'documentation stays true.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 with SQLite (standard library only). Diagrams are produced as Mermaid text.',
    'lab_minutes': 40,
    'prerequisites': ['Conceptual, Logical and Physical (this module). Basic lineage.'],
    'objectives': [
        'Choose the view that answers a particular reader\'s question.',
        'Draw diagrams that can be read without a presenter.',
        'Generate diagrams and a data dictionary from metadata.',
        'Find missing and stale descriptions automatically.',
        'Write a runbook entry that helps at 3 a.m.',
    ],
    'why': '<p>Most documentation is written once, for an approval, and is wrong within a quarter. People find one wrong sentence, stop trusting the rest, and '
           'ask the same engineer again.</p>'
           '<p>The answer is to write less. Let the system describe what it knows: tables, columns, inputs and outputs. Spend your own effort '
           'on what it cannot know, such as meaning, reasons and what to do when it breaks. In the lab you generate two diagrams and a dictionary, '
           'then let a script find a description of a column that was removed.</p>',
    'roles': ['Data Architect', 'Data Engineer', 'Analytics Engineer', 'Tech Lead'],
    'outcomes': ['A small set of views with clear readers.', 'Documentation that changes with the schema.', 'A checked runbook.'],
    'concepts': {
        'simple': ul(
            '<strong>View</strong>: a picture or text that answers one group\'s question.',
            '<strong>Context view</strong>: the whole system as one box, with the people and systems around it.',
            '<strong>Diagram as code</strong>: a diagram written as text, stored and reviewed like code.',
            '<strong>Data dictionary</strong>: what each table and column means.',
            '<strong>Runbook</strong>: what to do when something goes wrong.'),
        'intermediate': '''
<p><strong>Start from the question.</strong> "What does the platform exchange with the rest of the company?" needs a context view with four boxes. "What
feeds penalties?" needs the job view. One diagram that tries to answer both answers neither. The C4 model offers a useful ladder: context,
containers, components and code. Most teams need the first two.</p>
<p><strong>Make each diagram readable alone.</strong> Give it a title that says what it shows, label the arrows or explain them, use one meaning per
shape and colour, and add a date or the source it was generated from. Try the hallway test: show it to a colleague for one minute and ask
them to explain it.</p>
<p><strong>The lab produces both views from one list of jobs.</strong> The context view hides internal tables and shows three exchanges. The job view shows every
step. Neither is drawn by hand, so neither can disagree with the other.</p>''',
        'advanced': '''
<p><strong>Split what is known from what is meant.</strong> Column names, types and dependencies are in the database and the job definitions. Generate them. Meaning,
units and reasons are in people's heads. Write those once, next to the code, and check that they still match.</p>
<p><strong>Check in both directions.</strong> Missing descriptions are easy to see. Stale ones are worse, because they look helpful. The lab lists five items without a
description, and one description of <code>silver_scans.depot</code>, a column that no longer exists.</p>
<p><strong>Runbooks can be checked too.</strong> The lab compares the runbook with the job list and asks each entry for an alert, a first action and an
owner. It finds a job without an entry, an entry without a first action, and an entry for a job that does not exist. A script cannot
tell you whether the advice is good. It can tell you whether there is any.</p>''',
        'architect': '''
<p><strong>Decide the minimum.</strong> For a data platform: one context view, one view of the main components, generated lineage and dictionary, the decision log, and a
runbook for each critical job. If you cannot keep something true, do not publish it.</p>
<p><strong>Different readers need different paths.</strong> Someone learning wants a tutorial, someone working wants steps, someone checking wants reference,
and someone deciding wants explanation. The Diátaxis framework names these four kinds. Mixing them is why many wikis are hard to use.</p>
<p><strong>Put documentation where the work is.</strong> In the repository, changed in the same pull request, shown in the catalogue. Make a missing
description fail the build for governed tables. Do this only after the generated part works, or people will write "TBD" to please the
check.</p>
<p><strong>Measure use, not volume.</strong> Which pages are opened during incidents? Which questions still arrive in chat? Repeated questions are the best list
of what to write next.</p>''',
    },
    'diagrams': [
        {'id': 'zoom', 'title': 'Two views from one source',
         'caption': 'From the lab. The same job list gives a context view for anyone and a job view for the team.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="zo-t zo-d" class="dg">
<title id="zo-t">Context view and job view</title>
<desc id="zo-d">Top: scan gateway and claims app feed the platform, which feeds finance. Bottom: load_scans and load_claims feed build_penalties, which feeds send_invoices.</desc>
<g class="dg-mut"><text x="10" y="20">context view: for anyone</text><text x="10" y="138">job view: for the team</text></g>
<g class="dg-box"><rect x="10" y="30" width="140" height="32" rx="4"/><rect x="10" y="72" width="140" height="32" rx="4"/><rect x="490" y="50" width="140" height="36" rx="4"/></g><rect class="dg-acc" x="240" y="40" width="160" height="56" rx="4"/>
<g class="dg-txt"><text x="22" y="51">scan gateway</text><text x="22" y="93">claims app</text><text x="285" y="73">platform</text><text x="530" y="73">finance</text></g>
<g class="dg-line"><line x1="150" y1="46" x2="240" y2="60"/><line x1="150" y1="88" x2="240" y2="76"/><line x1="400" y1="68" x2="490" y2="68"/></g>
<g class="dg-acc"><rect x="10" y="148" width="140" height="28" rx="4"/><rect x="10" y="184" width="140" height="28" rx="4"/><rect x="240" y="164" width="160" height="32" rx="4"/></g><rect class="dg-box" x="490" y="164" width="140" height="32" rx="4"/>
<g class="dg-txt"><text x="22" y="167">load_scans</text><text x="22" y="203">load_claims</text><text x="252" y="185">build_penalties</text><text x="502" y="185">send_invoices</text></g>
<g class="dg-line"><line x1="150" y1="162" x2="240" y2="175"/><line x1="150" y1="198" x2="240" y2="186"/><line x1="400" y1="180" x2="490" y2="180"/></g></svg>'''},
        {'id': 'split', 'title': 'Generate facts, write meaning, check both',
         'caption': 'The check compares what people wrote with what the system contains, in both directions.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="sp-t sp-d" class="dg">
<title id="sp-t">Sources of documentation</title>
<desc id="sp-d">Schema and job list are read from the system. Descriptions and the runbook are written by people. Both feed the published documentation. A check reports missing and stale items.</desc>
<rect class="dg-box" x="10" y="15" width="190" height="56" rx="4"/><rect class="dg-box" x="10" y="95" width="190" height="56" rx="4"/><rect class="dg-warn" x="250" y="55" width="160" height="56" rx="4"/><rect class="dg-acc" x="460" y="55" width="170" height="56" rx="4"/>
<g class="dg-txt"><text x="22" y="38">system facts</text><text x="22" y="118">written by people</text><text x="262" y="78">check</text><text x="472" y="78">published docs</text></g>
<g class="dg-mut"><text x="22" y="58">schema, jobs</text><text x="22" y="138">meaning, runbook</text><text x="262" y="98">missing, stale</text><text x="472" y="98">diagram, dictionary</text></g>
<g class="dg-line"><line x1="200" y1="43" x2="250" y2="75"/><line x1="200" y1="123" x2="250" y2="92"/><line x1="410" y1="83" x2="460" y2="83"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Generate documentation from metadata, and find what people still have to write or correct.',
        'setup': '<p>Python 3.10 or later. Nothing to install. To see the diagrams drawn, paste the Mermaid text into any Mermaid viewer.</p>',
        'steps': [
            '<strong>Read</strong> <code>JOBS</code> in <code>docs.py</code> and sketch the context view by hand.',
            '<strong>Run</strong> <code>python docs_lab.py</code> and compare your sketch with section 1.',
            '<strong>Add a column</strong> to <code>silver_claims</code> in <code>TABLES</code> and rerun. Which parts changed without any writing?',
            '<strong>Fix section 4</strong>: describe the missing items and remove the stale one. What is the unit of <code>pence</code>, and why does it matter?',
            '<strong>Write</strong> the runbook entry for <code>load_claims</code>. Would it help someone who has never seen the job?',
            '<strong>Make it enforceable</strong>: exit with an error when a gold table has a missing description.',
        ],
        'code': [
            tested('docs.py: generators and checks', 'living_docs/docs.py'),
            tested('docs_lab.py', 'living_docs/docs_lab.py', 'living_docs/docs_lab'),
            tested('test_docs.py', 'living_docs/test_docs.py'),
        ],
        'verify': ul('The context view has four boxes and three arrows.', 'Five items lack a description; one description is stale.',
                     'The runbook check reports three problems.', 'A new column appears in the dictionary marked TODO.'),
        'extend': ul('Write the dictionary to a Markdown file and fail when the committed file differs from the generated one.', 'Colour jobs in the Mermaid output by owner.'),
    },
    'scenarios': [
        {'id': 'sc-stale-unit', 'title': 'The description that was wrong', 'industry': 'Energy', 'kind': 'Stale documentation',
         'context': 'An analyst used a column described as "consumption in kWh".', 'architecture': 'Warehouse with a wiki data dictionary.', 'volume': 'Illustrative.',
         'problem': 'The values had been in MWh since a source change.', 'symptoms': ul('Forecasts were a thousand times too low for some sites.'), 'impact': 'A wrong purchase forecast, caught late.',
         'investigation': ol('Compared the column with meter readings.', 'Found the source change in a ticket, not in the wiki.'),
         'root_cause': 'The unit lived only in a wiki that was separate from the code.', 'mitigation': 'Corrected the wiki and told its users.',
         'solution': 'Units are part of the column name, descriptions live beside the model, and a range test fails when the scale changes.',
         'steps': ol('Rename to consumption_mwh through a view.', 'Move descriptions into the repository.', 'Add the range test.'),
         'code': snippet('Documentation that can fail', '''columns:
  - name: consumption_mwh
    description: Metered consumption per site and day, in MWh.
    tests:
      - accepted_range: {min_value: 0, max_value: 500}''', 'yaml'),
         'alternatives': ul('A separate unit column.'), 'tradeoffs': 'Renaming needs a period with both names.', 'validation': 'Compare a sample with the meter system.', 'monitoring': 'Daily range and median per site.',
         'interview': '"A stale description is worse than none, because people believe it."'},
        {'id': 'sc-three-am', 'title': 'A runbook that said "restart the job"', 'industry': 'Logistics', 'kind': 'Operations',
         'context': 'A new engineer was on call alone.', 'architecture': 'Scheduled loads from a gateway.', 'volume': 'Illustrative.',
         'problem': 'Restarting doubled a day of scans.', 'symptoms': ul('Duplicates in every morning report.'), 'impact': 'Half a day of cleaning.',
         'investigation': ol('Read the runbook as if knowing nothing.', 'Noted each question it left open.'),
         'root_cause': 'The entry did not say that this job was unsafe to repeat.', 'mitigation': 'Removed the duplicates.',
         'solution': 'Entries state the symptom, whether a rerun is safe, the first action, how to confirm recovery, and whom to call. The job itself was also made safe to repeat.',
         'steps': ol('Rewrite the ten most used entries.', 'Let a newcomer rehearse one each month.', 'Fix jobs that are unsafe to repeat.'),
         'code': snippet('An entry that helps', '''## load_scans
Alert:         no successful load for 120 minutes
Who notices:   depots see old positions on the tracking page
Safe to rerun: yes, loads by scan_id
First action:  open the gateway status page; if it is up, rerun the job
Recovered if:  newest arrival in silver is less than 20 minutes old
Then call:     Operations data team, phone number in the rota''', 'markdown'),
         'alternatives': ul('Automatic recovery for the common case.'), 'tradeoffs': 'Entries need upkeep after each change.', 'validation': 'Someone who did not write it follows it in a drill.', 'monitoring': 'Incidents where the runbook was opened, and whether it helped.',
         'interview': '"The best fix for that runbook was a job that was safe to repeat."'},
        {'id': 'sc-wall', 'title': 'The diagram with 140 boxes', 'industry': 'Banking', 'kind': 'Views',
         'context': 'One poster showed every system.', 'architecture': 'Enterprise landscape.', 'volume': 'Illustrative: 140 systems.', 'problem': 'It was used in no meeting.', 'symptoms': ul('Each presenter drew a new sketch.'),
         'impact': 'Five sketches that contradicted each other.', 'investigation': ol('Asked each group what they needed to know.'), 'root_cause': 'It was made to be complete, not to answer a question.', 'mitigation': 'Took it down.',
         'solution': 'Six small views, each titled with the question it answers, generated from one inventory.',
         'steps': ol('List readers and questions.', 'Draw one view for each.', 'Generate them from the inventory.'),
         'code': snippet('A view needs a reader and a question', '''view                 reader             question
context              anyone             who exchanges data with the platform?
penalties lineage    finance, audit     where does this amount come from?
personal data        privacy            which systems hold customer details?
critical path        on call            what must finish before 06:00?''', 'text'),
         'alternatives': ul('An interactive landscape tool with filters.'), 'tradeoffs': 'More views to name and keep.', 'validation': 'The one-minute test with a colleague.', 'monitoring': 'Which views are opened.',
         'interview': '"Complete is not the same as useful. I drew one view per question."'},
    ],
    'questions': [
        Q(1, 'E', 'view', 'Conceptual', 'What should you know before drawing an architecture diagram?', 'Two things.', 'Who will read it and which question it must answer.', 'They decide what to leave out.', 'Also where it will be shown.', 'Starting with the tool.', 'Reader and question first.'),
        Q(2, 'E', 'context', 'Multiple choice', 'Which view would you show to a new finance manager?', 'Least detail.', 'A context view.', 'It shows what the platform exchanges with finance and others.', 'None needed.', 'Showing the full job graph.', 'Zoom out for outsiders.', '#diagrams',
          options=['The table schema', 'The job graph', 'The context view', 'The network layout'], answer=2),
        Q(3, 'E', 'code', 'Conceptual', 'What is the advantage of a diagram as code?', 'Review and history.', 'It can be reviewed, compared, versioned and generated like any other text.', 'Changes arrive with the code they describe.', 'A drawing tool is better for a one-off workshop.', 'Expecting a perfect layout.', 'Text can be reviewed and generated.'),
        Q(4, 'E', 'runbook', 'Conceptual', 'Name four things a runbook entry must tell the person on call.', 'At 3 a.m.', 'What the alert means, whether a rerun is safe, the first action, and how to tell that it has recovered. Then whom to call.', 'They may never have seen the job.', 'Add links to logs.', 'Explaining the architecture at length.', 'Meaning, safety, action, recovery.', '#scenarios'),
        Q(5, 'I', 'stale', 'Scenario', 'Why is a stale description worse than a missing one?', 'What does the reader do next?', 'A gap makes the reader ask. A wrong description is believed and used.', 'It also damages trust in everything else.', 'Show the date of the last check.', 'Measuring only how much is documented.', 'Missing prompts a question, stale prompts a mistake.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'Tables schema_columns(table_name, column_name) and descriptions(table_name, column_name, text). List columns without a description and descriptions without a column, with a label.', 'Two anti-joins.',
          "SELECT 'missing' AS problem, c.table_name, c.column_name\nFROM schema_columns c LEFT JOIN descriptions d USING (table_name, column_name)\nWHERE d.text IS NULL\nUNION ALL\n"
          "SELECT 'stale', d.table_name, d.column_name\nFROM descriptions d LEFT JOIN schema_columns c USING (table_name, column_name)\nWHERE c.column_name IS NULL\nORDER BY 1, 2, 3;", 'Each half finds one direction.', 'FULL OUTER JOIN.', 'Checking only for gaps.', 'Compare in both directions.', '#lab',
          output='For the lab, column level: five missing rows and one stale row, silver_scans.depot.'),
        Q(7, 'I', 'generate', 'Conceptual', 'Which parts of a data dictionary should be generated and which written?', 'Who knows it?', 'Generate names, types, required flags, dependencies and freshness. Write meaning, units, reasons and warnings.', 'The system knows facts, people know meaning.', 'Draft text with a tool and have the owner confirm it.', 'Typing column types by hand.', 'Facts from the system, meaning from people.', '#diagrams'),
        Q(8, 'I', 'mermaid', 'Coding', 'Write a function that turns a list of (from, to) pairs into Mermaid flowchart text, where names may contain spaces.', 'Use ids with quoted labels.',
          'def mermaid(edges):\n    names = sorted({n for e in edges for n in e})\n    ids = {n: f\'n{i}\' for i, n in enumerate(names)}\n    lines = [\'flowchart LR\'] + [f\'  {ids[n]}["{n}"]\' for n in names]\n    return \'\\n\'.join(lines + [f\'  {ids[a]} --> {ids[b]}\' for a, b in edges])',
          'Short ids avoid problems with spaces; quoted labels keep the real names.', 'Another text format such as Graphviz DOT.', 'Using names with spaces as ids, which does not parse.', 'Ids for the parser, labels for people.', '#lab',
          output='mermaid([("claims app", "platform")]) gives flowchart LR, two labelled nodes and n0 --> n1.'),
        Q(9, 'A', 'enforce', 'Scenario', 'A check requires a description for every column. A week later, 300 columns say "TBD". What went wrong?', 'What was measured?', 'The rule measured presence, not usefulness, and applied to everything at once. Limit it to governed tables, reject placeholders, and start with keys, money and dates.', 'People satisfy the check, not the reader.', 'Review a sample each month.', 'Adding a minimum length.', 'Require less, and make it count.', '#concepts'),
        Q(10, 'A', 'kinds', 'Scenario', 'A wiki page mixes a tutorial, a list of settings and a history of decisions. How would you split it?', 'Four needs.', 'A tutorial for learners, steps for a task, reference for settings, and an explanation or decision record for the reasons. Link them.', 'Each reader has a different need at the time.', 'Keep one page with clear sections when it is short.', 'Adding a table of contents.', 'One kind of need per page.', '#concepts'),
        Q(11, 'A', 'drift', 'Debugging', 'A generated lineage diagram lacks a job that everyone knows exists. What are the likely causes?', 'Where does the generator look?', 'The job runs outside the scheduler, writes through a tool that reports no metadata, or runs so rarely that the log window misses it.', 'A generated diagram shows only what its source contains.', 'Add a manual entry with an owner and an end date.', 'Drawing the box by hand and moving on.', 'Generated means complete only for its source.', '#lab'),
        Q(12, 'A', 'colour', 'Debugging', 'Readers misread a diagram in which red means both "critical" and "to be removed". How do you fix it?', 'One meaning.', 'Give each visual property one meaning, add a legend, and do not rely on colour alone: use labels or line styles too.', 'Some readers cannot tell the colours apart.', 'Two separate diagrams.', 'Explaining it in the meeting.', 'One property, one meaning, and a legend.', '#concepts'),
        Q(13, 'X', 'minimum', 'Architecture design', 'Define the minimum documentation for a platform with 10 teams and 400 tables.', 'What can stay true?', 'A context view, a component view, generated lineage and dictionary, owners for all tables, full descriptions for governed ones, decision records, and runbooks for critical jobs. Check all of them automatically.', 'Anything that cannot be kept true costs trust.', 'Different levels by table importance.', 'A template with 30 sections for each table.', 'Small, true and checked.', '#concepts'),
        Q(14, 'X', 'ai', 'Open-ended', 'A tool can write descriptions for all 4,000 columns automatically. Would you use it?', 'Who confirms?', 'As drafts, marked as unconfirmed, with owners confirming keys, money, dates and personal data first. Do not publish guesses as facts.', 'The tool sees names and samples, not business rules.', 'Use it to find contradictions between names and values.', 'Reporting 100% documented the next day.', 'Generated text is a draft until an owner confirms it.', '#scenarios'),
        Q(15, 'X', 'audit', 'Architecture design', 'An auditor asks how a figure on a 2025 report was produced. What must your documentation support?', 'As it was then.', 'The lineage, code version, definitions and data version at that date: versioned models and descriptions, run logs with the code version, and retained data or a way to rebuild it.', 'Today\'s documentation describes today\'s system.', 'Archive a pack with each regulatory report.', 'Showing the current lineage.', 'Documentation needs history too.', '#decision'),
    ],
    'mistakes': [
        M('One diagram for everyone', 'It saves work.', 'Nobody uses it.', 'One view per question.', 'Very small systems.'),
        M('Writing facts by hand', 'It is quick the first time.', 'Types and columns are soon out of date.', 'Generate them.', 'Before the system exists.'),
        M('Checking only for gaps', 'Coverage is easy to count.', 'Wrong descriptions stay.', 'Check for stale entries too.', 'None.'),
        M('Documentation as a final task', 'The code comes first.', 'It is never written.', 'Same pull request as the change.', 'Throwaway experiments.')],
    'decision': {'intro': 'Which document answers the question?', 'rows': [
        ('"What is this platform?"', 'Context view', 'One minute to read.'),
        ('"Where does this number come from?"', 'Generated lineage', 'Always matches the jobs.'),
        ('"What does this column mean?"', 'Dictionary with owner', 'Meaning beside the facts.'),
        ('"Why was it built like this?"', 'Decision record', 'Reasons, options, consequences.'),
        ('"It broke. What now?"', 'Runbook entry', 'First action and how to confirm.')]},
    'assessment': {
        'quiz': [
            Z('Views', 'What does the lab\'s context view hide?', ['Internal tables', 'The finance system', 'The scan gateway', 'The platform'], 'It shows only exchanges with the outside.'),
            Z('Facts', 'Which of these should be generated?', ['Column types', 'The reason for a rule', 'What "late" means', 'Who to phone'], 'The database knows it already.'),
            Z('Stale', 'silver_scans.depot was reported because:', ['It is described but no longer exists', 'It has no description', 'It has no owner', 'It is never read'], 'The description outlived the column.'),
            Z('Runbooks', 'What was missing from the build_penalties entry?', ['The first action', 'The owner', 'The alert', 'The job name'], 'It says what is wrong but not what to do.'),
            Z('Diagrams', 'A diagram passes the hallway test when:', ['A colleague can explain it after one minute', 'It fits on one page', 'It shows every system', 'It was made with a standard tool'], 'It must work without a presenter.'),
            Z('Trust', 'You cannot keep a page true. The best choice is to:', ['Remove it or generate it', 'Add a warning and leave it', 'Make it longer', 'Move it to another tool'], 'Wrong pages cost trust in the rest.')],
        'assignment': '<p>For a small pipeline you can run, produce a context view and a job view as diagram text, a generated dictionary, and a runbook entry for its most important job. Add a script that reports missing '
                      'and stale descriptions. Ask someone else to explain the context view and write down what they misunderstood.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: views with a reader and question 3, generator and check 4, runbook 2, reader test 1. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Reader and question first.', 'Generate facts, write meaning.', 'Check for missing and stale.', 'A runbook starts with a first action.', 'Publish only what you can keep true.'],
        'terms': [('View', 'Answers one group\'s question.'), ('Context view', 'The system and its neighbours.'), ('C4', 'Context, containers, components, code.'), ('Diagram as code', 'A diagram written as text.'), ('Runbook', 'Actions for known problems.')],
        'configs': [('Description check', 'governed tables only', 'Start small'), ('Runbook fields', 'alert, safe to rerun, first action, recovery, owner', 'Checked for presence'), ('Generated file', 'compared in the pipeline', 'Fails when out of date')],
        'practices': ['Change documentation in the same pull request.', 'Rehearse one runbook a month.', 'Turn repeated questions into pages.'],
        'talking': ['A stale description is worse than none.', 'One view per question.', 'The system knows facts, people know meaning.']},
    'references': [
        {'title': 'The C4 model', 'url': 'https://c4model.com/', 'version': 'current', 'note': 'Context, containers, components and code.'},
        {'title': 'arc42 documentation', 'url': 'https://docs.arc42.org/home/', 'version': 'current', 'note': 'A practical template for architecture documentation.'},
        {'title': 'Diátaxis', 'url': 'https://diataxis.fr/', 'version': 'current', 'note': 'Tutorials, how-to guides, reference and explanation.'},
        {'title': 'Mermaid: Flowcharts syntax', 'url': 'https://mermaid.js.org/syntax/flowchart.html', 'version': 'current', 'note': 'The diagram text used in the lab.'}],
}
