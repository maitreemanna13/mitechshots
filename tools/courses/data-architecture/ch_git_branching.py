"""Chapter: Git and branching strategies for data teams (Module 15).

Original explanations, examples and diagrams. Tested code: tools/course_code/git_branch (Python driving real git).
All data is generated. Kestrel Freight is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'git-branching',
    'title': 'Git and Branching Strategies for Data Teams: Short Branches, Clean Merges, Safe Undo',
    'description': 'Compare trunk-based development with long-lived branches using real git: divergence, merge '
                   'conflicts on SQL models, hotfix cherry-picks and reverts.',
    'level': 'I', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'git 2.45 driven from Python 3.10 (subprocess) with fixed author, dates and config.',
    'lab_minutes': 35,
    'prerequisites': ['Comfort with a terminal. No earlier module is required.'],
    'objectives': [
        'Explain why data code (SQL models, pipeline config, infrastructure) belongs in Git.',
        'Compare trunk-based development with long-lived feature and develop branches.',
        'Measure divergence with ahead and behind counts, and resolve a real merge conflict.',
        'Carry a hotfix to a second branch with cherry-pick and record where it came from.',
        'Undo a bad change on a shared branch with revert, and tag a release.',
    ],
    'why': '<p>Kestrel Freight\'s data team used to edit SQL directly in the warehouse and copy notebooks between workspaces. Nobody could say what changed last Tuesday, or undo it. Moving to Git fixes that, but the branching strategy decides whether Git helps or hurts.</p>'
           '<p>The lab drives real git in a throwaway folder with a fixed author and fixed dates, so the history repeats exactly. Three trunk-based branches each live 5 hours and merge without conflict. A feature branch kept for two weeks ends up 10 commits ahead of main and 7 behind, and merging main into it causes a conflict on the very WHERE clause both sides changed. A hotfix reaches develop by cherry-pick, which records its origin. A bad commit on main is undone with revert, which adds one commit and rewrites no history.</p>',
    'roles': ['Data Engineer', 'Analytics Engineer', 'Data Platform Engineer'],
    'outcomes': ['A branching strategy for a data repository.', 'Confidence with conflicts, cherry-picks and reverts.'],
    'concepts': {
        'simple': ul(
            '<strong>Git</strong> records every change with who, when and why, and lets you go back.',
            '<strong>A branch</strong> is a line of work. <strong>Merging</strong> brings it back into another branch.',
            '<strong>Trunk-based development</strong>: everyone merges small changes into main at least daily.',
            '<strong>Revert</strong> undoes a commit with a new commit, which is safe on shared branches.'),
        'intermediate': '''
<p><strong>What goes in the repository.</strong> SQL models, transformation code, pipeline and job definitions, data contracts, tests, infrastructure code and CI configuration. Data, secrets and generated artefacts stay out: use <code>.gitignore</code> and a secret scanner (chapter 8).</p>
<p><strong>Trunk-based against long-lived branches.</strong> In the lab, each trunk-based branch lived 5 hours, and main always held the latest working model. The long-lived feature branch drifted 7 commits behind main in two weeks. Its first merge then conflicted with a fix made on main in the meantime. The longer a branch lives, the larger and riskier its merge becomes.</p>
<p><strong>Conflicts in SQL.</strong> Git merges line by line. Two people changing the same <code>WHERE</code> clause conflict, and a person has to decide the combined meaning. Here, keeping both conditions gives <code>status in (\'DELIVERED\', \'RETURNED\') and is_test = false</code>. Keep one clause per line in SQL so that unrelated edits don\'t collide.</p>''',
        'advanced': '''
<p><strong>Release and hotfix branches.</strong> If you need them, keep them short and few. A fix made on main and carried to a release branch with <code>git cherry-pick -x</code> records "cherry picked from commit ...", so an auditor can trace it. Fixing in two places by hand invites drift between them.</p>
<p><strong>Revert, don\'t rewrite.</strong> On shared branches, <code>git revert</code> adds a commit that undoes another (one extra commit in the lab), and everyone\'s copy stays valid. <code>reset</code> followed by a force push rewrites history that others have already pulled. Protect main against force pushes.</p>
<p><strong>Feature flags for data.</strong> Large changes can merge early behind a configuration flag: a new column computed but not exposed, or a new model built but not yet scheduled. That keeps branches short even when the work takes weeks.</p>''',
        'architect': '''
<p><strong>Protect main.</strong> Require pull requests, at least one review, passing CI (chapter 2) and an up-to-date branch before merge. Disallow force pushes and deletion. Use CODEOWNERS so that changes to critical models need their owner\'s review.</p>
<p><strong>Environments are not branches.</strong> A <code>dev</code>, <code>test</code> and <code>prod</code> branch per environment drifts quickly. Instead, deploy the same commit to each environment in turn with environment-specific configuration (chapters 5 and 6). Tags mark what was released.</p>
<p><strong>Monorepo or many repositories.</strong> One repository per data domain is a common middle ground: a single history per domain, CI scoped by path, and shared libraries versioned as packages.</p>''',
    },
    'diagrams': [
        {'id': 'branches', 'title': 'Short branches against a long one',
         'caption': 'From the lab: trunk-based branches live hours; the long-lived branch is 10 ahead and 7 behind after two weeks.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="gb-t gb-d" class="dg">
<title id="gb-t">Branch lifetimes</title>
<desc id="gb-d">Top: main with three short branches merged within five hours each. Bottom: a feature branch with ten commits over two weeks while main gains seven commits, ending in a merge conflict.</desc>
<line class="dg-line" x1="20" y1="50" x2="620" y2="50"/><text class="dg-txt" x="20" y="35">trunk-based: main</text>
<path class="dg-line" d="M100 50 Q120 75 150 50 M250 50 Q270 75 300 50 M400 50 Q420 75 450 50" fill="none"/>
<text class="dg-mut" x="100" y="92">3 branches, 5 h each, no conflicts</text>
<line class="dg-line" x1="20" y1="130" x2="620" y2="130"/><text class="dg-txt" x="20" y="118">long-lived: main (+7)</text>
<path class="dg-line" d="M60 130 Q80 170 120 170 L540 170 Q580 170 600 130" fill="none"/>
<rect class="dg-warn" x="560" y="120" width="60" height="20"/>
<text class="dg-mut" x="200" y="186">feature/route-cost: 10 commits over 2 weeks -> conflict</text></svg>'''},
        {'id': 'undo', 'title': 'Two safe ways to move fixes',
         'caption': 'cherry-pick -x copies a fix and records its origin; revert undoes a commit without rewriting history.',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="gu-t gu-d" class="dg">
<title id="gu-t">Cherry-pick and revert</title>
<desc id="gu-d">A hotfix commit on main is cherry-picked to develop with a note of its origin. A bad commit on main is followed by a revert commit that restores the model.</desc>
<rect class="dg-box" x="20" y="30" width="140" height="35"/><text class="dg-txt" x="30" y="52">hotfix on main</text>
<rect class="dg-box" x="220" y="30" width="190" height="35"/><text class="dg-txt" x="230" y="52">copy on develop (-x)</text>
<line class="dg-line" x1="160" y1="47" x2="220" y2="47"/>
<rect class="dg-warn" x="20" y="85" width="140" height="35"/><text class="dg-txt" x="30" y="107">bad commit</text>
<rect class="dg-acc" x="220" y="85" width="190" height="35"/><text class="dg-txt" x="230" y="107">Revert "bad commit"</text>
<line class="dg-line" x1="160" y1="102" x2="220" y2="102"/>
<text class="dg-mut" x="440" y="107">tag v1.4.1</text></svg>'''},
    ],
    'lab': {
        'goal': 'Run trunk-based and long-lived branching with real git, then resolve a conflict, cherry-pick a hotfix and revert a bad commit.',
        'setup': '<p>Python 3.10 or later and git 2.30 or later. The lab works in temporary folders and ignores your own git configuration.</p>',
        'steps': [
            '<strong>Run</strong> <code>python gitflow_lab.py</code>. Why does the long-lived branch conflict and the short ones do not?',
            '<strong>Rewrite</strong> the model so each column and condition sits on its own line, then change both branches again. Does the conflict go away?',
            '<strong>Replace</strong> <code>revert</code> with <code>reset --hard HEAD~1</code>. What would happen to a teammate who had already pulled?',
            '<strong>Rebase</strong> the feature branch on main instead of merging main into it. Compare the histories.',
            '<strong>Add</strong> a CODEOWNERS file that requires the shipments owner to review <code>models/fct_*.sql</code>.',
        ],
        'code': [
            tested('gitflow.py: repository helper and scenarios', 'git_branch/gitflow.py'),
            tested('gitflow_lab.py', 'git_branch/gitflow_lab.py', 'git_branch/gitflow_lab'),
            tested('test_gitflow.py', 'git_branch/test_gitflow.py'),
        ],
        'verify': ul('Trunk-based branches live 5 h; only main remains.', 'Feature branch 10 ahead, 7 behind; one conflict in fct_shipments.sql.', 'Cherry-pick records origin; revert adds 1 commit; describe gives v1.4.1.'),
        'extend': ul('Add a pre-commit hook that runs a SQL linter.', 'Measure branch age across a real repository with git for-each-ref.'),
    },
    'scenarios': [
        {'id': 'sc-drift', 'title': 'The two-week branch', 'industry': 'Logistics', 'kind': 'Merge pain', 'context': 'Route cost feature.', 'architecture': 'dbt-style SQL repository.', 'volume': '10 commits.',
         'problem': 'Large conflicting merge.', 'symptoms': ul('Conflicts on shared models.', 'Review takes days.'), 'impact': 'Late feature, risky release.',
         'investigation': ol('Ahead and behind counts.'), 'root_cause': 'Branch lived too long.', 'mitigation': 'Manual resolution.',
         'solution': 'Daily merges to main behind a flag.',
         'steps': ol('Split work.', 'Flag unfinished parts.', 'Merge daily.'), 'code': snippet('Divergence', '''git rev-list --left-right --count main...feature/route-cost''', 'bash', 'illustrative'),
         'alternatives': ul('Frequent rebases.'), 'tradeoffs': 'Flag management.', 'validation': 'Branch age report.', 'monitoring': 'Open branch age.',
         'interview': '"The longer a branch lives, the riskier its merge."'},
        {'id': 'sc-hotfix', 'title': 'The fix that reached only one branch', 'industry': 'Logistics', 'kind': 'Hotfix', 'context': 'Release branch and main.', 'architecture': 'Release branches.', 'volume': 'One fix.',
         'problem': 'Bug came back next release.', 'symptoms': ul('Fixed in production, lost in next release.'), 'impact': 'Repeat incident.',
         'investigation': ol('Compared branches.'), 'root_cause': 'Fix applied by hand to one branch.', 'mitigation': 'Re-applied.',
         'solution': 'Fix on main first, cherry-pick -x to release branches.',
         'steps': ol('Fix on main.', 'Cherry-pick.', 'Check with git log --grep.'), 'code': snippet('Cherry-pick', '''git switch release/1.4 && git cherry-pick -x <fix-commit>''', 'bash', 'illustrative'),
         'alternatives': ul('No release branches.'), 'tradeoffs': 'Extra step.', 'validation': 'Both branches contain fix.', 'monitoring': 'Unported fixes.',
         'interview': '"Fix once on main, carry it with a recorded cherry-pick."'},
        {'id': 'sc-force', 'title': 'The force push', 'industry': 'Logistics', 'kind': 'History rewrite', 'context': 'Undo a bad merge.', 'architecture': 'Shared main.', 'volume': 'Team of 8.',
         'problem': 'Teammates\' work lost.', 'symptoms': ul('Diverged clones.'), 'impact': 'Lost hours.',
         'investigation': ol('Reflog.'), 'root_cause': 'reset and force push on main.', 'mitigation': 'Recovered from reflog.',
         'solution': 'Revert on shared branches; protect main from force pushes.',
         'steps': ol('Branch protection.', 'Revert.'), 'code': snippet('Revert', '''git revert --no-edit <bad-commit>''', 'bash', 'illustrative'),
         'alternatives': ul('Revert the merge with -m 1.'), 'tradeoffs': 'Extra commit.', 'validation': 'No force pushes allowed.', 'monitoring': 'Audit log.',
         'interview': '"Revert, don\'t rewrite, on shared branches."'},
    ],
    'questions': [
        Q(1, 'E', 'what', 'Conceptual', 'What belongs in a data team\'s Git repository?', 'Code and config.', 'SQL models, pipeline code, job and pipeline definitions, contracts, tests, infrastructure and CI config; not data, secrets or build outputs.', 'Foundations.', 'Everything.', 'Committing data or secrets.', 'Code, not data.'),
        Q(2, 'E', 'trunk', 'Multiple choice', 'What is trunk-based development?', 'Small, frequent.', 'Everyone merges small changes into main at least daily.', 'Strategy.', 'Gitflow.', 'Long branches.', 'Daily merges.', '#concepts',
          options=['Small changes merged into main at least daily', 'One branch per environment', 'A develop branch merged monthly', 'No branches at all'], answer=0),
        Q(3, 'E', 'revert', 'Conceptual', 'Why revert instead of reset on main?', 'Safe.', 'Revert adds a commit that undoes the change; reset with force push rewrites history others already have.', 'Undo.', 'Reset.', 'Force pushing main.', 'Add, not rewrite.'),
        Q(4, 'E', 'conflict', 'Conceptual', 'When does Git report a merge conflict?', 'Same lines.', 'When both branches changed the same lines (or one deleted what the other changed) since their common ancestor.', 'Merging.', 'Any change.', 'Blaming Git.', 'Same lines.'),
        Q(5, 'I', 'drift', 'Scenario', 'A branch is 10 ahead and 7 behind main. What does that mean and what do you do?', 'Divergence.', 'Ten commits not on main and seven main commits not on it; integrate main now (merge or rebase) and plan to merge sooner.', 'Analysis.', 'Wait.', 'Ignoring divergence.', 'Integrate early.', '#lab'),
        Q(6, 'I', 'sqlstyle', 'Scenario', 'How do you write SQL to reduce conflicts?', 'Layout.', 'One column and condition per line, trailing or leading commas consistently, formatter in pre-commit.', 'Practice.', 'Long lines.', 'Unformatted SQL.', 'One item per line.', '#concepts'),
        Q(7, 'I', 'coding', 'Coding', 'Write a Python function returning ahead and behind counts of a branch against main.', 'rev-list.', "import subprocess\ndef ahead_behind(branch, base='main', cwd='.'):\n    out = subprocess.run(['git', 'rev-list', '--left-right', '--count', f'{base}...{branch}'],\n                         cwd=cwd, capture_output=True, text=True, check=True).stdout\n    behind, ahead = map(int, out.split())\n    return ahead, behind", 'Git.', 'git log counting.', 'Swapping left and right.', 'left-right count.', '#lab',
          output="ahead_behind('feature/route-cost') -> (10, 7)"),
        Q(8, 'I', 'cherry', 'Scenario', 'Why use cherry-pick -x for a hotfix?', 'Traceability.', 'It copies the exact change and records the source commit, so you can prove the fix reached each branch.', 'Hotfix.', 'Manual copy.', 'Fixing twice by hand.', 'Recorded origin.', '#lab'),
        Q(9, 'A', 'envbranch', 'Scenario', 'Should dev, test and prod each have a branch?', 'No.', 'No: promote the same commit through environments with environment config; environment branches drift.', 'Design.', 'Yes.', 'Environment branches.', 'Same commit, different config.', '#concepts'),
        Q(10, 'A', 'protect', 'Scenario', 'Which protections do you put on main?', 'Rules.', 'Pull requests, reviews (CODEOWNERS for critical models), passing checks, up-to-date branch, no force push or deletion.', 'Governance.', 'None.', 'Admins bypassing.', 'Protected main.', '#concepts'),
        Q(11, 'A', 'flags', 'Scenario', 'A change takes three weeks. How do you avoid a long branch?', 'Flags.', 'Merge small pieces daily behind a configuration flag: build but do not expose or schedule until ready.', 'Strategy.', 'Long branch.', 'Big-bang merge.', 'Flags.', '#concepts'),
        Q(12, 'A', 'notebooks', 'Scenario', 'Notebooks cause noisy diffs. What do you do?', 'Source format.', 'Store notebooks as source files (for example .py with cell markers), strip outputs, review as code.', 'Practice.', 'Ignore diffs.', 'Committing outputs.', 'Source format.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Kestrel Freight\'s repository and branching model for 40 engineers.', 'Components.', 'Repository per domain; trunk-based with short branches; protected main with CODEOWNERS and required CI; tags for releases; same commit promoted through environments; flags for long work; pre-commit formatting and secret scanning; revert policy.', 'Synthesis.', 'Gitflow by default.', 'Environment branches.', 'Trunk plus protection.', '#concepts'),
        Q(14, 'X', 'mono', 'Open-ended', 'One monorepo or many repositories for data?', 'Trade-off.', 'Monorepo: atomic cross-domain changes, shared tooling, but needs path-scoped CI and ownership. Many repos: clear boundaries, but versioned dependencies and harder cross-cutting changes. Domain repos are a common middle.', 'Design.', 'Always mono.', 'Ignoring CI scope.', 'Depends on coupling.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools support this on Databricks and AWS?', 'Stack.', 'GitHub or GitLab with branch protection; Databricks Git folders; pre-commit with SQL formatters; Databricks Asset Bundles for deployment.', 'Tooling.', 'Workspace-only editing.', 'No review.', 'Git host plus Git folders.', '#concepts'),
    ],
    'mistakes': [
        M('Editing SQL in the warehouse', 'Fast.', 'No history or undo.', 'Everything in Git.', 'Throwaway exploration.'),
        M('Long-lived feature branches', 'Isolation.', 'Big conflicts.', 'Short branches and flags.', 'Experiments that may be dropped.'),
        M('Branch per environment', 'Intuitive.', 'Drift.', 'Promote one commit.', 'None.'),
        M('Force pushing main', 'Clean history.', 'Lost work.', 'Revert.', 'Never on shared branches.')],
    'decision': {'intro': 'Which Git practice when?', 'rows': [
        ('Normal change', 'Short branch, PR, merge to main', 'Small and frequent.'),
        ('Large change', 'Merge pieces behind a flag', 'Avoid long branches.'),
        ('Production fix', 'Fix on main, cherry-pick -x', 'Traceable.'),
        ('Bad commit on main', 'git revert', 'No history rewrite.')]},
    'assessment': {
        'quiz': [
            Z('Age', 'How long did each trunk-based branch live?', ['5 h', '2 weeks', '1 day', '10 h'], 'Short.'),
            Z('Ahead', 'Feature branch ahead/behind?', ['10 / 7', '7 / 10', '3 / 0', '0 / 7'], 'Two weeks.'),
            Z('Conf', 'Where was the conflict?', ['WHERE clause of fct_shipments.sql', 'README', 'docs', 'No conflict'], 'Both changed it.'),
            Z('Cherry', 'What does -x add?', ['A note of the source commit', 'A tag', 'A merge commit', 'Nothing'], 'Traceability.'),
            Z('Revert', 'Commits added by revert?', ['1', '0', '2', 'History rewritten'], 'New commit.'),
            Z('Tag', 'git describe result?', ['v1.4.1', 'main', 'HEAD', 'v1.4.0'], 'Annotated tag.')],
        'assignment': '<p>Write a branching policy for a data team you know: what goes in the repository, branch lifetime, protections on main, how fixes move between branches, how to undo, and how releases are tagged and promoted.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: repository scope 2, branching 3, protections 2, undo and release 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Code and config in Git, not data or secrets.', 'Short branches, daily merges.', 'One clause per line in SQL.', 'cherry-pick -x for fixes.', 'Revert on shared branches.', 'Promote one commit, not branches.'],
        'terms': [('Trunk-based', 'Small changes merged to main daily.'), ('Ahead/behind', 'Commits not shared between branches.'), ('Cherry-pick', 'Copy a commit to another branch.'), ('Revert', 'Commit that undoes another.'), ('CODEOWNERS', 'Required reviewers by path.')],
        'configs': [('GIT_CONFIG_GLOBAL', 'gitflow.py', 'Ignore user config'), ('GIT_AUTHOR_DATE', 'gitflow.py', 'Repeatable history'), ('merge.conflictstyle', 'gitflow.py', 'merge')],
        'practices': ['Protected main.', 'Pre-commit formatting.', 'Secret scanning.', 'Tags for releases.'],
        'talking': ['The longer a branch lives, the riskier its merge.', 'Revert, don\'t rewrite.', 'Environments are not branches.']},
    'references': [
        {'title': 'Pro Git: branching workflows', 'url': 'https://git-scm.com/book/en/v2/Git-Branching-Branching-Workflows', 'version': '2nd edition', 'note': 'Long-running and topic branches.'},
        {'title': 'Git documentation: git cherry-pick', 'url': 'https://git-scm.com/docs/git-cherry-pick', 'version': 'current', 'note': 'The -x option.'},
        {'title': 'Trunk Based Development', 'url': 'https://trunkbaseddevelopment.com/', 'version': 'current', 'note': 'Practice guide.'},
        {'title': 'GitHub: about protected branches', 'url': 'https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches', 'version': 'current', 'note': 'Rules for main.'},
        {'title': 'Databricks: Git folders', 'url': 'https://docs.databricks.com/aws/en/repos/', 'version': 'current', 'note': 'Git in the workspace.'}],
}
