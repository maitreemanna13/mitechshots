"""Chapter: Cost and FinOps for cloud data platforms: tagging, showback, commitments, Spot and budgets (Module 11).

Original explanations, examples and diagrams. Tested code: tools/course_code/aws_cost (boto3 against moto for tags and
budgets; cost models in Python with illustrative prices). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'cost-finops',
    'title': 'Cost and FinOps for Cloud Data Platforms: Tagging, Showback, Commitments, Spot and Budgets',
    'description': 'Making data platform spend visible and owned: tag compliance, showback, unit costs, sizing '
                   'commitments, Spot trade-offs and forecast budgets.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10, boto3 1.34, moto 5.2.7. Prices and discounts in the lab are illustrative assumptions; check AWS pricing pages and your bill.',
    'lab_minutes': 45,
    'prerequisites': ['Observability and audit (this module).', 'Capacity planning (Module 10).'],
    'objectives': [
        'Find untagged resources and measure tag compliance across services.',
        'Allocate direct and shared costs to teams and compute a unit cost.',
        'Size a compute commitment from hourly usage, and explain why over-commitment loses money.',
        'Decide when Spot is worth it once interrupted work is counted.',
        'Set budgets that alert on forecasts, not just on spend already made.',
    ],
    'why': '<p>Calder Mutual\'s data platform bill grew 40% in a year and nobody could say which team caused it. A finance push to "buy Savings Plans" nearly committed the company to its peak usage. Scratch buckets and proof-of-concept streams ran for months without an owner.</p>'
           '<p>The lab creates resources in moto and reads their tags from each service: 3 of 7 miss a required tag, and 11.8% of spend cannot be allocated. Showback splits USD 2,600 of shared costs by direct spend, and the unit cost is USD 7.31 per 1,000 claims. Over 30 days of hourly compute, a commitment that covers the baseline saves 20.9%; committing at USD 70 an hour costs 26.7% more than paying on demand. The lab\'s prices are illustrative.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'FinOps Practitioner'],
    'outcomes': ['A tagging standard and check.', 'A showback model.', 'A commitment policy.'],
    'concepts': {
        'simple': ul(
            '<strong>FinOps</strong>: engineering, finance and product sharing responsibility for cloud spend: inform, optimise, operate.',
            '<strong>Cost allocation tags</strong>: tags such as <code>team</code> and <code>env</code> that, once activated in billing, let you split the bill.',
            '<strong>Showback</strong>: reporting each team\'s costs to them (chargeback moves the money too).',
            '<strong>Commitments</strong>: Savings Plans and reservations trade a promise of spend for lower rates.',
            '<strong>Spot</strong>: spare capacity at a deep discount that AWS can reclaim with short notice.'),
        'intermediate': '''
<p><strong>Tags first.</strong> Without owner tags you cannot allocate cost. Enforce them with tag policies in AWS Organizations and checks in infrastructure code, and measure compliance from each service\'s inventory: tag-based search only finds what is already tagged. The lab finds a scratch bucket with no tags, a ledger without <code>env</code>, and a proof-of-concept stream without <code>team</code>.</p>
<p><strong>Showback with shared costs.</strong> Allocate direct costs by tag; split shared costs (NAT, the catalog, support) by a driver such as direct spend or usage; report unallocated spend as its own line so it gets fixed. In the lab, claims carries USD 8,120 after its share; unallocated is USD 1,550, 11.8% of the total.</p>
<p><strong>Unit economics.</strong> Divide cost by a business unit, such as claims processed or active policies: USD 7.31 per 1,000 claims in the lab. A rising total with a falling unit cost is growth; a rising unit cost is a problem.</p>''',
        'advanced': '''
<p><strong>Size commitments from the floor, not the peak.</strong> A commitment is paid every hour whether used or not. Raising it is worth it only while usage exceeds the covered level in more than (1 − discount) of hours: 70% of hours at an assumed 30% discount. The lab\'s usage never drops below USD 40 an hour but exceeds it in only about 40% of hours, so the best commitment is USD 28 an hour (covering exactly 40 at 30% off): 20.9% saving. Half that saves 10.4%; USD 70 an hour costs 26.7% more than on demand.</p>
<p><strong>Spot with rework.</strong> Spot\'s saving shrinks as interrupted work is redone. At an assumed 65% discount, 5% rework still saves 63%, 60% rework saves 44%. Make Spark jobs Spot-friendly: diversified instance types, on-demand drivers, checkpointed stages, and retries.</p>
<p><strong>Forecast budgets.</strong> AWS Budgets can alert when the forecast exceeds a threshold. On day 10, USD 6,100 spent projects to USD 18,910 of a USD 20,000 budget and alerts at 80%; USD 4,500 does not. Cost Anomaly Detection catches sudden jumps that budgets miss.</p>''',
        'architect': '''
<p><strong>Design for cost.</strong> The biggest savings are architectural: partitioned columnar data (Athena scans), lifecycle and Intelligent-Tiering for S3, endpoints instead of NAT, right-sized warehouses that pause or scale to zero, and serverless for spiky work. Each earlier chapter in this module has its cost lever.</p>
<p><strong>Operate the loop.</strong> Monthly reviews by team with unit costs and top changes; owners for every resource; clean-up of idle resources; a commitment portfolio reviewed quarterly against the usage floor.</p>
<p><strong>Data on cost.</strong> Export detailed billing data (AWS Data Exports, formerly the Cost and Usage Report) to S3 and query it with Athena. Treat it as a data product with its own model and tests.</p>
<p><strong>Incentives.</strong> Showback changes behaviour when teams see their numbers next to their delivery metrics; budgets without owners do not.</p>''',
    },
    'diagrams': [
        {'id': 'commit', 'title': 'Commitment level against saving',
         'caption': 'From the lab: 30 days of hourly compute at an assumed 30% discount.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="cm-t cm-d" class="dg">
<title id="cm-t">Saving by commitment</title>
<desc id="cm-d">Committing 0 dollars an hour saves 0 percent, 14 saves 10.4 percent, 28 saves 20.9 percent and is best because it covers the 40 dollar baseline, 42 saves 10.4 percent, and 70 loses 26.7 percent.</desc>
<line class="dg-line" x1="40" y1="120" x2="620" y2="120"/><text class="dg-mut" x="10" y="124">0%</text>
<rect class="dg-box" x="140" y="100" width="60" height="20"/><rect class="dg-acc" x="250" y="80" width="60" height="40"/><rect class="dg-box" x="360" y="100" width="60" height="20"/><rect class="dg-warn" x="470" y="120" width="60" height="51"/>
<g class="dg-txt"><text x="40" y="112">0: 0%</text><text x="140" y="94">10.4%</text><text x="250" y="74">20.9%</text><text x="360" y="94">10.4%</text><text x="470" y="186">−26.7%</text></g>
<g class="dg-mut"><text x="140" y="140">USD 14/h</text><text x="250" y="140">USD 28/h</text><text x="360" y="140">USD 42/h</text><text x="540" y="150">USD 70/h</text><text x="40" y="204">best: covers the 40/h floor; usage is above it in only about 40% of hours</text></g></svg>'''},
        {'id': 'show', 'title': 'Showback with shared costs',
         'caption': 'From the lab, illustrative monthly USD.',
         'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="sb-t sb-d" class="dg">
<title id="sb-t">Cost by team</title>
<desc id="sb-d">After splitting 2,600 dollars of shared costs by direct spend: claims 8,120, analytics 3,093, platform 387, and unallocated 1,550, which is 11.8 percent of 13,150.</desc>
<g class="dg-mut"><text x="10" y="34">claims</text><text x="10" y="70">analytics</text><text x="10" y="106">platform</text><text x="10" y="142">unallocated</text></g>
<rect class="dg-acc" x="110" y="20" width="406" height="20" rx="2"/><rect class="dg-box" x="110" y="56" width="155" height="20" rx="2"/><rect class="dg-box" x="110" y="92" width="19" height="20" rx="2"/><rect class="dg-warn" x="110" y="128" width="78" height="20" rx="2"/>
<g class="dg-txt"><text x="524" y="35">8,120</text><text x="273" y="71">3,093</text><text x="137" y="107">387</text><text x="196" y="143">1,550 (11.8%)</text></g>
<text class="dg-mut" x="10" y="172">unit cost: USD 7.31 per 1,000 claims</text></svg>'''},
    ],
    'lab': {
        'goal': 'Check tag compliance in moto, produce showback and a unit cost, size a commitment, weigh Spot, and set a forecast budget.',
        'setup': '<p>Python 3.10 or later and <code>pip install "moto[s3,dynamodb,kinesis,budgets]==5.2.7" boto3</code>. No AWS account is used. Every price, discount and cost in the lab is an illustrative assumption. moto stores budgets but computes no spend, so forecasts run in Python.</p>',
        'steps': [
            '<strong>Run</strong> <code>python cost_lab.py</code>. Who should own each non-compliant resource, and what would you do with each?',
            '<strong>Change</strong> the shared-cost driver from direct spend to an even split. Who gains and who loses?',
            '<strong>Change</strong> the discount to 50% and find the new best commitment. Why does it move?',
            '<strong>Add</strong> a weekend batch to the hourly usage and re-size the commitment.',
            '<strong>Find</strong> the rework percentage at which Spot stops saving money at a 65% discount.',
            '<strong>Write</strong> a one-page cost policy: required tags, showback cadence, commitment rule, Spot rule, budgets.',
        ],
        'code': [
            tested('cost.py: tags, allocation, commitments, Spot, budgets', 'aws_cost/cost.py'),
            tested('aws_local.py: boto3 against moto', 'aws_cost/aws_local.py'),
            tested('cost_lab.py', 'aws_cost/cost_lab.py', 'aws_cost/cost_lab'),
            tested('test_cost.py', 'aws_cost/test_cost.py'),
        ],
        'verify': ul('57% tag compliance; three resources listed.', 'Unallocated 11.8%; USD 7.31 per 1,000 claims.', 'Best commitment USD 28/h, 20.9% saving; USD 70/h loses 26.7%.', 'Forecast alert at USD 18,910.'),
        'extend': ul('Load a sample billing export into SQLite and rebuild the showback from it.', 'Add S3 lifecycle tiering with retrieval costs to the model.'),
    },
    'scenarios': [
        {'id': 'sc-commit', 'title': 'Committing to the peak', 'industry': 'Insurance', 'kind': 'Commitments', 'context': 'Finance proposed Savings Plans at average-plus usage.', 'architecture': 'Spiky batch and office-hours compute.', 'volume': 'USD 41,340 a month on demand.',
         'problem': 'The proposed commitment exceeded usage most hours.', 'symptoms': ul('Modelled utilisation well under 100%.'), 'impact': 'Would have cost more than on demand.',
         'investigation': ol('Modelled hourly usage against commitment levels.'), 'root_cause': 'Sizing from averages, not the floor.', 'mitigation': 'Paused the purchase.',
         'solution': 'Commit to the floor; review quarterly; cover peaks with on-demand and Spot.',
         'steps': ol('Export hourly usage.', 'Model levels.', 'Buy in steps.'), 'code': snippet('Rule of thumb', '''raise the commitment while usage exceeds the covered level
in more than (1 - discount) of hours''', 'text'),
         'alternatives': ul('Shorter terms or no-upfront options.'), 'tradeoffs': 'Less saving, less risk.', 'validation': 'Utilisation near 100%.', 'monitoring': 'Coverage and utilisation reports.',
         'interview': '"Commit to the floor, not the peak."'},
        {'id': 'sc-tags', 'title': 'The bill nobody owned', 'industry': 'Insurance', 'kind': 'Allocation', 'context': 'Teams created resources without owner tags.', 'architecture': 'Several accounts, no tag policy.', 'volume': '12% unallocated.',
         'problem': 'Growth could not be explained.', 'symptoms': ul('Large unallocated line.'), 'impact': 'No accountability.',
         'investigation': ol('Inventoried each service.'), 'root_cause': 'No required tags.', 'mitigation': 'Owners found by CloudTrail creators.',
         'solution': 'Tag policy and infrastructure-code checks; monthly showback with unallocated as its own line; idle clean-up.',
         'steps': ol('Define required tags.', 'Enforce.', 'Report.'), 'code': snippet('Compliance check', '''ratio, missing = compliance(inventory(s3, ddb, kin))
assert ratio == 1.0, missing''', 'python'),
         'alternatives': ul('Account per team for allocation.'), 'tradeoffs': 'Friction at creation.', 'validation': 'Compliance near 100%.', 'monitoring': 'Unallocated percentage.',
         'interview': '"Untagged spend is unowned spend."'},
        {'id': 'sc-spot', 'title': 'Spot that cost more than expected', 'industry': 'Retail', 'kind': 'Spot', 'context': 'Long Spark stages on one Spot instance type.', 'architecture': 'EMR on Spot.', 'volume': 'Illustrative.',
         'problem': 'Frequent interruptions reran whole stages.', 'symptoms': ul('Jobs taking twice as long.'), 'impact': 'Savings shrank; SLAs missed.',
         'investigation': ol('Measured rework per job.'), 'root_cause': 'No diversification or checkpoints.', 'mitigation': 'On-demand for urgent jobs.',
         'solution': 'Instance fleets with many types, on-demand primary and core nodes, shorter stages, checkpointing.',
         'steps': ol('Measure rework.', 'Diversify.', 'Checkpoint.'), 'code': snippet('Model', '''spot_cost = node_hours * (1 + rework) * rate * (1 - discount)''', 'python'),
         'alternatives': ul('Savings Plans for steady clusters.'), 'tradeoffs': 'Complexity.', 'validation': 'Rework under 10%.', 'monitoring': 'Interruptions per job.',
         'interview': '"Count the rework before counting the discount."'},
    ],
    'questions': [
        Q(1, 'E', 'finops', 'Conceptual', 'What are the FinOps phases?', 'Three.', 'Inform (visibility and allocation), optimise (rates and usage), operate (continuous governance).', 'A loop.', 'Cost cutting only.', 'One-off projects.', 'Inform, optimise, operate.'),
        Q(2, 'E', 'tags', 'Multiple choice', 'Why can tag-based search miss resources?', 'Untagged.', 'It only returns resources that have tags.', 'Inventory each service.', 'Config inventory.', 'Trusting search.', 'Only tagged returned.', '#lab',
          options=['It only returns tagged resources', 'It is too slow', 'It ignores S3', 'It needs a budget'], answer=0),
        Q(3, 'E', 'unit', 'Conceptual', 'What is a unit cost?', 'Per unit.', 'Cost divided by a business unit, such as USD per 1,000 claims.', 'Efficiency signal.', 'Cost per team.', 'Totals only.', 'Cost per business unit.'),
        Q(4, 'E', 'spot', 'Conceptual', 'What is the risk of Spot?', 'Interruption.', 'Capacity can be reclaimed with short notice, so work may be lost and redone.', 'Design for it.', 'On-demand fallback.', 'Spot for drivers.', 'Interruptions.'),
        Q(5, 'I', 'commit', 'Scenario', 'Usage is never below USD 40/h and exceeds it about 40% of hours. With a 30% discount, what commitment?', 'Floor.', 'USD 28/h (covers 40 on demand); going higher pays for unused commitment most hours.', 'Floor rule.', 'Layered terms.', 'Committing to the average.', 'USD 28/h.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write the hourly cost of a commitment that covers usage up to commit / (1 − discount).', 'Covered and overflow.', "def commitment_cost(usage, commit, discount):\n    covers = commit / (1 - discount)\n    return sum(commit + max(0.0, u - covers) for u in usage)", 'Cost model.', 'Utilisation report.', 'Ignoring unused hours.', 'Commit plus overflow.', '#lab',
          output='USD 32,700 for 28/h in the lab.'),
        Q(7, 'I', 'shared', 'Scenario', 'How do you allocate NAT and catalog costs?', 'Driver.', 'By a driver such as direct spend or usage share, documented and stable; show it as a separate line.', 'Fair and transparent.', 'Even split.', 'Hiding shared costs.', 'Allocate by driver.', '#lab'),
        Q(8, 'I', 'budget', 'Scenario', 'Day 10 spend is USD 6,100 on a USD 20,000 budget. Alert at 80% forecast?', 'Project.', 'Forecast 6,100 / 10 × 31 = 18,910 > 16,000: alert.', 'Act early.', 'Anomaly detection.', 'Alerting on actuals only.', 'Yes.', '#lab'),
        Q(9, 'A', 'rework', 'Scenario', 'At a 65% Spot discount, what rework makes Spot cost the same as on demand?', 'Break-even.', '(1 + r)(0.35) = 1 → r ≈ 186%.', 'Margins are wide, but SLAs matter.', 'Time cost too.', 'Ignoring rework.', 'About 186%.', '#lab'),
        Q(10, 'A', 'levers', 'Technology selection', 'Name the largest architectural cost levers for an AWS data platform.', 'Design.', 'Columnar partitioned data, S3 lifecycle and tiering, endpoints over NAT, pausing or serverless warehouses, Spot for batch, right-sized streams.', 'Design beats discounts.', 'Rate optimisation.', 'Only buying commitments.', 'Architecture first.', '#concepts'),
        Q(11, 'A', 'chargeback', 'Scenario', 'Showback or chargeback?', 'Maturity.', 'Start with showback to build trust in the data; move to chargeback when allocation is accurate and agreed.', 'Staged.', 'Budgets per team.', 'Chargeback on bad data.', 'Showback first.', '#concepts'),
        Q(12, 'A', 'export', 'Architecture design', 'How do you build a cost data product?', 'Billing export.', 'Data Exports to S3; Athena tables; models joining tags, accounts and business units; tests; dashboards per team.', 'Cost as data.', 'Third-party tools.', 'Spreadsheets.', 'Export, model, serve.', '#concepts'),
        Q(13, 'X', 'policy', 'Open-ended', 'Write the commitment policy for a growing platform.', 'Floor and review.', 'Commit to the measured floor in steps; target near-full utilisation; review quarterly; prefer flexible plans when architecture is changing.', 'Risk-managed.', 'Brokered reservations.', 'One large purchase.', 'Floor, steps, review.', '#lab'),
        Q(14, 'X', 'growth', 'Open-ended', 'The bill rose 40% in a year. How do you tell good growth from waste?', 'Units.', 'Compare with business volume via unit costs; break down by team and service; find idle and untagged resources; check rate coverage.', 'Unit economics.', 'Anomaly reports.', 'Cutting across the board.', 'Unit costs.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design FinOps for Calder Mutual\'s data platform.', 'Complete.', 'Required tags enforced; billing export modelled in Athena; monthly showback with unit costs; shared-cost drivers; commitment policy from the floor; Spot rules for batch; forecast budgets and anomaly detection; cost levers in design reviews.', 'End to end.', 'Finance-only process.', 'Budgets without owners.', 'Tags, showback, rates, budgets.', '#lab'),
    ],
    'mistakes': [
        M('Committing to averages', 'Bigger discount.', 'Paying for unused hours.', 'Commit to the floor.', 'Flat usage.'),
        M('Untagged resources', 'Speed.', 'Unowned spend.', 'Tag policies and checks.', 'Sandboxes with budgets.'),
        M('Spot without rework data', 'Headline discount.', 'Missed SLAs.', 'Measure rework; diversify.', 'Short tasks.'),
        M('Budgets on actuals only', 'Simple.', 'Late alerts.', 'Forecast alerts.', 'None.')],
    'decision': {'intro': 'Which lever for which cost problem?', 'rows': [
        ('Unknown owners', 'Tags and showback', 'Visibility.'),
        ('Steady baseline compute', 'Savings Plans to the floor', 'Rate.'),
        ('Interruptible batch', 'Spot with diversification', 'Rate.'),
        ('Scans and storage', 'Layout and lifecycle', 'Usage.'),
        ('Surprises', 'Forecast budgets and anomaly detection', 'Control.')]},
    'assessment': {
        'quiz': [
            Z('Comp', 'Tag compliance in the lab?', ['57%', '100%', '43%', '71%'], '4 of 7.'),
            Z('Unalloc', 'Unallocated share of spend?', ['11.8%', '0%', '25%', '5%'], 'From the lab.'),
            Z('Best', 'Best commitment in the lab?', ['USD 28/h', 'USD 70/h', 'USD 0/h', 'USD 42/h'], 'Covers the floor.'),
            Z('Over', 'Result of committing USD 70/h?', ['26.7% more than on demand', '20.9% saving', 'No change', '10.4% saving'], 'Unused commitment.'),
            Z('Spot', 'Saving with 60% rework at 65% discount?', ['44%', '65%', '0%', '63%'], 'From the lab.'),
            Z('Fcst', 'Forecast from USD 6,100 on day 10?', ['USD 18,910', 'USD 6,100', 'USD 20,000', 'USD 12,200'], 'Linear projection.')],
        'assignment': '<p>For a platform you know (or the lab\'s), define required tags and a compliance check, build showback with a shared-cost driver and a unit cost, size a commitment from a month of hourly usage with the floor rule, write a Spot rule with a rework limit, and set forecast budgets with owners.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: tags 2, showback 3, commitment 3, Spot and budgets 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Inform, optimise, operate.', 'Inventory each service for tags.', 'Shared costs by a stated driver.', 'Unit cost per business unit.', 'Commit to the floor.', 'Count Spot rework.'],
        'terms': [('Showback', 'Reporting costs to owners.'), ('Chargeback', 'Billing costs to owners.'), ('Savings Plan', 'Hourly spend commitment for lower rates.'), ('Coverage', 'Share of usage under commitment.'), ('Utilisation', 'Share of commitment used.')],
        'configs': [('Cost allocation tags', 'Billing console', 'Activate tags'), ('Tag policies', 'AWS Organizations', 'Enforce tag values'), ('FORECASTED notification', 'AWS Budgets', 'Alert early')],
        'practices': ['Monthly team reviews.', 'Quarterly commitment review.', 'Idle resource clean-up.', 'Cost levers in design reviews.'],
        'talking': ['Commit to the floor, not the peak.', 'Untagged spend is unowned spend.', 'Count the rework before the discount.']},
    'references': [
        {'title': 'FinOps Foundation: FinOps framework', 'url': 'https://www.finops.org/framework/', 'version': 'current', 'note': 'Phases and capabilities.'},
        {'title': 'AWS Billing: cost allocation tags', 'url': 'https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/cost-alloc-tags.html', 'version': 'current', 'note': 'Activating tags.'},
        {'title': 'Savings Plans user guide', 'url': 'https://docs.aws.amazon.com/savingsplans/latest/userguide/what-is-savings-plans.html', 'version': 'current', 'note': 'Commitments.'},
        {'title': 'Amazon EC2 Spot best practices', 'url': 'https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-best-practices.html', 'version': 'current', 'note': 'Diversification and interruptions.'},
        {'title': 'AWS Budgets', 'url': 'https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html', 'version': 'current', 'note': 'Forecast alerts.'},
        {'title': 'AWS Data Exports', 'url': 'https://docs.aws.amazon.com/cur/latest/userguide/what-is-data-exports.html', 'version': 'current', 'note': 'Billing data to S3.'}],
}
