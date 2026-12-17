"""Chapter: Secrets, releases and rollback (Module 15).

Original explanations, examples and diagrams. Tested code: tools/course_code/release_rollback (Python standard
library with SQLite). All data and credentials are generated and fake. Kestrel Freight is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'secrets-release-rollback',
    'title': 'Secrets, Releases and Rollback: Shipping Data Changes Safely',
    'description': 'Keep secrets out of code, rotate them without downtime, version releases, and use blue-green '
                   'tables and expand/contract migrations so rollback is easy.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 with SQLite (standard library). Databricks, Delta and AWS commands shown as untested snippets.',
    'lab_minutes': 45,
    'prerequisites': ['CI/CD for data pipelines (this module).', 'Environment isolation (this module).'],
    'objectives': [
        'Find secrets in code and replace them with references resolved at run time.',
        'Rotate a credential without breaking running jobs.',
        'Derive version numbers and changelogs from commit messages.',
        'Release a table with blue-green switching, quality gates and automatic rollback.',
        'Change a schema with expand/contract, so that old and new code both keep working.',
    ],
    'why': '<p>At Kestrel Freight a warehouse password sat in a dev config file, an access key was pasted into a notebook, and a release that doubled every weight overwrote the shipments table in place. Fixing it meant a restore from backup and a two-hour outage. The problem was not the bug itself. Rolling back was slow and risky, and the secrets were wherever people had last pasted them.</p>'
           '<p>The lab scans a sample repository and finds a password, a private key and an access key, but not the proper secret references. Config holds <code>{{secrets/...}}</code> references, and logs show <code>[REDACTED]</code>. A password rotation done in the safe order keeps the job working at every step; the unsafe order breaks it twice. Commits produce version 1.5.0 and its changelog. Blue-green releases build each version beside the live one. 1.5.1 with doubled weights is blocked before the switch, and 1.5.2 with 20 duplicate ids is rolled back after the switch by moving a pointer. Finally, a one-step column rename breaks old code, while expand/contract keeps both versions running until the last step.</p>',
    'roles': ['Data Platform Engineer', 'Data Engineer', 'Release Manager', 'Security Engineer'],
    'outcomes': ['A secrets policy with scanning.', 'A rotation runbook.', 'A release and rollback design for tables.'],
    'concepts': {
        'simple': ul(
            '<strong>Secret</strong>: a password, key or token. It belongs in a secret store, never in code or config files.',
            '<strong>Rotation</strong>: replacing a secret on a schedule or after a leak.',
            '<strong>Release</strong>: a numbered, recorded set of changes deployed together.',
            '<strong>Rollback</strong>: going back to the last good version quickly, without restoring from backup.'),
        'intermediate': '''
<p><strong>Secrets.</strong> Code and config hold references such as <code>{{secrets/kestrel-prod/warehouse}}</code> or <code>dbutils.secrets.get(scope, key)</code>. The platform resolves them at run time for the job\'s identity, keeps every access in an audit log, and redacts values in logs. Scanners (pre-commit hooks, CI and push protection) catch secrets before they reach the remote. A leaked secret must be rotated, not just deleted from the file: it is still in git history.</p>
<p><strong>Rotation without downtime.</strong> Add the new credential to the target system, store it as a new secret version, wait until every job reads the new one, then revoke and disable the old. The lab shows that revoking first breaks the job for two steps. AWS Secrets Manager offers "single user" and "alternating users" rotation strategies. Alternating users avoids the gap entirely.</p>
<p><strong>Versioning.</strong> Semantic versions (major.minor.patch) tell consumers what changed. With conventional commits, <code>fix:</code> bumps the patch, <code>feat:</code> the minor, and <code>feat!:</code> or "BREAKING CHANGE" the major. A changelog is generated from the same commits.</p>''',
        'advanced': '''
<p><strong>Blue-green tables.</strong> Build the new version (green) beside the live one (blue). Run gates that compare row counts, totals and keys. Then switch consumers by moving a view or pointer. Rollback is moving the pointer back, so it is instant, and the old table is still there. Keep the last few versions, and clean up older ones on a schedule.</p>
<p><strong>Gates before and checks after.</strong> Pre-switch gates catch large changes (1.5.1 doubled the total weight). Some problems only show in the live context, so post-switch smoke checks run and trigger automatic rollback (1.5.2 duplicate ids).</p>
<p><strong>Delta time travel.</strong> On Delta Lake, every write is a table version. <code>RESTORE TABLE ... TO VERSION AS OF n</code> rolls back data in place, limited by the retention settings. This is a good safety net, but it is not a replacement for gates: consumers may already have read the bad data.</p>''',
        'architect': '''
<p><strong>Expand/contract migrations.</strong> Never rename or drop in one step. Add the new column (expand), backfill it, move readers and writers over, and only then drop the old one (contract). Until the final step, both versions of the code work, so rollback is always possible. The contract step happens in a later release, once nothing reads the old column.</p>
<p><strong>Roll back or roll forward?</strong> Roll back when the last good version is known and data written since can be replayed. Roll forward with a fix when a migration has already contracted, or rollback would lose newer data. Decide ahead of time, per change, and write it in the release notes.</p>
<p><strong>Release records.</strong> Each release records version, artefact hash, approver, gates passed and rollback target. This is the audit trail regulators and incident reviews need.</p>''',
    },
    'diagrams': [
        {'id': 'bg', 'title': 'Blue-green release of a table',
         'caption': 'Green is built beside blue; gates decide the switch; rollback moves the pointer back.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="bg-t bg-d" class="dg">
<title id="bg-t">Blue-green table release</title>
<desc id="bg-d">Consumers read view fct_shipments which points to the live table version 1.5.0. Version 1.5.2 is built beside it, passes the gate, is switched in, fails the smoke check, and the view is pointed back to 1.5.0.</desc>
<rect class="dg-acc" x="240" y="20" width="160" height="40"/><text class="dg-txt" x="252" y="45">view fct_shipments</text>
<rect class="dg-box" x="60" y="110" width="200" height="40"/><text class="dg-txt" x="72" y="135">blue: 1.5.0 (live)</text>
<rect class="dg-box" x="380" y="110" width="200" height="40"/><text class="dg-txt" x="392" y="135">green: 1.5.2 (new)</text>
<g class="dg-line"><line x1="290" y1="60" x2="180" y2="110"/><line x1="350" y1="60" x2="460" y2="110"/></g>
<text class="dg-mut" x="420" y="90">gate, switch, smoke check</text><text class="dg-mut" x="70" y="90">rollback: point back</text></svg>'''},
        {'id': 'rotate', 'title': 'Rotation order',
         'caption': 'Add new before revoking old, and the job never fails.',
         'svg': '''<svg viewBox="0 0 640 110" role="img" aria-labelledby="ro-t ro-d" class="dg">
<title id="ro-t">Safe rotation order</title>
<desc id="ro-d">Four steps: add new credential to the warehouse, store new secret version, revoke old credential, disable old secret version.</desc>
<rect class="dg-box" x="10" y="35" width="145" height="40"/><text class="dg-txt" x="18" y="60">1 add new cred</text>
<rect class="dg-box" x="170" y="35" width="145" height="40"/><text class="dg-txt" x="178" y="60">2 store version</text>
<rect class="dg-box" x="330" y="35" width="145" height="40"/><text class="dg-txt" x="338" y="60">3 revoke old</text>
<rect class="dg-acc" x="490" y="35" width="140" height="40"/><text class="dg-txt" x="498" y="60">4 disable old</text>
<g class="dg-line"><line x1="155" y1="55" x2="170" y2="55"/><line x1="315" y1="55" x2="330" y2="55"/><line x1="475" y1="55" x2="490" y2="55"/></g>
<text class="dg-mut" x="10" y="100">revoking first breaks every job until the new secret is stored</text></svg>'''},
    ],
    'lab': {
        'goal': 'Scan for secrets, rotate one safely, version a release, and release tables with gates and rollback.',
        'setup': '<p>Python 3.10 or later; standard library only. All credentials are fake and assembled at run time.</p>',
        'steps': [
            '<strong>Run</strong> <code>python release_lab.py</code>. Which release never reached consumers, and which did briefly?',
            '<strong>Add</strong> a scan rule for connection strings with an embedded password (for example <code>user:pass@host</code>).',
            '<strong>Explain</strong> why the unsafe rotation order fails for exactly two steps.',
            '<strong>Change</strong> the gate to allow a 10% weight change. Which release now gets through?',
            '<strong>Add</strong> a rollback that keeps only the last three table versions and drops older ones.',
        ],
        'code': [
            tested('release.py: secrets, rotation, versions, blue-green, migrations', 'release_rollback/release.py'),
            tested('release_lab.py', 'release_rollback/release_lab.py', 'release_rollback/release_lab'),
            tested('test_release.py', 'release_rollback/test_release.py'),
        ],
        'verify': ul('3 secrets found; references not flagged.', 'Safe rotation: all True; unsafe: two False.', '1.5.1 blocked, 1.5.2 rolled back; consumers on 1.5.0.'),
        'extend': ul('Add a release record table with approver and artefact hash.', 'Model roll forward for a contracted migration.'),
    },
    'scenarios': [
        {'id': 'sc-leak', 'title': 'Key in a notebook', 'industry': 'Logistics', 'kind': 'Secret leak', 'context': 'Analyst testing S3 access.', 'architecture': 'Git-backed notebooks.', 'volume': '1 key.',
         'problem': 'Access key committed.', 'symptoms': ul('Scanner alert.'), 'impact': 'Possible account access.',
         'investigation': ol('Find commit.', 'Check key usage in CloudTrail.'), 'root_cause': 'No secret scope; no pre-commit scan.', 'mitigation': 'Deactivate and rotate the key.',
         'solution': 'Instance profiles or secret scopes; push protection and pre-commit scanning.',
         'steps': ol('Rotate.', 'Remove from history if required.', 'Add scanning.'),
         'code': snippet('Databricks secret scope (untested)', '''databricks secrets create-scope kestrel-prod
databricks secrets put-secret kestrel-prod partner-api
# in code:
token = dbutils.secrets.get(scope="kestrel-prod", key="partner-api")''', 'bash', 'untested'),
         'alternatives': ul('IAM roles with no long-lived keys.'), 'tradeoffs': 'Setup effort.', 'validation': 'Scan clean.', 'monitoring': 'Scanner alerts.',
         'interview': '"Deleting the line is not enough: rotate, because it is in history."'},
        {'id': 'sc-bad-release', 'title': 'Weights doubled in prod', 'industry': 'Logistics', 'kind': 'Release', 'context': 'Unit conversion change.', 'architecture': 'Overwrite in place.', 'volume': '2,000 rows a batch.',
         'problem': 'Billing doubled.', 'symptoms': ul('Totals jump.'), 'impact': 'Two-hour outage to restore.',
         'investigation': ol('Compare versions.'), 'root_cause': 'No gate; overwrite in place.', 'mitigation': 'Restore.',
         'solution': 'Blue-green tables with gates and smoke checks; Delta RESTORE as a safety net.',
         'steps': ol('Build beside.', 'Gate.', 'Switch.', 'Smoke check.'),
         'code': snippet('Delta rollback (untested)', '''DESCRIBE HISTORY kestrel_prod.gold.fct_shipments;
RESTORE TABLE kestrel_prod.gold.fct_shipments TO VERSION AS OF 41;''', 'sql', 'untested'),
         'alternatives': ul('Write-audit-publish with branches.'), 'tradeoffs': 'Storage for old versions.', 'validation': 'Gate blocks doubled data.', 'monitoring': 'Release outcomes.',
         'interview': '"Rollback should be a pointer move, not a restore."'},
        {'id': 'sc-rename', 'title': 'Rename broke the dashboard', 'industry': 'Logistics', 'kind': 'Migration', 'context': 'postcode to postal_code.', 'architecture': 'Shared table.', 'volume': '12 consumers.',
         'problem': 'Old readers failed.', 'symptoms': ul('Column not found.'), 'impact': 'Dashboards down.',
         'investigation': ol('Migration diff.'), 'root_cause': 'One-step rename.', 'mitigation': 'Add back old column.',
         'solution': 'Expand/contract over two releases.',
         'steps': ol('Add.', 'Backfill.', 'Move readers.', 'Drop later.'),
         'code': snippet('Expand/contract', '''ALTER TABLE customers ADD COLUMN postal_code TEXT;        -- release 1.6 (expand)
UPDATE customers SET postal_code = postcode;               -- backfill
-- release 2.0 readers use postal_code; then, in 2.1:
ALTER TABLE customers DROP COLUMN postcode;                -- contract''', 'sql', 'illustrative'),
         'alternatives': ul('Views that alias old names.'), 'tradeoffs': 'Longer migration.', 'validation': 'Old and new code run.', 'monitoring': 'Reads of old column.',
         'interview': '"Expand, migrate, contract: rollback is possible until the last step."'},
    ],
    'questions': [
        Q(1, 'E', 'where', 'Conceptual', 'Where should a database password live?', 'Store.', 'In a secret store; code and config hold only a reference resolved at run time.', 'Foundations.', 'Config file.', 'Committing it.', 'Secret store.'),
        Q(2, 'E', 'leaked', 'Conceptual', 'A key was committed and then deleted in the next commit. Is it safe?', 'History.', 'No; it is still in git history and possibly in clones. Rotate it.', 'Secrets.', 'Yes.', 'Deleting only.', 'Rotate.'),
        Q(3, 'E', 'semver', 'Multiple choice', 'Current 1.4.1; commits include a feat and a fix. Next version?', 'Highest bump.', '1.5.0.', 'Versioning.', '1.4.2.', 'Bumping patch.', 'Minor wins.', '#lab',
          options=['1.5.0', '1.4.2', '2.0.0', '1.4.1'], answer=0),
        Q(4, 'E', 'rollback', 'Conceptual', 'What makes rollback fast?', 'Pointer.', 'Keeping the old version intact and switching consumers by a pointer or view.', 'Releases.', 'Backups.', 'Overwrite in place.', 'Pointer move.'),
        Q(5, 'I', 'rotation', 'Scenario', 'Why does revoking the old password first break jobs?', 'Order.', 'Jobs still fetch the old secret until the new one is stored and the target accepts it.', 'Rotation.', 'Bad password.', 'Revoke first.', 'Add then revoke.', '#lab'),
        Q(6, 'I', 'gate', 'Scenario', 'Which release does a pre-switch gate catch, and which needs a post-switch check?', 'Context.', 'Gates catch big count or total changes (1.5.1); post-switch checks catch problems visible only live, such as duplicate keys across the published view (1.5.2).', 'Gates.', 'One check.', 'Only gates.', 'Both.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write next_version for conventional commits.', 'Max bump.', "def next_version(cur, commits):\n    ma, mi, pa = map(int, cur.split('.'))\n    heads = [c.split(':')[0] for c in commits]\n    if any(h.endswith('!') for h in heads): return f'{ma + 1}.0.0'\n    if any(h.startswith('feat') for h in heads): return f'{ma}.{mi + 1}.0'\n    if any(h.startswith('fix') for h in heads): return f'{ma}.{mi}.{pa + 1}'\n    return cur", 'Versioning.', 'Manual bumps.', 'Ignoring breaking.', 'Max bump.', '#lab',
          output="next_version('1.4.1', ['fix: a', 'feat: b']) -> '1.5.0'; with 'feat!: c' -> '2.0.0'"),
        Q(8, 'I', 'sql', 'SQL', 'Write the smoke check that counts duplicate shipment ids in the published view.', 'Distinct.', 'SELECT COUNT(*) - COUNT(DISTINCT shipment_id) FROM fct_shipments;', 'Checks.', 'GROUP BY.', 'Checking only the new table.', 'Count minus distinct.', '#lab',
          output='20   -- release 1.5.2, so it is rolled back'),
        Q(9, 'A', 'expand', 'Scenario', 'Plan a rename of postcode to postal_code with 12 consumers.', 'Steps.', 'Add postal_code, backfill, dual-write, move consumers, monitor reads of postcode, drop it in a later release.', 'Migrations.', 'One ALTER.', 'One-step rename.', 'Expand/contract.', '#lab'),
        Q(10, 'A', 'forward', 'Scenario', 'When roll forward instead of back?', 'Data.', 'When the migration has contracted, or rollback would lose data written since; ship a fix quickly instead.', 'Releases.', 'Always rollback.', 'No plan.', 'Decide per change.', '#concepts'),
        Q(11, 'A', 'delta', 'Scenario', 'Is Delta RESTORE enough as a rollback plan?', 'Limits.', 'It is a safety net, limited by retention, and consumers may already have read bad data; gates and blue-green prevent exposure.', 'Delta.', 'Yes.', 'Relying only on restore.', 'Gates first.', '#concepts'),
        Q(12, 'A', 'identity', 'Scenario', 'How do you avoid long-lived keys altogether?', 'Roles.', 'Use workload identities: instance profiles, IAM roles, service principals with OAuth or federation; short-lived tokens.', 'Secrets.', 'Longer keys.', 'Static keys.', 'Short-lived credentials.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Kestrel\'s release and secrets process.', 'Components.', 'Secret scopes per env and identity; scanning at commit, CI and push; scheduled rotation in safe order; semver from commits and generated changelog; immutable artefacts; blue-green tables with gates and smoke checks; expand/contract migrations; release records; Delta history as backup.', 'Synthesis.', 'Manual releases.', 'Secrets in config.', 'Automated and reversible.', '#concepts'),
        Q(14, 'X', 'freq', 'Open-ended', 'How often should you rotate secrets?', 'Risk.', 'Automatically on a schedule matched to risk (for example 30–90 days), immediately on suspected leak or staff change; prefer short-lived credentials so rotation is constant.', 'Policy.', 'Never.', 'Manual yearly.', 'Automate.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools?', 'Stack.', 'Databricks secret scopes or AWS Secrets Manager with rotation; GitHub push protection and gitleaks; semantic-release or similar; Delta history and RESTORE; bundles for versioned deploys.', 'Tooling.', 'Spreadsheets.', 'Manual rotation.', 'Managed services.', '#concepts'),
    ],
    'mistakes': [
        M('Secrets in config files', 'Convenient.', 'Leaks via git.', 'References to a store.', 'None.'),
        M('Deleting instead of rotating', 'Quick.', 'Still in history.', 'Rotate.', 'None.'),
        M('Overwriting tables in place', 'Simple.', 'Slow, risky rollback.', 'Blue-green.', 'Tiny tables.'),
        M('One-step renames', 'Fewer releases.', 'Breaks old readers.', 'Expand/contract.', 'No consumers.')],
    'decision': {'intro': 'Which technique for which risk?', 'rows': [
        ('Secret in code', 'Scanning plus store references', 'Prevent.'),
        ('Stale credentials', 'Scheduled rotation, safe order', 'Limit exposure.'),
        ('Bad data release', 'Blue-green with gates', 'Instant rollback.'),
        ('Breaking schema change', 'Expand/contract', 'Keep rollback possible.')]},
    'assessment': {
        'quiz': [
            Z('Scan', 'Secrets found?', ['3', '4', '5', '2'], 'Password, key, access key.'),
            Z('Rot', 'Failing steps in the unsafe order?', ['2', '0', '1', '4'], 'Until stored.'),
            Z('Ver', 'Next version from the commits?', ['1.5.0', '1.4.2', '2.0.0', '1.4.1'], 'feat.'),
            Z('Blk', 'Which release was blocked before switch?', ['1.5.1', '1.5.0', '1.5.2', '1.4.1'], 'Doubled weights.'),
            Z('RB', 'Which was rolled back after switch?', ['1.5.2', '1.5.1', '1.5.0', 'none'], 'Duplicates.'),
            Z('Mig', 'One-step rename: old code works?', ['No', 'Yes', 'Sometimes', 'Only reads'], 'Column gone.')],
        'assignment': '<p>Write a release and secrets runbook for one pipeline: secret storage and scanning, rotation steps, versioning, release gates, rollback and a schema change plan.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: secrets and rotation 3, versioning 1, release and rollback 4, migration 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['References, not secrets, in code.', 'Rotate after any leak.', 'Add new, then revoke old.', 'Semver from commits.', 'Blue-green: rollback is a pointer move.', 'Expand/contract for schema.'],
        'terms': [('Secret scope', 'Group of secrets with access control.'), ('Rotation', 'Replacing a credential.'), ('Semantic version', 'major.minor.patch.'), ('Blue-green', 'Build beside, then switch.'), ('Expand/contract', 'Additive change, migrate, then remove.')],
        'configs': [('RULES', 'release.py', 'Scan patterns'), ('SAFE_ORDER', 'release.py', 'Rotation steps'), ('gate()', 'release.py', 'Count and weight limits'), ('EXPAND_CONTRACT', 'release.py', 'Migration steps')],
        'practices': ['Push protection on.', 'Short-lived credentials.', 'Keep last N table versions.', 'Release record per deploy.'],
        'talking': ['A deleted secret is still leaked.', 'Rollback should be instant.', 'Never rename in one step.']},
    'references': [
        {'title': 'Databricks: secret management', 'url': 'https://docs.databricks.com/aws/en/security/secrets/', 'version': 'current', 'note': 'Secret scopes.'},
        {'title': 'AWS Secrets Manager: rotate secrets', 'url': 'https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotating-secrets.html', 'version': 'current', 'note': 'Managed rotation.'},
        {'title': 'AWS Secrets Manager: rotation strategies', 'url': 'https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotation-strategy.html', 'version': 'current', 'note': 'Single and alternating users.'},
        {'title': 'GitHub: push protection', 'url': 'https://docs.github.com/en/code-security/secret-scanning/introduction/about-push-protection', 'version': 'current', 'note': 'Blocking secrets on push.'},
        {'title': 'gitleaks', 'url': 'https://github.com/gitleaks/gitleaks', 'version': 'current', 'note': 'Open-source secret scanner.'},
        {'title': 'Semantic Versioning 2.0.0', 'url': 'https://semver.org/', 'version': '2.0.0', 'note': 'Version rules.'},
        {'title': 'Conventional Commits 1.0.0', 'url': 'https://www.conventionalcommits.org/en/v1.0.0/', 'version': '1.0.0', 'note': 'Commit message format.'},
        {'title': 'Databricks: Delta table history', 'url': 'https://docs.databricks.com/aws/en/delta/history', 'version': 'current', 'note': 'Time travel and RESTORE.'}],
}
