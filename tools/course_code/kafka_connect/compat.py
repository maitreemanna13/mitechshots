"""Schema compatibility checks in the style of a schema registry, for Avro-like record schemas.

A schema here is a list of fields: {'name': ..., 'type': 'string' | 'int' | 'long' | 'float' | 'double' | 'boolean'
| 'bytes', 'default': ... (optional), 'nullable': bool (optional)}. The rules follow Avro schema resolution, reduced
to the cases that decide most real compatibility failures:

* a field the reader expects but the writer did not write must have a default in the reader schema;
* a field the writer wrote but the reader does not know is ignored;
* a type may change only by Avro promotion (int -> long -> float -> double, string <-> bytes).

BACKWARD:  the new schema can read data written with the previous schema, so consumers can be upgraded first.
FORWARD:   the previous schema can read data written with the new schema, so producers can be upgraded first.
FULL:      both. *_TRANSITIVE: checked against every earlier version, not only the latest.
"""
import struct

PROMOTIONS = {('int', 'long'), ('int', 'float'), ('int', 'double'), ('long', 'float'), ('long', 'double'),
              ('float', 'double'), ('string', 'bytes'), ('bytes', 'string')}


def can_read(reader, writer):
    """Problems when data written with `writer` is read with `reader` (empty list = compatible)."""
    problems = []
    w = {f['name']: f for f in writer}
    for f in reader:
        if f['name'] not in w:
            if 'default' not in f:
                problems.append(f"reader field '{f['name']}' has no default and is missing from the data")
        elif f['type'] != w[f['name']]['type'] and (w[f['name']]['type'], f['type']) not in PROMOTIONS:
            problems.append(f"field '{f['name']}' {w[f['name']]['type']} cannot be read as {f['type']}")
    return problems


def check(mode, new, history):
    """Problems registering `new` under `mode` given earlier versions `history` (oldest first)."""
    against = history if mode.endswith('_TRANSITIVE') else history[-1:]
    base = mode.replace('_TRANSITIVE', '')
    problems = []
    for i, old in enumerate(against):
        version = (len(history) - len(against)) + i + 1
        if base in ('BACKWARD', 'FULL'):
            problems += [f'v{version} data, new reader: {p}' for p in can_read(new, old)]
        if base in ('FORWARD', 'FULL'):
            problems += [f'new data, v{version} reader: {p}' for p in can_read(old, new)]
    return problems


def frame(schema_id: int, payload: bytes) -> bytes:
    """Schema-registry wire format used by Confluent serialisers: magic byte 0, 4-byte big-endian schema ID,
    then the serialised payload."""
    return b'\x00' + struct.pack('>I', schema_id) + payload


def unframe(message: bytes):
    if not message or message[0] != 0:
        raise ValueError('unknown magic byte: not written by a schema-registry serialiser')
    return struct.unpack('>I', message[1:5])[0], message[5:]
