"""Chapter: Automating Databricks deployments (Module 15).

Original explanations, examples and diagrams. Tested code: tools/course_code/bundles (Python with PyYAML; a local
model of resolving and deploying a bundle). The Databricks CLI is shown as untested snippets.
Kestrel Freight is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'databricks-deployment',
    'title': 'Automating Databricks Deployments With Bundles: One Definition, Many Targets',
    'description': 'Define jobs once in a bundle, resolve per target with variables and modes, check policy before '
                   'deploy, and deploy idempotently from CI with service principals.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 with PyYAML (tested model). Declarative Automation Bundles (formerly Databricks Asset Bundles) and the Databricks CLI shown as untested snippets.',
    'lab_minutes': 40,
    'prerequisites': ['CI/CD with GitHub Actions, Jenkins and AWS (this module).', 'Infrastructure as code with Terraform (this module).'],
    'objectives': [
        'Describe a bundle: resources, variables and targets in one file under version control.',
        'Resolve a target: overrides, variable substitution, and development and production modes.',
        'Use service principals and shared root paths for shared targets.',
        'Add organisation policy checks before deployment.',
        'Deploy idempotently, give each developer an isolated copy, and destroy it cleanly.',
    ],
    'why': '<p>Kestrel Freight\'s jobs were created by clicking in three workspaces. Prod ran with a departed engineer\'s identity, staging read the prod catalog, and nobody knew which job definition matched which code. Bundles (Declarative Automation Bundles, formerly Databricks Asset Bundles) put job and pipeline definitions next to the code and deploy them per target from CI.</p>'
           '<p>The lab models the bundle workflow. One <code>databricks.yml</code> resolves to three targets. In dev the job becomes "[dev maya_okoro] shipments-daily-dev" with its schedule paused. Staging runs as a service principal with 2 workers, and prod with 6 workers, alerts to on-call, and the prod catalog. A policy check catches a prod target copied with the staging catalog and no <code>run_as</code>. Redeploying prod changes nothing, changing workers updates job 1001 in place, and two developers each get their own dev copy.</p>',
    'roles': ['Data Engineer', 'Data Platform Engineer', 'Analytics Engineer'],
    'outcomes': ['A bundle layout with targets.', 'Policy checks before deploy.', 'A CI deployment flow for Databricks.'],
    'concepts': {
        'simple': ul(
            '<strong>A bundle</strong> describes jobs, pipelines and other resources in YAML next to the code.',
            '<strong>Targets</strong> (dev, staging, prod) reuse the same definitions with different settings.',
            '<strong>Variables</strong> fill in values such as catalog, worker count or alert address per target.',
            '<strong>Deploy</strong> creates or updates the resources; <strong>destroy</strong> removes them.'),
        'intermediate': '''
<p><strong>Resolution.</strong> A target\'s settings are merged over the top-level definition, and <code>${var.catalog}</code>, <code>${bundle.target}</code> and <code>${workspace.current_user.short_name}</code> are substituted. The lab shows the result per target: catalog, workers, alerts, root path and run identity. Reviewing the resolved output is the best way to catch a wrong value before it reaches prod.</p>
<p><strong>Development mode.</strong> According to the Databricks docs, <code>mode: development</code> prefixes deployed resources with <code>[dev ${workspace.current_user.short_name}]</code> and pauses schedules and triggers. Each developer deploys into their own user folder and gets their own copy, so Maya and Tom don\'t overwrite each other.</p>
<p><strong>Production mode.</strong> <code>mode: production</code> validates that related Lakeflow pipelines are not in development mode, and that the current Git branch matches the target\'s branch if one is set. Databricks recommends running production as a service principal (<code>run_as</code>). Without a service principal, it also checks that paths are not overridden to a specific user and that <code>run_as</code> and permissions are specified.</p>''',
        'advanced': '''
<p><strong>Organisation policy on top.</strong> Built-in validation cannot know your rules. Kestrel adds its own checks to the CI step before deploy: shared targets run as a service principal from a shared root path, prod jobs read only the prod catalog, non-prod jobs never read it, and every job has a failure notification. The copied-target mistake in the lab is caught here.</p>
<p><strong>Idempotent deploys.</strong> The bundle keeps deployment state that maps resource keys to workspace ids, so deploying again updates job 1001 rather than creating a second job. Changes such as workers 6 -> 8 are updates in place. Destroy removes only what the bundle created, which is why a developer can clean up a dev copy safely.</p>
<p><strong>Artefacts.</strong> Build the Python wheel once in CI and reference it from tasks. In the bundle, the <code>artifacts</code> section builds and uploads it on deploy. Pin runtime versions (<code>spark_version</code>) per job and upgrade them deliberately.</p>''',
        'architect': '''
<p><strong>Who owns what.</strong> Terraform owns long-lived platform resources: workspaces, Unity Catalog metastore, catalogs, grants, cluster policies and service principals. Bundles own what ships with the code: jobs, pipelines, dashboards and model serving definitions. Keeping that split avoids two tools fighting over one object.</p>
<p><strong>CI flow.</strong> On a pull request, run <code>bundle validate</code> for every target plus policy checks and unit tests. On merge, deploy to staging and run the job against staging data. On a tag, deploy to prod after approval, authenticated with the prod service principal through workload identity federation (OIDC) rather than a personal token.</p>
<p><strong>Templates.</strong> A bundle template (chapter 9) gives every new pipeline the same targets, policy checks, notifications and permissions from day one.</p>''',
    },
    'diagrams': [
        {'id': 'targets', 'title': 'One bundle, three targets',
         'caption': 'From the lab: the same job definition resolved with different variables, modes and identities.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="dt-t dt-d" class="dg">
<title id="dt-t">Bundle targets</title>
<desc id="dt-d">databricks.yml resolves to dev (prefixed name, paused schedule, kestrel_dev, 1 worker, user folder), staging (service principal, kestrel_staging, 2 workers) and prod (service principal, kestrel_prod, 6 workers, on-call alerts).</desc>
<rect class="dg-acc" x="20" y="75" width="140" height="40"/><text class="dg-txt" x="30" y="100">databricks.yml</text>
<rect class="dg-box" x="220" y="15" width="400" height="45"/><text class="dg-txt" x="230" y="35">dev: [dev maya_okoro] ..., PAUSED</text><text class="dg-mut" x="230" y="52">kestrel_dev, 1 worker, user folder</text>
<rect class="dg-box" x="220" y="72" width="400" height="45"/><text class="dg-txt" x="230" y="92">staging: sp-shipments-staging</text><text class="dg-mut" x="230" y="109">kestrel_staging, 2 workers, shared root</text>
<rect class="dg-box" x="220" y="129" width="400" height="45"/><text class="dg-txt" x="230" y="149">prod: sp-shipments-prod</text><text class="dg-mut" x="230" y="166">kestrel_prod, 6 workers, on-call alerts</text>
<g class="dg-line"><line x1="160" y1="95" x2="220" y2="37"/><line x1="160" y1="95" x2="220" y2="95"/><line x1="160" y1="95" x2="220" y2="151"/></g></svg>'''},
        {'id': 'ci', 'title': 'Bundle deployment in CI',
         'caption': 'Validate and check every target on pull requests; deploy staging on merge and prod on a tag.',
         'svg': '''<svg viewBox="0 0 640 110" role="img" aria-labelledby="dc-t dc-d" class="dg">
<title id="dc-t">CI flow for bundles</title>
<desc id="dc-d">Pull request: validate all targets and policy checks. Merge: deploy staging and run. Tag: approval then deploy prod as a service principal.</desc>
<rect class="dg-box" x="20" y="35" width="180" height="40"/><text class="dg-txt" x="30" y="60">PR: validate + policy</text>
<rect class="dg-box" x="230" y="35" width="180" height="40"/><text class="dg-txt" x="240" y="60">merge: staging + run</text>
<rect class="dg-warn" x="440" y="35" width="180" height="40"/><text class="dg-txt" x="450" y="60">tag: approve, prod</text>
<g class="dg-line"><line x1="200" y1="55" x2="230" y2="55"/><line x1="410" y1="55" x2="440" y2="55"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Resolve one bundle for three targets, run policy checks, deploy idempotently and isolate developer copies.',
        'setup': '<p>Python 3.10 or later with PyYAML. This is a local model; no Databricks workspace or CLI is needed.</p>',
        'steps': [
            '<strong>Run</strong> <code>python bundle_lab.py</code>. Compare the three resolved targets line by line.',
            '<strong>Explain</strong> why the dev schedule is paused and why that matters when two developers deploy.',
            '<strong>Add</strong> a policy rule: prod must have at least 4 workers. Break and fix it.',
            '<strong>Add</strong> a second job to the bundle that depends on the first through a table, and deploy all targets.',
            '<strong>Write</strong> the CI job that runs validate and policy for every target on pull requests.',
        ],
        'code': [
            tested('databricks.yml', 'bundles/databricks.yml', lang='yaml'),
            tested('bundle.py: resolve, policy, workspace', 'bundles/bundle.py'),
            tested('bundle_lab.py', 'bundles/bundle_lab.py', 'bundles/bundle_lab'),
            tested('test_bundle.py', 'bundles/test_bundle.py'),
        ],
        'verify': ul('dev: prefixed and paused; prod: kestrel_prod, 6 workers, service principal.', 'Policy catches staging catalog and missing run_as in prod.', 'Second prod deploy unchanged; workers change updates job 1001.'),
        'extend': ul('Add a Lakeflow pipeline resource and a check that prod pipelines are not in development.', 'Compare the model with real bundle validate output in a free trial workspace.'),
    },
    'scenarios': [
        {'id': 'sc-cli', 'title': 'From clicks to bundles', 'industry': 'Logistics', 'kind': 'Deployment', 'context': '40 jobs in three workspaces.', 'architecture': 'Databricks on AWS.', 'volume': '40 jobs.',
         'problem': 'Hand-made jobs.', 'symptoms': ul('Prod runs as a departed user.', 'Definitions differ by workspace.'), 'impact': 'Failures and audit findings.',
         'investigation': ol('Job inventory.'), 'root_cause': 'No deployment as code.', 'mitigation': 'Generate bundles from existing jobs.',
         'solution': 'Bundles per repository, deployed from CI as service principals.',
         'steps': ol('Generate.', 'Targets.', 'CI.'),
         'code': snippet('Databricks CLI (untested)', '''databricks bundle generate job --existing-job-id 1001   # bootstrap from an existing job
databricks bundle validate -t prod
databricks bundle deploy -t prod
databricks bundle run -t prod shipments_daily
databricks bundle destroy -t dev''', 'bash', 'untested'),
         'alternatives': ul('Terraform jobs.'), 'tradeoffs': 'Migration effort.', 'validation': 'Resolved config reviewed.', 'monitoring': 'Jobs not from bundles.',
         'interview': '"Job definitions belong next to the code that they run."'},
        {'id': 'sc-catalog', 'title': 'The staging job that read prod', 'industry': 'Logistics', 'kind': 'Isolation', 'context': 'Copied target block.', 'architecture': 'Bundles.', 'volume': 'One job.',
         'problem': 'Wrong catalog.', 'symptoms': ul('Staging numbers equal prod.'), 'impact': 'Prod data in a lower environment.',
         'investigation': ol('Resolved config.'), 'root_cause': 'Copy-paste in targets.', 'mitigation': 'Fixed variable.',
         'solution': 'Policy check in CI: catalogs per target; grants that block it anyway.',
         'steps': ol('Policy.', 'Grants.'), 'code': snippet('Policy rule', '''if target != "prod" and "kestrel_prod" in params: fail("non-prod job reads prod catalog")''', 'python', 'illustrative'),
         'alternatives': ul('Separate metastores.'), 'tradeoffs': 'More config.', 'validation': 'Policy tests.', 'monitoring': 'Cross-catalog reads.',
         'interview': '"Check the resolved config, not the file."'},
        {'id': 'sc-sp', 'title': 'The departed owner', 'industry': 'Logistics', 'kind': 'Identity', 'context': 'Prod jobs owned by a person.', 'architecture': 'Workspace jobs.', 'volume': '12 jobs.',
         'problem': 'Jobs fail when user removed.', 'symptoms': ul('Permission errors.'), 'impact': 'Missed SLAs.',
         'investigation': ol('Job owners.'), 'root_cause': 'Personal run identity.', 'mitigation': 'Reassign owner.',
         'solution': 'run_as service principal for shared targets; CI authenticates with OIDC.',
         'steps': ol('Create SP.', 'run_as.', 'OIDC in CI.'), 'code': snippet('Target (untested)', '''targets:
  prod:
    mode: production
    run_as:
      service_principal_name: sp-shipments-prod
    git:
      branch: main''', 'yaml', 'untested'),
         'alternatives': ul('Group ownership.'), 'tradeoffs': 'SP management.', 'validation': 'No personal identities in prod.', 'monitoring': 'Job run_as report.',
         'interview': '"Production never runs as a person."'},
    ],
    'questions': [
        Q(1, 'E', 'bundle', 'Conceptual', 'What is a Databricks bundle?', 'Definition as code.', 'YAML that describes jobs, pipelines and other resources with their targets, kept next to the code and deployed by the CLI.', 'Foundations.', 'A notebook.', 'Clicking jobs.', 'Resources as code.'),
        Q(2, 'E', 'target', 'Multiple choice', 'What is a target?', 'Environment.', 'A named deployment destination (dev, staging, prod) with its own settings.', 'Foundations.', 'A branch.', 'Branch per env.', 'Environment settings.', '#concepts',
          options=['A deployment destination with its own settings', 'A Git branch', 'A cluster', 'A table'], answer=0),
        Q(3, 'E', 'devmode', 'Conceptual', 'What does development mode do to jobs?', 'Docs.', 'Prefixes names with [dev <short_name>] and pauses schedules and triggers.', 'Modes.', 'Nothing.', 'Running schedules in dev.', 'Prefix and pause.'),
        Q(4, 'E', 'sp', 'Conceptual', 'Why run production as a service principal?', 'Identity.', 'Jobs keep working when people leave, and permissions are scoped to the workload.', 'Security.', 'Personal accounts.', 'Personal ownership.', 'Workload identity.'),
        Q(5, 'I', 'resolve', 'Scenario', 'How do you catch a wrong catalog before deploy?', 'Resolved config.', 'Resolve each target and check it with policy rules in CI; review the resolved output, not just the YAML.', 'Policy.', 'Trust the YAML.', 'Copy-paste targets.', 'Check resolved.', '#lab'),
        Q(6, 'I', 'idem', 'Scenario', 'Why doesn\'t a second deploy create a second job?', 'State.', 'Deployment state maps resource keys to workspace ids, so deploy updates the existing job.', 'Deploy.', 'Luck.', 'Manual job creation.', 'State mapping.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write a function that merges a target\'s overrides into the base config.', 'Deep merge.', "import copy\ndef merge(base, over):\n    out = copy.deepcopy(base)\n    for k, v in (over or {}).items():\n        out[k] = merge(out.get(k, {}), v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v\n    return out", 'Resolution.', 'Shallow update.', 'Overwriting whole sections.', 'Recursive.', '#lab',
          output="merge({'a': {'x': 1, 'y': 2}}, {'a': {'y': 3}}) -> {'a': {'x': 1, 'y': 3}}"),
        Q(8, 'I', 'prodmode', 'Scenario', 'What does production mode validate?', 'Docs.', 'Related Lakeflow pipelines are not development; current Git branch matches the target branch if set; without a service principal, no user-specific paths and run_as and permissions specified.', 'Modes.', 'Nothing.', 'Assuming it checks everything.', 'Pipelines, branch, identity.', '#concepts'),
        Q(9, 'A', 'split', 'Scenario', 'Terraform or bundles for a Unity Catalog grant?', 'Ownership.', 'Terraform: grants are long-lived platform objects; bundles own jobs and pipelines released with code.', 'Architecture.', 'Bundles.', 'Two owners.', 'Terraform.', '#concepts'),
        Q(10, 'A', 'devcopies', 'Scenario', 'Two developers deploy the dev target. What happens?', 'Isolation.', 'Each deploys to their own user root path with their own prefix; destroying one copy leaves the other.', 'Dev.', 'They overwrite.', 'Shared dev root.', 'Per-user copies.', '#lab'),
        Q(11, 'A', 'auth', 'Scenario', 'How should CI authenticate to the prod workspace?', 'OIDC.', 'Workload identity federation for the prod service principal; no personal access tokens.', 'Security.', 'PAT in secrets.', 'Personal tokens.', 'Federation.', '#concepts'),
        Q(12, 'A', 'runtime', 'Scenario', 'How do you upgrade the Databricks Runtime safely?', 'Deliberate.', 'Change spark_version in a PR, deploy to staging, run regression tests, then promote; never float to latest.', 'Delivery.', 'Latest always.', 'Floating versions.', 'Pin and test.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Databricks deployment for Kestrel Freight.', 'Components.', 'Terraform for workspaces, catalogs, grants, policies, service principals; bundles per repository with dev/staging/prod targets; policy checks on resolved targets; CI validate on PR, staging on merge, prod on tag with approval; OIDC auth; wheels built once; templates for new pipelines; audit of deployments.', 'Synthesis.', 'Manual jobs.', 'Personal identities.', 'Split ownership, CI.', '#concepts'),
        Q(14, 'X', 'drift', 'Open-ended', 'Someone edits a deployed prod job in the UI. What happens and what should?', 'Drift.', 'The next deploy overwrites it; restrict edit permissions in prod, alert on manual changes, and require changes through the bundle.', 'Governance.', 'Keep UI edits.', 'Allowing UI edits in prod.', 'Code is truth.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Bundles, Terraform or the Jobs API directly?', 'Choice.', 'Bundles for code-coupled resources; Terraform for platform; the API only for tooling that bundles cannot express.', 'Tooling.', 'API scripts.', 'Custom scripts everywhere.', 'Bundles plus Terraform.', '#concepts'),
    ],
    'mistakes': [
        M('Jobs created by clicking', 'Fast.', 'Untracked differences.', 'Bundles from CI.', 'Exploration in dev.'),
        M('Production as a person', 'Easy.', 'Breaks when they leave.', 'Service principal.', 'None.'),
        M('Copy-pasted targets', 'Quick.', 'Wrong catalog.', 'Policy on resolved config.', 'None.'),
        M('UI edits in prod', 'Hotfix speed.', 'Overwritten or drift.', 'Change through bundle.', 'Break-glass with follow-up.')],
    'decision': {'intro': 'Which tool owns which Databricks object?', 'rows': [
        ('Workspace, metastore, catalogs, grants', 'Terraform', 'Long-lived platform.'),
        ('Jobs, pipelines, dashboards', 'Bundles', 'Released with code.'),
        ('Run identity', 'run_as service principal', 'Stable ownership.'),
        ('Org rules', 'Policy checks in CI', 'Beyond built-in validation.')]},
    'assessment': {
        'quiz': [
            Z('Dev', 'dev job name?', ['[dev maya_okoro] shipments-daily-dev', 'shipments-daily-dev', 'shipments-daily-prod', '[prod] ...'], 'Prefix.'),
            Z('Pause', 'dev schedule?', ['PAUSED', 'UNPAUSED', 'Deleted', 'Hourly'], 'Development mode.'),
            Z('Prod', 'prod workers?', ['6', '1', '2', '8'], 'Variable.'),
            Z('Policy', 'What did policy catch?', ['Staging catalog and no run_as in prod', 'Nothing', 'Paused schedule', 'Wrong host'], 'Copied target.'),
            Z('Again', 'Second prod deploy?', ['unchanged', 'create', 'update', 'error'], 'Idempotent.'),
            Z('Name', 'Current product name?', ['Declarative Automation Bundles', 'Delta Bundles', 'Job Packs', 'Unity Bundles'], 'Formerly Asset Bundles.')],
        'assignment': '<p>Write a bundle design for a pipeline you know: resources, variables, targets and modes, run identities, policy checks, and the CI steps for pull request, merge and release.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: resources and variables 2, targets and identities 3, policy 2, CI 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['One definition, many targets.', 'Dev: prefix and pause.', 'Prod: service principal, shared root.', 'Policy on resolved config.', 'Deploy is idempotent.', 'Terraform for platform, bundles for code.'],
        'terms': [('Bundle', 'Resources and targets as YAML.'), ('Target', 'Deployment destination.'), ('Mode', 'development or production behaviour.'), ('run_as', 'Identity the job runs as.'), ('root_path', 'Where the bundle is deployed in the workspace.')],
        'configs': [('mode', 'databricks.yml', 'development / production'), ('variables', 'databricks.yml', 'Per-target values'), ('run_as', 'databricks.yml', 'Service principal')],
        'practices': ['Validate every target on PR.', 'OIDC for CI.', 'Pin runtimes.', 'Restrict UI edits in prod.'],
        'talking': ['Job definitions live next to the code.', 'Production never runs as a person.', 'Check the resolved config, not the file.']},
    'references': [
        {'title': 'Databricks: what are Declarative Automation Bundles?', 'url': 'https://docs.databricks.com/aws/en/dev-tools/bundles/', 'version': 'current', 'note': 'Formerly Databricks Asset Bundles.'},
        {'title': 'Databricks: bundle deployment modes', 'url': 'https://docs.databricks.com/aws/en/dev-tools/bundles/deployment-modes', 'version': 'current', 'note': 'Development and production behaviour.'},
        {'title': 'Databricks: bundle variables', 'url': 'https://docs.databricks.com/aws/en/dev-tools/bundles/variables', 'version': 'current', 'note': 'Substitution.'},
        {'title': 'Databricks: specify a run identity', 'url': 'https://docs.databricks.com/aws/en/dev-tools/bundles/run-as', 'version': 'current', 'note': 'run_as.'},
        {'title': 'Databricks: CI/CD', 'url': 'https://docs.databricks.com/aws/en/dev-tools/ci-cd', 'version': 'current', 'note': 'Pipelines with bundles.'}],
}
