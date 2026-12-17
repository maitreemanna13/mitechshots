"""Chapter: Cloud decision matrices: gates, weights, sensitivity, cost crossovers and decision records (Module 11).

Original explanations, examples and diagrams. Tested code: tools/course_code/decisions (pure Python). Scores and
prices are illustrative. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'cloud-decision-matrices',
    'title': 'Cloud Decision Matrices: Glue, EMR or Databricks; Redshift, Snowflake or BigQuery; Athena or Redshift',
    'description': 'Choosing Spark platforms, warehouses and SQL engines with must-have gates, weighted scores, '
                   'sensitivity checks, cost crossovers and decision records.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Prices in the lab are illustrative assumptions checked for plausibility on 2026-12-16.',
    'lab_minutes': 40,
    'prerequisites': ['Azure and Google Cloud equivalents (this module).', 'Architecture decision records and evaluation matrices (Module 5).'],
    'objectives': [
        'Separate must-have gates from weighted criteria.',
        'Build a weighted matrix and read its margin honestly.',
        'Find how much a weight must change to flip the decision.',
        'Compute a cost crossover between pay-per-query and capacity pricing.',
        'Write a decision record with robustness and a review trigger.',
        'Apply the method to Glue, EMR or Databricks, and to Redshift, Snowflake or BigQuery.',
    ],
    'why': '<p>Calder Mutual\'s BI engine choice became an argument between two camps, each with a spreadsheet whose weights favoured its own answer. One matrix even scored a self-managed engine first, although it could not enforce the Lake Formation rules the company relied on.</p>'
           '<p>The lab applies gates first: self-managed Trino is rejected because Lake Formation would not be enforced. The weighted scores give Redshift Serverless 3.90 against Athena 3.70, a real but modest lead. Sensitivity shows that cutting the concurrency or latency weight by 0.11, or raising cost by 0.21, flips the result to Athena. The cost check at Calder\'s workload (3,000 queries a day of 2 GB) is about USD 879 against USD 900 a month at illustrative prices. Cost does not decide, so latency and concurrency do, and the record says when to review.</p>',
    'roles': ['Data Architect', 'Enterprise Architect', 'Head of Data'],
    'outcomes': ['A gated matrix.', 'A sensitivity report.', 'A decision record.'],
    'concepts': {
        'simple': ul(
            '<strong>Gates</strong>: must-haves (compliance, Region, required integration). Fail one and the option is out, whatever its score.',
            '<strong>Criteria and weights</strong>: what matters and how much, agreed before scoring.',
            '<strong>Scores</strong>: 1 to 5 per option per criterion, with evidence for each.',
            '<strong>Sensitivity</strong>: how much the weights must change to change the answer.',
            '<strong>Decision record</strong>: the context, options, decision, reasons, and when to revisit.'),
        'intermediate': '''
<p><strong>Gates before weights.</strong> A weighted sum lets a high score elsewhere hide a disqualifying gap. In the lab, self-managed Trino scores well on cost and latency but fails "Lake Formation enforced"; gating removes it before any arithmetic.</p>
<p><strong>Agree weights first.</strong> Set weights with stakeholders before anyone sees scores, so nobody tunes weights to a favourite. Keep criteria few and independent; five is plenty.</p>
<p><strong>Read the margin.</strong> A lead of 0.20 on a 1-to-5 scale is real but modest; under 0.10 is a tie that the matrix cannot settle. The lab reports ties deterministically and labels close results "decide by measurement".</p>''',
        'advanced': '''
<p><strong>Sensitivity.</strong> Change one weight at a time until another option scores strictly higher. In the lab the winner holds unless concurrency or latency weight falls by 0.11, or cost, operations or governance rise by 0.21. If a plausible disagreement between stakeholders is larger than that, the decision depends on that disagreement, which is the thing to resolve.</p>
<p><strong>Replace scores with measurements where you can.</strong> Cost "4 versus 3" is weaker than a crossover. With illustrative prices of USD 5 per TB scanned and 8 RPU at USD 0.375 per RPU-hour, Athena becomes dearer than a warehouse active 12 hours a day above about 3,686 queries a day of 2 GB, but above only about 737 of 10 GB. Tiny queries hit the 10 MB minimum. A pilot measuring latency and concurrency beats arguing about scores.</p>
<p><strong>The same method elsewhere.</strong> For Calder\'s 10 TB-a-day batch, AWS Glue and Databricks on AWS tie at 3.90 with EMR Serverless at 3.80 and EMR on EC2 at 3.70: the matrix cannot choose, so a two-week pilot on real jobs measuring cost per run and engineer time should. For group BI, BigQuery fails Calder\'s gate of no cross-cloud egress for daily loads (its data lives in an AWS lake), and Snowflake on AWS leads Redshift 3.95 to 3.80, a modest lead to test with sensitivity. With different gates (data already in Google Cloud), BigQuery could easily win.</p>
<p><strong>Avoid false precision.</strong> Scores are judgements; two decimals do not make them precise. Show ranges or run the matrix with each stakeholder\'s weights.</p>''',
        'architect': '''
<p><strong>Decision records.</strong> Record context, gates, options, ranking, cost check, robustness and a review trigger ("when query volume or concurrency doubles, or in 12 months"). Future teams need the reasons, not just the answer.</p>
<p><strong>Reversibility sets the effort.</strong> One-way doors (a database for a system of record, an identity model) deserve pilots and wide review; two-way doors (a BI engine reading open tables) can be decided quickly and revisited, which is one benefit of keeping data in open formats.</p>
<p><strong>Reuse matrices.</strong> Keep a library of criteria and gates for common choices (SQL engine, stream, orchestrator, key-value store), so decisions across teams are comparable.</p>
<p><strong>Watch for bias.</strong> Familiarity, vendor relationships and sunk cost shape scores. Ask someone who prefers the other option to score too.</p>''',
    },
    'diagrams': [
        {'id': 'funnel', 'title': 'Gates, scores, sensitivity, measurement',
         'caption': 'From the lab: four options, one gated out, a modest lead, a cost check.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="fn-t fn-d" class="dg">
<title id="fn-t">Decision flow</title>
<desc id="fn-d">Four options enter. Gates reject self-managed Trino. Weighted scores rank Redshift Serverless 3.90, Athena 3.70, Redshift provisioned 3.50. Sensitivity shows a flip at a weight change of 0.11. A cost check shows 879 against 900 dollars a month, so latency and concurrency decide, and the decision record sets a review trigger.</desc>
<rect class="dg-box" x="10" y="40" width="120" height="70" rx="6"/><rect class="dg-warn" x="150" y="40" width="120" height="70" rx="6"/><rect class="dg-box" x="290" y="40" width="120" height="70" rx="6"/><rect class="dg-box" x="430" y="40" width="90" height="70" rx="6"/><rect class="dg-acc" x="540" y="40" width="90" height="70" rx="6"/>
<g class="dg-line"><line x1="130" y1="75" x2="150" y2="75"/><line x1="270" y1="75" x2="290" y2="75"/><line x1="410" y1="75" x2="430" y2="75"/><line x1="520" y1="75" x2="540" y2="75"/></g>
<g class="dg-txt"><text x="20" y="66">4 options</text><text x="160" y="66">gates</text><text x="300" y="66">weighted</text><text x="440" y="66">sensitivity</text><text x="550" y="66">record</text></g>
<g class="dg-mut"><text x="20" y="86">BI engines</text><text x="160" y="86">Trino out</text><text x="300" y="86">3.90 / 3.70 / 3.50</text><text x="440" y="86">flip at 0.11</text><text x="550" y="86">review</text><text x="10" y="140">cost check: USD 879 vs 900 a month, so latency and concurrency decide</text></g></svg>'''},
        {'id': 'cross', 'title': 'Pay-per-query against capacity',
         'caption': 'From the lab: queries a day above which Athena costs more; illustrative prices.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="cx-t cx-d" class="dg">
<title id="cx-t">Crossover queries per day</title>
<desc id="cx-d">Against a warehouse active 12 hours a day: 14,746 queries a day at 0.5 gigabytes each, 3,686 at 2 gigabytes, 737 at 10 gigabytes. Larger scans reach the crossover much sooner.</desc>
<g class="dg-mut"><text x="10" y="34">0.5 GB a query</text><text x="10" y="80">2 GB a query</text><text x="10" y="126">10 GB a query</text></g>
<rect class="dg-box" x="130" y="20" width="450" height="22" rx="2"/><rect class="dg-box" x="130" y="66" width="112" height="22" rx="2"/><rect class="dg-warn" x="130" y="112" width="22" height="22" rx="2"/>
<g class="dg-txt"><text x="588" y="36">14,746</text><text x="250" y="82">3,686</text><text x="160" y="128">737 queries a day</text></g>
<text class="dg-mut" x="10" y="162">warehouse active 12 h a day; Athena cheaper below each figure</text></svg>'''},
    ],
    'lab': {
        'goal': 'Choose a BI engine with gates, weights, sensitivity and a cost crossover, and produce a decision record.',
        'setup': '<p>Python 3.10 or later; standard library only. Scores and prices are illustrative assumptions; replace them with your evidence.</p>',
        'steps': [
            '<strong>Run</strong> <code>python decisions_lab.py</code>. Is the lead strong enough to decide without a pilot?',
            '<strong>Score</strong> the options yourself, then ask a colleague to set weights independently. Do you agree on the winner?',
            '<strong>Add</strong> a gate "supports 200 concurrent dashboard users" and score evidence for each option.',
            '<strong>Change</strong> the workload to 10 GB queries and recompute the cost check.',
            '<strong>Read</strong> part 6. What would a pilot between Glue and Databricks measure, and for how long?',
            '<strong>Reuse</strong> the matrix for a streaming choice (Kinesis, MSK, Firehose) with your own criteria.',
            '<strong>Write</strong> the decision record for your team, including the review trigger.',
        ],
        'code': [
            tested('matrix.py: gates, scores, sensitivity, costs, record', 'decisions/matrix.py'),
            tested('decisions_lab.py', 'decisions/decisions_lab.py', 'decisions/decisions_lab'),
            tested('test_matrix.py', 'decisions/test_matrix.py'),
        ],
        'verify': ul('Trino rejected at the gates.', 'Scores 3.90, 3.70 and 3.50; margin 0.20.', 'Flips at −0.11 (latency, concurrency) and +0.21 (others).', 'USD 879 against 900 a month in the cost check.', 'Glue and Databricks tie at 3.90; BigQuery gated out; Snowflake leads Redshift by 0.15.'),
        'extend': ul('Run the matrix with three stakeholders\' weights and report where they disagree.', 'Replace the cost score with the measured monthly cost, normalised to 1 to 5.'),
    },
    'scenarios': [
        {'id': 'sc-war', 'title': 'Two spreadsheets, two answers', 'industry': 'Insurance', 'kind': 'Decision process', 'context': 'Two teams scored BI engines with their own weights.', 'architecture': 'Athena versus Redshift.', 'volume': 'Months of debate.',
         'problem': 'Each matrix favoured its authors.', 'symptoms': ul('Weights changed after scoring.'), 'impact': 'Delay.',
         'investigation': ol('Compared weights.'), 'root_cause': 'Weights set after seeing scores.', 'mitigation': 'Escalation.',
         'solution': 'Gates and weights agreed first; scores with evidence; sensitivity reported; pilot where margins are thin.',
         'steps': ol('Agree gates and weights.', 'Score with evidence.', 'Report sensitivity.', 'Record.'), 'code': snippet('Order', '''gates -> weights (agreed) -> scores (evidence) -> sensitivity -> measurement -> record''', 'text'),
         'alternatives': ul('Delegated decision with a review date.'), 'tradeoffs': 'More upfront process.', 'validation': 'Stakeholder sign-off.', 'monitoring': 'Review trigger.',
         'interview': '"Agree the weights before anyone sees the scores."'},
        {'id': 'sc-gate', 'title': 'The winner that broke governance', 'industry': 'Banking', 'kind': 'Gates', 'context': 'A matrix ranked a self-managed engine first.', 'architecture': 'Lake Formation governed lake.', 'volume': 'Illustrative.',
         'problem': 'The engine could not enforce the access rules.', 'symptoms': ul('PII visible in a pilot.'), 'impact': 'Pilot stopped.',
         'investigation': ol('Checked integration.'), 'root_cause': 'A must-have treated as a weighted criterion.', 'mitigation': 'Removed the option.',
         'solution': 'Must-haves as gates before scoring.',
         'steps': ol('List must-haves.', 'Gate.', 'Score the rest.'), 'code': snippet('Gate', '''passed, rejected = gate(OPTIONS)
# Self-managed Trino on EC2: fails "Lake Formation enforced"''', 'python'),
         'alternatives': ul('Build the missing integration, then re-score.'), 'tradeoffs': 'Fewer options.', 'validation': 'Gate evidence.', 'monitoring': 'None.',
         'interview': '"A weighted sum hides a deal-breaker."'},
        {'id': 'sc-cost', 'title': 'Arguing about a cost score', 'industry': 'Retail', 'kind': 'Measurement', 'context': 'Teams disagreed whether pay-per-query was cheaper.', 'architecture': 'Athena or a warehouse.', 'volume': 'Varying query mix.',
         'problem': 'Scores of 3 or 4 settled nothing.', 'symptoms': ul('Opinions on cost.'), 'impact': 'Stalled decision.',
         'investigation': ol('Collected query counts and scan sizes.'), 'root_cause': 'Scoring what could be measured.', 'mitigation': 'None.',
         'solution': 'A cost crossover from the actual query mix, with a review when the mix changes.',
         'steps': ol('Measure the mix.', 'Compute crossover.', 'Decide and set a trigger.'), 'code': snippet('Crossover', '''crossover(gb_scanned=2, active_hours_per_day=12)   # about 3,686 queries a day''', 'python'),
         'alternatives': ul('A two-week pilot with billing data.'), 'tradeoffs': 'Prices change.', 'validation': 'Actual bills.', 'monitoring': 'Queries and scan per day.',
         'interview': '"Measure what you can; score only what you cannot."'},
    ],
    'questions': [
        Q(1, 'E', 'gate', 'Conceptual', 'What is a gate in a decision matrix?', 'Must-have.', 'A requirement an option must meet to be considered at all; it is not weighted.', 'Deal-breakers first.', 'Weighted criteria.', 'Weighting must-haves.', 'Must-have filter.'),
        Q(2, 'E', 'order', 'Multiple choice', 'When should weights be agreed?', 'Before.', 'Before anyone scores the options.', 'Avoid bias.', 'After a pilot.', 'After seeing scores.', 'Before scoring.', '#concepts',
          options=['Before scoring', 'After scoring', 'After the decision', 'Never'], answer=0),
        Q(3, 'E', 'margin', 'Conceptual', 'Two options score 3.72 and 3.70 out of 5. What does that tell you?', 'Tie.', 'Nothing decisive: within judgement error; decide by measurement or a pilot.', 'Honest reading.', 'Sensitivity.', 'Picking the 3.72.', 'A tie.'),
        Q(4, 'E', 'record', 'Conceptual', 'What belongs in a decision record?', 'Reasons.', 'Context, options, gates, ranking, decision, reasons, robustness, and when to review.', 'Memory.', 'Meeting notes.', 'The answer only.', 'Context to review.'),
        Q(5, 'I', 'cross', 'Scenario', 'At USD 5 per TB scanned, 2 GB queries, and a warehouse at USD 1,080 a month, where is the crossover?', 'Divide.', 'Per query ≈ 2/1024 × 5 = USD 0.00977; 1,080 / 0.00977 / 30 ≈ 3,686 queries a day.', 'Measured choice.', 'Concurrency limits.', 'Comparing list prices only.', 'About 3,686 a day.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write a function that removes options failing any must-have.', 'Filter.', "def gate(options):\n    passed, rejected = {}, {}\n    for name, o in options.items():\n        fails = [g for g, ok in o['gates'].items() if not ok]\n        (rejected if fails else passed)[name] = fails or o\n    return passed, rejected", 'Gates first.', 'Gate evidence.', 'Scoring everything.', 'Filter before scoring.', '#lab',
          output='Self-managed Trino rejected.'),
        Q(7, 'I', 'sens', 'Scenario', 'Cutting one weight by 0.11 flips the decision. What do you do?', 'Fragile.', 'Check whether stakeholders plausibly disagree by that much; if so, resolve that disagreement or measure the criterion in a pilot.', 'Robustness.', 'Scenario weights.', 'Ignoring sensitivity.', 'Resolve or measure.', '#lab'),
        Q(8, 'I', 'tie', 'Debugging', 'A matrix tool always picks the same option when scores tie. Why is that a problem?', 'Hidden tie-break.', 'It silently breaks ties by order or name; ties should be reported and decided by evidence.', 'Transparency.', 'Explicit tie rules.', 'Trusting the sort.', 'Report ties.', '#lab'),
        Q(9, 'A', 'measure', 'Scenario', 'Which criteria should be measured rather than scored?', 'Measurable.', 'Cost at your workload, latency and concurrency (by pilot), and operational effort (by runbook and incident history) where possible.', 'Evidence.', 'Proxies.', 'Scoring everything.', 'Cost, latency, concurrency.', '#concepts'),
        Q(10, 'A', 'door', 'Scenario', 'How does reversibility change how much effort a decision needs?', 'Doors.', 'One-way doors need pilots and wide review; two-way doors can be decided quickly and revisited.', 'Proportionate effort.', 'Time boxes.', 'Same process for all.', 'Effort by reversibility.', '#concepts'),
        Q(11, 'A', 'bias', 'Scenario', 'How do you reduce bias in scoring?', 'Others.', 'Evidence per score, independent scorers including someone who prefers another option, weights agreed first.', 'Fairness.', 'External review.', 'Scoring alone.', 'Independent, evidenced.', '#concepts'),
        Q(12, 'A', 'library', 'Technology selection', 'What should a reusable decision library contain?', 'Templates.', 'Gates and criteria per decision type, scoring guidance with evidence, cost models, past records and outcomes.', 'Comparable decisions.', 'Vendor reviews.', 'Starting from scratch.', 'Templates and records.', '#concepts'),
        Q(13, 'X', 'stakeholders', 'Open-ended', 'Three stakeholders\' weights give three winners. What now?', 'Values.', 'The disagreement is about values, not options; make it explicit, decide who owns the trade-off, or find an option that is acceptable under all three.', 'Governance.', 'Voting.', 'Averaging silently.', 'Surface the trade-off.', '#lab'),
        Q(14, 'X', 'review', 'Open-ended', 'What makes a good review trigger?', 'Measurable.', 'A measurable change that would alter the decision (volume, concurrency, price, a new gate) or a fixed date.', 'Living decisions.', 'Annual review.', 'Never revisiting.', 'Measurable triggers.', '#lab'),
        Q(15, 'X', 'design', 'Architecture design', 'Run Calder Mutual\'s BI engine decision.', 'Complete.', 'Gates (Iceberg on S3, Lake Formation, Region); agreed weights; evidenced scores; sensitivity; cost crossover at the measured mix; pilot latency and concurrency; record with review trigger.', 'End to end.', 'Vendor shoot-out.', 'Spreadsheet only.', 'Gate, score, test, measure, record.', '#lab'),
    ],
    'mistakes': [
        M('Weighting must-haves', 'One spreadsheet.', 'Deal-breakers hidden.', 'Gates first.', 'None.'),
        M('Weights after scores', 'Iteration.', 'Bias.', 'Agree weights first.', 'None.'),
        M('Reading ties as wins', 'Numbers look exact.', 'Arbitrary choices.', 'Report margins and sensitivity.', 'None.'),
        M('Scoring the measurable', 'Faster.', 'Opinion fights.', 'Measure cost and latency.', 'Early exploration.')],
    'decision': {'intro': 'How much process does a cloud decision need?', 'rows': [
        ('Two-way door, clear winner', 'Short record', 'Move fast.'),
        ('Two-way door, thin margin', 'Pilot, then record', 'Measure.'),
        ('One-way door', 'Full matrix, pilot, review', 'Hard to undo.'),
        ('Spark platform tie (Glue vs Databricks)', 'Pilot on real jobs', 'Cost per run, engineer time.'),
        ('Stakeholders disagree on weights', 'Escalate the trade-off', 'Values, not options.'),
        ('Must-have unmet', 'Reject or build it', 'Gate.')]},
    'assessment': {
        'quiz': [
            Z('Gate', 'Which option failed a gate?', ['Self-managed Trino', 'Athena', 'Redshift Serverless', 'None'], 'Lake Formation.'),
            Z('Win', 'Lab winner and score?', ['Redshift Serverless, 3.90', 'Athena, 3.70', 'Redshift provisioned, 3.50', 'Tie'], 'Margin 0.20.'),
            Z('Flip', 'Smallest flip in the lab?', ['−0.11 on concurrency or latency', '+0.50 on cost', 'None', '+0.01 on governance'], 'Strict flips.'),
            Z('Cost', 'Cost check at 3,000 queries of 2 GB a day?', ['USD 879 vs 900', 'USD 90 vs 900', 'USD 8,790 vs 900', 'Equal'], 'Illustrative.'),
            Z('X10', 'Crossover for 10 GB queries, warehouse 12 h a day?', ['About 737 a day', 'About 3,686', 'About 14,746', 'Never'], 'Bigger scans cross sooner.'),
            Z('Min', 'A 1 MB Athena query is billed as…', ['10 MB', '1 MB', '1 GB', 'Free'], 'Minimum.')],
        'assignment': '<p>Pick a real cloud choice in your work. Write gates and agreed weights, score with evidence, run sensitivity, replace at least one score with a measurement or cost crossover, and write the decision record with a review trigger. Ask one colleague to score independently and report differences.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: gates and weights 2, evidence 2, sensitivity 2, measurement 2, record 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Gates before weights.', 'Weights agreed before scores.', 'Margins under 0.10 are ties.', 'Sensitivity finds fragile decisions.', 'Measure cost and latency.', 'Records with review triggers.'],
        'terms': [('Gate', 'A must-have filter.'), ('Sensitivity', 'Change needed to flip a decision.'), ('Crossover', 'Volume where two pricing models cost the same.'), ('One-way door', 'Hard-to-reverse decision.'), ('Decision record', 'Written reasons and context.')],
        'configs': [('CRITERIA', 'matrix.py', 'Weights'), ('gates', 'matrix.py', 'Must-haves'), ('flip_point', 'matrix.py', 'Sensitivity')],
        'practices': ['Independent scorers.', 'Evidence per score.', 'Pilots for thin margins.', 'Reusable criteria libraries.'],
        'talking': ['A weighted sum hides a deal-breaker.', 'Agree weights before scores.', 'Measure what you can.']},
    'references': [
        {'title': 'AWS Prescriptive Guidance: architectural decision records', 'url': 'https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/introduction.html', 'version': 'current', 'note': 'ADR process.'},
        {'title': 'Michael Nygard: Documenting architecture decisions', 'url': 'https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions', 'version': '2011', 'note': 'Original ADR format.'},
        {'title': 'Amazon Athena pricing', 'url': 'https://aws.amazon.com/athena/pricing/', 'version': 'current', 'note': 'Per-data-scanned billing.'},
        {'title': 'Amazon Redshift Serverless billing', 'url': 'https://docs.aws.amazon.com/redshift/latest/mgmt/serverless-billing.html', 'version': 'current', 'note': 'RPU-hours.'}],
}
