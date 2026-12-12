"""Amazon Data Firehose Lambda transformation for banking transactions.

For every record in the batch Firehose sends, the function returns the same recordId with a result:
  Ok                the cleaned record, base64-encoded (newline-terminated JSON, since Firehose concatenates)
  Dropped           filtered on purpose (test traffic); Firehose counts it as processed and does not deliver it
  ProcessingFailed  could not be decoded or failed validation; Firehose writes the original record to the
                    processing-failed error prefix in S3, so nothing is lost
Steps: base64 decode, JSON parse, validate, cleanse, derive columns, mask personal data, encode.
Logs one JSON summary line per invocation (CloudWatch Logs) and the reason for each failure, never the payload.

Set PARTITION_KEYS=true only on a stream with dynamic partitioning that takes its keys from this Lambda:
then each Ok record also carries metadata.partitionKeys for !{partitionKeyFromLambda:...} prefixes.
"""
import base64
import json
import logging
import os
import re
from datetime import datetime, timezone

log = logging.getLogger()
log.setLevel(logging.INFO)

REQUIRED = ("transaction_id", "account_id", "transaction_amount", "currency", "event_time")
CURRENCIES = {"INR", "USD", "EUR", "GBP"}


class Invalid(ValueError):
    pass


def mask_card(number):
    digits = re.sub(r"\D", "", str(number))
    return "*" * (len(digits) - 4) + digits[-4:] if len(digits) >= 8 else "****"


def mask_email(email):
    user, _, domain = str(email).partition("@")
    return (user[:1] + "***@" + domain) if domain else "***"


def parse_time(value):
    t = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise Invalid("event_time has no time zone")
    return t.astimezone(timezone.utc)


def amount_band(amount):
    return "small" if amount < 1000 else "medium" if amount < 10000 else "large"


def transform(txn, arrival_ms):
    """Validate and clean one transaction. Returns the new record, None to drop it, or raises Invalid."""
    if not isinstance(txn, dict):
        raise Invalid("not a JSON object")
    if str(txn.get("transaction_status", "")).upper() == "TEST":
        return None
    missing = [f for f in REQUIRED if txn.get(f) in (None, "")]
    if missing:
        raise Invalid("missing " + ",".join(missing))
    try:
        amount = round(float(txn["transaction_amount"]), 2)
    except (TypeError, ValueError):
        raise Invalid("transaction_amount is not a number")
    if amount <= 0:
        raise Invalid("transaction_amount must be positive")
    currency = str(txn["currency"]).strip().upper()
    if currency not in CURRENCIES:
        raise Invalid("unknown currency " + currency)
    try:
        event_time = parse_time(txn["event_time"])
    except Invalid:
        raise
    except ValueError:
        raise Invalid("bad event_time")

    out = {k: (v.strip() if isinstance(v, str) else v) for k, v in txn.items()}
    out.update(transaction_amount=amount, currency=currency,
               event_time=event_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
               event_date=event_time.strftime("%Y-%m-%d"),
               amount_band=amount_band(amount),
               firehose_arrival_time=datetime.fromtimestamp(arrival_ms / 1000, timezone.utc)
                                             .strftime("%Y-%m-%dT%H:%M:%SZ"))
    if "card_number" in out:
        out["card_number"] = mask_card(out["card_number"])
    if "customer_email" in out:
        out["customer_email"] = mask_email(out["customer_email"])
    return out


def handler(event, context):
    with_keys = os.environ.get("PARTITION_KEYS") == "true"
    output, counts = [], {"Ok": 0, "Dropped": 0, "ProcessingFailed": 0}
    for record in event["records"]:
        rid = record["recordId"]
        try:
            txn = json.loads(base64.b64decode(record["data"], validate=True))
            clean = transform(txn, record.get("approximateArrivalTimestamp", 0))
        except ValueError as e:                     # Invalid, json.JSONDecodeError and binascii.Error
            reason = str(e) if isinstance(e, Invalid) else "not base64-encoded JSON"
            log.warning(json.dumps({"recordId": rid, "result": "ProcessingFailed", "reason": reason}))
            output.append({"recordId": rid, "result": "ProcessingFailed", "data": record["data"]})
            counts["ProcessingFailed"] += 1
            continue
        if clean is None:
            output.append({"recordId": rid, "result": "Dropped", "data": record["data"]})
            counts["Dropped"] += 1
            continue
        body = (json.dumps(clean, separators=(",", ":"), sort_keys=True) + "\n").encode("utf-8")
        item = {"recordId": rid, "result": "Ok", "data": base64.b64encode(body).decode("ascii")}
        if with_keys:
            item["metadata"] = {"partitionKeys": {"event_date": clean["event_date"]}}
        output.append(item)
        counts["Ok"] += 1
    log.info(json.dumps({"invocationId": event.get("invocationId"), "records": len(event["records"]), **counts}))
    return {"records": output}


def sample_event(bodies, arrival_ms=1796119260000):
    """A Firehose transformation event with the given record payloads (arrival 2026-12-01 10:01:00 UTC)."""
    enc = lambda b: base64.b64encode(b.encode("utf-8")).decode("ascii")
    return {"invocationId": "inv-0001",
            "deliveryStreamArn": "arn:aws:firehose:ap-south-1:123456789012:deliverystream/bank-txn-to-s3",
            "region": "ap-south-1",
            "records": [{"recordId": f"r{i}", "approximateArrivalTimestamp": arrival_ms, "data": enc(b)}
                        for i, b in enumerate(bodies, 1)]}


SAMPLES = [
    '{"transaction_id": " T1 ", "account_id": "A-101", "transaction_amount": " 250.50 ", "currency": "inr", '
    '"event_time": "2026-12-01T15:30:10+05:30", "card_number": "4111 1111 1111 1234", '
    '"customer_email": "asha.rao@example.com"}',
    '{"transaction_id": "T2", "account_id": "A-102", "transaction_amount": 12500, "currency": "USD", '
    '"event_time": "2026-12-01T10:00:40Z"}',
    '{"transaction_id": "HC-1", "account_id": "A-000", "transaction_amount": 1, "currency": "INR", '
    '"event_time": "2026-12-01T10:00:41Z", "transaction_status": "TEST"}',
    '{"transaction_id": "T4", "account_id": "A-101", "currency": "INR", "event_time": "2026-12-01T10:00:50Z"}',
    '{"transaction_id": "T5", "account_id": "A-103", "transaction_amount": -20, "currency": "INR", '
    '"event_time": "2026-12-01T10:00:55Z"}',
    '{"transaction_id": "T3", "customer_id": "C-103", "transaction_amount": ',
]

if __name__ == "__main__":
    import sys
    logging.basicConfig(stream=sys.stdout, format="LOG %(levelname)s %(message)s", force=True)
    log.setLevel(logging.INFO)
    for r in handler(sample_event(SAMPLES), None)["records"]:
        if r["result"] == "Ok":
            body = base64.b64decode(r["data"]).decode().strip()
        else:
            body = "(original record returned unchanged)"
        print(f'{r["recordId"]}  {r["result"]:<16} {body}')
