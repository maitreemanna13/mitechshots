"""File-backed stand-in for the Firehose client, usable from Spark executor processes (local runs only).

Accepted records are appended to <dir>/delivered.jsonl and every request is logged to <dir>/requests.log.
Failures are injected per transaction id:
  FAIL_ONCE   fails the first time it is seen (a throttled record, recovered by the retry)
  OUTAGE      fails every time while the file <dir>/OUTAGE exists (Firehose unavailable)
"""
import json
import os

FAIL_ONCE = {"T2"}
OUTAGE = {"T7"}


class FileFirehose:
    def __init__(self, folder):
        self.folder = folder

    def _log(self, line):
        with open(os.path.join(self.folder, "requests.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def put_record_batch(self, DeliveryStreamName, Records):
        outage = os.path.exists(os.path.join(self.folder, "OUTAGE"))
        responses, ids, accepted = [], [], []
        for r in Records:
            tid = json.loads(r["Data"])["transaction_id"]
            seen = os.path.join(self.folder, "seen-" + tid)
            fail = (tid in OUTAGE and outage) or (tid in FAIL_ONCE and not os.path.exists(seen))
            open(seen, "a").close()
            if fail:
                responses.append({"ErrorCode": "ServiceUnavailableException", "ErrorMessage": "Slow down."})
                ids.append(tid + "!")
            else:
                responses.append({"RecordId": tid})
                ids.append(tid)
                accepted.append(r["Data"].decode("utf-8"))
        with open(os.path.join(self.folder, "delivered.jsonl"), "a", encoding="utf-8") as f:
            f.writelines(accepted)
        failed = sum(1 for x in ids if x.endswith("!"))
        self._log(f"PutRecordBatch [{', '.join(ids)}]  FailedPutCount={failed}")
        return {"FailedPutCount": failed, "Encrypted": False, "RequestResponses": responses}
