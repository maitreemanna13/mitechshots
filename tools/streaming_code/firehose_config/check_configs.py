"""Check every CreateDeliveryStream request in this folder against the
AWS service model in botocore. Runs offline: no credentials, no AWS call.

Checked: field names, nesting, types, required fields, allowed values and
minimums. Not checked: maximums, rules between fields, whether the roles,
buckets and domains exist, and whether the role has enough permissions.
"""
import glob
import json
import os

import botocore
import botocore.session
from botocore.validate import ParamValidator

HERE = os.path.dirname(os.path.abspath(__file__))
model = botocore.session.get_session().get_service_model("firehose")
shape = model.operation_model("CreateDeliveryStream").input_shape


def enum_errors(value, shape, path=""):
    """ParamValidator skips enum values, so compare them here."""
    if shape.type_name == "structure":
        return [e for k, v in value.items() for e in enum_errors(v, shape.members[k], f"{path}.{k}")]
    if shape.type_name == "list":
        return [e for v in value for e in enum_errors(v, shape.member, path + "[]")]
    allowed = getattr(shape, "enum", [])
    return [f"{path}: {value} not in {allowed}"] if allowed and value not in allowed else []


print("botocore", botocore.__version__)
for path in sorted(glob.glob(os.path.join(HERE, "*.json"))):
    with open(path, encoding="utf-8") as f:
        request = json.load(f)
    report = ParamValidator().validate(request, shape)
    errors = [report.generate_report()] if report.has_errors() else enum_errors(request, shape)
    print(f"{'valid  ' if not errors else 'INVALID'} {os.path.basename(path):<28} {'; '.join(errors)}".rstrip())
