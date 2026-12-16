"""Chapter: Cutover planning, rollback and minimising downtime (Module 12).

Original explanations, examples and diagrams. Tested code: tools/course_code/cutover (Python standard library).
Durations are illustrative. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'cutover-rollback',
    'title': 'Cutover Planning and Rollback: Runbooks, Downtime and the Go/No-Go Rule',
    'description': 'Planning cutover as a timed runbook, minimising downtime with CDC, and making rollback '
                   'possible before and after the point of no return.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Durations are illustrative assumptions.',
    'lab_minutes': 30,
    'prerequisites': ['Backfill, incremental loads and CDC (this module).', 'Parallel runs and data reconciliation (this module).'],
    'objectives': [
        'Write a cutover as a timed runbook with dependencies, owners and undo steps.',
        'Calculate downtime and worst-case rollback for different strategies.',
        'Apply the go/no-go rule: downtime plus rollback must fit the window.',
        'Plan rollback after go-live with reverse replication.',
        'Choose a cutover strategy for each wave.',
    ],
    'why': '<p>Calder Mutual\'s first cutover plan was a bullet list: freeze, copy, check, switch. Nobody had added up the hours. The plan needed 6 hours 45 minutes of downtime in a 4-hour Saturday-night window, with no tested way back.</p>'
           '<p>The lab models three runbooks as timed steps with dependencies and undo times. The big-bang copy needs 405 minutes of downtime: NO-GO. With CDC and a short freeze, downtime is 75 minutes, and even a failure at the last step has users back on legacy by 23:45. The same holds with reports moved first. After go-live, rollback depends on reverse CDC. Without it, 48 hours of business writes (28,800) would have to be re-keyed or lost. With it, none.</p>',
    'roles': ['Migration Lead', 'Data Architect', 'Platform Engineer', 'Business Owner'],
    'outcomes': ['A timed runbook.', 'A go/no-go decision.', 'A rollback plan.'],
    'concepts': {
        'simple': ul(
            '<strong>Cutover</strong>: the moment users and jobs move from the old platform to the new one.',
            '<strong>Downtime</strong>: how long users cannot write. CDC shrinks it to a short freeze.',
            '<strong>Rollback</strong>: going back to the old platform if something fails.',
            '<strong>Go/no-go rule</strong>: only start if you can finish, or roll back, inside the window.'),
        'intermediate': '''
<p><strong>A runbook is a schedule.</strong> Each step has an owner, a duration measured in rehearsal, dependencies, whether users are locked out, a check that proves it worked, and an undo step with its duration. Adding up the critical path gives the downtime; adding the undo times of everything already started gives the rollback time at each point.</p>
<p><strong>Minimise the freeze.</strong> With backfill and CDC done beforehand (earlier chapters), the freeze only needs to drain the remaining lag, reconcile, switch connections and smoke test. Bulk copying inside the window is what makes big-bang cutovers long.</p>''',
        'advanced': '''
<p><strong>The point of no return.</strong> Once users write to the new platform, rolling back means taking those writes back too. Start reverse CDC (new to old) before reopening writes, so legacy stays current and rollback stays a connection switch for a planned period, for example two weeks.</p>
<p><strong>Rehearse.</strong> Run the full runbook at least twice in a production-like environment and use the measured durations. Rehearsals find missing permissions, DNS caching, connection pools that keep old endpoints, and scheduler jobs nobody disabled.</p>
<p><strong>Move risk out of the window.</strong> Steps that do not need a freeze (repointing read-only reports, warming caches, pre-creating users) happen before it. The lab\'s "reports first" runbook keeps the same 75-minute freeze but moves one step outside it.</p>''',
        'architect': '''
<p><strong>Choose per wave.</strong> Big bang suits small or read-only datasets; CDC with a short freeze suits transactional sources; phased, domain-by-domain cutover limits the blast radius but needs both platforms in sync for longer. Each wave from the wave plan gets its own runbook.</p>
<p><strong>Decide go/no-go with criteria.</strong> Agree in advance: reconciliation clean, smoke tests passed, rollback rehearsed, owners present, and time left in the window for rollback. Name who decides at each checkpoint.</p>
<p><strong>Communicate.</strong> Users, support and downstream teams need the timeline, the freeze, how to report problems, and what rollback would mean for them.</p>''',
    },
    'diagrams': [
        {'id': 'window', 'title': 'Three runbooks against a four-hour window',
         'caption': 'From the lab: downtime plus worst-case rollback, from 22:00.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="cw-t cw-d" class="dg">
<title id="cw-t">Cutover window</title>
<desc id="cw-d">The window is 240 minutes. Big bang needs 405 minutes of downtime plus 25 of rollback: no-go. CDC with a short freeze needs 75 plus 30: go. Reports first needs 20 minutes outside the freeze, 75 of downtime and 40 of rollback: go.</desc>
<line class="dg-warn" x1="410" y1="15" x2="410" y2="140"/><text class="dg-mut" x="415" y="25">02:00 window end</text>
<g class="dg-mut"><text x="10" y="54">big bang</text><text x="10" y="94">CDC, short freeze</text><text x="10" y="134">CDC, reports first</text></g>
<rect class="dg-warn" x="170" y="40" width="405" height="20"/><rect class="dg-box" x="575" y="40" width="25" height="20"/>
<rect class="dg-acc" x="170" y="80" width="75" height="20"/><rect class="dg-box" x="245" y="80" width="30" height="20"/>
<rect class="dg-box" x="170" y="120" width="20" height="20"/><rect class="dg-acc" x="190" y="120" width="75" height="20"/><rect class="dg-box" x="265" y="120" width="40" height="20"/>
<text class="dg-mut" x="10" y="162">dark: users locked out · light: rollback or work outside the freeze · 1 px = 1 minute</text></svg>'''},
        {'id': 'pnr', 'title': 'Rollback before and after go-live',
         'caption': 'Reverse CDC keeps legacy current after users start writing to the new platform.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="pn-t pn-d" class="dg">
<title id="pn-t">Point of no return</title>
<desc id="pn-d">Before go-live, rollback is a connection switch. After go-live without reverse CDC, writes are lost or re-keyed: 28,800 after 48 hours. With reverse CDC, rollback remains a switch.</desc>
<rect class="dg-box" x="10" y="30" width="200" height="80" rx="6"/><rect class="dg-warn" x="230" y="30" width="190" height="80" rx="6"/><rect class="dg-acc" x="440" y="30" width="190" height="80" rx="6"/>
<g class="dg-txt"><text x="20" y="55">before go-live</text><text x="240" y="55">after, no reverse CDC</text><text x="450" y="55">after, reverse CDC</text></g>
<g class="dg-mut"><text x="20" y="80">switch connections back</text><text x="240" y="80">28,800 writes at 48 h</text><text x="450" y="80">switch back, 0 lost</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Model cutover runbooks, apply the go/no-go rule, and test rollback at every step.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python cutover_lab.py</code>. Which step would you rehearse first, and why?',
            '<strong>Shorten</strong> the big-bang export by copying only changed partitions (60 minutes). Does it become GO?',
            '<strong>Add</strong> a step "disable legacy schedulers" with an undo time. Where does it belong?',
            '<strong>Make</strong> reconcile take 90 minutes. What happens to the go/no-go decision?',
            '<strong>Add</strong> a checkpoint after reconcile: stop if more than 60 minutes of window remain unused for rollback.',
            '<strong>Write</strong> the communication for users for the GO runbook.',
        ],
        'code': [
            tested('runbook.py: schedule, downtime, rollback, go/no-go', 'cutover/runbook.py'),
            tested('cutover_lab.py', 'cutover/cutover_lab.py', 'cutover/cutover_lab'),
            tested('test_runbook.py', 'cutover/test_runbook.py'),
        ],
        'verify': ul('Big bang: 405 minutes downtime, NO-GO.', 'CDC short freeze: 75 minutes, worst rollback 30, done by 23:45.', '48 h without reverse CDC: 28,800 writes at risk.'),
        'extend': ul('Add owners and checks to every step and print a runbook document.', 'Model a phased cutover of three domains on three weekends.'),
    },
    'scenarios': [
        {'id': 'sc-overrun', 'title': 'The window that ran out', 'industry': 'Insurance', 'kind': 'Planning', 'context': 'Big-bang copy in a weekend window.', 'architecture': 'Oracle to Delta.', 'volume': 'Several TB changed.',
         'problem': 'Copy overran; Monday opening at risk.', 'symptoms': ul('Steps slower than estimated.'), 'impact': 'Emergency rollback.',
         'investigation': ol('Compared estimates with rehearsal.'), 'root_cause': 'Unmeasured durations, no go/no-go rule.', 'mitigation': 'Rolled back.',
         'solution': 'Backfill and CDC before the window; measured runbook; go/no-go rule.',
         'steps': ol('Rehearse.', 'Measure.', 'Apply the rule.'), 'code': snippet('Rule', '''start only if downtime + worst-case rollback <= window''', 'text'),
         'alternatives': ul('Longer window.'), 'tradeoffs': 'CDC setup.', 'validation': 'Rehearsal timings.', 'monitoring': 'Step timings live.',
         'interview': '"Add up the hours before the night."'},
        {'id': 'sc-noway', 'title': 'No way back', 'industry': 'Banking', 'kind': 'Rollback', 'context': 'Defect found three days after go-live.', 'architecture': 'Cut over without reverse sync.', 'volume': 'Thousands of writes.',
         'problem': 'Rollback meant losing three days of data.', 'symptoms': ul('Fix-forward under pressure.'), 'impact': 'Weekend of manual fixes.',
         'investigation': ol('Reviewed plan.'), 'root_cause': 'No reverse CDC.', 'mitigation': 'Hot fix.',
         'solution': 'Start reverse CDC before reopening writes; keep it for an agreed period.',
         'steps': ol('Set up reverse CDC.', 'Test rollback.', 'Agree retention period.'), 'code': snippet('Order', '''reconcile -> start reverse CDC -> switch connections -> smoke test''', 'text'),
         'alternatives': ul('Dual writes.'), 'tradeoffs': 'Extra replication.', 'validation': 'Rollback rehearsal.', 'monitoring': 'Reverse lag.',
         'interview': '"Keep a way back after go-live."'},
        {'id': 'sc-pool', 'title': 'Connections that did not move', 'industry': 'Retail', 'kind': 'Rehearsal', 'context': 'Switch by DNS change.', 'architecture': 'App servers with pools.', 'volume': 'Illustrative.',
         'problem': 'Some apps kept writing to legacy.', 'symptoms': ul('Split writes.'), 'impact': 'Reconciliation failures.',
         'investigation': ol('Checked connection pools.'), 'root_cause': 'Cached DNS and long-lived pools.', 'mitigation': 'Restarted apps.',
         'solution': 'Rehearse; restart pools; make legacy read-only at freeze so stray writes fail loudly.',
         'steps': ol('Rehearse.', 'Read-only legacy.', 'Restart pools.'), 'code': snippet('Freeze', '''ALTER DATABASE ... READ ONLY  -- or revoke write grants at freeze''', 'sql'),
         'alternatives': ul('Proxy switch.'), 'tradeoffs': 'Restarts.', 'validation': 'No writes on legacy.', 'monitoring': 'Legacy write count.',
         'interview': '"Make stray writes fail loudly."'},
    ],
    'questions': [
        Q(1, 'E', 'rule', 'Conceptual', 'State the go/no-go rule.', 'Window.', 'Start only if downtime plus worst-case rollback fits the window.', 'Safety.', 'Checkpoints.', 'Hoping.', 'Downtime plus rollback within window.'),
        Q(2, 'E', 'cdc', 'Multiple choice', 'What shortens downtime most?', 'Before the window.', 'Backfill and CDC before the window, leaving a short freeze.', 'Design.', 'Faster hardware.', 'Bigger window.', 'CDC beforehand.', '#lab',
          options=['Backfill and CDC before the window', 'More staff on the night', 'Skipping reconciliation', 'A longer window'], answer=0),
        Q(3, 'E', 'step', 'Conceptual', 'What does each runbook step need?', 'Fields.', 'Owner, measured duration, dependencies, lock-out flag, success check, undo step and its duration.', 'Completeness.', 'RACI.', 'Bullet lists.', 'Owner, time, check, undo.'),
        Q(4, 'E', 'pnr', 'Conceptual', 'What is the point of no return?', 'Writes.', 'When users write to the new platform; rollback then needs those writes back on legacy.', 'Risk.', 'Reverse CDC.', 'Ignoring it.', 'First write on new.'),
        Q(5, 'I', 'calc', 'Scenario', 'Freeze 5, drain 10, reconcile 30, switch 15 and reverse CDC 10 in parallel, smoke 15. Downtime?', 'Critical path.', '5 + 10 + 30 + 15 + 15 = 75 minutes; reverse CDC runs alongside the switch.', 'Scheduling.', 'Gantt.', 'Adding parallel steps.', '75 minutes.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Compute earliest start times for steps with dependencies.', 'Max of ends.', "def schedule(steps):\n    out = {}\n    for name, minutes, deps in steps:\n        start = max((out[d][1] for d in deps), default=0)\n        out[name] = (start, start + minutes)\n    return out", 'Critical path.', 'Graph libraries.', 'Summing everything.', 'Max of dependency ends.', '#lab',
          output="{'freeze': (0, 5), 'drain': (5, 15), ...}"),
        Q(7, 'I', 'rehearse', 'Scenario', 'What do rehearsals find?', 'Surprises.', 'Real durations, missing permissions, DNS caching, connection pools, schedulers still running.', 'Evidence.', 'Tabletop reviews.', 'Skipping rehearsal.', 'Real durations and gaps.', '#concepts'),
        Q(8, 'I', 'outside', 'Scenario', 'Which steps can happen before the freeze?', 'No writes affected.', 'Repointing read-only reports, warming caches, creating users and grants, deploying code.', 'Risk.', 'Pre-staging.', 'Doing everything in the window.', 'Read-only and preparatory.', '#concepts'),
        Q(9, 'A', 'reverse', 'Scenario', 'A defect appears two days after go-live. What makes rollback possible?', 'Sync back.', 'Reverse CDC started before writes reopened, keeping legacy current.', 'Planning.', 'Dual writes.', 'Fix-forward only.', 'Reverse CDC.', '#lab'),
        Q(10, 'A', 'stray', 'Scenario', 'Some apps keep writing to legacy after the switch. Prevention?', 'Fail loudly.', 'Make legacy read-only at freeze, restart pools, rehearse the switch.', 'Safety.', 'Proxy.', 'DNS alone.', 'Read-only legacy.', '#concepts'),
        Q(11, 'A', 'phased', 'Scenario', 'When choose phased, domain-by-domain cutover?', 'Blast radius.', 'When domains are separable and the risk of one big night is too high; it needs sync for longer.', 'Trade-off.', 'Big bang.', 'Phasing coupled domains.', 'Separable domains.', '#concepts'),
        Q(12, 'A', 'checkpoint', 'Scenario', 'Reconcile finishes late. What should the checkpoint decide?', 'Time left.', 'Whether enough window remains to finish and still roll back; if not, roll back now.', 'Discipline.', 'Extend window.', 'Pressing on.', 'Roll back if no margin.', '#concepts'),
        Q(13, 'X', 'design', 'Architecture design', 'Design Calder Mutual\'s claims cutover.', 'Complete.', 'Backfill and CDC beforehand; runbook with measured steps and owners; reports repointed first; 75-minute freeze with drain, reconcile, reverse CDC, switch, smoke test; go/no-go checkpoints; rollback rehearsed; reverse CDC kept two weeks; communication plan.', 'Plan.', 'Big bang.', 'No rollback.', 'CDC with rehearsed rollback.', '#lab'),
        Q(14, 'X', 'comms', 'Open-ended', 'What must users and support know?', 'Plan.', 'Timeline, freeze period, how to report issues, what rollback would mean, and who decides.', 'Communication.', 'Status page.', 'Silence.', 'Timeline and contacts.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'How do you switch connections: DNS, proxy or config?', 'Control.', 'A proxy or configuration switch gives fast, controllable cutover and rollback; DNS needs low TTLs and pool restarts.', 'Mechanism.', 'Feature flags.', 'DNS with long TTL.', 'Proxy or config.', '#concepts'),
    ],
    'mistakes': [
        M('Bulk copy in the window', 'Simple.', 'Long downtime.', 'CDC beforehand.', 'Small datasets.'),
        M('Unmeasured durations', 'Optimism.', 'Overruns.', 'Rehearse.', 'None.'),
        M('No reverse sync', 'Less work.', 'No way back.', 'Reverse CDC.', 'Read-only data.'),
        M('No go/no-go criteria', 'Flexibility.', 'Pressing on.', 'Agree upfront.', 'None.')],
    'decision': {'intro': 'Which cutover approach?', 'rows': [
        ('Small or read-only data', 'Big bang', 'Simple.'),
        ('Transactional source', 'CDC with short freeze', 'Downtime.'),
        ('Separable domains, high risk', 'Phased by domain', 'Blast radius.'),
        ('Any approach', 'Reverse CDC after go-live', 'Rollback.')]},
    'assessment': {
        'quiz': [
            Z('BB', 'Big-bang downtime in the lab?', ['405 min', '75 min', '240 min', '25 min'], 'Bulk copy.'),
            Z('CDC', 'CDC short-freeze downtime?', ['75 min', '105 min', '30 min', '405 min'], 'Short freeze.'),
            Z('Rb', 'Worst rollback for CDC short freeze?', ['30 min', '5 min', '75 min', '0'], 'Undo times.'),
            Z('Done', 'Latest finish if it fails at the smoke test?', ['Sat 23:45', 'Sun 02:00', 'Sat 22:30', 'Sun 05:10'], 'Rollback included.'),
            Z('Lost', 'Writes at risk after 48 h without reverse CDC?', ['28,800', '0', '1,200', '600'], '600 an hour.'),
            Z('RF', 'What did "reports first" change?', ['Moved a step outside the freeze', 'Shortened downtime', 'Removed rollback', 'Nothing'], 'Same freeze.')],
        'assignment': '<p>Write a cutover runbook for one wave: steps with owners, measured or estimated durations, dependencies, checks and undo steps; compute downtime and rollback; apply the go/no-go rule; and describe rollback after go-live.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: runbook 3, calculations 2, go/no-go and checkpoints 3, post-go-live rollback 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Runbooks are schedules.', 'CDC beforehand, short freeze.', 'Downtime plus rollback within window.', 'Rehearse and measure.', 'Reverse CDC before reopening writes.', 'Stray writes must fail.'],
        'terms': [('Cutover', 'Switch to the new platform.'), ('Freeze', 'Period without writes.'), ('Rollback', 'Return to the old platform.'), ('Point of no return', 'First write on the new platform.'), ('Reverse CDC', 'Replication from new back to old.')],
        'configs': [('WINDOW_MINUTES', 'runbook.py', 'Maintenance window'), ('STRATEGIES', 'runbook.py', 'Runbooks'), ('WRITES_PER_HOUR', 'runbook.py', 'Rollback exposure')],
        'practices': ['Two rehearsals.', 'Named decision makers.', 'Read-only legacy at freeze.', 'Communication plan.'],
        'talking': ['Add up the hours before the night.', 'Keep a way back after go-live.', 'Make stray writes fail loudly.']},
    'references': [
        {'title': 'AWS Prescriptive Guidance: guide for large migrations', 'url': 'https://docs.aws.amazon.com/prescriptive-guidance/latest/large-migration-guide/', 'version': 'current', 'note': 'Cutover runbooks.'},
        {'title': 'AWS DMS: ongoing replication', 'url': 'https://docs.aws.amazon.com/dms/latest/userguide/CHAP_Task.CDC.html', 'version': 'current', 'note': 'CDC and reverse tasks.'},
        {'title': 'Google SRE Book: managing incidents', 'url': 'https://sre.google/sre-book/managing-incidents/', 'version': 'online', 'note': 'Roles and decisions under pressure.'}],
}
