"""Chapter: distributed transactions, two-phase commit, sagas and the outbox (Module 9).

Original explanations, examples and diagrams. Tested code: tools/course_code/txn. Calder Mutual is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'distributed-transactions-saga-outbox',
    'title': 'Distributed Transactions: Two-Phase Commit, Sagas and the Outbox',
    'description': 'Keep several systems in step when one transaction is not possible: two-phase commit and its blocking '
                   'problem, sagas with compensations, and the outbox.',
    'level': 'E', 'version': '1.0', 'updated': '2026-12-15', 'reviewed': '2026-12-15',
    'versions': 'Python 3.10 with SQLite (standard library). Database and CDC features named as documented.',
    'lab_minutes': 45,
    'prerequisites': ['Consensus (this module); Restartability and idempotency (Module 8).'],
    'objectives': [
        'Explain two-phase commit and why a coordinator failure blocks participants.',
        'Design a saga with compensating steps and order irreversible steps last.',
        'Show why "write to the database, then publish" loses events.',
        'Use the transactional outbox and idempotent consumers to deliver every event.',
        'Choose between these patterns for data platform workflows.',
    ],
    'why': '<p>A Calder Mutual claim payout touches the claims database, the payments system and the general ledger. None of them can join a single local transaction with the others. If the payment is created but the ledger update fails, money and books disagree. If the claim is updated but the event announcing it is never sent, the warehouse and every downstream consumer miss it.</p>'
           '<p>The lab tries three answers. Two-phase commit works until the coordinator crashes after collecting votes: then all three participants hold their locks until it returns. A saga undoes completed steps in reverse when "create payment" fails, and retries a compensation that itself failed. Writing to the database and then publishing loses 5 of 100 events to crashes. The transactional outbox loses none; its 4 duplicates are ignored by an idempotent consumer, which applies exactly 100.</p>',
    'roles': ['Data Architect', 'Senior Data Engineer', 'Backend Engineer'],
    'outcomes': ['A rule for when to use 2PC, sagas or outbox.', 'A saga with compensations.', 'An outbox-based event feed.'],
    'concepts': {
        'simple': ul(
            '<strong>Distributed transaction</strong>: a change that must happen in several systems, all or nothing.',
            '<strong>Two-phase commit (2PC)</strong>: a coordinator asks everyone to prepare, then tells everyone to commit or abort.',
            '<strong>Saga</strong>: a sequence of local transactions, each with a compensating step that undoes it.',
            '<strong>Dual write</strong>: writing to two systems one after the other without a shared transaction.',
            '<strong>Transactional outbox</strong>: storing the event in the same database transaction as the data, and publishing it afterwards.'),
        'intermediate': '''
<p><strong>Two-phase commit.</strong> Phase one: each participant does the work, locks what it changed, writes a durable "prepared" record and votes yes or no. Phase two: if all voted yes the coordinator records "commit" and tells everyone; otherwise "abort". In the lab, all yes commits; one no aborts all three.</p>
<p><strong>The blocking problem.</strong> A prepared participant has promised to commit if told to, so it cannot decide alone: another participant may have voted no, or the coordinator may already have told someone to commit. If the coordinator crashes after collecting votes, all three stay prepared and keep their locks until it returns. In the lab that is 40 ticks of locked policy, payment and ledger rows. Some databases support the participant side (PostgreSQL has <code>PREPARE TRANSACTION</code>), but running it safely needs a reliable coordinator and recovery of prepared transactions.</p>
<p><strong>Sagas avoid holding locks.</strong> Each step commits locally at once. If a later step fails, earlier steps are undone by compensating steps in reverse order: release funds, then reopen the claim for review. Other users may briefly see intermediate states, so steps must be designed for that.</p>''',
        'advanced': '''
<p><strong>Saga design rules.</strong> Compensations must be idempotent and retried until they succeed: the lab\'s "release funds" fails once and is retried. Steps that cannot be undone, such as notifying a customer or sending money outside the company, go last; once they run, the saga is committed in practice. Record saga state durably so a crash mid-way can resume or compensate. Orchestrated sagas have a coordinator that calls each step; choreographed sagas react to each other\'s events. Orchestration is easier to follow and monitor.</p>
<p><strong>Dual writes lose events.</strong> "Commit to the database, then publish to Kafka" has a gap. If the process dies between the two, the data changed but no event was sent. In the lab five crashes lose five events, and every consumer of the stream silently misses those claims. Publishing first has the opposite problem: an event for a change that then fails.</p>
<p><strong>The outbox closes the gap.</strong> The claim update and an outbox row are written in one local transaction: both or neither. A relay publishes unsent outbox rows and marks them sent. If it crashes after publishing but before marking, it publishes again, so delivery is at least once. Consumers therefore deduplicate by event id. In the lab: 104 publications, 4 duplicates, 100 applied, none lost.</p>''',
        'architect': '''
<p><strong>Choosing a pattern.</strong> Inside one database, use a local transaction. Across systems you control that support it and where blocking is acceptable for short periods, 2PC can work, but it is rare in modern platforms. Across services and external systems, use sagas for multi-step business processes, and the outbox wherever a data change must produce an event.</p>
<p><strong>Outbox and CDC.</strong> The relay can be a small poller, or change data capture reading the outbox table from the database log (Debezium provides an outbox event router for this). CDC avoids polling and keeps commit order, which suits data platforms that already run CDC (Module 3).</p>
<p><strong>Data platform uses.</strong> Event feeds from operational systems into the lakehouse should come from outboxes or CDC, never dual writes. Pipeline steps that update a warehouse and publish "data ready" notifications should record the notification in the same transaction as their control table, then publish. Multi-system corrections (adjusting a payment and the ledger) are sagas with audit trails.</p>
<p><strong>Make everything idempotent.</strong> At-least-once delivery plus idempotent consumers gives the effect of exactly once. Event ids, upserts by key and version, and processed-event tables are the tools, as in Module 8.</p>''',
    },
    'diagrams': [
        {'id': 'twopc', 'title': 'Two-phase commit and its weak point',
         'caption': 'From the lab. A crash after the votes leaves participants prepared and locked.',
         'svg': '''<svg viewBox="0 0 640 190" role="img" aria-labelledby="tp-t tp-d" class="dg">
<title id="tp-t">Two-phase commit</title>
<desc id="tp-d">The coordinator sends prepare to policy_db, payments_db and ledger; each votes. If all vote yes it sends commit, otherwise abort. If the coordinator crashes after the votes, the participants stay prepared and keep their locks until it returns.</desc>
<rect class="dg-acc" x="10" y="70" width="130" height="50" rx="6"/>
<rect class="dg-box" x="230" y="15" width="150" height="40" rx="6"/><rect class="dg-box" x="230" y="75" width="150" height="40" rx="6"/><rect class="dg-box" x="230" y="135" width="150" height="40" rx="6"/>
<rect class="dg-warn" x="420" y="60" width="210" height="70" rx="6"/>
<g class="dg-line"><line x1="140" y1="95" x2="230" y2="35"/><line x1="140" y1="95" x2="230" y2="95"/><line x1="140" y1="95" x2="230" y2="155"/></g>
<g class="dg-txt"><text x="22" y="92">coordinator</text><text x="242" y="40">policy_db</text><text x="242" y="100">payments_db</text><text x="242" y="160">ledger</text><text x="432" y="84">crash after votes</text></g>
<g class="dg-mut"><text x="22" y="110">prepare, decide</text><text x="432" y="104">all three stay prepared</text><text x="432" y="120">locks held until it returns</text></g></svg>'''},
        {'id': 'outbox', 'title': 'Dual write against outbox',
         'caption': 'From the lab: 100 approved claims with crashes at fixed points.',
         'svg': '''<svg viewBox="0 0 640 200" role="img" aria-labelledby="ob-t ob-d" class="dg">
<title id="ob-t">Outbox pattern</title>
<desc id="ob-d">Dual write: commit the claim, then publish; five crashes in between lose five events, 95 applied. Outbox: claim and outbox row in one transaction; a relay publishes and marks sent; four crashes before marking cause four duplicates, which the consumer ignores; 100 applied.</desc>
<rect class="dg-warn" x="10" y="15" width="620" height="60" rx="6"/>
<g class="dg-txt"><text x="22" y="38">dual write: commit, then publish</text></g>
<g class="dg-mut"><text x="22" y="60">crash in between: 5 events lost; consumer applies 95 of 100</text></g>
<rect class="dg-box" x="10" y="95" width="180" height="90" rx="6"/><rect class="dg-box" x="230" y="95" width="160" height="90" rx="6"/><rect class="dg-acc" x="430" y="95" width="200" height="90" rx="6"/>
<g class="dg-line"><line x1="190" y1="140" x2="230" y2="140"/><line x1="390" y1="140" x2="430" y2="140"/></g>
<g class="dg-txt"><text x="22" y="118">one transaction</text><text x="242" y="118">relay</text><text x="442" y="118">idempotent consumer</text></g>
<g class="dg-mut"><text x="22" y="140">claim row</text><text x="22" y="160">outbox row</text><text x="242" y="140">publish, mark sent</text><text x="242" y="160">4 duplicates</text><text x="442" y="140">skips seen event ids</text><text x="442" y="160">applies 100 of 100</text></g></svg>'''},
    ],
    'lab': {
        'goal': 'Compare two-phase commit, a saga and the outbox under failures.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>twopc.py</code>. Why can a prepared participant not simply abort after a timeout?',
            '<strong>Run</strong> <code>python txn_lab.py</code> and explain the blocked case.',
            '<strong>Make "notify customer" fail</strong> in the saga. What should happen, given it is the last step?',
            '<strong>Move "notify customer" first</strong>. What goes wrong when "create payment" later fails?',
            '<strong>Remove deduplication</strong> from the consumer. How many claims are applied twice?',
            '<strong>Add a crash</strong> between the claim insert and the outbox insert inside the transaction. What happens to both rows?',
        ],
        'code': [
            tested('twopc.py: prepare, vote, decide', 'txn/twopc.py'),
            tested('saga.py: steps and compensations', 'txn/saga.py'),
            tested('outbox.py: dual write and outbox', 'txn/outbox.py'),
            tested('txn_lab.py', 'txn/txn_lab.py', 'txn/txn_lab'),
            tested('test_txn.py', 'txn/test_txn.py'),
        ],
        'verify': ul('2PC blocks when the coordinator crashes after votes.', 'The saga compensates in reverse, retrying a failed compensation.', 'Dual write: 5 lost; outbox: 0 lost, 4 duplicates, 100 applied.'),
        'extend': ul('Persist saga state in SQLite and resume after a simulated crash.', 'Replace the polling relay with a reader of SQLite changes ordered by event id.'),
    },
    'scenarios': [
        {'id': 'sc-missing-events', 'title': 'Claims the warehouse never heard about', 'industry': 'Insurance', 'kind': 'Dual write', 'context': 'The claims service committed changes and then published events to Kafka.', 'architecture': 'Service, database, Kafka, lakehouse.', 'volume': 'Illustrative.',
         'problem': 'The lakehouse had fewer claim updates than the database.', 'symptoms': ul('Gaps matched service restarts.'), 'impact': 'Reconciliation breaks.',
         'investigation': ol('Compared database rows with events by id.'), 'root_cause': 'Crashes between commit and publish.', 'mitigation': 'Backfilled from the database.',
         'solution': 'A transactional outbox written with each change, published by CDC from the outbox table; consumers deduplicate by event id.',
         'steps': ol('Add outbox table.', 'Write it in the same transaction.', 'Publish with CDC.', 'Deduplicate downstream.'), 'code': snippet('Outbox write', '''BEGIN;
UPDATE claim SET status = 'approved' WHERE id = :id;
INSERT INTO outbox (event_id, aggregate_id, type, payload)
VALUES (:event_id, :id, 'ClaimApproved', :payload);
COMMIT;'''),
         'alternatives': ul('CDC on the claim table directly.'), 'tradeoffs': 'An extra table and relay.', 'validation': 'Crash tests lose nothing.', 'monitoring': 'Unsent outbox rows and age.',
         'interview': '"Two writes without a transaction is a race you will lose."'},
        {'id': 'sc-payout', 'title': 'Paid twice, booked once', 'industry': 'Insurance', 'kind': 'Saga', 'context': 'A payout script created a payment and then updated the ledger.', 'architecture': 'Payments system and ledger.', 'volume': 'Illustrative.',
         'problem': 'Ledger failures left payments without bookings, and reruns created second payments.', 'symptoms': ul('Duplicate payments after retries.'), 'impact': 'Financial loss and manual recovery.',
         'investigation': ol('Traced reruns without idempotency.'), 'root_cause': 'No saga state, no compensations, no idempotency keys.', 'mitigation': 'Recovered payments.',
         'solution': 'An orchestrated saga with stored state: approve, reserve, create payment with an idempotency key, book ledger, notify last; compensations for each reversible step.',
         'steps': ol('Define steps and compensations.', 'Store saga state.', 'Idempotency keys.', 'Irreversible last.'), 'code': tested('Saga with compensations', 'txn/saga.py'),
         'alternatives': ul('A workflow engine.'), 'tradeoffs': 'Intermediate states visible.', 'validation': 'Failure at each step tested.', 'monitoring': 'Sagas stuck or compensating.',
         'interview': '"If you cannot undo it, do it last."'},
        {'id': 'sc-prepared', 'title': 'The transaction nobody finished', 'industry': 'Banking', 'kind': '2PC', 'context': 'An integration used prepared transactions across two databases.', 'architecture': 'Custom coordinator.', 'volume': 'Illustrative.',
         'problem': 'After a coordinator crash, a prepared transaction held locks for hours.', 'symptoms': ul('Blocked updates on account rows.'), 'impact': 'Stalled processing.',
         'investigation': ol('Listed prepared transactions on each database.'), 'root_cause': 'Coordinator failure with no recovery.', 'mitigation': 'Manually committed after checking the coordinator log.',
         'solution': 'Replaced with a saga plus outbox; where 2PC remained, the coordinator\'s decisions are durable and a recovery job resolves prepared transactions.',
         'steps': ol('Monitor prepared transactions.', 'Durable coordinator log.', 'Prefer sagas.'), 'code': snippet('Finding prepared transactions (PostgreSQL)', '''SELECT gid, prepared, owner, database
FROM pg_prepared_xacts
ORDER BY prepared;'''),
         'alternatives': ul('Keep both tables in one database.'), 'tradeoffs': 'Saga complexity.', 'validation': 'Crash coordinator in tests.', 'monitoring': 'Age of prepared transactions.',
         'interview': '"Prepared means promised, and promises need someone to keep them."'},
    ],
    'questions': [
        Q(1, 'E', '2pc', 'Conceptual', 'Describe the two phases of two-phase commit.', 'Prepare, decide.', 'Phase 1: participants prepare (do the work, lock, record prepared) and vote. Phase 2: the coordinator records and sends commit if all voted yes, otherwise abort.', 'All or nothing across systems.', 'Sagas.', 'Committing before all votes.', 'Prepare, then decide.'),
        Q(2, 'E', 'block', 'Multiple choice', 'What happens if the 2PC coordinator crashes after collecting yes votes?', 'Blocked.', 'Participants stay prepared, holding locks, until the coordinator recovers.', 'They cannot decide alone.', 'None.', 'Assuming they abort safely.', 'Prepared participants wait.', '#lab',
          options=['Participants stay prepared and locked until it recovers', 'Everyone commits automatically', 'Everyone aborts automatically', 'The fastest participant decides'], answer=0),
        Q(3, 'E', 'saga', 'Conceptual', 'What is a compensating step?', 'Undo.', 'A step that semantically undoes an earlier committed step, such as releasing reserved funds, run when a later saga step fails.', 'Sagas undo forward.', 'None.', 'Thinking it rolls back a transaction.', 'Undo by doing.'),
        Q(4, 'E', 'dual', 'Conceptual', 'Why does "commit to the database, then publish" lose events?', 'Gap.', 'A crash between the two leaves the data changed with no event published, and nothing records that the event is missing.', 'No shared transaction.', 'Outbox or CDC.', 'Retrying in memory.', 'Write the event with the data.'),
        Q(5, 'I', 'sql', 'SQL', 'Write a query showing unsent outbox rows older than five minutes, for monitoring the relay.', 'Filter by time.', "SELECT event_id, created_at\nFROM outbox\nWHERE sent = 0 AND created_at < datetime('now', '-5 minutes')\nORDER BY created_at;", 'A stuck relay shows as old unsent rows.', 'Alert on count and oldest age.', 'Monitoring only relay process health.', 'Watch the outbox age.', '#lab',
          output='Lists rows the relay has not published within five minutes; empty when the relay keeps up.'),
        Q(6, 'I', 'coding', 'Coding', 'Write consume(events) that applies each (event_id, payload) at most once and returns how many were applied.', 'Seen set.', 'def consume(events):\n    seen, applied = set(), 0\n    for event_id, _ in events:\n        if event_id in seen:\n            continue\n        seen.add(event_id)\n        applied += 1\n    return applied', 'At least once plus dedup equals effectively once.', 'Store seen ids in the sink transaction.', 'Keeping seen ids only in memory across restarts.', 'Dedup by event id.', '#lab',
          output='consume([(1, "a"), (2, "b"), (1, "a")]) returns 2.'),
        Q(7, 'I', 'order', 'Scenario', 'Why should "notify customer" be the last step of a payout saga?', 'Irreversible.', 'A notification cannot be unsent. If it ran early and a later step failed, the customer would have been told something untrue. Irreversible steps go last.', 'Pivot step.', 'A correction message as compensation.', 'Notifying early.', 'Irreversible last.', '#lab'),
        Q(8, 'I', 'comp-fail', 'Debugging', 'A compensation fails. What should the saga do?', 'Retry.', 'Retry it (it must be idempotent) with back-off, keep saga state so retries survive crashes, and escalate to a person if it keeps failing.', 'Compensations must eventually succeed.', 'Manual compensation queue.', 'Giving up silently.', 'Retry, record, escalate.', '#lab'),
        Q(9, 'A', 'cdc-outbox', 'Technology selection', 'Polling relay or CDC for the outbox?', 'Order and load.', 'CDC reads the outbox from the database log in commit order without polling load, and fits platforms already running CDC; a polling relay is simpler to start with. Both are at least once.', 'Use what you operate well.', 'CDC on business tables without an outbox.', 'Expecting exactly once from either.', 'Log-based relay preferred at scale.', '#concepts'),
        Q(10, 'A', 'choreo', 'Architecture design', 'Orchestrated or choreographed saga for a claim payout?', 'Visibility.', 'Orchestrated: one coordinator holds the state and sequence, making progress and failures visible and testable. Choreography suits loosely coupled reactions where no central view is needed.', 'Follow the money explicitly.', 'Workflow engines.', 'Hidden chains of events for critical flows.', 'Orchestrate critical sagas.', '#concepts'),
        Q(11, 'A', 'isolation', 'Scenario', 'Sagas lack isolation. What problems can that cause and how do you limit them?', 'Intermediate states.', 'Others may see or act on intermediate states (funds reserved, claim approved but unpaid). Use pending states, semantic locks (a "payout in progress" flag), and design reads to treat pending states carefully.', 'No locks across steps.', 'Short sagas.', 'Pretending steps are invisible.', 'Make intermediate states explicit.', '#concepts'),
        Q(12, 'A', 'pipeline', 'Scenario', 'A pipeline updates a warehouse control table and then publishes "data ready". How do you avoid a lost or false notification?', 'Outbox again.', 'Write the notification row in the same transaction as the control-table update, then publish from it; consumers deduplicate by run id.', 'Same pattern in pipelines.', 'Consumers poll the control table.', 'Publishing before commit.', 'Outbox for pipeline events.', '#concepts'),
        Q(13, 'X', 'when-2pc', 'Architecture design', 'When is two-phase commit still a reasonable choice?', 'Rarely.', 'Inside one vendor\'s system that implements it robustly (for example XA within a managed environment), for short transactions between a few reliable participants, where a brief block on coordinator failure is acceptable and recovery is automated.', 'Know the blocking cost.', 'Sagas and outbox.', 'Using 2PC across services and partners.', 'Short, few, reliable, recoverable.', '#concepts'),
        Q(14, 'X', 'exactly', 'Open-ended', 'A stakeholder demands exactly-once delivery from service to lakehouse. What do you promise and how?', 'Effect, not delivery.', 'Promise exactly-once effect: at-least-once delivery from outbox or CDC, event ids, idempotent upserts by key and version in the lakehouse, and reconciliation to prove it.', 'Honest guarantees.', 'Transactional sinks where supported.', 'Promising exactly-once delivery across systems.', 'Deliver at least once, apply once.', '#concepts'),
        Q(15, 'X', 'test', 'Scenario', 'How do you test a saga?', 'Failure at each step.', 'For each step, inject a failure and assert the final state after compensation; inject compensation failures and crashes, resume from stored state, and check idempotency by replaying steps.', 'Cover every failure point.', 'Property-based tests over failure positions.', 'Testing only success.', 'Fail every step once.', '#lab'),
    ],
    'mistakes': [
        M('Dual writes', 'Looks simple.', 'Lost or phantom events.', 'Outbox or CDC.', 'None.'),
        M('2PC across services', 'Feels like a transaction.', 'Blocking and fragile recovery.', 'Sagas.', 'One robust vendor system.'),
        M('Irreversible steps early', 'Natural order.', 'Uncompensatable failures.', 'Irreversible last.', 'None.'),
        M('Non-idempotent consumers', 'Duplicates seem rare.', 'Double-applied events.', 'Dedup by event id.', 'None.')],
    'decision': {'intro': 'Which pattern?', 'rows': [
        ('Changes in one database', 'Local transaction', 'Simplest and strongest.'),
        ('Data change must emit an event', 'Transactional outbox', 'No lost events.'),
        ('Multi-step business process', 'Orchestrated saga', 'No long locks; compensations.'),
        ('Few reliable participants, short', '2PC with recovery', 'Accept blocking risk.'),
        ('Any consumer', 'Idempotent by event id', 'At-least-once delivery.')]},
    'assessment': {
        'quiz': [
            Z('Block', 'What state were participants in after the coordinator crashed?', ['prepared', 'committed', 'aborted', 'unknown'], 'Waiting for a decision.'),
            Z('Order', 'In which order did the saga compensate?', ['Release funds, then reopen claim', 'Reopen claim, then release funds', 'Cancel payment first', 'No compensation'], 'Reverse order.'),
            Z('Lost', 'How many events did dual write lose?', ['5', '0', '4', '95'], 'Crashes between commit and publish.'),
            Z('Dup', 'How many duplicates did the outbox relay publish?', ['4', '0', '5', '104'], 'Crash before marking sent.'),
            Z('Applied', 'How many claims did the consumer apply with the outbox?', ['100', '104', '95', '96'], 'Dedup by id.'),
            Z('Last', 'Which saga step runs last?', ['Notify customer', 'Approve claim', 'Reserve funds', 'Create payment'], 'Irreversible.')],
        'assignment': '<p>Pick a multi-system process you know. Design it as a saga with compensations and an outbox for its events. Implement a small simulation with failures at every step and crashes in the relay, and show the final states and counts.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: saga design 3, outbox 2, simulation 3, analysis 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['2PC: prepare then decide; blocks on coordinator failure.', 'Sagas: local commits plus compensations.', 'Irreversible steps last.', 'Never dual write; use the outbox.', 'At least once plus idempotency.'],
        'terms': [('Two-phase commit', 'Prepare, vote, decide.'), ('Saga', 'Steps with compensations.'), ('Compensation', 'Semantic undo.'), ('Dual write', 'Two writes, no transaction.'), ('Outbox', 'Event stored with the data.')],
        'configs': [('PREPARE TRANSACTION', 'PostgreSQL', 'Participant side of 2PC'), ('outbox event router', 'Debezium', 'CDC relay'), ('event_id', 'unique', 'Dedup key')],
        'practices': ['Monitor outbox age.', 'Store saga state.', 'Test failure at every step.'],
        'talking': ['Two writes without a transaction is a race you will lose.', 'If you cannot undo it, do it last.', 'Prepared means promised, and promises need someone to keep them.']},
    'references': [
        {'title': 'microservices.io: Saga pattern', 'url': 'https://microservices.io/patterns/data/saga.html', 'version': 'current', 'note': 'Orchestration and choreography.'},
        {'title': 'microservices.io: Transactional outbox', 'url': 'https://microservices.io/patterns/data/transactional-outbox.html', 'version': 'current', 'note': 'The outbox pattern.'},
        {'title': 'PostgreSQL: PREPARE TRANSACTION', 'url': 'https://www.postgresql.org/docs/current/sql-prepare-transaction.html', 'version': 'current', 'note': 'Participant support for two-phase commit.'},
        {'title': 'Debezium: outbox event router', 'url': 'https://debezium.io/documentation/reference/stable/transformations/outbox-event-router.html', 'version': 'stable', 'note': 'Publishing outbox rows with CDC.'}],
}
