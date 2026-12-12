"""Chapter: gap analysis, roadmaps and transition architectures (Module 6).

Original explanations, examples and diagrams. Tested code: tools/course_code/data_gaps. Northmoor Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'gap-analysis-roadmaps',
    'title': 'Gap Analysis, Roadmaps and Transition Architectures',
    'description': 'Measure data gaps in the running system, turn them into a roadmap that respects people and order, and find the gap '
                   'that only time can close.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'TOGAF Standard, 10th Edition. Lab: Python 3.10 with SQLite (standard library only).',
    'lab_minutes': 50,
    'prerequisites': ['The TOGAF ADM chapter, whose lab builds a gap matrix of building blocks, and Phases D and E (this module).'],
    'objectives': [
        'Measure gaps in the data itself: missing, type, quality and history.',
        'Recognise history as a gap that cannot be closed by working faster.',
        'Calculate a roadmap with limited teams, not only with arrows.',
        'Find out which delays matter and which do not.',
        'Describe transition architectures as states that can run.',
    ],
    'why': '<p>A workshop at Northmoor listed eleven gaps. None of them was wrong, and none would have stopped the project. The one that did was found by a query: two in six customer keys were empty. People describe the system they believe they have. Data shows the one they really have.</p>'
           '<p>The second surprise was the calendar. The roadmap had arrows in the right order, but one team stood in three places at the same time. This chapter measures the gaps, schedules the work with real teams, and then finds an order that reaches the liquidity report two weeks earlier without any extra people.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Programme Manager', 'Lead Data Engineer'],
    'outcomes': ['A gap list with evidence.', 'A roadmap that respects teams and order.', 'Transition states that each deliver something.'],
    'concepts': {
        'simple': ul(
            '<strong>Baseline</strong>: what runs today. <strong>Target</strong>: what should run later.',
            '<strong>Gap</strong>: the difference, in either direction. Something is missing, something has to change, or something should go away.',
            '<strong>Data gap</strong>: the data for the target is absent, wrong, incomplete, too coarse or has no history.',
            '<strong>Roadmap</strong>: the work packages on a time line, with their order and their results.',
            '<strong>Transition architecture</strong>: a state in between that really runs.',
            '<strong>Critical item</strong>: work whose delay delays the end.'),
        'intermediate': '''
<p><strong>Measure before you discuss.</strong> Write the target as a list of attributes with rules: type, empty values allowed, unique, history needed. Then let a query compare. In the lab, six target attributes and six old rows give seven findings, each with evidence such as "2 of 6 rows empty".</p>
<p><strong>Look in both directions.</strong> The old table has a FAXNO column with no target. It is nearly empty, so the decision is easy, but it has to be made. A gap list that only contains new things forgets what must be switched off.</p>
<p><strong>A roadmap needs three inputs</strong> for each item: effort, what must come first, and who does it. Leave out the third and the plan looks good. With unlimited people the lab finishes in week 16, and with one item per team in week 18.</p>''',
        'advanced': '''
<p><strong>History is a special gap.</strong> The old table is overwritten every night. If the risk model needs a year of history, nothing in the world can produce it faster than a year. Started first, it is available in week 54. Started after the reports, in week 70. So two weeks of work that nobody asked for yet belong at the very beginning.</p>
<p><strong>Order within a team matters.</strong> The accounts team has two repairs: customer keys (6 weeks) and account keys (3 weeks). The liquidity report waits only for the account keys. Doing the short one first brings the report from week 13 to week 11, and everything from week 18 to week 16, the same as with unlimited people.</p>
<p><strong>Delays do not travel evenly.</strong> In the original plan, three extra weeks for the risk class feed do not touch the liquidity report at all. Three extra weeks for a key repair move it by seven. The report's inputs are then late, the platform team starts the credit report, and liquidity has to wait until that is finished.</p>
<p><strong>That is a rule you can change.</strong> The lab's teams take whatever is ready first. You might prefer to wait for the more important item. Either way, decide it in advance.</p>''',
        'architect': '''
<p><strong>Describe transitions as states, not as dates.</strong> For each one: what runs, what is still old, which temporary feeds exist, who supports it and what the business can do now. "Week 7: history is kept, account keys are unique, the new account model runs" is a state. "40% complete" is not.</p>
<p><strong>Show uncertainty honestly.</strong> The near future in weeks, the next half year in months, and the rest in order only. A roadmap with exact dates for the third year says more about the tool than about the plan.</p>
<p><strong>Use the roadmap to decide, then again to learn.</strong> Recalculate it when an item ends. If the same kind of item is always late, change the estimate and not the people.</p>
<p><strong>Connect every item to a gap and to a purpose.</strong> An item that closes no gap and serves no outcome should leave the roadmap. Some items, like the two reports in the lab, close no data gap but are the reason for the rest.</p>''',
    },
    'diagrams': [
        {'id': 'plan', 'title': 'The same work in a better order',
         'caption': 'From the lab. The accounts team repairs account keys first. The liquidity report finishes in week 11 instead of 13.',
         'svg': '''<svg viewBox="0 0 640 250" role="img" aria-labelledby="rp-t rp-d" class="dg">
<title id="rp-t">Roadmap by team, account keys first</title>
<desc id="rp-d">Platform team: history weeks 0 to 2, account model 2 to 7, liquidity report 7 to 11, credit report 11 to 16. Accounts team: account keys 0 to 3, customer keys 3 to 9. Risk team: risk class feed 7 to 11.</desc>
<g class="dg-txt"><text x="10" y="50">platform</text><text x="10" y="120">accounts</text><text x="10" y="190">risk</text></g>
<g class="dg-box"><rect x="100" y="25" width="64" height="42" rx="2"/><rect x="166" y="25" width="158" height="42" rx="2"/><rect x="460" y="25" width="158" height="42" rx="2"/><rect x="196" y="95" width="190" height="42" rx="2"/><rect x="326" y="165" width="130" height="42" rx="2"/></g><rect class="dg-acc" x="326" y="25" width="132" height="42" rx="2"/><rect class="dg-acc" x="97" y="95" width="98" height="42" rx="2"/>
<g class="dg-txt"><text x="106" y="51">history</text><text x="176" y="51">account model</text><text x="334" y="51">liquidity report</text><text x="470" y="51">credit report</text><text x="102" y="121">account keys</text><text x="206" y="121">customer keys</text><text x="336" y="191">risk class feed</text></g>
<g class="dg-line"><line x1="100" y1="222" x2="625" y2="222"/></g><g class="dg-mut"><text x="97" y="241">0</text><text x="318" y="241">7</text><text x="448" y="241">11</text><text x="606" y="241">16</text><text x="30" y="241">week</text></g></svg>'''},
        {'id': 'kinds', 'title': 'Four kinds of data gap, and how each is closed',
         'caption': 'The last kind cannot be closed by adding people. Start it first.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="kg-t kg-d" class="dg">
<title id="kg-t">Kinds of data gap</title>
<desc id="kg-d">Missing: risk class has no column, find or create a source. Type: balance is text, convert and reject. Quality: 2 of 6 customer keys are empty, repair at the source. History: only today is kept, start now and wait.</desc>
<g class="dg-box"><rect x="10" y="20" width="145" height="110" rx="4"/><rect x="168" y="20" width="145" height="110" rx="4"/><rect x="326" y="20" width="145" height="110" rx="4"/></g><rect class="dg-warn" x="484" y="20" width="146" height="110" rx="4"/>
<g class="dg-txt"><text x="20" y="44">missing</text><text x="178" y="44">type</text><text x="336" y="44">quality</text><text x="494" y="44">history</text></g>
<g class="dg-mut"><text x="20" y="68">risk class</text><text x="20" y="112">find a source</text><text x="178" y="68">balance as text</text><text x="178" y="112">convert, reject</text><text x="336" y="68">2 of 6 keys empty</text><text x="336" y="112">repair at source</text><text x="494" y="68">only today is kept</text><text x="494" y="112">start now and wait</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Measure data gaps, schedule the work with real teams, and improve the order.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> the six rows in <code>gaps.py</code> and write down every problem you see. Then run <code>python gaps_lab.py</code>. What did you miss, and what did the query miss?',
            '<strong>Teach it a new kind</strong>: status \'7\' is not a known code. Add allowed values to the target.',
            '<strong>Draw the plan</strong> "one item per team" on paper. Where does each team wait?',
            '<strong>Explain the +7</strong> in section 3 from your drawing.',
            '<strong>Find another improvement</strong>: one item may move to another team. Which one would you choose, and what does it bring?',
            '<strong>Describe week 7</strong> of the better plan as a transition architecture in five lines.',
        ],
        'code': [
            tested('gaps.py: gaps measured in the data', 'data_gaps/gaps.py'),
            tested('roadmap.py: a schedule with teams and order', 'data_gaps/roadmap.py'),
            tested('gaps_lab.py', 'data_gaps/gaps_lab.py', 'data_gaps/gaps_lab'),
            tested('test_gaps.py', 'data_gaps/test_gaps.py'),
        ],
        'verify': ul('Seven findings, and none for currency.', 'Week 16 with unlimited people, and 18 with one item per team.', 'Account keys first: liquidity in week 11 and everything in week 16.', 'A year of history in week 54 or 70.'),
        'extend': ul('Give each item a low and a high estimate, and simulate the finishing week 1,000 times with a fixed seed.', 'Run the gap check on a copy of a real table, against the rules of its consumer.'),
    },
    'scenarios': [
        {'id': 'sc-history', 'title': 'The year that nobody had', 'industry': 'Insurance', 'kind': 'History gap', 'context': 'A pricing model needed three years of customer risk classes.', 'architecture': 'Nightly overwritten tables and monthly backups.', 'volume': 'Illustrative.', 'problem': 'The gap was found in month ten of the project.', 'symptoms': ul('The target model said "history: yes".', 'Nobody had asked since when.'),
         'impact': 'The model was delayed by a year.', 'investigation': ol('Looked at what was kept, for how long.', 'Tested whether backups could be read.'), 'root_cause': 'The gap analysis compared columns and not time.', 'mitigation': 'Rebuilt month-end states from 14 readable backups.', 'solution': 'History is now its own question in each gap analysis. Change capture starts in the first weeks for every table that may need it.',
         'steps': ol('Ask which history is needed, and why.', 'Check what exists.', 'Start keeping it now.', 'Say from which day it is complete.'), 'code': snippet('Since when is the history complete?', '''SELECT account_key, min(valid_from) AS history_starts
FROM account_status_history
GROUP BY account_key
HAVING min(valid_from) > :needed_from;'''),
         'alternatives': ul('Buy or borrow comparable data for the first version.'), 'tradeoffs': 'Storage for data that may not be used. It is usually cheap.', 'validation': 'Rebuild a past month end and compare it with a printed report.', 'monitoring': 'Tables that are overwritten and have a consumer who needs the past.', 'interview': '"Every other gap could be closed with effort. That one only with time."'},
        {'id': 'sc-one-team', 'title': 'One team in three places', 'industry': 'Public sector', 'kind': 'Roadmap', 'context': 'A roadmap with 30 items had been approved.', 'architecture': 'Three delivery teams and one platform team.', 'volume': 'Illustrative.', 'problem': 'After three months, all items were late.', 'symptoms': ul('The platform team appeared in 14 items.', 'Each item was planned as if it were the only one.'),
         'impact': 'The approved date was lost, and so was trust.', 'investigation': ol('Added up the weeks for each team.', 'Scheduled again with one item at a time.'), 'root_cause': 'Dependencies between items had been planned, but not the people.', 'mitigation': 'Stopped eight items.', 'solution': 'The roadmap is calculated from effort, order and teams. The platform team does only what nobody else can do.',
         'steps': ol('Name one team for each item.', 'Calculate.', 'Move work away from the bottleneck.', 'Recalculate after each finished item.'), 'code': tested('Scheduling with teams', 'data_gaps/roadmap.py'), 'alternatives': ul('A fixed share of the platform team for each delivery team.'), 'tradeoffs': 'Fewer things are running at once, which can look like less progress.',
         'validation': 'Compare the calculated end with the last three real projects.', 'monitoring': 'Weeks of work waiting for each team.', 'interview': '"The arrows were right. The same five people were on fourteen of them."'},
        {'id': 'sc-percent', 'title': 'Eighty percent complete, and nothing to use', 'industry': 'Energy', 'kind': 'Transition architecture', 'context': 'A programme reported progress in percent.', 'architecture': 'Meter data platform.', 'volume': 'Illustrative.', 'problem': 'When the budget was cut, there was nothing that could run.', 'symptoms': ul('Ten half-finished parts.'), 'impact': 'Most of the spending had to be written off.',
         'investigation': ol('Asked what could be used if work stopped today.'), 'root_cause': 'Phases were defined by date and effort, not by a working state.', 'mitigation': 'Finished one region with the remaining money.', 'solution': 'Every transition is written as a state with users, support and an exit test. The programme may be stopped after each.',
         'steps': ol('Write the state.', 'Name its users.', 'Define its exit test.', 'Only then plan the items.'), 'code': snippet('A transition architecture in five lines', '''State 1 (week 11)
Runs       history, account model, liquidity report on the new platform
Still old  credit report, fed from the new account model
Usable     treasury has the liquidity report by 07:00, without manual corrections
Exit test  5 clean days in a row; support handed over; old report has an end date''', 'text'),
         'alternatives': ul('Smaller, complete releases for each region.'), 'tradeoffs': 'Finishing a state takes effort that a later state will partly replace.', 'validation': 'Ask the users, not the team, whether the state is reached.', 'monitoring': 'States reached and the items in progress.', 'interview': '"I asked what we would have if we stopped today. The room went quiet."'},
    ],
    'questions': [
        Q(1, 'E', 'gap', 'Conceptual', 'What is a gap in an architecture?', 'Both directions.', 'A difference between baseline and target: something to add, to change or to remove.', 'Work comes from gaps, and things to remove are work too.', 'Parts that stay the same are listed as retained.', 'Listing only new things.', 'Add, change, remove.'),
        Q(2, 'E', 'kinds', 'Multiple choice', 'Which data gap cannot be closed faster by adding people?', 'Time.', 'Missing history.', 'A year of history takes a year to collect.', 'Old backups may help for part of it.', 'Planning it at the end.', 'Start history first.', '#diagrams',
          options=['Wrong data type', 'Missing history', 'Empty keys', 'A missing column'], answer=1),
        Q(3, 'E', 'transition', 'Conceptual', 'What makes a state a transition architecture?', 'Could you stop there?', 'It runs, it is supported, it has users, and one can describe what is new and what is still old.', 'It must be possible to live with it for a while.', 'None needed.', 'Calling a percentage or a date a state.', 'A place where you could stop.'),
        Q(4, 'E', 'inputs', 'Conceptual', 'Which three facts about each item does a realistic roadmap need?', 'How long, after what, by whom?', 'Effort, what must be finished first, and the team that does it.', 'Without the team, the plan assumes unlimited people.', 'A range for the effort.', 'Arrows only.', 'Effort, order, people.', '#concepts'),
        Q(5, 'I', 'sql', 'SQL', 'Table old_account(ACCOUNT, CUSTOMER). Return in one row: rows, rows without a customer, and how many account numbers are repeated.', 'count differs from count distinct.', 'SELECT count(*) AS total,\n       sum(CASE WHEN CUSTOMER IS NULL THEN 1 ELSE 0 END) AS without_customer,\n       count(ACCOUNT) - count(DISTINCT ACCOUNT) AS repeated\nFROM old_account;',
          'Three gaps in one read of the table.', 'A profiling tool.', 'count(CUSTOMER) used as the number of rows.', 'Evidence for the gap list.', '#lab', output='For the lab data: 6, 2, 1.'),
        Q(6, 'I', 'coding', 'Coding', 'items maps a name to (weeks, list of predecessors). Return the earliest finishing week of everything, with unlimited people.', 'Latest end among the predecessors.', "def finish(items):\n    end = {}\n    def week(name):\n        if name not in end:\n            weeks, before = items[name]\n            end[name] = weeks + max((week(b) for b in before), default=0)\n        return end[name]\n    return max(week(n) for n in items)",
          'It is a lower limit. Real teams can only be slower.', 'Add a check for circles.', 'Adding up all weeks.', 'Order gives the lower limit, people the real one.', '#lab', output="finish({'a': (2, []), 'b': (5, ['a']), 'c': (6, [])}) returns 7."),
        Q(7, 'I', 'order', 'Scenario', 'One team has two repairs, of three and six weeks. The most important report waits only for the short one. What do you do first?', 'What does the outcome wait for?', 'The short one. In the lab it brings the report two weeks forward, and the end as well, with the same people.', 'Order inside a team is free improvement.', 'Check what the other '
          'report loses.', 'Starting with the largest item.', 'Do first what the outcome is waiting for.', '#lab'),
        Q(8, 'I', 'both', 'Debugging', 'A gap analysis contains 25 new and 10 changed blocks, and none to remove. What do you suspect?', 'What becomes of the old?', 'Nobody asked what will be switched off. List baseline parts without a target, and decide for each: remove, keep or replace. Otherwise the old costs stay.', 'The business case usually counts on '
          'removals.', 'Compare with the list of systems that are billed today.', 'Accepting it because the target is complete.', 'Savings come from removals.', '#concepts'),
        Q(9, 'A', 'slip', 'Scenario', 'A three-week delay of one repair moves the liquidity report by seven weeks. How can that happen, and what can you do?', 'Who takes the next item?', 'The platform team did not wait. It started the credit report, which takes five weeks, and the liquidity report had to wait for it. Decide the priority in advance: wait up to some weeks for the more important '
          'item, or split the credit work.', 'Delays grow where teams switch to long items.', 'Find useful small work for the gap.', 'Blaming the repair team for seven weeks.', 'Delays grow through priorities, so decide them early.', '#lab'),
        Q(10, 'A', 'bottleneck', 'Scenario', 'The platform team appears in four of seven items. How do you shorten the roadmap without hiring?', 'What can only they do?', 'Move work that others can do, such as a report built on the finished account model, to the team that needs it. Let the platform team review and support. Recalculate, as another team may now be the limit.', 'Only the '
          'bottleneck decides the end.', 'Reduce the scope of its items.', 'Starting more items in parallel.', 'Take work off the bottleneck.', '#concepts'),
        Q(11, 'A', 'measure', 'Architecture design', 'How would you run a gap analysis for a target table with 60 attributes and three sources?', 'Rules, queries, owners.', 'Write rules per attribute (type, empty, unique, allowed values, history, freshness). Profile each source against them, store results with date and evidence, and give each gap an owner and a decision: repair, convert, reject, '
          'accept or find another source. Repeat it weekly.', 'The list shows progress by itself.', 'Start with attributes used by the first outcome.', 'One workshop and a spreadsheet.', 'Rules once, measured again and again.', '#lab'),
        Q(12, 'A', 'uncertain', 'Scenario', 'The board wants exact dates for three years. What do you present?', 'How much do you know?', 'Weeks for the next quarter, months for the next half year, and only the order after that, each with its conditions and the date of the next update. Say which facts would change the plan.', 'Exact dates for unknown work create false '
          'safety.', 'A range with a probability for the main result.', 'Inventing dates to please the board.', 'Precision should fall with distance.', '#concepts'),
        Q(13, 'X', 'stop', 'Architecture design', 'The budget may be cut by half in month six. How do you shape the roadmap now?', 'Useful stops.', 'Put states with a real result early, start cheap work with long waiting times (history) first, keep commitments such as licences short, and plan an exit for temporary feeds at each state. Show the board what each stop would leave behind.',
          'A plan that can be stopped is worth more than one that cannot.', 'Two versions, with and without the cut.', 'Building foundations for six months.', 'Each state must be a good place to stop.', '#scenarios'),
        Q(14, 'X', 'limits', 'Open-ended', 'Which assumptions does the lab\'s schedule make, and which would worry you most in practice?', 'What is fixed?', 'Fixed effort, one item per team at a time, no learning, no holidays, free hand-overs, and teams taking the next item that is ready. Most worrying are the fixed estimates and the free hand-overs, because delays '
          'often come from waiting between teams.', 'A simple model is useful if you know what it ignores.', 'Simulate ranges.', 'Presenting the result as a promise.', 'Know what the model leaves out.', '#concepts'),
        Q(15, 'X', 'quality', 'Open-ended', 'Two of six customer keys are empty. Should the project wait until the source is repaired?', 'What depends on it?', 'Ask which outcome needs the key. The liquidity report does not, so it can continue. The credit report does. Repair at the source, count empty keys daily, and agree with the owner how incomplete rows are shown until then.',
          'A gap blocks only the outcomes that use it.', 'A temporary match on other attributes, marked as uncertain.', 'Stopping everything, or ignoring it.', 'Tie each gap to the outcome it blocks.', '#lab'),
    ],
    'mistakes': [
        M('Gaps from memory', 'Workshops are quick.', 'Surprises in the first load.', 'Measure against written rules.', 'A first sketch before access to the data.'),
        M('Forgetting history', 'Columns are what people see.', 'A model without a past.', 'Ask for time, and start early.', 'Uses that need only the current state.'),
        M('A roadmap without people', 'The tool draws arrows.', 'One team in three places.', 'Schedule by team.', 'A rough order for distant years.'),
        M('Progress in percent', 'It fits into one cell.', 'Nothing usable when work stops.', 'States with users and an exit test.', 'None.')],
    'decision': {'intro': 'How should a gap be closed?', 'rows': [
        ('Attribute has no source', 'Find, buy or create one, or drop the need', 'A decision of the owner.'),
        ('Wrong type or code', 'Convert, and reject what does not fit', 'Counted by reason.'),
        ('Empty or repeated keys', 'Repair at the source', 'Show the number daily.'),
        ('No history', 'Keep it from today', 'Waiting cannot be shortened.'),
        ('Old part without a target', 'Remove, with a date', 'This is where savings are.')]},
    'assessment': {
        'quiz': [
            Z('Evidence', 'What was the evidence for the quality gap of customer_key?', ['2 of 6 rows were empty', 'A remark in a workshop', 'A wrong type', 'It was not in the target'], 'Measured by a query.'),
            Z('History', 'When is a year of history available if it starts first?', ['Week 54', 'Week 16', 'Week 70', 'Week 52'], 'Two weeks of work, then 52 weeks of waiting.'),
            Z('Teams', 'How much later did the plan end with one item per team?', ['2 weeks', '7 weeks', 'Not at all', '16 weeks'], 'Week 18 instead of 16.'),
            Z('Order', 'What brought the liquidity report forward to week 11?', ['Repairing account keys first', 'More people', 'Leaving out the credit report', 'Shorter estimates'], 'Only the order was changed.'),
            Z('No target', 'What does FAXNO stand for in the gap list?', ['An old column somebody must decide about', 'A missing attribute', 'A wrong type', 'A history gap'], 'Gaps go in both directions.'),
            Z('Transition', 'Which is a good description of a transition state?', ['What runs, what is old, who uses it, and its exit test', '"80% complete"', '"End of quarter two"', '"Phase 2"'], 'A state must be able to run.')],
        'assignment': '<p>Write target rules for at least eight attributes of a data set you can access, and measure the gaps. Turn them into at least six work items with effort, order and one of two or more teams. Calculate the schedule with and without team limits, find one better order, and describe the first transition '
                      'state with its exit test.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: rules and measured gaps 3, schedule with teams 3, improved order with explanation 2, transition state 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Measure gaps, do not collect opinions.', 'Gaps go in both directions.', 'Start history first.', 'Plan people, not only arrows.', 'A transition is a state that runs.'],
        'terms': [('Baseline', 'What runs today.'), ('Target', 'What should run.'), ('Data gap', 'Missing, type, quality or history.'), ('Bottleneck', 'The team that decides the end.'), ('Exit test', 'How you know that a state is reached.')],
        'configs': [('Rule per attribute', 'type, empty, unique, allowed values, history', 'Run weekly'), ('Roadmap item', 'team, effort, predecessors, gaps closed', 'One team each'), ('Detail', 'weeks, then months, then order only', 'Falls with distance')],
        'practices': ['Recalculate after each finished item.', 'Take work off the bottleneck.', 'Ask what remains if you stop today.'],
        'talking': ['Only time could close that gap.', 'The same five people were on fourteen arrows.', 'I asked what we would have if we stopped today.']},
    'references': [
        {'title': 'The TOGAF Standard, 10th Edition (The Open Group)', 'url': 'https://publications.opengroup.org/c220', 'version': '10th Edition', 'note': 'Gap analysis, architecture roadmap and transition architectures. Free registration may be required.'},
        {'title': 'TOGAF Series Guide: Architecture Project Management', 'url': 'https://publications.opengroup.org/g188', 'version': 'G188', 'note': 'Planning and running architecture work.'},
        {'title': 'Patterns of Legacy Displacement (martinfowler.com)', 'url': 'https://martinfowler.com/articles/patterns-legacy-displacement/', 'version': 'online', 'note': 'Designing the states between old and new.'}],
}
