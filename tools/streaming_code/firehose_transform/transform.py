"""Amazon Data Firehose Lambda transformation, run locally on a sample event."""
import base64
import json
from datetime import datetime, timezone


def handler(event, context):
    output = []
    for record in event["records"]:
        try:
            payload = json.loads(base64.b64decode(record["data"]))
        except ValueError:                       # not JSON: keep it for the processing-failed folder
            output.append({"recordId": record["recordId"], "result": "ProcessingFailed",
                           "data": record["data"]})
            continue
        if payload.get("amount", 0) <= 0:        # filter: drop zero or negative amounts
            output.append({"recordId": record["recordId"], "result": "Dropped",
                           "data": record["data"]})
            continue
        payload["processed_at"] = datetime.now(timezone.utc).isoformat()
        output.append({
            "recordId": record["recordId"],
            "result": "Ok",
            "data": base64.b64encode(json.dumps(payload).encode()).decode(),
        })
    return {"records": output}


def sample_event(bodies):
    enc = lambda b: base64.b64encode(b.encode()).decode()
    return {"records": [{"recordId": f"r{i}", "data": enc(b)} for i, b in enumerate(bodies, 1)]}


if __name__ == "__main__":
    event = sample_event(['{"order_id": 1, "amount": 49.99}',
                          '{"order_id": 2, "amount": 0}',
                          'not json'])
    for r in handler(event, None)["records"]:
        body = base64.b64decode(r["data"]).decode().strip()
        if r["result"] == "Ok":                  # the timestamp changes every run
            body = json.dumps({k: v for k, v in json.loads(body).items() if k != "processed_at"})
            body += "  + processed_at"
        print(f'{r["recordId"]}  {r["result"]:<16} {body}')
