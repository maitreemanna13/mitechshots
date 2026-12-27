"""Chapter: Estimation, total cost of ownership and return on investment (Module 19).

Original explanations, examples and diagrams. Tested code: tools/course_code/tco_roi (Python standard library).
All figures are illustrative, in thousands of currency units; replace them with your own.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'estimation-tco-roi',
    'title': 'Estimation, Total Cost of Ownership and Return on Investment',
    'description': 'Estimate a migration with ranges and risks, compare five-year TCO, and build an NPV case that '
                   'survives scrutiny.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-27', 'reviewed': '2026-12-27',
    'versions': 'Python 3.10, standard library only. Figures illustrative; use your finance team\'s discount rate and cost rates.',
    'lab_minutes': 40,
    'prerequisites': ['Technology and vendor selection (previous chapter).', 'Basic spreadsheet finance (present value).'],
    'objectives': [
        'Estimate work with three-point ranges and named risks, and report P50 and P80 instead of a single number.',
        'Build a five-year TCO that compares staying with changing, including people, dual running and refresh cycles.',
        'Calculate NPV, payback and ROI, separating hard savings from soft benefits.',
        'Find the inputs that matter with a tornado analysis and state break-even points.',
        'Present a business case that finance can audit and that survives challenge.',
    ],
    'why': '<p>Data architects are asked "how long", "how much" and "is it worth it" for every major change. Single-point estimates are almost always low, TCO comparisons often forget people and dual running, and business cases that lean on soft benefits lose credibility with finance. Getting these right is what turns an architecture into a funded programme.</p>'
           '<p>The lab estimates a Hadoop-to-lakehouse migration. The sum of most-likely values is 152 person-weeks; a simulation with ranges and three named risks gives P50 202 and P80 223, so the plan is funded at 892k. Over five years, staying on premises costs 11,975k (including a 1,400k hardware refresh in year 2) and migrating 8,392k. The NPV at 8% is 4,896k with an analyst-time benefit, and 2,688k on hard savings alone, with payback in 1.5 years. The tornado shows the year-one cloud run cost matters most; it can rise 82% before the hard-savings NPV reaches zero.</p>',
    'roles': ['Data Architect', 'Head of Data', 'Programme Manager', 'FinOps Practitioner'],
    'outcomes': ['A ranged estimate.', 'A five-year TCO.', 'A business case with sensitivity.'],
    'concepts': {
        'simple': ul(
            '<strong>Three-point estimate</strong>: optimistic, most likely and pessimistic values for each piece of work.',
            '<strong>P50 and P80</strong>: values with a 50% and an 80% chance of not being exceeded.',
            '<strong>TCO</strong> (total cost of ownership): every cost of a solution over its life: run, people, licences, hardware, migration, dual running, exit.',
            '<strong>NPV</strong> (net present value): future yearly gains discounted to today\'s value and summed.',
            '<strong>Payback</strong>: how long until cumulative gains repay the investment.'),
        'intermediate': '''
<p><strong>Why single points are low.</strong> Work items have long right tails (things rarely go much better than planned, but can go much worse), and risks add whole chunks of work. In the lab, the sum of most-likely values was 152 person-weeks; ranges alone moved P80 to 196 and three named risks to 223. Fund at P80 and manage to P50.</p>
<p><strong>TCO is a comparison.</strong> Compare the change against the realistic alternative, not against zero. Staying on premises here meant a 1,400k hardware refresh in year 2, growing run cost and eight platform staff. Moving meant migration labour, six months of running both platforms, cloud run cost that grows with volume but improves with tuning, and four platform staff.</p>
<p><strong>Hard and soft.</strong> Hard savings are costs that disappear from a budget (hardware, licences, support, roles not backfilled). Soft benefits are real but harder to bank (analyst hours, faster decisions). Show NPV both ways; a case that is positive on hard savings alone is much harder to argue with.</p>''',
        'advanced': '''
<p><strong>Tornado analysis.</strong> Move each input by ±20% and rank the change in NPV. The top bars are where to spend effort on better data: here year-one cloud run cost (±654k), analyst hours saved (±442k) and post-migration platform staff (±383k). Inputs at the bottom need little debate.</p>
<p><strong>Break-even points.</strong> Instead of defending one number, state how wrong an input can be before the case fails: "cloud run cost can be 82% higher than estimated before the hard-savings NPV reaches zero." Finance teams trust margins more than precision.</p>
<p><strong>People costs.</strong> The staffing assumption (8 to 4 platform engineers) is a large lever and a sensitive one. Say what happens to people: redeployed to data products, not backfilled after leavers, or retrained. Unspoken headcount savings are rarely realised.</p>''',
        'architect': '''
<p><strong>Business case structure.</strong> Recommendation; the alternative compared; five-year TCO table; one-off investment; NPV, payback and ROI both with and without soft benefits; tornado and break-even; risks and how the estimate covers them; decision and funding needed. Agree the discount rate and cost rates with finance before you start.</p>
<p><strong>Tracking.</strong> Record the assumptions with owners. After approval, track actuals against P50 and P80 monthly, and re-forecast when a named risk occurs. Post-implementation review at 12 months compares realised savings with the case.</p>
<p><strong>Honesty.</strong> Do not tune assumptions until the answer looks good. Show the inputs that hurt the case; reviewers will find them anyway.</p>''',
    },
    'diagrams': [
        {'id': 'estimate', 'title': 'From single point to P80',
         'caption': 'Person-weeks for the migration.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="es-t es-d" class="dg">
<title id="es-t">Estimate growth</title>
<desc id="es-d">Sum of most-likely values 152 person-weeks; PERT means 166; simulation P80 without risks 196; P50 with risks 202; P80 with risks 223.</desc>
<text class="dg-txt" x="10" y="24">most likely sum</text><rect class="dg-box" x="200" y="12" width="273" height="14"/><text class="dg-mut" x="480" y="24">152</text>
<text class="dg-txt" x="10" y="50">PERT means</text><rect class="dg-box" x="200" y="38" width="298" height="14"/><text class="dg-mut" x="505" y="50">166</text>
<text class="dg-txt" x="10" y="76">P80 no risks</text><rect class="dg-box" x="200" y="64" width="352" height="14"/><text class="dg-mut" x="559" y="76">196</text>
<text class="dg-txt" x="10" y="102">P50 with risks</text><rect class="dg-box" x="200" y="90" width="363" height="14"/><text class="dg-mut" x="570" y="102">202</text>
<text class="dg-txt" x="10" y="128">P80 with risks</text><rect class="dg-acc" x="200" y="116" width="400" height="14"/><text class="dg-mut" x="606" y="128">223</text></svg>'''},
        {'id': 'tornado', 'title': 'Tornado: NPV change for ±20%',
         'caption': 'Thousands; largest effect at the top.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="tn-t tn-d" class="dg">
<title id="tn-t">Tornado chart</title>
<desc id="tn-d">Swings in NPV when each input moves 20% either way: year-one cloud run cost plus or minus 654; analyst hours saved 442; cloud platform staff 383; on-premises hardware refresh 240; dual running months 172; migration weeks 165.</desc>
<line class="dg-line" x1="400" y1="8" x2="400" y2="162"/>
<text class="dg-txt" x="10" y="24">cloud run year 1</text><rect class="dg-box" x="269" y="12" width="262" height="16"/>
<text class="dg-txt" x="10" y="50">analyst hours</text><rect class="dg-box" x="312" y="38" width="176" height="16"/>
<text class="dg-txt" x="10" y="76">cloud staff</text><rect class="dg-box" x="323" y="64" width="154" height="16"/>
<text class="dg-txt" x="10" y="102">hardware refresh</text><rect class="dg-box" x="352" y="90" width="96" height="16"/>
<text class="dg-txt" x="10" y="128">dual running</text><rect class="dg-box" x="366" y="116" width="68" height="16"/>
<text class="dg-txt" x="10" y="154">migration weeks</text><rect class="dg-acc" x="367" y="142" width="66" height="16"/></svg>'''},
    ],
    'lab': {
        'goal': 'Produce a ranged estimate with risks, a five-year TCO comparison, NPV, payback and ROI with and without soft benefits, a tornado analysis and a break-even point.',
        'setup': '<p>Python 3.10 or later, standard library only. <code>tco.py</code> holds six work packages with three-point estimates, three named risks, a seeded Monte Carlo (triangular distributions), five-year cost models for staying and migrating, benefits, NPV, payback, ROI, tornado and break-even by bisection. Figures are thousands; cost per person-week is 4.0.</p>',
        'steps': [
            '<strong>Run</strong> <code>python tco_lab.py</code>. Which number would you put in the funding request, and why?',
            '<strong>Remove</strong> the hardware refresh (it was already bought). What happens to NPV and payback?',
            '<strong>Change</strong> cloud platform staff from 4 to 6. Is the case still positive on hard savings?',
            '<strong>Add</strong> a fourth risk ("regulator requests parallel run for 3 more months") and re-run.',
        ],
        'code': [
            tested('tco.py: estimate, TCO, NPV and sensitivity', 'tco_roi/tco.py'),
            tested('tco_lab.py', 'tco_roi/tco_lab.py', 'tco_roi/tco_lab'),
            tested('test_tco.py', 'tco_roi/test_tco.py'),
            snippet('Assumptions register (untested)', '''assumption,                     value,      owner,             evidence,                 review
cloud run cost year 1,          650k,       platform lead,     2-week metered pilot,     monthly
volume growth,                  25%/yr,     data owner,        3-year trend,             quarterly
platform staff after migration, 4 FTE,      head of data,      org plan agreed with HR,  at go-live
discount rate,                  8%,         finance,           corporate policy,         yearly''', 'text', 'untested'),
        ],
        'verify': ul('152 most likely; P50 202, P80 223 with risks; funded at 892k.', 'Five-year: stay 11,975k, migrate 8,392k; investment 1,822k.',
                     'NPV 4,896k with soft benefit, 2,688k hard only; payback 1.5 years hard only.', 'Top tornado input: cloud run year 1 (±654k); break-even +82%.'),
        'extend': ul('Make cloud run cost uncertain too and simulate NPV.', 'Add an exit cost at year 5 for both options.', 'Compare a third option: re-platform on premises.'),
    },
    'scenarios': [
        {'id': 'sc-under', 'title': 'The 152-week plan', 'industry': 'Telecom', 'kind': 'Estimation', 'context': 'A migration was approved on the sum of most-likely estimates.', 'architecture': 'Hadoop to lakehouse.', 'volume': '120 feeds, 300 jobs.',
         'problem': 'The programme overran by 40% and needed a second funding round.', 'symptoms': ul('Undocumented feeds discovered.', 'Data quality worse than sampled.'), 'impact': 'Credibility loss with finance.',
         'investigation': ol('Compare actuals with estimates per package.', 'Which risks occurred?'), 'root_cause': 'Single-point estimate with no ranges or risk allowance.', 'mitigation': 'Re-forecast with ranges.',
         'solution': 'Three-point estimates per package, named risks with probabilities, simulation, fund at P80, manage to P50, monthly re-forecast.',
         'steps': ol('Ranges.', 'Risks.', 'Simulate.', 'Fund at P80.', 'Track.'),
         'code': snippet('Estimate summary for the steering pack (untested)', '''Migration effort: P50 202 person-weeks, P80 223 (funded).
Covers: ranges on six packages; named risks: undocumented feeds (50%), poor source quality (35%), key leaver (20%).
Not covered: scope changes; regulator-mandated parallel running beyond 6 months.''', 'text', 'untested'),
         'alternatives': ul('Fixed-price partner contract.'), 'tradeoffs': 'Higher headline number.', 'validation': 'Actuals within P80.', 'monitoring': 'Monthly re-forecast.',
         'interview': '"I report P50 and P80 and say which risks the gap covers."'},
        {'id': 'sc-soft', 'title': 'The case built on analyst hours', 'industry': 'Retail', 'kind': 'Business case', 'context': 'A platform case relied on analyst time saved.', 'architecture': 'Semantic layer and self-service.', 'volume': '400 analysts.',
         'problem': 'Finance rejected the case.', 'symptoms': ul('Two-thirds of NPV from soft benefits.', 'No budget line reduced.'), 'impact': 'Project not funded.',
         'investigation': ol('Split hard and soft.', 'Find hard savings.'), 'root_cause': 'Soft benefits presented as cash.', 'mitigation': 'Rework.',
         'solution': 'Show NPV on hard savings first (licence and hardware decommissioning, avoided refresh), soft benefits second with a stated method; tie soft benefits to a measurable outcome.',
         'steps': ol('Hard savings.', 'Soft with method.', 'Both NPVs.', 'Measures.'),
         'code': snippet('Two-line summary (untested)', '''NPV over 5 years at 8%: 2.7m on hard savings alone (payback 1.5 years).
With analyst time valued at 60/hour for 12,000 hours a year: 4.9m.''', 'text', 'untested'),
         'alternatives': ul('Pilot to measure the soft benefit.'), 'tradeoffs': 'Smaller headline.', 'validation': 'Approved.', 'monitoring': 'Hours saved measured.',
         'interview': '"If it pays back on hard savings, the soft benefits are upside."'},
        {'id': 'sc-run', 'title': 'Cloud bill above the case', 'industry': 'Insurance', 'kind': 'Sensitivity', 'context': 'Year-one cloud run cost came in 35% above the estimate.', 'architecture': 'Cloud warehouse.', 'volume': 'Growing.',
         'problem': 'The CFO asked whether the business case still held.', 'symptoms': ul('Higher compute use.', 'No committed-use discounts yet.'), 'impact': 'Scrutiny of the programme.',
         'investigation': ol('Compare with break-even.', 'Tuning backlog.'), 'root_cause': 'Run cost estimated without a pilot; tuning not started.', 'mitigation': 'FinOps review.',
         'solution': 'Answer with the break-even (case holds up to +82%), show the tuning plan and committed-use discount, re-forecast NPV.',
         'steps': ol('Break-even.', 'Tuning plan.', 'Re-forecast.'),
         'code': snippet('CFO answer (untested)', '''Run cost is 35% above plan. The case holds on hard savings up to +82%; re-forecast NPV 1.8m (was 2.7m).
Actions: committed-use discount from March (-15%), storage tiering (-8%), top-10 query tuning.''', 'text', 'untested'),
         'alternatives': ul('Scale back scope.'), 'tradeoffs': 'Lower NPV.', 'validation': 'Run cost trending down.', 'monitoring': 'Monthly cost per workload.',
         'interview': '"I state how wrong each key input can be before the case fails."'},
    ],
    'questions': [
        Q(1, 'E', 'three', 'Conceptual', 'What is a three-point estimate?', 'Range.', 'Optimistic, most likely and pessimistic values for one item.', 'Estimation.', 'Three people guess.', 'Single points.', 'Range.'),
        Q(2, 'E', 'p80', 'Conceptual', 'What does P80 mean?', 'Probability.', 'A value with an 80% chance of not being exceeded.', 'Estimation.', '80% of the work.', 'Confusing with progress.', 'Percentile.'),
        Q(3, 'E', 'tco', 'Multiple choice', 'Which is most often missing from TCO comparisons?', 'People.', 'Platform staff and dual running costs.', 'TCO.', 'Licences.', 'Run cost only.', 'All costs.', '#concepts',
          options=['Platform staff and dual running', 'Licence fees', 'Compute', 'Storage'], answer=0),
        Q(4, 'E', 'npv', 'Conceptual', 'Why discount future savings in NPV?', 'Time value.', 'Money later is worth less than money now; the discount rate reflects the cost of capital.', 'Finance.', 'Inflation only.', 'Adding raw sums.', 'Present value.'),
        Q(5, 'I', 'gap', 'Scenario', 'Why did P80 (223) exceed the most-likely sum (152) by so much?', 'Tails and risks.', 'Right-skewed ranges add expected overrun, and three named risks add whole blocks of work.', 'Lab.', 'Bad luck.', 'Ignoring skew.', 'Skew plus risks.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write NPV for yearly flows starting at year 1.', 'Discount.', 'def npv(flows, rate):\n    return sum(f / (1 + rate) ** year for year, f in enumerate(flows, 1))', 'Finance.', 'Undiscounted sum.', 'Starting at year 0 by mistake.', 'Discount each year.', '#lab',
          output='   hard savings only:         NPV 2,688k, payback 1.5 years, ROI 197%'),
        Q(7, 'I', 'hard', 'Conceptual', 'What is the difference between hard and soft benefits?', 'Budget.', 'Hard savings remove a cost from a budget; soft benefits are real but not banked as cash.', 'Business case.', 'No difference.', 'Soft as cash.', 'Separate them.'),
        Q(8, 'I', 'compare', 'Scenario', 'Why compare against "stay" and not against zero?', 'Alternative.', 'Staying also costs money (refresh, growth, people); the decision is between options.', 'TCO.', 'Zero is simpler.', 'Ignoring status quo costs.', 'Alternatives.', '#lab'),
        Q(9, 'A', 'tornado', 'Architecture design', 'How do you use a tornado chart in a business case?', 'Focus.', 'Rank inputs by NPV swing; improve evidence for the top ones; state break-even points for them.', 'Sensitivity.', 'Decoration.', 'Equal attention to all inputs.', 'Focus.', '#lab'),
        Q(10, 'A', 'people', 'Scenario', 'The case assumes platform staff fall from 8 to 4. How do you handle this?', 'Explicit.', 'State what happens to people (redeployment, attrition), agree with HR and the head of data, and show the case if staff stay at 6.', 'People.', 'Hide it.', 'Unspoken headcount savings.', 'Explicit plan.', '#concepts'),
        Q(11, 'A', 'fund', 'Technology selection', 'Fund at P50 or P80?', 'Risk appetite.', 'Fund at P80 with a managed contingency, manage delivery to P50, release unused contingency.', 'Funding.', 'P50 only.', 'Padding every task.', 'P80 funding.', '#lab'),
        Q(12, 'A', 'track', 'Configuration', 'What do you track after approval?', 'Actuals.', 'Actuals against P50/P80, risk occurrence, assumptions register, monthly re-forecast, 12-month benefits review.', 'Governance.', 'Nothing.', 'Approve and forget.', 'Track.', '#concepts'),
        Q(13, 'X', 'board', 'Architecture design', 'Build the business case for a three-year data platform modernisation.', 'Structure.', 'Options compared, five-year TCO, investment at P80, NPV hard and soft, payback, tornado, break-evens, risks, assumptions with owners, funding ask, tracking plan.', 'Synthesis.', 'One-page cost.', 'Optimistic single numbers.', 'Full case.', '#concepts'),
        Q(14, 'X', 'challenge', 'Scenario', 'The CFO says your cloud estimate is too optimistic. Respond.', 'Margins.', 'Show the evidence (pilot), the break-even (+82%), the tuning plan, and offer to re-run with their figure.', 'Communication.', 'Defend the number.', 'Arguing precision.', 'Margins.', '#scenarios'),
        Q(15, 'X', 'ethics', 'Open-ended', 'How do you avoid a business case that is tuned to get approval?', 'Integrity.', 'Agree method and rates with finance first, show inputs that hurt, publish sensitivities, record assumptions with owners and review actuals.', 'Judgement.', 'Optimism is normal.', 'Tuning until it works.', 'Transparent method.', '#concepts'),
    ],
    'mistakes': [
        M('Single-point estimates', 'Simple.', 'Overruns.', 'Ranges, risks, P80.', 'Tiny tasks.'),
        M('Comparing against zero', 'Bigger savings.', 'Misleading case.', 'Compare with staying.', 'Greenfield.'),
        M('Forgetting dual running', 'Optimism.', 'Year-one shock.', 'Include overlap months.', 'Big-bang cut-over.'),
        M('Soft benefits as cash', 'Big NPV.', 'Finance rejects.', 'Hard first, soft second.', 'None.'),
        M('Hidden headcount savings', 'Awkward topic.', 'Not realised.', 'Explicit people plan.', 'None.'),
        M('Defending one number', 'Confidence.', 'Fragile.', 'Break-even margins.', 'None.')],
    'decision': {'intro': 'Which tool for which question?', 'rows': [
        ('How long and how much?', 'Three-point estimates, risks, P50/P80', 'Honest ranges.'),
        ('Is it cheaper?', 'Five-year TCO against staying', 'Includes people, refresh, overlap.'),
        ('Is it worth it?', 'NPV, payback, ROI hard and soft', 'Finance-ready.'),
        ('What matters most?', 'Tornado', 'Focus evidence.'),
        ('How wrong can we be?', 'Break-even', 'Margins over precision.')]},
    'assessment': {
        'quiz': [
            Z('P80', 'P80 with risks (person-weeks)?', ['223', '152', '166', '196'], 'Fund here.'),
            Z('Stay', 'Five-year cost of staying?', ['11,975k', '8,392k', '2,880k', '1,822k'], 'Includes refresh.'),
            Z('Hard', 'NPV on hard savings?', ['2,688k', '4,896k', '6,462k', '892k'], 'No soft benefit.'),
            Z('Top', 'Most sensitive input?', ['Cloud run year 1', 'Volume growth', 'Migration weeks', 'Discount rate'], '±654k.'),
            Z('BE', 'Break-even rise in cloud run cost?', ['+82%', '+20%', '+35%', '+150%'], 'Margin.'),
            Z('Pay', 'Payback on hard savings?', ['1.5 years', '3 years', '0.5 years', '5 years'], 'Year 2 refresh avoided.')],
        'assignment': '<p>For a change you are proposing, write three-point estimates and three named risks, run the simulation, build a five-year TCO against the status quo, calculate NPV hard and soft, run a tornado, and state two break-even points. Present it on two pages.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: estimate 3, TCO 3, NPV and sensitivity 2, presentation 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Ranges and risks, not points.', 'Fund at P80.', 'Compare with staying.', 'Include people and dual running.', 'Hard first, soft second.', 'Tornado and break-even.'],
        'terms': [('PERT mean', '(O + 4M + P) / 6.'), ('P80', '80th percentile.'), ('TCO', 'Total cost of ownership.'), ('NPV', 'Discounted sum of net flows.'), ('Payback', 'Time to recover investment.')],
        'configs': [('PACKAGES', 'tco.py', 'Three-point estimates'), ('RISKS', 'tco.py', 'Named risks'), ('BASE', 'tco.py', 'TCO inputs'), ('discount_rate', 'BASE', 'From finance')],
        'practices': ['Assumptions register with owners.', 'Monthly re-forecast.', '12-month benefits review.', 'Agree rates with finance first.'],
        'talking': ['Fund at P80, manage to P50.', 'If it pays on hard savings, soft is upside.', 'Margins beat precision.']},
    'references': [
        {'title': 'FinOps Foundation: FinOps Framework', 'url': 'https://www.finops.org/framework/', 'version': 'current', 'note': 'Cloud cost management and forecasting.'},
        {'title': 'Steve McConnell: Software Estimation (overview)', 'url': 'https://www.construx.com/books/software-estimation-demystifying-the-black-art/', 'version': '2006', 'note': 'Ranges and the cone of uncertainty.'},
        {'title': 'Investopedia: Net present value', 'url': 'https://www.investopedia.com/terms/n/npv.asp', 'version': 'current', 'note': 'NPV definition and use.'},
        {'title': 'Gartner glossary: Total cost of ownership', 'url': 'https://www.gartner.com/en/information-technology/glossary/total-cost-of-ownership-tco', 'version': 'current', 'note': 'TCO definition.'}],
}
