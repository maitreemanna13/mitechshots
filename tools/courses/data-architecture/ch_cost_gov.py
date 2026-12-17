"""Chapter: Cost and resource governance (Module 15).

Original explanations, examples and diagrams. Tested code: tools/course_code/cost_gov (Python standard library).
All usage is generated; costs are illustrative units, not prices. Kestrel Freight is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'cost-resource-governance',
    'title': 'Cost and Resource Governance for Data Platforms',
    'description': 'Control platform spend with tag compliance, showback, budget forecasts, compute policies '
                   'and a waste finder for idle, oversized or wrongly typed compute.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Databricks system tables and policies shown as untested snippets.',
    'lab_minutes': 40,
    'prerequisites': ['Platform engineering for data: golden paths and self-service (this module).', 'Cost and FinOps for cloud data platforms (Module 11).'],
    'objectives': [
        'Make every cost attributable with enforced tags, and measure tag compliance.',
        'Build showback that allocates shared and untagged costs fairly.',
        'Forecast month-end spend against budgets and alert early.',
        'Prevent waste with compute policies, and find what is already wasted.',
        'Run cost governance as a shared practice (FinOps), not a monthly surprise.',
    ],
    'why': '<p>Kestrel Freight\'s data platform bill grew 60% in a quarter, and nobody could say why. A fifth of the spend had no team tag. An ad-hoc cluster with 8 nodes ran ten hours a day at 18% CPU with auto-termination off. A legacy nightly job ran on interactive compute, which costs more per hour than job compute. Each team assumed someone else was watching.</p>'
           '<p>Module 11 covered cloud FinOps in general: tagging, commitments, spot and budgets. This chapter applies it inside the data platform, where the platform team sets compute policies, allocates shared costs and finds waste in clusters and jobs.</p>'
           '<p>The lab works on 12 days of generated usage for 7 clusters, with costs in illustrative units. Tag compliance is 78.1%, and two clusters are untagged. Showback allocates the untagged cost to teams in proportion to their direct spend. The month-end forecast puts billing-data OVER budget, network-planning at warn and ops-analytics ok. The compute policy finds 6 violations. The waste finder suggests rightsizing two clusters and moving scheduled work to job compute, which saves about 46% of the forecast month.</p>',
    'roles': ['Data Platform Engineer', 'FinOps Analyst', 'Data Architect', 'Engineering Manager'],
    'outcomes': ['A tagging and showback model.', 'Budget forecasts with alerts.', 'Policies and a waste review routine.'],
    'concepts': {
        'simple': ul(
            '<strong>Tagging</strong>: label every resource with team, cost centre and environment, so that costs can be attributed.',
            '<strong>Showback</strong>: show each team its costs. <strong>Chargeback</strong>: bill them to the team\'s budget.',
            '<strong>Budget alert</strong>: a warning when spend, or forecast spend, crosses a threshold.',
            '<strong>Compute policy</strong>: limits on what clusters people can create (size, auto-termination, tags).'),
        'intermediate': '''
<p><strong>Tags are the foundation.</strong> Untagged spend cannot be acted on. Enforce tags at creation (compute policies, Terraform validation, the golden path of chapter 9), and measure compliance as a share of cost, not of resources. One large untagged cluster matters more than ten small ones.</p>
<p><strong>Shared costs.</strong> Some costs belong to everyone (platform tooling, shared SQL warehouses) or nobody yet (untagged). Allocate them by a fair key: direct spend, usage share or headcount. Publish the method. The lab allocates by direct spend, so billing-data, the biggest direct spender, carries most of the shared cost.</p>
<p><strong>Forecasting.</strong> Spend so far divided by days elapsed, times days in the month, is simple and catches most surprises by mid-month. Alert at 90% forecast (warn) and 100% (over). Better forecasts use day-of-week patterns and known events such as month-end batches.</p>''',
        'advanced': '''
<p><strong>Compute policies.</strong> On Databricks, compute policies limit node types and counts, require tags, fix auto-termination and choose spot or on-demand, so users can create only compliant compute. The lab\'s policy (max 8 nodes, auto-termination 60 minutes or less on interactive compute, team tag required) finds 6 violations on the existing clusters.</p>
<p><strong>Waste patterns.</strong> Interactive (all-purpose) compute running scheduled jobs: move them to job compute, which is billed at a lower rate. Low utilisation: rightsize, but check peak CPU and memory, not just the average. No auto-termination: idle clusters bill all night. Over-provisioned SQL warehouses: tune size and auto-stop.</p>
<p><strong>Data for cost.</strong> Databricks exposes usage in the <code>system.billing.usage</code> system table, with <code>custom_tags</code>, <code>usage_quantity</code> and <code>usage_date</code>. AWS adds cost allocation tags to Cost Explorer and the cost and usage reports. Build showback from these, not from invoices.</p>''',
        'architect': '''
<p><strong>FinOps as a practice.</strong> Engineers, finance and product owners share responsibility. Engineers see their costs daily, finance sets budgets and forecasts, and product owners decide trade-offs (faster or cheaper). The FinOps Framework describes this as inform, optimise and operate.</p>
<p><strong>Unit economics.</strong> Report cost per useful unit: per shipment processed, per dashboard refresh, per data product. A rising bill with falling unit cost is growth. A rising unit cost is a problem.</p>
<p><strong>Guardrails versus freedom.</strong> Tight policies on shared and production compute, looser ones in sandboxes with a budget and automatic cleanup. Budgets send alerts; the platform decides what to automate when they fire, such as shrinking sandbox limits or paging the owner.</p>''',
    },
    'diagrams': [
        {'id': 'loop', 'title': 'The cost governance loop',
         'caption': 'Tag, attribute, forecast, act, and enforce through policy so it stays fixed.',
         'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="cg-t cg-d" class="dg">
<title id="cg-t">Cost governance loop</title>
<desc id="cg-d">Tag every resource, attribute costs with showback, forecast against budgets, act on waste, enforce through compute policies, and repeat.</desc>
<rect class="dg-box" x="10" y="40" width="110" height="45"/><text class="dg-txt" x="20" y="67">tag</text>
<rect class="dg-box" x="135" y="40" width="110" height="45"/><text class="dg-txt" x="145" y="67">showback</text>
<rect class="dg-box" x="260" y="40" width="110" height="45"/><text class="dg-txt" x="270" y="67">forecast</text>
<rect class="dg-box" x="385" y="40" width="110" height="45"/><text class="dg-txt" x="395" y="67">act on waste</text>
<rect class="dg-acc" x="510" y="40" width="120" height="45"/><text class="dg-txt" x="520" y="67">enforce policy</text>
<g class="dg-line"><line x1="120" y1="62" x2="135" y2="62"/><line x1="245" y1="62" x2="260" y2="62"/><line x1="370" y1="62" x2="385" y2="62"/><line x1="495" y1="62" x2="510" y2="62"/></g>
<text class="dg-mut" x="10" y="115">repeat weekly; policy keeps fixed problems from coming back</text></svg>'''},
        {'id': 'forecast', 'title': 'Forecast by day 12',
         'caption': 'Linear forecast of the 30-day month against each team\'s budget.',
         'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="fc-t fc-d" class="dg">
<title id="fc-t">Month-end forecasts</title>
<desc id="fc-d">billing-data forecast 7254.8 against budget 6000, over. network-planning 2998.8 against 3200, warn. ops-analytics 2783.0 against 3400, ok.</desc>
<rect class="dg-acc" x="20" y="30" width="190" height="60"/><text class="dg-txt" x="30" y="52">billing-data OVER</text><text class="dg-mut" x="30" y="72">7,254.8 / 6,000</text>
<rect class="dg-box" x="225" y="30" width="190" height="60"/><text class="dg-txt" x="235" y="52">network-planning warn</text><text class="dg-mut" x="235" y="72">2,998.8 / 3,200</text>
<rect class="dg-box" x="430" y="30" width="190" height="60"/><text class="dg-txt" x="440" y="52">ops-analytics ok</text><text class="dg-mut" x="440" y="72">2,783.0 / 3,400</text>
<text class="dg-mut" x="20" y="115">illustrative units</text></svg>'''},
    ],
    'lab': {
        'goal': 'Attribute, forecast and reduce 12 days of platform spend, and enforce a compute policy.',
        'setup': '<p>Python 3.10 or later; standard library only. Rates are illustrative units per node-hour.</p>',
        'steps': [
            '<strong>Run</strong> <code>python cost_lab.py</code>. Which single change saves the most?',
            '<strong>Change</strong> the shared-cost allocation to an even split across teams. Who gains and who loses?',
            '<strong>Add</strong> a policy rule: SQL warehouses must auto-stop within 15 minutes.',
            '<strong>Add</strong> peak CPU to each cluster and refuse to rightsize below a 70% peak target.',
            '<strong>Compute</strong> cost per shipment for shipments-daily, if it processes 40,000 shipments a day.',
        ],
        'code': [
            tested('cost.py: tags, showback, forecast, policy, waste', 'cost_gov/cost.py'),
            tested('cost_lab.py', 'cost_gov/cost_lab.py', 'cost_gov/cost_lab'),
            tested('test_cost.py', 'cost_gov/test_cost.py'),
        ],
        'verify': ul('Tag compliance 0.781; two untagged clusters.', 'billing-data OVER, network-planning warn, ops-analytics ok.', '6 policy violations; savings about 46%.'),
        'extend': ul('Read the same fields from system.billing.usage on a real workspace.', 'Add a weekly cost report per team.'),
    },
    'scenarios': [
        {'id': 'sc-untagged', 'title': 'A fifth of spend untagged', 'industry': 'Logistics', 'kind': 'Attribution', 'context': 'Quarterly review.', 'architecture': 'Databricks on AWS.', 'volume': '7 clusters.',
         'problem': 'Cannot explain growth.', 'symptoms': ul('Untagged clusters.'), 'impact': 'No accountability.',
         'investigation': ol('Tag compliance by cost.'), 'root_cause': 'Tags optional.', 'mitigation': 'Tag the two clusters.',
         'solution': 'Compute policy requires tags; showback published weekly.',
         'steps': ol('Find untagged.', 'Enforce.', 'Publish.'),
         'code': snippet('Databricks billing system table (untested)', '''SELECT custom_tags['team'] AS team, usage_date, SUM(usage_quantity) AS dbus
FROM system.billing.usage
WHERE usage_date >= date_trunc('MONTH', current_date())
GROUP BY ALL
ORDER BY dbus DESC;''', 'sql', 'untested'),
         'alternatives': ul('AWS cost allocation tags in Cost Explorer.'), 'tradeoffs': 'Tag hygiene effort.', 'validation': 'Compliance above 95%.', 'monitoring': 'Untagged spend.',
         'interview': '"Measure tag compliance by cost, not by count."'},
        {'id': 'sc-adhoc', 'title': 'The always-on ad-hoc cluster', 'industry': 'Logistics', 'kind': 'Waste', 'context': 'Billing analysts.', 'architecture': 'All-purpose compute.', 'volume': '8 nodes, 10 h/day.',
         'problem': 'Largest single cost.', 'symptoms': ul('18% CPU.', 'No auto-termination.'), 'impact': 'Budget overrun.',
         'investigation': ol('Utilisation.', 'Policy check.'), 'root_cause': 'Sized for a one-off.', 'mitigation': 'Shrink.',
         'solution': 'Policy with node limit and auto-termination; rightsize; autoscaling.',
         'steps': ol('Policy.', 'Rightsize.', 'Review monthly.'),
         'code': snippet('Compute policy (untested)', '''{
  "num_workers": {"type": "range", "maxValue": 8},
  "autotermination_minutes": {"type": "range", "maxValue": 60, "defaultValue": 30},
  "custom_tags.team": {"type": "allowlist", "values": ["ops-analytics", "billing-data", "network-planning"]}
}''', 'json', 'untested'),
         'alternatives': ul('Serverless compute.'), 'tradeoffs': 'Less flexibility.', 'validation': 'Policy blocks big clusters.', 'monitoring': 'Utilisation.',
         'interview': '"Idle interactive clusters are the classic waste."'},
        {'id': 'sc-legacy', 'title': 'Scheduled job on interactive compute', 'industry': 'Logistics', 'kind': 'Waste', 'context': 'nightly-legacy.', 'architecture': 'All-purpose cluster.', 'volume': 'Nightly.',
         'problem': 'Paying interactive rates.', 'symptoms': ul('Job on all-purpose cluster.'), 'impact': 'Higher cost.',
         'investigation': ol('Job compute types.'), 'root_cause': 'Copied from a notebook.', 'mitigation': 'Move.',
         'solution': 'Jobs on job compute, defined in bundles.',
         'steps': ol('Find.', 'Move.', 'Block in policy.'), 'code': snippet('Rule', '''if cluster.kind == 'all_purpose' and cluster.has_schedules: suggest('job compute')''', 'text'),
         'alternatives': ul('Serverless jobs.'), 'tradeoffs': 'Start-up time.', 'validation': 'Rate drops.', 'monitoring': 'Jobs on all-purpose.',
         'interview': '"Scheduled work belongs on job compute."'},
    ],
    'questions': [
        Q(1, 'E', 'tags', 'Conceptual', 'Why are tags the first step in cost governance?', 'Attribution.', 'Without tags costs cannot be attributed to teams, so nobody can act.', 'Foundations.', 'Reporting only.', 'Optional tags.', 'Enforced tags.'),
        Q(2, 'E', 'show', 'Conceptual', 'Showback versus chargeback?', 'Billing.', 'Showback shows costs; chargeback bills them to team budgets.', 'FinOps.', 'Same.', 'Chargeback first.', 'Start with showback.'),
        Q(3, 'E', 'auto', 'Multiple choice', 'Which setting stops idle interactive clusters billing overnight?', 'Idle.', 'Auto-termination.', 'Compute.', 'More nodes.', 'Leaving it off.', 'Auto-terminate.', '#lab',
          options=['Auto-termination', 'Photon', 'More workers', 'Spot instances'], answer=0),
        Q(4, 'E', 'forecast', 'Conceptual', 'How do you forecast month-end spend simply?', 'Linear.', 'Spend so far divided by days elapsed, times days in the month.', 'Budgets.', 'Wait.', 'Invoice only.', 'Linear forecast.'),
        Q(5, 'I', 'shared', 'Scenario', 'How do you allocate untagged and shared costs?', 'Key.', 'By a published key such as direct spend or usage share; meanwhile fix the tags.', 'Showback.', 'Ignore.', 'Hiding shared cost.', 'Fair key.', '#lab'),
        Q(6, 'I', 'rightsize', 'Scenario', 'Average CPU is 18% on 8 nodes. Shrink to 2?', 'Peaks.', 'Check peak CPU, memory and spill first; rightsize in steps or enable autoscaling.', 'Waste.', 'Yes at once.', 'Average only.', 'Peaks and memory.', '#lab'),
        Q(7, 'I', 'sql', 'SQL', 'Write the forecast per team from daily costs (days 1–12 of 30).', 'Linear.', "SELECT team, SUM(cost) AS so_far,\n       SUM(cost) / 12.0 * 30 AS forecast\nFROM daily_cost\nGROUP BY team;", 'Budgets.', 'Last day only.', 'Ignoring shared cost.', 'Sum then scale.', '#lab',
          output='billing-data so_far 2267.0 direct (2901.9 with shared), forecast 7254.8 with shared'),
        Q(8, 'I', 'coding', 'Coding', 'Write a policy check for node limit and auto-termination.', 'Rules.', "def violations(c, max_nodes=8, max_auto=60):\n    out = []\n    if c['nodes'] > max_nodes: out.append('too many nodes')\n    if c['kind'] == 'all_purpose' and (not c['auto'] or c['auto'] > max_auto):\n        out.append('auto-termination')\n    return out", 'Policy.', 'Manual review.', 'Only after the bill.', 'Rule checks.', '#lab',
          output="violations({'nodes': 10, 'kind': 'all_purpose', 'auto': 0}) -> ['too many nodes', 'auto-termination']"),
        Q(9, 'A', 'unit', 'Scenario', 'The bill rose 40% and shipments rose 60%. Good or bad?', 'Unit cost.', 'Good: cost per shipment fell; track unit economics, not just totals.', 'FinOps.', 'Bad.', 'Total-only view.', 'Unit cost.', '#concepts'),
        Q(10, 'A', 'sandbox', 'Scenario', 'How strict should sandbox policies be?', 'Balance.', 'Looser limits but a budget, auto-termination and automatic cleanup; strict for shared and prod.', 'Guardrails.', 'Same as prod.', 'No limits.', 'Tiered.', '#concepts'),
        Q(11, 'A', 'budget-act', 'Scenario', 'A budget alert fires mid-month. What happens next?', 'Action.', 'Owner investigates with showback by cluster and job, acts on waste, or agrees a revised budget; automate limits for sandboxes.', 'Budgets.', 'Ignore.', 'Alerts nobody owns.', 'Owned alert.', '#lab'),
        Q(12, 'A', 'serverless', 'Scenario', 'Would serverless compute remove the need for these controls?', 'Shift.', 'It removes idle cluster waste and sizing, but tags, showback, budgets and query efficiency still matter.', 'Compute.', 'Yes.', 'Untracked serverless spend.', 'Still govern.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design cost governance for Kestrel\'s platform.', 'Loop.', 'Required tags via policies and templates; system-table showback daily; shared-cost key; budgets with forecast alerts; weekly waste review; compute policies per tier; unit-cost dashboards; FinOps forum with finance.', 'Synthesis.', 'Monthly bill review.', 'Finance-only.', 'Shared loop.', '#concepts'),
        Q(14, 'X', 'charge', 'Open-ended', 'When should Kestrel move from showback to chargeback?', 'Maturity.', 'When tags are reliable, allocation is agreed and teams can influence their costs; otherwise chargeback creates disputes.', 'FinOps.', 'Immediately.', 'Chargeback on bad data.', 'After trust.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools?', 'Stack.', 'Databricks system.billing.usage, budgets and compute policies; AWS cost allocation tags, Cost Explorer and AWS Budgets; dashboards; Terraform validation for tags.', 'Tooling.', 'Invoices.', 'Spreadsheets only.', 'System tables plus policy.', '#concepts'),
    ],
    'mistakes': [
        M('Tags optional', 'Less friction.', 'Unattributable spend.', 'Enforce at creation.', 'None.'),
        M('Rightsizing on averages', 'Simple.', 'Failures at peak.', 'Peaks and memory.', 'Stable loads.'),
        M('Scheduled jobs on interactive compute', 'Convenient.', 'Higher rates.', 'Job compute.', 'None.'),
        M('Alerts without owners', 'Easy setup.', 'Ignored.', 'Named owner per budget.', 'None.')],
    'decision': {'intro': 'Which control for which cost problem?', 'rows': [
        ('Unknown spend', 'Tags and showback', 'Attribution.'),
        ('Surprise overruns', 'Budget forecasts', 'Early warning.'),
        ('Oversized or idle compute', 'Policies and rightsizing', 'Prevention.'),
        ('Wrong compute type', 'Job compute for schedules', 'Lower rate.')]},
    'assessment': {
        'quiz': [
            Z('Tag', 'Tag compliance by cost?', ['0.781', '0.5', '0.95', '1.0'], 'Two untagged.'),
            Z('Over', 'Which team is OVER?', ['billing-data', 'ops-analytics', 'network-planning', 'none'], 'Forecast.'),
            Z('Warn', 'Which is warn?', ['network-planning', 'billing-data', 'ops-analytics', 'none'], 'Above 90%.'),
            Z('Pol', 'Policy violations?', ['6', '3', '4', '8'], 'Tags, size, auto.'),
            Z('Big', 'Largest saving?', ['billing-adhoc rightsizing', 'nightly-legacy move', 'ml-sandbox', 'tags'], '8 to 2 nodes.'),
            Z('Pct', 'Savings share?', ['46%', '10%', '25%', '80%'], 'Forecast month.')],
        'assignment': '<p>Write a cost governance plan for a platform you know: tags, showback and shared-cost key, budgets and alerts, policies, waste review and unit metrics.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: tags and showback 3, budgets 2, policies 3, unit metrics 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Enforce tags; measure by cost.', 'Publish the shared-cost key.', 'Forecast by mid-month.', 'Policies prevent; reviews fix.', 'Job compute for schedules.', 'Track unit cost.'],
        'terms': [('Showback', 'Report costs to teams.'), ('Chargeback', 'Bill costs to teams.'), ('Compute policy', 'Limits on cluster creation.'), ('Rightsizing', 'Matching size to load.'), ('FinOps', 'Shared cloud cost practice.')],
        'configs': [('RATE', 'cost.py', 'Illustrative rates'), ('BUDGET', 'cost.py', 'Team budgets'), ('POLICY', 'cost.py', 'Compute limits'), ('target_cpu', 'cost.py', 'Rightsizing target')],
        'practices': ['Weekly waste review.', 'Budget owner per team.', 'Sandbox cleanup.', 'Unit-cost dashboards.'],
        'talking': ['Untagged spend cannot be managed.', 'Prevent with policy.', 'Unit economics over totals.']},
    'references': [
        {'title': 'Databricks: billable usage system table', 'url': 'https://docs.databricks.com/aws/en/admin/system-tables/billing', 'version': 'current', 'note': 'system.billing.usage.'},
        {'title': 'Databricks: budgets', 'url': 'https://docs.databricks.com/aws/en/admin/account-settings/budgets', 'version': 'current', 'note': 'Budget notifications.'},
        {'title': 'Databricks: usage detail tags', 'url': 'https://docs.databricks.com/aws/en/admin/account-settings/usage-detail-tags', 'version': 'current', 'note': 'Tag propagation.'},
        {'title': 'Databricks: compute policies', 'url': 'https://docs.databricks.com/aws/en/admin/clusters/policies', 'version': 'current', 'note': 'Limits and defaults.'},
        {'title': 'AWS: cost allocation tags', 'url': 'https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/cost-alloc-tags.html', 'version': 'current', 'note': 'Tag-based attribution.'},
        {'title': 'AWS Budgets', 'url': 'https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html', 'version': 'current', 'note': 'Budgets and alerts.'},
        {'title': 'FinOps Framework', 'url': 'https://www.finops.org/framework/', 'version': 'current', 'note': 'Inform, optimise, operate.'}],
}
