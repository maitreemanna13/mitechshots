"""Exercise 2: turn change events into a current table, although they arrive repeated and out of order."""


def apply_changes(table, changes):
    """table: {id: {"lsn": int, "deleted": bool, "row": dict or None}}. Each change has id, op, lsn and row."""
    for c in changes:
        current = table.get(c["id"])
        if current and current["lsn"] >= c["lsn"]:
            continue                                    # older than, or the same as, what we already have
        table[c["id"]] = {"lsn": c["lsn"], "deleted": c["op"] == "d", "row": c.get("row")}
    return table


def live_rows(table):
    return {k: v["row"] for k, v in table.items() if not v["deleted"]}


if __name__ == "__main__":
    events = [
        {"id": 1, "op": "c", "lsn": 10, "row": {"status": "NEW"}},
        {"id": 1, "op": "u", "lsn": 30, "row": {"status": "PAID"}},
        {"id": 1, "op": "u", "lsn": 20, "row": {"status": "CHECKED"}},      # late: must not win
        {"id": 2, "op": "c", "lsn": 11, "row": {"status": "NEW"}},
        {"id": 2, "op": "d", "lsn": 40},
        {"id": 2, "op": "u", "lsn": 35, "row": {"status": "PAID"}},         # late: must not bring the row back
    ]
    print(live_rows(apply_changes({}, events)))
