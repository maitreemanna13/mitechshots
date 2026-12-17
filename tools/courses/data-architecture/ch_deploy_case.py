"""Chapter: Case study: a deployment framework for a logistics data platform (Module 15).

Original explanations, examples and diagrams. Tested code: tools/course_code/deploy_framework (Python standard
library). All changes are generated. Kestrel Freight is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'deployment-framework-case-study',
    'title': 'Case Study: Kestrel Freight\'s Deployment Framework, Layer by Layer',
    'description': 'Six real-looking changes run through one deployment framework: which layer stops each defect, '
                   'what still escapes, and how the framework improves.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library). GitHub Actions and bundle commands shown as untested snippets.',
    'lab_minutes': 45,
    'prerequisites': ['All earlier chapters of this module, especially CI/CD, testing and releases.', 'Incident management and root cause analysis (Module 14) helps.'],
    'objectives': [
        'Assemble the module\'s practices into one deployment framework with clear stages.',
        'Trace which layer stops which kind of defect, and why defence in depth is needed.',
        'Measure the framework: stopped changes, rollbacks, escapes, lead time and recovery time.',
        'Respond to an escaped defect with reconciliation, roll forward and a blameless review.',
        'Improve the framework from what escaped, and prove the improvement by replaying the change.',
    ],
    'why': '<p>Kestrel Freight has built every part of this module: trunk-based branching, CI that builds once, Terraform and bundles, isolated environments, layered tests, secrets, blue-green releases and a self-service platform. The question for the architect is whether the whole holds together. What does it stop, what gets through, and what does it cost in lead time?</p>'
           '<p>The lab runs six changes through eight stages. A secret is stopped by the scan, a renamed column by the contract check, and an SLA boundary bug by the golden and data tests on the test environment. A self-approval is refused under the four-eyes rule. A fan-out join passes every gate, but 418 duplicate keys trigger an automatic rollback after the switch. One change, a dedupe that silently drops 1.5% of late events, gets through: it is under the 2% gate. Next-day reconciliation finds it, a roll-forward fix ships in 64 minutes, and time to restore is 23.1 hours, mostly detection. Adding late events to the test fixture would have stopped it in 27 minutes. Replaying the change proves it.</p>',
    'roles': ['Data Architect', 'Data Platform Engineer', 'Engineering Manager', 'Site Reliability Engineer'],
    'outcomes': ['An end-to-end deployment framework design.', 'A defence-in-depth map.', 'An improvement loop driven by escapes.'],
    'concepts': {
        'simple': ul(
            '<strong>Deployment framework</strong>: the agreed stages every change passes through, from pull request to production.',
            '<strong>Defence in depth</strong>: several different checks, so that what one misses another catches.',
            '<strong>Escape</strong>: a defect that reaches production users despite all the checks.',
            '<strong>Roll forward</strong>: fixing a production problem with a new release instead of going back.'),
        'intermediate': '''
<p><strong>The stages.</strong> Policy and secret scan (1 minute), unit tests (4), contract check (1), build an immutable artefact (3), deploy to test and run golden and data tests (18), approval with four eyes (waiting time varies), prod blue-green with a gate (12), and post-switch checks (5). Cheap, fast checks come first, so most bad changes fail in minutes. PR-302 failed after 1 minute, PR-303 after 6.</p>
<p><strong>Each layer sees different things.</strong> Scanners see text, unit tests see logic on tiny inputs, contracts see schemas, test-environment data tests see realistic data, gates see aggregate change, and post-switch checks see the live published result. A defect is caught only by a layer that can see it. The fan-out join was invisible until it ran on production-shaped data.</p>''',
        'advanced': '''
<p><strong>Measuring the framework.</strong> Of 6 changes, 3 were stopped before production, 3 reached it, 1 was rolled back automatically, and 1 escaped. The rollback rate is 0.33. Counting the roll forward as well, the change fail rate is 2 of 3 = 0.67 on this small sample. Released lead times were 139 minutes (95 of them waiting for approval) and 84 minutes. Approval wait is usually the biggest part of lead time, which makes it the first thing to shorten.</p>
<p><strong>Escapes drive improvement.</strong> PR-305 escaped because the test data had no late-arriving events and the gate allowed a 2% change. The fix is not "be more careful". Add late events to the fixture, consider a tighter gate on that table, and make reconciliation run hourly instead of daily. Replaying PR-305 with the better fixture stops it at the test stage.</p>
<p><strong>Detection dominates recovery.</strong> Time to restore was 23.1 hours: 22 hours to detect, and about 1 hour to fix and release. Faster detection (observability from Module 14) shortens recovery much more than faster deployment does.</p>''',
        'architect': '''
<p><strong>Proportionate controls.</strong> Not every change needs every stage. Documentation changes skip tests (path filters, chapter 2). Gold-tier pipelines get tighter gates and mandatory post-switch checks. Sandboxes get fewer approvals. Write the tiers down, so teams know what to expect.</p>
<p><strong>Ownership.</strong> The platform team owns the framework and its metrics. Product teams own their tests, contracts and fixtures. Security owns scan rules. A quarterly review looks at escapes, rollbacks and lead time, and adjusts.</p>
<p><strong>Blameless reviews.</strong> After an escape, ask which layer could have seen it and why it did not, not who made the mistake. The output is a change to the framework (a fixture, a gate, a check), tracked to completion.</p>''',
    },
    'diagrams': [
        {'id': 'stages', 'title': 'Where each change stopped',
         'caption': 'Eight stages; five of six changes are stopped, rolled back or released safely; one escapes.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="ds-t ds-d" class="dg">
<title id="ds-t">Deployment framework outcomes</title>
<desc id="ds-d">PR-302 stopped at the secret scan. PR-303 stopped at the contract check. PR-304 stopped at test environment data tests. PR-306 rolled back after post-switch checks. PR-301 released. PR-305 released with an escaped defect found by next-day reconciliation.</desc>
<rect class="dg-box" x="10" y="20" width="140" height="35"/><text class="dg-txt" x="18" y="42">scan: PR-302</text>
<rect class="dg-box" x="165" y="20" width="140" height="35"/><text class="dg-txt" x="173" y="42">contract: PR-303</text>
<rect class="dg-box" x="320" y="20" width="150" height="35"/><text class="dg-txt" x="328" y="42">test env: PR-304</text>
<rect class="dg-box" x="485" y="20" width="145" height="35"/><text class="dg-txt" x="493" y="42">post-switch: PR-306</text>
<rect class="dg-box" x="10" y="90" width="300" height="35"/><text class="dg-txt" x="18" y="112">released safely: PR-301 (1.5.0)</text>
<rect class="dg-acc" x="330" y="90" width="300" height="35"/><text class="dg-txt" x="338" y="112">escaped: PR-305 (1.6.0)</text>
<text class="dg-mut" x="330" y="150">found by reconciliation after 22 h</text><text class="dg-mut" x="330" y="168">rolled forward by PR-307 (1.6.1)</text></svg>'''},
        {'id': 'ttr', 'title': 'Time to restore for the escape',
         'caption': 'Detection took 22 hours; the fix took 64 minutes.',
         'svg': '''<svg viewBox="0 0 640 100" role="img" aria-labelledby="tt-t tt-d" class="dg">
<title id="tt-t">Time to restore</title>
<desc id="tt-d">A long bar of 22 hours for detection followed by a short bar of about one hour for the fix.</desc>
<rect class="dg-box" x="20" y="35" width="560" height="30"/><text class="dg-txt" x="30" y="55">detect: 22 h</text>
<rect class="dg-acc" x="580" y="35" width="40" height="30"/><text class="dg-mut" x="540" y="90">fix 64 min</text></svg>'''},
    ],
    'lab': {
        'goal': 'Run six changes through the framework, measure it, handle the escape and prove the improvement.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python framework_lab.py</code>. Which stage stopped each change, and why could no earlier stage?',
            '<strong>Tighten</strong> the prod gate to 1%. What happens to PR-305, and what new risk appears?',
            '<strong>Reduce</strong> PR-301\'s approval wait to 15 minutes. How much does its lead time fall?',
            '<strong>Change</strong> reconciliation to hourly (detect in 1 hour). Recompute time to restore.',
            '<strong>Add</strong> a seventh change of your own with a defect only the contract check can see.',
        ],
        'code': [
            tested('framework.py: stages, gates, run, summary, reconciliation', 'deploy_framework/framework.py'),
            tested('framework_lab.py', 'deploy_framework/framework_lab.py', 'deploy_framework/framework_lab'),
            tested('test_framework.py', 'deploy_framework/test_framework.py'),
        ],
        'verify': ul('3 stopped before prod, 1 rolled back, 1 escaped; live 1.6.0.', 'Roll forward 1.6.1 in 64 minutes; time to restore 23.1 h.', 'Replay with late-event fixture: PR-305 stopped after 27 minutes.'),
        'extend': ul('Add a canary stage that publishes to one region first.', 'Track the metrics over many generated changes.'),
    },
    'scenarios': [
        {'id': 'sc-escape', 'title': 'The 1.5% that slipped through', 'industry': 'Logistics', 'kind': 'Escaped defect', 'context': 'Dedupe rewrite for tracking events.', 'architecture': 'Full framework.', 'volume': 'Millions of events a day.',
         'problem': 'Late events dropped.', 'symptoms': ul('Reconciliation gap of 1.5%.'), 'impact': 'Delivery times wrong for a day.',
         'investigation': ol('Reconciliation.', 'Replay change against fixture.'), 'root_cause': 'Fixture had no late events; gate at 2%.', 'mitigation': 'Roll forward PR-307.',
         'solution': 'Late events in fixture; hourly reconciliation; tighter gate on event tables.',
         'steps': ol('Fix forward.', 'Blameless review.', 'Improve fixture.', 'Replay.'),
         'code': snippet('Replay check', '''improved = [dict(c, visible_in_test_data=True) if c['id'] == 'PR-305' else c for c in CHANGES]
assert caught_by(run(improved)[1])['PR-305'] == 'deploy test + data tests\'''', 'python', 'illustrative'),
         'alternatives': ul('Shadow runs comparing old and new code on prod data.'), 'tradeoffs': 'Bigger fixtures.', 'validation': 'Replay stops it.', 'monitoring': 'Reconciliation frequency.',
         'interview': '"Every escape becomes a fixture and a check."'},
        {'id': 'sc-approval', 'title': 'Approval was the bottleneck', 'industry': 'Logistics', 'kind': 'Lead time', 'context': 'PR-301.', 'architecture': 'Manual approval.', 'volume': '95 of 139 minutes.',
         'problem': 'Slow releases.', 'symptoms': ul('Waiting for approver.'), 'impact': 'Batching of changes.',
         'investigation': ol('Stage timings.'), 'root_cause': 'Single approver.', 'mitigation': 'Rota.',
         'solution': 'Approver rota, required reviewers per environment, auto-approve low-risk tiers.',
         'steps': ol('Measure.', 'Rota.', 'Tier rules.'),
         'code': snippet('GitHub Actions environment (untested)', '''jobs:
  deploy-prod:
    environment: prod          # required reviewers and wait timer set on the environment
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: databricks bundle deploy -t prod''', 'yaml', 'untested'),
         'alternatives': ul('Change advisory board (slower).'), 'tradeoffs': 'Control vs speed.', 'validation': 'Lead time down.', 'monitoring': 'Approval wait.',
         'interview': '"Waiting is usually the biggest part of lead time."'},
        {'id': 'sc-fanout', 'title': 'Fan-out join after switch', 'industry': 'Logistics', 'kind': 'Rollback', 'context': 'Depot dimension merge.', 'architecture': 'Blue-green.', 'volume': '418 duplicates.',
         'problem': 'Duplicate keys in published table.', 'symptoms': ul('Post-switch check failed.'), 'impact': 'Minutes of exposure.',
         'investigation': ol('Duplicate keys by depot.'), 'root_cause': 'Depot table not unique on key.', 'mitigation': 'Automatic rollback.',
         'solution': 'Uniqueness test on dimension keys before join; keep post-switch checks.',
         'steps': ol('Rollback.', 'Add key test.', 'Re-release.'),
         'code': snippet('Post-switch check', '''SELECT COUNT(*) - COUNT(DISTINCT shipment_id) FROM fct_shipments;  -- must be 0''', 'sql', 'illustrative'),
         'alternatives': ul('Pre-switch uniqueness gate.'), 'tradeoffs': 'Extra scan.', 'validation': 'Rollback in 2 minutes.', 'monitoring': 'Rollbacks.',
         'interview': '"Post-switch checks plus pointer rollback limit exposure to minutes."'},
    ],
    'questions': [
        Q(1, 'E', 'defence', 'Conceptual', 'Why use several different checks?', 'Coverage.', 'Each layer sees different things; defects missed by one are caught by another.', 'Foundations.', 'One perfect check.', 'Duplicate checks.', 'Defence in depth.'),
        Q(2, 'E', 'order', 'Conceptual', 'Why run the secret scan and contract check first?', 'Cost.', 'They are fast and cheap, so most bad changes fail in minutes before expensive stages.', 'Pipeline design.', 'Random order.', 'Slow checks first.', 'Fast first.'),
        Q(3, 'E', 'forward', 'Multiple choice', 'PR-305 escaped. How was it fixed?', 'Lab.', 'Roll forward with PR-307.', 'Recovery.', 'Restore.', 'Ignoring.', 'Roll forward.', '#lab',
          options=['Roll forward with a fix release', 'Restore from backup', 'Revert the platform', 'No action'], answer=0),
        Q(4, 'E', 'four', 'Conceptual', 'What is the four-eyes rule?', 'Approval.', 'The author cannot approve their own production change; a second person must. GitHub environments can enforce this with required reviewers and the prevent self-review setting.', 'Control.', 'Two authors.', 'Self-approval.', 'Second approver.'),
        Q(5, 'I', 'which', 'Scenario', 'Why could no stage before post-switch checks catch the fan-out join?', 'Visibility.', 'Test data had unique depots and the row change (+1.2%) was under the gate; only the live published table showed duplicate keys.', 'Layers.', 'Bad tests.', 'Blaming the author.', 'Visibility.', '#lab'),
        Q(6, 'I', 'lead', 'Scenario', 'PR-301 took 139 minutes. Where would you start?', 'Waiting.', 'Approval wait was 95 minutes; add a rota or auto-approval for low-risk tiers.', 'Lead time.', 'Faster tests.', 'Optimising the wrong stage.', 'Biggest wait first.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Compute the change fail rate including roll-forwards.', 'Count.', "def change_fail_rate(results, incidents):\n    prod = [r for r in results if r['outcome'] in ('released', 'rolled back')]\n    failed = sum(r['outcome'] == 'rolled back' for r in prod) + len(incidents)\n    return round(failed / len(prod), 2)", 'Metrics.', 'Rollbacks only.', 'Ignoring roll-forwards.', 'Both count.', '#lab',
          output='0.67  (1 rollback + 1 roll forward, of 3 production deployments)'),
        Q(8, 'I', 'ttr', 'Scenario', 'How do you cut PR-305\'s time to restore of 23.1 hours?', 'Detection.', 'Detection was 22 hours: run reconciliation hourly and alert on drift; fixing was already about an hour.', 'Recovery.', 'Faster deploys.', 'Optimising fix time.', 'Detect faster.', '#lab'),
        Q(9, 'A', 'gate', 'Scenario', 'Tighten the prod gate to 1% for all tables?', 'Trade-off.', 'It would catch PR-305 but block legitimate changes on volatile tables; set gates per table from history.', 'Gates.', 'Yes everywhere.', 'One threshold.', 'Per-table gates.', '#lab'),
        Q(10, 'A', 'blameless', 'Scenario', 'What should the PR-305 review produce?', 'Actions.', 'Framework changes: late events in fixture, hourly reconciliation, gate review for event tables; owners and dates.', 'Culture.', 'Blame.', 'Being more careful.', 'System fixes.', '#concepts'),
        Q(11, 'A', 'tiers', 'Scenario', 'Should a docs change go through all eight stages?', 'Proportion.', 'No; path filters and tiering skip irrelevant stages, keeping the framework fast.', 'Design.', 'Yes.', 'One size fits all.', 'Proportionate.', '#concepts'),
        Q(12, 'A', 'shadow', 'Scenario', 'How could PR-305 be caught before prod without perfect fixtures?', 'Shadow.', 'Shadow-run the new code on a copy of production input and compare outputs with the old code before switching.', 'Testing.', 'More unit tests.', 'Relying on fixtures only.', 'Compare old and new.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Present Kestrel\'s deployment framework to leadership.', 'Story.', 'Stages and what each catches; results (3 stopped, 1 rolled back automatically, 1 escape fixed in an hour once found); metrics; improvements (fixtures, reconciliation, approval rota); ownership and review cadence.', 'Synthesis.', 'Tool list.', 'No metrics.', 'Outcomes and loop.', '#concepts'),
        Q(14, 'X', 'zero', 'Open-ended', 'Can a framework guarantee no escapes?', 'Reality.', 'No; it reduces and shortens them. Aim for fast detection and recovery, and learn from each escape.', 'Mindset.', 'Yes.', 'Chasing zero with more gates.', 'Detect and recover.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools implement this on Databricks and GitHub?', 'Stack.', 'GitHub Actions with environments and required reviewers; push protection; pytest and dbt tests; bundles for deploys; Unity Catalog views for blue-green; system tables and reconciliation jobs; Terraform for infrastructure.', 'Tooling.', 'Manual deploys.', 'Too many tools.', 'Composed stack.', '#concepts'),
    ],
    'mistakes': [
        M('One heavy gate', 'Simple.', 'Misses what it cannot see.', 'Layered checks.', 'None.'),
        M('Slow checks first', 'Thorough.', 'Long feedback.', 'Fast checks first.', 'None.'),
        M('Blame after escapes', 'Feels decisive.', 'Hides causes.', 'Blameless, system fixes.', 'None.'),
        M('Daily reconciliation only', 'Cheap.', 'Day-long exposure.', 'Hourly on key tables.', 'Low-risk data.')],
    'decision': {'intro': 'Which layer for which defect?', 'rows': [
        ('Secret in code', 'Policy and secret scan', 'Text pattern.'),
        ('Schema break', 'Contract check', 'Schema.'),
        ('Logic bug on realistic data', 'Test environment data tests', 'Fixtures.'),
        ('Fan-out or duplicates live', 'Post-switch checks + rollback', 'Live result.'),
        ('Subtle drift', 'Reconciliation and observability', 'Production.')]},
    'assessment': {
        'quiz': [
            Z('Stop', 'Changes stopped before prod?', ['3', '2', '4', '1'], 'Scan, contract, test.'),
            Z('RB', 'Which was rolled back?', ['PR-306', 'PR-305', 'PR-304', 'PR-301'], 'Duplicates.'),
            Z('Esc', 'Which escaped?', ['PR-305', 'PR-306', 'PR-303', 'none'], 'Under the gate.'),
            Z('Live', 'Live version after the six changes?', ['1.6.0', '1.7.0', '1.5.0', '1.4.1'], '1.7.0 withdrawn.'),
            Z('TTR', 'Time to restore for the escape?', ['23.1 h', '64 min', '22 h', '2 min'], 'Detect + fix.'),
            Z('Rep', 'Replay with better fixture stops PR-305 at?', ['test environment', 'unit tests', 'gate', 'approval'], 'Data tests.')],
        'assignment': '<p>Map your own deployment process onto the eight stages. For three recent incidents, name the layer that should have caught each one, and the change you would make.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: stage map 3, incident analysis 4, improvements 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Fast checks first.', 'Each layer sees different defects.', 'Post-switch checks + pointer rollback.', 'Detection dominates recovery.', 'Escapes become fixtures.', 'Replay to prove improvements.'],
        'terms': [('Defence in depth', 'Several different checks.'), ('Escape', 'Defect reaching users.'), ('Roll forward', 'Fix with a new release.'), ('Four eyes', 'Second-person approval.'), ('Replay', 'Rerun a past change through an improved pipeline.')],
        'configs': [('STAGES', 'framework.py', 'Stages and minutes'), ('CHANGES', 'framework.py', 'The six changes'), ('gate_limit', 'framework.py', 'Prod gate'), ('tolerance', 'framework.py', 'Reconciliation')],
        'practices': ['Quarterly framework review.', 'Per-table gates.', 'Approver rota.', 'Hourly reconciliation on key tables.'],
        'talking': ['No single check is enough.', 'Measure the framework.', 'Learn from every escape.']},
    'references': [
        {'title': 'DORA: software delivery performance metrics', 'url': 'https://dora.dev/guides/dora-metrics-four-keys/', 'version': 'current', 'note': 'Change fail rate and recovery time.'},
        {'title': 'Databricks: CI/CD on Databricks', 'url': 'https://docs.databricks.com/aws/en/dev-tools/ci-cd/', 'version': 'current', 'note': 'Deployment practices.'},
        {'title': 'Databricks: bundles', 'url': 'https://docs.databricks.com/aws/en/dev-tools/bundles/', 'version': 'current', 'note': 'Deploy definitions.'},
        {'title': 'GitHub: managing environments for deployment', 'url': 'https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments', 'version': 'current', 'note': 'Required reviewers.'},
        {'title': 'Google SRE book: postmortem culture', 'url': 'https://sre.google/sre-book/postmortem-culture/', 'version': 'current', 'note': 'Blameless reviews.'}],
}
