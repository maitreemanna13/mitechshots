"""Chapter: Infrastructure as code with Terraform (Module 15).

Original explanations, examples and diagrams. Tested code: tools/course_code/tf_state (a small plan/apply engine
using boto3 against moto). Real Terraform is shown as untested snippets. Kestrel Freight is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'terraform-iac',
    'title': 'Infrastructure as Code With Terraform: Plan, State, Drift and Safe Change',
    'description': 'Learn how Terraform plans and applies by running a small engine against moto: dependency order, '
                   'state, drift, replace, prevent_destroy, locking and workspaces.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10, boto3 and moto 5.2 (tested model). Terraform 1.x HCL and the S3 backend shown as untested snippets.',
    'lab_minutes': 45,
    'prerequisites': ['CI/CD with GitHub Actions, Jenkins and AWS (this module).', 'AWS storage and processing: S3, Glue, EMR, Lambda and containers (Module 11) helps.'],
    'objectives': [
        'Explain declarative infrastructure: desired state, real state and the plan between them.',
        'Order resources by references, and know which attribute changes force replacement.',
        'Detect drift by refreshing real infrastructure, and correct it through code.',
        'Protect critical resources with prevent_destroy, and serialise applies with state locking.',
        'Separate environments with workspaces or separate state, from one codebase.',
    ],
    'why': '<p>Kestrel Freight built its first buckets and tables by clicking in the console. Six months later nobody could rebuild production, dev and prod differed in ways nobody had recorded, and a well-meant console change disabled versioning on the raw bucket. Infrastructure as code makes the platform reviewable, repeatable and recoverable.</p>'
           '<p>The lab runs a small Terraform-like engine against moto\'s in-memory AWS, so you can see what Terraform does inside. The first apply creates 4 resources, and the next plan shows no changes. A console change to versioning appears as drift and is fixed by the next apply. Changing the table\'s key needs a replace, which <code>prevent_destroy</code> refuses. A second apply is blocked by the state lock. The prod workspace gets its own state and its own 4 resources from the same code.</p>',
    'roles': ['Data Platform Engineer', 'Cloud Engineer', 'Data Architect', 'DevOps Engineer'],
    'outcomes': ['Confidence reading and reviewing plans.', 'A state and environment layout.', 'Guardrails for critical resources.'],
    'concepts': {
        'simple': ul(
            '<strong>Infrastructure as code</strong>: buckets, tables, jobs and permissions are described in files, reviewed and applied by a tool.',
            '<strong>Declarative</strong>: you describe what should exist; the tool works out what to change.',
            '<strong>Plan</strong> shows the changes before they happen: create, update, replace or delete.',
            '<strong>State</strong> records what the tool manages, so it can compare and update later.'),
        'intermediate': '''
<p><strong>References set the order.</strong> The versioning resource refers to <code>${aws_s3_bucket.raw.bucket}</code>, so the bucket is created first. Terraform builds the same dependency graph from references and runs independent resources in parallel.</p>
<p><strong>Refresh, then compare.</strong> A plan reads what really exists, compares it with the configuration, and uses state to know which real objects it owns. If someone suspends versioning in the console, the plan shows <code>status: Suspended -> Enabled</code> and the lab marks it as drift. The fix is to apply the code, not to click again.</p>
<p><strong>Update or replace.</strong> Some attributes can change in place (tags, versioning status). Others force a new resource (a bucket name, a table\'s key). A replace deletes the old resource, and its data with it. Always read the plan for <code>replace</code> and <code>delete</code> before approving.</p>''',
        'advanced': '''
<p><strong>Guardrails.</strong> <code>lifecycle { prevent_destroy = true }</code> makes any plan that would destroy the resource fail, including a replace. In the lab, the key change on the watermarks table is refused. Removing the guard has to be its own reviewed change, which is the point. Back up critical data stores and enable deletion protection where the service offers it.</p>
<p><strong>State is sensitive and shared.</strong> Keep it in a remote backend (an S3 bucket with versioning and encryption), never in Git. Apply from CI with one identity per environment. Lock the state so that two applies cannot interleave: the lab\'s DynamoDB conditional write rejects the laptop while <code>ci-run-44</code> holds the lock. Current Terraform can lock with a lock file in S3 (<code>use_lockfile = true</code>), and the DynamoDB table option is deprecated. The lab uses the DynamoDB pattern because it shows clearly how a conditional write gives a lock.</p>
<p><strong>Environments.</strong> Workspaces keep a separate state per environment under one backend (<code>env:/dev/...</code>, <code>env:/prod/...</code>). Many teams prefer separate directories or separate state backends and accounts for prod, so that a mistake in dev cannot touch prod state. Either way, the same module code is used with different variables.</p>''',
        'architect': '''
<p><strong>Modules.</strong> Package patterns such as "a data domain: raw and curated buckets, a catalog database, a watermark table and IAM roles" as a versioned module. Domains call it with parameters, so standards (encryption, tags, versioning) are built in, not remembered.</p>
<p><strong>Plans in CI.</strong> Run <code>terraform plan</code> on every pull request and post the plan for review. Apply only from main or a release, with approval for prod (chapter 2). Store the plan file, and apply exactly that plan.</p>
<p><strong>Databricks too.</strong> The Databricks Terraform provider manages workspaces, Unity Catalog objects, grants, cluster policies and jobs. Use Terraform for long-lived platform resources, and Asset Bundles for pipeline code and jobs that change with each release (chapter 5).</p>''',
    },
    'diagrams': [
        {'id': 'cycle', 'title': 'Config, state and reality',
         'caption': 'Plan compares configuration with refreshed reality, using state to know what it owns.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="tf-t tf-d" class="dg">
<title id="tf-t">Plan and apply cycle</title>
<desc id="tf-d">Configuration in Git and state in S3 feed the plan, which also refreshes real AWS resources. Apply changes AWS and writes new state. A console change to AWS appears as drift in the next plan.</desc>
<rect class="dg-box" x="20" y="20" width="150" height="40"/><text class="dg-txt" x="30" y="45">config (Git)</text>
<rect class="dg-box" x="20" y="110" width="150" height="40"/><text class="dg-txt" x="30" y="135">state (S3, locked)</text>
<rect class="dg-acc" x="240" y="65" width="120" height="40"/><text class="dg-txt" x="255" y="90">plan / apply</text>
<rect class="dg-box" x="440" y="65" width="170" height="40"/><text class="dg-txt" x="450" y="90">real AWS resources</text>
<g class="dg-line"><line x1="170" y1="40" x2="240" y2="80"/><line x1="170" y1="130" x2="240" y2="90"/><line x1="360" y1="85" x2="440" y2="85"/></g>
<text class="dg-mut" x="440" y="135">console change -> drift</text></svg>'''},
        {'id': 'actions', 'title': 'Four plan actions',
         'caption': 'From the lab: update in place is safe; replace and delete deserve a careful look.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="pa-t pa-d" class="dg">
<title id="pa-t">Plan actions</title>
<desc id="pa-d">create: new resource. update: tags or versioning changed in place. replace: table key change, destroys data, blocked by prevent_destroy. delete: removed from config.</desc>
<g class="dg-mut"><text x="20" y="30">create   4 resources on first apply</text>
<text x="20" y="60">update   versioning drift; +cost_centre tag</text>
<text x="20" y="90">replace  table key source -> source_id (destroys data; blocked by prevent_destroy)</text>
<text x="20" y="120">delete   resource removed from configuration</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Plan and apply infrastructure against moto, then handle drift, a forced replace, a lock and a second workspace.',
        'setup': '<p>Python 3.10 or later with boto3 and moto (<code>pip install boto3 moto</code>). Everything runs in memory; no AWS account is used.</p>',
        'steps': [
            '<strong>Run</strong> <code>python iac_lab.py</code>. Why are the buckets created before the versioning resource?',
            '<strong>Explain</strong> why the versioning change is shown as drift and the tag change is not.',
            '<strong>Remove</strong> <code>aws_s3_bucket.curated</code> from main.tf.json and plan. What happens to its data in real life?',
            '<strong>Add</strong> server-side encryption to the bucket resource in the provider and config.',
            '<strong>Compare</strong> the workspace layout with one backend per environment. Which would you use for prod?',
        ],
        'code': [
            tested('main.tf.json', 'tf_state/main.tf.json', lang='json'),
            tested('iac.py: resources, plan, apply, backend, provider', 'tf_state/iac.py'),
            tested('iac_lab.py', 'tf_state/iac_lab.py', 'tf_state/iac_lab'),
            tested('test_iac.py', 'tf_state/test_iac.py'),
        ],
        'verify': ul('First apply: 4 creates; second plan: no changes.', 'Drift on versioning corrected.', 'Key change refused by prevent_destroy; laptop apply blocked by lock; prod has its own state.'),
        'extend': ul('Add a delete-protection flag to the DynamoDB table.', 'Write the same resources as Terraform HCL and compare with the JSON syntax.'),
    },
    'scenarios': [
        {'id': 'sc-hcl', 'title': 'The data domain module', 'industry': 'Logistics', 'kind': 'IaC', 'context': 'Six data domains.', 'architecture': 'S3, Glue catalog, DynamoDB.', 'volume': '6 domains x 3 environments.',
         'problem': 'Hand-built, inconsistent infrastructure.', 'symptoms': ul('Missing encryption.', 'Untagged buckets.'), 'impact': 'Audit findings.',
         'investigation': ol('Inventory.'), 'root_cause': 'Console provisioning.', 'mitigation': 'Import into Terraform.',
         'solution': 'A versioned domain module with standards built in.',
         'steps': ol('Write module.', 'Import existing.', 'Plan in CI.'),
         'code': snippet('Terraform HCL (untested)', '''terraform {
  backend "s3" {
    bucket       = "kestrel-tf-state"
    key          = "pipelines/terraform.tfstate"
    region       = "eu-west-2"
    encrypt      = true
    use_lockfile = true
  }
}

resource "aws_s3_bucket" "raw" {
  bucket = "kestrel-${var.env}-raw"
  tags   = { owner = "data-platform", env = var.env }
}

resource "aws_s3_bucket_versioning" "raw" {
  bucket = aws_s3_bucket.raw.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_dynamodb_table" "watermarks" {
  name         = "kestrel-${var.env}-watermarks"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "source"
  attribute { name = "source", type = "S" }
  lifecycle { prevent_destroy = true }
}''', 'text', 'untested'),
         'alternatives': ul('CloudFormation.', 'Pulumi.'), 'tradeoffs': 'Learning curve.', 'validation': 'Plan shows no changes after import.', 'monitoring': 'Drift detection job.',
         'interview': '"Standards in a module are applied, not remembered."'},
        {'id': 'sc-drift', 'title': 'The console fix', 'industry': 'Logistics', 'kind': 'Drift', 'context': 'Incident at night.', 'architecture': 'Terraform-managed S3.', 'volume': 'One bucket.',
         'problem': 'Versioning suspended by hand.', 'symptoms': ul('Next plan shows change.'), 'impact': 'No recovery of overwritten files.',
         'investigation': ol('Plan and CloudTrail.'), 'root_cause': 'Manual change.', 'mitigation': 'Apply from code.',
         'solution': 'Scheduled drift plans; read-only console roles; break-glass with follow-up PR.',
         'steps': ol('Nightly plan.', 'Alert on changes.', 'Restrict console.'), 'code': snippet('Drift check (untested)', '''terraform plan -detailed-exitcode   # exit 2 means changes: raise a drift alert''', 'bash', 'untested'),
         'alternatives': ul('AWS Config rules.'), 'tradeoffs': 'Slower emergency fixes.', 'validation': 'Drift alert test.', 'monitoring': 'Drift count.',
         'interview': '"Fix drift through code, not by clicking again."'},
        {'id': 'sc-replace', 'title': 'The plan nobody read', 'industry': 'Logistics', 'kind': 'Destructive change', 'context': 'Rename a table key.', 'architecture': 'DynamoDB watermarks.', 'volume': '1 table.',
         'problem': 'Plan showed replace.', 'symptoms': ul('Watermarks lost after apply.'), 'impact': 'Full reloads.',
         'investigation': ol('Plan output.'), 'root_cause': 'Force-new attribute; no guard.', 'mitigation': 'Restore from backup.',
         'solution': 'prevent_destroy on stateful resources; plan review that flags replace and delete.',
         'steps': ol('Guards.', 'Policy check on plans.'), 'code': snippet('Plan review', '''terraform show -json plan.out | jq '.resource_changes[] | select(.change.actions | index("delete"))' ''', 'bash', 'untested'),
         'alternatives': ul('Migration with a new table and copy.'), 'tradeoffs': 'Extra steps.', 'validation': 'CI blocks delete on guarded resources.', 'monitoring': 'Destructive plans.',
         'interview': '"Read every replace and delete before approving."'},
    ],
    'questions': [
        Q(1, 'E', 'iac', 'Conceptual', 'What is infrastructure as code?', 'Files.', 'Describing infrastructure in versioned files that a tool applies, so it is reviewable and repeatable.', 'Foundations.', 'Scripts only.', 'Console changes.', 'Code for infra.'),
        Q(2, 'E', 'plan', 'Multiple choice', 'What does terraform plan do?', 'Preview.', 'Shows the changes needed to make real infrastructure match the configuration, without making them.', 'Foundations.', 'Applies changes.', 'Skipping plans.', 'Preview.', '#concepts',
          options=['Shows changes without making them', 'Applies changes', 'Deletes state', 'Formats code'], answer=0),
        Q(3, 'E', 'state', 'Conceptual', 'Why does Terraform keep state?', 'Ownership.', 'To map configuration to real objects it manages, so it can update and delete them later.', 'State.', 'For logs.', 'State in Git.', 'Mapping.'),
        Q(4, 'E', 'drift', 'Conceptual', 'What is drift?', 'Out of band.', 'Real infrastructure changed outside the code, so it no longer matches the configuration.', 'Drift.', 'A bug.', 'Fixing by hand.', 'Outside changes.'),
        Q(5, 'I', 'replace', 'Scenario', 'A plan shows replace for a DynamoDB table. What do you check?', 'Data loss.', 'Which attribute forces it, whether data is lost, and whether a migration (new table, copy, switch) is needed instead.', 'Safety.', 'Approve.', 'Not reading plans.', 'Force-new.', '#lab'),
        Q(6, 'I', 'lock', 'Scenario', 'Why lock state?', 'Concurrency.', 'Two applies at once can corrupt state or make conflicting changes; a lock lets only one proceed.', 'State.', 'Speed.', 'Local state.', 'One writer.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write a function that classifies a change as update or replace.', 'Force-new.', "FORCE_NEW = {'aws_dynamodb_table': {'name', 'hash_key'}}\ndef action(rtype, want, real):\n    changed = [k for k in want if want[k] != real.get(k)]\n    if not changed:\n        return 'no-op'\n    return 'replace' if any(k in FORCE_NEW.get(rtype, ()) for k in changed) else 'update'", 'Plans.', 'Always update.', 'Ignoring force-new.', 'Check attributes.', '#lab',
          output="action('aws_dynamodb_table', {'hash_key': 'source_id'}, {'hash_key': 'source'}) -> 'replace'"),
        Q(8, 'I', 'ws', 'Scenario', 'Workspaces or separate backends for prod?', 'Isolation.', 'Workspaces share a backend and credentials; separate backends (and accounts) isolate prod better. Many teams use workspaces for dev/test and a separate backend for prod.', 'Environments.', 'One state for all.', 'Shared prod credentials.', 'Isolate prod.', '#concepts'),
        Q(9, 'A', 'guard', 'Scenario', 'How do you stop accidental deletion of critical stores?', 'Guards.', 'prevent_destroy, service deletion protection, backups, and a CI policy check that blocks delete actions on tagged resources.', 'Safety.', 'Trust reviewers.', 'No guard.', 'Layers.', '#concepts'),
        Q(10, 'A', 'secrets', 'Scenario', 'State contains secrets. How do you protect it?', 'Sensitive.', 'Remote backend with encryption and restricted access, versioning, no state in Git, avoid secrets in state where possible (read from a secret manager at runtime).', 'Security.', 'Git.', 'Public buckets.', 'Encrypt and restrict.', '#concepts'),
        Q(11, 'A', 'import', 'Scenario', 'Production was built by hand. How do you bring it under Terraform?', 'Import.', 'Write config, import existing resources into state, plan until no changes, then manage only through code.', 'Migration.', 'Recreate everything.', 'Destroying prod.', 'Import then plan clean.', '#concepts'),
        Q(12, 'A', 'bundles', 'Scenario', 'Terraform or Asset Bundles for Databricks jobs?', 'Split.', 'Terraform for long-lived platform resources (workspaces, catalogs, grants, policies); Bundles for jobs and pipelines released with code.', 'Databricks.', 'One tool for all.', 'Duplicated ownership.', 'By change rate.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Kestrel Freight\'s IaC layout.', 'Components.', 'Versioned modules per pattern (domain storage, catalog, IAM); environment root configs; remote state per environment with locking and encryption; prod in its own account and backend; plans in PRs, apply from CI with approval; drift checks nightly; guards on stateful resources; Databricks provider for platform objects.', 'Synthesis.', 'One big state.', 'Applies from laptops.', 'Modules, states, CI.', '#concepts'),
        Q(14, 'X', 'size', 'Open-ended', 'One state with 2,000 resources is slow and risky. What do you do?', 'Split.', 'Split state by lifecycle and ownership (network, platform, each domain); use data sources or outputs between them; smaller blast radius and faster plans.', 'Design.', 'Bigger machines.', 'One monolith.', 'Split by ownership.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Terraform, CloudFormation or CDK for a data platform on AWS and Databricks?', 'Choice.', 'Terraform covers both AWS and Databricks with one tool; CloudFormation or CDK suit AWS-only teams. Choose one primary tool and keep state ownership clear.', 'Tooling.', 'All three.', 'Mixed ownership.', 'One tool, clear ownership.', '#concepts'),
    ],
    'mistakes': [
        M('Clicking in the console', 'Fast.', 'Drift and no rebuild.', 'Code and CI.', 'Break-glass with follow-up PR.'),
        M('Approving without reading', 'Speed.', 'Replace destroys data.', 'Review replace and delete.', 'None.'),
        M('State in Git or local', 'Easy.', 'Secrets leaked, conflicts.', 'Remote, locked, encrypted.', 'Throwaway labs.'),
        M('One state for everything', 'Simple.', 'Slow and risky.', 'Split by ownership.', 'Tiny platforms.')],
    'decision': {'intro': 'Which plan action needs what review?', 'rows': [
        ('create', 'Normal review', 'New resource.'),
        ('update in place', 'Check the attributes', 'Usually safe.'),
        ('replace', 'Data-loss review; guard', 'Destroys and recreates.'),
        ('delete', 'Owner approval; guard', 'Removes resource.')]},
    'assessment': {
        'quiz': [
            Z('First', 'First apply creates?', ['4 resources', '1', '0', '5'], 'From empty.'),
            Z('Second', 'Second plan?', ['No changes', '4 creates', 'Drift', 'Error'], 'Idempotent.'),
            Z('Drift', 'What drifted?', ['Versioning status', 'Tags', 'Table key', 'Bucket name'], 'Console change.'),
            Z('Guard', 'Why was the key change refused?', ['prevent_destroy', 'Lock', 'Syntax', 'Drift'], 'Replace needed.'),
            Z('Lock', 'Laptop apply result?', ['state locked by ci-run-44', 'applied', 'drift', 'refused by guard'], 'One writer.'),
            Z('Ws', 'Prod state resources after apply?', ['4', '0', '8', '5'], 'Separate state.')],
        'assignment': '<p>Design the infrastructure-as-code layout for a platform you know: modules, environments and state backends, locking, CI plan and apply flow, guards for stateful resources and drift detection.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: modules and environments 3, state 2, CI flow 2, guards and drift 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Declarative: describe the end state.', 'References order resources.', 'Refresh shows drift.', 'Replace destroys data.', 'prevent_destroy and locks.', 'Separate state per environment.'],
        'terms': [('State', 'Map from config to real objects.'), ('Drift', 'Outside change.'), ('Force-new', 'Attribute that needs replacement.'), ('Workspace', 'Separate state for one config.'), ('Backend', 'Where state is stored.')],
        'configs': [('FORCE_NEW', 'iac.py', 'Attributes forcing replace'), ('prevent_destroy', 'main.tf.json', 'Guard'), ('use_lockfile', 'S3 backend', 'Current locking option')],
        'practices': ['Plans in PRs.', 'Apply from CI only.', 'Nightly drift plans.', 'Modules with standards.'],
        'talking': ['Fix drift through code.', 'Read every replace and delete.', 'Standards in modules are applied, not remembered.']},
    'references': [
        {'title': 'Terraform: state', 'url': 'https://developer.hashicorp.com/terraform/language/state', 'version': '1.x', 'note': 'Purpose of state.'},
        {'title': 'Terraform: S3 backend', 'url': 'https://developer.hashicorp.com/terraform/language/backend/s3', 'version': '1.x', 'note': 'use_lockfile; dynamodb_table deprecated.'},
        {'title': 'Terraform: lifecycle meta-argument', 'url': 'https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle', 'version': '1.x', 'note': 'prevent_destroy.'},
        {'title': 'Terraform: JSON configuration syntax', 'url': 'https://developer.hashicorp.com/terraform/language/syntax/json', 'version': '1.x', 'note': 'The lab\'s config format.'},
        {'title': 'Databricks Terraform provider', 'url': 'https://registry.terraform.io/providers/databricks/databricks/latest/docs', 'version': 'current', 'note': 'Platform resources.'}],
}
