"""Chapter: Platform engineering and self-service (Module 15).

Original explanations, examples and diagrams. Tested code: tools/course_code/platform_golden (Python standard
library). All data is generated. Kestrel Freight is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'platform-engineering-self-service',
    'title': 'Platform Engineering for Data: Golden Paths and Self-Service',
    'description': 'Build a data platform as a product: golden-path templates, policy checks, idempotent '
                   'provisioning, a catalog, maturity scorecards and DORA metrics.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). Backstage, Databricks bundle templates and OPA shown as untested snippets.',
    'lab_minutes': 45,
    'prerequisites': ['Automating Databricks deployments (this module).', 'Infrastructure as code with Terraform (this module).'],
    'objectives': [
        'Explain platform engineering, golden paths and the platform-as-a-product mindset.',
        'Turn platform rules into automated policy checks on self-service requests.',
        'Scaffold a new pipeline that starts with tests, CI, alerts, a runbook and cost tags.',
        'Provision platform resources idempotently from one request.',
        'Measure the platform with maturity scorecards and DORA delivery metrics.',
    ],
    'why': '<p>At Kestrel Freight a new pipeline needed seven tickets to four teams: a schema, a service principal, grants, a CI pipeline, alerting, a cost tag and a privacy review. It took around twelve working days, and each team built pipelines differently. Some had no owner or alerts, and nobody could say which pipelines held personal data. A platform team was formed to make the right way the easy way.</p>'
           '<p>The lab follows one request through the platform. A sloppy request is rejected with six clear reasons, and the fixed request passes. The golden-path template generates nine files: bundle config, job with cost tags and failure alerts, source, tests, data tests, CI, CODEOWNERS, README and runbook. A provisioning plan creates seven resources, and a second run changes nothing. The catalog records ownership and PII. Scorecards rate existing pipelines from gold to at risk, while the new one starts at gold. Over 13 weeks, generated deploy logs show deploys per week rising from 2.0 to 9.0, median change lead time falling from 134 to 16 hours, and the change fail rate falling from 0.35 to 0.05.</p>',
    'roles': ['Data Platform Engineer', 'Platform Product Manager', 'Data Architect', 'Engineering Manager'],
    'outcomes': ['A golden-path design.', 'Policy-as-code checks.', 'A metrics plan for the platform.'],
    'concepts': {
        'simple': ul(
            '<strong>Platform engineering</strong>: a team builds shared tools so that other teams can deliver on their own.',
            '<strong>Golden path</strong>: the supported, documented, easiest way to do a common task, such as "new batch pipeline".',
            '<strong>Self-service</strong>: teams get what they need through a form, template or API, not tickets.',
            '<strong>Platform as a product</strong>: internal teams are customers; the platform team listens, measures and improves.'),
        'intermediate': '''
<p><strong>Golden path, not golden cage.</strong> The template gives a working pipeline with tests, CI, alerts, a runbook and cost tags from day one. Teams may leave the path, but then they own the extra work. Most stay because it is faster.</p>
<p><strong>Policy as code.</strong> Rules ("PII needs a privacy review", "gold tier needs on-call", "no more than 8 workers without a capacity request") are code that runs on every request, with clear error messages. People review only the exceptions.</p>
<p><strong>Idempotent provisioning.</strong> One request produces a desired state: schema, service principal, grants, budget tag, alert, SLO. The platform compares desired with actual and creates or updates only what is missing. Running it again is safe, which makes retries and drift repair easy (chapter 3).</p>''',
        'advanced': '''
<p><strong>Catalog.</strong> Every pipeline and data product is registered with owner, team, tier and PII flag. The catalog answers "who owns this?", "what holds personal data?" and "what breaks if this changes?" (with lineage). Backstage is a common open-source portal for this; Unity Catalog holds the data side.</p>
<p><strong>Scorecards.</strong> Score each pipeline against standards (owner, tests, data tests, alerts, runbook, SLO, CI). Publish the levels. Scorecards turn standards into visible, fixable gaps, without blocking anyone. Prioritise "at risk" pipelines, those with no owner or no alerts.</p>
<p><strong>Thin platform.</strong> Compose managed services (Databricks, Unity Catalog, GitHub Actions, Terraform) with a thin layer of templates, policies and automation. Do not rebuild what vendors provide. Every custom component is something the platform team must run for years.</p>''',
        'architect': '''
<p><strong>Measuring the platform.</strong> DORA\'s delivery metrics are deployment frequency, change lead time, change fail rate, failed deployment recovery time and deployment rework rate. Add time to first pipeline, adoption of the golden path, scorecard levels, and developer satisfaction surveys. Compare before and after, per team. Measure outcomes, not output: number of templates is not a goal.</p>
<p><strong>Team topology.</strong> The platform team serves stream-aligned teams (billing, operations, network planning). It needs a product manager, a roadmap and a support channel. An enabling role (pairing, office hours) helps teams adopt the path.</p>
<p><strong>When not to build a platform.</strong> With two or three data engineers, a shared template repository and a checklist is enough. Platform investment pays off when many teams repeat the same setup and inconsistency is causing incidents.</p>''',
    },
    'diagrams': [
        {'id': 'flow', 'title': 'From request to running pipeline',
         'caption': 'One request is checked by policy, scaffolded, provisioned and registered; scorecards and metrics close the loop.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="pf-t pf-d" class="dg">
<title id="pf-t">Self-service flow</title>
<desc id="pf-d">Request goes to policy check, then scaffold from the golden-path template, then idempotent provisioning, then catalog registration. Scorecards and DORA metrics feed back to the platform team.</desc>
<rect class="dg-box" x="10" y="30" width="105" height="45"/><text class="dg-txt" x="20" y="57">request</text>
<rect class="dg-box" x="135" y="30" width="105" height="45"/><text class="dg-txt" x="145" y="57">policy</text>
<rect class="dg-box" x="260" y="30" width="105" height="45"/><text class="dg-txt" x="270" y="57">scaffold</text>
<rect class="dg-box" x="385" y="30" width="105" height="45"/><text class="dg-txt" x="395" y="57">provision</text>
<rect class="dg-acc" x="510" y="30" width="120" height="45"/><text class="dg-txt" x="520" y="57">catalog</text>
<g class="dg-line"><line x1="115" y1="52" x2="135" y2="52"/><line x1="240" y1="52" x2="260" y2="52"/><line x1="365" y1="52" x2="385" y2="52"/><line x1="490" y1="52" x2="510" y2="52"/></g>
<text class="dg-mut" x="10" y="115">feedback: scorecards and DORA metrics -> platform roadmap</text></svg>'''},
        {'id': 'dora', 'title': 'Before and after the golden path',
         'caption': 'Generated deploy logs: 13 weeks each.',
         'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="dm-t dm-d" class="dg">
<title id="dm-t">DORA metrics before and after</title>
<desc id="dm-d">Before: 2.0 deploys a week, 134 hours median change lead time, change fail rate 0.35, 9.2 hours median recovery. After: 9.0 deploys a week, 16 hours, 0.05, 1.5 hours.</desc>
<rect class="dg-box" x="20" y="25" width="280" height="80"/><text class="dg-txt" x="30" y="47">before</text>
<text class="dg-mut" x="30" y="67">2.0 deploys/week, lead 134 h</text><text class="dg-mut" x="30" y="85">fail rate 0.35, recovery 9.2 h</text>
<rect class="dg-acc" x="340" y="25" width="280" height="80"/><text class="dg-txt" x="350" y="47">after</text>
<text class="dg-mut" x="350" y="67">9.0 deploys/week, lead 16 h</text><text class="dg-mut" x="350" y="85">fail rate 0.05, recovery 1.5 h</text>
<g class="dg-line"><line x1="300" y1="65" x2="340" y2="65"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Take one pipeline request through policy, scaffold, provisioning and catalog, then measure the platform.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python golden_lab.py</code>. Which request errors would a human reviewer have missed?',
            '<strong>Add</strong> a policy: gold-tier pipelines must name a backup owner.',
            '<strong>Add</strong> a <code>docs/data_contract.yml</code> file to the template and a scorecard check for it.',
            '<strong>Change</strong> the owner in the request and rerun provisioning. Which actions appear?',
            '<strong>Explain</strong> why the DORA comparison alone does not prove the golden path caused the improvement.',
        ],
        'code': [
            tested('golden.py: policy, scaffold, provisioning, catalog, scorecards, DORA', 'platform_golden/golden.py'),
            tested('golden_lab.py', 'platform_golden/golden_lab.py', 'platform_golden/golden_lab'),
            tested('test_golden.py', 'platform_golden/test_golden.py'),
        ],
        'verify': ul('6 errors on the bad request; none on the fixed one.', '9 scaffolded files; 7 resources created, then none.', 'New pipeline starts at gold; depot-capacity is at risk.'),
        'extend': ul('Add a "decommission" path that removes resources and catalog entries.', 'Add developer satisfaction survey scores to the metrics.'),
    },
    'scenarios': [
        {'id': 'sc-tickets', 'title': 'Twelve days to a new pipeline', 'industry': 'Logistics', 'kind': 'Developer experience', 'context': 'Seven tickets to four teams.', 'architecture': 'Manual setup.', 'volume': '3 new pipelines a month.',
         'problem': 'Slow, inconsistent setup.', 'symptoms': ul('Missing alerts.', 'Unknown owners.'), 'impact': 'Incidents and delays.',
         'investigation': ol('Map the ticket flow.', 'Time each step.'), 'root_cause': 'No golden path.', 'mitigation': 'Checklist.',
         'solution': 'Template plus policy plus provisioning through one request.',
         'steps': ol('Template.', 'Policy.', 'Provisioning.', 'Catalog.'),
         'code': snippet('Bundle template init (untested)', '''databricks bundle init https://github.com/kestrel-freight/pipeline-template \\
  --config-file request.json''', 'bash', 'untested'),
         'alternatives': ul('Backstage software templates.'), 'tradeoffs': 'Template upkeep.', 'validation': 'Time to first pipeline.', 'monitoring': 'Adoption.',
         'interview': '"Make the right way the easy way."'},
        {'id': 'sc-policy', 'title': 'PII pipeline without review', 'industry': 'Logistics', 'kind': 'Governance', 'context': 'New billing feed.', 'architecture': 'Self-service.', 'volume': '1 request.',
         'problem': 'Privacy review skipped.', 'symptoms': ul('Audit finding.'), 'impact': 'Compliance risk.',
         'investigation': ol('Request history.'), 'root_cause': 'Rule only in a wiki.', 'mitigation': 'Retro review.',
         'solution': 'Policy as code on every request; exceptions reviewed.',
         'steps': ol('Encode rule.', 'Block.', 'Report.'),
         'code': snippet('OPA Rego (untested)', '''package kestrel.requests

deny contains msg if {
  input.pii
  not input.privacy_review
  msg := "PII needs a privacy review id"
}''', 'text', 'untested'),
         'alternatives': ul('Python checks in CI.'), 'tradeoffs': 'Another language.', 'validation': 'Bad request rejected.', 'monitoring': 'Rejections by rule.',
         'interview': '"Rules in a wiki are suggestions; rules in code are enforced."'},
        {'id': 'sc-score', 'title': 'Orphaned pipeline', 'industry': 'Logistics', 'kind': 'Ownership', 'context': 'depot-capacity.', 'architecture': 'Legacy job.', 'volume': 'Daily.',
         'problem': 'Failed silently for a week.', 'symptoms': ul('Stale capacity data.'), 'impact': 'Wrong depot plans.',
         'investigation': ol('Scorecard.'), 'root_cause': 'No owner, no alerts.', 'mitigation': 'Assign owner.',
         'solution': 'Published scorecards; at-risk pipelines fixed first.',
         'steps': ol('Score.', 'Publish.', 'Fix at-risk.'),
         'code': snippet('Scorecard rule', '''level = 'at risk' if not (owner and alerts) else
        'gold' if all checks else 'silver' if tests and data_tests and ci else 'bronze\'''', 'text'),
         'alternatives': ul('Backstage Tech Insights.'), 'tradeoffs': 'Nagging.', 'validation': 'No at-risk pipelines.', 'monitoring': 'Levels over time.',
         'interview': '"Scorecards make standards visible without blocking."'},
    ],
    'questions': [
        Q(1, 'E', 'what', 'Conceptual', 'What is a golden path?', 'Default.', 'The supported, documented and easiest way to do a common task, such as creating a pipeline.', 'Foundations.', 'Mandatory process.', 'Golden cage.', 'Easy right way.'),
        Q(2, 'E', 'product', 'Conceptual', 'What does "platform as a product" mean?', 'Customers.', 'Internal teams are customers; the platform team gathers needs, measures adoption and outcomes, and improves.', 'Mindset.', 'Infra team.', 'Building without users.', 'Product thinking.'),
        Q(3, 'E', 'dora', 'Multiple choice', 'Which is a DORA delivery metric?', 'Four keys and more.', 'Change lead time.', 'Metrics.', 'Lines of code.', 'Output metrics.', 'Know them.', '#concepts',
          options=['Change lead time', 'Lines of code', 'Number of templates', 'Story points'], answer=0),
        Q(4, 'E', 'self', 'Conceptual', 'Why self-service instead of tickets?', 'Flow.', 'Removes waiting between teams and makes setup consistent, while policy keeps it safe.', 'Self-service.', 'Fewer staff.', 'Unchecked self-service.', 'With guardrails.'),
        Q(5, 'I', 'policy', 'Scenario', 'Name three rules worth encoding as policy.', 'Risk.', 'PII needs privacy review; gold tier needs on-call; resource limits need capacity approval; names and owners required.', 'Policy.', 'Style rules.', 'Wiki-only rules.', 'Risk-based rules.', '#lab'),
        Q(6, 'I', 'idem', 'Scenario', 'Why must provisioning be idempotent?', 'Retries.', 'So reruns, retries and drift repair are safe; a second run with no changes does nothing.', 'Provisioning.', 'Speed.', 'Create-only scripts.', 'Desired state.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write the maturity function.', 'Rules.', "def maturity(p):\n    have = {c for c in CHECKS if p.get(c)}\n    if not {'owner', 'alerts'} <= have: return 'at risk'\n    if have == set(CHECKS): return 'gold'\n    if {'tests', 'data_tests', 'ci'} <= have: return 'silver'\n    return 'bronze'", 'Scorecards.', 'Points.', 'One big score.', 'Levels.', '#lab',
          output="maturity(EXISTING['customs-docs']) -> 'at risk'; maturity(EXISTING['carrier-rates']) -> 'silver'"),
        Q(8, 'I', 'catalog', 'Scenario', 'What must the catalog record for each pipeline?', 'Fields.', 'Owner, team, tier, PII flag, location of code and runbook, and lineage.', 'Catalog.', 'Name only.', 'Spreadsheet.', 'Ownership plus risk.', '#lab'),
        Q(9, 'A', 'adopt', 'Scenario', 'Teams ignore the golden path. What do you do?', 'Listen.', 'Interview them, find what the path lacks, fix it, measure adoption; do not just mandate.', 'Adoption.', 'Mandate.', 'Blaming teams.', 'Product approach.', '#concepts'),
        Q(10, 'A', 'thin', 'Scenario', 'Build your own job scheduler for the platform?', 'Thin.', 'No; compose managed services and add only templates, policy and glue. Custom parts must be run for years.', 'Design.', 'Yes.', 'Rebuilding vendors.', 'Thin platform.', '#concepts'),
        Q(11, 'A', 'cause', 'Scenario', 'DORA improved after the golden path. Can you claim the credit?', 'Causality.', 'Not alone: compare adopting and non-adopting teams, control for team changes, and combine with surveys.', 'Metrics.', 'Yes.', 'Correlation as cause.', 'Compare cohorts.', '#lab'),
        Q(12, 'A', 'escape', 'Scenario', 'A team needs streaming, which the path does not support. What now?', 'Escape hatch.', 'Allow it with the same policies and scorecards; if more teams need it, add a streaming path.', 'Flexibility.', 'Refuse.', 'Golden cage.', 'Paved road plus exits.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Kestrel Freight\'s self-service data platform.', 'Components.', 'Portal or request file; policy as code; templates (bundle + CI + tests + runbook); Terraform/bundle provisioning; Unity Catalog for data; catalog for ownership; scorecards; DORA and satisfaction metrics; platform team with product manager.', 'Synthesis.', 'Tickets.', 'Building everything.', 'Thin, measured.', '#concepts'),
        Q(14, 'X', 'when', 'Open-ended', 'When is a platform team not worth it?', 'Scale.', 'With few engineers or few repeated setups; a template repo and checklist suffice until repetition and inconsistency cost more.', 'Strategy.', 'Always.', 'Platform too early.', 'Scale-dependent.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools for Kestrel?', 'Stack.', 'Databricks bundle templates or Backstage software templates for scaffolding; OPA or Python for policy; Terraform and bundles for provisioning; Unity Catalog and Backstage catalog; cluster policies for limits; DORA tooling from deploy logs.', 'Tooling.', 'One tool.', 'Custom portal first.', 'Compose.', '#concepts'),
    ],
    'mistakes': [
        M('Golden cage', 'Control.', 'Teams route around it.', 'Paved road with exits.', 'Regulated steps.'),
        M('Rules only in a wiki', 'Quick.', 'Not enforced.', 'Policy as code.', 'None.'),
        M('Building what vendors provide', 'Control.', 'Long-term upkeep.', 'Thin platform.', 'Real gaps.'),
        M('Measuring output', 'Easy.', 'Misleads.', 'DORA and adoption.', 'None.')],
    'decision': {'intro': 'Which platform capability for which pain?', 'rows': [
        ('Slow setup', 'Golden-path template', 'Speed.'),
        ('Unsafe requests', 'Policy as code', 'Guardrails.'),
        ('Inconsistent resources', 'Idempotent provisioning', 'Consistency.'),
        ('Unknown owners', 'Catalog and scorecards', 'Accountability.')]},
    'assessment': {
        'quiz': [
            Z('Err', 'Errors on the bad request?', ['6', '4', '3', '0'], 'All rules.'),
            Z('Files', 'Files scaffolded?', ['9', '7', '5', '12'], 'Template.'),
            Z('Prov', 'Resources created first run?', ['7', '6', '9', '0'], 'Gold adds SLO.'),
            Z('Re', 'Second run actions?', ['0', '7', '1', '2'], 'Idempotent.'),
            Z('Risk', 'Pipelines at risk?', ['2', '1', '0', '3'], 'depot-capacity, customs-docs.'),
            Z('Fail', 'Change fail rate after?', ['0.05', '0.35', '0.08', '0.25'], 'Generated log.')],
        'assignment': '<p>Design a golden path for your most common data task: template contents, policies, provisioning, catalog fields, scorecard and the metrics you would track.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: template 3, policy and provisioning 3, catalog and scorecard 2, metrics 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Make the right way the easy way.', 'Policy as code with clear errors.', 'Idempotent provisioning.', 'Catalog owners and PII.', 'Scorecards make gaps visible.', 'Measure with DORA and adoption.'],
        'terms': [('Golden path', 'Supported default route.'), ('Policy as code', 'Rules run automatically.'), ('Scaffold', 'Generated starter repo.'), ('Scorecard', 'Standards per service.'), ('DORA metrics', 'Delivery performance measures.')],
        'configs': [('check_request', 'golden.py', 'Policies'), ('TEMPLATE', 'golden.py', 'Golden path files'), ('desired', 'golden.py', 'Resources per request'), ('CHECKS', 'golden.py', 'Scorecard')],
        'practices': ['Product manager for the platform.', 'Escape hatches with same policies.', 'Publish scorecards.', 'Compare cohorts, not just before/after.'],
        'talking': ['Platform as a product.', 'Thin platform over managed services.', 'Measure outcomes.']},
    'references': [
        {'title': 'DORA: software delivery performance metrics', 'url': 'https://dora.dev/guides/dora-metrics-four-keys/', 'version': 'current', 'note': 'Metric definitions.'},
        {'title': 'CNCF Platforms white paper', 'url': 'https://tag-app-delivery.cncf.io/whitepapers/platforms/', 'version': 'current', 'note': 'Platform engineering concepts.'},
        {'title': 'Backstage: what is Backstage', 'url': 'https://backstage.io/docs/overview/what-is-backstage', 'version': 'current', 'note': 'Developer portal and catalog.'},
        {'title': 'Backstage: software templates', 'url': 'https://backstage.io/docs/features/software-templates/', 'version': 'current', 'note': 'Scaffolding.'},
        {'title': 'Databricks: bundle project templates', 'url': 'https://docs.databricks.com/aws/en/dev-tools/bundles/templates', 'version': 'current', 'note': 'Custom templates.'},
        {'title': 'Databricks: compute policies', 'url': 'https://docs.databricks.com/aws/en/admin/clusters/policies', 'version': 'current', 'note': 'Resource limits.'},
        {'title': 'Open Policy Agent documentation', 'url': 'https://www.openpolicyagent.org/docs/latest/', 'version': 'current', 'note': 'Policy as code.'}],
}
