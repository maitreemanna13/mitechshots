"""Chapter: the data architect and neighbouring roles (Module 5).

Original explanations, examples and diagrams. Tested code: tools/course_code/estate_review. Larkfield Parcels is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'role-of-data-architect',
    'title': 'The Data Architect, Senior Data Architect, Solution Architect and Enterprise Architect',
    'description': 'What a data architect decides, how the role differs from solution and enterprise architects, and how to '
                   'review a data estate from evidence.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 with SQLite (standard library only). Role descriptions refer to SFIA 9.',
    'lab_minutes': 40,
    'prerequisites': ['Working SQL. Some experience of building or running a data pipeline helps.'],
    'objectives': [
        'Explain what a data architect decides that an engineer or an analyst does not.',
        'Separate the data, solution and enterprise architect roles by scope, not by seniority.',
        'Trace a disagreement about a metric to the exact rows and rules that cause it.',
        'Use lineage to find who a decision affects.',
        'Route a decision to the lowest level that can safely make it.',
    ],
    'why': '<p>Most data problems that reach an architect are not technical failures. Every pipeline is green, and three reports '
           'still show three values for the same metric. Nobody made a mistake in their own code. Nobody was responsible for the '
           'decision that sits between the teams.</p>'
           '<p>That gap is the job. This chapter explains the role through one case at Larkfield Parcels, a fictional delivery '
           'company used throughout this module. In the lab you find why three teams disagree about "on-time delivery", see what '
           'each version feeds, and decide who should settle it.</p>',
    'roles': ['Data Engineer moving into architecture', 'Data Architect', 'Engineering Manager'],
    'outcomes': ['A clear account of four architect roles and how they work together.',
                 'A repeatable method for reviewing a data estate.', 'A routing rule for decisions.'],
    'concepts': {
        'simple': ul(
            '<strong>Data architect</strong>: decides how data is defined, structured, stored, shared and governed across teams.',
            '<strong>Senior data architect</strong>: does the same for larger or less certain problems, and develops other people. '
            'It is usually the same role with a wider scope, not a different job.',
            '<strong>Solution architect</strong>: designs one solution end to end, including applications, integration, security and data.',
            '<strong>Enterprise architect</strong>: connects business strategy to the whole portfolio of change.',
            '<strong>Architecture decision</strong>: a choice that affects several teams or is costly to reverse.'),
        'intermediate': '''
<p><strong>Scope separates the roles.</strong> Take one change: "customers can see a live delivery estimate". The enterprise
architect asks whether it belongs in this year's portfolio and which capability it improves. The solution architect designs the
web page, the estimate service, the interfaces and the security. The data architect decides what an estimate is, which scans it uses,
who owns it and how other teams may reuse it. The data engineer builds and runs the pipeline.</p>
<p><strong>Job titles are unreliable.</strong> One company's data architect is another's principal engineer. The SFIA 9 skills
framework is a useful neutral reference because it describes skills and levels of responsibility rather than titles. It places data
modelling and design at levels 2 to 5, solution architecture at 4 to 6, and enterprise and business architecture at 5 to 7.
Those ranges overlap, so an enterprise architect is not simply a promoted solution architect.</p>
<p><strong>What the lab shows.</strong> Operations reports 54.5% on time, customer service 66.7% and finance 72.7%, all from the
same 12 parcels. Only four parcels cause the whole difference. Each one exposes a choice that somebody made without saying so:
rescheduled parcels, first attempts, the time zone of "day", and parcels that never arrived.</p>''',
        'advanced': '''
<p><strong>Review the estate before proposing one.</strong> A useful review takes four steps: compare what teams publish, explain the
differences at row level, trace what depends on each version, and only then decide. Skipping to the last step produces a definition
that nobody adopts, because nobody recognises their own case in it.</p>
<p><strong>Lineage gives you the stakeholder list.</strong> In the lab, the finance version feeds penalties and then customer
invoices. A change that looks like a reporting tidy-up therefore changes money. You learn this from the dependency graph, not
from the meeting invitation.</p>
<p><strong>Decide at the lowest safe level.</strong> Two questions do most of the work: how many teams does this affect, and how long
would it take to reverse? The lab's rule sends a dashboard column to its team, a shared metric to the architect working with the
teams, and a company-wide time standard to the board. The thresholds are Larkfield's own. The value comes from agreeing them
before the argument starts.</p>''',
        'architect': '''
<p><strong>Authority comes from clarity, not from the title.</strong> Few data architects manage the people who implement their
decisions. What works is a short written decision, evidence anyone can rerun, and a visible owner. The lab script is part of
the argument: a doubtful manager can run it.</p>
<p><strong>Stay close to delivery.</strong> An architect who no longer reads SQL, run logs and costs begins to design for a
platform that does not exist. An architect who writes all the code becomes a bottleneck. A practical middle is to review
designs, build small proofs, and join incident reviews.</p>
<p><strong>What changes with seniority.</strong> The questions become less well defined. A data architect might be asked to model
claims. A senior one might be told "claims cost too much" and must find out whether that is a data problem at all. Good signs
of seniority are decisions that still hold two years later, and teams that decide well without you.</p>''',
    },
    'diagrams': [
        {'id': 'roles', 'title': 'One change, four scopes',
         'caption': 'Each role answers a different question about the same change. Scope separates them, not rank.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="ro-t ro-d" class="dg">
<title id="ro-t">Four roles and the question each answers</title>
<desc id="ro-d">For a live delivery estimate: the enterprise architect asks whether it belongs in the portfolio. The solution architect asks how the whole solution works. The data architect asks what an estimate is and who owns it. The data engineer asks how it is built and run.</desc>
<g class="dg-box"><rect x="10" y="10" width="190" height="42" rx="4"/><rect x="10" y="62" width="190" height="42" rx="4"/><rect x="10" y="166" width="190" height="42" rx="4"/></g><rect class="dg-acc" x="10" y="114" width="190" height="42" rx="4"/>
<g class="dg-txt"><text x="20" y="36">enterprise architect</text><text x="20" y="88">solution architect</text><text x="20" y="140">data architect</text><text x="20" y="192">data engineer</text></g>
<g class="dg-txt"><text x="240" y="28">Should we do this, and when?</text><text x="240" y="80">How does the whole solution work?</text><text x="240" y="132">What is an estimate, and who owns it?</text><text x="240" y="184">How is it built, tested and run?</text></g>
<g class="dg-mut"><text x="240" y="46">scope: the portfolio</text><text x="240" y="98">scope: one solution, all its parts</text><text x="240" y="150">scope: data across solutions</text><text x="240" y="202">scope: pipelines in production</text></g>
<g class="dg-line"><line x1="200" y1="31" x2="232" y2="31"/><line x1="200" y1="83" x2="232" y2="83"/><line x1="200" y1="135" x2="232" y2="135"/><line x1="200" y1="187" x2="232" y2="187"/></g></svg>'''},
        {'id': 'blast', 'title': 'Who is affected by a definition?',
         'caption': 'From the lab. The finance version reaches customer invoices, so changing it changes money.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="bl-t bl-d" class="dg">
<title id="bl-t">Lineage of three on-time metrics</title>
<desc id="bl-d">Raw scans feed three metrics. The operations metric feeds the depot dashboard. The customer service metric feeds the customer web page. The finance metric feeds penalties, which feed customer invoices.</desc>
<g class="dg-box"><rect x="10" y="70" width="110" height="44" rx="4"/><rect x="165" y="10" width="130" height="44" rx="4"/><rect x="165" y="70" width="130" height="44" rx="4"/><rect x="165" y="130" width="130" height="44" rx="4"/><rect x="340" y="10" width="150" height="44" rx="4"/><rect x="340" y="70" width="150" height="44" rx="4"/><rect x="340" y="130" width="110" height="44" rx="4"/></g><rect class="dg-warn" x="490" y="130" width="140" height="44" rx="4"/>
<g class="dg-txt"><text x="20" y="97">raw.scans</text><text x="175" y="37">ops.on_time</text><text x="175" y="97">cs.on_time</text><text x="175" y="157">fin.on_time</text><text x="350" y="37">depot dashboard</text><text x="350" y="97">web page</text><text x="350" y="157">penalties</text><text x="500" y="157">invoices</text></g>
<g class="dg-line"><line x1="120" y1="92" x2="165" y2="32"/><line x1="120" y1="92" x2="165" y2="92"/><line x1="120" y1="92" x2="165" y2="152"/><line x1="295" y1="32" x2="340" y2="32"/><line x1="295" y1="92" x2="340" y2="92"/><line x1="295" y1="152" x2="340" y2="152"/><line x1="450" y1="152" x2="490" y2="152"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Find why three teams report different values for one metric, and decide who should settle it.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> the three queries in <code>TEAM_SQL</code> in <code>estate.py</code>. Write down, in plain words, '
            'which parcels each team counts.',
            '<strong>Predict</strong> which of P08 to P12 the teams treat differently.',
            '<strong>Run</strong> <code>python review_lab.py</code> and compare sections 1 and 2 with your prediction.',
            '<strong>Explain P10</strong>: which two dates does its delivery time fall on?',
            '<strong>Use section 3</strong> to list who must agree before finance\'s rule changes.',
            '<strong>Run the tests</strong> with <code>python -m unittest test_estate.py</code>. Then change the agreed definition to '
            'leave out undelivered parcels and see which test objects.',
        ],
        'code': [
            tested('estate.py: the estate, three rules and the lineage', 'estate_review/estate.py'),
            tested('review_lab.py', 'estate_review/review_lab.py', 'estate_review/review_lab'),
            tested('test_estate.py', 'estate_review/test_estate.py'),
        ],
        'verify': ul('Operations 6 of 11, customer service 8 of 12, finance 8 of 11.',
                     'Exactly four parcels are treated differently: P08, P09, P10 and P11.',
                     'fin.on_time reaches customer invoices.', 'The agreed rule gives 7 of 12.'),
        'extend': ul('Add a fourth team whose rule uses the original promise, and find which parcel separates it from the agreed rule.',
                     'Publish the agreed metric as a view with its definition in a comment, and repoint two consumers in LINEAGE.'),
    },
    'scenarios': [
        {'id': 'sc-three-numbers', 'title': 'Three numbers in one board meeting', 'industry': 'Logistics', 'kind': 'Shared definition',
         'context': 'A new customer contract included penalties for late parcels.',
         'architecture': 'One raw scan table, three team-owned reporting pipelines.', 'volume': 'Illustrative: 400,000 parcels a day.',
         'problem': 'The board saw three on-time rates in one pack.',
         'symptoms': ul('All pipelines green.', 'Teams "correcting" each other\'s reports by hand.'),
         'impact': 'The contract could not be signed until the penalty base was agreed.',
         'investigation': ol('Compared the rules, not the totals.', 'Listed the parcels that each rule treats differently.',
                             'Traced what each version feeds.'),
         'root_cause': 'Four business choices were made separately by three teams, and nobody owned the decision between them.',
         'mitigation': 'Labelled each chart with its rule.',
         'solution': 'One definition with a named owner in operations, published once and used by all three teams.',
         'steps': ol('Workshop the four disputed cases with real parcels.', 'Write the decision down.',
                     'Publish the metric as one governed table.', 'Move consumers, invoices last and with a parallel run.'),
         'code': tested('The rules side by side', 'estate_review/estate.py'),
         'alternatives': ul('Keep several metrics with different names, such as "first attempt on time".'),
         'tradeoffs': 'A single definition fits no team perfectly, and history has to be restated or marked.',
         'validation': 'Every booked parcel appears exactly once in the metric.',
         'monitoring': 'Alert when a new table computes on-time delivery without reading the governed one.',
         'interview': '"The pipelines were right. The decision between them was missing, so I found the four cases that caused it."'},
        {'id': 'sc-ivory', 'title': 'A target architecture nobody built', 'industry': 'Insurance', 'kind': 'Ways of working',
         'context': 'An architect spent four months on a target design.', 'architecture': 'Legacy warehouse with about 300 jobs.',
         'volume': 'Illustrative.', 'problem': 'Delivery teams ignored the design.',
         'symptoms': ul('New pipelines followed none of it.', 'The document was last opened in the week it was published.'),
         'impact': 'Two teams built overlapping customer tables.',
         'investigation': ol('Asked three teams what stopped them.', 'Tried to build one pipeline using only the document.'),
         'root_cause': 'The design answered questions the teams did not have, and left out naming, keys and ownership, which they needed daily.',
         'mitigation': 'Held weekly design clinics.',
         'solution': 'Replaced the document with a few decisions, a working example pipeline, and a review at design time.',
         'steps': ol('Collect the teams\' ten most frequent questions.', 'Answer each in one page.', 'Build one real pipeline to the rules.'),
         'code': snippet('A decision small enough to use', '''Decision: every silver table has one natural key, enforced by a uniqueness test.
Owner: data architect      Applies to: new tables now, existing tables when next changed
Why: duplicate customers reached invoices twice this year
Example: silver.parcels in the template repository''', 'text'),
         'alternatives': ul('Place the architect inside one delivery team for a quarter.'),
         'tradeoffs': 'Less polish and a smaller picture at first.', 'validation': 'A new engineer builds a compliant table without help.',
         'monitoring': 'Share of new tables that pass the checks.',
         'interview': '"If a team cannot use it on Monday, it is not finished."'},
        {'id': 'sc-bottleneck', 'title': 'Every decision waited for one person', 'industry': 'Retail', 'kind': 'Decision rights',
         'context': 'A growing platform with a single architect.', 'architecture': 'Cloud warehouse, nine teams.', 'volume': 'Illustrative.',
         'problem': 'Design reviews had a three-week queue.', 'symptoms': ul('Teams started work before approval.'),
         'impact': 'Slow delivery, and approvals that meant nothing.',
         'investigation': ol('Classified a quarter\'s reviews by teams affected and effort to reverse.'),
         'root_cause': 'Local, easily reversed choices were going through the same review as shared ones.',
         'mitigation': 'Cleared the queue by approving reversible, single-team items in bulk.',
         'solution': 'A written routing rule: teams decide local matters within published standards; shared or costly choices come to review.',
         'steps': ol('Agree the two questions and their thresholds.', 'Publish examples at each level.', 'Review the rule each quarter.'),
         'code': snippet('The routing rule', '''if breaks_a_principle or (teams > 3 and weeks_to_reverse > 12):
    return 'architecture board'
if teams > 1 or weeks_to_reverse > 4:
    return 'data architect, with the teams'
return 'the team itself\'''', 'python'),
         'alternatives': ul('Hire more architects and keep the process.'), 'tradeoffs': 'Some local decisions will be poor. They are cheap to reverse.',
         'validation': 'Sample local decisions each quarter: how many should have been escalated?',
         'monitoring': 'Review queue length and the share of work started early.',
         'interview': '"I measured what was in the queue. Most of it did not need me."'},
    ],
    'questions': [
        Q(1, 'E', 'roles', 'Conceptual', 'What makes a decision architectural?', 'Two properties.',
          'It affects several teams or systems, or it is costly to reverse.', 'Those are the decisions that need a wider view.',
          'Some teams also include anything that breaks a stated principle.', 'Treating every technical choice as architecture.',
          'Wide effect or costly to reverse.'),
        Q(2, 'E', 'roles', 'Multiple choice', 'A team needs one definition of "active customer" shared by five products. Who leads?',
          'Data across solutions.', 'The data architect, working with the business owner.', 'It is a data definition that crosses solutions.',
          'In a small company a lead engineer may do this.', 'Choosing by seniority.', 'Scope decides who leads.',
          options=['The data engineer who builds the table', 'The data architect', 'The solution architect of one product',
                   'The database administrator'], answer=1),
        Q(3, 'E', 'roles', 'Conceptual', 'How does a solution architect\'s scope differ from a data architect\'s?', 'Depth or breadth of data.',
          'A solution architect covers every part of one solution. A data architect covers data across many solutions.',
          'They cross at the data part of a single solution.', 'One person may do both in a small organisation.',
          'Saying that one is senior to the other.', 'One solution in full, or data across all.', '#diagrams'),
        Q(4, 'E', 'lineage', 'Conceptual', 'Why look at lineage before changing a metric?', 'Who is downstream?',
          'It shows everything that will change, including uses nobody mentioned.', 'Stakeholders are found, not guessed.',
          'Query logs, when there is no lineage tool.', 'Asking only the people in the meeting.', 'Lineage is the stakeholder list.', '#lab'),
        Q(5, 'I', 'metric', 'Scenario', 'Two teams report 91% and 94% for the same metric. What do you do first?', 'Rows, not totals.',
          'Compare the two at the lowest grain and list the rows they treat differently. Then name the rule behind each group.',
          'A few groups of rows normally explain the gap.', 'Compare the SQL first if it is short.',
          'Choosing the more plausible number.', 'Explain the gap row by row before choosing.', '#lab'),
        Q(6, 'I', 'sql', 'SQL', 'Tables a(parcel, on_time) and b(parcel, on_time) hold two teams\' results. List parcels treated differently, '
          'including those only one team counts. Your database has no FULL JOIN.', 'Two left joins, or UNION ALL with grouping.',
          "SELECT parcel,\n       max(CASE WHEN src = 'a' THEN on_time END) AS a,\n       max(CASE WHEN src = 'b' THEN on_time END) AS b\n"
          "FROM (SELECT parcel, on_time, 'a' AS src FROM a UNION ALL SELECT parcel, on_time, 'b' FROM b)\nGROUP BY parcel\n"
          "HAVING count(*) < 2 OR min(on_time) <> max(on_time)\nORDER BY parcel;",
          'A parcel with one row is missing from the other team; different min and max means they disagree.', 'FULL OUTER JOIN where supported.',
          'An inner join, which hides the parcels that one team leaves out.', 'Missing rows are disagreements too.', '#lab',
          output='For operations and customer service in the lab: P08 (NULL, 1) and P09 (0, 1).'),
        Q(7, 'I', 'timezone', 'Debugging', 'A parcel delivered at 23:20 UTC on 1 July counts as on time for finance and late for operations. Why?',
          'Which day is it at the depot?', 'At the depot (UTC+1) it is already 2 July. Finance takes the UTC date, operations the local date.',
          '"Day" is a business term that needs a time zone.', 'Store UTC and the depot\'s zone, and derive the local day once.',
          'Storing only local times.', 'Every daily metric needs a named time zone.', '#lab'),
        Q(8, 'I', 'ownership', 'Scenario', 'The teams agree on a definition. What else must be settled before you publish it?', 'After the meeting.',
          'A named owner, where it is published, how changes are proposed, how history is treated, and when old versions are switched off.',
          'Without those, the old versions come back.', 'A data contract can hold all of them.', 'Stopping at agreement in a meeting.',
          'A definition needs an owner and an end date for its rivals.', '#scenarios'),
        Q(9, 'A', 'decision', 'Scenario', 'A team wants to switch its internal file format from CSV to Parquet. Nobody else reads the files. Who decides?',
          'Teams affected, time to reverse.', 'The team, as long as it stays inside published standards.',
          'One team is affected and it can be undone quickly.', 'Record it if it later becomes a shared interface.',
          'Sending it to a board because it sounds technical.', 'Keep decisions at the lowest safe level.', '#lab'),
        Q(10, 'A', 'influence', 'Open-ended', 'A senior manager rejects your recommendation in favour of the number they prefer. How do you respond?',
          'Evidence and consequences.', 'Show the specific cases and what each choice does to them, state the cost of each option, ask for the '
          'decision and record it with its owner.', 'The business owns the definition; you own making the consequences clear.',
          'Offer two named metrics if both are needed.', 'Arguing about which number is correct.',
          'Make the consequence visible, then record the decision.', '#scenarios'),
        Q(11, 'A', 'coding', 'Coding', 'Write a function that returns everything downstream of a node from a list of (input, output) edges. The graph '
          'may contain a cycle.', 'Remember what you have seen.',
          'def downstream(node, edges):\n    seen, queue = [], [node]\n    while queue:\n        n = queue.pop(0)\n        for a, b in edges:\n'
          '            if a == n and b not in seen:\n                seen.append(b)\n                queue.append(b)\n    return seen',
          'Checking "seen" before adding stops a cycle from looping for ever.', 'A recursive CTE over an edge table.',
          'Returning only direct children.', 'Breadth-first search with a visited list.', '#lab',
          output="downstream('fin.on_time') returns ['fin.penalties', 'customer invoices']."),
        Q(12, 'A', 'review', 'Debugging', 'After the agreed metric went live, the total still differs from invoices. Where do you look?',
          'Is everyone using it?', 'Check the lineage for consumers that still read the old version, then time of refresh, then filters added on top.',
          'Most remaining gaps are consumers that never moved.', 'Compare at parcel level again.', 'Reopening the definition.',
          'Check adoption before you doubt the definition.', '#diagrams'),
        Q(13, 'X', 'operating', 'Architecture design', 'Design decision rights for a company with 12 data teams and two data architects.', 'Where must two people not be?',
          'Standards that can be checked automatically; teams decide inside them; a small weekly forum for shared definitions; a board only for '
          'costly or principle-breaking choices; a public decision log.', 'Two people cannot review everything, so most control must be built in.',
          'Federated architects inside domains.', 'Mandatory review of every design.', 'Automate the standard, review the exception.', '#scenarios'),
        Q(14, 'X', 'strategy', 'Open-ended', 'You join as the first data architect. What do you do in the first 90 days?', 'Evidence before design.',
          'Map the estate from run logs and query history, find the most costly disagreements, fix one visible problem with the teams, and '
          'publish a short list of decisions and a routing rule.', 'An early, visible result earns the right to set standards.',
          'Start with cost or a compliance deadline if that is the pressing issue.', 'Opening with a target architecture.',
          'Learn the estate, fix one thing, then set rules.', '#concepts'),
        Q(15, 'X', 'career', 'Open-ended', 'What distinguishes a senior data architect from a data architect?', 'The quality of the question they are given.',
          'They handle problems that are not yet defined, weigh options beyond data, and raise the decision quality of other people.',
          'Scope and uncertainty grow, rather than technical difficulty.', 'Some companies also expect people management.',
          'Counting years or certificates.', 'Less certainty, wider effect, more decisions made by others.', '#concepts'),
    ],
    'mistakes': [
        M('Designing before reviewing', 'A clean target is more fun than a messy estate.', 'Teams say it does not fit their case.',
          'Start from run logs, queries and disagreements.', 'A true greenfield with no existing data, which is rare.'),
        M('Settling a metric by its total', 'One number looks more sensible.', 'The argument returns next quarter.',
          'List the rows that differ and decide each case.', 'None.'),
        M('Reviewing everything', 'It feels safe.', 'A long queue, and work that starts before approval.', 'A routing rule and automated standards.',
          'Regulated changes that must always be reviewed.'),
        M('Reading roles as ranks', 'Titles look like a ladder.', 'Conflicts over who may decide.', 'Agree scope and decision rights by name.',
          'Small companies, where one person holds several roles.')],
    'decision': {'intro': 'Who should lead this decision?', 'rows': [
        ('One team, easy to undo', 'The team itself', 'Review would cost more than a mistake.'),
        ('A definition shared by several teams', 'Data architect with a business owner', 'It crosses solutions.'),
        ('All parts of one product', 'Solution architect', 'Data is one part among several.'),
        ('Which change to fund, and in what order', 'Enterprise architect', 'It concerns the whole portfolio.'),
        ('Many teams, months to reverse', 'Architecture board', 'The cost of being wrong is shared.')]},
    'assessment': {
        'quiz': [
            Z('Roles', 'What mainly separates a data architect from a solution architect?', ['The scope: data across solutions, or all of one solution',
              'Seniority and pay', 'Whether they can write SQL', 'Which cloud they use'], 'Compare scopes, not ranks.'),
            Z('Metrics', 'In the lab, how many of the 12 parcels caused three different on-time rates?', ['Four', 'All twelve', 'One', 'Eight'],
              'P08, P09, P10 and P11.'),
            Z('Lineage', 'Why is the finance definition the riskiest to change?', ['It feeds penalties and customer invoices', 'It has the highest value',
              'It uses the most SQL', 'It was written last'], 'Follow the dependency graph.'),
            Z('Decisions', 'Which two questions route most decisions?', ['How many teams, and how long to reverse?', 'Which tool, and which vendor?',
              'Who asked, and how urgent?', 'How old is the system, and who built it?'], 'Width of effect and cost of reversal.'),
            Z('Evidence', 'A parcel that only one team counts is:', ['A disagreement to explain', 'An error to delete', 'Not relevant to the comparison',
              'Always late'], 'Missing rows change the denominator.'),
            Z('Influence', 'The most useful input to a disputed definition is:', ['Real cases and what each option does to them',
              'A longer document', 'An industry average', 'A vote without examples'], 'People decide better on cases.')],
        'assignment': '<p>Choose a metric that two teams or two reports in your work or study calculate differently (or invent two rules for a public '
                      'dataset). Write one page: the two rules in plain words, the rows that differ, what each version feeds, the decision you '
                      'recommend and who should make it. Include SQL that another person can run.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: row-level explanation 4, downstream impact 2, decision and owner 3, clarity 1. '
                   'Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Scope separates architect roles.', 'Compare, explain, trace, decide.', 'Missing rows are disagreements.',
                  'Lineage is the stakeholder list.', 'Decide at the lowest safe level.'],
        'terms': [('Data architect', 'Decides how data is defined, structured and shared across teams.'),
                  ('Solution architect', 'Designs one solution end to end.'), ('Enterprise architect', 'Links strategy to the portfolio of change.'),
                  ('Decision rights', 'Who may decide what.'), ('SFIA', 'A framework of digital skills and responsibility levels.')],
        'configs': [('Teams affected', 'more than 1', 'Move the decision from the team to the architect (Larkfield\'s rule)'),
                    ('Weeks to reverse', 'more than 4', 'The same, for costly changes'),
                    ('Breaks a principle', 'yes', 'Goes to the board whatever its size')],
        'practices': ['Review from run logs and queries, not interviews alone.', 'Give every shared definition an owner.',
                      'Keep a public decision log.'],
        'talking': ['Every pipeline was green and the metric was still wrong.', 'Scope, not rank.',
                    'If a team cannot use it on Monday, it is not finished.']},
    'references': [
        {'title': 'SFIA 9: Data modelling and design', 'url': 'https://sfia-online.org/en/sfia-9/skills/data-modelling-and-design',
         'version': '9', 'note': 'Skill description and responsibility levels 2 to 5.'},
        {'title': 'SFIA 9: Solution architecture', 'url': 'https://sfia-online.org/en/sfia-9/skills/solution-architecture',
         'version': '9', 'note': 'Responsibility levels 4 to 6.'},
        {'title': 'SFIA 9: Enterprise and business architecture',
         'url': 'https://sfia-online.org/en/sfia-9/skills/enterprise-and-business-architecture', 'version': '9',
         'note': 'Responsibility levels 5 to 7.'},
        {'title': 'DAMA Data Management Body of Knowledge', 'url': 'https://dama.org/learning-resources/dama-data-management-body-of-knowledge-dmbok/',
         'version': 'current', 'note': 'Data architecture as a discipline within data management.'}],
}
