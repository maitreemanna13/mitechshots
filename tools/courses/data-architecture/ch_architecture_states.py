"""Chapter: conceptual, logical and physical architecture; current and target state (Module 5).

Original explanations, examples and diagrams. Tested code: tools/course_code/architecture_states. Larkfield Parcels is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'architecture-levels-states',
    'title': 'Conceptual, Logical and Physical; Current and Target State',
    'description': 'Keep three levels of architecture traceable, read the current state from the running system, and check every '
                   'step towards the target.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 50,
    'prerequisites': ['Conceptual, logical and physical data models (Module 1), and the earlier chapters of this module.'],
    'objectives': [
        'Say what belongs at each level, and what does not.',
        'Trace business concepts to deployed tables, and find where the trace breaks.',
        'Establish the current state from metadata and run logs.',
        'Plan transition states that each leave a working platform.',
        'Use a parallel run to decide when the old side can be switched off.',
    ],
    'why': '<p>Architecture diagrams age in silence. The drawing says scans store UTC; the table stores local time. The drawing has '
           'no claims table; an invoice job reads one called <code>tmp_claims_export</code> every day. Plan a migration from the '
           'drawing and you discover this during the cut-over.</p>'
           '<p>The lab treats architecture as data. You trace three levels, compare the documented design with the deployed '
           'database, and check two migration plans. One of them breaks invoicing in its first step, and you find out in a second '
           'rather than on a Friday night.</p>',
    'roles': ['Data Architect', 'Lead Data Engineer', 'Migration Lead'],
    'outcomes': ['A three-level model whose links can be checked.', 'A drift report from a live database.',
                 'A transition plan proven safe at each step.'],
    'concepts': {
        'simple': ul(
            '<strong>Conceptual</strong>: the things the business talks about and how they relate. No technology.',
            '<strong>Logical</strong>: entities, keys, attributes, components and rules. No product names.',
            '<strong>Physical</strong>: the tables, jobs, services and settings that really run.',
            '<strong>Current state</strong> (baseline): what exists today. <strong>Target state</strong>: what you want to exist.',
            '<strong>Transition state</strong>: a planned stop between them. It must work by itself.'),
        'intermediate': '''
<p><strong>Each level answers one audience.</strong> The conceptual level lets a claims manager say "you forgot returns". The logical
level lets engineers agree keys before they choose a product. The physical level lets someone find the table at 3 a.m. Mixing them
loses all three readers.</p>
<p><strong>Traceability connects the levels.</strong> Every concept should lead to an entity, and every entity to something
deployed. In the lab, the concept Claim has no entity. The design is unfinished there, and the gap explains an odd table
found later.</p>
<p><strong>The current state comes from the system.</strong> The lab compares the documented tables with the database's own
metadata. It finds one documented table that was never deployed, one column that was replaced, two columns nobody modelled,
and a temporary table that a production job reads.</p>''',
        'advanced': '''
<p><strong>Every transition state must run.</strong> Plan A in the lab replaces scans first, then claims and invoices. Its end state
is right. After step 1, though, the old invoice job reads a table that no longer exists. Plan B adds the new side, runs both,
then retires the old one. It costs more for a while, and it can stop safely after any step.</p>
<p><strong>Check plans mechanically.</strong> The rule is simple: after each step, every component's inputs must exist, and someone
must produce the output the business depends on. It is a graph check of a few lines, and it finds a mistake that people miss
on a Gantt chart.</p>
<p><strong>Switch off on evidence.</strong> During a parallel run the lab compares rows and amounts for each day. The first day
differs by one row and 225 pence. The gate opens only after three matching days in a row, counted from the most recent.
Any new mismatch starts the count again.</p>''',
        'architect': '''
<p><strong>Describe only as much current state as the decision needs.</strong> Full documentation of a legacy estate is out of date
before it is finished. Extract what you can automatically, then examine by hand the parts you are about to change.</p>
<p><strong>A target state is a direction with a date.</strong> Detail the next transition well, and the final target lightly. Three
years from now the target will have moved. The first transition still has to earn its cost if the programme stops there.</p>
<p><strong>Drift is feedback.</strong> A deployed table that is not in the model may be a mistake, or the model may lack something the
business needs. <code>tmp_claims_export</code> exists because claims had no home. Deleting it would break invoices and solve
nothing.</p>
<p><strong>Plan the retirement, and fund it.</strong> Programmes are applauded when the new side goes live. If the old side is never
switched off you pay for both, and you have added a system instead of replacing one. Give the retirement its own step, owner
and budget.</p>''',
    },
    'diagrams': [
        {'id': 'levels', 'title': 'Three levels and a broken trace',
         'caption': 'From the lab. Claim is a business concept with no entity, so its data lives in an undocumented table.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="tl-t tl-d" class="dg">
<title id="tl-t">Conceptual, logical and physical levels</title>
<desc id="tl-d">Conceptual Parcel, Scan and Claim. Parcel traces to the parcel entity and the silver_parcel table. Scan traces to the scan entity and silver_scan. Claim has no entity, and an undocumented table tmp_claims_export holds its data.</desc>
<g class="dg-txt"><text x="10" y="38">conceptual</text><text x="10" y="113">logical</text><text x="10" y="188">physical</text></g>
<g class="dg-box"><rect x="120" y="12" width="140" height="42" rx="4"/><rect x="290" y="12" width="140" height="42" rx="4"/><rect x="460" y="12" width="170" height="42" rx="4"/></g>
<g class="dg-acc"><rect x="120" y="87" width="140" height="42" rx="4"/><rect x="290" y="87" width="140" height="42" rx="4"/><rect x="120" y="162" width="140" height="42" rx="4"/><rect x="290" y="162" width="140" height="42" rx="4"/></g>
<g class="dg-warn"><rect x="460" y="87" width="170" height="42" rx="4"/><rect x="460" y="162" width="170" height="42" rx="4"/></g>
<g class="dg-txt"><text x="132" y="38">Parcel</text><text x="302" y="38">Scan</text><text x="472" y="38">Claim</text><text x="132" y="113">parcel</text><text x="302" y="113">scan</text><text x="472" y="113">(no entity)</text><text x="132" y="188">silver_parcel</text><text x="302" y="188">silver_scan</text><text x="472" y="188">tmp_claims_export</text></g>
<g class="dg-line"><line x1="190" y1="54" x2="190" y2="87"/><line x1="190" y1="129" x2="190" y2="162"/><line x1="360" y1="54" x2="360" y2="87"/><line x1="360" y1="129" x2="360" y2="162"/></g></svg>'''},
        {'id': 'transition', 'title': 'Two plans to the same target',
         'caption': 'Both plans end in the same place. Only plan B can stop after any step and still produce invoices.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="tr-t tr-d" class="dg">
<title id="tr-t">Replace as you go, or add then retire</title>
<desc id="tr-d">Plan A: step 1 replaces scans and breaks the old invoice job, step 2 completes the target. Plan B: add scans, add claims, run both invoice jobs, then retire the old side. Every step works.</desc>
<g class="dg-txt"><text x="10" y="45">plan A</text><text x="10" y="130">plan B</text></g>
<rect class="dg-warn" x="80" y="15" width="265" height="56" rx="4"/><rect class="dg-acc" x="365" y="15" width="265" height="56" rx="4"/>
<g class="dg-txt"><text x="92" y="38">1 replace scans</text><text x="377" y="38">2 replace the rest</text></g><g class="dg-mut"><text x="92" y="58">invoices lose their input</text><text x="377" y="58">works again</text></g>
<g class="dg-acc"><rect x="80" y="100" width="125" height="56" rx="4"/><rect x="221" y="100" width="125" height="56" rx="4"/><rect x="363" y="100" width="125" height="56" rx="4"/><rect x="505" y="100" width="125" height="56" rx="4"/></g>
<g class="dg-txt"><text x="90" y="123">1 add scans</text><text x="231" y="123">2 add claims</text><text x="373" y="123">3 run both</text><text x="515" y="123">4 retire old</text></g><g class="dg-mut"><text x="90" y="143">works</text><text x="231" y="143">works</text><text x="373" y="143">compare</text><text x="515" y="143">works</text></g>
<g class="dg-line"><line x1="345" y1="43" x2="365" y2="43"/><line x1="205" y1="128" x2="221" y2="128"/><line x1="346" y1="128" x2="363" y2="128"/><line x1="488" y1="128" x2="505" y2="128"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Find where documentation and reality differ, then prove that a migration plan is safe at each step.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Compare by eye</strong> the <code>LOGICAL</code> model in <code>arch.py</code> with the tables in <code>deployed()</code>. List the differences.',
            '<strong>Run</strong> <code>python states_lab.py</code> and check your list against section 2.',
            '<strong>Ask about</strong> <code>tmp_claims_export</code>: who reads it, and what would break if you dropped it?',
            '<strong>Predict</strong> which step of <code>BIG_BANG</code> breaks, then read section 3.',
            '<strong>Repair plan A</strong> by moving one component between its two steps. What did you have to keep for longer?',
            '<strong>Explain</strong> why the parallel run opens after four days, not three.',
        ],
        'code': [
            tested('arch.py: levels, drift, transition checks and parallel run', 'architecture_states/arch.py'),
            tested('states_lab.py', 'architecture_states/states_lab.py', 'architecture_states/states_lab'),
            tested('test_arch.py', 'architecture_states/test_arch.py'),
        ],
        'verify': ul('Claim is the only concept without an entity.', 'The drift report has five lines.',
                     'Plan A fails at step 1: the old invoice job reads old scans that are gone.', 'Plan B works at all four steps and ends at the target.',
                     'The gate opens after four days.'),
        'extend': ul('Read a real schema from <code>information_schema</code> instead of SQLite and run the same comparison.',
                     'Add a cost to each component and print the cost of every transition state.'),
    },
    'scenarios': [
        {'id': 'sc-stale-diagram', 'title': 'The cut-over that missed one table', 'industry': 'Logistics', 'kind': 'Current state',
         'context': 'A warehouse migration was planned from the architecture document.', 'architecture': 'Nightly jobs on a legacy database.', 'volume': 'Illustrative: 260 tables.',
         'problem': 'Penalty invoices stopped on the first night.', 'symptoms': ul('A job failed on a table that was not in any document.'),
         'impact': 'Invoices were nine days late.', 'investigation': ol('Listed tables from database metadata.', 'Matched them with run logs and with the document.'),
         'root_cause': 'A temporary export had become a production input two years earlier.', 'mitigation': 'Restored the table in the old system.',
         'solution': 'The current state is now extracted from metadata and run logs, and compared with the model every week.',
         'steps': ol('Extract tables, columns, readers and writers.', 'Report the drift.', 'Give each undocumented item an owner or an end date.'),
         'code': tested('The drift report', 'architecture_states/arch.py'),
         'alternatives': ul('A lineage tool that collects the same facts.'), 'tradeoffs': 'Logs miss yearly jobs, so ask about those as well.',
         'validation': 'Rebuild the job graph and check that each input has a writer.', 'monitoring': 'Items in the drift report older than 30 days.',
         'interview': '"The document described the design. The run log described the system."'},
        {'id': 'sc-forever-parallel', 'title': 'Two platforms for three years', 'industry': 'Banking', 'kind': 'Retirement',
         'context': 'A new platform had gone live with 80% of the reports.', 'architecture': 'Legacy warehouse and cloud lakehouse side by side.', 'volume': 'Illustrative.',
         'problem': 'The old warehouse could not be turned off.', 'symptoms': ul('Two sets of numbers.', 'Two support teams.'), 'impact': 'Cost went up instead of down.',
         'investigation': ol('Listed what still read the old side.', 'Looked for the owner and budget of the last 20%.'),
         'root_cause': 'The plan ended at "go live". Retirement had no step, owner or money.', 'mitigation': 'Stopped new work on the old side.',
         'solution': 'A retirement step for each area: move, compare, switch off, with the saving credited to the area\'s owner.',
         'steps': ol('List the remaining readers.', 'Remove reports nobody opens.', 'Move the rest in order of cost.', 'Switch off with a tested restore.'),
         'code': snippet('The last step belongs in the plan', '''state 1  new scans and claims beside the old side      value: late scans visible
state 2  both invoice jobs run, daily comparison        value: proof
state 3  old side read-only for 35 days                 value: one month-end covered
state 4  old side removed, licence ended                value: the saving''', 'text'),
         'alternatives': ul('A fixed shut-down date with exceptions approved by the board.'), 'tradeoffs': 'Some rarely used reports are lost.',
         'validation': 'No reads on the old side for a full cycle.', 'monitoring': 'Monthly cost of the old side, reported to the sponsor.',
         'interview': '"A migration is finished when the old system is off."'},
        {'id': 'sc-product-first', 'title': 'A logical model full of product names', 'industry': 'Retail', 'kind': 'Levels',
         'context': 'A design named a specific queue, warehouse and BI tool on its first page.', 'architecture': 'Greenfield.', 'volume': 'Illustrative.',
         'problem': 'Procurement chose another warehouse, and the whole design had to be rewritten.', 'symptoms': ul('Workshops discussed products, not keys or ownership.'),
         'impact': 'Two months lost.', 'investigation': ol('Marked each sentence as concept, logic or product.'),
         'root_cause': 'Physical choices were mixed into the logical level.', 'mitigation': 'Froze product decisions.',
         'solution': 'A logical design that states the required behaviour, and a separate physical mapping for each candidate.',
         'steps': ol('Replace each product name with what it must do.', 'Agree keys and flows.', 'Map candidates to the logical components.'),
         'code': snippet('One logical component, two physical mappings', '''logical:    durable event log, ordered per parcel, 7 days of replay
physical A: Kafka topic keyed by parcel_id, retention 7 days
physical B: Kinesis data stream, partition key parcel_id, retention 7 days''', 'text'),
         'alternatives': ul('Go straight to physical when the platform is already fixed.'), 'tradeoffs': 'One more document to maintain.',
         'validation': 'Can the logical design be read without knowing any product?', 'monitoring': 'Product names found in logical documents.',
         'interview': '"I wrote what it must do, then mapped products to it."'},
    ],
    'questions': [
        Q(1, 'E', 'levels', 'Conceptual', 'What belongs in a conceptual model?', 'Who reads it?', 'Business concepts and their relationships, in the business\'s own words, without keys, types '
          'or products.', 'It exists to be corrected by business people.', 'A short glossary can go with it.', 'Adding column types.', 'If a claims manager cannot correct it, it is not conceptual.'),
        Q(2, 'E', 'levels', 'Multiple choice', 'At which level does "ordered event log with 7 days of replay" belong?', 'Any product named?', 'Logical.',
          'It states behaviour without a product.', 'The physical level names the product and its settings.', 'Choosing physical because it sounds technical.', 'Behaviour is logical, products are physical.', '#scenarios',
          options=['Conceptual', 'Logical', 'Physical', 'None of them'], answer=1),
        Q(3, 'E', 'states', 'Conceptual', 'What is a transition state?', 'Between two states.', 'A planned intermediate architecture that works and gives some value by itself.',
          'Programmes stop or change, so every stop must be safe.', 'Also called a plateau in some notations.', 'Treating it as a point where things may be broken.', 'A place where you could stop.'),
        Q(4, 'E', 'drift', 'Conceptual', 'What is architecture drift?', 'Document and reality.', 'The difference between the documented architecture and what is deployed.',
          'Both sides keep changing.', 'Reduce it by generating documentation from the system.', 'Assuming the document is right.', 'Documented is not deployed.', '#lab'),
        Q(5, 'I', 'current', 'Scenario', 'You have two weeks to describe the current state of 300 jobs. How?', 'Automate, then look closely.',
          'Extract tables, columns, readers and writers from metadata and run logs; rank by use and cost; interview people only about the parts that will change.', 'Two weeks will not cover 300 interviews.',
          'A lineage tool, if one is already in place.', 'Drawing everything by hand.', 'Extract broadly, examine narrowly.', '#concepts'),
        Q(6, 'I', 'sql', 'SQL', 'Table run_log(job, reads, writes). List tables that some job reads and no job writes.', 'Anti-join on the same table.',
          'SELECT DISTINCT r.reads AS input\nFROM run_log r\nWHERE NOT EXISTS (SELECT 1 FROM run_log w WHERE w.writes = r.reads)\nORDER BY input;',
          'They are either true sources or forgotten manual inputs.', 'EXCEPT between the two columns.', 'Assuming each one is an external source.', 'Inputs without writers deserve a question.', '#lab',
          output='For the lab: booking db, claims sheet, scanner files.'),
        Q(7, 'I', 'trace', 'Debugging', 'The concept Claim has no logical entity, and invoices depend on tmp_claims_export. What is the link?', 'Why does the table exist?',
          'The need was real and the model had no place for it, so someone made one.', 'Drift often marks missing design.', 'Add the entity, then a governed table, then move the reader.', 'Dropping the table because it is undocumented.',
          'Ask what the drift is telling you.', '#diagrams'),
        Q(8, 'I', 'parallel', 'Scenario', 'Old and new totals match for three days, then differ on day four. What do you do with the switch-off?', 'Count again.',
          'Stop it, explain the difference at row level, fix it and restart the count.', 'The gate asks for consecutive recent matches.', 'Accept a difference if it is explained and the old side was wrong.', 'Averaging the differences away.',
          'Any mismatch restarts the count.', '#lab'),
        Q(9, 'A', 'plan', 'Debugging', 'A plan ends at the right target but its first step removes a table that an unchanged job still reads. How do you catch this before '
          'delivery?', 'Simulate each state.', 'Hold components and their inputs as data, apply each step, and check that every input still exists.', 'The final state is valid; a middle one is not.',
          'A dependency review by hand for small plans.', 'Checking only the start and the end.', 'Validate every intermediate state.', '#lab'),
        Q(10, 'A', 'coding', 'Coding', 'A state is a dict of component to the list of inputs it reads. Write a function that returns the components whose input is missing.', 'Membership test.',
          "def broken(state):\n    return [f'{c} reads missing {r}' for c, reads in state.items() for r in reads if r not in state]",
          'Sources appear as components with no inputs, so a missing one is found too.', 'A foreign key in a metadata table.', 'Leaving sources out of the dict, which reports false errors.', 'A state works when every input exists.', '#lab',
          output="broken({'invoices': ['scans']}) returns ['invoices reads missing scans']."),
        Q(11, 'A', 'compare', 'Scenario', 'Row counts and total amounts match between old and new. Is that enough to switch off?', 'Two errors can cancel.',
          'Not for money. Compare by key or by a hash per row for a sample or for all rows, and include a month-end.', 'Offsetting differences and rare cases escape totals.', 'Compare totals per customer and day as a middle way.', 'Relying on one grand total.',
          'Match at the grain where errors matter.', '#lab'),
        Q(12, 'A', 'target', 'Scenario', 'How detailed should a three-year target state be?', 'What will still be true?', 'Light: principles, main components and ownership. Put the detail into the next transition.',
          'Products and needs will change before year three.', 'More detail where a long contract forces an early choice.', 'A complete physical design for year three.', 'Detail the next step, sketch the last.', '#concepts'),
        Q(13, 'X', 'value', 'Architecture design', 'Funding may stop after any quarter. How do you shape the transition states?', 'Where could you stop?',
          'Make each state deliver something of value and leave no broken or doubled component behind. Put the riskiest learning first, and include retirement inside each area\'s step.', 'Stopping early must not leave two half systems.',
          'Vertical slices by business area.', 'Building all the foundations first.', 'Each state must be a reasonable place to stop.', '#scenarios'),
        Q(14, 'X', 'drift', 'Architecture design', 'Design a process that keeps drift small across 15 teams.', 'Where do changes happen?',
          'Declare tables and owners in the repository, compare with the deployed system daily, send differences to the owner, and allow a time-limited exception. Generate the diagrams from the same data.', 'Control belongs where changes are made.',
          'Block undeclared changes in production.', 'A yearly documentation project.', 'Declare, compare, notify, expire.', '#scenarios'),
        Q(15, 'X', 'bigbang', 'Technology selection', 'When is a big-bang replacement better than transition states?', 'Cost of coexistence.',
          'When the system is small, old and new cannot exchange data, a pause is acceptable, and you have rehearsed both the switch and the way back.', 'Running both has a cost, and sometimes it is the larger one.',
          'Move by business area.', 'Choosing it to save planning time.', 'Only when you can rehearse it and reverse it.', '#decision'),
    ],
    'mistakes': [
        M('Planning from the diagram', 'It is the only overview there is.', 'Unknown tables appear during cut-over.', 'Extract the current state from metadata and logs.', 'None.'),
        M('Mixing the levels', 'Products are easier to discuss than behaviour.', 'One product change rewrites everything.', 'Behaviour first, products mapped to it.', 'When the platform is fixed, keep the logical level short.'),
        M('Checking only the end state', 'The target looks right.', 'A step in the middle breaks a consumer.', 'Validate each transition.', 'None.'),
        M('Forgetting retirement', 'Go-live feels like the finish.', 'You pay for two platforms.', 'Give switch-off a step, owner and budget.', 'A system kept for legal retention, read-only.')],
    'decision': {'intro': 'Which view or plan do you need?', 'rows': [
        ('Agreeing terms with the business', 'Conceptual model', 'Readable without technical knowledge.'),
        ('Agreeing keys and flows', 'Logical model', 'Independent of products.'),
        ('Operating or migrating', 'Physical model taken from the system', 'Shows what really runs.'),
        ('Many dependent consumers', 'Add, compare, retire', 'Every step works.'),
        ('Small system, pause allowed', 'Rehearsed replacement', 'Coexistence would cost more.')]},
    'assessment': {
        'quiz': [
            Z('Levels', 'Which statement is physical?', ['silver_scan has a column at_local', 'A parcel has many scans', 'scan_id identifies a scan', 'Claims refer to parcels'],
              'It describes a deployed table.'),
            Z('Current state', 'The most reliable source for the current state is:', ['Metadata and run logs', 'The last design document', 'The project plan', 'The vendor\'s reference architecture'],
              'They describe what runs.'),
            Z('Transition', 'Why does plan A fail in the lab?', ['An unchanged job loses its input after step 1', 'It ends at the wrong target', 'It has too many steps', 'The new job is slower'],
              'The middle state is broken.'),
            Z('Parallel run', 'When does the lab\'s gate open?', ['After three matching days in a row, counted back from the latest', 'After any three matching days', 'When the averages match', 'After one month'],
              'Only recent, consecutive matches count.'),
            Z('Drift', 'An undocumented table is read by a production job. What comes first?', ['Find out which need it serves', 'Drop it', 'Rename it', 'Ignore it because it is temporary'],
              'Drift can show a gap in the design.'),
            Z('Retirement', 'A migration is complete when:', ['The old system is switched off', 'The new system is live', 'The documents are approved', 'Most users have moved'],
              'Until then you pay for both.')],
        'assignment': '<p>Choose a small database you can read. Write a logical model of three to five entities from memory or from its documents, then extract the '
                      'deployed schema and report the drift. Plan a change that replaces one table in at least three steps, and show that each step works.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: model and trace 3, drift report 3, transition plan with checks 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['One audience per level.', 'Trace concept to entity to table.', 'Current state comes from the system.', 'Every transition state must run.', 'Finished means switched off.'],
        'terms': [('Baseline', 'The current state.'), ('Transition state', 'A working stop on the way.'), ('Drift', 'Documented against deployed.'),
                  ('Parallel run', 'Old and new side by side, compared.'), ('Traceability', 'Links between the levels.')],
        'configs': [('Matching days before switch-off', '3 in a row', 'The lab\'s value; include a month-end for finance'),
                    ('Drift report', 'weekly or daily', 'Compare metadata with the model'), ('Read-only period', '35 days', 'An example that covers one month-end')],
        'practices': ['Generate the current state.', 'Simulate the plan before you build it.', 'Budget for retirement.'],
        'talking': ['The document described the design. The run log described the system.', 'Each state must be a reasonable place to stop.', 'A migration is finished when the old system is off.']},
    'references': [
        {'title': 'ISO/IEC/IEEE 42010:2022, Architecture description', 'url': 'https://www.iso.org/standard/74393.html', 'version': '2022',
         'note': 'Stakeholders, concerns, viewpoints and views.'},
        {'title': 'Strangler Fig Application (Martin Fowler)', 'url': 'https://martinfowler.com/bliki/StranglerFigApplication.html', 'version': 'online',
         'note': 'Replacing a system gradually.'},
        {'title': 'Parallel Change (martinfowler.com)', 'url': 'https://martinfowler.com/bliki/ParallelChange.html', 'version': 'online',
         'note': 'Expand, migrate, contract: the same idea for interfaces.'},
        {'title': 'The TOGAF Standard (The Open Group)', 'url': 'https://www.opengroup.org/togaf', 'version': '10th Edition',
         'note': 'Baseline, target and transition architectures. Covered in Module 6.'}],
}
