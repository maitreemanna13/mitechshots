"""Kafka Connect and schema registry lab: compatibility modes, the wire format, SMTs and dead letter queues.

    python connect_lab.py

Pure Python, no Kafka, Connect or registry needed.
"""
from compat import check, frame, unframe
from connect_model import TaskFailed, insert_field, mask_field, replace_field, run_sink

V1 = [{'name': 'payment_id', 'type': 'string'}, {'name': 'amount', 'type': 'double'},
      {'name': 'currency', 'type': 'string'}]
CHANGES = {
    'add channel with default':  V1 + [{'name': 'channel', 'type': 'string', 'default': 'web'}],
    'add merchant, no default':  V1 + [{'name': 'merchant', 'type': 'string'}],
    'remove currency (no default)': V1[:2],
    'amount double -> string':   [V1[0], {'name': 'amount', 'type': 'string'}, V1[2]],
    'amount int -> long (from an int v1)': None,
}
MODES = ['BACKWARD', 'FORWARD', 'FULL']


def compatibility():
    print('== 1. Is each change allowed? (against v1) ==')
    print(f'{"change":38s}' + ''.join(f'{m:>10s}' for m in MODES))
    for name, new in CHANGES.items():
        history = [V1]
        if new is None:
            history = [[V1[0], {'name': 'amount', 'type': 'int'}, V1[2]]]
            new = [V1[0], {'name': 'amount', 'type': 'long'}, V1[2]]
        cells = ['ok' if not check(m, new, history) else 'REJECT' for m in MODES]
        print(f'{name:38s}' + ''.join(f'{c:>10s}' for c in cells))
    print('\nwhy "remove currency" fails FORWARD:')
    for p in check('FORWARD', CHANGES['remove currency (no default)'], [V1]):
        print(f'  {p}')


def transitive():
    print('\n== 2. BACKWARD versus BACKWARD_TRANSITIVE ==')
    v2 = V1 + [{'name': 'channel', 'type': 'string', 'default': 'web'}]
    v3 = V1 + [{'name': 'channel', 'type': 'string'}]          # the default is dropped
    for mode in ('BACKWARD', 'BACKWARD_TRANSITIVE'):
        problems = check(mode, v3, [V1, v2])
        print(f'{mode:20s} v3: ' + ('ok' if not problems else 'REJECT - ' + '; '.join(problems)))


def wire_format():
    print('\n== 3. Wire format: magic byte, schema ID, payload ==')
    msg = frame(42, b'{"payment_id":"p1"}')
    print(f'first 5 bytes: {msg[:5].hex(" ")}  -> schema ID {unframe(msg)[0]}')
    try:
        unframe(b'{"payment_id":"p1"}')
    except ValueError as e:
        print(f'plain JSON read by a registry deserialiser: {e}')


def sink():
    print('\n== 4. Sink connector: transforms and error handling ==')
    messages = ['{"payment_id":"p1","amount":20.0,"card":"4111111111111111","src":"pos"}',
                '{"payment_id":"p2","amount":75.5,"card":"5500000000000004","src":"web"}',
                'not json',
                '{"payment_id":"p4","amount":5.0,"card":"4000000000000002","src":"app"}',
                '[1, 2]']
    chain = [mask_field(['card']), replace_field(renames={'src': 'channel'}), insert_field('pipeline', 'payments-v1')]
    try:
        run_sink(messages, chain)
    except TaskFailed as e:
        print(f'errors.tolerance=none: task FAILED at {e}')
    rows = run_sink(messages, chain, tolerance='all')
    print(f'errors.tolerance=all, no DLQ: {len(rows)} rows written, 2 records silently dropped')
    dlq = []
    rows = run_sink(messages, chain, tolerance='all', dlq=dlq)
    print(f'errors.tolerance=all with DLQ: {len(rows)} rows written, {len(dlq)} in the DLQ')
    for d in dlq:
        print(f'  DLQ offset {d["offset"]}: {d["error"]}  {d["raw"]!r}')
    print(f'first row: {rows[0]}')


if __name__ == '__main__':
    compatibility()
    transitive()
    wire_format()
    sink()
