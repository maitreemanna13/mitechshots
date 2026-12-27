"""Chapter: Executive communication (Module 19).

Original explanations, examples and diagrams. Tested code: tools/course_code/exec_comm (Python standard library).
The readability score uses a simple syllable heuristic; treat it as a guide, not a grade.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'executive-communication',
    'title': 'Executive Communication for Data Architects',
    'description': 'Write for executives: ask first, business numbers early, no jargon, and status reports that lead '
                   'with what is red.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only.',
    'lab_minutes': 25,
    'prerequisites': ['Presenting and defending an architecture (this module).', 'Stakeholder management (this module).'],
    'objectives': [
        'Lead with the ask or the conclusion, then the reasons, in plain language.',
        'Translate technical results into business outcomes and units: money, time, customers, reports, risk.',
        'Check drafts for sentence length, readability and jargon before sending.',
        'Write status reports that lead with the worst item and say what decision is needed.',
        'Adapt length and channel: five-second headline, one-minute summary, appendix for detail.',
    ],
    'why': '<p>Executives decide funding, priorities and risk acceptance for data platforms, usually in minutes and between other topics. A message that starts with what the team built, in its own vocabulary, rarely gets the decision it needs. The same facts, starting with the ask and expressed in money, time and outcomes, usually do.</p>'
           '<p>The lab compares two drafts of the same update. The technical draft has 29 words per sentence, a reading ease of 34.5, 18 jargon words per 100 and no ask until the last sentence; its first business number is the 51st word. The executive draft has 16.5 words per sentence, a reading ease of 75.6, no jargon, the ask in the first sentence and a business number by the sixth word. A status report built from four platform metrics leads with the red item (three regulatory reports late) and ends with the decision needed.</p>',
    'roles': ['Data Architect', 'Head of Data', 'Data Platform Lead', 'Chief Data Officer'],
    'outcomes': ['An executive brief template.', 'A draft checker.', 'A status format.'],
    'concepts': {
        'simple': ul(
            '<strong>Bottom line up front</strong>: the conclusion or ask in the first sentence.',
            '<strong>Business terms</strong>: money, time, customers, reports, risk; not tables, jobs or clusters.',
            '<strong>Jargon</strong>: words only specialists know, such as CDC, DAG, partition or shuffle.',
            '<strong>Reading ease</strong>: a rough measure of how easy text is, based on sentence and word length.',
            '<strong>Red-amber-green (RAG) status</strong>: a simple traffic-light rating against agreed thresholds.'),
        'intermediate': '''
<p><strong>Structure.</strong> Ask or conclusion; why it matters in business terms; what has been done; what is at risk; what happens next. Five to eight short sentences cover most updates. Detail goes into an appendix or a link.</p>
<p><strong>Translate.</strong> "p95 latency fell from 118 to 14 minutes" becomes "trading desks see positions 14 minutes after a trade, down from two hours". "Gold layer still on the legacy Spark cluster" becomes "three finance reports were late last month because they still run on the old system". Each technical fact either becomes a business fact or goes to the appendix.</p>
<p><strong>Check before sending.</strong> Aim for under 20 words per sentence, almost no jargon, a business number in the first two sentences and the ask in the first. The lab\'s checker does this in a second; reading the draft aloud does it nearly as well.</p>''',
        'advanced': '''
<p><strong>Status reports.</strong> Agree thresholds in advance so red means the same every month. Sort worst first. Write each line as a business statement ("3 regulatory reports late this month"), not a metric name. The headline is the overall status, the worst item and the decision needed.</p>
<p><strong>Bad news.</strong> Report it early, with what you know, the impact, what you are doing and what you need. Executives forgive problems more easily than surprises; a red status a month early is worth more than a green one that turns red overnight.</p>
<p><strong>Channels and lengths.</strong> A five-second headline (email subject, slide title), a one-minute summary (the body), and an appendix. Many executives read only the first two; write them so that is enough.</p>''',
        'architect': '''
<p><strong>Consistency builds trust.</strong> The same format every month, the same thresholds, numbers that reconcile with finance. Executives learn where to look and stop asking for extra reports.</p>
<p><strong>Anticipate the questions.</strong> For each ask, prepare the three questions you expect (cost, risk, alternative) and answer them in one line each in the appendix.</p>
<p><strong>Speak for the business, not the platform.</strong> The best executive messages describe what the business can now do or what it risks, and treat the platform as the means. That framing also helps the architect earn a seat in business planning.</p>''',
    },
    'diagrams': [
        {'id': 'drafts', 'title': 'Two drafts of the same update',
         'caption': 'Same facts, different order and words.',
         'svg': '''<svg viewBox="0 0 660 170" role="img" aria-labelledby="ec-t ec-d" class="dg">
<title id="ec-t">Technical versus executive draft</title>
<desc id="ec-d">Technical draft: 29 words per sentence, reading ease 34.5, 18.1 jargon words per 100, ask in the last sentence, first business number at word 51. Executive draft: 16.5 words per sentence, reading ease 75.6, no jargon, ask in the first sentence, first business number at word 6.</desc>
<rect class="dg-box" x="10" y="10" width="310" height="150"/><text class="dg-txt" x="20" y="34">technical draft</text>
<text class="dg-mut" x="20" y="60">29 words per sentence</text><text class="dg-mut" x="20" y="82">reading ease 34.5</text><text class="dg-mut" x="20" y="104">jargon 18 per 100 words</text><text class="dg-mut" x="20" y="126">ask in last sentence</text><text class="dg-mut" x="20" y="148">first business number: word 51</text>
<rect class="dg-acc" x="340" y="10" width="310" height="150"/><text class="dg-txt" x="350" y="34">executive draft</text>
<text class="dg-mut" x="350" y="60">16.5 words per sentence</text><text class="dg-mut" x="350" y="82">reading ease 75.6</text><text class="dg-mut" x="350" y="104">no jargon</text><text class="dg-mut" x="350" y="126">ask in first sentence</text><text class="dg-mut" x="350" y="148">first business number: word 6</text></svg>'''},
        {'id': 'layers', 'title': 'Three lengths of one message',
         'caption': 'Most readers stop after the second.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="el-t el-d" class="dg">
<title id="el-t">Headline, summary, appendix</title>
<desc id="el-d">A five-second headline with status, worst item and decision; a one-minute summary of five to eight sentences; an appendix with detail and answers to expected questions.</desc>
<rect class="dg-acc" x="10" y="20" width="180" height="80"/><text class="dg-txt" x="20" y="48">headline</text><text class="dg-mut" x="20" y="72">5 seconds</text>
<rect class="dg-box" x="210" y="20" width="200" height="80"/><text class="dg-txt" x="220" y="48">summary</text><text class="dg-mut" x="220" y="72">1 minute, 5-8 sentences</text>
<rect class="dg-box" x="430" y="20" width="200" height="80"/><text class="dg-txt" x="440" y="48">appendix</text><text class="dg-mut" x="440" y="72">detail, expected questions</text></svg>'''},
    ],
    'lab': {
        'goal': 'Score two drafts for executives on sentence length, readability, jargon, ask position and business numbers, then build a status headline from platform metrics.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>execcomm.py</code> splits text into sentences and words, estimates syllables, computes Flesch reading ease, counts jargon from a list and numbers with business units, checks for the ask in the first sentence, and turns metrics into RAG lines in business wording with a headline.</p>',
        'steps': [
            '<strong>Run</strong> <code>python comm_lab.py</code>. Which single change in the executive draft made the biggest difference?',
            '<strong>Paste</strong> your last update to leadership into the checker and rewrite it until reading ease is above 60 and the ask is first.',
            '<strong>Change</strong> late regulatory reports to 0. What does the headline say now?',
            '<strong>Add</strong> a metric (data incidents affecting customers) with business wording and thresholds.',
        ],
        'code': [
            tested('execcomm.py: draft checks and status', 'exec_comm/execcomm.py'),
            tested('comm_lab.py', 'exec_comm/comm_lab.py', 'exec_comm/comm_lab'),
            tested('test_execcomm.py', 'exec_comm/test_execcomm.py'),
            snippet('Monthly executive update template (untested)', '''Subject: Data platform, November: AMBER. Decision needed on phase two funding

Ask: approve 420k and two engineers for Q1-Q2 to move finance reports off the old cluster.
Why: removes 1.1m a year of old-cluster cost; three finance reports were late in November.
Done: desks see positions 14 minutes after a trade (was two hours).
Risk: month-end load; one parallel month-end run before switching.
Next: decision by 15 January to start in February.''', 'text', 'untested'),
        ],
        'verify': ul('Technical draft: 29.0 words per sentence, reading ease 34.5, jargon 18.1 per 100, ask not first, first business number at word 51.',
                     'Executive draft: 16.5, 75.6, 0.0, ask first, first business number at word 6.',
                     'Status: red (3 late regulatory reports), amber (spend +4%), green (positions 14 minutes; 2 high risks).', 'Headline: "Overall RED: 3 regulatory reports late this month. Decision needed: ..."'),
        'extend': ul('Add a check for passive voice.', 'Add a trend arrow (better or worse than last month) to each status line.', 'Generate the email subject line from the headline.'),
    },
    'scenarios': [
        {'id': 'sc-funding', 'title': 'The update that did not get funded', 'industry': 'Banking', 'kind': 'Ask first', 'context': 'A quarterly update ended with a funding request.', 'architecture': 'Platform migration.', 'volume': 'Executive committee, 10-minute slot.',
         'problem': 'The committee ran out of time before the request.', 'symptoms': ul('Seven minutes on what was built.', 'Jargon-heavy slides.'), 'impact': 'Funding delayed a quarter.',
         'investigation': ol('Where was the ask?', 'What business numbers were shown?'), 'root_cause': 'Chronological, technical framing.', 'mitigation': 'Follow-up note.',
         'solution': 'Ask first, business outcomes, one slide, appendix; pre-read sent two days before.',
         'steps': ol('Rewrite ask first.', 'Translate.', 'Check.', 'Pre-read.'),
         'code': snippet('First slide (untested)', '''Decision needed: approve 420k for phase two
- Saves 1.1m a year from September
- Ends month-end report delays (3 late in November)
- Desks already see positions in 14 minutes (was 2 hours)''', 'text', 'untested'),
         'alternatives': ul('Ask the sponsor to present.'), 'tradeoffs': 'Less technical credit.', 'validation': 'Approved next meeting.', 'monitoring': 'Decisions per update.',
         'interview': '"The ask goes in the first sentence."'},
        {'id': 'sc-surprise', 'title': 'Green, green, red', 'industry': 'Insurance', 'kind': 'Bad news', 'context': 'A programme reported green for months.', 'architecture': 'Data warehouse migration.', 'volume': 'Large programme.',
         'problem': 'It turned red a week before go-live.', 'symptoms': ul('Known risks not in status.', 'Thresholds not agreed.'), 'impact': 'Loss of trust; programme review.',
         'investigation': ol('When was the risk known?', 'How was status decided?'), 'root_cause': 'Status by feeling, bad news held back.', 'mitigation': 'Recovery plan.',
         'solution': 'Agreed thresholds for each status line, worst-first reports, early amber with actions and asks.',
         'steps': ol('Thresholds.', 'Worst first.', 'Early amber.'),
         'code': snippet('Thresholds (from the lab)', '''THRESHOLDS = {
    'late_regulatory_reports': ('{v:.0f} regulatory reports late this month', 'reports', 0, 1),
    'monthly_cost_vs_budget_pct': ('Platform spend {v:+.0f}% against budget', '%', 0, 5),
}''', 'python', 'untested'),
         'alternatives': ul('Independent assurance.'), 'tradeoffs': 'More ambers.', 'validation': 'No surprise reds.', 'monitoring': 'Status history.',
         'interview': '"An early amber is worth more than a late red."'},
        {'id': 'sc-jargon', 'title': 'Lost in translation', 'industry': 'Retail', 'kind': 'Business terms', 'context': 'A CDO asked why the platform mattered.', 'architecture': 'Lakehouse.', 'volume': 'Board question.',
         'problem': 'The answer was a list of technologies.', 'symptoms': ul('Follow-up questions about basics.', 'No business numbers.'), 'impact': 'Platform seen as a cost centre.',
         'investigation': ol('List claims.', 'Translate each.'), 'root_cause': 'Answering in the team\'s vocabulary.', 'mitigation': 'One-page rewrite.',
         'solution': 'Translate every technical fact into a business outcome or move it to the appendix; check jargon and readability.',
         'steps': ol('Translation table.', 'Rewrite.', 'Check.'),
         'code': snippet('Translation table (untested)', '''technical                               -> business
CDC to Kafka, p95 118 -> 14 min          -> desks see positions 14 minutes after a trade
gold layer on legacy Spark               -> 3 finance reports late last month
Iceberg migration of bronze and silver   -> (appendix)''', 'text', 'untested'),
         'alternatives': ul('Business partner writes it.'), 'tradeoffs': 'Detail moves to appendix.', 'validation': 'No basic follow-ups.', 'monitoring': 'Jargon per 100 words.',
         'interview': '"Each technical fact becomes a business fact or goes to the appendix."'},
    ],
    'questions': [
        Q(1, 'E', 'bluf', 'Conceptual', 'What does bottom line up front mean?', 'First.', 'The conclusion or ask is in the first sentence.', 'Foundations.', 'Summary at the end.', 'Chronological order.', 'First.'),
        Q(2, 'E', 'translate', 'Conceptual', 'Translate "p95 latency fell from 118 to 14 minutes" for executives.', 'Outcome.', '"Trading desks see positions 14 minutes after a trade, down from two hours."', 'Translation.', 'Keep it.', 'Metric names.', 'Outcome.'),
        Q(3, 'E', 'rag', 'Multiple choice', 'What should a status report show first?', 'Worst.', 'The red item and the decision needed.', 'Status.', 'The greens.', 'Hiding bad news.', 'Worst first.', '#lab',
          options=['The red item and the decision needed', 'All the greens', 'The team\'s activities', 'The technical architecture'], answer=0),
        Q(4, 'E', 'length', 'Conceptual', 'What sentence length suits executive writing?', 'Short.', 'Under about 20 words on average.', 'Style.', '40 words.', 'Long sentences.', 'Short.'),
        Q(5, 'I', 'diff', 'Scenario', 'Which differences made the executive draft better?', 'Several.', 'Ask first, business numbers early, shorter sentences, no jargon, outcomes instead of activities.', 'Lab.', 'Fewer words only.', 'Shortening without reordering.', 'Order and words.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a RAG function from green and amber thresholds.', 'Thresholds.', "def rag(value, green, amber):\n    return 'green' if value <= green else 'amber' if value <= amber else 'red'", 'Status.', 'Status by feeling.', 'Unagreed thresholds.', 'Thresholds.', '#lab',
          output='   red    3 regulatory reports late this month'),
        Q(7, 'I', 'bad', 'Scenario', 'You learn a go-live will slip. When and how do you tell executives?', 'Early.', 'Now: what you know, impact, what you are doing, what you need, and when you will know more.', 'Bad news.', 'After fixing it.', 'Hiding it.', 'Early.', '#concepts'),
        Q(8, 'I', 'thresholds', 'Conceptual', 'Why agree status thresholds in advance?', 'Consistency.', 'So red means the same thing every month and status cannot drift with mood.', 'Status.', 'Flexibility.', 'Moving goalposts.', 'Agreed.'),
        Q(9, 'A', 'brief', 'Architecture design', 'Design a monthly executive update for a data platform.', 'Format.', 'Subject with status and decision, five-line body (ask, why, done, risk, next), worst-first status lines with agreed thresholds, appendix with detail and expected questions.', 'Template.', 'Ten-page report.', 'Activity lists.', 'Format.', '#lab'),
        Q(10, 'A', 'questions', 'Scenario', 'You present a 420k ask. Which three questions do you prepare?', 'Anticipate.', 'What does it save or protect, what is the risk if we do not, and what are the alternatives; one line each.', 'Preparation.', 'None.', 'Being surprised.', 'Three questions.', '#concepts'),
        Q(11, 'A', 'channel', 'Configuration', 'How do you adapt one message to different lengths?', 'Layers.', 'Five-second headline, one-minute summary, appendix; each complete on its own.', 'Channels.', 'One long version.', 'Only detail.', 'Layers.', '#concepts'),
        Q(12, 'A', 'reconcile', 'Scenario', 'Finance numbers differ from your platform cost numbers. What do you do?', 'Trust.', 'Reconcile with finance before reporting; use their figures and explain differences in the appendix.', 'Credibility.', 'Use yours.', 'Conflicting numbers.', 'Reconcile.', '#concepts'),
        Q(13, 'X', 'board', 'Architecture design', 'Write a board-level paragraph on why the data platform matters.', 'Outcomes.', 'Business capabilities enabled, risks reduced (regulatory, customer), money saved or earned, and the next decision; no technology names.', 'Synthesis.', 'Technology list.', 'Jargon.', 'Outcomes.', '#scenarios'),
        Q(14, 'X', 'trust', 'Scenario', 'An executive no longer trusts your status reports. How do you rebuild trust?', 'Consistency.', 'Acknowledge, agree thresholds with them, report worst first, reconcile numbers, flag risks early, and keep the format stable.', 'Trust.', 'More detail.', 'Defensiveness.', 'Consistency.', '#scenarios'),
        Q(15, 'X', 'limits', 'Open-ended', 'What can a readability score not tell you?', 'Judgement.', 'Whether the message is true, relevant, complete or right for this reader; it only measures surface features.', 'Judgement.', 'Everything.', 'Optimising the score.', 'Guide only.', '#concepts'),
    ],
    'mistakes': [
        M('Ask at the end', 'Narrative.', 'Time runs out.', 'Ask first.', 'Exploratory workshops.'),
        M('Activities instead of outcomes', 'Shows effort.', 'No decision.', 'Business outcomes.', 'Team updates.'),
        M('Jargon', 'Precise for us.', 'Lost readers.', 'Translate or appendix.', 'Technical audiences.'),
        M('Status by feeling', 'Quick.', 'Surprise reds.', 'Agreed thresholds.', 'None.'),
        M('Greens first', 'Looks good.', 'Red buried.', 'Worst first.', 'None.'),
        M('Numbers that do not reconcile', 'Own data.', 'Lost trust.', 'Reconcile with finance.', 'None.')],
    'decision': {'intro': 'Which format for which need?', 'rows': [
        ('Decision needed', 'Ask-first brief with three expected questions', 'Gets the decision.'),
        ('Monthly progress', 'RAG status, worst first, agreed thresholds', 'Comparable over time.'),
        ('Bad news', 'Early note: impact, action, ask, next update', 'Trust.'),
        ('Board question', 'Outcome paragraph without technology names', 'Business framing.'),
        ('Detail requests', 'Appendix or link', 'Keeps the main message short.')]},
    'assessment': {
        'quiz': [
            Z('Ease', 'Reading ease of the executive draft?', ['75.6', '34.5', '60', '100'], 'Short sentences, common words.'),
            Z('Jargon', 'Jargon per 100 words in the technical draft?', ['18.1', '0.0', '5', '29'], 'CDC, DAG, partition...'),
            Z('Number', 'First business number in the executive draft?', ['Word 6', 'Word 51', 'Word 1', 'None'], '420k.'),
            Z('Ask', 'Where was the ask in the technical draft?', ['Last sentence', 'First sentence', 'Missing', 'Title'], 'Too late.'),
            Z('Red', 'Which line was red?', ['3 regulatory reports late', 'Spend +4%', 'Positions in 14 minutes', '2 high risks'], 'Threshold 1.'),
            Z('Head', 'What does the headline contain?', ['Overall status, worst item, decision needed', 'All metrics', 'Team news', 'Technology changes'], 'Five seconds.')],
        'assignment': '<p>Take a real update you sent to leadership. Run it through the checker, rewrite it ask first with business numbers early, and produce a five-second headline, a one-minute summary and an appendix. Add a RAG status with agreed thresholds for four metrics.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: rewrite 4, headline and summary 3, status 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Ask first.', 'Business numbers early.', 'Short sentences, no jargon.', 'Worst first, agreed thresholds.', 'Bad news early.', 'Headline, summary, appendix.'],
        'terms': [('BLUF', 'Bottom line up front.'), ('RAG', 'Red, amber, green status.'), ('Reading ease', 'Flesch score; higher is easier.'), ('Jargon', 'Specialist vocabulary.'), ('Appendix', 'Detail for those who want it.')],
        'configs': [('JARGON', 'execcomm.py', 'Words to avoid'), ('ASK_WORDS', 'execcomm.py', 'Ask detection'), ('THRESHOLDS', 'execcomm.py', 'Status rules'), ('BUSINESS_UNIT', 'execcomm.py', 'Business numbers')],
        'practices': ['Read drafts aloud.', 'Same format every month.', 'Reconcile with finance.', 'Three expected questions per ask.'],
        'talking': ['The ask goes first.', 'An early amber beats a late red.', 'Outcomes, not activities.']},
    'references': [
        {'title': 'UK Government: Writing for GOV.UK', 'url': 'https://www.gov.uk/guidance/content-design/writing-for-gov-uk', 'version': 'current', 'note': 'Plain English and short sentences.'},
        {'title': 'Plain Language Action and Information Network: Federal plain language guidelines', 'url': 'https://www.plainlanguage.gov/guidelines/', 'version': 'current', 'note': 'Plain language guidance.'},
        {'title': 'Barbara Minto: The Pyramid Principle', 'url': 'https://www.barbaraminto.com/', 'version': 'current', 'note': 'Conclusion first.'},
        {'title': 'Flesch reading ease (overview)', 'url': 'https://en.wikipedia.org/wiki/Flesch%E2%80%93Kincaid_readability_tests', 'version': 'current', 'note': 'Readability formula.'}],
}
