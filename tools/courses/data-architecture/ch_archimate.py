"""Chapter: ArchiMate, Zachman and DAMA-DMBOK alongside TOGAF (Module 6).

Original explanations, examples and diagrams. Tested code: tools/course_code/archimate_model. Northmoor Bank is fictional.
The export was validated against The Open Group's published exchange schema while this chapter was written.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'archimate-zachman-dmbok',
    'title': 'ArchiMate, Zachman and DAMA-DMBOK Alongside TOGAF',
    'description': 'Use TOGAF for the method, ArchiMate for the language, Zachman for the questions and DMBOK for the subject, with a '
                   'model you can check, trace and export.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'ArchiMate 3.2, ArchiMate model exchange format 3.x, DAMA-DMBOK2, TOGAF Standard 10th Edition. Lab: Python 3.10 (standard library only).',
    'lab_minutes': 45,
    'prerequisites': ['Content Framework, and Stakeholders and Viewpoints (this module).'],
    'objectives': [
        'Say what each of the four frameworks is for, and what it is not for.',
        'Read and write a small ArchiMate model with correct relationships.',
        'Trace the effect of a failure through a model.',
        'Use the Zachman grid and the DMBOK areas to find what has been forgotten.',
        'Combine the four without doing the same work four times.',
    ],
    'why': '<p>"We use Zachman here, so we cannot use TOGAF." Northmoor lost two meetings to sentences like this. The frameworks do not compete, because they answer different questions. A method, a language, a checklist of questions and a map of a subject can live together.</p>'
           '<p>The practical problem is another one: a diagram in a drawing tool cannot be checked. In the lab the architecture is a small ArchiMate model in code. It refuses a relationship that makes no sense, shows which business processes suffer when a cluster fails, and writes a file in the exchange format that modelling tools can open.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Solution Architect', 'Data Governance Lead'],
    'outcomes': ['A clear use for each framework.', 'An ArchiMate model that is checked and exported.', 'Two lists of things that nobody has covered.'],
    'concepts': {
        'simple': ul(
            '<strong>TOGAF</strong> is a method: how do we develop and look after an architecture?',
            '<strong>ArchiMate</strong> is a language: how do we draw it so that everyone reads the same thing?',
            '<strong>Zachman</strong> is a classification: which questions, from whose perspective, have we described?',
            '<strong>DAMA-DMBOK</strong> is a body of knowledge: what belongs to data management?',
            '<strong>Element</strong> and <strong>relationship</strong>: the nouns and verbs of ArchiMate, for example "pipeline" <em>serves</em> "process".'),
        'intermediate': '''
<p><strong>ArchiMate in one minute.</strong> Elements belong to layers. Business: actors, processes, objects. Application: components, services, data objects. Technology: nodes, system software, artifacts. Each layer has active parts (who acts), behaviour (what happens) and passive parts (what is acted on). Relationships join them.</p>
<p><strong>Four relationships take you far.</strong> <em>Serving</em>: one thing offers its function to another. <em>Access</em>: behaviour or a component reads or writes data. <em>Realization</em>: something concrete makes something abstract real, such as a table and a business object. <em>Assignment</em>: somebody performs something.</p>
<p><strong>Zachman is a grid.</strong> Six questions as columns: what, how, where, who, when, why. Perspectives as rows, from the executive to the engineer. Each cell is one kind of description. It is not a method, and it gives no order of work.</p>
<p><strong>DMBOK lists eleven knowledge areas,</strong> with data governance in the centre: architecture, modelling and design, storage and operations, security, integration, documents and content, reference and master data, warehousing and BI, metadata, and quality.</p>''',
        'advanced': '''
<p><strong>A model can be wrong in a way that a drawing cannot.</strong> In the lab, "account table serves the process Report liquidity" is refused. A table does nothing. A pipeline reads it and serves the process. The rule set in the lab is a small part of the full specification and stricter than it, which is often what a team needs.</p>
<p><strong>Direction carries meaning.</strong> If the account pipeline fails, the table it writes is stale, and so everything that reads the table suffers. The credit process is affected although no line joins it to that pipeline. A reader that fails does not harm the data. The lab tests both.</p>
<p><strong>Use the exchange format.</strong> The Open Group publishes a file format for models. A model generated from your catalogue can be opened in a modelling tool such as Archi, and one drawn by an architect can be checked by a script. Validate the file against the published schema before you send it.</p>
<p><strong>Holes are information, if you ask for them.</strong> The grid in the lab has 24 cells, and 10 are empty. That is no problem. Two of them, "where" and "who" from the architect\'s view, are needed for the next decision, and that is one.</p>''',
        'architect': '''
<p><strong>One task for each framework.</strong> Run the work with the ADM. Draw with ArchiMate where precision helps, and with simple boxes elsewhere. Take the Zachman questions when you review a set of documents: which question has nobody answered? Use the DMBOK areas when you define responsibilities: which area has no owner?</p>
<p><strong>Do not fill frameworks.</strong> Completing all cells or areas is a project without an end. Start from a decision, and look up which cells it needs.</p>
<p><strong>Translate for your readers.</strong> Very few directors read ArchiMate. Keep the model precise, and generate simple views for them. The notation is for the people who work on the model.</p>
<p><strong>Others you will meet.</strong> C4 is popular for software structure, BPMN for detailed processes, and DCAM or similar models for assessing data management. Ask of each: method, language, checklist or subject? That tells you quickly where it fits, and whether you already have one for the purpose.</p>''',
    },
    'diagrams': [
        {'id': 'roles', 'title': 'Four frameworks, four jobs',
         'caption': 'They overlap at the edges. The main purpose of each is different.',
         'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="fr-t fr-d" class="dg">
<title id="fr-t">What each framework is for</title>
<desc id="fr-d">TOGAF is a method and answers how we work. ArchiMate is a language and answers how we draw. Zachman is a grid and answers what we have described. DMBOK is a map of a subject and answers what belongs to data management.</desc>
<rect class="dg-acc" x="10" y="20" width="145" height="130" rx="4"/><g class="dg-box"><rect x="168" y="20" width="145" height="130" rx="4"/><rect x="326" y="20" width="145" height="130" rx="4"/><rect x="484" y="20" width="146" height="130" rx="4"/></g>
<g class="dg-txt"><text x="22" y="46">TOGAF</text><text x="180" y="46">ArchiMate</text><text x="338" y="46">Zachman</text><text x="496" y="46">DMBOK</text></g>
<g class="dg-mut"><text x="22" y="70">a method</text><text x="180" y="70">a language</text><text x="338" y="70">a grid</text><text x="496" y="70">a subject map</text><text x="22" y="106">how do we</text><text x="22" y="124">work?</text><text x="180" y="106">how do we</text><text x="180" y="124">draw it?</text><text x="338" y="106">what have we</text><text x="338" y="124">described?</text><text x="496" y="106">what belongs to</text><text x="496" y="124">data work?</text></g></svg>'''},
        {'id': 'impact', 'title': 'Impact through the data',
         'caption': 'From the lab. The account pipeline fails. Credit suffers, although nothing joins it to the pipeline directly.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="ip-t ip-d" class="dg">
<title id="ip-t">Effect of a failed pipeline</title>
<desc id="ip-d">The account pipeline writes the account table. The liquidity pipeline and credit scoring read it. They serve the processes report liquidity and grant credit. A failure of the account pipeline reaches both processes.</desc>
<rect class="dg-warn" x="5" y="88" width="132" height="44" rx="4"/><rect class="dg-acc" x="172" y="88" width="112" height="44" rx="4"/><g class="dg-box"><rect x="325" y="30" width="146" height="44" rx="4"/><rect x="325" y="146" width="146" height="44" rx="4"/><rect x="506" y="30" width="129" height="44" rx="4"/><rect x="506" y="146" width="129" height="44" rx="4"/></g>
<g class="dg-txt"><text x="14" y="115">account pipeline</text><text x="181" y="115">account table</text><text x="335" y="57">liquidity pipeline</text><text x="335" y="173">credit scoring</text><text x="516" y="57">report liquidity</text><text x="516" y="173">grant credit</text></g>
<g class="dg-line"><line x1="137" y1="110" x2="172" y2="110"/><line x1="284" y1="100" x2="325" y2="56"/><line x1="284" y1="120" x2="325" y2="164"/><line x1="471" y1="52" x2="506" y2="52"/><line x1="471" y1="168" x2="506" y2="168"/></g><g class="dg-mut"><text x="137" y="80">writes</text><text x="255" y="72">read by</text><text x="255" y="158">read by</text><text x="470" y="22">serves</text><text x="470" y="208">serves</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Build, check, trace and export an ArchiMate model, then look for holes with Zachman and DMBOK.',
        'setup': '<p>Python 3.10 or later. Nothing to install. To open the result as a diagram, the free tool Archi is optional.</p>',
        'steps': [
            '<strong>Draw</strong> the model in <code>model.py</code> on paper: business at the top, technology at the bottom.',
            '<strong>Run</strong> <code>python archimate_lab.py</code>. Why may a table not serve a process?',
            '<strong>Add a business actor</strong> "Treasury" who performs "Report liquidity". You need the type BusinessActor, the relationship Assignment and one new allowed rule.',
            '<strong>Trace the scoring server</strong> by hand. Why is liquidity safe?',
            '<strong>Write the export to a file</strong>, and open it in a modelling tool if you have one. What does the file not contain?',
            '<strong>Choose a decision</strong> from your work and name the three Zachman cells it needs. Are they filled?',
        ],
        'code': [
            tested('model.py: check, trace and export', 'archimate_model/model.py'),
            tested('coverage.py: Zachman cells and DMBOK areas', 'archimate_model/coverage.py'),
            tested('archimate_lab.py', 'archimate_model/archimate_lab.py', 'archimate_model/archimate_lab'),
            tested('test_model.py', 'archimate_model/test_model.py'),
        ],
        'verify': ul('The wrong relationship is refused.', 'A failure of the account pipeline reaches both business processes.', 'The export holds 11 elements and 13 relationships.', 'Two needed Zachman cells and two DMBOK areas are empty.'),
        'extend': ul('Validate the export against the XML schema that The Open Group publishes.', 'Generate the elements and relationships from a data catalogue or from the lineage of your own project.'),
    },
    'scenarios': [
        {'id': 'sc-framework-war', 'title': 'Two meetings about which framework is right', 'industry': 'Banking', 'kind': 'Frameworks', 'context': 'After a merger, one side used Zachman and the other TOGAF.', 'architecture': 'Two architecture teams.', 'volume': 'Illustrative.', 'problem': 'Each side wanted the other to change.', 'symptoms': ul('Discussions about words.', 'Two repositories.'), 'impact': 'The integration plan was two months late.',
         'investigation': ol('Asked both sides to show how they reached their last decision.', 'Found nearly the same steps.'), 'root_cause': 'A method and a classification were treated as rivals.', 'mitigation': 'Agreed on a shared list of systems first.', 'solution': 'The ADM for the course of work, the Zachman questions as a review list, and one repository.', 'steps': ol('Ask what each framework is used for.', 'Assign one job to each.', 'Translate the main terms.', 'Try it on one decision.'),
         'code': snippet('One page that ended the discussion', '''Question                         We use
How do we proceed?               ADM, tailored to six outputs
How do we draw?                  ArchiMate for architects, simple boxes for others
What have we not described?      Zachman questions, at each review
Who owns which data topic?       DMBOK areas, one owner each''', 'text'),
         'alternatives': ul('Use neither by name, and agree only on outputs.'), 'tradeoffs': 'Nobody gets their favourite as the only one.', 'validation': 'A new colleague understands the page without help.', 'monitoring': 'Meetings about methods. The number should be zero.', 'interview': '"One was a verb and the other a table. They had never been rivals."'},
        {'id': 'sc-pretty', 'title': 'Forty correct-looking diagrams', 'industry': 'Energy', 'kind': 'Modelling', 'context': 'A consultancy delivered 40 diagrams with ArchiMate symbols, made in a drawing tool.', 'architecture': 'Trading and metering platforms.', 'volume': 'Illustrative.', 'problem': 'During an outage, nobody could answer what depended on a server.', 'symptoms': ul('The same server had three names.', 'Arrows pointed both ways.'),
         'impact': 'Four hours to find the affected users.', 'investigation': ol('Tried to trace the server through the pictures.', 'Found 23 relationships that contradicted each other.'), 'root_cause': 'Pictures had been delivered, and not a model.', 'mitigation': 'A list of critical dependencies in a spreadsheet.', 'solution': 'One model with checked relationships, filled from the asset register and lineage. Diagrams are views of it.',
         'steps': ol('Import elements with stable ids.', 'Allow few relationships.', 'Check automatically.', 'Draw from the model.'), 'code': tested('Checks and impact on a model', 'archimate_model/model.py'), 'alternatives': ul('A dependency table without a notation.'), 'tradeoffs': 'Less freedom when drawing.', 'validation': 'Choose an old outage and compare the traced effect with the real one.', 'monitoring': 'Elements linked to nothing, and refused relationships.',
         'interview': '"We had bought pictures. We needed something we could ask."'},
        {'id': 'sc-fill-grid', 'title': 'A year of filling the grid', 'industry': 'Public sector', 'kind': 'Zachman', 'context': 'A team had been told to complete the Zachman Framework.', 'architecture': 'Registers for a ministry.', 'volume': 'Illustrative: 36 cells.', 'problem': 'After a year, 31 cells were full and no project had used them.', 'symptoms': ul('Cells filled with existing documents to turn them green.'), 'impact': 'The team was dissolved.',
         'investigation': ol('Asked which decision needed which cell. Seven cells were enough for the next two years.'), 'root_cause': 'A classification was treated as a to-do list.', 'mitigation': 'Stopped the remaining cells.', 'solution': 'For each decision, the team names the cells that it needs and checks only those.', 'steps': ol('Name the decision.', 'Name its cells.', 'Check whether they are filled and current.', 'Fill what is missing.'),
         'code': tested('Only the cells that matter', 'archimate_model/coverage.py'), 'alternatives': ul('Use the six questions only, without rows.'), 'tradeoffs': 'The grid will never look finished.', 'validation': 'Every filled cell has a decision that used it.', 'monitoring': 'Cells that were used in the last year.', 'interview': '"The grid is for finding holes, not for filling them all."'},
    ],
    'questions': [
        Q(1, 'E', 'four', 'Conceptual', 'In a few words each, what are TOGAF, ArchiMate, Zachman and DMBOK?', 'Method, language, grid, subject.', 'A method for architecture work, a language for drawing it, a classification of descriptions, and a body of knowledge on data management.', 'They answer different questions.', 'None needed.', 'Calling all four "methods".', 'Method, language, grid, subject map.'),
        Q(2, 'E', 'zachman', 'Multiple choice', 'What does the Zachman Framework NOT give you?', 'It is a classification.', 'An order of work.', 'It sorts descriptions and prescribes no process.', 'Use a method such as the ADM beside it.', 'Expecting steps from it.', 'A grid is not a process.', '#concepts',
          options=['Six questions', 'Several perspectives', 'A way to find missing descriptions', 'An order of work'], answer=3),
        Q(3, 'E', 'relationships', 'Conceptual', 'In ArchiMate, what do Serving and Access mean?', 'Function or data.', 'Serving: one element offers its function to another. Access: something reads or writes data.', 'The first is about behaviour and the second about data.', 'Access can state the kind: read, write or both.', 'Using one kind of arrow for everything.', 'Serving offers function, access touches data.'),
        Q(4, 'E', 'dmbok', 'Conceptual', 'Name five DMBOK knowledge areas.', 'Eleven in all.', 'For example: data governance, data quality, metadata, data security, and reference and master data.', 'They help you to assign responsibilities.', 'None needed.', 'Listing tools.', 'Areas of work, not tools.', '#concepts'),
        Q(5, 'I', 'table', 'Debugging', 'A model contains "customer table serves the process Open account". What is wrong, and how do you correct it?', 'What does a table do?', 'A table is passive. A component reads the table (access) and serves the process. Or the process accesses a business object that the table realises.', 'The correction shows which component is missing.',
          'Link the process to the business object.', 'Changing the arrow only.', 'Passive things do not act.', '#lab'),
        Q(6, 'I', 'trace', 'Scenario', 'The pipeline that writes the account table fails. Why is the credit process affected, though nothing joins the two?', 'Through the data.', 'Credit scoring reads the table, and scoring serves the process. The failure travels from writer to data to reader.', 'Dependencies through data are easy to miss.', 'Show data freshness in the '
          'alert.', 'Following only serving relationships.', 'Trace through the data as well.', '#diagrams'),
        Q(7, 'I', 'coding', 'Coding', 'writes and reads are lists of (component, data). Return all components that are affected, directly or not, when a component fails.', 'Writer, data, reader, and again.', 'def affected(start, writes, reads):\n    hit, todo = set(), [start]\n    while todo:\n        comp = todo.pop()\n        for data in {d for c, d in writes if c == comp}:\n            for reader in {c for c, d in reads if d == data}:\n                if reader not in hit and reader != start:\n                    hit.add(reader)\n                    todo.append(reader)\n    return hit',
          'The set of visited components makes it stop, also with loops.', 'A recursive query.', 'Including readers of data that the component only reads.', 'Writer to data to reader.', '#lab', output="affected('a', [('a', 't'), ('b', 'u')], [('b', 't'), ('c', 'u')]) returns {'b', 'c'}."),
        Q(8, 'I', 'cells', 'Scenario', 'You have to choose the region for a platform. Which Zachman cells do you need?', 'Where and who.', 'At least: where (countries and regions, for the business and the architect), what (data entities with personal data), who (roles and owners who need access), and why (goals and legal limits).', 'The decision selects the cells.', 'Add '
          'when, if response times matter.', 'Filling the row of the architect completely.', 'The decision chooses the cells.', '#concepts'),
        Q(9, 'A', 'sql', 'SQL', 'element(id, type, name) and relation(type, source, target) hold a model. Find relationships that point to an element that does not exist.', 'Left joins.', 'SELECT r.type, r.source, r.target\nFROM relation r\nLEFT JOIN element s ON s.id = r.source\nLEFT JOIN element t ON t.id = r.target\nWHERE s.id IS NULL OR t.id IS NULL\nORDER BY r.source, r.target;',
          'Such relationships remain after somebody has deleted an element.', 'Foreign keys, which prevent them.', 'Inner joins, which hide exactly these rows.', 'Check the model like any other data.', '#lab', output='No rows for the lab model. With an added relation from zz to p1, one row.'),
        Q(10, 'A', 'subset', 'Architecture design', 'Why might a team allow fewer relationships than ArchiMate does?', 'Same thing, one way.', 'The specification allows several ways to express one fact. A small subset makes models uniform, easier to query and quicker to learn. Document it, and extend it when a real case needs more.', 'Queries rely on '
          'uniform models.', 'Use the full language in a few expert models.', 'Believing that more symbols mean more precision.', 'One fact, one way to write it.', '#concepts'),
        Q(11, 'A', 'exchange', 'Scenario', 'You send a generated exchange file to a partner, and their tool rejects it. How do you proceed?', 'Schema first.', 'Validate the file against the published XML schema, and check the version, the identifiers (unique and valid for XML), the types of elements and the order of the sections. Then test with a file of two elements.', 'A '
          'small valid file narrows down the problem.', 'Open the file in a second tool.', 'Editing the file by hand until it works.', 'Validate, reduce, compare.', '#lab'),
        Q(12, 'A', 'owner', 'Configuration', 'How would you use the DMBOK areas when you set up responsibilities for a programme?', 'One owner each.', 'List the areas, write down for each what the programme has and who owns it, mark what is not needed and why, and act on those that matter but are empty. In the lab, quality and documents have nothing to show.', 'An '
          'empty area is a question and not automatically a gap.', 'Combine small areas under one owner.', 'Founding eleven teams.', 'Every area has an owner or a reason.', '#lab'),
        Q(13, 'X', 'combine', 'Architecture design', 'Design the way of working for a 40-person data organisation, using the four frameworks with as little effort as possible.', 'One job each.', 'ADM reduced to vision, design, plan and review. ArchiMate subset of about six element types in one model filled from registers. Six Zachman questions as a checklist at each review. DMBOK areas as the list '
          'of responsibilities, checked once a year. Everything else is optional.', 'Each framework is used for what it does best.', 'Start with the responsibilities and the model.', 'Introducing four frameworks at once by training.', 'One job each, as small as possible.', '#concepts'),
        Q(14, 'X', 'readers', 'Open-ended', 'A director says that ArchiMate diagrams are unreadable. How do you react?', 'Who is the notation for?', 'Agree, for that reader. Keep the precise model for the architects and generate a plain view with few boxes, words from the business and a key. If even the architects struggle, the model is too detailed.', 'Notation should serve '
          'the reader.', 'A table in place of a diagram.', 'Offering a course in ArchiMate.', 'A precise model and plain views.', '#concepts'),
        Q(15, 'X', 'new-framework', 'Technology selection', 'A consultant recommends a fifth framework. Which questions do you ask before you agree?', 'What job?', 'Is it a method, a language, a checklist or a subject? Which of our decisions would have been better with it? What would it replace? Who would maintain it? Can we try it on one case within a month?', 'A framework is worth '
          'its upkeep only if it improves decisions.', 'Borrow one idea from it.', 'Adding it beside the others.', 'What job, instead of what, proven where?', '#decision'),
    ],
    'mistakes': [
        M('Treating frameworks as rivals', 'Each has loyal fans.', 'Meetings about words.', 'One job for each.', 'None.'),
        M('Pictures instead of a model', 'Drawing tools are at hand.', 'Nobody can trace an outage.', 'A model with checks, and views from it.', 'Sketches for one meeting.'),
        M('Filling every cell', 'Empty cells look like mistakes.', 'Content without readers.', 'Only cells a decision needs.', 'None.'),
        M('Tracing only direct links', 'They are drawn.', 'Surprising victims of an outage.', 'Follow the data from writer to reader.', 'None.')],
    'decision': {'intro': 'Which framework helps with the question?', 'rows': [
        ('"What do we do next?"', 'TOGAF ADM', 'A method with phases.'),
        ('"How do we draw this precisely?"', 'ArchiMate', 'A language with defined meaning.'),
        ('"What have we forgotten to describe?"', 'Zachman', 'Questions and perspectives.'),
        ('"Who is responsible for data quality?"', 'DMBOK', 'Areas of data management.'),
        ('"How is this software built?"', 'C4', 'Simple levels for software.')]},
    'assessment': {
        'quiz': [
            Z('Purpose', 'Which of the four is a modelling language?', ['ArchiMate', 'TOGAF', 'Zachman', 'DMBOK'], 'It defines elements and relationships.'),
            Z('Relationship', 'Why did the lab refuse "account table serves Report liquidity"?', ['A table is passive and serves nothing', 'The table does not exist', 'The process is too important', 'Names were too long'], 'A component has to read it and serve the process.'),
            Z('Impact', 'Which failure does NOT reach "Report liquidity" in the lab?', ['Scoring server', 'Lakehouse cluster', 'Account pipeline', 'Liquidity pipeline'], 'It serves only credit scoring.'),
            Z('Grid', 'The columns of the Zachman Framework are:', ['Six questions', 'Six phases', 'Six layers', 'Six roles'], 'What, how, where, who, when, why.'),
            Z('Areas', 'How many knowledge areas does DAMA-DMBOK2 have?', ['Eleven', 'Six', 'Eight', 'Twenty-four'], 'With data governance in the centre.'),
            Z('Use', 'How should empty cells in the grid be treated?', ['Fill only what a decision needs', 'Fill all before starting', 'Delete them', 'Give each to a team'], 'Holes are information.')],
        'assignment': '<p>Model a system you know with at least ten elements in three layers and checked relationships. Trace two failures and compare them with what would really happen. Export the model. Then choose one decision, list the Zachman cells it needs and their state, and go through the eleven DMBOK areas with an owner '
                      'or a reason for each.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: checked model 3, two traced failures 3, export that can be read back 1, cells and areas used with judgement 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['TOGAF: how we work.', 'ArchiMate: how we draw.', 'Zachman: what we described.', 'DMBOK: what belongs to data.', 'Trace impact through the data.'],
        'terms': [('Serving', 'Offers its function to another element.'), ('Access', 'Reads or writes data.'), ('Realization', 'Makes something abstract real.'), ('Perspective', 'A row of the Zachman grid.'), ('Knowledge area', 'A part of data management in DMBOK.')],
        'configs': [('Relationship subset', 'serving, access, realization, assignment', 'Extend when a real case needs it'), ('Identifiers', 'stable, from the registers', 'So that models can be joined'), ('Exchange file', 'validated against the schema', 'Before it is sent')],
        'practices': ['Keep one model and many views.', 'Check the model like data.', 'Ask which job a new framework would do.'],
        'talking': ['They had never been rivals.', 'We had bought pictures. We needed something we could ask.', 'The grid is for finding holes.']},
    'references': [
        {'title': 'ArchiMate 3.2 Specification (The Open Group)', 'url': 'https://publications.opengroup.org/c226', 'version': '3.2', 'note': 'Elements, relationships and the full table of what is allowed. Free registration may be required.'},
        {'title': 'ArchiMate Model Exchange File Format', 'url': 'https://www.opengroup.org/open-group-archimate-model-exchange-file-format', 'version': '3.x', 'note': 'The schemas for exchanging models between tools.'},
        {'title': 'About the Zachman Framework', 'url': 'https://zachman-feac.com/zachman/about-the-zachman-framework', 'version': 'online', 'note': 'The grid explained by its owner.'},
        {'title': 'DAMA Data Management Body of Knowledge', 'url': 'https://dama.org/learning-resources/dama-data-management-body-of-knowledge-dmbok/', 'version': 'DMBOK2', 'note': 'Overview of the knowledge areas.'},
        {'title': 'Archi', 'url': 'https://www.archimatetool.com/', 'version': 'current', 'note': 'A free, open source modelling tool for ArchiMate.'}],
}
