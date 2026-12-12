"""Chapter: practical architecture templates (Module 6).

Original explanations, templates, examples and diagrams. Tested code: tools/course_code/arch_templates. Northmoor Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'togaf-templates',
    'title': 'Practical Architecture Templates',
    'description': 'Six short templates for a data architecture, filled from one set of facts and checked for holes, contradictions, '
                   'vague words and impossible dates.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Names follow the TOGAF Standard, 10th Edition. The templates are our own. Lab: Python 3.10 (standard library only).',
    'lab_minutes': 40,
    'prerequisites': ['The ADM chapters of this module. Architecture documentation and decision records (Module 5).'],
    'objectives': [
        'Use six short templates at the right moment of the ADM.',
        'Decide which fields a template really needs.',
        'Keep each fact in one place and render it into several documents.',
        'Detect contradictions between documents.',
        'Recognise words that cannot be checked.',
    ],
    'why': '<p>Northmoor had a template for everything. The vision had 31 fields. People filled the first nine, wrote "to be defined" in ten, and copied the rest from an older project. The target in the vision was 07:00, in the statement of work 06:30, and each was somebody\'s promise.</p>'
           '<p>Good templates are short, and they ask only for what somebody needs in order to decide. And since the same fact appears in several documents, it should be written once. This chapter gives you six templates to copy, and a check that finds the places where documents have drifted apart.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Solution Architect', 'Project Manager'],
    'outcomes': ['Six templates ready for use.', 'One set of facts for all documents.', 'A check you can run before each review.'],
    'concepts': {
        'simple': ul(
            '<strong>Architecture vision</strong>: why, what for, and the decision needed. For the sponsor.',
            '<strong>Statement of architecture work</strong>: what is in, what is out, and how it will be accepted.',
            '<strong>Data definition</strong>: a term, its meaning and its owner.',
            '<strong>Roadmap entry</strong>: a work package, its date and its condition.',
            '<strong>Architecture contract</strong>: what two sides promise, and the evidence for it.',
            '<strong>Exception</strong>: which rule, why, until when, and who closes it.'),
        'intermediate': '''
<p><strong>A field must earn its place.</strong> For each one ask: who reads it, and what would they do differently? "Main risk" passes, because a sponsor may refuse. "Document classification level" may pass in a bank. "Purpose of this document" does not.</p>
<p><strong>Each template has its moment.</strong> Vision and statement of work in Phase A, definitions in B and C, the roadmap entry in E and F, the contract before G, the exception at any time during G and H. The decision record from Module 5 goes with all of them.</p>
<p><strong>Incomplete documents are not produced.</strong> In the lab, the exception is not written because four facts are missing. The message names them. This is kinder than a document with holes that somebody discovers in a meeting.</p>''',
        'advanced': '''
<p><strong>One fact, one place.</strong> The target 07:00 appears in three documents. In the lab it is stored once and rendered three times. Change it, and all three change. The same holds for the cutover date, the owner and the acceptance rule.</p>
<p><strong>People will still edit by hand.</strong> After four weeks in the lab, the target in the statement of work has become 06:30, and the cutover in the roadmap has moved from June to February. The check compares documents by label and shows who says what. It cannot know which one is right. That remains a conversation.</p>
<p><strong>Words that cannot be checked.</strong> "As soon as possible", "user-friendly" and "state of the art" look like content. Nobody can fail them, and so nobody can meet them. The check lists them, with a request to replace them by a date, a number or a name.</p>
<p><strong>Some errors lie between two facts.</strong> A cutover three weeks after the start, when the work needs eleven, is correct in every document and impossible in reality. Such checks need a little knowledge about the plan, and they find the most embarrassing mistakes.</p>''',
        'architect': '''
<p><strong>Own the templates like a product.</strong> Each has an owner, an example that is filled in well, and a version. Once a year, count which fields are left empty or filled with the same text, and remove them.</p>
<p><strong>Keep them where the work is.</strong> Text files beside the code can be reviewed, compared and rendered. A document system can work too, if it offers history and stable labels. Avoid having both.</p>
<p><strong>Templates do not think.</strong> They make sure that a question has been asked. A vision with each field filled in can still be a bad idea. In reviews, spend two minutes on the form and the rest on the content.</p>
<p><strong>Language models can help</strong> to draft a first version from notes, or to find unclear sentences. Facts should come from the fact file, and a person should sign. A well-written false date is worse than an empty field.</p>''',
    },
    'diagrams': [
        {'id': 'once', 'title': 'Written once, used in several documents',
         'caption': 'From the lab. The target is one fact in three documents, and the acceptance rule as well.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="on-t on-d" class="dg">
<title id="on-t">One set of facts, several documents</title>
<desc id="on-d">The fact file holds target 07:00, cutover 2027-06-14 and gate five clean days. The target goes to vision, statement of work and contract. The cutover goes to roadmap entry and contract. The gate goes to statement of work, roadmap entry and contract.</desc>
<rect class="dg-acc" x="10" y="20" width="170" height="160" rx="4"/><g class="dg-box"><rect x="300" y="12" width="330" height="38" rx="4"/><rect x="300" y="58" width="330" height="38" rx="4"/><rect x="300" y="104" width="330" height="38" rx="4"/><rect x="300" y="150" width="330" height="38" rx="4"/></g>
<g class="dg-txt"><text x="22" y="46">facts</text><text x="312" y="36">vision</text><text x="312" y="82">statement of work</text><text x="312" y="128">contract</text><text x="312" y="174">roadmap entry</text></g>
<g class="dg-mut"><text x="22" y="78">target 07:00</text><text x="22" y="108">gate: 5 clean days</text><text x="22" y="138">cutover 2027-06-14</text><text x="470" y="36">target</text><text x="470" y="82">target, gate</text><text x="470" y="128">target, gate, cutover</text><text x="470" y="174">gate, cutover</text></g>
<g class="dg-line"><line x1="180" y1="60" x2="300" y2="31"/><line x1="180" y1="85" x2="300" y2="77"/><line x1="180" y1="110" x2="300" y2="123"/><line x1="180" y1="135" x2="300" y2="169"/></g></svg>'''},
        {'id': 'when', 'title': 'Which template, and when?',
         'caption': 'Along the ADM. Use as few as the work allows.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="wh-t wh-d" class="dg">
<title id="wh-t">Templates along the ADM</title>
<desc id="wh-d">Phase A: vision and statement of work. Phases B and C: data definitions. Phases E and F: roadmap entry. Before Phase G: contract. Phases G and H: exception. Decision records at any time.</desc>
<rect class="dg-acc" x="10" y="25" width="116" height="76" rx="4"/><g class="dg-box"><rect x="136" y="25" width="116" height="76" rx="4"/><rect x="262" y="25" width="116" height="76" rx="4"/><rect x="388" y="25" width="116" height="76" rx="4"/></g><rect class="dg-warn" x="514" y="25" width="116" height="76" rx="4"/><rect class="dg-box" x="10" y="118" width="620" height="36" rx="4"/>
<g class="dg-txt"><text x="20" y="62">vision</text><text x="20" y="84">statement</text><text x="146" y="62">definition</text><text x="272" y="62">roadmap entry</text><text x="398" y="62">contract</text><text x="524" y="62">exception</text><text x="22" y="141">decision records, at any time (Module 5)</text></g>
<g class="dg-mut"><text x="20" y="43">A</text><text x="146" y="43">B and C</text><text x="272" y="43">E and F</text><text x="398" y="43">before G</text><text x="524" y="43">G and H</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Render six documents from one set of facts, edit them by hand, and find what no longer fits.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read the six templates</strong> in <code>templates.py</code>. Which field would you remove, and which do you miss?',
            '<strong>Run</strong> <code>python templates_lab.py</code>. Could a sponsor refuse the vision? What else would they ask?',
            '<strong>Change the target</strong> in <code>FACTS</code> to 06:45. Which documents change?',
            '<strong>Contradict yourself</strong>: edit one rendered document in the lab file so that the owner is different. Is it found? Why or why not?',
            '<strong>Add a template</strong> for a decision record, using facts that exist already where you can.',
            '<strong>Fill the facts</strong> for a project of your own. Stop at the first one that you do not know, and find out.',
        ],
        'code': [
            tested('templates.py: facts and six templates', 'arch_templates/templates.py'),
            tested('consistency.py: contradictions, vague words, dates', 'arch_templates/consistency.py'),
            tested('templates_lab.py', 'arch_templates/templates_lab.py', 'arch_templates/templates_lab'),
            tested('test_templates.py', 'arch_templates/test_templates.py'),
        ],
        'verify': ul('Five documents are written, and the exception names four missing facts.', 'Fresh documents have no contradictions.', 'After editing, the target and the cutover disagree.', 'The date check finds 3 weeks where 11 are needed.'),
        'extend': ul('Keep the facts in a JSON file, and run the check in your build.', 'Report fields that have had the same value in the last ten projects.'),
    },
    'scenarios': [
        {'id': 'sc-two-targets', 'title': 'Two promises for one report', 'industry': 'Banking', 'kind': 'Consistency', 'context': 'Vision, statement of work and contract had been written by three people.', 'architecture': 'Reporting platform.', 'volume': 'Illustrative.', 'problem': 'At acceptance the sponsor expected 06:30, and the team had built for 07:00.', 'symptoms': ul('Each side had a signed document.'), 'impact': 'Six weeks of extra work and an argument about who pays.',
         'investigation': ol('Compared the documents line by line.', 'Found the change in an e-mail that only one author had received.'), 'root_cause': 'The same fact was kept in three places.', 'mitigation': 'Agreed on 07:00 now and 06:30 as a change request.', 'solution': 'Facts are kept once and documents are rendered. Before each review, a check compares what is out there.',
         'steps': ol('List facts that appear twice.', 'Move them into one file.', 'Render.', 'Check before each signature.'), 'code': tested('Comparing documents by label', 'arch_templates/consistency.py'), 'alternatives': ul('One document with several sections, each with its own reader.'), 'tradeoffs': 'Authors lose some freedom in the wording.', 'validation': 'Change a fact and look at every document.', 'monitoring': 'Contradictions per review.', 'interview': '"Both sides were right. Their documents were not."'},
        {'id': 'sc-31-fields', 'title': 'Thirty-one fields', 'industry': 'Public sector', 'kind': 'Template design', 'context': 'A vision template had grown for eight years.', 'architecture': 'Shared services for 14 authorities.', 'volume': 'Illustrative: 120 documents.', 'problem': 'Nobody read the documents, not even the approvers.', 'symptoms': ul('"To be defined" in a third of the fields.', 'Three fields always had the same text.'),
         'impact': 'Risks were in the text and were overlooked.', 'investigation': ol('Counted empty and identical fields.', 'Asked approvers which ones they had used: eight.'), 'root_cause': 'Every incident had added a field, and none was ever removed.', 'mitigation': 'Moved the eight to the first page.', 'solution': 'Eight fields on one page. A new field needs a reader and a decision, and replaces an old one.',
         'steps': ol('Count.', 'Ask the readers.', 'Cut.', 'Review yearly.'), 'code': snippet('Which fields does nobody need?', '''SELECT field,
       count(*) AS documents,
       sum(CASE WHEN trim(value) = '' OR lower(value) IN ('tbd', 'n/a', 'to be defined') THEN 1 ELSE 0 END) AS empty,
       count(DISTINCT value) AS different_values
FROM document_field
GROUP BY field
ORDER BY empty DESC, different_values;'''),
         'alternatives': ul('Optional fields on a second page.'), 'tradeoffs': 'A rare question may have to be asked in person.', 'validation': 'Ten past decisions could have been taken with the short version.', 'monitoring': 'Share of empty fields.', 'interview': '"We cut 23 fields, and for the first time people read the rest."'},
        {'id': 'sc-asap', 'title': 'Support "as soon as possible"', 'industry': 'Retail', 'kind': 'Clear wording', 'context': 'A contract between two departments described support in one line.', 'architecture': 'Price data for 900 shops.', 'volume': 'Illustrative.', 'problem': 'A failure on a Saturday was repaired on Monday at noon.', 'symptoms': ul('Both sides thought that they had kept the agreement.'), 'impact': 'Wrong prices for a weekend.',
         'investigation': ol('Read the contract: "support is provided as soon as possible".'), 'root_cause': 'A wish had been written instead of a promise.', 'mitigation': 'A telephone number for weekends.', 'solution': 'Hours, response time and contact, with the cost of weekend cover decided openly. A word check runs on each contract.', 'steps': ol('Search for vague words.', 'Ask what would count as failure.', 'Write a number, a date or a name.', 'Agree what it costs.'),
         'code': snippet('From a wish to a promise', '''Before   Support is provided as soon as possible.
After    Mon to Sat, 06:00 to 20:00: first answer within 30 minutes, phone and ticket
         Sunday: no support; the shops keep Saturday's prices
         Owner: price data team; agreed on 2026-11-03, reviewed every year''', 'text'),
         'alternatives': ul('Monitoring that repairs the most frequent failure by itself.'), 'tradeoffs': 'Clear promises are harder to agree on. That discussion is the benefit.', 'validation': 'Use last year\'s failures: would it be clear whether the promise was kept?', 'monitoring': 'Kept promises per month.', 'interview': '"Nobody can break a promise like that, so nobody can keep it either."'},
    ],
    'questions': [
        Q(1, 'E', 'vision', 'Conceptual', 'Which questions should an architecture vision answer for a sponsor?', 'Can they say no?', 'What is the problem, what will be better and by how much, what is the main risk, and which decision is needed by when?', 'They are enough to approve or to refuse.', 'Add cost, as a range.', 'Describing the technology.', 'Problem, outcome, risk, decision.'),
        Q(2, 'E', 'field', 'Multiple choice', 'When does a field belong in a template?', 'Reader and decision.', 'When a named reader would decide differently because of it.', 'Everything else is effort without use.', 'None needed.', 'Keeping fields because they have always been there.', 'A reader and a decision.', '#concepts',
          options=['When other companies have it', 'When there is space', 'When a named reader would decide differently because of it', 'When it is easy to fill in'], answer=2),
        Q(3, 'E', 'exception', 'Conceptual', 'Which fields does an exception need at the least?', 'It must end.', 'The rule, the reason, the end date and the person who closes it. For larger risks, also who accepts the risk.', 'Without them it becomes permanent.', 'A link to the open point.', 'Leaving out the end.', 'Rule, reason, end, owner.', '#lab'),
        Q(4, 'E', 'scope', 'Conceptual', 'Why does a statement of work list what is out of scope?', 'Expectations.', 'Because people assume that missing things are included. A visible list prevents later arguments.', 'It is often the most-read line.', 'Add the planned time for the excluded items, if there is one.', 'Leaving it out to avoid discussion.', 'Say what you will not do.'),
        Q(5, 'I', 'vague', 'Debugging', 'Find the problem: "The platform will be fast, user-friendly and extended if necessary."', 'Could it fail?', 'Nothing in it can be checked. Replace it, for example: "Report ready by 07:00 on 95% of working days. A new source takes at most ten working days."', 'If it cannot fail, it promises nothing.', 'Link to measurable quality requirements.', 'Accepting it because everyone agrees.',
          'A number, a date or a name.', '#scenarios'),
        Q(6, 'I', 'coding', 'Coding', 'docs maps a name to {label: value}. Return labels with different values and who says what.', 'Group twice.', 'def contradictions(docs):\n    seen = {}\n    for name, fields in docs.items():\n        for label, value in fields.items():\n            seen.setdefault(label, {}).setdefault(value, []).append(name)\n    return {label: v for label, v in seen.items() if len(v) > 1}', 'The '
          'result shows both positions, so that people can talk.', 'A self join in SQL.', 'Reporting only that something differs.', 'Who says what, by label.', '#lab', output="contradictions({'a': {'Target': '07:00'}, 'b': {'Target': '06:30'}}) returns {'Target': {'07:00': ['a'], '06:30': ['b']}}."),
        Q(7, 'I', 'which', 'Scenario', 'The check says that the vision has 07:00 and the statement of work 06:30. Which one is right?', 'Can a check know?', 'It cannot. Ask who changed it and with whose agreement. Then correct the fact in one place and render both. If 06:30 was really wanted, it is a change with an impact assessment.', 'The check finds the question, and '
          'people give the answer.', 'History in version control shows author and date.', 'Taking the newer document.', 'Find it automatically, decide it by asking.', '#lab'),
        Q(8, 'I', 'missing', 'Configuration', 'What should happen when a fact is missing while a document is being rendered?', 'Hole or stop?', 'Do not produce it. List the missing facts and who can provide them. For early drafts, produce a version that is clearly marked as incomplete.', 'A document with holes gets copied and signed.', 'A draft mark with the open facts at '
          'the top.', 'Filling in "to be defined".', 'Name the gap, do not hide it.', '#lab'),
        Q(9, 'A', 'sql', 'SQL', 'fact_use(document, fact, value) holds the values found in documents. List facts with more than one value, with the number of documents.', 'HAVING.', 'SELECT fact, count(DISTINCT value) AS different_values, count(*) AS documents\nFROM fact_use\nGROUP BY fact\nHAVING count(DISTINCT value) > 1\nORDER BY different_values DESC, fact;', 'One row per '
          'open question.', 'Compare with the fact file itself.', 'Comparing only pairs of documents.', 'One fact, one value.', '#lab', output='For the edited documents of the lab: Cutover 2, 2 and Target 2, 3.'),
        Q(10, 'A', 'normalise', 'Debugging', 'The check reports a contradiction between "07:00" and "07:00 (today 08:20)". What do you change?', 'Same fact.', 'Compare a normal form, as the lab does by cutting off the remark, or better: store facts with types and let the template add remarks. Add both cases to the tests.', 'False alarms destroy trust in a check.', 'Separate labels for '
          'target and baseline.', 'Ignoring all contradictions in that field.', 'Compare facts, not text.', '#lab'),
        Q(11, 'A', 'impossible', 'Architecture design', 'Give three checks across facts that a single template cannot make.', 'Between two facts.', 'The cutover lies after the start plus the needed weeks. An exception ends before the release that depends on it. The owner of a definition still works here. Also: nothing is both in and out of scope.', 'Each document may be '
          'correct, and together they are impossible.', 'Read dates and people from the systems that hold them.', 'Checking only for empty fields.', 'Check relations between facts.', '#lab'),
        Q(12, 'A', 'introduce', 'Scenario', 'You introduce the six templates in a company that uses 40. How do you go about it?', 'Replace, not add.', 'Choose one project and use the six there. Map the old fields to the new ones, and show which were never used. Ask the approvers whether they could decide. Then replace the old ones step by step, with an owner for each template.', 'Adding six '
          'would make it 46.', 'Keep those required by law.', 'Announcing them to everyone by e-mail.', 'Prove on one project, then replace.', '#concepts'),
        Q(13, 'X', 'llm', 'Open-ended', 'Could a language model fill in your templates from meeting notes? Where would you allow it?', 'Draft, fact, signature.', 'For a first draft and for finding unclear wording, yes. Facts must come from the fact file or be confirmed by a person, with the source beside them. Approval stays with a person. Check that the notes may be processed by the service. '
          'Test with notes that contain a contradiction.', 'A fluent text hides missing knowledge.', 'Let it ask questions about missing facts instead.', 'Signing a generated text unread.', 'Drafts yes, facts and signatures no.', '#concepts'),
        Q(14, 'X', 'legal', 'Architecture design', 'An auditor needs to see exactly what was approved in March, but your documents are rendered from facts that have changed since. How do you handle it?', 'Freeze.', 'On approval, store the rendered document together with the version of the facts and templates, the approver and the date, so that it cannot be changed. Later versions refer to it. '
          'The current view is always rendered, and the approved one is never touched.', 'Approval belongs to a version.', 'Signed tags in Git together with the file.', 'Rendering the March document again in October.', 'Render the present, freeze the approved.', '#concepts'),
        Q(15, 'X', 'enough', 'Open-ended', 'Every field is filled in, every check is green, and the project is still a bad idea. How could you have noticed?', 'Form is not content.', 'By asking in the review: would we start this today if nothing had been spent? Which alternative was rejected, and why? What would prove us wrong, and by when? Templates make sure that questions are asked, and people '
          'have to judge the answers.', 'A complete form is only the entry to a discussion.', 'Ask somebody to argue against it.', 'Trusting green checks.', 'The form is the start of the review.', '#decision'),
    ],
    'mistakes': [
        M('A new field after each incident', 'It shows that something was done.', 'Long forms that nobody reads.', 'A reader and a decision for each field.', 'Fields that the law requires.'),
        M('The same fact in several documents', 'Each needs to be complete.', 'Two promises for one report.', 'Write once, render often.', 'Frozen, approved versions.'),
        M('Wishes instead of promises', 'Everybody can agree.', 'Nobody can tell if it was kept.', 'Number, date or name.', 'Principles, which are meant to be general.'),
        M('Trusting a complete form', 'All fields are green.', 'A well-documented bad idea.', 'Review the content, not the form.', 'None.')],
    'decision': {'intro': 'Which template do you need now?', 'rows': [
        ('A sponsor has to say yes or no', 'Architecture vision', 'One page.'),
        ('Work is about to begin', 'Statement of architecture work', 'With what is out of scope.'),
        ('Two teams use one word differently', 'Data definition', 'With an owner.'),
        ('Two teams depend on each other', 'Architecture contract', 'Duties and evidence for both.'),
        ('A rule cannot be kept yet', 'Exception', 'With its end.')]},
    'assessment': {
        'quiz': [
            Z('Moment', 'Which template belongs to Phase A?', ['Architecture vision', 'Exception', 'Roadmap entry', 'Data definition'], 'It leads to the sponsor\'s decision.'),
            Z('Missing', 'Why was the exception not written at first?', ['Four facts were missing', 'It had too many fields', 'The target was wrong', 'It needs no template'], 'Rule, reason, end and person.'),
            Z('Once', 'In how many documents of the lab does the target appear?', ['Three', 'One', 'Two', 'Six'], 'Vision, statement of work and contract.'),
            Z('Check', 'What can the contradiction check NOT tell you?', ['Which value is right', 'Which documents disagree', 'Which label is affected', 'Which values exist'], 'That is for people to settle.'),
            Z('Words', 'Which phrase can be checked?', ['"By 07:00 on 95% of working days"', '"As soon as possible"', '"User-friendly"', '"If necessary"'], 'It can fail, so it can be kept.'),
            Z('Approval', 'How do you keep the version that was approved?', ['Freeze the rendered document with its facts', 'Render it again when asked', 'Keep only the facts', 'Keep the e-mail'], 'Approval belongs to a version.')],
        'assignment': '<p>Fill the facts for a real or invented data project, and render the vision, statement of work, one definition, one roadmap entry and the contract. Let another person edit two of them freely, and run the check. Then shorten one template that you use at work: count the empty and identical fields, ask one '
                      'reader, and show the version before and after.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: complete, checkable facts 3, rendered documents 2, contradictions found and settled 2, shortened template with evidence 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Short templates with readers.', 'One fact, one place.', 'No documents with holes.', 'A number, a date or a name.', 'The form starts the review.'],
        'terms': [('Fact file', 'Each fact written once.'), ('Rendering', 'Filling templates from facts.'), ('Contradiction', 'Two documents, two values.'), ('Vague word', 'Cannot be checked.'), ('Frozen version', 'What was approved, unchanged.')],
        'configs': [('Vision', 'at most one page', 'A sponsor can refuse it'), ('Labels', 'the same in all templates', 'So that they can be compared'), ('Yearly review', 'remove empty and identical fields', 'Owner of the template')],
        'practices': ['Run the check before each signature.', 'Keep a good example with each template.', 'Replace a field when you add one.'],
        'talking': ['Both sides were right. Their documents were not.', 'We cut 23 fields, and people read the rest.', 'If it cannot fail, it promises nothing.']},
    'references': [
        {'title': 'The TOGAF Standard, 10th Edition (The Open Group)', 'url': 'https://publications.opengroup.org/c220', 'version': '10th Edition', 'note': 'What each deliverable should contain. Free registration may be required.'},
        {'title': 'arc42 template overview', 'url': 'https://arc42.org/overview', 'version': 'online', 'note': 'A free, well-known template for describing software architectures.'},
        {'title': 'Architectural Decision Records', 'url': 'https://adr.github.io/', 'version': 'online', 'note': 'Templates and tools for the seventh document.'}],
}
