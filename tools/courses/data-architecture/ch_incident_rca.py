"""Chapter: Incident management and root cause analysis (Module 14).

Original explanations, examples and diagrams. Tested code: tools/course_code/incident_rca (Python standard library).
All data is generated. Larkspur Bank is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'incident-rca',
    'title': 'Incident Management and Root Cause Analysis for Data: Contain, Localise, Bisect, Learn',
    'description': 'Run a data incident from report to post-incident review: severity, blast radius from lineage, '
                   'what changed, bisecting by replay, and the timeline.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-17', 'reviewed': '2026-12-17',
    'versions': 'Python 3.10 (standard library, decimal). Delta time travel shown as an untested snippet.',
    'lab_minutes': 45,
    'prerequisites': ['Failure detection, recovery and trade-offs (Module 9).',
                      'Lineage: table and column level, OpenLineage, DataHub and Unity Catalog (Module 13).',
                      'Pipeline observability: metrics, logs and traces (this module).'],
    'objectives': [
        'Classify an incident by impact and urgency, and assign roles.',
        'Contain damage using downstream lineage, then widen scope as the cause is localised.',
        'List candidate causes from changes to upstream assets between last good and first bad runs.',
        'Bisect a release by replaying a fixed sample to find the first bad commit.',
        'Measure time to detect, mitigate and resolve, and write a blameless review with actions.',
    ],
    'why': '<p>Data incidents are slow to notice and easy to make worse. The job succeeded, so nobody looks. When someone does notice, people guess at causes, fix the wrong thing, and forget the machine-learning team that reads the same table. A repeatable method shortens every phase.</p>'
           '<p>On 9 December a Larkspur Bank analyst reports that the regulatory totals are about 15% too high. The lab rates it SEV1 and contains the gold table, the report and the dashboard. Eight upstream changes are narrowed to four candidates, and three replays find commit c5 out of eight: refunds were added instead of subtracted (+24,794.78 GBP on the sample). Widening the blast radius brings in the fraud features table. Detection took 32 hours 15 minutes, while mitigation and resolution together took under 7 hours. The best action from the review is the one that shortens detection.</p>',
    'roles': ['Data Engineer', 'Incident Commander', 'Data Reliability Engineer', 'Engineering Manager'],
    'outcomes': ['An incident process for data.', 'An RCA method that narrows causes fast.', 'A blameless review template.'],
    'concepts': {
        'simple': ul(
            '<strong>An incident</strong> is an unplanned event that harms data consumers: data that is wrong, late or missing.',
            '<strong>Severity</strong> combines impact (who is hurt, how badly) and urgency (how soon it gets worse).',
            '<strong>Mitigate first, fix second</strong>: stop the harm (hold, roll back, restore) before finding the cause.',
            '<strong>Root cause analysis</strong> finds why it happened and what will stop it happening again, without blaming people.'),
        'intermediate': '''
<p><strong>Roles.</strong> An incident commander coordinates and decides. A communications lead updates stakeholders on a fixed schedule. Responders investigate. Separating these jobs stops the most senior engineer from doing all three badly.</p>
<p><strong>Contain with lineage.</strong> Start from the first asset known to be wrong (gold.daily_totals) and walk downstream: the report and the dashboard, which have tier-1 and tier-2 owners to notify. Once the cause is found in silver.txn_fx, widen the scope. Its blast radius also includes ml.fraud_features, which nobody in finance would have thought of. gold.customer_360 reads silver.cards, not silver.txn_fx, so it is not affected.</p>
<p><strong>What changed?</strong> Most incidents follow a change. List the changes between the last good run and the first bad run, then keep only those to the failing asset, its ancestors or shared infrastructure. Eight changes become four candidates: an additive schema change, a runtime upgrade, release r42 and late FX rates.</p>''',
        'advanced': '''
<p><strong>Bisect by replay.</strong> When a release holds many commits, replay a fixed input sample at the midpoint commit and compare with the known-good total. Halve the range each time: 8 commits take 3 replays, and 64 would take 6. This needs a deterministic transform, a fixed sample and an expected result, which are the same things good tests need.</p>
<p><strong>Timeline metrics.</strong> Time to detect runs from impact to detection (32 h 15 min, reported by a consumer). Time to mitigate runs from detection to the harm stopping (1 h 15 min). Time to resolve runs from detection to the fix, the backfill and reconciliation (6 h 50 min). Detection dominates. A reconciliation gate after gold.daily_totals would have caught it minutes after the 02:00 run on 8 December.</p>
<p><strong>Blameless review.</strong> Ask how the system allowed the mistake, not who made it. Why did tests not cover refunds? Why could a release reach the regulatory path without a reconciliation gate? Why did a consumer detect it before the platform did? Each answer becomes an action with an owner and a date.</p>''',
        'architect': '''
<p><strong>Design for recovery.</strong> Table versions (Delta time travel) let you restore gold tables in minutes. Immutable bronze and idempotent transforms (chapter 9) let you backfill safely. Lineage with owners and tiers makes notification a query.</p>
<p><strong>Change records.</strong> Every deploy, schema change, infrastructure change and late feed is an event with a time and an asset. Without that list, "what changed?" becomes a round of messages.</p>
<p><strong>Incident data.</strong> Store incidents with severity, assets, timeline and causes. Trends in time to detect by tier, and in incidents caused by releases versus by data, show where to invest. Chapter 10 puts them on the scorecard.</p>''',
    },
    'diagrams': [
        {'id': 'flow', 'title': 'From report to review',
         'caption': 'From the lab: contain early, localise with changes, bisect, widen, then learn.',
         'svg': '''<svg viewBox="0 0 640 140" role="img" aria-labelledby="ir-t ir-d" class="dg">
<title id="ir-t">Incident flow</title>
<desc id="ir-d">Detect, classify SEV1, contain the gold table and its consumers, list what changed (four candidates), bisect release r42 to commit c5, widen blast radius to ml.fraud_features, resolve with backfill, review.</desc>
<g class="dg-txt"><rect class="dg-warn" x="10" y="40" width="80" height="50"/><text x="18" y="70">detect</text>
<rect class="dg-box" x="100" y="40" width="80" height="50"/><text x="108" y="70">SEV1</text>
<rect class="dg-box" x="190" y="40" width="80" height="50"/><text x="198" y="70">contain</text>
<rect class="dg-box" x="280" y="40" width="80" height="50"/><text x="288" y="70">changes</text>
<rect class="dg-acc" x="370" y="40" width="80" height="50"/><text x="378" y="70">bisect</text>
<rect class="dg-box" x="460" y="40" width="80" height="50"/><text x="468" y="70">widen</text>
<rect class="dg-box" x="550" y="40" width="80" height="50"/><text x="558" y="70">review</text></g>
<g class="dg-mut"><text x="190" y="110">3 assets</text><text x="280" y="110">8 -> 4</text><text x="370" y="110">c5, 3 replays</text><text x="460" y="110">+ml features</text></g></svg>'''},
        {'id': 'time', 'title': 'Where the time went',
         'caption': 'Detection took 32 h 15 min; everything after it took 6 h 50 min.',
         'svg': '''<svg viewBox="0 0 640 120" role="img" aria-labelledby="tw-t tw-d" class="dg">
<title id="tw-t">Incident timeline</title>
<desc id="tw-d">Impact at 02:00 on 8 December, detection at 10:15 on 9 December, mitigation at 11:30, resolution at 17:05.</desc>
<rect class="dg-warn" x="20" y="40" width="470" height="30"/><text class="dg-txt" x="30" y="60">undetected 32 h 15 min</text>
<rect class="dg-box" x="490" y="40" width="18" height="30"/><rect class="dg-acc" x="508" y="40" width="82" height="30"/>
<g class="dg-mut"><text x="20" y="95">8 Dec 02:00 impact</text><text x="420" y="95">9 Dec 10:15 detect</text><text x="500" y="25">mitigate, resolve</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Work a data incident from report to root cause and measure its timeline.',
        'setup': '<p>Python 3.10 or later; standard library only.</p>',
        'steps': [
            '<strong>Run</strong> <code>python rca_lab.py</code>. Who is notified at containment, and who only after widening?',
            '<strong>Explain</strong> why the 06 Dec refactor and the 08 Dec logging deploy are not candidates.',
            '<strong>Move</strong> the bug to c2 and then to c8. How many replays does bisect need?',
            '<strong>Add</strong> a reconciliation gate time to the timeline and recompute time to detect.',
            '<strong>Write</strong> three review actions with owners, one for each of detect, prevent and recover.',
        ],
        'code': [
            tested('rca.py: lineage, candidates, bisect, timeline', 'incident_rca/rca.py'),
            tested('rca_lab.py', 'incident_rca/rca_lab.py', 'incident_rca/rca_lab'),
            tested('test_rca.py', 'incident_rca/test_rca.py'),
        ],
        'verify': ul('SEV1; containment covers gold.daily_totals, reg_report, finance_dashboard.', 'Four candidates; bisect finds c5 in 3 replays; +24,794.78 GBP (+15.1%).', 'Time to detect 32 h 15 min; resolve 6 h 50 min.'),
        'extend': ul('Read lineage from OpenLineage events instead of a dict.', 'Store incidents in a table and chart time to detect by month.'),
    },
    'scenarios': [
        {'id': 'sc-refund', 'title': 'The refund sign', 'industry': 'Banking', 'kind': 'Release defect', 'context': 'Release r42 with 8 commits.', 'architecture': 'Silver transform.', 'volume': 'All refunds.',
         'problem': 'Totals 15% high.', 'symptoms': ul('Consumer report.', 'All jobs green.'), 'impact': 'Wrong regulatory submission.',
         'investigation': ol('Changes in window.', 'Bisect.'), 'root_cause': 'Refund sign lost in a refactor; no refund test.', 'mitigation': 'Rollback and restore.',
         'solution': 'Refund test cases; reconciliation gate before publish.',
         'steps': ol('Restore.', 'Fix.', 'Backfill.', 'Gate.'),
         'code': snippet('Delta restore (untested)', '''RESTORE TABLE larkspur.gold.daily_totals TO TIMESTAMP AS OF '2026-12-07T06:00:00';''', 'sql', 'untested'),
         'alternatives': ul('Blue-green tables.'), 'tradeoffs': 'Storage.', 'validation': 'Reconcile restored table.', 'monitoring': 'Time to detect.',
         'interview': '"Mitigate first; the cause can wait an hour, the harm cannot."'},
        {'id': 'sc-ml', 'title': 'The team nobody called', 'industry': 'Banking', 'kind': 'Blast radius', 'context': 'Fraud model reads silver.txn_fx.', 'architecture': 'Feature pipeline.', 'volume': 'Two days of features.',
         'problem': 'Model trained on bad features.', 'symptoms': ul('Fraud scores shift.'), 'impact': 'False positives.',
         'investigation': ol('Downstream lineage.'), 'root_cause': 'Containment from the observed asset only.', 'mitigation': 'Features rebuilt.',
         'solution': 'Widen blast radius from the root asset once known.',
         'steps': ol('Lineage query.', 'Notify owners by tier.'), 'code': snippet('Lineage query (untested)', '''SELECT DISTINCT target_table_full_name
FROM system.access.table_lineage
WHERE source_table_full_name = 'larkspur.silver.txn_fx' AND event_date >= current_date() - 30''', 'sql', 'untested'),
         'alternatives': ul('Catalog subscriptions.'), 'tradeoffs': 'More noise.', 'validation': 'Owner acknowledgement.', 'monitoring': 'Notified consumers.',
         'interview': '"Contain from what you see, widen from what you find."'},
        {'id': 'sc-guess', 'title': 'The runtime upgrade that got the blame', 'industry': 'Banking', 'kind': 'Misattribution', 'context': 'Upgrade the same day.', 'architecture': 'Shared cluster.', 'volume': 'All jobs.',
         'problem': 'Wrong fix.', 'symptoms': ul('Upgrade rolled back; totals still wrong.'), 'impact': 'Hours lost.',
         'investigation': ol('Replay with old runtime.'), 'root_cause': 'Correlation taken as cause.', 'mitigation': 'Bisect.',
         'solution': 'Test each candidate by replay before acting.',
         'steps': ol('List candidates.', 'Replay.', 'Act.'), 'code': snippet('Bisect', '''lo, hi = 0, n - 1
while lo < hi:
    mid = (lo + hi) // 2
    lo, hi = (mid + 1, hi) if replay(mid) == expected else (lo, mid)''', 'python', 'illustrative'),
         'alternatives': ul('Diff outputs by key.'), 'tradeoffs': 'Replay cost.', 'validation': 'Replay matches.', 'monitoring': 'Hypotheses tested.',
         'interview': '"Candidates are hypotheses; test them before acting."'},
    ],
    'questions': [
        Q(1, 'E', 'sev', 'Conceptual', 'What decides severity?', 'Two axes.', 'Impact (who is hurt, how badly) and urgency (how soon it gets worse).', 'Foundations.', 'Gut feel.', 'Only technical impact.', 'Impact and urgency.'),
        Q(2, 'E', 'first', 'Multiple choice', 'What comes first in a data incident?', 'Mitigate.', 'Stop the harm: hold, roll back or restore.', 'Process.', 'Find root cause.', 'Debugging while harm continues.', 'Mitigate.', '#concepts',
          options=['Stop the harm', 'Find the root cause', 'Write the review', 'Blame the release'], answer=0),
        Q(3, 'E', 'roles', 'Conceptual', 'Name three incident roles.', 'Roles.', 'Incident commander, communications lead, responders.', 'Process.', 'One hero.', 'Everyone doing everything.', 'Three roles.'),
        Q(4, 'E', 'blameless', 'Conceptual', 'What is a blameless review?', 'System.', 'It asks how the system allowed the failure and produces actions, not who to blame.', 'Culture.', 'Discipline.', 'Naming people.', 'System view.'),
        Q(5, 'I', 'contain', 'Scenario', 'Why widen the blast radius after finding the cause?', 'Scope.', 'The root asset (silver.txn_fx) has more consumers than the observed one, here ml.fraud_features.', 'Lineage.', 'No need.', 'Containing only what you saw.', 'Root asset.', '#lab'),
        Q(6, 'I', 'window', 'Scenario', 'Which changes are candidates?', 'Window and scope.', 'Changes between last good and first bad runs to the failing asset, its ancestors or shared infrastructure.', 'RCA.', 'All recent changes.', 'Including downstream changes.', 'Window and ancestors.', '#lab'),
        Q(7, 'I', 'coding', 'Coding', 'Write a function returning all upstream assets from a lineage dict.', 'BFS.', "from collections import deque\ndef ancestors(asset, lineage):\n    seen, todo = set(), deque(lineage.get(asset, []))\n    while todo:\n        a = todo.popleft()\n        if a not in seen:\n            seen.add(a)\n            todo.extend(lineage.get(a, []))\n    return seen", 'Lineage.', 'Recursion.', 'Missing transitive ancestors.', 'Breadth-first.', '#lab',
          output="ancestors('gold.daily_totals') -> {'silver.txn_fx', 'silver.cards', 'silver.fx_rates', 'bronze.cards', 'src.cards', 'src.fx'}"),
        Q(8, 'I', 'bisect', 'Scenario', 'How many replays to bisect 64 commits?', 'log2.', 'Six, because each replay halves the range.', 'RCA.', 'Up to 64.', 'Linear search.', 'log2(n).', '#lab'),
        Q(9, 'A', 'detect', 'Scenario', 'Detection took 32 h and resolution 7 h. Where do you invest?', 'Detect.', 'In detection: a reconciliation gate after gold.daily_totals, refund tests and pass-ratio alerts.', 'Improvement.', 'Faster fixes.', 'Optimising the short phase.', 'Detection.', '#lab'),
        Q(10, 'A', 'replay', 'Scenario', 'What makes bisect by replay possible?', 'Determinism.', 'A deterministic transform, a fixed input sample, an expected result and versioned code.', 'Engineering.', 'Production reruns.', 'Non-deterministic jobs.', 'Fixed sample.', '#concepts'),
        Q(11, 'A', 'comm', 'Scenario', 'What do you tell regulators and consumers during a SEV1?', 'Comms.', 'What is affected, what is held, next update time, then the corrected figures and resubmission once reconciled.', 'Communication.', 'Silence until fixed.', 'Speculating causes.', 'Scheduled updates.', '#concepts'),
        Q(12, 'A', 'sql', 'SQL', 'List changes to ancestors of gold.daily_totals between two run times.', 'Join.', "SELECT c.changed_at, c.asset, c.kind, c.description\nFROM changes c\nJOIN ancestors a ON a.asset = c.asset   -- ancestors of gold.daily_totals plus itself\nWHERE c.changed_at >= TIMESTAMP '2026-12-07 02:00'\n  AND c.changed_at <  TIMESTAMP '2026-12-08 02:00'\nORDER BY c.changed_at;", 'RCA.', 'Manual search.', 'No change log.', 'Window join.', '#lab',
          output='3 rows: bronze.cards schema, silver.txn_fx r42, src.fx late rates (plus platform infra if included)'),
        Q(13, 'X', 'design', 'Architecture design', 'Design incident management for Larkspur Bank\'s data platform.', 'Components.', 'Severity matrix and roles; change log for deploys, schema, infra and data; lineage with owners and tiers; restore via table versions; replayable transforms with fixed samples; communication templates; incident store with timeline metrics; blameless reviews with tracked actions.', 'Synthesis.', 'Ad hoc.', 'Hero culture.', 'Process plus tooling.', '#concepts'),
        Q(14, 'X', 'multi', 'Open-ended', 'Two causes interact (late FX rates and a release). How does the method cope?', 'Interaction.', 'Replay combinations: hold one candidate fixed while bisecting the other; record contributing causes, not just one root cause.', 'RCA.', 'Single cause.', 'Stopping at the first cause.', 'Contributing causes.', '#concepts'),
        Q(15, 'X', 'select', 'Technology selection', 'Which tools help on Databricks and AWS?', 'Stack.', 'Delta time travel and RESTORE; Unity Catalog lineage system tables; jobs system tables; Git history; CloudWatch alarms and SNS for paging; an incident tracker; OpenLineage for cross-tool lineage.', 'Tooling.', 'One product.', 'Tool before process.', 'Process first.', '#concepts'),
    ],
    'mistakes': [
        M('Debugging before containing', 'Curiosity.', 'Harm continues.', 'Mitigate first.', 'Harm already stopped.'),
        M('Containing only the observed asset', 'Speed.', 'Hidden consumers hurt.', 'Widen from root asset.', 'None.'),
        M('Acting on correlation', 'Pressure.', 'Wrong fix.', 'Replay candidates.', 'Obvious single change.'),
        M('Blame in reviews', 'Accountability.', 'People hide incidents.', 'Blameless, system actions.', 'Misconduct.')],
    'decision': {'intro': 'Which step answers which question?', 'rows': [
        ('How bad?', 'Severity matrix', 'Roles and pace.'),
        ('Who is affected?', 'Downstream lineage with owners', 'Contain and notify.'),
        ('What could have caused it?', 'Changes in window to ancestors', 'Candidates.'),
        ('Which change exactly?', 'Bisect by replay', 'Proof.')]},
    'assessment': {
        'quiz': [
            Z('Sev', 'Severity?', ['SEV1', 'SEV2', 'SEV3', 'SEV4'], 'Regulatory and urgent.'),
            Z('Cands', 'Candidate changes?', ['4', '8', '1', '2'], 'Window and ancestors.'),
            Z('Bisect', 'Replays to find c5?', ['3', '8', '5', '1'], 'Halving.'),
            Z('Effect', 'Effect on the sample?', ['+15.1%', '+2.3%', '-15.1%', '0'], 'Refund sign.'),
            Z('Widen', 'Newly in scope after widening?', ['ml.fraud_features', 'gold.customer_360', 'reg_report', 'src.fx'], 'Root asset consumer.'),
            Z('TTD', 'Time to detect?', ['32 h 15 min', '1 h 15 min', '6 h 50 min', '33 h 30 min'], 'Consumer found it.')],
        'assignment': '<p>Write the incident process for a platform you know: severity matrix, roles, containment with lineage, change log, replay and bisect method, communications, and a blameless review template with three example actions.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: severity and roles 2, containment 2, RCA method 3, review 3. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Mitigate first.', 'Contain from observed, widen from root.', 'Changes in window to ancestors.', 'Bisect by replay.', 'Detection dominates.', 'Blameless actions.'],
        'terms': [('Blast radius', 'Assets affected downstream.'), ('MTTD', 'Mean time to detect.'), ('Bisect', 'Binary search over changes.'), ('Incident commander', 'Coordinates and decides.'), ('Contributing cause', 'One of several causes.')],
        'configs': [('LINEAGE', 'rca.py', 'Upstream map'), ('CHANGES', 'rca.py', 'Change log'), ('COMMITS', 'rca.py', 'Release r42')],
        'practices': ['Change log for everything.', 'Owners and tiers in lineage.', 'Replayable transforms.', 'Track review actions.'],
        'talking': ['Mitigate first; the cause can wait an hour.', 'Contain from what you see, widen from what you find.', 'Candidates are hypotheses; test them.']},
    'references': [
        {'title': 'Google SRE book: managing incidents', 'url': 'https://sre.google/sre-book/managing-incidents/', 'version': '2016', 'note': 'Roles.'},
        {'title': 'Google SRE book: postmortem culture', 'url': 'https://sre.google/sre-book/postmortem-culture/', 'version': '2016', 'note': 'Blameless reviews.'},
        {'title': 'Databricks: table history and time travel', 'url': 'https://docs.databricks.com/aws/en/tables/history', 'version': 'current', 'note': 'Restore.'}],
}
