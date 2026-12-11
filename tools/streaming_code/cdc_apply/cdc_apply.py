"""Apply Debezium-style change events to a target table, safely (no broker needed).

Shows the rules a CDC sink needs:
  * op c/r/u upsert the row from `after`; op d deletes it; tombstones (value None) carry no data
  * a per-key version (here the source LSN) makes the apply idempotent and order-safe:
    an event older than what the target already holds is ignored, so replays and
    out-of-order duplicates cannot roll a row back
  * deletes leave a version marker so a late, older update cannot resurrect the row

Run:  python cdc_apply.py
"""

def envelope(op, key, lsn, before=None, after=None):
    """A trimmed Debezium envelope: op, before, after, source.lsn, ts_ms."""
    return {"key": {"account_id": key},
            "value": {"op": op, "before": before, "after": after,
                      "source": {"lsn": lsn, "table": "accounts"}, "ts_ms": 1765350000000 + lsn}}


def tombstone(key):
    return {"key": {"account_id": key}, "value": None}


def apply(events, table=None, versions=None):
    """Return (table, versions, log). table: key -> row; versions: key -> (lsn, deleted)."""
    table = {} if table is None else table
    versions = {} if versions is None else versions
    log = []
    for ev in events:
        k, v = ev["key"]["account_id"], ev["value"]
        if v is None:
            log.append(f"{k}: tombstone (compaction marker), nothing to apply")
            continue
        lsn = v["source"]["lsn"]
        seen = versions.get(k, (-1, False))[0]
        if lsn <= seen:
            log.append(f"{k}: op={v['op']} lsn={lsn} skipped (already at lsn {seen})")
            continue
        if v["op"] in ("c", "r", "u"):
            table[k] = dict(v["after"])
            versions[k] = (lsn, False)
            log.append(f"{k}: op={v['op']} lsn={lsn} upsert balance={v['after']['balance']}")
        elif v["op"] == "d":
            table.pop(k, None)
            versions[k] = (lsn, True)
            log.append(f"{k}: op=d lsn={lsn} delete (version kept)")
        else:
            raise ValueError(f"unknown op {v['op']!r} for {k}")
    return table, versions, log


SNAPSHOT = [envelope("r", "ACC-1", 100, after={"account_id": "ACC-1", "balance": 500}),
            envelope("r", "ACC-2", 101, after={"account_id": "ACC-2", "balance": 80})]
STREAM = [
    envelope("u", "ACC-1", 205, before={"balance": 500}, after={"account_id": "ACC-1", "balance": 450}),
    envelope("c", "ACC-3", 210, after={"account_id": "ACC-3", "balance": 0}),
    envelope("d", "ACC-2", 220, before={"account_id": "ACC-2", "balance": 80}),
    tombstone("ACC-2"),
    envelope("u", "ACC-1", 230, before={"balance": 450}, after={"account_id": "ACC-1", "balance": 300}),
]
# replay after a crash re-delivers the last three events, plus a late duplicate of an old update
REPLAY = STREAM[2:] + [
    envelope("u", "ACC-1", 205, before={"balance": 500}, after={"account_id": "ACC-1", "balance": 450}),
    envelope("u", "ACC-2", 215, before={"balance": 90}, after={"account_id": "ACC-2", "balance": 80}),
]


def main():
    table, versions, log = apply(SNAPSHOT)
    print("== initial snapshot (op=r)")
    print("\n".join(log))
    table, versions, log = apply(STREAM, table, versions)
    print("\n== streaming changes")
    print("\n".join(log))
    print("table:", sorted((k, r["balance"]) for k, r in table.items()))
    table, versions, log = apply(REPLAY, table, versions)
    print("\n== replay after restart + late out-of-order events")
    print("\n".join(log))
    print("table:", sorted((k, r["balance"]) for k, r in table.items()))


if __name__ == "__main__":
    main()
