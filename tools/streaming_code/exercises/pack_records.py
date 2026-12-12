"""Exercise 6: join small events, so that Firehose's 5 KB billing steps are used well."""
import json
import math

STEP = 5 * 1024


def pack(events, limit=STEP):
    """Join events as newline-terminated JSON into records of at most limit bytes, keeping their order."""
    records, buffer = [], b""
    for event in events:
        line = json.dumps(event, separators=(",", ":")).encode() + b"\n"
        if len(line) > limit:
            raise ValueError(f"one event has {len(line)} bytes, the limit is {limit}")
        if len(buffer) + len(line) > limit:
            records.append(buffer)
            buffer = b""
        buffer += line
    return records + ([buffer] if buffer else [])


def billed_bytes(records):
    return sum(math.ceil(len(r) / STEP) * STEP for r in records)


if __name__ == "__main__":
    events = [{"id": i, "payload": "x" * 480} for i in range(1_000)]
    single, packed = pack(events, limit=600), pack(events)
    print(f"one event per record: {len(single):>5} records, {billed_bytes(single):>9,} bytes billed")
    print(f"packed:               {len(packed):>5} records, {billed_bytes(packed):>9,} bytes billed")
