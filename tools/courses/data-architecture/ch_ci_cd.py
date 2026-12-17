"""Chapter: CI/CD with GitHub Actions, Jenkins and AWS (Module 15).

Original explanations, examples and diagrams. Tested code: tools/course_code/ci_runner (Python with PyYAML; a local
model of a CI runner executing real steps). All data is generated. Kestrel Freight is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'ci-cd-pipelines',
    'title': 'CI/CD for Data Pipelines: Test Every Change, Build Once, Promote With Approval',
    'description': 'Run a workflow with path filters, needs, a data-test matrix, one reproducible artefact and an '
                   'approval gate, then map it to GitHub Actions, Jenkins and AWS.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 with PyYAML 6 (a local model of a runner). GitHub Actions, Jenkins and CodePipeline shown as untested snippets.',
    'lab_minutes': 40,
    'prerequisites': ['Git and branching strategies for data teams (this module).'],
    'objectives': [
        'Explain continuous integration and continuous delivery for data code.',
        'Use path filters, job dependencies and a matrix to run the right checks quickly.',
        'Run unit tests and data tests on every pull request, and block the build when either fails.',
        'Build one reproducible artefact and deploy that same artefact to each environment.',
        'Gate production with an approval, and map the design to GitHub Actions, Jenkins and AWS CodePipeline.',
    ],
    'why': '<p>Kestrel Freight\'s engineers used to deploy by copying files from a laptop. A change that removed the minimum shipment charge reached production on a Friday, and every small parcel was billed 0.00. Continuous integration would have stopped it at the pull request. Continuous delivery makes the safe path also the easy path.</p>'
           '<p>The lab runs one workflow against six events. A docs-only pull request does not trigger the workflow at all. The buggy pull request fails both the unit tests and the edge-case data test, so build and deploys are skipped. After the fix, main deploys artefact 66beee09d879 to dev. The v2.3.0 tag rebuilds the byte-identical artefact, waits for approval, and then deploys the same 66beee09d879 to production.</p>',
    'roles': ['Data Engineer', 'Platform Engineer', 'DevOps Engineer', 'Analytics Engineer'],
    'outcomes': ['A CI workflow for data code.', 'A promotion path with approvals.', 'A map from design to tools.'],
    'concepts': {
        'simple': ul(
            '<strong>Continuous integration (CI)</strong>: every change is built and tested automatically before it merges.',
            '<strong>Continuous delivery (CD)</strong>: every merged change can be deployed by an automated, repeatable process.',
            '<strong>An artefact</strong> is the packaged output of a build: a wheel, a zip or a bundle.',
            '<strong>An environment gate</strong> pauses a deployment until a named person approves it.'),
        'intermediate': '''
<p><strong>Run the right checks.</strong> Path filters skip the workflow when only documentation changes. <code>needs</code> orders jobs: lint first, then unit and data tests in parallel, then the build. A matrix runs the same data test on the typical and the edge-case samples. Fast feedback keeps people using CI rather than working around it.</p>
<p><strong>Unit tests and data tests.</strong> Unit tests check functions: 100 kg at 0.35 is 35.00, and 2 kg costs the 12.00 minimum. Data tests run the transform on sample data and assert properties: no cost below the minimum, and every cost rounded to pence. The buggy change failed one of each. The typical sample passed, which is why edge cases need their own data.</p>
<p><strong>Branch rules in the workflow.</strong> Pull requests run checks only. A merge to main deploys to dev. A tag such as <code>v2.3.0</code> deploys to production after approval. Each environment receives the same code; only its configuration differs (chapter 6).</p>''',
        'advanced': '''
<p><strong>Build once, promote the same thing.</strong> What you tested must be what you deploy. Either build once and pass the artefact between stages, or make the build reproducible, so that a rebuild is byte-identical. The lab fixes file dates in the zip, so the tag build hashes to 66beee09d879 again. Record the hash at every deployment so that the audit trail can prove it (Module 14, chapter 7).</p>
<p><strong>Approvals and separation of duties.</strong> Production environments require a reviewer who is not the author. GitHub environments, Jenkins <code>input</code> steps and CodePipeline manual approval actions all implement this. The approval is part of the deployment record.</p>
<p><strong>Secrets in CI.</strong> Use short-lived credentials (OIDC federation to AWS, or Databricks workload identity) instead of long-lived keys stored as secrets. Scope them per environment, so that a pull request job cannot reach production.</p>''',
        'architect': '''
<p><strong>Tool mapping.</strong> GitHub Actions: workflows, jobs with <code>needs</code>, matrix, environments with required reviewers. Jenkins: declarative pipelines with stages, <code>when</code> conditions, <code>parallel</code> and <code>input</code>. AWS: CodeBuild for jobs and CodePipeline for stages and manual approvals. Databricks: Asset Bundles deployed from any of these (chapter 5). The design matters more than the tool.</p>
<p><strong>Pipeline as code.</strong> The workflow lives in the repository, is reviewed like code, and changes to it trigger the workflow. Shared steps live in reusable workflows or shared libraries, so 40 repositories don\'t each reinvent testing.</p>
<p><strong>Speed budget.</strong> Keep pull-request checks under about 10 minutes. Use small samples for data tests on pull requests, and run larger regression tests on main or nightly (chapter 7).</p>''',
    },
    'diagrams': [
        {'id': 'flow', 'title': 'One workflow, three kinds of event',
         'caption': 'From the lab: pull requests test; main deploys to dev; tags deploy the same artefact to production after approval.',
         'svg': '''<svg viewBox="0 0 640 180" role="img" aria-labelledby="ci-t ci-d" class="dg">
<title id="ci-t">CI/CD flow</title>
<desc id="ci-d">lint, then unit tests and data tests with a two-sample matrix, then build one artefact, then deploy to dev on main or wait for approval and deploy to production on a tag.</desc>
<rect class="dg-box" x="10" y="70" width="70" height="35"/><text class="dg-txt" x="20" y="92">lint</text>
<rect class="dg-box" x="110" y="30" width="110" height="35"/><text class="dg-txt" x="120" y="52">unit</text>
<rect class="dg-box" x="110" y="110" width="110" height="35"/><text class="dg-txt" x="120" y="132">data x2</text>
<rect class="dg-acc" x="250" y="70" width="110" height="35"/><text class="dg-txt" x="260" y="92">build 66beee</text>
<rect class="dg-box" x="400" y="30" width="110" height="35"/><text class="dg-txt" x="410" y="52">dev (main)</text>
<rect class="dg-warn" x="400" y="110" width="90" height="35"/><text class="dg-txt" x="405" y="132">approval</text>
<rect class="dg-box" x="520" y="110" width="110" height="35"/><text class="dg-txt" x="525" y="132">prod (tag)</text>
<g class="dg-line"><line x1="80" y1="87" x2="110" y2="47"/><line x1="80" y1="87" x2="110" y2="127"/><line x1="220" y1="47" x2="250" y2="87"/><line x1="220" y1="127" x2="250" y2="87"/><line x1="360" y1="87" x2="400" y2="47"/><line x1="360" y1="87" x2="400" y2="127"/><line x1="490" y1="127" x2="520" y2="127"/></g></svg>'''},
        {'id': 'bug', 'title': 'What stopped the bug',
         'caption': 'Unit and edge-case data tests failed; the typical sample passed.',
         'svg': '''<svg viewBox="0 0 640 130" role="img" aria-labelledby="cb-t cb-d" class="dg">
<title id="cb-t">Checks on the buggy change</title>
<desc id="cb-d">lint passed; unit tests failed; data test on typical sample passed; data test on edge cases failed with costs of 0.00; build and deploys skipped.</desc>
<g class="dg-mut"><text x="20" y="30">lint: success</text><text x="20" y="55">unit: failure (minimum charge test)</text><text x="20" y="80">data typical: success (42.18, 16.80, 144.00)</text><text x="20" y="105">data edge_cases: failure (0.00, 12.00, 0.00)</text>
<text x="400" y="55">build: skipped</text><text x="400" y="80">deploys: skipped</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Run one CI/CD workflow against six events with real test steps, and promote one artefact to production.',
        'setup': '<p>Python 3.10 or later with PyYAML (<code>pip install pyyaml</code>). The runner copies a small project into a temporary folder and runs each step as a real command.</p>',
        'steps': [
            '<strong>Run</strong> <code>python ci_lab.py</code>. Which events ran the workflow, and why did the docs change not?',
            '<strong>Remove</strong> the <code>edge_cases</code> sample from the matrix and rerun the buggy event. What still catches the bug?',
            '<strong>Change</strong> the zip date to the current time. Do dev and production still receive the same hash? What does that mean for audits?',
            '<strong>Add</strong> a <code>security</code> job that scans for secrets and make <code>build</code> need it.',
            '<strong>Translate</strong> workflow.yml into a Jenkinsfile using the snippet below as a guide.',
        ],
        'code': [
            tested('workflow.yml', 'ci_runner/workflow.yml', lang='yaml'),
            tested('ci.py: triggers, ordering, matrix, steps, environments', 'ci_runner/ci.py'),
            tested('ci_lab.py', 'ci_runner/ci_lab.py', 'ci_runner/ci_lab'),
            tested('test_ci.py', 'ci_runner/test_ci.py'),
        ],
        'verify': ul('Docs-only PR: workflow not run.', 'Buggy PR: unit and edge_cases fail; build skipped.', 'dev and production both receive 66beee09d879; production only after approval.'),
        'extend': ul('Add a nightly schedule trigger that runs a larger regression job.', 'Store each deployment (environment, hash, approver) in an audit file.'),
    },
    'scenarios': [
        {'id': 'sc-gha', 'title': 'GitHub Actions for the shipments pipeline', 'industry': 'Logistics', 'kind': 'CI/CD', 'context': 'Repository on GitHub.', 'architecture': 'Actions with environments.', 'volume': '30 PRs a week.',
         'problem': 'Manual deploys.', 'symptoms': ul('Untested changes in production.'), 'impact': 'Billing errors.',
         'investigation': ol('Deployment history.'), 'root_cause': 'No CI gate.', 'mitigation': 'Freeze manual deploys.',
         'solution': 'Workflow with tests on PR, dev on main, production on tag with reviewers.',
         'steps': ol('Workflow file.', 'Branch protection requiring checks.', 'Production environment reviewers.'),
         'code': snippet('GitHub Actions (untested)', '''on:
  pull_request: {paths: ['src/**', 'tests/**']}
  push: {branches: [main], tags: ['v*']}
jobs:
  test:
    runs-on: ubuntu-latest
    strategy: {matrix: {sample: [typical, edge_cases]}}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: '3.12'}
      - run: python -m unittest -q tests.test_transform
      - run: python tests/data_check.py ${{ matrix.sample }}
  deploy-prod:
    needs: test
    if: startsWith(github.ref, 'refs/tags/v')
    environment: production
    permissions: {id-token: write, contents: read}
    runs-on: ubuntu-latest
    steps:
      - run: echo "deploy the tested artefact"''', 'yaml', 'untested'),
         'alternatives': ul('GitLab CI.'), 'tradeoffs': 'Runner minutes.', 'validation': 'Required checks.', 'monitoring': 'Lead time and failure rate.',
         'interview': '"The safe path should also be the easy path."'},
        {'id': 'sc-jenkins', 'title': 'Jenkins in a regulated data centre', 'industry': 'Logistics', 'kind': 'CI/CD', 'context': 'On-premises Jenkins.', 'architecture': 'Declarative pipeline.', 'volume': 'Nightly and on merge.',
         'problem': 'Freestyle jobs nobody understood.', 'symptoms': ul('Click-configured jobs.'), 'impact': 'Unreviewed pipeline changes.',
         'investigation': ol('Job configs.'), 'root_cause': 'Pipeline not as code.', 'mitigation': 'Export configs.',
         'solution': 'Jenkinsfile in the repository with parallel tests and an input approval.',
         'steps': ol('Jenkinsfile.', 'Multibranch pipeline.', 'Input step for prod.'),
         'code': snippet('Jenkinsfile (untested)', '''pipeline {
  agent any
  stages {
    stage('Lint') { steps { sh 'python -m py_compile src/transform.py' } }
    stage('Test') {
      parallel {
        stage('Unit') { steps { sh 'python -m unittest -q tests.test_transform' } }
        stage('Data') { steps { sh 'python tests/data_check.py edge_cases' } }
      }
    }
    stage('Deploy prod') {
      when { tag 'v*' }
      steps { input message: 'Deploy to production?', submitter: 'release-approvers'
              sh './deploy.sh production' }
    }
  }
}''', 'text', 'untested'),
         'alternatives': ul('Migrate to hosted CI.'), 'tradeoffs': 'Jenkins upkeep.', 'validation': 'Pipeline review.', 'monitoring': 'Build health.',
         'interview': '"Pipeline as code, reviewed like code."'},
        {'id': 'sc-aws', 'title': 'CodePipeline with a manual approval', 'industry': 'Logistics', 'kind': 'CI/CD', 'context': 'AWS-native team.', 'architecture': 'CodeBuild and CodePipeline.', 'volume': 'Daily releases.',
         'problem': 'Production deploys without approval.', 'symptoms': ul('Auto-deploy on merge.'), 'impact': 'Untested schema change in prod.',
         'investigation': ol('Pipeline stages.'), 'root_cause': 'No approval stage.', 'mitigation': 'Manual rollback.',
         'solution': 'Build, test, deploy dev, manual approval, deploy prod with the same artefact.',
         'steps': ol('buildspec.yml.', 'Approval action.', 'Artefact store.'),
         'code': snippet('buildspec.yml (untested)', '''version: 0.2
phases:
  install: {commands: ['pip install -r requirements.txt']}
  build:
    commands:
      - python -m unittest -q tests.test_transform
      - python tests/data_check.py edge_cases
artifacts:
  files: ['src/**/*']''', 'yaml', 'untested'),
         'alternatives': ul('GitHub Actions with OIDC to AWS.'), 'tradeoffs': 'AWS lock-in.', 'validation': 'Approval recorded.', 'monitoring': 'Pipeline executions.',
         'interview': '"Approval is part of the deployment record."'},
    ],
    'questions': [
        Q(1, 'E', 'ci', 'Conceptual', 'What is continuous integration?', 'Every change tested.', 'Every change is built and tested automatically before it merges.', 'Foundations.', 'Nightly builds only.', 'Testing after merge.', 'Before merge.'),
        Q(2, 'E', 'cd', 'Multiple choice', 'What is continuous delivery?', 'Deployable.', 'Every merged change can be deployed by an automated, repeatable process.', 'Foundations.', 'Deploy every commit to prod.', 'Manual copies.', 'Automated deploys.', '#concepts',
          options=['Every merged change can be deployed by an automated process', 'Developers copy files to servers', 'Only weekly releases', 'No testing'], answer=0),
        Q(3, 'E', 'paths', 'Conceptual', 'Why use path filters?', 'Speed.', 'To skip runs when only irrelevant files (such as docs) change.', 'Design.', 'Run everything.', 'Slow pipelines.', 'Skip irrelevant.'),
        Q(4, 'E', 'gate', 'Conceptual', 'What is an environment approval gate?', 'Pause.', 'A deployment waits until a named reviewer approves it.', 'Control.', 'Auto deploy.', 'Self-approval.', 'Reviewer.'),
        Q(5, 'I', 'edge', 'Scenario', 'The typical data sample passed with the bug. Why have an edge-case sample?', 'Coverage.', 'Bugs hide at boundaries (zero, tiny, exact minimum); typical data rarely hits them.', 'Testing.', 'More typical data.', 'Happy-path only.', 'Boundaries.', '#lab'),
        Q(6, 'I', 'same', 'Scenario', 'Why must production receive the same artefact as dev?', 'Trust.', 'So what was tested is what runs; prove it by hash, either by passing the artefact or by reproducible builds.', 'Delivery.', 'Rebuild freely.', 'Untracked rebuilds.', 'Same hash.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Order CI jobs by their needs.', 'Topological sort.', "def order(jobs):\n    done, out = set(), []\n    while len(out) < len(jobs):\n        ready = [j for j in jobs if j not in done and all(n in done for n in jobs[j].get('needs', []))]\n        if not ready:\n            raise ValueError('cycle in needs')\n        for j in ready:\n            out.append(j); done.add(j)\n    return out", 'CI.', 'Recursion.', 'Ignoring cycles.', 'Levels.', '#lab',
          output="['lint', 'unit', 'data', 'build', 'deploy-dev', 'deploy-prod']"),
        Q(8, 'I', 'onkey', 'Scenario', 'yaml.safe_load turns the key on: into True. Why, and what do you do?', 'YAML 1.1.', 'PyYAML follows YAML 1.1, where on/off are booleans; read the key as True or quote "on".', 'Gotcha.', 'Ignore.', 'Silent misparse.', 'Handle True key.', '#lab'),
        Q(9, 'A', 'oidc', 'Scenario', 'How should CI authenticate to AWS?', 'Short-lived.', 'OIDC federation to an IAM role scoped per environment; no long-lived access keys in secrets.', 'Security.', 'Access keys.', 'Shared admin keys.', 'Federation.', '#concepts'),
        Q(10, 'A', 'speed', 'Scenario', 'PR checks take 40 minutes. What do you change?', 'Speed budget.', 'Path filters, parallel jobs, small samples on PRs, caching dependencies, move big regression to main or nightly.', 'Design.', 'Fewer tests.', 'Developers skipping CI.', 'Tiered tests.', '#concepts'),
        Q(11, 'A', 'reuse', 'Scenario', '40 repositories each have their own CI. How do you standardise?', 'Reuse.', 'Reusable workflows or shared libraries with versioned steps; repositories call them with parameters.', 'Platform.', 'Copy-paste.', 'Drift between repos.', 'Shared templates.', '#concepts'),
        Q(12, 'A', 'map', 'Scenario', 'Map the lab\'s concepts to Jenkins.', 'Mapping.', 'Jobs to stages, needs to stage order, matrix to parallel or matrix directive, if to when, environment approval to input step.', 'Tooling.', 'No mapping.', 'Freestyle jobs.', 'Stages and input.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design CI/CD for Kestrel Freight\'s data platform repositories.', 'Components.', 'Pipeline as code; PR checks (lint, unit, data tests with edge samples, secret scan) under 10 minutes; protected main requiring checks; build once with hash; deploy dev on main, test on release candidate, prod on tag with approval; OIDC credentials per environment; reusable workflows; deployment audit; metrics (lead time, change failure rate).', 'Synthesis.', 'Manual deploys.', 'Long-lived keys.', 'Test, build once, approve.', '#concepts'),
        Q(14, 'X', 'dataci', 'Open-ended', 'What is different about CI for data compared with application code?', 'Data.', 'Tests need representative data (samples, fixtures, synthetic data); schema and contract checks; backfill and migration steps; environment data isolation; cost of running on real engines.', 'Design.', 'Nothing.', 'Code-only tests.', 'Data fixtures.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'GitHub Actions, Jenkins or CodePipeline for a new data team?', 'Choice.', 'Prefer the CI where the code lives (Actions for GitHub) with OIDC to the cloud; Jenkins where self-hosting is required; CodePipeline for AWS-native teams. Keep the design portable.', 'Tooling.', 'Whatever is trendy.', 'Tool-first design.', 'Fit and portability.', '#concepts'),
    ],
    'mistakes': [
        M('Deploying from laptops', 'Fast.', 'Untested, untraceable changes.', 'CI/CD only.', 'Never for shared environments.'),
        M('Rebuilding per environment', 'Simple.', 'Untested bytes in prod.', 'Build once or reproducible build.', 'Proven reproducible builds.'),
        M('Happy-path data only', 'Easy fixtures.', 'Edge bugs pass.', 'Edge-case samples.', 'None.'),
        M('Long-lived CI keys', 'Convenient.', 'Leak risk.', 'OIDC.', 'Tools without federation.')],
    'decision': {'intro': 'What runs when?', 'rows': [
        ('Pull request', 'Lint, unit, data tests', 'Block bad merges.'),
        ('Merge to main', 'Build, deploy dev', 'Integrate.'),
        ('Release tag', 'Deploy prod after approval', 'Controlled release.'),
        ('Nightly', 'Large regression tests', 'Depth without slowing PRs.')]},
    'assessment': {
        'quiz': [
            Z('Docs', 'Docs-only PR?', ['Not run', 'Full run', 'Deploys to dev', 'Fails'], 'Path filter.'),
            Z('Bug', 'Which checks failed for the bug?', ['unit and edge_cases', 'lint', 'typical only', 'none'], 'Boundaries.'),
            Z('Main', 'What happens on main?', ['Deploy to dev', 'Deploy to prod', 'Nothing', 'Approval'], 'Branch rule.'),
            Z('Tag', 'Tag before approval?', ['prod waiting', 'prod deployed', 'skipped', 'failed'], 'Gate.'),
            Z('Hash', 'Artefact in production?', ['66beee09d879', 'a new hash', 'none', 'dev only'], 'Same.'),
            Z('On', 'PyYAML reads on: as?', ['True', '"on"', 'None', 'error'], 'YAML 1.1.')],
        'assignment': '<p>Design CI/CD for a data repository you know: triggers and path filters, jobs and dependencies, unit and data tests (with edge samples), artefact strategy, environments and approvals, credentials, and metrics.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: triggers and jobs 2, tests 3, artefact and promotion 3, security and metrics 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Test before merge.', 'Path filters and needs.', 'Data tests with edge samples.', 'Build once; same hash everywhere.', 'Approval for prod.', 'OIDC, not keys.'],
        'terms': [('CI', 'Automatic build and test before merge.'), ('CD', 'Automated, repeatable deployment.'), ('Artefact', 'Packaged build output.'), ('Matrix', 'Same job over several parameters.'), ('Reproducible build', 'Rebuild gives identical bytes.')],
        'configs': [('paths', 'workflow.yml', 'Triggers by changed files'), ('needs', 'workflow.yml', 'Job order'), ('environment', 'workflow.yml', 'Deployment target and gate')],
        'practices': ['Required checks on main.', 'Reusable workflows.', 'Deployment audit.', 'PR checks under 10 minutes.'],
        'talking': ['The safe path should be the easy path.', 'What you tested is what you deploy.', 'Approval is part of the record.']},
    'references': [
        {'title': 'GitHub Actions: workflow syntax', 'url': 'https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax', 'version': 'current', 'note': 'on, jobs, needs, matrix.'},
        {'title': 'GitHub: managing environments for deployment', 'url': 'https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments', 'version': 'current', 'note': 'Required reviewers.'},
        {'title': 'Jenkins: pipeline syntax', 'url': 'https://www.jenkins.io/doc/book/pipeline/syntax/', 'version': 'current', 'note': 'Declarative pipelines.'},
        {'title': 'AWS CodePipeline user guide', 'url': 'https://docs.aws.amazon.com/codepipeline/latest/userguide/welcome.html', 'version': 'current', 'note': 'Stages and approvals.'},
        {'title': 'Databricks: CI/CD', 'url': 'https://docs.databricks.com/aws/en/dev-tools/ci-cd/', 'version': 'current', 'note': 'Bundles and CI.'}],
}
