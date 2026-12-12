"""Chapter: event-driven architecture for data platforms (Module 7).

Original explanations, examples and diagrams. Tested code: tools/course_code/event_driven. Meridale Group is fictional.
"""
from chapter_kit import M, Q, Z, ol, snippet, tested, ul

CHAPTER = {
    'slug': 'event-driven-architecture',
    'title': 'Event-Driven Architecture for Data Platforms',
    'description': 'Compare thin, state and business events, keep consumers right when events repeat or arrive out of order, and plan '
                   'for readers who join later.',
    'level': 'A', 'version': '1.0', 'updated': '2026-12-12', 'reviewed': '2026-12-12',
    'versions': 'Python 3.10 (standard library only). The ideas apply to Kafka, Kinesis, Pub/Sub and similar systems.',
    'lab_minutes': 40,
    'prerequisites': ['Kafka architecture, delivery guarantees and idempotency (Module 3).'],
    'objectives': [
        'Choose between thin events, state events and business events.',
        'Explain why a thin event can damage a history.',
        'Build consumers that survive repeated and late events.',
        'Say what a compacted log keeps and what it loses.',
        'Make hidden dependencies between events and consumers visible.',
    ],
    'why': '<p>At Meridale, the order system used to call the warehouse, the fraud check and the mail service one after another. When one of them was slow, orders were slow. So the team introduced events: "an order has changed", and whoever is interested may listen.</p>'
           '<p>Three months later, the history in the data platform showed orders that had been "shipped, shipped, shipped". Nothing had failed. The event only said that something had changed, and by the time the platform asked for details, the order had already been shipped. What you put into an event decides what others can know. This chapter is about that choice, and about consumers that stay right when delivery is not perfect.</p>',
    'roles': ['Data Engineer', 'Solution Architect', 'Data Architect', 'Backend Engineer'],
    'outcomes': ['An informed choice of event style.', 'Consumers that are safe against repeats and wrong order.', 'A register of who listens to what.'],
    'concepts': {
        'simple': ul(
            '<strong>Event</strong>: a fact about something that has happened. "Order A1 was paid." It cannot be refused or changed.',
            '<strong>Command</strong>: a request to do something. "Ship order A1." It can be refused.',
            '<strong>Producer and consumer</strong>: who publishes and who reads. The producer does not need to know its consumers.',
            '<strong>Thin event</strong>: says only that something happened, and to what.',
            '<strong>State event</strong>: carries the whole object after the change.',
            '<strong>Business event</strong>: names what happened and carries the data that belong to it.'),
        'intermediate': '''
<p><strong>Why events?</strong> The order system no longer waits for others, and new consumers can be added without changing it. For a data platform there is a second advantage: you see each step, and not only the state at midnight.</p>
<p><strong>Three styles, three results.</strong> In the lab the same four changes are published in three ways and read an hour later. With thin events, the warehouse asks the order system for each one, makes four calls, and is told "shipped" three times for order A1. The steps "placed" and "paid" are lost. With state events and with business events, the history is complete, and there are no calls at all.</p>
<p><strong>Thin is not always wrong.</strong> If a consumer only needs the current state, or if the content is confidential and the owner must check each reader, a thin event is a good choice. It is the wrong one for a history.</p>''',
        'advanced': '''
<p><strong>Delivery is at least once, and not always in order.</strong> Two small rules make consumers safe. For a <em>state</em>: store the version, and ignore an event whose version is not newer. In the lab, a screen with this rule shows "shipped" for every order of arrival. Without it, the late "paid" wins. For an <em>effect</em>, such as reserving stock: remember the
ids of the events already done. Without it, 6 items are reserved instead of 3.</p>
<p><strong>The version comes from the producer.</strong> Only the order system knows which change came first. The time of arrival and the clock of a consumer do not.</p>
<p><strong>Who joins later?</strong> A new consumer wants to begin with the past. The whole log gives it everything. A compacted log keeps only the last event per key: enough to build the current state, and useless for a history. With business events, compaction even loses data, for the last event "shipped" does not contain the amount. Compaction belongs with state events.</p>
<p><strong>A data platform should store all events</strong> in its own bronze layer. Then it does not depend on how long the log keeps them.</p>''',
        'architect': '''
<p><strong>Loose coupling is not "no coupling".</strong> The order system does not know its consumers, and they still depend on every field. If OrderPaid changes, the warehouse and the fraud check break. Keep a register of who listens to what, and give events a contract with versions. The next chapter but one deals with this.</p>
<p><strong>Choose the style by purpose.</strong> State events for copying data into other systems and the platform. Business events where the meaning of the step matters, as in processes and analysis. Thin events for confidential content or very large objects. Some teams publish both: business events within a domain, and state events for others.</p>
<p><strong>Publish what is agreed, not your table.</strong> Change capture from a database gives you events quickly. But it publishes internal columns, and each change to the table then becomes a change for all consumers. Put a step in between that turns internal changes into public events.</p>
<p><strong>Do not turn everything into events.</strong> A question that needs an answer now is a call. A process with many steps and strict order is easier to follow when one component controls it. With events alone, nobody can say where order A1 is stuck, unless you make that visible on purpose.</p>''',
    },
    'diagrams': [
        {'id': 'styles', 'title': 'One change, three styles of event',
         'caption': 'From the lab. The history that a reader can build an hour later depends on the style.',
         'svg': '''<svg viewBox="0 0 640 210" role="img" aria-labelledby="es-t es-d" class="dg">
<title id="es-t">Thin, state and business events</title>
<desc id="es-d">Thin: order changed, A1. The reader asks the owner and records shipped three times. State: the whole order with version. The reader records placed, paid, shipped. Business: order paid, A1, version 2. The reader records placed, paid, shipped.</desc>
<g class="dg-txt"><text x="10" y="50">thin</text><text x="10" y="112">state</text><text x="10" y="174">business</text></g>
<g class="dg-box"><rect x="85" y="22" width="250" height="46" rx="4"/><rect x="85" y="84" width="250" height="46" rx="4"/><rect x="85" y="146" width="250" height="46" rx="4"/></g><rect class="dg-warn" x="390" y="22" width="240" height="46" rx="4"/><g class="dg-acc"><rect x="390" y="84" width="240" height="46" rx="4"/><rect x="390" y="146" width="240" height="46" rx="4"/></g>
<g class="dg-txt"><text x="97" y="50">OrderChanged A1</text><text x="97" y="104">OrderChanged A1, version 2,</text><text x="97" y="122">paid, 50.00, 2 items</text><text x="97" y="174">OrderPaid A1, version 2</text><text x="402" y="50">shipped, shipped, shipped</text><text x="402" y="112">placed, paid, shipped</text><text x="402" y="174">placed, paid, shipped</text></g>
<g class="dg-line"><line x1="335" y1="45" x2="390" y2="45"/><line x1="335" y1="107" x2="390" y2="107"/><line x1="335" y1="169" x2="390" y2="169"/></g></svg>'''},
        {'id': 'order', 'title': 'A late event and two screens',
         'caption': 'From the lab. "Paid" arrives after "shipped". The version decides, not the arrival.',
         'svg': '''<svg viewBox="0 0 640 170" role="img" aria-labelledby="or-t or-d" class="dg">
<title id="or-t">Effect of a late event on two consumers</title>
<desc id="or-d">Events arrive as placed version 1, shipped version 3, paid version 2. A screen that compares versions ignores version 2 and shows shipped. A screen that takes the last one shows paid, which is wrong.</desc>
<g class="dg-box"><rect x="10" y="55" width="100" height="50" rx="4"/><rect x="120" y="55" width="100" height="50" rx="4"/></g><rect class="dg-warn" x="230" y="55" width="100" height="50" rx="4"/><rect class="dg-acc" x="420" y="15" width="210" height="54" rx="4"/><rect class="dg-warn" x="420" y="95" width="210" height="54" rx="4"/>
<g class="dg-txt"><text x="22" y="78">placed</text><text x="132" y="78">shipped</text><text x="242" y="78">paid</text><text x="432" y="38">shipped, right</text><text x="432" y="118">paid, wrong</text></g><g class="dg-mut"><text x="22" y="96">version 1</text><text x="132" y="96">version 3</text><text x="242" y="96">version 2</text><text x="432" y="58">compares versions</text><text x="432" y="138">takes the last one</text><text x="10" y="42">order of arrival</text></g>
<g class="dg-line"><line x1="330" y1="72" x2="420" y2="42"/><line x1="330" y1="88" x2="420" y2="122"/></g></svg>'''},
    ],
    'lab': {
        'goal': 'Publish the same changes in three styles, and build consumers that stay right when events repeat or arrive late.',
        'setup': '<p>Python 3.10 or later. Nothing to install.</p>',
        'steps': [
            '<strong>Read</strong> <code>Orders.change</code> in <code>bus.py</code>. Write down what a consumer can learn from each style.',
            '<strong>Run</strong> <code>python events_lab.py</code>. Why does the thin style give "shipped" three times for A1?',
            '<strong>Remove the version check</strong> and try all 24 orders of arrival, as the test does. How many give a wrong result?',
            '<strong>Add a new event</strong>, OrderCancelled. Which consumers have to react, and what happens to the reserved stock?',
            '<strong>Combine styles</strong>: a business event that also carries the full state. What gets easier, and what gets worse?',
            '<strong>Fill in the register</strong> for one event in your own system: who listens, and to which fields?',
        ],
        'code': [
            tested('bus.py: a log and three styles', 'event_driven/bus.py'),
            tested('consumers.py: history, screen, stock', 'event_driven/consumers.py'),
            tested('events_lab.py', 'event_driven/events_lab.py', 'event_driven/events_lab'),
            tested('test_events.py', 'event_driven/test_events.py'),
        ],
        'verify': ul('Thin events cause four calls and lose two steps.', 'With versions, the screen is right for every order of arrival.', 'Without a memory, 6 items are reserved instead of 3.', 'The compacted log of business events has lost the amount.'),
        'extend': ul('Stop the warehouse after two events, start it again and continue from its stored position.', 'Report orders that have been paid for more than two hours and not shipped, from events alone.'),
    },
    'scenarios': [
        {'id': 'sc-shipped3', 'title': 'Shipped, shipped, shipped', 'industry': 'Retail', 'kind': 'Event content', 'context': 'A data team built an order history from change notifications.', 'architecture': 'Thin events, and a call to the order service for details.', 'volume': 'Illustrative.', 'problem': 'Average time from payment to shipping was zero for a third of the orders.', 'symptoms': ul('Equal states one after another.', 'Worse on busy days, when the reader was behind.'),
         'impact': 'A wrong report about the speed of the warehouse.', 'investigation': ol('Compared event times with the state received.', 'Noticed that the state was always the newest one.'), 'root_cause': 'The event said "ask me", and the answer described the present and not the moment of the event.', 'mitigation': 'Restored the steps from the database history.', 'solution': 'The order domain now publishes the full state with a version in each event.',
         'steps': ol('Ask what consumers need to know.', 'Put it into the event.', 'Add a version.', 'Keep the thin event until all have moved.'), 'code': tested('Three styles', 'event_driven/bus.py'), 'alternatives': ul('A call for a certain version of the order, if the owner keeps all versions.'), 'tradeoffs': 'Larger events, and more readers who see their content.', 'validation': 'Let the reader fall an hour behind and compare the history.',
         'monitoring': 'Orders with two equal states in a row.', 'interview': '"We asked about the past and got an answer about the present."'},
        {'id': 'sc-hidden', 'title': 'Nobody uses that field', 'industry': 'Insurance', 'kind': 'Hidden dependency', 'context': 'A team removed a field from an event after asking in a chat channel.', 'architecture': 'Around 60 event types and 25 teams.', 'volume': 'Illustrative.', 'problem': 'The monthly report for the regulator failed eight days later.', 'symptoms': ul('No errors at the producer.', 'Values silently empty at one consumer.'),
         'impact': 'A late report and a letter to the regulator.', 'investigation': ol('Traced the empty column to the event.', 'Found no list of consumers.'), 'root_cause': 'Events had removed the visible call, but not the dependency.', 'mitigation': 'Put the field back.', 'solution': 'A register generated from access rights and consumer groups. Removing a field needs an empty list, or a new version.',
         'steps': ol('Collect consumers from the platform.', 'Ask each for the fields it uses.', 'Check changes against the list.', 'Remove old versions only after the last reader has gone.'), 'code': snippet('Who reads this field, and when did they last read?', '''SELECT c.consumer, c.owner, max(a.read_on) AS last_read
FROM consumer_field c
JOIN access_log a ON a.consumer = c.consumer AND a.event = c.event
WHERE c.event = 'OrderPaid' AND c.field = 'tax_code'
GROUP BY c.consumer, c.owner
ORDER BY last_read DESC;'''),
         'alternatives': ul('Never remove fields, only add. The event grows over the years.'), 'tradeoffs': 'A register needs a check that it is complete.', 'validation': 'Remove a field in a test area and see who complains.', 'monitoring': 'Consumers without an entry in the register.', 'interview': '"Loose coupling had hidden the dependency. It had not removed it."'},
        {'id': 'sc-stuck', 'title': 'Where is order A1?', 'industry': 'E-commerce', 'kind': 'Process visibility', 'context': 'A process of nine steps ran through events between seven services.', 'architecture': 'Each service reacts to the event of the one before.', 'volume': 'Illustrative.', 'problem': 'When an order got stuck, nobody could say where.', 'symptoms': ul('Customers noticed first.', 'Each service was healthy.'),
         'impact': 'Support searched for an average of 40 minutes per case.', 'investigation': ol('Drew the process from the code.', 'Found two events without any consumer.'), 'root_cause': 'The process existed only as the sum of many reactions.', 'mitigation': 'A query over all events by order number.', 'solution': 'The data platform reads all events and shows the last step of each order, with an alert when the next one is overdue. The payment part is now controlled by one component.',
         'steps': ol('Give all events the order number.', 'Store them in one place.', 'Define the next expected step.', 'Alert when it is missing.'), 'code': snippet('Orders that wait too long after payment', '''SELECT p."key", p.at AS paid_at
FROM event p
LEFT JOIN event s ON s."key" = p."key" AND s.kind = 'OrderShipped'
WHERE p.kind = 'OrderPaid' AND s."key" IS NULL
  AND p.at < datetime('now', '-2 hours');'''),
         'alternatives': ul('One component that controls the whole process.'), 'tradeoffs': 'The expected steps are now written down in a second place.', 'validation': 'Stop one service in a test and measure the time until the alert.', 'monitoring': 'Orders by last step, and age.', 'interview': '"Every service was healthy, and the order was lost between them."'},
    ],
    'questions': [
        Q(1, 'E', 'event', 'Conceptual', 'What is the difference between an event and a command?', 'Fact or request.', 'An event states something that has happened and cannot be refused. A command asks for something and can be refused.', 'An event may have many readers, a command has one receiver.', 'None needed.', 'Naming a request like an event, such as "SendEmailEvent".', 'Happened, or please do.'),
        Q(2, 'E', 'style', 'Multiple choice', 'Which kind of event suits a consumer that needs the complete history without calling the owner?', 'Everything inside.', 'A state event with a version.', 'It carries the object after each change.', 'Business events, if they contain the needed data.', 'Choosing thin events, as they are small.', 'History needs content in the event.', '#diagrams',
          options=['A thin event', 'A state event with a version', 'A command', 'A nightly file'], answer=1),
        Q(3, 'E', 'twice', 'Conceptual', 'Why must a consumer expect the same event twice?', 'What if the confirmation is lost?', 'If a consumer stops after its work and before its confirmation, the event is delivered again. This is called at-least-once delivery.', 'The alternative would be to lose events.', 'None needed.', 'Believing that it happens only with bad systems.', 'Repeats are normal, plan for them.'),
        Q(4, 'E', 'compact', 'Conceptual', 'What does a compacted log keep?', 'Last per key.', 'At least the last event of each key. Older ones may be removed.', 'It is enough for the current state, and not for a history.', 'None needed.', 'Using it as an archive.', 'Current state, not history.'),
        Q(5, 'I', 'history', 'Debugging', 'In an order history, many orders show the same status several times and skip others. The events are thin. What happened?', 'When was the question asked?', 'The consumer asked the owner after the event, and received the state of that later moment. Fast changes disappear. Put the state into the event, or ask for a certain version.', 'A question now is answered '
          'with now.', 'Read the changes from the database log.', 'Making the consumer faster, which only hides the problem.', 'Thin events lose the moment.', '#scenarios'),
        Q(6, 'I', 'coding', 'Coding', 'Write a handler that keeps the newest state per key and returns whether the event was used.', 'Compare versions.', "def handle(state, event):\n    old = state.get(event['key'])\n    if old and event['version'] <= old['version']:\n        return False\n    state[event['key']] = event\n    return True", 'Repeated and late events are both ignored by one condition.', 'A MERGE with a condition on the '
          'version.', 'Comparing times of arrival.', 'Newer version, or ignore.', '#lab', output="After versions 1, 3, 2, 3 of key A, the state has version 3 and the results are True, True, False, False."),
        Q(7, 'I', 'effect', 'Scenario', 'A consumer sends a letter for each OrderShipped. The version check protects the state. Does it protect the letters?', 'State or effect.', 'Not by itself. The effect happens outside the table. Store the id of each event whose letter was ordered, together with the order for the letter, in one transaction, and give the letter service the same id.', 'A '
          'repeated state is harmless, a repeated letter is not.', 'Let the letter service refuse an id that it already knows.', 'Trusting that repeats are rare.', 'Effects need a memory of what has been done.', '#lab'),
        Q(8, 'I', 'cdc', 'Scenario', 'A team wants to publish the changes of its order table directly to all consumers. What speaks for it, and what against?', 'Your table becomes public.', 'For: quick, complete, no change to the application. Against: internal columns and names become a public interface, and one business step may appear as five row changes. Use it as input, and turn it into public '
          'events in a step of its own.', 'Consumers should depend on an agreement and not on a table.', 'An outbox table with the public events.', 'Publishing the raw changes and promising never to change the table.', 'Capture inside, publish an agreement outside.', '#concepts'),
        Q(9, 'A', 'sql', 'SQL', 'event("key", version, status) holds all order events. Find orders in which a version is missing.', 'Highest against count.', 'SELECT "key", max(version) AS last_version, count(DISTINCT version) AS received\nFROM event\nGROUP BY "key"\nHAVING max(version) <> count(DISTINCT version)\nORDER BY "key";', 'Versions start at 1 and have no gaps, so both values must be equal.', 'lag() to show where the gap '
          'is.', 'Counting rows without DISTINCT, where a repeat hides a gap.', 'Versions let a reader notice a loss.', '#lab', output='For A1 with versions 1, 3, 3: A1, 3, 2.'),
        Q(10, 'A', 'join-late', 'Architecture design', 'A new analytics team needs three years of order events. The log keeps 30 days. What do you offer?', 'Past, then present.', 'The stored events from the platform\'s bronze layer, in the same format, followed by the live log from a known position. Overlap by a day and let the version check remove the repeats.', 'An overlap is '
          'safe, a gap is not.', 'A current snapshot plus events from now on, if they need no history.', 'Extending the log for everyone to three years without a look at the cost.', 'Archive, overlap, live.', '#concepts'),
        Q(11, 'A', 'partition', 'Scenario', 'Events of one order arrive in the wrong order, although the log keeps the order. What can be the reason?', 'Order within what?', 'The order is kept only within a partition. The events may have different keys and so be in different partitions, the producer may send again after an error, or the consumer processes in parallel. Use the order '
          'number as the key, and still compare versions.', 'The order across partitions is not defined.', 'Process each key by one worker.', 'Relying on the log alone.', 'Same key for order, version for safety.', '#concepts'),
        Q(12, 'A', 'evolve', 'Scenario', 'OrderPaid must get a new required field. Forty consumers read it. How do you proceed?', 'Add, move, remove.', 'Add it as optional first, so that old readers continue to work. Fill it in all new events, tell the consumers from the register, and make it required for the producer only. For a change of meaning, publish a new version beside the old one for a '
          'limited time.', 'Readers move at their own speed.', 'A schema registry that refuses incompatible changes.', 'Changing the meaning of an existing field.', 'Adding is safe, changing meaning is not.', '#scenarios'),
        Q(13, 'X', 'when-not', 'Technology selection', 'Name three cases in which you would not use events, and what you would use.', 'Answer, control, simplicity.', 'A question that needs an answer at once, such as "is this card valid?": a call. A process with strict order and money at stake: one component in control, perhaps publishing events about it. Two systems that exchange a file '
          'once a night: the file.', 'Events trade a simple flow for independence.', 'Mix: call for the answer, event for the fact.', 'Turning a call into two events that wait for each other.', 'Use events where independence is worth it.', '#decision'),
        Q(14, 'X', 'personal', 'Architecture design', 'State events contain names and addresses, and the log is kept for a year. A customer wants to be erased. What do you do?', 'Copies everywhere.', 'Keep personal fields out of general events and publish a key, with the details available from the owner or in a restricted topic. Or encrypt them with one key per person, and destroy it. Publish an '
          'event "customer erased" to which all consumers must react, and check that they did.', 'A state event makes many copies.', 'Compaction with an empty event for the key, if the topic allows it.', 'Forgetting the consumers\' own tables.', 'Fewer copies, a key to destroy, and proof.', '#concepts'),
        Q(15, 'X', 'critique', 'Open-ended', 'After two years of events, a company finds changes harder than before. How can this be, and what would you look at?', 'Where did the coupling go?', 'Events copied internal tables, so each change affects everyone. No register exists, so nobody dares to remove anything. Processes are spread over services without an overview. I would look at the '
          'content of the ten most-read events, their consumers and the time needed for a change. Then introduce agreements, versions and an overview of processes.', 'Coupling has moved from calls into content.', 'Bring some processes back under one component.', 'Blaming the message system.', 'Look at content, consumers and overview.', '#concepts'),
    ],
    'mistakes': [
        M('Thin events for a history', 'They are small and safe.', 'Repeated states, and steps that are missing.', 'Carry the state or the facts.', 'Consumers that need only the present.'),
        M('Trusting the order of arrival', 'It works in tests.', 'Old states win.', 'Compare versions from the producer.', 'None.'),
        M('Publishing the internal table', 'Change capture makes it easy.', 'A column change breaks others.', 'A step that creates public events.', 'A private feed into your own bronze layer.'),
        M('No list of consumers', 'The producer need not know them.', 'Surprises after a change.', 'A register from access data.', 'None.')],
    'decision': {'intro': 'What should go into the event?', 'rows': [
        ('Consumers copy the data', 'Whole state, with a version', 'No calls, late readers welcome.'),
        ('The step itself matters', 'Business event with its facts', 'Meaning stays visible.'),
        ('Content is confidential', 'Thin event and a controlled call', 'The owner checks each reader.'),
        ('An answer is needed now', 'A call, not an event', 'Events do not answer.'),
        ('Only the current state matters', 'State events in a compacted log', 'New readers start quickly.')]},
    'assessment': {
        'quiz': [
            Z('Thin', 'Why did the thin style record "shipped" three times?', ['The owner answered with the state of now', 'The event was repeated three times', 'The order was shipped three times', 'The log was compacted'], 'The question came later than the change.'),
            Z('Version', 'Who should assign the version of an order event?', ['The producer', 'The consumer', 'The log', 'The operator'], 'Only it knows which change came first.'),
            Z('Memory', 'Why were 6 items reserved instead of 3?', ['Repeated events were handled again', 'Versions were missing', 'Events came late', 'Stock was counted twice a day'], 'The consumer did not remember what it had done.'),
            Z('Compaction', 'Which events lose data under compaction?', ['Business events that carry only their own facts', 'State events', 'None', 'All events equally'], 'The last one does not contain the earlier facts.'),
            Z('Coupling', 'What does an event remove?', ['The need for the producer to know and wait for its consumers', 'All dependencies', 'The need for contracts', 'The need for monitoring'], 'The dependency on content remains.'),
            Z('Past', 'Why should the data platform store all events itself?', ['The log may not keep them for long', 'It is faster', 'Logs are unreliable', 'It removes repeats'], 'New readers and repairs need the past.')],
        'assignment': '<p>Choose a thing with at least four states, such as a parcel or a claim. Publish its changes in two styles, and build a history, a current-state table and one effect from them. Shuffle and repeat the events and show that all three stay right. Add a reader that joins late, and write the register with the '
                      'fields each reader uses.</p>',
        'scoring': '<p>Quiz: 6 points. Assignment: styles compared with evidence 3, consumers right after shuffling 3, late reader 2, register 2. Pass: 4 of 6 and 7 of 10.</p>', 'pass_mark': 4},
    'revision': {
        'notes': ['An event is a fact.', 'Content decides what others can know.', 'Versions for state, memory for effects.', 'Compaction keeps the present only.', 'Coupling moves into the content.'],
        'terms': [('Thin event', 'Something happened, ask me.'), ('State event', 'The whole object after the change.'), ('Business event', 'What happened, with its facts.'), ('Compaction', 'Keep the last event of each key.'), ('Register', 'Who listens, and to which fields.')],
        'configs': [('Key', 'the business object, such as the order number', 'Keeps order within a partition'), ('Version', 'set by the producer, no gaps', 'Shows late and missing events'), ('Bronze copy', 'all events', 'Independent of log retention')],
        'practices': ['Test with shuffled and repeated events.', 'Publish agreements, not tables.', 'Alert on the step that did not happen.'],
        'talking': ['We asked about the past and got an answer about the present.', 'Loose coupling had hidden the dependency.', 'Every service was healthy, and the order was lost between them.']},
    'references': [
        {'title': 'What do you mean by "Event-Driven"? (Martin Fowler)', 'url': 'https://martinfowler.com/articles/201701-event-driven.html', 'version': '2017', 'note': 'Four different patterns behind one word.'},
        {'title': 'Kafka log compaction (Confluent documentation)', 'url': 'https://docs.confluent.io/kafka/design/log_compaction.html', 'version': 'current', 'note': 'What compaction guarantees, and what not.'},
        {'title': 'Pattern: Transactional outbox (microservices.io)', 'url': 'https://microservices.io/patterns/data/transactional-outbox.html', 'version': 'online', 'note': 'Changing data and publishing an event without losing one of them.'},
        {'title': 'CloudEvents', 'url': 'https://cloudevents.io/', 'version': '1.0', 'note': 'A standard form for the technical fields of an event.'}],
}
