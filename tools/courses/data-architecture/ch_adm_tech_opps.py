"""Chapter: ADM Phases D and E, technology architecture, opportunities and solutions (Module 6).

Original explanations, examples and diagrams. Tested code: tools/course_code/migration_waves. Northmoor Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'adm-technology-opportunities',
    'title': 'ADM in Depth: Phases D and E, Technology Architecture, Opportunities and Solutions',
    'description': 'Choose platform services from workload needs, group gaps into work packages, and compare migration orders by '
                   'temporary feeds and early value.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'TOGAF Standard, 10th Edition. Lab: Python 3.10 (standard library only).',
    'lab_minutes': 45,
    'prerequisites': ['ADM Phases B and C (this module). Architecture states and decision records (Module 5).'],
    'objectives': [
        'Derive technology requirements from workloads, not from product lists.',
        'Separate service needs from the products that could meet them.',
        'Consolidate gaps into work packages that deliver something.',
        'Count the temporary feeds that each migration order creates.',
        'Choose between greenfield, evolutionary and revolutionary change for a given case.',
    ],
    'why': '<p>By Phase D everyone has a favourite platform. By Phase E everyone has a favourite order of work. Both discussions go better with evidence.</p>'
           '<p>The lab gives two small tools. The first compares what three workloads need with what three kinds of service offer, and shows that no single one fits all. The second moves Northmoor\'s ten components in three different orders. All three end at the same target. Moving layer by layer needs seven feed-waves of '
           'temporary plumbing and shows nothing to the business until the end. Moving by outcome needs four, and delivers the liquidity report in the first wave.</p>',
    'roles': ['Data Architect', 'Technology Architect', 'Programme Manager', 'Lead Data Engineer'],
    'outcomes': ['A workload and service comparison.', 'Work packages with a reason to exist.', 'A migration order you can defend with numbers.'],
    'concepts': {
        'simple': ul(
            '<strong>Phase D, Technology Architecture</strong>: the platforms and services that the data and applications need.',
            '<strong>Phase E, Opportunities and Solutions</strong>: combine the gaps from B, C and D, and find the best way to close them.',
            '<strong>Gap</strong>: a difference between the baseline and the target.',
            '<strong>Work package</strong>: a set of actions that closes one or more gaps for a stated purpose.',
            '<strong>Transition architecture</strong>: a working state between the baseline and the target.',
            '<strong>Temporary feed</strong>: a copy of data between the old and the new platform, needed only during the move.'),
        'intermediate': '''
<p><strong>Describe services first.</strong> "SQL at high concurrency with audit history" is a service need. A product is one way to meet it. Phase D works downwards: workloads, required services, standards, then products and their placement. Keep the first two stable, and the last can change.</p>
<p><strong>Compare with minimum levels.</strong> In the lab the finance reports need strong SQL and audit history, fraud signals need data within minutes, and model training needs open formats. Each workload fits exactly one of the three services. A weighted average would have hidden that.</p>
<p><strong>Phase E looks at all gaps together.</strong> The same missing customer key may appear as a business, a data and an application gap. Combined, it is one work package. Also ask which gaps can be closed by something the bank already has, by buying, or by stopping an activity.</p>''',
        'advanced': '''
<p><strong>Every unfinished move needs a bridge.</strong> When a table has moved and a reader has not, data must flow back. When a reader has moved and its source has not, data must flow forward. These feeds must be built, tested, run and removed, and they appear in no target diagram. The lab counts them after every wave.</p>
<p><strong>By layer looks tidy and delays value.</strong> Moving all sources, then all shared tables, then all reports gives 4, 3 and 0 temporary feeds. No report is complete until the end. Moving the reports first gives 3, 4 and 0, and again nothing is complete, because the reports still read old data through feeds.</p>
<p><strong>By outcome is a vertical slice.</strong> The liquidity report moves with everything behind it. Three feeds remain, all from the new side back to what still lives on the old one. Wave 2 adds credit, wave 3 the campaign report. If the budget stops after wave 1, the CFO still has her report.</p>
<p><strong>This is a model.</strong> It counts a feed as one unit, whatever its size, and ignores effort and risk. Use it to compare orders and to start the discussion, then add the real costs.</p>''',
        'architect': '''
<p><strong>Choose the implementation strategy openly.</strong> TOGAF describes three: greenfield (start new), revolutionary (switch at once) and evolutionary (change in steps). Northmoor works in steps overall, with a greenfield platform and a quick switch for very small parts, such as the campaign report.</p>
<p><strong>Look for constraints that are stronger than preference.</strong> A licence that ends in June, a frozen period at year end, one team that knows the Polish system. Record such factors with their effect on the plan. They decide the order more often than architecture does.</p>
<p><strong>Make each transition architecture worth stopping at.</strong> It must run, be supported, have an owner for each temporary feed, and give value that somebody has asked for.</p>
<p><strong>Standards and exceptions meet here.</strong> Phase D should reuse the bank's approved technologies. Where a workload truly needs something new, the comparison in the lab is the reason to attach to the exception. If it fits nothing, question the requirement before you buy.</p>''',
    },
    'diagrams': [
        {'id': 'orders', 'title': 'Three orders, the same target',
         'caption': 'From the lab. Temporary feeds after each wave, and the value of completed reports (out of 15).',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="od-t od-d" class="dg">
<title id="od-t">Temporary feeds and value by wave</title>
<desc id="od-d">By layer: 4 feeds and value 0, 3 feeds and value 0, then 0 feeds and value 15. Reports first: 3 and 0, 4 and 0, 0 and 15. By outcome: 3 feeds and value 8, 1 feed and value 13, 0 feeds and value 15.</desc>
<g class="dg-txt"><text x="160" y="20">after wave 1</text><text x="325" y="20">after wave 2</text><text x="490" y="20">after wave 3</text><text x="10" y="58">by layer</text><text x="10" y="123">reports first</text><text x="10" y="188">by outcome</text></g>
<g class="dg-warn"><rect x="155" y="32" width="145" height="50" rx="4"/><rect x="320" y="32" width="145" height="50" rx="4"/><rect x="155" y="97" width="145" height="50" rx="4"/><rect x="320" y="97" width="145" height="50" rx="4"/></g>
<g class="dg-acc"><rect x="485" y="32" width="145" height="50" rx="4"/><rect x="485" y="97" width="145" height="50" rx="4"/><rect x="155" y="162" width="145" height="50" rx="4"/><rect x="320" y="162" width="145" height="50" rx="4"/><rect x="485" y="162" width="145" height="50" rx="4"/></g>
<g class="dg-txt"><text x="167" y="53">4 feeds</text><text x="332" y="53">3 feeds</text><text x="497" y="53">0 feeds</text><text x="167" y="118">3 feeds</text><text x="332" y="118">4 feeds</text><text x="497" y="118">0 feeds</text><text x="167" y="183">3 feeds</text><text x="332" y="183">1 feed</text><text x="497" y="183">0 feeds</text></g>
<g class="dg-mut"><text x="167" y="72">value 0</text><text x="332" y="72">value 0</text><text x="497" y="72">value 15</text><text x="167" y="137">value 0</text><text x="332" y="137">value 0</text><text x="497" y="137">value 15</text><text x="167" y="202">value 8</text><text x="332" y="202">value 13</text><text x="497" y="202">value 15</text></g></svg>'''},
        {'id': 'bridge', 'title': 'What a vertical slice leaves behind',
         'caption': 'From the lab, after wave 1 by outcome. Three feeds keep the old side working until it moves.',
         'svg': '''<svg viewBox="0 0 640 220" role="img" aria-labelledby="br-t br-d" class="dg">
<title id="br-t">Temporary feeds after wave 1</title>
<desc id="br-d">New platform: UK accounts, PL accounts, accounts and the liquidity report. Old platform: customers, credit report and campaign report. UK accounts and PL accounts are fed back to customers, and accounts are fed back to the credit report.</desc>
<g class="dg-txt"><text x="10" y="20">new platform</text><text x="430" y="20">old platform</text></g>
<g class="dg-acc"><rect x="10" y="32" width="150" height="38" rx="4"/><rect x="10" y="82" width="150" height="38" rx="4"/><rect x="10" y="132" width="150" height="38" rx="4"/><rect x="10" y="178" width="150" height="38" rx="4"/></g><g class="dg-box"><rect x="430" y="57" width="200" height="38" rx="4"/><rect x="430" y="132" width="200" height="38" rx="4"/><rect x="430" y="178" width="200" height="38" rx="4"/></g>
<g class="dg-txt"><text x="22" y="56">UK accounts</text><text x="22" y="106">PL accounts</text><text x="22" y="156">accounts</text><text x="22" y="202">liquidity report</text><text x="442" y="81">customers</text><text x="442" y="156">credit report</text><text x="442" y="202">campaign report</text></g>
<g class="dg-line"><line x1="160" y1="51" x2="430" y2="70"/><line x1="160" y1="101" x2="430" y2="82"/><line x1="160" y1="151" x2="430" y2="151"/></g><g class="dg-mut"><text x="235" y="45">temporary feed</text><text x="235" y="112">temporary feed</text><text x="235" y="143">temporary feed</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Match workloads to services, then compare three migration orders by temporary feeds and value.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>WORKLOADS</code> and <code>SERVICES</code> in <code>waves.py</code>. Would you give your own platform the same levels?',
            '<strong>Run</strong> <code>python waves_lab.py</code>. Why is it useful that no service fits everything?',
            '<strong>Trace by hand</strong> the temporary feeds after the first wave of <code>BY_OUTCOME</code>.',
            '<strong>Design a fourth order</strong> that starts with the campaign report. What does it deliver first, and how many feeds does it need?',
            '<strong>Add a constraint</strong>: CRM cannot move before wave 3. Which plan suffers most?',
            '<strong>Write three work packages</strong> from the best order, each with the gaps it closes, its owner and its value.',
        ],
        'code': [
            tested('waves.py: service fit, temporary feeds and value', 'migration_waves/waves.py'),
            tested('waves_lab.py', 'migration_waves/waves_lab.py', 'migration_waves/waves_lab'),
            tested('test_waves.py', 'migration_waves/test_waves.py'),
        ],
        'verify': ul('Each workload fits exactly one service.', 'Summed over the waves: 7, 7 and 4 temporary feeds.', 'Only the plan by outcome has a complete report after wave 1.', 'All three plans end with value 15 and no feeds.'),
        'extend': ul('Give each feed a build cost and a monthly cost, and each wave a length in months.', 'Search all orders of the three reports, and show the cheapest and the one with the earliest value.'),
    },
    'scenarios': [
        {'id': 'sc-layercake', 'title': 'Eighteen months of layers', 'industry': 'Insurance', 'kind': 'Migration order', 'context': 'A programme moved sources, then the core model, then reports.', 'architecture': 'On-premises warehouse to a cloud platform.', 'volume': 'Illustrative: 70 sources and 300 reports.', 'problem': 'After 18 months, users still worked on the old platform.', 'symptoms': ul('45 temporary feeds back to the old warehouse.', 'Two on-call teams.'),
         'impact': 'The sponsor asked what the money had bought.', 'investigation': ol('Counted reports that ran fully on the new side: none.', 'Costed the temporary feeds.'), 'root_cause': 'The order followed the architecture diagram and not the use of the data.', 'mitigation': 'Stopped the next layer.', 'solution': 'The remaining work was cut into slices by report group, starting with the one that needed the fewest old sources.',
         'steps': ol('Group reports by shared inputs.', 'Count feeds for each order.', 'Finish one group completely.', 'Remove its old parts.'), 'code': tested('Counting feeds for an order', 'migration_waves/waves.py'), 'alternatives': ul('Move all sources by copying only, with one generic replication tool as the bridge.'), 'tradeoffs': 'Shared tables are extended several times.', 'validation': 'A report group runs for a month with its old version switched off.', 'monitoring': 'Temporary feeds in operation, and reports completed.',
         'interview': '"We were moving layers. The business uses slices."'},
        {'id': 'sc-onesize', 'title': 'One platform for everything', 'industry': 'Banking', 'kind': 'Technology fit', 'context': 'A bank decided that all workloads must run on its new warehouse.', 'architecture': 'Cloud warehouse, fraud detection and data science.', 'volume': 'Illustrative.', 'problem': 'Fraud alerts arrived 40 minutes late.', 'symptoms': ul('Micro-batches every minute that queued behind reports.'), 'impact': 'Fraud losses and high compute cost.',
         'investigation': ol('Listed what each workload needs at the least.', 'Compared that with the platform.'), 'root_cause': 'A standard was applied without checking the workload that did not fit.', 'mitigation': 'Moved fraud queries to a separate compute pool.', 'solution': 'An event stream for fraud signals as an approved exception, with results sent back to the warehouse for reporting.',
         'steps': ol('State minimum needs.', 'Show the shortfall.', 'Agree the exception and its owner.', 'Limit it to that workload.'), 'code': snippet('Shortfalls, not scores', '''needs  = {'sql': 1, 'audit history': 1, 'minutes fresh': 3}
offers = {'sql': 3, 'audit history': 3, 'minutes fresh': 1}
[n for n, level in needs.items() if offers[n] < level]     # ['minutes fresh']''', 'python'),
         'alternatives': ul('Accept the delay, if the loss is smaller than the cost of a second platform.'), 'tradeoffs': 'A second technology to run and to staff.', 'validation': 'Time from transaction to alert, measured for a week.', 'monitoring': 'Workloads using the exception. It should stay at one.', 'interview': '"The average score was excellent. The one need that mattered was not met."'},
        {'id': 'sc-orphan-feed', 'title': 'The temporary feed that was still running', 'industry': 'Telecoms', 'kind': 'Transition architecture', 'context': 'A migration had ended two years earlier.', 'architecture': 'New platform, with the old one "switched off".', 'volume': 'Illustrative.', 'problem': 'A billing figure came from a server that officially did not exist.', 'symptoms': ul('A job with no owner.', 'A monthly bill for an unknown machine.'), 'impact': 'Wrong discounts when the feed stopped.',
         'investigation': ol('Traced the figure back to the feed.', 'Found it in the plan as "temporary".'), 'root_cause': 'Temporary feeds had no owner, no end date and no step for removal.', 'mitigation': 'Restarted the feed.', 'solution': 'Every bridge is registered with an owner, a reader and an end wave, and a wave is complete only when its bridges are gone.', 'steps': ol('List running feeds.', 'Match them with the plan.', 'Move the last reader.', 'Remove and record.'),
         'code': snippet('A register of bridges', '''feed                  reader          owner            remove after
accounts new to old   credit report   Risk data lead   wave 2
uk accounts to old    customers       CRM lead         wave 2
pl accounts to old    customers       CRM lead         wave 2
customers to old      campaign rpt    Marketing lead   wave 3''', 'text'),
         'alternatives': ul('Alerts on feeds that are past their end date.'), 'tradeoffs': 'Some administration in each wave.', 'validation': 'After the end wave, nothing reads from the old platform.', 'monitoring': 'Feeds past their end date.', 'interview': '"Temporary means that somebody has the date and the job of removing it."'},
    ],
    'questions': [
        Q(1, 'E', 'phase', 'Conceptual', 'What is the question in Phase D, and what is it in Phase E?', 'Platform, then plan.', 'D: which platforms and services must support the data and applications? E: how do we best close all the gaps?', 'E is the first phase that deals with delivery.', 'D may offer options that E then compares.', 'Choosing products before needs.', 'D supports the design, E finds the route.'),
        Q(2, 'E', 'package', 'Multiple choice', 'Which of these is a good work package?', 'Purpose and gaps.', '"Deliver the liquidity report on the new platform, with its sources and checks."', 'It closes several gaps for a stated purpose.', 'None needed.', 'Choosing a list of technical tasks without a result.', 'A package ends with something useful.', '#concepts',
          options=['"Install software"', '"Deliver the liquidity report on the new platform, with its sources and checks"', '"Improve data quality"', '"Phase 2"'], answer=1),
        Q(3, 'E', 'gap', 'Conceptual', 'Why consolidate gaps from Phases B, C and D?', 'Same cause.', 'The same problem often shows up as several gaps. Combined, it is solved once, and dependencies become visible.', 'It prevents overlapping projects.', 'A simple table is enough.', 'One project per gap.', 'Solve causes, not lines in a list.', '#concepts'),
        Q(4, 'E', 'feed', 'Conceptual', 'When does a migration need a temporary feed?', 'Two sides.', 'When a component and something it reads are on different platforms.', 'Data must cross until both have moved.', 'A shared storage layer readable by both can replace some feeds.', 'Forgetting feeds back to the old side.', 'One end moved, the other did not.', '#diagrams'),
        Q(5, 'I', 'slice', 'Scenario', 'Why does the plan by outcome still need three feeds after wave 1?', 'Shared inputs.', 'The accounts it moved are also read by the credit report and the customer table, which are still on the old platform. They need data back.', 'Slices share inputs.', 'Choose the first slice with few shared inputs.', 'Expecting a slice with '
          'no bridges.', 'Shared inputs must be fed back.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'reads maps a component to its inputs, and moved is a set. Return the set of inputs that must be copied across platforms.', 'Compare the two sides.', 'def feeds(reads, moved):\n    return {(src, c in moved) for c, inputs in reads.items() for src in inputs\n            if (c in moved) != (src in moved)}', 'The second value is the '
          'direction: True means old to new. A set counts one feed for several readers.', 'A SQL join of dependencies with a status table.', 'Counting one feed per reader.', 'Different sides mean a feed.', '#lab', output="feeds({'a': [], 'b': ['a'], 'c': ['a']}, {'a'}) returns {('a', False)}: one feed from new to old."),
        Q(7, 'I', 'minimum', 'Debugging', 'A weighted score selects the warehouse for fraud detection, yet it cannot deliver data within minutes. What was wrong with the method?', 'Averages.', 'A minimum need was treated as one factor among several, so strong SQL hid the missing freshness. Check minimum levels first.', 'Needs are limits.', 'Score only what is left after the limits.',
          'Raising the weight of freshness until it wins.', 'Minimums first, scores second.', '#lab'),
        Q(8, 'I', 'services', 'Conceptual', 'Why describe services before products in Phase D?', 'What lasts longer?', 'Service needs stay valid when products or vendors change, and they allow a fair comparison.', 'The requirement outlives the product.', 'When the product is fixed, still note which needs it meets and which not.', 'Writing the features of a favourite product as needs.', 'Need first, '
          'product second.', '#concepts'),
        Q(9, 'A', 'strategy', 'Technology selection', 'Greenfield, revolutionary or evolutionary: which suits replacing a small reference-data application with two users?', 'Cost of living side by side.', 'A quick switch, the revolutionary way: it is small, easy to rehearse and easy to reverse. Running both would cost more than it protects.', 'Strategy can differ for each part.', 'Evolutionary, if other '
          'systems depend on it heavily.', 'One strategy for the whole programme.', 'Match the strategy to size and reversibility.', '#concepts'),
        Q(10, 'A', 'sql', 'SQL', 'Tables reads(component, source) and component(name, wave) describe a plan. List the feeds needed after wave 1.', 'Join both ends.', "SELECT DISTINCT r.source,\n       CASE WHEN c.wave <= 1 THEN 'old to new' ELSE 'new to old' END AS direction\nFROM reads r\nJOIN component c ON c.name = r.component\nJOIN component s ON s.name = r.source\nWHERE (c.wave <= 1) <> (s.wave <= 1)\nORDER BY r.source;",
          'Both ends are joined, and the condition keeps pairs on different sides.', 'A view with the wave as a parameter.', 'Looking only at components that have moved.', 'Compare the waves of both ends.', '#lab', output='For the plan by outcome: accounts, pl accounts and uk accounts, all new to old.'),
        Q(11, 'A', 'constraint', 'Scenario', 'A licence for the old CRM platform ends after wave 1. How does that change the plan by outcome?', 'Stronger than preference.', 'CRM has to move in wave 1, or the licence must be extended. Moving it early adds a feed back to the customer table until wave 2. Compare that with the cost of an extension.', 'Outside dates often '
          'decide the order.', 'Negotiate a short extension.', 'Reordering everything around one licence.', 'Price the constraint, then decide.', '#concepts'),
        Q(12, 'A', 'tidy', 'Scenario', 'A colleague prefers moving by layer, "because then we never touch a layer twice". What is right and wrong about it?', 'Rework or waiting?', 'Right: each layer is built once, with a full view of it. Wrong: no report is complete until the end, errors are found late, and temporary feeds run longer. Slices accept some rework in '
          'exchange for early proof.', 'Late feedback usually costs more than rework.', 'Move small, stable shared tables as a layer and the rest as slices.', 'Treating the choice as a matter of taste.', 'Rework is visible, late feedback is not.', '#scenarios'),
        Q(13, 'X', 'shared', 'Architecture design', 'Forty reports share one very large customer table. How do you plan slices without moving everything in wave 1?', 'Read across.', 'Move the customer table early as its own package, with a feed back for the old readers, if its definition is stable. Or let new reports read the old table through a controlled bridge, and move it when most readers are ready. '
          'Compare the number and length of feeds.', 'A heavily shared input is a decision of its own.', 'Open table formats that both platforms can read.', 'Ignoring it until the third slice.', 'Plan the most shared input first.', '#lab'),
        Q(14, 'X', 'stop', 'Open-ended', 'The budget is stopped after wave 1. What should be true, and how does your plan make sure of it?', 'A place to stop.', 'The liquidity report is complete and supported, the remaining old side still works, each feed has an owner and a running cost, and nobody depends on unfinished parts. Plan each wave with those as its exit criteria.', 'Programmes '
          'are often stopped or changed.', 'Put the feeds\' running cost in the business case.', 'Assuming that funding will continue.', 'Each wave ends in a state you can live with.', '#concepts'),
        Q(15, 'X', 'limits', 'Open-ended', 'What does counting feeds leave out, and how could that mislead?', 'One unit each.', 'Size, freshness, difficulty, security and the cost of the moves themselves. One feed of personal data across countries may cost more than five small ones. Use the count to compare orders, then weigh the important feeds individually.', 'A simple model starts a discussion and does '
          'not end it.', 'Estimate cost for the three largest feeds only.', 'Presenting the count as a cost.', 'Count first, then weigh.', '#concepts'),
    ],
    'mistakes': [
        M('Product first, need second', 'Vendors are in the room early.', 'Needs read like a feature list.', 'State service needs with minimum levels.', 'A product fixed by group policy.'),
        M('Migrating by layer', 'It matches the diagram.', 'No finished report for many months.', 'Slices by outcome.', 'Small estates that move within weeks.'),
        M('Ignoring temporary feeds', 'They are not in the target.', 'Unplanned work in each wave.', 'Count and own them from the start.', 'None.'),
        M('One project per gap', 'The list looks complete.', 'Overlapping projects and no result.', 'Consolidate by cause and purpose.', 'None.')],
    'decision': {'intro': 'Which implementation approach fits?', 'rows': [
        ('Many dependent users, long life', 'Evolutionary, by outcome', 'Value early, and safe places to stop.'),
        ('Small, easy to rehearse', 'Revolutionary, one switch', 'No time with two systems.'),
        ('New activity, nothing to replace', 'Greenfield', 'No bridges needed.'),
        ('Input shared by almost everyone', 'Its own early package', 'Shortens many later feeds.'),
        ('Workload that fits no standard', 'Exception with a reason, or a changed need', 'Make the shortfall visible.')]},
    'assessment': {
        'quiz': [
            Z('Phase E', 'Which phase first combines the gaps into work packages?', ['Phase E', 'Phase B', 'Phase D', 'Phase H'], 'Opportunities and Solutions.'),
            Z('Services', 'Why did the warehouse not suit fraud signals in the lab?', ['It is not fresh enough', 'It lacks SQL', 'It has no audit history', 'It is too expensive'], 'One minimum need was not met.'),
            Z('Feeds', 'Which order needed the fewest temporary feeds over time?', ['By outcome', 'By layer', 'Reports first', 'They were equal'], 'Four, against seven.'),
            Z('Value', 'Why does "reports first" deliver no value after wave 1?', ['The reports still depend on the old platform', 'Reports have no value', 'They were not moved', 'The feeds failed'], 'A report is complete only with everything behind it.'),
            Z('Strategy', 'TOGAF\'s three implementation strategies are greenfield, revolutionary and:', ['Evolutionary', 'Iterative', 'Hybrid', 'Agile'], 'Change in steps.'),
            Z('Bridges', 'A temporary feed should always have:', ['An owner and an end date', 'A copy on both platforms', 'A dashboard', 'Its own database'], 'Otherwise it becomes permanent.')],
        'assignment': '<p>Take a system with 8 to 15 components that you know or invent. Record its dependencies, propose three migration orders, and calculate temporary feeds and completed outcomes after each wave. Recommend one order, describe its waves as work packages with gaps, owner and value, and say '
                      'which outside constraint could change your answer.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: dependencies 2, three orders calculated 4, work packages 2, recommendation with limits 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Workloads, services, products, in that order.', 'Minimum needs before scores.', 'Consolidate gaps by cause.', 'Count the temporary feeds.', 'Slice by outcome.'],
        'terms': [('Phase D', 'Technology Architecture.'), ('Phase E', 'Opportunities and Solutions.'), ('Work package', 'Closes gaps for a purpose.'), ('Temporary feed', 'A bridge between platforms during a move.'), ('Evolutionary', 'Change in working steps.')],
        'configs': [('Minimum level', 'per need and workload', 'A shortfall removes the service'), ('Feed register', 'reader, owner, end wave', 'Part of each wave\'s exit criteria'), ('Wave exit', 'value live, old parts removed', 'Not only "migrated"')],
        'practices': ['Compare at least three orders.', 'Finish one outcome before starting the third.', 'Price outside constraints.'],
        'talking': ['We were moving layers. The business uses slices.', 'Every unfinished move needs a bridge.', 'Temporary means somebody has the date.']},
    'references': [
        {'title': 'The TOGAF Standard, 10th Edition (The Open Group)', 'url': 'https://publications.opengroup.org/c220', 'version': '10th Edition', 'note': 'Phases D and E, and implementation strategies. Free registration may be required.'},
        {'title': 'TOGAF Series Guide: Architecture Project Management', 'url': 'https://publications.opengroup.org/g188', 'version': 'G188', 'note': 'Running architecture work as projects.'},
        {'title': 'Strangler Fig Application (Martin Fowler)', 'url': 'https://martinfowler.com/bliki/StranglerFigApplication.html', 'version': 'online', 'note': 'Gradual replacement, with temporary parts as a deliberate cost.'}],
}
