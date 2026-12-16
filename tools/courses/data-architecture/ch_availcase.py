"""Chapter: Case study, designing an available data platform (Module 9).

Original explanations, examples and diagrams. Tested code: tools/course_code/avail_case. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'available-platform-case-study',
    'title': 'Case Study: Designing a Highly Available Claims Platform',
    'description': 'Bringing the module together: availability arithmetic, error budgets, recovery objectives and '
                   'failure walkthroughs for a claims platform design.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 (standard library). All availability figures are labelled assumptions.',
    'lab_minutes': 45,
    'prerequisites': ['The earlier chapters of this module.'],
    'objectives': [
        'Combine component availabilities in series and in parallel, stating assumptions.',
        'Set a service level objective and manage its error budget.',
        'Choose recovery strategies from recovery point and recovery time objectives.',
        'Walk through zone loss, region loss, bad deploys and bad data for a design.',
        'Present an availability design with its trade-offs.',
    ],
    'why': '<p>Calder Mutual wants claims intake to stay up through a zone failure, lose no acknowledged claim, and recover from a bad data change within an hour. Each earlier chapter covered one piece: replication, consensus, transactions, storage, recovery. This chapter assembles them into a design and tests it with numbers and walkthroughs.</p>'
           '<p>The lab uses labelled, assumed component availabilities. A path with one API instance and one database node comes to about 268 minutes of downtime per 30 days; three API instances and two database nodes bring it to about 9. Putting a single broker in the request path pushes it back to about 225 minutes, which is why events are published from an outbox instead. A 99.9% objective allows 43.2 minutes per 30 days, and three ordinary incidents use all but 4.2 of them.</p>',
    'roles': ['Data Architect', 'Platform Engineer', 'Data Engineer'],
    'outcomes': ['A design review method.', 'Availability and recovery numbers you can explain.', 'A failure walkthrough habit.'],
    'concepts': {
        'simple': ul(
            '<strong>Availability</strong>: the share of time (or requests) a service works as promised.',
            '<strong>SLO</strong>: service level objective, the target, such as 99.9% of minutes in 30 days.',
            '<strong>Error budget</strong>: the failure the SLO allows: 43.2 minutes per 30 days at 99.9%.',
            '<strong>RPO</strong>: recovery point objective, the most data you may lose, measured in time.',
            '<strong>RTO</strong>: recovery time objective, how long restoring service may take.'),
        'intermediate': '''
<p><strong>Series and parallel.</strong> If a request needs every part, multiply their availabilities: more parts in series always means less availability. If any one of n copies is enough, unavailability multiplies: 1 - (1 - a)<sup>n</sup>. With the lab\'s assumed numbers, three API instances at 99.5% each give about 99.99999%, and two database nodes at 99.9% give 99.9999%. The parts that remain single (here the load balancer and object storage, each assumed 99.99%) then set the ceiling.</p>
<p><strong>The maths assumes independence.</strong> Copies in one zone share power and network; copies running the same release share its bugs; everything shares DNS and configuration. Correlated failures are why real availability is lower than the arithmetic. Spread copies across zones, deploy gradually and treat shared dependencies as single parts.</p>
<p><strong>Keep things off the request path.</strong> A broker that the API must reach synchronously joins the series chain (about 225 minutes of downtime per 30 days in the lab). Writing the claim and an outbox row in one transaction, then publishing asynchronously, means a broker outage delays events but does not stop intake.</p>''',
        'advanced': '''
<p><strong>Error budgets guide decisions.</strong> At 99.9% over 30 days there are 43.2 minutes of allowed failure. In the lab a bad deploy (18 minutes), a zone network fault (12) and a slow-query episode (9) leave 4.2 minutes. A common policy: while budget remains, ship normally; when it runs out, pause risky changes and spend effort on reliability. The burn rate, the speed at which the budget is used up, drives alerts.</p>
<p><strong>Recovery objectives pick the mechanism.</strong> Nightly backups mean up to a day of lost data; adding log shipping every 5 minutes cuts that to 5 minutes; an asynchronous replica in another zone loses at most its lag; a synchronous replica loses nothing acknowledged but adds write latency and needs a healthy peer. In the lab table the assumed restore times run from 4 hours down to 2 minutes.</p>
<p><strong>Replication is not backup.</strong> A bad <code>DELETE</code> or a corrupting job is replicated faithfully. You also need point-in-time recovery (base backups plus archived log) or table versions (time travel) to go back to before the mistake, and you must practise restoring.</p>''',
        'architect': '''
<p><strong>The Calder Mutual design.</strong> Intake API: three or more instances across three zones behind a load balancer. Claims database: a primary with a synchronous standby in another zone (RPO 0 for zone loss), plus base backups and continuous log archiving to object storage (point-in-time recovery for bad changes). Events: transactional outbox, relayed to a three-zone broker cluster; consumers idempotent by event id. Analytics: CDC into a lakehouse, with table versions retained for a set number of days.</p>
<p><strong>Walk through failures.</strong> <em>Zone loss</em>: the load balancer drops the zone; the standby is promoted by a consensus-managed failover; RPO 0, RTO minutes. <em>Region loss</em>: needs a cross-region asynchronous replica and a tested runbook; RPO equals the lag; decide whether that is worth its cost. <em>Bad deploy</em>: gradual rollout and fast rollback cap the damage. <em>Bad data</em>: point-in-time restore to a side database, repair the affected rows, and replay downstream from the lakehouse version before the error.</p>
<p><strong>Write it down.</strong> A design is ready when it states the SLO, the assumptions behind the numbers, RPO and RTO per failure, what is single, what is correlated, the runbooks, and when each was last tested.</p>''',
    },
    'diagrams': [
        {'id': 'arch', 'title': 'The claims platform design',
         'caption': 'Assumed design for the case study. Intake survives a zone loss; events and analytics sit off the request path.',
         'svg': '''<svg viewBox="0 0 640 230" role="img" aria-labelledby="ac-t ac-d" class="dg">
<title id="ac-t">Highly available claims platform</title>
<desc id="ac-d">Clients reach a load balancer, then API instances in three zones. The API writes claims and outbox rows to a primary database with a synchronous standby in another zone, and archives log to object storage for point-in-time recovery. An outbox relay publishes to a three-zone broker, whose consumers are idempotent. CDC feeds a lakehouse with table versions.</desc>
<rect class="dg-box" x="10" y="90" width="90" height="40" rx="6"/>
<rect class="dg-box" x="130" y="20" width="100" height="36" rx="6"/><rect class="dg-box" x="130" y="92" width="100" height="36" rx="6"/><rect class="dg-box" x="130" y="164" width="100" height="36" rx="6"/>
<rect class="dg-acc" x="270" y="60" width="140" height="44" rx="6"/><rect class="dg-acc" x="270" y="130" width="140" height="44" rx="6"/>
<rect class="dg-box" x="450" y="20" width="180" height="40" rx="6"/><rect class="dg-box" x="450" y="90" width="180" height="40" rx="6"/><rect class="dg-box" x="450" y="160" width="180" height="40" rx="6"/>
<g class="dg-line"><line x1="100" y1="110" x2="130" y2="38"/><line x1="100" y1="110" x2="130" y2="110"/><line x1="100" y1="110" x2="130" y2="182"/>
<line x1="230" y1="38" x2="270" y2="76"/><line x1="230" y1="110" x2="270" y2="82"/><line x1="230" y1="182" x2="270" y2="90"/><line x1="340" y1="104" x2="340" y2="130"/><line x1="410" y1="72" x2="450" y2="40"/><line x1="410" y1="82" x2="450" y2="110"/><line x1="410" y1="152" x2="450" y2="180"/></g>
<g class="dg-txt"><text x="18" y="114">load bal.</text><text x="142" y="43">API zone a</text><text x="142" y="115">API zone b</text><text x="142" y="187">API zone c</text>
<text x="282" y="80">primary DB</text><text x="282" y="150">sync standby</text><text x="462" y="44">log archive: PITR</text><text x="462" y="114">outbox -> broker</text><text x="462" y="184">CDC -> lakehouse</text></g>
<g class="dg-mut"><text x="282" y="96">claims + outbox</text><text x="282" y="166">other zone, RPO 0</text></g></svg>'''},
        {'id': 'budget', 'title': 'Spending an error budget',
         'caption': 'From the lab. A 99.9% objective over 30 days allows 43.2 minutes.',
         'svg': '''<svg viewBox="0 0 640 150" role="img" aria-labelledby="eb-t eb-d" class="dg">
<title id="eb-t">Error budget use</title>
<desc id="eb-d">A bar of 43.2 minutes. A bad deploy uses 18, a zone network fault 12, slow queries 9, leaving 4.2 minutes.</desc>
<rect class="dg-box" x="10" y="40" width="620" height="36" rx="4"/>
<rect class="dg-warn" x="10" y="40" width="258" height="36"/><rect class="dg-warn" x="270" y="40" width="171" height="36"/><rect class="dg-warn" x="443" y="40" width="127" height="36"/>
<g class="dg-txt"><text x="10" y="28">43.2 minutes per 30 days at 99.9%</text><text x="20" y="63">bad deploy 18</text><text x="280" y="63">zone fault 12</text><text x="452" y="63">queries 9</text></g>
<g class="dg-mut"><text x="560" y="100">4.2 left</text><text x="10" y="130">when the budget runs out: pause risky changes, fix reliability first</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Compute availability, error budget and recovery figures for the case-study design from stated assumptions.',
        'setup': '<p>Python 3.10 or later. Nothing to install. Every availability and restore time in the lab is an assumption for illustration, not a provider figure. Replace them with your own measured or contracted numbers.</p>',
        'steps': [
            '<strong>Read</strong> <code>avail.py</code>. Why is parallel availability 1 - (1 - a)<sup>n</sup>, and what does it assume?',
            '<strong>Run</strong> <code>python avail_lab.py</code>. Which parts set the ceiling after adding redundancy?',
            '<strong>Model correlation</strong>: treat the three API instances as one part when a bad release hits them all. What happens?',
            '<strong>Add</strong> an identity provider at 99.95% in series. Is 99.9% still reachable?',
            '<strong>Spend</strong> the budget: add a 20-minute incident. What does your policy say now?',
            '<strong>Pick</strong> a recovery strategy for RPO 5 minutes and RTO 1 hour, and one for RPO 0 within a region.',
        ],
        'code': [
            tested('avail.py: series, parallel, budgets', 'avail_case/avail.py'),
            tested('avail_lab.py', 'avail_case/avail_lab.py', 'avail_case/avail_lab'),
            tested('test_avail.py', 'avail_case/test_avail.py'),
        ],
        'verify': ul('Single path about 267.6 minutes per 30 days; redundant path about 8.7.', 'Broker in the request path about 224.6 minutes.', 'Budget 43.2 minutes; 4.2 left after three incidents.'),
        'extend': ul('Add a cross-region replica and compute region-loss RPO from an assumed lag.', 'Write a one-page design review using the template in the assignment.'),
    },
    'scenarios': [
        {'id': 'sc-delete', 'title': 'The DELETE that replicated everywhere', 'industry': 'Insurance', 'kind': 'Bad data', 'context': 'A maintenance script ran without a WHERE clause on the claims database.', 'architecture': 'Primary with synchronous standby; no log archive.', 'volume': 'Illustrative.',
         'problem': 'Rows vanished from the primary and the standby at once.', 'symptoms': ul('Empty table on both nodes.'), 'impact': 'Restore from last night\'s backup, a day of claims re-keyed.',
         'investigation': ol('Confirmed replication was healthy: it had copied the delete.'), 'root_cause': 'Replication without point-in-time recovery.', 'mitigation': 'Nightly restore and manual re-entry.',
         'solution': 'Continuous log archiving with point-in-time recovery, restore drills each quarter, and guarded maintenance scripts.',
         'steps': ol('Enable log archiving.', 'Practise PITR.', 'Review scripts.'), 'code': snippet('Point-in-time recovery target (PostgreSQL, illustrative)', '''# restore a base backup to a side server, then in its configuration:
restore_command = 'cp /archive/%f %p'
recovery_target_time = '2026-12-15 10:41:00+00'
recovery_target_action = 'pause\'''', 'text'),
         'alternatives': ul('Delayed replica.'), 'tradeoffs': 'Archive storage.', 'validation': 'Restore drill timing.', 'monitoring': 'Archive lag.',
         'interview': '"Replication is not backup: it copies mistakes faithfully."'},
        {'id': 'sc-chain', 'title': 'The dependency chain', 'industry': 'Retail', 'kind': 'Series availability', 'context': 'Checkout called six services synchronously.', 'architecture': 'Microservices.', 'volume': 'Illustrative.',
         'problem': 'Checkout availability was well below each service\'s.', 'symptoms': ul('Outages whenever any one service failed.'), 'impact': 'Lost orders.',
         'investigation': ol('Multiplied availabilities along the path.'), 'root_cause': 'Long series chain.', 'mitigation': 'Timeouts and fallbacks.',
         'solution': 'Non-essential calls made asynchronous or optional with fallbacks; essential ones made redundant across zones.',
         'steps': ol('Map the request path.', 'Remove what is not essential.', 'Make the rest redundant.'), 'code': snippet('Path availability', '''path = 0.999 ** 6   # six assumed 99.9% services in series
# about 0.994, roughly 4.3 hours down per 30 days''', 'python'),
         'alternatives': ul('Caching responses.'), 'tradeoffs': 'Eventual updates for optional parts.', 'validation': 'Fault injection per dependency.', 'monitoring': 'Path availability.',
         'interview': '"Every synchronous dependency multiplies in."'},
        {'id': 'sc-region', 'title': 'Is a second region worth it?', 'industry': 'Insurance', 'kind': 'Cost and risk', 'context': 'The board asked for "survive a region outage".', 'architecture': 'Single region, three zones.', 'volume': 'Illustrative.',
         'problem': 'Cost and complexity of a second region versus the risk.', 'symptoms': ul('No agreed RPO or RTO for region loss.'), 'impact': 'Unclear decision.',
         'investigation': ol('Set objectives per service.'), 'root_cause': 'Requirement stated without objectives.', 'mitigation': 'None needed.',
         'solution': 'Intake gets a warm standby region with asynchronous replication (RPO equals lag, RTO under an hour); analytics restores from object storage copies (RTO a day).',
         'steps': ol('Objectives per service.', 'Mechanism per objective.', 'Test failover yearly.'), 'code': snippet('Objectives table', '''service      zone loss (RPO/RTO)   region loss (RPO/RTO)
intake       0 / minutes           lag / under 1 hour
analytics    0 / minutes           1 day / 1 day''', 'text'),
         'alternatives': ul('Active-active across regions.'), 'tradeoffs': 'Cost against recovery speed.', 'validation': 'Failover test.', 'monitoring': 'Cross-region lag.',
         'interview': '"Objectives first, then mechanisms."'},
    ],
    'questions': [
        Q(1, 'E', 'series', 'Conceptual', 'How do you combine availabilities of parts that are all required?', 'Multiply.', 'Multiply them: two parts at 99.9% give about 99.8%.', 'Series chains lose availability.', 'Remove parts from the path.', 'Taking the lowest instead.', 'Multiply in series.'),
        Q(2, 'E', 'budget', 'Multiple choice', 'How many minutes of failure does 99.9% allow over 30 days?', 'Arithmetic.', '43.2 minutes (0.1% of 43,200).', 'The error budget.', 'Request-based SLOs.', 'Confusing 99.9% with 99.99% (4.3 minutes).', '0.1% of the period.', '#lab',
          options=['43.2', '4.3', '432', '8.7'], answer=0),
        Q(3, 'E', 'rpo', 'Conceptual', 'What are RPO and RTO?', 'Loss and time.', 'RPO: the most data, measured in time, you may lose. RTO: how long restoring service may take.', 'They pick mechanisms.', 'SLOs for availability.', 'Mixing them up.', 'Loss versus downtime.'),
        Q(4, 'E', 'notbackup', 'Conceptual', 'Why is replication not a backup?', 'Copies mistakes.', 'Replication copies every change, including bad deletes and corrupt writes; you need point-in-time recovery or versions to go back.', 'Different failure types.', 'Delayed replicas.', 'Relying on replicas alone.', 'Replicas copy mistakes.'),
        Q(5, 'I', 'sql', 'SQL', 'Table incidents(started_at, bad_minutes) for one 30-day window. Return availability as a percentage and budget left for a 99.9% SLO.', 'Sum.', 'SELECT ROUND(100.0 * (43200 - SUM(bad_minutes)) / 43200, 4) AS availability_pct,\n       ROUND(43.2 - SUM(bad_minutes), 1) AS budget_left_min\nFROM incidents;', 'Turn incidents into an SLI.', 'Request-based measurement.', 'Forgetting the window length.', 'Good time over total.', '#lab',
          output='With incidents of 18, 12 and 9 minutes: 99.9097 and 4.2.'),
        Q(6, 'I', 'coding', 'Coding', 'Write burn_rate(bad_minutes, elapsed_minutes, slo): how fast the budget is being used compared with an even pace.', 'Ratio.', 'def burn_rate(bad_minutes, elapsed_minutes, slo):\n    return (bad_minutes / elapsed_minutes) / (1 - slo)', 'A burn rate of 1 uses the budget exactly over the window.', 'Multi-window alerts.', 'Alerting on raw counts.', 'Observed over allowed.', '#lab',
          output='10 bad minutes in one day (1,440) at 99.9% gives about 6.94.'),
        Q(7, 'I', 'parallel', 'Conceptual', 'Three copies at 99.5% each: what availability, and what is assumed?', 'Unavailability multiplies.', '1 - 0.005³ ≈ 99.99999%, assuming failures are independent, which shared zones, releases and configuration break.', 'Correlation is the catch.', 'Spread across zones.', 'Trusting the formula blindly.', 'Independent copies only.', '#lab'),
        Q(8, 'I', 'outbox', 'Scenario', 'Why publish events from an outbox instead of calling the broker in the request?', 'Off the path.', 'A synchronous broker call adds a part in series (about 225 minutes per 30 days in the lab); an outbox write is in the same database transaction, and a broker outage only delays events.', 'Fewer parts in series.', 'CDC from the database log.', 'Dual writes.', 'Keep optional work off the path.', '#lab'),
        Q(9, 'A', 'strategy', 'Technology selection', 'Choose mechanisms for RPO 0 on zone loss and RPO 5 minutes, RTO 1 hour on region loss.', 'Match.', 'Zone: a synchronous standby in another zone with automatic failover. Region: asynchronous replica or continuous log shipping to the other region with a tested runbook; keep lag well under 5 minutes.', 'Objectives pick mechanisms.', 'Active-active.', 'Same mechanism for both.', 'Sync near, async far.', '#concepts'),
        Q(10, 'A', 'baddata', 'Scenario', 'A job corrupted 3 hours of claims in the database and the lakehouse. Plan the recovery.', 'Versions.', 'Stop the job; restore the database to a side server at a point before the error and repair affected rows; roll lakehouse tables back to the version before the error or rebuild from bronze; replay downstream; check counts and sums.', 'Point in time and table versions.', 'Full restore over the primary.', 'Overwriting good data with a full restore.', 'Restore aside, repair, replay.', '#scenarios'),
        Q(11, 'A', 'policy', 'Scenario', 'The error budget is used up halfway through the month. What should happen?', 'Policy.', 'Follow the agreed policy: pause risky releases, prioritise fixes for the causes, and review the SLO if it is unrealistic. Decisions are made in advance, not argued in the moment.', 'Budgets balance speed and reliability.', 'Raise the SLO target.', 'Ignoring the budget.', 'Agreed policy decides.', '#concepts'),
        Q(12, 'A', 'region', 'Scenario', 'How do you decide whether a second region is worth it?', 'Objectives and cost.', 'Set RPO and RTO for region loss per service, estimate the cost and complexity of each mechanism, and compare with the business impact of a region outage. Many services can accept slower recovery.', 'Not every service needs it.', 'Backups copied to another region.', 'One answer for all services.', 'Per-service objectives.', '#scenarios'),
        Q(13, 'X', 'correlated', 'Open-ended', 'List correlated failures that the availability maths ignores, and how to reduce each.', 'Shared things.', 'Zone power and network (spread copies), shared releases (gradual rollout), shared configuration and DNS (staged changes), shared dependencies like identity (redundancy or caching), and operators (runbooks, guarded tools).', 'Independence is the assumption.', 'Chaos testing.', 'Counting replicas only.', 'Find what is shared.', '#concepts'),
        Q(14, 'X', 'sli', 'Open-ended', 'Time-based or request-based SLIs: which would you use for claims intake?', 'Users.', 'Request-based (good requests over all requests) reflects users better, counting partial failures and slowness; time-based is simpler for batch or when traffic is low. Many teams use request-based with a latency threshold.', 'Measure what users feel.', 'Synthetic probes.', 'Uptime pings only.', 'Good requests over all.', '#concepts'),
        Q(15, 'X', 'review', 'Architecture design', 'What must a design review for an available platform contain?', 'Template.', 'SLOs and SLIs; stated assumptions; availability arithmetic; single and correlated parts; RPO and RTO per failure (zone, region, deploy, bad data); mechanisms; runbooks; test dates; and costs.', 'Reviewable and testable.', 'Architecture decision records.', 'Diagrams without numbers.', 'Numbers, failures, tests.', '#concepts'),
    ],
    'mistakes': [
        M('Availability numbers without assumptions', 'Looks precise.', 'False confidence.', 'Label every input.', 'None.'),
        M('Treating replicas as backups', 'Data is copied.', 'Mistakes replicated.', 'Point-in-time recovery and versions.', 'None.'),
        M('Synchronous calls to optional services', 'Simple code.', 'Long series chains.', 'Asynchronous, outbox, fallbacks.', 'Truly essential calls.'),
        M('Untested runbooks', 'Written once.', 'Slow, failed recoveries.', 'Scheduled drills.', 'None.')],
    'decision': {'intro': 'Which mechanism for which objective?', 'rows': [
        ('Zone loss, RPO 0', 'Synchronous standby in another zone', 'No acknowledged loss.'),
        ('Region loss, RPO minutes', 'Asynchronous cross-region replica', 'Loss equals lag.'),
        ('Bad data or deletes', 'Point-in-time recovery, table versions', 'Go back before the error.'),
        ('Optional dependencies', 'Asynchronous with outbox', 'Off the request path.'),
        ('Release risk', 'Gradual rollout and rollback', 'Limit damage.')]},
    'assessment': {
        'quiz': [
            Z('Single', 'Assumed downtime per 30 days for the single path in the lab?', ['About 268 minutes', 'About 9 minutes', 'About 43 minutes', 'None'], 'Series of single parts.'),
            Z('Redund', 'After adding redundancy, what set the ceiling?', ['The parts that stayed single', 'The API instances', 'The database nodes', 'Nothing'], 'Load balancer and storage.'),
            Z('Broker', 'Effect of a single broker in the request path?', ['Downtime rose to about 225 minutes', 'No effect', 'Downtime fell', 'Only latency rose'], 'Another part in series.'),
            Z('Budget', 'Budget left after the three incidents?', ['4.2 minutes', '43.2 minutes', '0 minutes', '25.2 minutes'], '43.2 - 39.'),
            Z('Sync', 'Worst data loss with a synchronous replica in another zone (lab table)?', ['0 minutes', '1 minute', '5 minutes', '1,440 minutes'], 'Acknowledged writes are on both.'),
            Z('Delete', 'What protects against a replicated bad DELETE?', ['Point-in-time recovery', 'Another replica', 'A larger cluster', 'Faster failover'], 'Go back in time.')],
        'assignment': '<p>Write a two-page design review for a platform you know (or for the Calder Mutual design): SLO and SLI, labelled assumptions, availability arithmetic with the lab code, single and correlated parts, RPO and RTO for zone loss, region loss, a bad deploy and bad data, and the tests that would prove each.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: objectives and assumptions 3, arithmetic 2, failure walkthroughs 3, tests 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['Series multiplies availability; parallel multiplies unavailability.', 'The maths assumes independence.', 'Error budget: 43.2 minutes per 30 days at 99.9%.', 'RPO and RTO pick mechanisms.', 'Replication is not backup.'],
        'terms': [('SLO', 'Reliability target.'), ('SLI', 'The measurement behind the SLO.'), ('Error budget', 'Allowed failure under the SLO.'), ('RPO', 'Maximum data loss in time.'), ('RTO', 'Maximum restore time.')],
        'configs': [('SLO window', 'policy', 'Often 28 or 30 days'), ('archive_mode / archive_command', 'PostgreSQL', 'Continuous log archiving'), ('recovery_target_time', 'PostgreSQL', 'Point-in-time restore target')],
        'practices': ['Label assumptions.', 'Keep optional work off the request path.', 'Drill restores.'],
        'talking': ['Replication is not backup: it copies mistakes faithfully.', 'Every synchronous dependency multiplies in.', 'Objectives first, then mechanisms.']},
    'references': [
        {'title': 'Google SRE book: embracing risk', 'url': 'https://sre.google/sre-book/embracing-risk/', 'version': 'online edition', 'note': 'Error budgets and availability targets.'},
        {'title': 'Google SRE workbook: error budget policy', 'url': 'https://sre.google/workbook/error-budget-policy/', 'version': 'online edition', 'note': 'An example policy.'},
        {'title': 'Google SRE book: availability table', 'url': 'https://sre.google/sre-book/availability-table/', 'version': 'online edition', 'note': 'Allowed downtime per target.'},
        {'title': 'PostgreSQL: continuous archiving and PITR', 'url': 'https://www.postgresql.org/docs/current/continuous-archiving.html', 'version': 'current', 'note': 'Base backups, log archives and recovery targets.'},
        {'title': 'AWS Well-Architected: reliability pillar', 'url': 'https://docs.aws.amazon.com/wellarchitected/latest/reliability-pillar/welcome.html', 'version': 'current', 'note': 'Reliability design guidance.'},
        {'title': 'Azure Well-Architected: reliability', 'url': 'https://learn.microsoft.com/en-us/azure/well-architected/reliability/', 'version': 'current', 'note': 'Reliability design guidance.'}],
}
