"""Which Avro schema changes are backward or forward compatible? Write with one schema, read with another."""
import io
from fastavro import parse_schema, schemaless_writer, schemaless_reader
def S(fields): return parse_schema({"type": "record", "name": "Customer", "fields": fields})
V1 = [{"name": "id", "type": "string"}, {"name": "email", "type": "string"}, {"name": "visits", "type": "int"}]
CHANGES = {
 'add field with default':      V1 + [{"name": "tier", "type": "string", "default": "Bronze"}],
 'add field without default':   V1 + [{"name": "tier", "type": "string"}],
 'remove field (no default)':   [f for f in V1 if f["name"] != "email"],
 'remove field that had default': None,
 'widen int to long':           [V1[0], V1[1], {"name": "visits", "type": "long"}],
 'narrow to int (from long)':   None,
 'rename without alias':        [V1[0], {"name": "email_address", "type": "string"}, V1[2]],
 'rename with alias':           [V1[0], {"name": "email_address", "type": "string", "aliases": ["email"]}, V1[2]],
 'make field optional (union)': [V1[0], {"name": "email", "type": ["null", "string"], "default": None}, V1[2]],
 'change string to int':        [V1[0], V1[1], {"name": "visits", "type": "string"}],
}
def rec(fields):
    r = {"id": "C100", "email": "asha@example.com", "visits": 3, "tier": "Gold", "email_address": "asha@example.com"}
    return {f["name"]: r[f["name"]] for f in fields}
def can_read(writer_fields, reader_fields):
    buf = io.BytesIO(); schemaless_writer(buf, S(writer_fields), rec(writer_fields)); buf.seek(0)
    try:
        out = schemaless_reader(buf, S(writer_fields), S(reader_fields)); return 'OK', out
    except Exception as e:
        return 'FAILS', type(e).__name__
V1d = V1[:1] + [{"name": "email", "type": "string", "default": ""}] + V1[2:]
for name, new in CHANGES.items():
    old = V1
    if name == 'remove field that had default':
        old, new = V1d, [f for f in V1d if f["name"] != "email"]
    if name == 'narrow to int (from long)':
        old, new = [V1[0], V1[1], {"name": "visits", "type": "long"}], V1
    b = can_read(old, new)       # new reader, old data  = BACKWARD
    f = can_read(new, old)       # old reader, new data  = FORWARD
    print(f"{name:32} backward={b[0]:5} forward={f[0]:5}  {b[1] if b[0]=='OK' else b[1]}")
