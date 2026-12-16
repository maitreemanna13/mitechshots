"""Chapter: Multi-region architecture, RTO, RPO and disaster recovery (Module 10).

Original explanations, examples and diagrams. Tested code: tools/course_code/dr. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'multi-region-dr',
    'title': 'Multi-Region Architecture, RTO, RPO and Disaster Recovery',
    'description': 'Choosing a recovery strategy per data tier by RPO, RTO and cost, and recovering a replicated table '
                   'to a consistent version after failover.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-16', 'reviewed': '2026-12-16',
    'versions': 'Python 3.10 (standard library). Strategy timings, lags and costs are labelled assumptions.',
    'lab_minutes': 45,
    'prerequisites': ['SLAs, SLOs and SLIs (this module).', 'Scalability, elasticity and high availability (this module).',
                      'Delta Lake or Iceberg internals (Module 7).'],
    'objectives': [
        'Define RPO and RTO and derive them from the steps of a recovery, not from a strategy name.',
        'Compare backup and restore, pilot light, warm standby and active-active by RPO, RTO and standing cost.',
        'Assign a recovery strategy per data tier instead of one for the whole platform.',
        'Explain why object-level replication can leave a table log pointing at missing files, and recover to a consistent version.',
        'Plan replay from the source, failback and drills as part of the design.',
    ],
    'why': '<p>Calder Mutual replicated its lakehouse bucket to a second region and called it disaster recovery. In the first drill, the secondary tables listed the latest version but queries failed with missing files, the streaming job restarted from an offset beyond the data it had, and the runbook named a catalog that existed only in the primary region. Replication had been running for a year; recovery had never been tried.</p>'
           '<p>The lab works the problem in two parts. First, a strategy calculator derives worst-case RPO and RTO from the steps of each recovery and picks the cheapest strategy that meets each tier\'s targets. Second, a replication simulation fails the primary at 3,600 seconds: the secondary log reaches version 59, but 8 versions reference 18 data files that have not arrived. The last consistent version is 51, an achieved RPO of 540 seconds, and 8,000 events must be replayed from the source.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'Data Engineer', 'SRE'],
    'outcomes': ['A recovery strategy per tier, justified by numbers.', 'A method to find a consistent recovery point.', 'A drill and failback plan.'],
    'concepts': {
        'simple': ul(
            '<strong>RPO</strong> (recovery point objective): how much recent data you can afford to lose, measured in time.',
            '<strong>RTO</strong> (recovery time objective): how long the service may be down before it is restored.',
            '<strong>Region</strong>: a separate geographic location with its own zones; a region failure is rarer than a zone failure but takes everything in it.',
            '<strong>Failover</strong>: moving work to the secondary region. <strong>Failback</strong>: moving it back.',
            '<strong>Drill</strong>: a planned, real failover to prove the plan works.'),
        'intermediate': '''
<p><strong>Derive RTO from steps.</strong> RTO = detect + decide + provision compute + restore data + promote and repoint + move clients. In the lab, backup and restore spends 720 of its 840 minutes restoring 60 TB at an assumed 5 TB/h; pilot light needs 90 minutes because compute must be created; warm standby 40; active-active about 5. Change any step and the RTO changes, whatever the strategy is called.</p>
<p><strong>RPO is the staleness of the copy.</strong> A daily backup has a worst-case RPO of 24 hours. Asynchronous replication has an RPO equal to its lag at the moment of failure, which varies; measure it as a distribution, not a single number. Synchronous replication across regions gives near-zero RPO but adds the round-trip time to every write, which is why it is rare for data platforms.</p>
<p><strong>Four strategies.</strong> Backup and restore (cheapest, slowest), pilot light (data replicated, compute off), warm standby (scaled-down copy running), active-active (both regions serve). Standing cost in the lab runs from 5% to 100% of the primary.</p>''',
        'advanced': '''
<p><strong>Tables are more than files.</strong> Delta Lake and Iceberg commit by writing data files and then a log or metadata entry that names them. Bucket replication copies objects independently and does not promise to keep their order, and small log files often arrive before large data files. In the lab, a reader in the secondary sees version 59, but versions 52 to 59 reference 18 missing files: queries fail or, worse, a job writes on top of a broken table.</p>
<p><strong>Recover to a consistent version.</strong> The consistent version is the highest one where the log is contiguous and every referenced file is present: 51 in the lab. Roll the secondary table back to it (Delta <code>RESTORE</code>, Iceberg snapshot rollback) before anything reads or writes. Alternatives that avoid the problem: replicate the log only after its files arrive (the lab\'s ordered mode), or copy tables at a version, for example with Databricks\' incremental <code>DEEP CLONE</code>.</p>
<p><strong>Replay closes the gap.</strong> Data after the consistent version is lost from the table, not from the world, if the source still has it. Restart the stream at the offset recorded with version 51 (52,000 in the lab) and replay 8,000 events. That needs source retention longer than the achieved RPO and an idempotent sink. With 5 minutes of retention the events are lost; with 60 minutes they are not.</p>
<p><strong>Streaming checkpoints and offsets.</strong> A replicated checkpoint may claim progress beyond the replicated table. Prefer offsets stored in the table commit itself, so table and offset move together. Event-log mirroring tools such as Kafka MirrorMaker 2 translate consumer offsets between clusters because offsets differ; test that translation in drills.</p>''',
        'architect': '''
<p><strong>Tier the data, not the platform.</strong> Raw landing data that can be re-fetched may need only backups; gold reporting tolerates 15 minutes of loss and two hours of downtime; a claims API may need warm standby; fraud scoring may need active-active. One strategy for everything either overspends or under-protects.</p>
<p><strong>Everything the recovery needs must exist in the secondary.</strong> Catalog and metastore, identity and access policies, encryption keys, secrets, container images, orchestration code, runbooks, monitoring and DNS. A single-region key or catalog turns replicated data into unreadable data.</p>
<p><strong>Plan failback and divergence.</strong> After failover the secondary takes writes; when the primary returns, it holds commits the secondary never saw (52 to 59 in the lab). Decide in advance: discard and resync from the secondary, or reconcile them. Never let both regions write the same table unknowingly.</p>
<p><strong>Only drills give real numbers.</strong> Record detection, decision and each step in every drill, and replace the assumptions in the plan with measured values. Include regulators\' requirements on data location: replicating personal data to another country may not be allowed.</p>''',
    },
    'diagrams': [
        {'id': 'spectrum', 'title': 'Recovery strategies: RTO against standing cost',
         'caption': 'From the lab. Assumed step timings; worst-case RPO shown under each strategy.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="dr-t dr-d" class="dg">
<title id="dr-t">Recovery strategy spectrum</title>
<desc id="dr-d">Backup and restore: RTO 840 minutes, RPO 24 hours, standing cost 5 percent. Pilot light: RTO 90 minutes, RPO 15 minutes, cost 20 percent. Warm standby: RTO 40 minutes, RPO 5 minutes, cost 50 percent. Active-active: RTO 5 minutes, RPO 1 minute, cost 100 percent.</desc>
<g class="dg-mut"><text x="10" y="34">backup and restore</text><text x="10" y="78">pilot light</text><text x="10" y="122">warm standby</text><text x="10" y="166">active-active</text>
<text x="10" y="50">RPO 24 h</text><text x="10" y="94">RPO 15 min</text><text x="10" y="138">RPO 5 min</text><text x="10" y="182">RPO 1 min</text></g>
<rect class="dg-warn" x="160" y="22" width="420" height="18" rx="2"/><rect class="dg-box" x="160" y="66" width="45" height="18" rx="2"/><rect class="dg-box" x="160" y="110" width="20" height="18" rx="2"/><rect class="dg-acc" x="160" y="154" width="4" height="18" rx="2"/>
<g class="dg-txt"><text x="470" y="56">RTO 840 min · cost 5%</text><text x="214" y="80">RTO 90 min · cost 20%</text><text x="190" y="124">RTO 40 min · cost 50%</text><text x="172" y="168">RTO 5 min · cost 100%</text></g></svg>'''},
        {'id': 'consistent', 'title': 'What the secondary region holds when the primary fails',
         'caption': 'From the lab, failure at 3,600 s. Log entries arrive before their data files; the reader must roll back to the last consistent version.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="cv-t cv-d" class="dg">
<title id="cv-t">Consistent recovery point</title>
<desc id="cv-d">Versions 0 to 51 have their log entries and all data files in the secondary region. Versions 52 to 59 have log entries but 18 data files are missing. The consistent version is 51, 540 seconds before the failure. Events from offset 52,000 must be replayed from the source.</desc>
<rect class="dg-acc" x="20" y="60" width="380" height="40" rx="6"/><rect class="dg-warn" x="400" y="60" width="200" height="40" rx="6"/>
<line class="dg-line" x1="400" y1="40" x2="400" y2="130"/><line class="dg-line" x1="600" y1="40" x2="600" y2="130"/>
<g class="dg-txt"><text x="30" y="85">versions 0 to 51: log and all files present</text><text x="410" y="78">52 to 59: log present,</text><text x="410" y="94">18 files missing</text>
<text x="350" y="34">consistent v51</text><text x="560" y="34">failure</text></g>
<g class="dg-mut"><text x="410" y="150">achieved RPO 540 s</text><text x="410" y="168">replay 8,000 events from offset 52,000</text><text x="30" y="150">serve only after rolling back to v51</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Choose a recovery strategy per data tier from RPO, RTO and cost, then fail a replicated table over and recover it to a consistent version.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Strategy timings, replication lags and costs are assumptions; replace them with values measured in your own drills.</p>',
        'steps': [
            '<strong>Read</strong> <code>strategies.py</code>. Which step dominates the RTO of backup and restore?',
            '<strong>Run</strong> <code>python dr_lab.py</code>. Recompute the pilot light RTO by hand.',
            '<strong>Change</strong> the restore rate to 20 TB/h. Does backup and restore now meet any tier it did not before?',
            '<strong>Read</strong> <code>replication.py</code> and explain why the secondary log can name files that are not there.',
            '<strong>Fail</strong> the primary at 1,800 and 7,200 seconds. Does the achieved RPO stay under 15 minutes?',
            '<strong>Write</strong> a failover runbook for the gold tier: detection, decision owner, rollback to the consistent version, stream restart offset, client switch, and failback.',
        ],
        'code': [
            tested('strategies.py: RPO and RTO from recovery steps', 'dr/strategies.py'),
            tested('replication.py: object replication and the consistent version', 'dr/replication.py'),
            tested('dr_lab.py', 'dr/dr_lab.py', 'dr/dr_lab'),
            tested('test_dr.py', 'dr/test_dr.py'),
        ],
        'verify': ul('RTOs of 840, 90, 40 and 5 minutes.', 'Unordered replication: readable version 59, consistent version 51, 18 missing files.', 'Ordered replication: readable and consistent versions are both 51; no missing files.', 'Five minutes of source retention cannot cover a 540-second RPO.'),
        'extend': ul('Model replication lag as a distribution and report the 99th-percentile RPO.', 'Add failback: list the primary-only commits and generate a reconciliation report.'),
    },
    'scenarios': [
        {'id': 'sc-broken', 'title': 'The latest version cannot be read', 'industry': 'Insurance', 'kind': 'Table consistency', 'context': 'A lakehouse bucket was replicated to a second region with object replication.', 'architecture': 'Delta tables on object storage; bucket-level replication.', 'volume': 'About 2 TB/day of gold tables (illustrative).',
         'problem': 'After failover, queries on several tables failed with missing files.', 'symptoms': ul('File not found errors on the newest versions.', 'Older versions readable.'), 'impact': 'Reporting down for hours during the drill.',
         'investigation': ol('Listed files referenced by each recent log entry.', 'Compared with objects present in the secondary.'), 'root_cause': 'Log entries replicated before their data files; replication does not keep write order.', 'mitigation': 'Restored each table to its last fully present version.',
         'solution': 'A recovery script finds the consistent version per table and restores it before any job starts; critical tables are copied by incremental clone at a version.',
         'steps': ol('Find the consistent version.', 'Restore to it.', 'Replay from source.'), 'code': snippet('Roll back a Delta table (illustrative)', '''-- version found by the consistency check
RESTORE TABLE gold.claims TO VERSION AS OF 51;'''),
         'alternatives': ul('Clone-based copies at a version.', 'Ordered replication of the log.'), 'tradeoffs': 'Clones add a job and their own lag.', 'validation': 'Every drill reads every gold table.', 'monitoring': 'Replication lag and missing-file checks in the secondary.',
         'interview': '"Replicated files are not a replicated table until the log and files agree."'},
        {'id': 'sc-key', 'title': 'Data present, nothing can decrypt it', 'industry': 'Banking', 'kind': 'Regional dependency', 'context': 'Data was encrypted with a key that existed only in the primary region.', 'architecture': 'Encrypted object storage; managed key service.', 'volume': 'Illustrative.',
         'problem': 'In the secondary, reads were denied.', 'symptoms': ul('Access denied on decryption.'), 'impact': 'RTO missed by a day while keys were rearranged.',
         'investigation': ol('Listed every dependency of a read in the secondary.'), 'root_cause': 'Single-region encryption key and catalog.', 'mitigation': 'Re-encrypted copies with a secondary-region key.',
         'solution': 'A dependency checklist (keys, identity, catalog, secrets, images, DNS) is verified in every drill.',
         'steps': ol('List dependencies.', 'Provision them in both regions.', 'Drill.'), 'code': snippet('Dependency checklist', '''for each dependency in [catalog, keys, identity, secrets, images, orchestration, dns, monitoring]:
    assert exists_in(secondary_region, dependency)''', 'text'),
         'alternatives': ul('Multi-region keys where the provider supports them.'), 'tradeoffs': 'More to manage in two places.', 'validation': 'Drill reads succeed.', 'monitoring': 'Configuration drift between regions.',
         'interview': '"Disaster recovery fails on the dependency nobody listed."'},
        {'id': 'sc-offset', 'title': 'The stream skipped ahead', 'industry': 'Telematics', 'kind': 'Checkpoint mismatch', 'context': 'A streaming job\'s checkpoint and its output table were replicated separately.', 'architecture': 'Event log mirrored across regions; stream processor writing a table.', 'volume': 'Illustrative.',
         'problem': 'After failover the job resumed from an offset beyond the last consistent table version.', 'symptoms': ul('A gap in event times in the table.'), 'impact': 'Missing trips in billing.',
         'investigation': ol('Compared checkpoint offset with the offset stored in the table\'s last good commit.'), 'root_cause': 'Checkpoint replicated faster than table data.', 'mitigation': 'Restarted from the table\'s stored offset and replayed.',
         'solution': 'On failover the job always restarts from the offset recorded in the consistent table version, with an idempotent sink.',
         'steps': ol('Store offsets with commits.', 'Restart from the table.', 'Replay idempotently.'), 'code': snippet('Restart rule', '''restart_offset = offset_recorded_in(table, consistent_version) + 1
assert source_retention > now() - commit_time(consistent_version)''', 'text'),
         'alternatives': ul('Discard the checkpoint and backfill by event time.'), 'tradeoffs': 'Replay costs time.', 'validation': 'No event-time gaps after drills.', 'monitoring': 'Offset in table against source.',
         'interview': '"The table is the truth about progress, not the checkpoint copy."'},
    ],
    'questions': [
        Q(1, 'E', 'defs', 'Conceptual', 'Define RPO and RTO.', 'Data and time.', 'RPO is the maximum acceptable data loss measured in time; RTO is the maximum acceptable time to restore service.', 'They drive every recovery choice.', 'Business impact analysis.', 'Confusing them.', 'Loss versus downtime.'),
        Q(2, 'E', 'strategies', 'Multiple choice', 'Which strategy keeps data replicated but compute switched off in the secondary?', 'Smallest running footprint.', 'Pilot light.', 'Data ready, compute started on failover.', 'Warm standby runs reduced compute.', 'Mixing up pilot light and warm standby.', 'Data on, compute off.', '#concepts',
          options=['Pilot light', 'Warm standby', 'Active-active', 'Backup and restore'], answer=0),
        Q(3, 'E', 'rto', 'Conceptual', 'Why does backup and restore have such a long RTO in the lab?', 'Look at the steps.', 'Restoring 60 TB at 5 TB/h takes 720 of the 840 minutes; data must be copied back before anything serves.', 'Derive RTO from steps.', 'Faster restore paths.', 'Quoting a strategy\'s typical RTO.', 'Restore time dominates.', '#lab'),
        Q(4, 'E', 'async', 'Conceptual', 'What is the RPO of asynchronous replication?', 'Lag.', 'The replication lag at the moment of failure; it varies, so measure its distribution.', 'RPO is staleness.', 'Synchronous replication.', 'Assuming zero.', 'Lag at failure.'),
        Q(5, 'I', 'sql', 'SQL', 'Tables commits(version) and files(version, path, arrived boolean) describe a replicated table whose log entries are all present. Find the consistent version.', 'First version with a missing file.', 'SELECT COALESCE(\n  (SELECT MIN(version) FROM files WHERE NOT arrived) - 1,\n  (SELECT MAX(version) FROM commits)\n) AS consistent_version;', 'Roll back before serving.', 'Per-table checks in a script.', 'Taking the latest version.', 'Last version before the first gap.', '#lab',
          output='With versions 0 to 5 and missing files in 3 and 5: 2.'),
        Q(6, 'I', 'coding', 'Coding', 'Write rto_min(detect, provision, restore_tb, tb_per_h, promote, route) returning minutes.', 'Sum the steps.', 'def rto_min(detect, provision, restore_tb, tb_per_h, promote, route):\n    return detect + provision + restore_tb / tb_per_h * 60 + promote + route', 'RTO comes from steps.', 'Measured drill times.', 'Forgetting restore.', 'Add every step.', '#lab',
          output='(15, 60, 60, 5, 30, 15) gives 840.0.'),
        Q(7, 'I', 'order', 'Scenario', 'Why can a replicated lakehouse table fail to read after failover?', 'Ordering.', 'The log or metadata names data files; object replication copies objects independently and out of order, so log entries can arrive before their files.', 'Tables need consistency, not just copies.', 'Clone at a version.', 'Trusting bucket replication.', 'Log ahead of files.', '#concepts'),
        Q(8, 'I', 'tiers', 'Architecture design', 'Why choose a strategy per data tier?', 'Cost and need.', 'Tiers differ in RPO and RTO; re-fetchable raw data needs only backups, while a serving API may need warm standby. One strategy overspends or under-protects.', 'Spend where loss hurts.', 'Uniform active-active.', 'One plan for all.', 'Tier the data.', '#lab'),
        Q(9, 'A', 'replay', 'Scenario', 'After rolling back to the consistent version, how do you recover the missing data?', 'From the source.', 'Restart the stream at the offset stored with the consistent version and replay into an idempotent sink; source retention must exceed the achieved RPO.', 'Loss from the table is not loss from the world.', 'Backfill by event time.', 'Short source retention.', 'Replay from the stored offset.', '#lab'),
        Q(10, 'A', 'deps', 'Scenario', 'Data has replicated but the secondary cannot serve. What do you check?', 'Dependencies.', 'Catalog, keys, identity and access, secrets, images, orchestration, DNS and monitoring must all exist in the secondary.', 'Recovery needs more than data.', 'Infrastructure as code for both regions.', 'Replicating only data.', 'List every dependency.', '#scenarios'),
        Q(11, 'A', 'failback', 'Architecture design', 'What must a failback plan decide?', 'Divergence.', 'How to treat primary-only commits after the consistent version: discard and resync from the secondary or reconcile them; and when and how clients move back.', 'Avoid two truths.', 'Stay in the secondary.', 'Failing back blindly.', 'Resolve divergence first.', '#concepts'),
        Q(12, 'A', 'sync', 'Conceptual', 'Why is synchronous cross-region replication rare for data platforms?', 'Latency.', 'Every write waits for a round trip to the other region, which limits throughput and latency; most data platforms accept a small RPO instead.', 'Physics sets the cost.', 'Synchronous within a region.', 'Assuming it is free.', 'Round trip on every write.', '#concepts'),
        Q(13, 'X', 'residency', 'Open-ended', 'How does data residency affect multi-region design?', 'Law.', 'Replicating personal data to another jurisdiction may be forbidden; choose secondary regions within allowed locations, or replicate only permitted data and rebuild the rest.', 'Recovery must stay lawful.', 'Same-country regions.', 'Ignoring location rules.', 'Check where data may go.', '#concepts'),
        Q(14, 'X', 'drills', 'Open-ended', 'What should a disaster recovery drill measure?', 'Every step.', 'Detection and decision time, each recovery step, achieved RPO per table, data correctness checks, and client switch time; compare with targets and update the plan.', 'Only drills give real numbers.', 'Tabletop exercises.', 'Drills that skip reads.', 'Measure and update.', '#concepts'),
        Q(15, 'X', 'design', 'Architecture design', 'Design disaster recovery for the 10 TB-a-day platform.', 'Tiers and steps.', 'Tier the data with RPO and RTO; pick the cheapest strategy per tier; replicate tables consistently (clone at version or ordered); keep source retention above RPO; duplicate all dependencies; script failover, rollback and replay; plan failback; drill quarterly.', 'A plan you can run.', 'Single-region with backups.', 'Replication without drills.', 'Tier, replicate, script, drill.', '#lab'),
    ],
    'mistakes': [
        M('Calling replication disaster recovery', 'Data is copied.', 'Untested recovery fails.', 'Drill end to end.', 'None.'),
        M('Serving the latest replicated version', 'It looks newest.', 'Missing-file errors.', 'Roll back to the consistent version.', 'Ordered or clone-based copies.'),
        M('One strategy for all data', 'Simple.', 'Overspend or under-protect.', 'Tier the data.', 'Very small platforms.'),
        M('Single-region dependencies', 'Not data, so forgotten.', 'Secondary cannot read.', 'Dependency checklist.', 'None.')],
    'decision': {'intro': 'Which strategy for which targets? (lab assumptions)', 'rows': [
        ('RPO hours, RTO a day', 'Backup and restore', 'Cheapest; restore dominates.'),
        ('RPO 15 min, RTO 2 h', 'Pilot light', 'Data ready, compute on demand.'),
        ('RPO 5 min, RTO 1 h', 'Warm standby', 'Reduced copy running.'),
        ('RPO about 1 min, RTO minutes', 'Active-active', 'Both regions serve; highest cost.'),
        ('RPO under a second', 'Redesign', 'Synchronous writes or accept loss.')]},
    'assessment': {
        'quiz': [
            Z('RTO', 'Pilot light RTO in the lab?', ['90 minutes', '40 minutes', '840 minutes', '5 minutes'], '15 + 45 + 20 + 10.'),
            Z('Tier', 'Cheapest strategy for RPO 5 min, RTO 60 min?', ['Warm standby', 'Pilot light', 'Active-active', 'Backup and restore'], 'Pilot light RPO is 15.'),
            Z('Read', 'Latest readable version after unordered replication?', ['59', '51', '50', '0'], 'Log arrived first.'),
            Z('Cons', 'Consistent version?', ['51', '59', '52', '50'], 'Last with all files.'),
            Z('RPO', 'Achieved RPO?', ['540 s', '600 s', '0 s', '3,600 s'], '3,600 − 3,060.'),
            Z('Ret', 'Which source retention cannot cover the gap?', ['5 minutes', '60 minutes', '24 hours', 'All can'], '300 s < 540 s.')],
        'assignment': '<p>For a platform you know, tier its data by RPO and RTO, choose and justify a strategy per tier with the lab calculator, list every regional dependency, and write the failover and failback runbook for one table, including how to find the consistent version and where to restart the stream.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: tiers and strategies 4, dependencies 2, runbook 4. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['RPO: data loss in time. RTO: downtime.', 'Derive RTO from steps.', 'Tier the data.', 'Recover tables to a consistent version.', 'Replay from source; retention must exceed RPO.', 'Drill and measure.'],
        'terms': [('RPO', 'Acceptable data loss, in time.'), ('RTO', 'Acceptable time to restore.'), ('Pilot light', 'Data replicated, compute off.'), ('Warm standby', 'Reduced copy running.'), ('Failback', 'Returning to the primary.'), ('Consistent version', 'Latest version whose log and files are all present.')],
        'configs': [('replication lag', 'monitoring', 'Achieved RPO'), ('source retention', 'event log', 'Longer than RPO'), ('DNS TTL', 'routing', 'Part of RTO')],
        'practices': ['Store stream offsets with table commits.', 'Provision dependencies in both regions as code.', 'Drill at least quarterly.'],
        'talking': ['Replicated files are not a replicated table.', 'Disaster recovery fails on the dependency nobody listed.', 'Only drills give real numbers.']},
    'references': [
        {'title': 'AWS whitepaper: disaster recovery of workloads on AWS', 'url': 'https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html', 'version': 'current', 'note': 'Backup and restore, pilot light, warm standby, multi-site.'},
        {'title': 'Amazon S3 replication', 'url': 'https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication.html', 'version': 'current', 'note': 'Object replication and Replication Time Control.'},
        {'title': 'Databricks: disaster recovery', 'url': 'https://docs.databricks.com/en/admin/disaster-recovery.html', 'version': 'current', 'note': 'Recovery planning for Databricks workloads.'},
        {'title': 'Delta Lake: table utility commands (RESTORE, CLONE)', 'url': 'https://docs.delta.io/latest/delta-utility.html', 'version': 'latest', 'note': 'Restore to a version; clone tables.'},
        {'title': 'Apache Kafka: geo-replication (MirrorMaker 2)', 'url': 'https://kafka.apache.org/documentation/#georeplication', 'version': 'current', 'note': 'Cross-cluster mirroring and offset translation.'},
        {'title': 'Google SRE book: data integrity', 'url': 'https://sre.google/sre-book/data-integrity/', 'version': 'online edition', 'note': 'Recovery, not backup, is the goal.'}],
}
