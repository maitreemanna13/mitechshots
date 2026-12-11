"""Group 5e: advanced Flink use cases (brief section 5.5). Code: streaming_code/flink_kafka/usecases_local.py."""
from ui import *
from sec_flink_arch import FD, FLINK_VERIFIED

FRAUD = svg(860, 250, 'A keyed state machine for the small-then-large fraud pattern',
            'Per card: a charge under 100 moves the card from Idle to Armed and registers an event-time timer five '
            'minutes later. A charge of 20,000 or more while Armed emits a fraud alert and returns to Idle. If the timer '
            'fires first, the state is cleared and the card returns to Idle.',
            box(40, 90, 170, 64, 'Idle', 'no state for the card') +
            box(340, 90, 190, 64, 'Armed', 'small_at = ts; timer +5 min', '#fbe6d4', '#a9471f') +
            box(660, 90, 170, 64, 'Alert', 'emit, clear state', '#2f2619', '#2f2619', '#fcf8f1') +
            arrow(212, 108, 338, 108, 'charge < 100') +
            arrow(532, 122, 658, 122, 'charge >= 20,000') +
            '<path d="M435 156 C 435 220, 125 220, 125 158" fill="none" stroke="#8a3716" stroke-width="1.8" '
            'stroke-dasharray="6 5" marker-end="url(#ah)"/>' +
            text(280, 214, 'timer fires after 5 min: clear state', 12) +
            '<path d="M745 88 C 745 30, 125 30, 125 88" fill="none" stroke="#8a3716" stroke-width="1.8" '
            'marker-end="url(#ah)"/>' +
            text(435, 40, 'back to Idle', 12))

ENRICH = svg(860, 200, 'Broadcast-state enrichment',
             'Customer profiles are broadcast to every parallel instance and stored in broadcast state. Transactions are '
             'keyed by customer; each instance looks up the profile locally and emits the enriched transaction.',
             box(20, 20, 220, 56, 'Profiles stream', 'small, changes rarely') +
             box(20, 120, 220, 56, 'Transactions', 'keyed by customer_id') +
             arrow(242, 48, 400, 88, 'broadcast to all') + arrow(242, 148, 400, 118, 'key_by') +
             box(402, 74, 240, 64, 'KeyedBroadcastProcessFunction', 'profile lookup in local state', '#fbe6d4', '#a9471f', size=12.5) +
             arrow(644, 106, 700, 106) + box(702, 78, 140, 56, 'Enriched', 'to Kafka'))

CASES = [
 ['Real-time alert', 'Stateless <code>filter</code> on amount', 'Immediately per record', '<code>alert</code>'],
 ['Repeated transaction', '<code>KeyedProcessFunction</code> keyed by card, merchant and amount; event-time timer clears state', '2 minutes', '<code>repeat</code>'],
 ['Fraud pattern (small then large)', 'Keyed state machine with a timer (diagram below)', '5 minutes', '<code>fraud</code>'],
 ['Stream enrichment', 'Broadcast state of customer profiles', 'Per record', '<code>enriched</code>'],
 ['Session analytics', '<code>EventTimeSessionWindows.with_gap(10 min)</code>', '10-minute inactivity gap', '<code>session</code>'],
 ['Customer aggregation, deduplication, late events', 'Covered by the Kafka pipeline above', '1-minute windows, 24-hour TTL', '<a href="#flink-kafka">see above</a>'],
]


def usecases_section():
    src, output = recorded('flink_kafka', 'usecases_local.py')
    blocks = [
     p('Five patterns on one stream of card transactions, in one job. Each pattern is a few lines once keyed state, '
       'timers and windows are available, which is why these workloads are usually given to Flink rather than to a '
       'micro-batch engine. Customer aggregation, stateful deduplication and late-event handling are in the '
       '<a href="#flink-kafka">Kafka pipeline</a> above.'),
     table(['Use case', 'Flink building block', 'Time scope', 'Output label'], CASES),
     figure(FRAUD, 'State lives per card, so millions of cards cost memory only while a card is Armed; the timer '
                   'guarantees the state is removed even if no further charge arrives.'),
     figure(ENRICH, 'Broadcast state suits small, slowly changing reference data. For large tables use an async '
                    'lookup or a temporal join in SQL instead.'),
     code(src, 'local-flink', 'python', 'usecases_local.py'),
     out(output),
     ul(['<strong>alert</strong>: the 85,000 charge fires at once, with no state.',
         '<strong>repeat</strong>: CARD-1 paid M-GROCER 1,250 twice, 65 seconds apart.',
         '<strong>fraud</strong>: CARD-3 made a 49 test charge, then 85,000 two and a half minutes later.',
         '<strong>enriched</strong>: every transaction carries the customer segment and city from broadcast state.',
         '<strong>session</strong>: CARD-1 has two sessions because 23 minutes 50 seconds passed between its charges at '
         '10:01:10 and 10:25:00; a session window ends 10 minutes after its last event, so the first one ends at 10:11:10.']),
     note('Timers use event time, so the rules give the same answer when a day of history is replayed. In a production '
          'job, the timer-based rules also need state TTL or explicit clean-up for keys that never return, and the '
          'thresholds would come from broadcast configuration rather than constants.'),
     refs([('Process function and timers', FD + '/dev/datastream/operators/process_function/'),
           ('Broadcast state pattern', FD + '/dev/datastream/fault-tolerance/broadcast_state/'),
           ('Windows (session windows)', FD + '/dev/datastream/operators/windows/'),
           ('Working with state', FD + '/dev/datastream/fault-tolerance/state/')], FLINK_VERIFIED),
    ]
    return ('flink-use-cases', 'Advanced Flink Use Cases', blocks)
