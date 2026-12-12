"""Chapter: build versus buy, RFI, RFP, proof of concept and proof of value (Module 5).

Original explanations, examples and diagrams. Tested code: tools/course_code/build_buy. All prices are invented.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'build-vs-buy-poc',
    'title': 'Build versus Buy, RFI, RFP, Proof of Concept and Proof of Value',
    'description': 'Compare building with buying on evidence: one acceptance suite for every candidate, a full cost model, and a '
                   'break-even you can explain.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 (standard library only). Candidates and prices in the lab are fictional.',
    'lab_minutes': 45,
    'prerequisites': ['Architecture Decision Records (this module). Change data capture at a basic level (Module 3).'],
    'objectives': [
        'Decide whether a capability is worth owning.',
        'Use an RFI, an RFP, a proof of concept and a proof of value for the right questions.',
        'Write an acceptance suite from your own difficult data.',
        'Build a cost model that includes people and the way out.',
        'Find the break-even and test how fragile it is.',
    ],
    'why': '<p>Vendor demonstrations use clean data. Internal estimates leave out the years after launch. Put the two together and the discussion '
           'becomes a contest between two kinds of optimism.</p>'
           '<p>The lab uses one awkward week from Larkfield\'s order system: a repeated message, a change out of order, a delete, and a new column. '
           'Three candidates face the same five checks. Two of them fail one each, and neither failure would have appeared in a '
           'demonstration. Then you compare three-year costs, including the engineer days that people prefer to forget.</p>',
    'roles': ['Data Architect', 'Head of Data', 'Engineering Manager', 'Procurement partner'],
    'outcomes': ['An acceptance suite you can give to any vendor.', 'A cost model with a break-even.', 'A clear choice of RFI, RFP, PoC or PoV.'],
    'concepts': {
        'simple': ul(
            '<strong>RFI</strong> (request for information): what exists in the market? Asks broadly, commits to nothing.',
            '<strong>RFP</strong> (request for proposal): how would you meet these needs, and at what price? Goes to a short list.',
            '<strong>Proof of concept (PoC)</strong>: does it work with our data and our limits?',
            '<strong>Proof of value (PoV)</strong>: does it improve a business result enough to pay for itself?',
            '<strong>TCO</strong> (total cost of ownership): everything you pay over the whole period, including people and exit.'),
        'intermediate': '''
<p><strong>Ask what you want to own.</strong> Build what makes you different and changes with your business. Buy what everyone needs in the same
way. Larkfield's delivery estimate may be worth owning. Copying changes out of a database usually is not, unless cost or a constraint
says otherwise.</p>
<p><strong>Write the checks first.</strong> Take them from your own incidents, before anyone has seen a demonstration. The lab has five: deletes
disappear, totals are the latest, a new column arrives, a second run changes nothing, and a crash is survived.</p>
<p><strong>Everyone takes the same test, including you.</strong> The vendor's standard plan cannot see deletes. The team's own prototype loses the
new column. The vendor's log-based plan passes all five. Testing only the vendors would have hidden the prototype's weakness.</p>''',
        'advanced': '''
<p><strong>Cost everything on both sides.</strong> For buying: setup, licence, usage, the engineers who still look after it, and the cost of leaving.
For building: the build, running costs, and engineer days every month for as long as it lives. The lab uses invented figures:
at 110 million rows a month, buying costs 408.6 thousand pounds over three years and building costs 273.6.</p>
<p><strong>Find the break-even.</strong> Usage pricing grows with volume and people costs mostly do not. In the lab, building stops being the dearer
choice at 35 million rows a month. Below that, buying wins on cost alone.</p>
<p><strong>Then attack your own estimate.</strong> Effort is the weakest number in most build cases. Each extra engineer day a month moves the
break-even up by about 10 million rows. Larkfield's 110 million leaves room: the effort could nearly double, from 8 days to 15, before the
answer changes. A result that survives this is worth presenting.</p>''',
        'architect': '''
<p><strong>The cheaper option may still be wrong.</strong> The in-house prototype wins on cost and fails a check. Either price the missing work, or
treat the check as a limit. Scarce engineers matter too: eight days a month on a connector are eight days not spent on what makes
the company different.</p>
<p><strong>Negotiate at the break-even.</strong> Knowing the volume at which building wins is useful when you discuss price tiers. So is a
credible prototype.</p>
<p><strong>Design the exit before you sign.</strong> Can you export data, configuration and history in an open format? What happens to prices at
renewal? Put the vendor behind an interface you control, such as your own landing format, so that replacing it changes one component
and not forty.</p>
<p><strong>Time-box the proof.</strong> Two to four weeks, fixed checks, a named decision maker, and an agreed outcome for each result. A proof of
concept with no end becomes production without anyone deciding it.</p>''',
    },
    'diagrams': [
        {'id': 'funnel', 'title': 'Four tools for four questions',
         'caption': 'Stop as soon as the question is answered. Many choices never need an RFP.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="fu-t fu-d" class="dg">
<title id="fu-t">RFI, RFP, proof of concept, proof of value</title>
<desc id="fu-d">RFI asks what exists and reaches many vendors. RFP asks how and at what price and reaches a short list. Proof of concept asks whether it works with our data, for one to three candidates. Proof of value asks whether it pays, for one.</desc>
<g class="dg-box"><rect x="10" y="15" width="145" height="100" rx="4"/><rect x="168" y="25" width="145" height="90" rx="4"/></g><g class="dg-acc"><rect x="326" y="35" width="145" height="80" rx="4"/><rect x="484" y="45" width="146" height="70" rx="4"/></g>
<g class="dg-txt"><text x="20" y="40">RFI</text><text x="178" y="50">RFP</text><text x="336" y="60">PoC</text><text x="494" y="70">PoV</text></g>
<g class="dg-mut"><text x="20" y="62">what exists?</text><text x="178" y="72">how, what price?</text><text x="336" y="82">does it work</text><text x="336" y="100">with our data?</text><text x="494" y="92">does it pay?</text><text x="20" y="145">10 or more</text><text x="178" y="145">3 to 5</text><text x="336" y="145">1 to 3</text><text x="494" y="145">1</text></g></svg>'''},
        {'id': 'breakeven', 'title': 'Where building stops being dearer',
         'caption': 'From the lab, with invented figures: three-year cost at a constant monthly volume.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="be-t be-d" class="dg">
<title id="be-t">Three-year cost of buying and building</title>
<desc id="be-d">Buying starts at 171 thousand pounds with no volume and rises to 409 at 110 million rows a month. Building starts at 234 and rises to 274. The lines cross at about 35 million rows a month.</desc>
<g class="dg-line"><line x1="60" y1="190" x2="610" y2="190"/><line x1="60" y1="20" x2="60" y2="190"/><line x1="60" y1="119" x2="560" y2="20"/><line x1="60" y1="93" x2="560" y2="76"/><line x1="219" y1="88" x2="219" y2="190" stroke-dasharray="4 4"/></g>
<g class="dg-txt"><text x="470" y="26">buy</text><text x="500" y="98">build</text></g>
<g class="dg-mut"><text x="180" y="208">35 million</text><text x="525" y="208">110 million</text><text x="255" y="226">rows a month</text><text x="66" y="136">171</text><text x="66" y="86">234</text><text x="566" y="26">409</text><text x="566" y="80">274</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Test three ways to ingest changes with one suite, then compare their cost over three years.',
        'setup': '<p>Python 3.10 or later. Nothing to install. The candidates are simplified models, not ratings of real products.</p>',
        'steps': [
            '<strong>Read</strong> <code>WEEK</code> in <code>connectors.py</code> and work out the final table by hand. Compare it with <code>EXPECTED</code>.',
            '<strong>Run</strong> <code>python buy_lab.py</code>. Which failure would worry you more, and why?',
            '<strong>Fix the prototype</strong> so that the new column arrives. Estimate honestly how many engineer days a month this adds for all sources.',
            '<strong>Put your estimate</strong> into <code>tco.py</code>. Does the decision change?',
            '<strong>Add a check</strong> from an incident you remember, and run all three candidates again.',
            '<strong>Write the decision</strong> as a record, with a review condition based on volume.',
        ],
        'code': [
            tested('connectors.py: the awkward week, candidates and checks', 'build_buy/connectors.py'),
            tested('tco.py: three-year cost and break-even', 'build_buy/tco.py'),
            tested('buy_lab.py', 'build_buy/buy_lab.py', 'build_buy/buy_lab'),
            tested('test_buy.py', 'build_buy/test_buy.py'),
        ],
        'verify': ul('The standard plan fails only on deletes, the prototype only on the new column.', 'The log-based plan passes all five checks.',
                     'Break-even is at 35 million rows a month.', 'At 12 engineer days a month the break-even is 75 million.'),
        'extend': ul('Add a yearly price increase at renewal and find the year in which the decision changes.', 'Add a fourth candidate: the vendor for small sources and in-house for the largest one.'),
    },
    'scenarios': [
        {'id': 'sc-demo', 'title': 'Bought on the demonstration', 'industry': 'Retail', 'kind': 'Proof of concept',
         'context': 'A team chose an ingestion tool after three excellent demonstrations.', 'architecture': 'Order database to a cloud warehouse.', 'volume': 'Illustrative.',
         'problem': 'Cancelled orders stayed in the warehouse for ever.', 'symptoms': ul('Revenue was higher than in the source.'), 'impact': 'Wrong stock orders for six weeks.',
         'investigation': ol('Compared keys between source and warehouse.', 'Read which capture method the purchased plan used.'),
         'root_cause': 'The plan polled for inserted and updated rows. Deletes needed the log-based plan.', 'mitigation': 'A weekly full comparison of keys.',
         'solution': 'Moved to the log-based plan, and now run one acceptance suite in every evaluation.',
         'steps': ol('Collect awkward cases from past incidents.', 'Turn them into checks.', 'Give the data, not the checks\' expected results, to the vendor.'),
         'code': tested('The suite', 'build_buy/connectors.py'), 'alternatives': ul('Soft deletes in the source, if its owner agrees.'),
         'tradeoffs': 'A proof of concept takes two to four weeks.', 'validation': 'Compare source and target keys every day for a month.', 'monitoring': 'Keys in the target that are no longer in the source.',
         'interview': '"We tested with our ugliest week, not with their sample."'},
        {'id': 'sc-built', 'title': 'The scheduler we should not have built', 'industry': 'Travel', 'kind': 'Ownership',
         'context': 'Two strong engineers wrote a scheduler in a month.', 'architecture': 'Around 150 batch jobs.', 'volume': 'Illustrative.',
         'problem': 'Three years later it took a full-time engineer to keep alive.', 'symptoms': ul('Both authors had left.', 'New starters took weeks to learn it.'),
         'impact': 'Feature work stopped for a quarter.', 'investigation': ol('Added up three years of maintenance tickets.'),
         'root_cause': 'The case counted the month of building and nothing after it.', 'mitigation': 'Froze new features.',
         'solution': 'Moved to a widely used open-source scheduler, hosted by the cloud provider.',
         'steps': ol('List the features really used.', 'Move jobs in small groups.', 'Delete the old code.'),
         'code': snippet('The missing lines of the case', '''build                        20 days    once
on-call and fixes             4 days    every month
upgrades and security         2 days    every month
teaching new starters         1 day     every month
three years: 20 + 36 x 7 = 272 days, not 20''', 'text'),
         'alternatives': ul('Publish it as open source and hope for contributors.'), 'tradeoffs': 'Migration effort, and some custom features lost.',
         'validation': 'Both schedulers ran the same jobs for two weeks.', 'monitoring': 'Engineer days spent on tools instead of data.',
         'interview': '"Building took 20 days. Owning it took 252 more."'},
        {'id': 'sc-lockin', 'title': 'The renewal that doubled', 'industry': 'Media', 'kind': 'Exit',
         'context': 'Transformations were written in a vendor\'s visual designer.', 'architecture': 'About 600 flows in the tool.', 'volume': 'Illustrative.',
         'problem': 'The renewal price doubled, and leaving would take a year.', 'symptoms': ul('Flows could not be exported as code.'), 'impact': 'The company paid.',
         'investigation': ol('Estimated the rewrite for a sample of 20 flows.'), 'root_cause': 'The exit was never priced, so there was no alternative at renewal.', 'mitigation': 'Agreed a one-year term.',
         'solution': 'New transformations are written in SQL in the company\'s repository. The tool only moves data.',
         'steps': ol('Stop new flows in the designer.', 'Rewrite the 50 most important.', 'Rehearse the exit on one area.'),
         'code': snippet('Exit questions for an RFP', '''1. In which open formats can we export data, configuration and run history?
2. How long is the service available after the contract ends?
3. Which prices can change at renewal, and is there a cap?
4. Which of our artefacts run without your product?''', 'text'),
         'alternatives': ul('Accept the dependency and negotiate a longer contract with a cap.'), 'tradeoffs': 'Plain SQL is less convenient for some users.',
         'validation': 'One area runs without the tool.', 'monitoring': 'Share of logic held in open formats.',
         'interview': '"We had priced the entry and never the exit."'},
    ],
    'questions': [
        Q(1, 'E', 'rfi', 'Conceptual', 'When do you use an RFI and when an RFP?', 'Exploring or choosing.', 'An RFI explores what exists. An RFP asks a short list how they would meet stated needs, and at what price.', 'An RFP without clear requirements '
          'brings marketing back.', 'Skip both for small purchases.', 'Sending an RFP to everyone.', 'RFI to learn, RFP to choose.', '#diagrams'),
        Q(2, 'E', 'poc', 'Multiple choice', 'What does a proof of concept show?', 'Not the business case.', 'That it works with our data and limits.', 'Value for the business is a separate question.', 'None needed.', 'Using it to learn what you need.', 'Works, not worth.', '#diagrams',
          options=['The product is the cheapest', 'It works with our data and limits', 'The vendor is financially stable', 'Users will adopt it'], answer=1),
        Q(3, 'E', 'tco', 'Conceptual', 'Name four costs that people leave out of a build case.', 'After launch.', 'Maintenance, on-call, upgrades and security, and training new people. Opportunity cost is the fifth.', 'The build is often the smallest part.', 'Ask teams that own a '
          'similar tool.', 'Counting only the first release.', 'Building is an event, owning is a subscription.', '#scenarios'),
        Q(4, 'E', 'core', 'Conceptual', 'What does "build what makes you different" mean for a data platform?', 'Would customers notice?', 'Own the logic that customers or the business would notice, such as delivery estimates. Buy the plumbing that is the same everywhere.', 'Engineers '
          'are scarce.', 'Build plumbing when a constraint or the cost demands it.', 'Building because it is interesting.', 'Own the difference, buy the plumbing.'),
        Q(5, 'I', 'checks', 'Scenario', 'Where do good acceptance checks come from?', 'Look backwards.', 'From your own incidents and difficult data: deletes, duplicates, late and reordered changes, new columns, restarts.', 'Vendors prepare for the standard cases.', 'Ask '
          'reference customers what went wrong.', 'Copying the vendor\'s feature list.', 'Your incident log is the test plan.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write tco(setup, licence_year, per_million, million_rows_month, days_month, day_rate, exit_cost, years).', 'Twelve months in each year.',
          'def tco(setup, licence_year, per_million, million_rows_month, days_month, day_rate, exit_cost, years):\n    month = per_million * million_rows_month + days_month * day_rate\n    return round(setup + years * (licence_year + 12 * month) + exit_cost, 1)',
          'Usage and people are monthly, licence is yearly, setup and exit happen once.', 'A spreadsheet that others can check.', 'Leaving out exit and people.', 'Once, yearly, monthly, and leaving.', '#lab',
          output='tco(20, 30, 0.06, 110, 2, 0.5, 25, 3) returns 408.6.'),
        Q(7, 'I', 'deletes', 'Debugging', 'A connector that polls on updated_at never removes rows. Why, and what are the options?', 'What does a deleted row look like?', 'A deleted row is no longer there to be polled. Use log-based capture, soft deletes, or a regular '
          'comparison of keys.', 'Polling sees only rows that exist.', 'Triggers in the source.', 'Polling more often.', 'You cannot poll what is gone.', '#lab'),
        Q(8, 'I', 'breakeven', 'Scenario', 'Your volume is 40 million rows a month and the break-even is 35. What do you recommend?', 'How sure is the 35?', 'The costs are about equal, so decide on other grounds: failed checks, scarce engineers, speed and exit. Buying is often the easier choice to reverse.',
          'A small error in effort moves the break-even by tens of millions.', 'Buy now, with a review at a stated volume.', 'Building because 40 is more than 35.', 'Near the break-even, cost does not decide.', '#lab'),
        Q(9, 'A', 'limits', 'Scenario', 'The cheapest candidate fails one check. How do you present it?', 'Limit or price?', 'Say whether the check is a limit. If it is, the candidate is out until fixed. If not, add the cost of the workaround and compare again.', 'A failure must '
          'appear in the decision, as a limit or as money.', 'A paid proof that includes the fix.', 'Mentioning it in a footnote.', 'Turn every failure into a limit or a cost.', '#concepts'),
        Q(10, 'A', 'sensitivity', 'Scenario', 'Which input would you stress first in the lab\'s cost model, and what do you find?', 'The weakest number.', 'Engineer days. Each extra day raises the break-even by about 10 million rows a month, so at 110 million the answer holds up to about 15 '
          'days.', 'People estimates have the widest error.', 'Stress the growth in volume as well.', 'Stressing the licence price, which is known.', 'Stress the number you trust least.', '#lab'),
        Q(11, 'A', 'sql', 'SQL', 'Tables source(order_id) and target(order_id) hold today\'s keys. Show in one query how many keys are missing and how many should have been deleted.', 'Two anti-joins.',
          'SELECT (SELECT count(*) FROM source s WHERE NOT EXISTS (SELECT 1 FROM target t WHERE t.order_id = s.order_id)) AS missing,\n'
          '       (SELECT count(*) FROM target t WHERE NOT EXISTS (SELECT 1 FROM source s WHERE s.order_id = t.order_id)) AS not_deleted;',
          'Counts alone can match while both numbers are above zero.', 'FULL OUTER JOIN with two conditional counts.', 'Comparing row counts only.', 'Check both directions.', '#scenarios', output='For the standard plan in the lab: missing 0, not_deleted 1 (order B).'),
        Q(12, 'A', 'exit', 'Configuration', 'What would you put in a contract to protect an exit?', 'Data, time, price.', 'Export of data and configuration in open formats, a period of access after the end, a cap on increases at renewal, and help with the move at a stated rate.', 'Your position is '
          'strongest before signing.', 'Rehearse an export every year.', 'Trusting that an API exists.', 'Format, time, cap, help.', '#scenarios'),
        Q(13, 'X', 'hybrid', 'Architecture design', 'Larkfield has 60 small sources and one very large one. Design an ingestion strategy.', 'One answer for all?', 'Buy connectors for the 60 small sources and build or tune the large one, behind one landing format and one acceptance suite. Review by volume.',
          'Variety favours buying, and volume favours building.', 'One vendor with a negotiated rate for the large source.', 'Forcing one method on all sources.', 'Buy for variety, build for volume.', '#lab'),
        Q(14, 'X', 'pov', 'Architecture design', 'Design a proof of value for a data observability product.', 'Which result should move?', 'Choose one costly problem, such as late detection of bad loads. Record the baseline over past months, run four to six weeks on those tables, and compare hours to detect and incidents '
          'missed. Agree beforehand which result leads to a purchase.', 'Value needs a baseline.', 'Replay past incidents.', 'Counting alerts as value.', 'Baseline, one measure, agreed threshold.', '#concepts'),
        Q(15, 'X', 'opensource', 'Technology selection', 'Is "use open source" building or buying?', 'Who does the work?', 'Somewhere between. There is no licence fee, but you own hosting, upgrades and support unless you buy a managed version. Cost it like a build with a much smaller setup.', 'Free of charge is not '
          'free of effort.', 'A managed open-source service often balances cost and exit.', 'Counting it as zero.', 'No licence, still an owner.', '#decision'),
    ],
    'mistakes': [
        M('Choosing on the demonstration', 'It looks complete.', 'Deletes, restarts and new columns fail later.', 'Your data, your checks.', 'Low-risk tools that are easy to replace.'),
        M('Costing only the build', 'That is the exciting part.', 'A full-time engineer to keep it alive.', 'Count monthly days for its whole life.', 'Real throwaway code.'),
        M('Testing only the vendors', 'We trust our own work.', 'The prototype fails after the decision.', 'One suite for everyone.', 'None.'),
        M('A proof with no end', 'It is nearly there.', 'It becomes production by accident.', 'Fixed time, checks and decision maker.', 'None.')],
    'decision': {'intro': 'Build, buy or something between?', 'rows': [
        ('Same need as everyone, moderate volume', 'Buy', 'The vendor spreads the cost.'),
        ('Logic that customers notice', 'Build', 'You need to change it often.'),
        ('Very high volume, stable need', 'Build or negotiate', 'Usage pricing grows with volume.'),
        ('Need is common, exit matters', 'Managed open source', 'Open formats and other hosts.'),
        ('No engineers to spare', 'Buy, even if dearer', 'Time is the real limit.')]},
    'assessment': {
        'quiz': [
            Z('Tools', 'You do not yet know which products exist. Start with:', ['An RFI', 'An RFP', 'A proof of value', 'A contract'], 'Explore first.'),
            Z('PoC', 'Which check did the in-house prototype fail?', ['A new column arrives', 'Deletes disappear', 'It survives a crash', 'A rerun changes nothing'], 'Its columns were fixed.'),
            Z('TCO', 'Why does buying rise faster with volume in the lab?', ['Its usage price per million rows is higher', 'Its setup is dearer', 'It needs more engineers', 'Its exit cost grows'], '0.06 against 0.01 per million rows.'),
            Z('Sensitivity', 'What does one extra engineer day a month do to the break-even?', ['Raises it by about 10 million rows', 'Lowers it by about 10 million rows', 'Nothing', 'Removes it'], 'Building becomes dearer.'),
            Z('Exit', 'The best time to negotiate exit terms is:', ['Before signing', 'At renewal', 'After a price rise', 'When leaving'], 'That is when you can still walk away.'),
            Z('Value', 'A proof of value needs, above all:', ['A baseline to compare with', 'More features', 'A longer trial', 'A larger team'], 'No baseline, no improvement.')],
        'assignment': '<p>Choose one capability of a data platform. Write five acceptance checks from realistic problems, a three-year cost model for building and buying with your assumptions listed, and the '
                      'break-even. Show what happens when your weakest assumption is 50% wrong, and write the decision in one page.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: checks 3, cost model 4, sensitivity and decision 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Own the difference, buy the plumbing.', 'One suite for every candidate.', 'Count people and exit.', 'Find the break-even, then stress it.', 'Time-box the proof.'],
        'terms': [('RFI', 'Request for information.'), ('RFP', 'Request for proposal.'), ('PoC', 'Does it work for us?'), ('PoV', 'Does it pay?'), ('TCO', 'Total cost of ownership.')],
        'configs': [('PoC length', '2 to 4 weeks', 'A common time box'), ('Candidates in a PoC', '1 to 3', 'More dilutes the effort'), ('Cost horizon', '3 years', 'Match the expected life or contract')],
        'practices': ['Keep the acceptance suite in a repository.', 'Put vendors behind your own interface.', 'Review the decision at a stated volume.'],
        'talking': ['We tested with our ugliest week.', 'Building is an event, owning is a subscription.', 'We had priced the entry and never the exit.']},
    'references': [
        {'title': 'Choosing technology: an introduction (GOV.UK Service Manual)', 'url': 'https://www.gov.uk/service-manual/technology/choosing-technology-an-introduction', 'version': 'current', 'note': 'Practical public guidance on building, buying and avoiding lock-in.'},
        {'title': 'The Green Book (HM Treasury)', 'url': 'https://www.gov.uk/government/publications/the-green-book-appraisal-and-evaluation-in-central-government', 'version': 'current', 'note': 'Appraising options, costs and optimism bias.'},
        {'title': 'FinOps Framework', 'url': 'https://www.finops.org/framework/', 'version': 'current', 'note': 'Understanding and managing usage-based cost.'}],
}
