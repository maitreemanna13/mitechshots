"""Chapter: Well-Architected, high availability and disaster recovery for AWS data platforms (Module 11).

Original explanations, examples and diagrams. Tested code: tools/course_code/aws_resilience (availability and DR
arithmetic in Python; recovery with S3 versioning and Object Lock using boto3 against moto). Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'well-architected-ha-dr',
    'title': 'Well-Architected, High Availability and Disaster Recovery for AWS Data Platforms',
    'description': 'Reviewing a data platform against Well-Architected, doing availability arithmetic, choosing '
                   'DR strategies by RTO and RPO, and recovering from bad jobs.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10, boto3 1.34, moto 5.2.7. Behaviour checked against AWS documentation on 2026-12-16; availabilities and costs in the lab are illustrative.',
    'lab_minutes': 45,
    'prerequisites': ['Cost and FinOps (this module).', 'Multi-region and disaster recovery (Module 10).'],
    'objectives': [
        'Use the six Well-Architected pillars and the Data Analytics Lens to review a platform.',
        'Calculate availability for components in series and in parallel, and state the assumptions.',
        'Pick the cheapest DR strategy that meets each workload\'s RTO and RPO.',
        'Recover from a faulty job with S3 versioning, and protect versions with Object Lock.',
        'Plan game days that test recovery, not just backups.',
    ],
    'why': '<p>Calder Mutual\'s most common "disaster" was not a Region outage. It was its own clean-up job, which truncated three days of raw claims and deleted two more. Backups existed, but nobody had ever restored from them, and the claims API had been given the same DR budget as an archive that nobody read for weeks.</p>'
           '<p>The lab works through all three problems. Availability arithmetic with assumed figures: one node and one database give about 5,295 minutes of downtime a year; two nodes alone barely help (2,693); adding a Multi-AZ database brings it to about 79. A DR chooser gives each workload the cheapest strategy that meets its targets, from USD 800 to 22,000 a month. On moto with S3 versioning and Object Lock, the faulty job damages 5 of 10 files, an attempt to purge versions is denied, and all 5 are restored from earlier versions.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'Head of Data'],
    'outcomes': ['A review against the pillars.', 'DR tiers per workload.', 'A tested recovery runbook.'],
    'concepts': {
        'simple': ul(
            '<strong>Well-Architected Framework</strong>: six pillars (operational excellence, security, reliability, performance efficiency, cost optimisation, sustainability) with review questions; lenses add domain detail, such as the Data Analytics Lens.',
            '<strong>High availability</strong>: staying up through component and Availability Zone failures, usually with Multi-AZ designs.',
            '<strong>Disaster recovery</strong>: getting back after a larger event (Region loss, corruption, deletion) within an RTO, losing at most the RPO.',
            '<strong>S3 versioning</strong>: keeps earlier versions when objects are overwritten or deleted.',
            '<strong>Object Lock</strong>: makes versions undeletable for a retention period.'),
        'intermediate': '''
<p><strong>Availability arithmetic.</strong> Components in series multiply: three parts at 99.99%, 99.5% and 99.5% give about 98.99%. Copies in parallel fail only together: two 99.5% nodes give 99.9975% if failures are independent. Improve the weakest link first: in the lab, doubling the nodes but keeping one database only halves downtime; making the database Multi-AZ too cuts it to about 79 minutes a year. Real failures are often correlated (a bad deployment hits every copy), so treat these figures as upper bounds.</p>
<p><strong>DR strategies.</strong> Backup and restore (hours to a day), pilot light (core data replicated, compute started on demand), warm standby (a scaled-down copy running), and multi-site active/active (near-zero RTO and RPO). Cost rises with each step, so tier workloads: in the lab the archive gets backup and restore, the warehouse pilot light, fraud scoring warm standby, and only the claims API active/active.</p>''',
        'advanced': '''
<p><strong>Logical failures are the common disaster.</strong> Replication copies corruption and deletions faithfully. Versioning keeps earlier versions; recovery means finding, for each damaged key, the newest version written before or by something other than the bad job. The lab tags writes with the job name in object metadata, which makes this exact. Without such markers, you fall back on timestamps and lineage.</p>
<p><strong>Object Lock modes.</strong> Governance mode lets specially permitted users shorten or remove retention; compliance mode lets nobody, including the root user, delete a locked version until retention ends. In the lab, compliance mode denies both permanent deletes. Use compliance mode for regulated records and ransomware protection, and set retention carefully because it cannot be undone.</p>
<p><strong>AWS Backup.</strong> Central backup plans for databases, file systems and S3, with vault lock and copies to another account and Region so a compromised workload account cannot delete its own backups.</p>''',
        'architect': '''
<p><strong>Tier by business impact.</strong> Agree RTO and RPO per workload with its owner, price the strategies, and record the decision. Not everything deserves active/active.</p>
<p><strong>Test recovery, not backups.</strong> Game days restore a table from versions, rebuild a warehouse from the lake, fail over a stream consumer, and time it against the RTO. AWS Fault Injection Service can inject failures in controlled experiments. An untested backup is a hope.</p>
<p><strong>Use the review.</strong> A Well-Architected review with the Data Analytics Lens produces a list of high and medium risks per pillar; turn them into a backlog with owners and dates, and repeat the review yearly or after big changes.</p>
<p><strong>Recovery data is data.</strong> Record which job wrote each object or partition (metadata, table history in Iceberg or Delta, lineage), so recovery can be precise rather than a blunt restore to midnight.</p>''',
    },
    'diagrams': [
        {'id': 'avail', 'title': 'Fix the weakest link',
         'caption': 'From the lab: assumed availabilities, independent failures.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="av-t av-d" class="dg">
<title id="av-t">Downtime a year by design</title>
<desc id="av-d">One node and one database: about 5,295 minutes down a year. Two nodes in two Availability Zones with one database: about 2,693 minutes. Two nodes and a Multi-AZ database: about 79 minutes.</desc>
<g class="dg-mut"><text x="10" y="34">one node, one DB</text><text x="10" y="80">two nodes, one DB</text><text x="10" y="126">two nodes, Multi-AZ DB</text></g>
<rect class="dg-warn" x="190" y="20" width="380" height="22" rx="2"/><rect class="dg-warn" x="190" y="66" width="193" height="22" rx="2"/><rect class="dg-acc" x="190" y="112" width="6" height="22" rx="2"/>
<g class="dg-txt"><text x="578" y="36">5,295</text><text x="391" y="82">2,693</text><text x="204" y="128">79 minutes a year</text></g>
<text class="dg-mut" x="10" y="160">the single database was the weakest link</text></svg>'''},
        {'id': 'tiers', 'title': 'DR strategy by workload',
         'caption': 'From the lab: cheapest strategy meeting each RTO and RPO; illustrative monthly cost.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="dr-t dr-d" class="dg">
<title id="dr-t">DR tiers</title>
<desc id="dr-d">The raw lake archive uses backup and restore at 800 dollars a month. The claims warehouse uses pilot light at 2,500. Fraud scoring uses warm standby at 9,000. The claims API uses multi-site active/active at 22,000.</desc>
<rect class="dg-box" x="10" y="20" width="300" height="36" rx="6"/><rect class="dg-box" x="10" y="64" width="300" height="36" rx="6"/><rect class="dg-box" x="10" y="108" width="300" height="36" rx="6"/><rect class="dg-warn" x="10" y="152" width="300" height="36" rx="6"/>
<g class="dg-txt"><text x="20" y="43">raw lake archive (RTO 48 h)</text><text x="20" y="87">claims warehouse (RTO 4 h)</text><text x="20" y="131">fraud scoring (RTO 1 h)</text><text x="20" y="175">claims API (RTO 5 min)</text>
<text x="330" y="43">backup and restore · +800</text><text x="330" y="87">pilot light · +2,500</text><text x="330" y="131">warm standby · +9,000</text><text x="330" y="175">active/active · +22,000</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Compute availability, tier workloads into DR strategies, and recover from a faulty job with S3 versioning and Object Lock on moto.',
        'setup': '<p>Python 3.10 or later and <code>pip install "moto[s3]==5.2.7" boto3</code>. No AWS account is used. Availabilities and costs are assumptions for practice. moto enforces Object Lock on version deletes; it also rejects copy-in-place under Object Lock, so the lab restores by reading the version and writing it back.</p>',
        'steps': [
            '<strong>Run</strong> <code>python resilience_lab.py</code>. Which single change gave the biggest gain in part 1, and why?',
            '<strong>Add</strong> a correlated failure: 0.1% of the time both nodes fail together. Recompute.',
            '<strong>Add</strong> a workload with RTO 30 minutes and RPO 15 minutes. Which strategy, and could you change its targets to save money?',
            '<strong>Change</strong> the bad job to overwrite with valid-looking but wrong data. How does the metadata marker help recovery?',
            '<strong>Switch</strong> Object Lock to governance mode and explain who could still delete versions.',
            '<strong>Write</strong> a game-day plan: what you break, what you measure, and the pass criteria.',
        ],
        'code': [
            tested('resilience.py: availability, DR choice, recovery', 'aws_resilience/resilience.py'),
            tested('aws_local.py: boto3 against moto', 'aws_resilience/aws_local.py'),
            tested('resilience_lab.py', 'aws_resilience/resilience_lab.py', 'aws_resilience/resilience_lab'),
            tested('test_resilience.py', 'aws_resilience/test_resilience.py'),
        ],
        'verify': ul('About 5,295, 2,693 and 79 minutes of downtime a year.', 'Four workloads, four different strategies.', '5 of 10 files damaged; 2 permanent deletes denied.', 'All 5 restored; none still damaged.'),
        'extend': ul('Add S3 replication to a second bucket and show that it copies the damage too.', 'Model restore time from data size and throughput, and compare with each RTO.'),
    },
    'scenarios': [
        {'id': 'sc-cleanup', 'title': 'The clean-up job that cleaned too much', 'industry': 'Insurance', 'kind': 'Logical failure', 'context': 'A new clean-up job ran against the raw bucket.', 'architecture': 'S3 raw zone with replication.', 'volume': 'Five daily files.',
         'problem': 'Three files truncated, two deleted; the replica copied the damage.', 'symptoms': ul('Empty partitions downstream.'), 'impact': 'Reports missing five days.',
         'investigation': ol('Listed versions and delete markers.'), 'root_cause': 'Bad job; replication is not backup.', 'mitigation': 'Paused the job.',
         'solution': 'Versioning with Object Lock; jobs mark their writes; a restore script picks the newest good version; game days test it.',
         'steps': ol('Enable versioning and lock.', 'Mark writes.', 'Script and rehearse restore.'), 'code': snippet('Restore loop', '''for key, _ in damaged(s3):
    for v in versions_newest_first(key):
        if written_by(v) != "cleanup-v2" and v["Size"] > 0:
            restore(key, v); break''', 'python'),
         'alternatives': ul('Table formats with time travel (Iceberg, Delta).'), 'tradeoffs': 'Storage for old versions.', 'validation': 'All damaged keys restored.', 'monitoring': 'Delete and overwrite rates.',
         'interview': '"Replication copies mistakes; versions undo them."'},
        {'id': 'sc-tier', 'title': 'Active/active for everything', 'industry': 'Insurance', 'kind': 'DR tiers', 'context': 'One DR design applied to every workload.', 'architecture': 'Two Regions running full copies.', 'volume': 'Four workloads.',
         'problem': 'High cost with little benefit for most workloads.', 'symptoms': ul('Idle standby capacity.'), 'impact': 'Spend without value.',
         'investigation': ol('Asked owners for real RTO and RPO.'), 'root_cause': 'No tiering.', 'mitigation': 'None.',
         'solution': 'Cheapest strategy meeting agreed targets per workload; reviewed yearly.',
         'steps': ol('Agree targets.', 'Price strategies.', 'Record decisions.'), 'code': snippet('Choice', '''ok = [s for s in STRATEGIES if s.rto <= need.rto and s.rpo <= need.rpo]
choice = min(ok, key=cost)''', 'python'),
         'alternatives': ul('Shared pilot-light infrastructure.'), 'tradeoffs': 'Slower recovery for lower tiers.', 'validation': 'Owner sign-off.', 'monitoring': 'Game-day results.',
         'interview': '"Tier DR by business impact."'},
        {'id': 'sc-ransom', 'title': 'Ransomware in a workload account', 'industry': 'Healthcare', 'kind': 'Security and recovery', 'context': 'Stolen credentials deleted objects and backups in one account.', 'architecture': 'Backups in the same account.', 'volume': 'Illustrative.',
         'problem': 'Backups deleted along with data.', 'symptoms': ul('Mass deletes in CloudTrail.'), 'impact': 'Long outage.',
         'investigation': ol('Traced credentials.'), 'root_cause': 'Backups not isolated.', 'mitigation': 'Rebuilt from partner copies.',
         'solution': 'AWS Backup vault lock; cross-account, cross-Region copies; Object Lock compliance mode on critical buckets.',
         'steps': ol('Isolate backups.', 'Lock vaults.', 'Rehearse.'), 'code': snippet('Principle', '''backups live where the workload's credentials cannot delete them''', 'text'),
         'alternatives': ul('Offline copies.'), 'tradeoffs': 'Cost and retention commitments.', 'validation': 'Deletion attempts denied.', 'monitoring': 'Backup job and vault alerts.',
         'interview': '"Backups the attacker can delete are not backups."'},
    ],
    'questions': [
        Q(1, 'E', 'pillars', 'Conceptual', 'Name the six Well-Architected pillars.', 'Six.', 'Operational excellence, security, reliability, performance efficiency, cost optimisation, sustainability.', 'Review structure.', 'Lenses.', 'Forgetting sustainability.', 'Six pillars.'),
        Q(2, 'E', 'rto', 'Multiple choice', 'What does RPO measure?', 'Data.', 'The maximum data loss, as time, you accept.', 'Targets.', 'RTO is time to recover.', 'Mixing them up.', 'Data loss window.', '#concepts',
          options=['Maximum acceptable data loss', 'Time to recover', 'Uptime percentage', 'Backup size'], answer=0),
        Q(3, 'E', 'series', 'Conceptual', 'Two components at 99.9% in series: availability?', 'Multiply.', 'About 99.8%.', 'Series lowers availability.', 'Parallel raises it.', 'Adding percentages.', '99.8%.'),
        Q(4, 'E', 'lock', 'Conceptual', 'What does Object Lock compliance mode prevent?', 'Deletes.', 'Deletion or overwrite of locked versions by anyone until retention ends.', 'Immutability.', 'Governance mode.', 'Assuming admins can bypass.', 'Any deletion.'),
        Q(5, 'I', 'parallel', 'Scenario', 'Two independent 99.5% nodes in parallel, then a 99.5% database in series. Availability?', 'Combine.', '(1 − 0.005²) × 0.995 ≈ 99.50%: the database dominates.', 'Weakest link.', 'Multi-AZ database.', 'Doubling only nodes.', 'About 99.50%.', '#lab'),
        Q(6, 'I', 'coding', 'Coding', 'Write the function that picks the cheapest DR strategy meeting RTO and RPO.', 'Filter and min.', "def choose(rto, rpo):\n    ok = [s for s in STRATEGIES if s[1] <= rto and s[2] <= rpo]\n    return min(ok, key=lambda s: s[3]) if ok else None", 'Tiering.', 'Weighted scoring.', 'One strategy for all.', 'Cheapest that meets.', '#lab',
          output='claims warehouse -> pilot light.'),
        Q(7, 'I', 'replica', 'Scenario', 'Why is cross-Region replication not a backup?', 'Copies everything.', 'It replicates deletes (with settings) and overwrites; corruption arrives in the replica too. You need versions or point-in-time copies.', 'Logical failures.', 'Delete marker replication settings.', 'Trusting replicas.', 'It copies mistakes.', '#scenarios'),
        Q(8, 'I', 'restore', 'Debugging', 'A restore script picked the newest version and restored the truncated file again. What was wrong?', 'Wrong version.', 'The newest version was the bad one; pick the newest version not written by the bad job (or before the incident).', 'Precise recovery.', 'Timestamp cut-off.', 'Restoring latest.', 'Skip bad versions.', '#lab'),
        Q(9, 'A', 'correlated', 'Scenario', 'Why might real availability be lower than the parallel formula says?', 'Correlation.', 'Copies share failure causes: deployments, configuration, dependencies, Regions. Independence is an assumption.', 'Diversity.', 'Staged deployments.', 'Trusting the maths.', 'Correlated failures.', '#concepts'),
        Q(10, 'A', 'backup', 'Architecture design', 'Design backups that survive a compromised account.', 'Isolation.', 'AWS Backup with vault lock; copies to a separate account and Region; Object Lock on critical buckets; least-privilege backup roles.', 'Separation.', 'Offline copies.', 'Same-account backups.', 'Isolated, locked.', '#scenarios'),
        Q(11, 'A', 'gameday', 'Scenario', 'What makes a good game day?', 'Real recovery.', 'A realistic failure, a timed restore against RTO and RPO, observers, a written result and follow-up actions.', 'Evidence.', 'Fault Injection Service.', 'Tabletop only.', 'Timed real restores.', '#concepts'),
        Q(12, 'A', 'lens', 'Technology selection', 'Which Well-Architected lens fits a data platform review?', 'Domain.', 'The Data Analytics Lens (alongside the core framework).', 'Domain questions.', 'Serverless lens for Lambda-heavy parts.', 'Core only.', 'Data Analytics Lens.', '#concepts'),
        Q(13, 'X', 'tiers', 'Open-ended', 'How do you agree RTO and RPO with business owners?', 'Impact.', 'Quantify impact over time of outage and data loss, show costs of each strategy, let owners choose, and record it.', 'Owned decisions.', 'Default tiers.', 'Engineers deciding alone.', 'Impact versus cost.', '#lab'),
        Q(14, 'X', 'timetravel', 'Open-ended', 'S3 versioning or table-format time travel for recovery?', 'Granularity.', 'Table formats (Iceberg, Delta) roll back whole tables consistently to a snapshot; S3 versions work per object. Use both: table history for tables, versions and locks as a backstop.', 'Layered recovery.', 'Snapshots in warehouses.', 'Per-file restores of tables.', 'Both, layered.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design resilience for Calder Mutual.', 'Complete.', 'Multi-AZ for services; DR tiers per workload; versioning, Object Lock and isolated backups; write markers for recovery; yearly Well-Architected reviews; quarterly game days with timed restores.', 'End to end.', 'One DR design.', 'Untested backups.', 'Tiered, isolated, tested.', '#lab'),
    ],
    'mistakes': [
        M('Replication as backup', 'Looks safe.', 'Corruption copied.', 'Versions and isolated backups.', 'None.'),
        M('One DR tier for all', 'Simple.', 'Overspend or under-protection.', 'Tier by impact.', 'Tiny estates.'),
        M('Untested restores', 'Backups ran.', 'Failed recovery.', 'Game days.', 'None.'),
        M('Improving the wrong component', 'Easy wins.', 'Little gain.', 'Weakest link first.', 'None.')],
    'decision': {'intro': 'Which strategy for which target?', 'rows': [
        ('RTO hours to a day', 'Backup and restore', 'Cheapest.'),
        ('RTO hours, RPO minutes', 'Pilot light', 'Core data live.'),
        ('RTO under an hour', 'Warm standby', 'Scaled-down copy.'),
        ('RTO near zero', 'Multi-site active/active', 'Highest cost.'),
        ('Deletion and corruption', 'Versioning, Object Lock, isolated backups', 'Logical recovery.')]},
    'assessment': {
        'quiz': [
            Z('Base', 'Downtime a year with one node and one database?', ['About 5,295 min', 'About 79 min', 'About 2,693 min', 'Zero'], 'From the lab.'),
            Z('Best', 'Which change mattered most?', ['Multi-AZ database', 'Second node', 'Faster storage', 'More logs'], 'Weakest link.'),
            Z('Ware', 'DR strategy for the claims warehouse?', ['Pilot light', 'Active/active', 'Backup and restore', 'Warm standby'], 'RTO 4 h, RPO 1 h.'),
            Z('Dmg', 'Files damaged by the bad job?', ['5', '10', '3', '2'], '3 truncated, 2 deleted.'),
            Z('Lock', 'Permanent deletes denied by Object Lock?', ['2', '0', '5', '1'], 'Compliance mode.'),
            Z('Rest', 'Files restored?', ['5', '3', '0', '10'], 'All damaged keys.')],
        'assignment': '<p>For a platform you know, list workloads with agreed RTO and RPO, choose and price a DR strategy for each, compute availability for one service with stated assumptions, and implement and test (on moto) a recovery script for a faulty job, with Object Lock protecting the versions.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: tiers 3, availability 2, recovery and tests 4, game-day plan 1. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Six pillars plus lenses.', 'Series multiplies; parallel fails together.', 'Fix the weakest link.', 'Tier DR by RTO and RPO.', 'Versions and locks undo logical failures.', 'Test restores.'],
        'terms': [('RTO', 'Recovery time objective.'), ('RPO', 'Recovery point objective.'), ('Pilot light', 'Core data live, compute on demand.'), ('Warm standby', 'Scaled-down running copy.'), ('Compliance mode', 'Object Lock that nobody can override.')],
        'configs': [('ObjectLockEnabledForBucket', 'S3 create_bucket', 'Lock-ready bucket'), ('DefaultRetention', 'Object Lock', 'Mode and days'), ('Vault Lock', 'AWS Backup', 'Immutable backups')],
        'practices': ['Mark writes with job ids.', 'Isolate backups by account.', 'Quarterly game days.', 'Yearly Well-Architected review.'],
        'talking': ['Replication copies mistakes; versions undo them.', 'Tier DR by business impact.', 'Backups the attacker can delete are not backups.']},
    'references': [
        {'title': 'AWS Well-Architected Framework', 'url': 'https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html', 'version': 'current', 'note': 'Six pillars.'},
        {'title': 'Data Analytics Lens', 'url': 'https://docs.aws.amazon.com/wellarchitected/latest/analytics-lens/analytics-lens.html', 'version': 'current', 'note': 'Data platform questions.'},
        {'title': 'Disaster recovery of workloads on AWS (whitepaper)', 'url': 'https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-workloads-on-aws.html', 'version': 'current', 'note': 'DR strategies.'},
        {'title': 'Amazon S3 Object Lock', 'url': 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html', 'version': 'current', 'note': 'Governance and compliance modes.'},
        {'title': 'AWS Backup: vault lock', 'url': 'https://docs.aws.amazon.com/aws-backup/latest/devguide/vault-lock.html', 'version': 'current', 'note': 'Immutable backups.'},
        {'title': 'AWS Fault Injection Service', 'url': 'https://docs.aws.amazon.com/fis/latest/userguide/what-is.html', 'version': 'current', 'note': 'Controlled experiments.'}],
}
