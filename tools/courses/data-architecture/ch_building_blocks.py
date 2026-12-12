"""Chapter: content framework, deliverables, artifacts and building blocks (Module 6).

Original explanations, examples and diagrams. Tested code: tools/course_code/building_blocks. Northmoor Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'content-framework-building-blocks',
    'title': 'Content Framework: Deliverables, Artifacts and Building Blocks',
    'description': 'Write an architecture building block as a testable contract, run three solutions against it, and keep only the '
                   'documents that serve somebody.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'TOGAF Standard, 10th Edition. Lab: Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 45,
    'prerequisites': ['The TOGAF ADM chapter (this module). Slowly changing dimensions and temporal data (Module 1) help with the lab.'],
    'objectives': [
        'Tell deliverables, artifacts and building blocks apart.',
        'Choose between a catalogue, a matrix and a diagram.',
        'Specify an architecture building block without naming a product.',
        'Test solution building blocks against one contract.',
        'Find architecture content that nobody needs.',
    ],
    'why': '<p>Architects are often asked for "the documents". The content framework gives a better question: which <em>things</em> are we designing, how do we describe them, and what does somebody have to sign?</p>'
           '<p>The most useful idea in it is the building block. Northmoor needs a place to keep account history. Written as a contract, that need can be tested. In the lab three designs claim to meet it. The simplest one, a table that is overwritten, fails in a way that surprises most people: '
           'not only is the past lost, the <em>current</em> value is wrong as well.</p>',
    'roles': ['Data Architect', 'Solution Architect', 'Enterprise Architect', 'Data Engineer'],
    'outcomes': ['An architecture building block with executable requirements.', 'A fair comparison of solutions.', 'A short list of documents with readers.'],
    'concepts': {
        'simple': ul(
            '<strong>Deliverable</strong>: a product that is agreed in advance, reviewed and signed by somebody, such as a Statement of Architecture Work.',
            '<strong>Artifact</strong>: a piece that describes one aspect of the architecture. A deliverable contains artifacts.',
            '<strong>Catalogue</strong>: a list. <strong>Matrix</strong>: how two lists relate. <strong>Diagram</strong>: a picture.',
            '<strong>Building block</strong>: a part that can be reused and combined with others.',
            '<strong>Architecture building block (ABB)</strong>: what the part has to do.',
            '<strong>Solution building block (SBB)</strong>: the real thing that does it, either bought or built.'),
        'intermediate': '''
<p><strong>An example.</strong> "Keep the history of each account" is an ABB. A Delta table filled by your own code is one SBB, and a feature of a bought product may be another. The account model diagram is an artifact that describes the ABB. The architecture definition is the deliverable that contains the diagram, and the Architecture Board approves it.</p>
<p><strong>Choose the form by the question.</strong> "What do we have?" needs a catalogue. "Who uses what?" needs a matrix. "How does it hang together?" needs a diagram. A diagram with 80 boxes is a catalogue in the wrong form.</p>
<p><strong>A good ABB says</strong> what it does, how others use it (its interface), the qualities it must have, what it depends on, and how you can tell that a solution conforms. It does not say "Oracle" or "Delta".</p>
<p><strong>The metamodel is the list of allowed kinds of things,</strong> such as actor, data entity, application component and technology component, and of the links between them. You need only a few of them. The landscape in the first chapter of this module used four.</p>''',
        'advanced': '''
<p><strong>Make the contract run.</strong> In the lab the history store has four requirements: the right current value, the right value at any time even when events arrive late, no effect from duplicates, and erasing one key. Each is a small function that works with any store that has the same five methods.</p>
<p><strong>Two very different designs conform.</strong> The event log keeps each event once and works out the state when reading. The interval table keeps a start and an end for each value, and splits an interval when a late event falls into it. Both hold four rows for five events, and they answer alike for all 120 orders of arrival.</p>
<p><strong>The third fails twice.</strong> The table that is overwritten has no past, as expected. But a late "blocked" also replaces "closed", since the last event to <em>arrive</em> wins and not the last event to <em>happen</em>. Teams that say "we do not need history" often have this error.</p>
<p><strong>Conforming is not the same as best.</strong> The contract removes what does not work. Between the two that remain, you compare read patterns, cost, skills and operations, as in the build or buy chapter of Module 5.</p>''',
        'architect': '''
<p><strong>Keep ABBs few and stable.</strong> Good candidates occur in several solutions, carry risk when done differently each time, and can be specified without a product. Northmoor has five: history store, change capture, account model, liquidity pipeline and lineage store. Fifty would be a list of features.</p>
<p><strong>Put strictness where others depend on it.</strong> Interface and behaviour are fixed. The inside is free. If you also specify the partitioning, you have designed an SBB and called it an ABB.</p>
<p><strong>Check your content as you check data.</strong> The lab links documents, artifacts and blocks, and finds four problems: a block that nobody described, an old network diagram that describes nothing and is in no document, and a roadmap that nobody signs. This takes ten lines and replaces a meeting.</p>
<p><strong>Generate what can be generated.</strong> Catalogues and matrices can come from registers and code. People should write what no system knows: why this block exists, what was rejected, and where the limits are.</p>''',
    },
    'diagrams': [
        {'id': 'content', 'title': 'Deliverable, artifact, building block',
         'caption': 'Deliverables are signed, artifacts describe, and building blocks are what you actually design and build.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="cf-t cf-d" class="dg">
<title id="cf-t">How the parts of the content framework relate</title>
<desc id="cf-d">The deliverable architecture definition contains two artifacts, an application and data matrix and a data lifecycle diagram. They describe the architecture building block history store. Two solution building blocks realise it: an event log and an interval table.</desc>
<rect class="dg-box" x="10" y="65" width="150" height="60" rx="4"/><rect class="dg-box" x="195" y="25" width="140" height="56" rx="4"/><rect class="dg-box" x="195" y="115" width="140" height="56" rx="4"/><rect class="dg-acc" x="375" y="65" width="120" height="60" rx="4"/><rect class="dg-box" x="530" y="25" width="100" height="56" rx="4"/><rect class="dg-box" x="530" y="115" width="100" height="56" rx="4"/>
<g class="dg-txt"><text x="22" y="90">definition</text><text x="207" y="50">matrix</text><text x="207" y="140">lifecycle</text><text x="387" y="90">history store</text><text x="542" y="50">event log</text><text x="542" y="140">intervals</text></g>
<g class="dg-mut"><text x="22" y="111">deliverable</text><text x="207" y="70">artifact</text><text x="207" y="160">artifact</text><text x="387" y="111">ABB</text><text x="542" y="70">SBB</text><text x="542" y="160">SBB</text></g>
<g class="dg-line"><line x1="160" y1="85" x2="195" y2="53"/><line x1="160" y1="105" x2="195" y2="143"/><line x1="335" y1="53" x2="375" y2="85"/><line x1="335" y1="143" x2="375" y2="105"/><line x1="495" y1="85" x2="530" y2="53"/><line x1="495" y1="105" x2="530" y2="143"/></g></svg>'''},
        {'id': 'late', 'title': 'A late event and three stores',
         'caption': 'From the lab. The event "blocked" happened at time 20 and arrived last. What is the current value?',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="lt-t lt-d" class="dg">
<title id="lt-t">Effect of a late event on three designs</title>
<desc id="lt-d">Events by time: active at 10, blocked at 20, closed at 30. Blocked arrived last. The overwrite table shows blocked as current value, which is wrong. Event log and interval table show closed.</desc>
<g class="dg-line"><line x1="20" y1="60" x2="620" y2="60"/></g><g class="dg-box"><rect x="60" y="30" width="110" height="36" rx="4"/><rect x="440" y="30" width="110" height="36" rx="4"/></g><rect class="dg-warn" x="250" y="30" width="110" height="36" rx="4"/>
<g class="dg-txt"><text x="72" y="53">active</text><text x="262" y="53">blocked</text><text x="452" y="53">closed</text></g><g class="dg-mut"><text x="60" y="20">time 10</text><text x="250" y="20">time 20, arrived last</text><text x="440" y="20">time 30</text></g>
<rect class="dg-warn" x="20" y="110" width="185" height="62" rx="4"/><g class="dg-acc"><rect x="228" y="110" width="185" height="62" rx="4"/><rect x="436" y="110" width="185" height="62" rx="4"/></g>
<g class="dg-txt"><text x="32" y="134">overwrite: blocked</text><text x="240" y="134">event log: closed</text><text x="448" y="134">intervals: closed</text></g><g class="dg-mut"><text x="32" y="158">last to arrive wins</text><text x="240" y="158">sorted when read</text><text x="448" y="158">split when written</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Test three solutions against one building block contract, then check the architecture content itself.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read only</strong> <code>contract.py</code>. Write down what the block must do, in four sentences without technology.',
            '<strong>Predict</strong> which solutions pass which checks. Then run <code>python blocks_lab.py</code>.',
            '<strong>Explain</strong> why the overwrite table has a wrong current value. Repair it with one condition in <code>put</code>. Which requirement still fails?',
            '<strong>Write a fourth solution</strong>, for example one dictionary per key, and run it through <code>assess</code>.',
            '<strong>Add a requirement</strong>: two events with the same time must give a defined result. Do both conforming designs still agree?',
            '<strong>Repair the four findings</strong> in <code>content.py</code>. For each, decide whether to add, link, sign or delete.',
        ],
        'code': [
            tested('contract.py: the architecture building block', 'building_blocks/contract.py'),
            tested('solutions.py: three solution building blocks', 'building_blocks/solutions.py'),
            tested('content.py: deliverables, artifacts and blocks', 'building_blocks/content.py'),
            tested('blocks_lab.py', 'building_blocks/blocks_lab.py', 'building_blocks/blocks_lab'),
            tested('test_blocks.py', 'building_blocks/test_blocks.py'),
        ],
        'verify': ul('The overwrite table fails two requirements.', 'Event log and interval table conform, with 4 rows each.', 'The two agree for all 120 arrival orders.', 'The content check reports four findings.'),
        'extend': ul('Add an optional quality requirement, such as at most one row read for a current value, and report it separately.', 'Generate an application and data matrix from the code of one of your projects.'),
    },
    'scenarios': [
        {'id': 'sc-product-abb', 'title': 'A building block named after a product', 'industry': 'Telecoms', 'kind': 'Specification', 'context': 'The architecture listed "Oracle GoldenGate" as a building block.', 'architecture': 'Change capture from 30 databases.', 'volume': 'Illustrative.', 'problem': 'When the licence price rose, nobody could say what a replacement had to do.', 'symptoms': ul('Vendors were asked to "match the product".'),
         'impact': 'Seven months of evaluation.', 'investigation': ol('Asked each consumer what they relied on.', 'Found three behaviours: order per key, deletes, and restart without loss.'), 'root_cause': 'The need and the solution had been mixed up.', 'mitigation': 'Extended the contract for one year.', 'solution': 'An ABB "change capture" with eight testable requirements. Two candidates were tested against it in three weeks.',
         'steps': ol('Collect what consumers rely on.', 'Write it as tests.', 'Run the current product through them first.', 'Test the candidates.'), 'code': tested('Requirements as functions', 'building_blocks/contract.py'), 'alternatives': ul('Use a published interface standard as the contract, where one exists.'), 'tradeoffs': 'Writing tests takes effort before any benefit shows.',
         'validation': 'The current product passes its own contract, or you have learned something.', 'monitoring': 'The same tests, run at each upgrade.', 'interview': '"We could replace it once we knew what it was for."'},
        {'id': 'sc-late-status', 'title': 'Closed accounts that opened again', 'industry': 'Banking', 'kind': 'Data correctness', 'context': 'A customer service screen showed closed accounts as blocked.', 'architecture': 'Events from three systems, merged into one current table.', 'volume': 'Illustrative.', 'problem': 'About one account in 2,000 had the wrong status.', 'symptoms': ul('Always after a late file.', 'Disappeared after a full reload.'),
         'impact': 'Wrong letters to former customers.', 'investigation': ol('Compared event time with arrival time.', 'Reproduced it with three events.'), 'root_cause': 'The merge replaced the row without comparing event times.', 'mitigation': 'Reload of the affected accounts.', 'solution': 'The merge updates only when the incoming event is newer, and a test with shuffled events belongs to the building block.',
         'steps': ol('Reproduce with few events.', 'Add the condition.', 'Test all arrival orders.', 'Reload once.'), 'code': snippet('Let time of event decide, not time of arrival', '''INSERT INTO account_status (key, valid_from, value) VALUES (?, ?, ?)
ON CONFLICT (key) DO UPDATE SET valid_from = excluded.valid_from, value = excluded.value
WHERE excluded.valid_from > account_status.valid_from;'''),
         'alternatives': ul('Keep all events and derive the current row.'), 'tradeoffs': 'Event times must be reliable. Equal times need a tie-break rule.', 'validation': 'All orders of the same events give the same table.', 'monitoring': 'Events that arrive older than the stored one.', 'interview': '"The last to arrive had won. It should have been the last to happen."'},
        {'id': 'sc-shelf', 'title': 'Two hundred pages that nobody opened', 'industry': 'Public sector', 'kind': 'Documentation', 'context': 'A supplier had delivered every artifact in the standard.', 'architecture': 'Case management platform.', 'volume': 'Illustrative: 46 artifacts.', 'problem': 'Engineers still asked how late data was handled.', 'symptoms': ul('Views per month: below ten.', 'Diagrams that contradicted each other.'),
         'impact': 'A cost with no benefit, and false safety.', 'investigation': ol('Asked for the reader and the decision of each artifact.', 'Found both for nine of them.'), 'root_cause': 'The list of possible content had been treated as a list of duties.', 'mitigation': 'Marked 37 as archived.', 'solution': 'Nine artifacts with an owner and a reader, five of them generated, checked by a small script.',
         'steps': ol('Reader and decision for each.', 'Archive the rest.', 'Generate lists.', 'Check links automatically.'), 'code': tested('Finding content without a purpose', 'building_blocks/content.py'), 'alternatives': ul('A contract clause that names the few artifacts you want.'), 'tradeoffs': 'A missing artifact may have to be written later.', 'validation': 'A new engineer finds five answers within ten minutes.',
         'monitoring': 'Artifacts without a reader, reviewed every half year.', 'interview': '"The framework is a menu. They had ordered all of it."'},
    ],
    'questions': [
        Q(1, 'E', 'terms', 'Conceptual', 'What is the difference between a deliverable and an artifact?', 'Signed or descriptive.', 'A deliverable is agreed, reviewed and signed off. An artifact describes one aspect, and is usually part of a deliverable.', 'One is a contract item, the other is content.', 'An artifact may appear in several deliverables.', 'Using the words interchangeably.', 'Deliverables are signed, artifacts describe.'),
        Q(2, 'E', 'abb', 'Multiple choice', 'Which of these is an architecture building block?', 'No product.', '"Change capture that keeps the order per key".', 'It says what is needed and not how.', 'None needed.', 'Picking a product name.', 'An ABB names a need.', '#concepts',
          options=['Debezium 3', '"Change capture that keeps the order per key"', 'The server db-prod-04', 'A signed statement of work'], answer=1),
        Q(3, 'E', 'forms', 'Conceptual', 'When do you use a catalogue, a matrix or a diagram?', 'List, relation, shape.', 'A catalogue to show what exists, a matrix to show how two things relate, a diagram to show structure or flow.', 'The form follows the question.', 'Generate all three from one source.', 'Drawing everything.', 'List, relate, picture.'),
        Q(4, 'E', 'sbb', 'Conceptual', 'Can one ABB have several SBBs?', 'Choice.', 'Yes. Different products or designs can meet the same need, in different places or at different times.', 'It makes comparison and replacement possible.', 'One SBB can also cover several ABBs.', 'Assuming that there is always exactly one.', 'One need, several possible solutions.', '#diagrams'),
        Q(5, 'I', 'late', 'Debugging', 'A current-state table shows "blocked" although the account was closed later. Reloading corrects it. What is wrong?', 'Arrival or event time?', 'The load lets the last arriving event win. A late "blocked" replaced "closed". Compare event times before updating.', 'Arrival order is not the order of events.', 'Derive the '
          'current state from stored events.', 'Scheduling the reload daily.', 'The latest event wins, not the latest arrival.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Repair this rule: store[key] = (at, value). A late event must not replace a newer one.', 'Compare first.', 'def put(store, key, at, value):\n    if key not in store or at > store[key][0]:\n        store[key] = (at, value)', 'Only a newer event changes the state. A repeated event changes nothing.', 'Use a sequence number from '
          'the source, when there is one.', 'Using >=, which makes the result depend on arrival order when times are equal.', 'Update only when newer.', '#lab', output="After put(s, 'A', 30, 'closed') and put(s, 'A', 20, 'blocked'), s is {'A': (30, 'closed')}."),
        Q(7, 'I', 'spec', 'Scenario', 'A draft ABB says: "History store, partitioned by month, on Delta, with Z-ordering by account." What would you change?', 'Inside or outside?', 'Remove layout and product. State the interface, behaviour with late and repeated events, erasure, retention and response needs. Partitioning belongs to the SBB.', 'A specification of the inside '
          'excludes good solutions.', 'Keep the product in a standards list, separate from the need.', 'Keeping it because "we will use Delta anyway".', 'Fix the behaviour, free the inside.', '#concepts'),
        Q(8, 'I', 'isolation', 'Conceptual', 'Why does the lab give each check a fresh store?', 'Side effects.', 'One check erases a key and another adds an event. With a shared store, the result would depend on the order of the checks.', 'Independent checks can be trusted one by one.', 'Reset the data between checks.', 'Checks that '
          'pass only in a certain order.', 'Each test starts from the same state.', '#lab'),
        Q(9, 'A', 'sql', 'SQL', 'event(event_id, key, valid_from, value) holds each event once. Return intervals with valid_from, valid_to and value for each key.', 'LEAD.',
          'SELECT key, valid_from,\n       lead(valid_from) OVER (PARTITION BY key ORDER BY valid_from) AS valid_to,\n       value\nFROM event\nORDER BY key, valid_from;', 'The next start is the end of the current interval. The last one stays open.', 'Maintain the intervals when writing.', 'Ordering by arrival.', 'The event log and the interval table are two '
          'forms of the same facts.', '#lab', output='For the lab data: ACC-1 10 to 20 active, 20 to 30 blocked, 30 to NULL closed; ACC-2 5 to NULL active.'),
        Q(10, 'A', 'choose', 'Technology selection', 'Event log and interval table both conform. How do you choose?', 'Reads or writes?', 'By use. Many as-of reads by analysts favour intervals, since the query is simple. Many writes, late events and audits favour the log. Offering a view of intervals over the log gives both, at the cost of work when reading.', 'Conformity is the entry '
          'ticket, and use decides.', 'Keep the log and refresh an interval table from it.', 'Choosing by taste.', 'Compare on use, after conformity.', '#concepts'),
        Q(11, 'A', 'how-many', 'Scenario', 'A colleague has identified 64 ABBs for a data platform. What do you suggest?', 'What is worth a contract?', 'Keep those that are used in several solutions, carry risk when done differently and can be specified without a product. Move features into the description of a larger block, and the rest to the solution design.', 'Each contract needs '
          'upkeep.', 'Start with three and add when a second use appears.', 'Treating the number as a sign of quality.', 'Few, reused and testable.', '#concepts'),
        Q(12, 'A', 'metamodel', 'Architecture design', 'Which kinds of things and links would you allow in a minimal metamodel for a data platform?', 'Enough for the questions asked.', 'For example: business activity, data entity, owner, pipeline, store and platform, with links uses, produces, reads, owns and runs on. Add a kind only when a question needs it.', 'A '
          'small metamodel can be kept correct.', 'Take names from the TOGAF metamodel, so that others recognise them.', 'Adopting the full metamodel on the first day.', 'Let the questions define the metamodel.', '#concepts'),
        Q(13, 'X', 'bought', 'Architecture design', 'A bought product meets three of four mandatory requirements: it cannot erase one key. What are the options?', 'Close, change, accept.', 'Complete it, for example by encrypting each key\'s data and destroying the encryption key. Restrict its use to data that never needs erasure. Change the requirement with legal advice. Or reject the '
          'product. Record the choice and its owner.', 'A mandatory requirement is either met, compensated or changed openly.', 'Ask the vendor for a date, and test it then.', 'Marking it as "partly compliant" and moving on.', 'Meet, compensate, restrict or reject.', '#decision'),
        Q(14, 'X', 'reuse', 'Open-ended', 'Teams ignore the shared building blocks and write their own. What do you look at first?', 'Why is their own easier?', 'Ask for reasons: hard to find, hard to use, a missing feature, slow support. Measure the time from need to first use. Improve the block or its entry, and retire it if a team\'s own version is better.', 'Reuse is a '
          'product question before it is a rule.', 'Adopt the best team version as the shared one.', 'Making it mandatory.', 'Make reuse the easiest way.', '#concepts'),
        Q(15, 'X', 'evolve', 'Architecture design', 'The history store needs a new requirement, and 20 pipelines use it. How do you change the contract?', 'Compatibility.', 'Add it as optional first, with a test, and report who meets it. Help teams to move, then make it mandatory from a date in a new version. For a breaking change, run both versions for a limited time.', 'Contracts with '
          'users need versions.', 'A new block beside the old one, when behaviour really differs.', 'Changing the test and letting 20 builds fail.', 'Optional, visible, then mandatory.', '#concepts'),
    ],
    'mistakes': [
        M('Product names as building blocks', 'The product is already there.', 'Nobody can describe a replacement.', 'Need first, product as SBB.', 'Lists of what is installed.'),
        M('Producing the whole catalogue of content', 'It looks complete.', 'Documents without readers.', 'A reader and a decision for each.', 'Contracts that demand it.'),
        M('Specifying the inside', 'Experience wants to help.', 'Good solutions are excluded.', 'Fix interface and behaviour.', 'Where the regulator prescribes a method.'),
        M('Requirements that cannot be tested', 'They are easy to agree on.', '"Robust", "flexible", "modern".', 'One function per requirement.', 'Early notes that are marked as such.')],
    'decision': {'intro': 'Which kind of content do you need?', 'rows': [
        ('Somebody must approve something', 'Deliverable', 'Has a signer and a date.'),
        ('"What do we have?"', 'Catalogue, generated', 'Lists age quickly by hand.'),
        ('"Who uses what?"', 'Matrix', 'Shows gaps and conflicts.'),
        ('A need shared by several solutions', 'ABB with tests', 'Compared and replaced fairly.'),
        ('A choice of product or design', 'SBB with a decision record', 'Shows why it was chosen.')]},
    'assessment': {
        'quiz': [
            Z('Artifacts', 'A table that relates applications to data entities is:', ['A matrix', 'A catalogue', 'A deliverable', 'A building block'], 'It relates two lists.'),
            Z('Contract', 'How many mandatory requirements did the overwrite table fail?', ['Two', 'None', 'One', 'Four'], 'Current value, and value at any time.'),
            Z('Late events', 'Why was its current value wrong?', ['The last event to arrive won', 'It kept too many rows', 'It ignored duplicates', 'It erased the key'], 'Arrival order is not event order.'),
            Z('Conformity', 'The event log and the interval table:', ['Both conform, with different insides', 'Use the same design', 'Both fail with late events', 'Differ in their answers'], 'They agreed for all 120 orders.'),
            Z('ABB', 'What does NOT belong in an ABB?', ['The partitioning of the table', 'The behaviour with duplicates', 'The interface', 'How to test a solution'], 'That is inside the solution.'),
            Z('Content', 'A document without a reader or decision should be:', ['Archived or removed', 'Made longer', 'Printed', 'Signed by the board'], 'It costs upkeep and helps nobody.')],
        'assignment': '<p>Choose one building block that your projects need more than once, such as a deduplicator, a file landing or a currency converter. Write its contract with at least four executable requirements, one of them about late or repeated input. Test two different solutions against it and compare them. '
                      'Then list the artifacts you would keep for it, each with a reader.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: contract free of products 3, executable requirements 3, two tested solutions with a comparison 3, artifacts with readers 1. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Deliverables are signed.', 'Artifacts describe building blocks.', 'ABB: what. SBB: with what.', 'Requirements should run.', 'The framework is a menu.'],
        'terms': [('Deliverable', 'Agreed and signed product.'), ('Artifact', 'Catalogue, matrix or diagram.'), ('ABB', 'Architecture building block: the need.'), ('SBB', 'Solution building block: the realisation.'), ('Metamodel', 'Allowed kinds of things and links.')],
        'configs': [('ABB contents', 'function, interface, behaviour, qualities, tests', 'No product names'), ('Conflict rule', 'newer event time wins', 'With a tie-break'), ('Artifact entry', 'owner, reader, source', 'Generated where possible')],
        'practices': ['Run today\'s product through its own contract.', 'Test with shuffled events.', 'Review content without readers twice a year.'],
        'talking': ['We could replace it once we knew what it was for.', 'The last to arrive had won.', 'The framework is a menu. They had ordered all of it.']},
    'references': [
        {'title': 'The TOGAF Standard, 10th Edition (The Open Group)', 'url': 'https://publications.opengroup.org/c220', 'version': '10th Edition', 'note': 'Architecture content: metamodel, artifacts and building blocks. Free registration may be required.'},
        {'title': 'TOGAF Series Guide: Microservices Architecture', 'url': 'https://publications.opengroup.org/g21i', 'version': 'G21I', 'note': 'An example of architecture content for one style of solution.'},
        {'title': 'SQLite documentation: UPSERT', 'url': 'https://www.sqlite.org/lang_upsert.html', 'version': 'current', 'note': 'The conditional update in the second scenario.'}],
}
