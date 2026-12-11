"""A simplified Avro-style compatibility checker for flat record schemas (no broker or registry needed).

Rule (Avro schema resolution, simplified to flat records with primitive types):
  a READER schema can read data written with a WRITER schema if every reader field either
  exists in the writer with the same type, or has a default value. Writer fields the reader
  does not know are ignored.

Registry modes, as Confluent Schema Registry defines them for one previous version:
  BACKWARD  new schema reads data written with the old one   -> upgrade consumers first
  FORWARD   old schema reads data written with the new one   -> upgrade producers first
  FULL      both

Real registries also handle nested types, unions, aliases, type promotion and the
*_TRANSITIVE variants (check against all earlier versions). Use the registry's own check in CI.

Run:  python compat.py
"""

V1 = {"name": "CardTransaction", "fields": [
    {"name": "transaction_id", "type": "string"},
    {"name": "account_id", "type": "string"},
    {"name": "transaction_amount", "type": "double"},
    {"name": "currency", "type": "string"},
]}


def evolve(base, add=(), remove=(), retype=()):
    fields = [dict(f) for f in base["fields"] if f["name"] not in remove]
    for name, typ in retype:
        for f in fields:
            if f["name"] == name:
                f["type"] = typ
    return {"name": base["name"], "fields": fields + [dict(a) for a in add]}


def can_read(reader, writer):
    """Return the list of problems; empty means the reader can decode the writer's data."""
    w = {f["name"]: f for f in writer["fields"]}
    problems = []
    for f in reader["fields"]:
        if f["name"] in w:
            if w[f["name"]]["type"] != f["type"]:
                problems.append(f"{f['name']}: type {w[f['name']]['type']} -> {f['type']}")
        elif "default" not in f:
            problems.append(f"{f['name']}: missing in writer and has no default")
    return problems


def check(old, new):
    backward = can_read(new, old)          # new consumers read old data
    forward = can_read(old, new)           # old consumers read new data
    return {"BACKWARD": not backward, "FORWARD": not forward, "FULL": not backward and not forward,
            "why": backward + forward}


CHANGES = [
    ("add merchant_id WITH default", evolve(V1, add=[{"name": "merchant_id", "type": "string", "default": ""}])),
    ("add merchant_id WITHOUT default", evolve(V1, add=[{"name": "merchant_id", "type": "string"}])),
    ("remove currency (no default in v1)", evolve(V1, remove=["currency"])),
    ("change amount double -> string", evolve(V1, retype=[("transaction_amount", "string")])),
]


def main():
    print(f"{'change from v1':38} BACKWARD FORWARD FULL")
    for label, new in CHANGES:
        r = check(V1, new)
        flags = "  ".join(f"{'yes' if r[m] else 'no':>7}" for m in ("BACKWARD", "FORWARD", "FULL"))
        print(f"{label:38} {flags}")
        for w in r["why"]:
            print(f"{'':40}- {w}")


if __name__ == "__main__":
    main()
