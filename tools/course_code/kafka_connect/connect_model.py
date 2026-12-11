"""A small model of a Kafka Connect sink task: converter -> transformation chain -> sink, with Connect's error
handling options (errors.tolerance and a dead letter queue). The transformation functions copy the behaviour of
Kafka's built-in SMTs on schemaless (dict) values: ReplaceField (exclude / rename), MaskField and InsertField.
"""
import json


def replace_field(exclude=(), renames=None):
    renames = renames or {}

    def t(value):
        return {renames.get(k, k): v for k, v in value.items() if k not in exclude}
    return t


def mask_field(fields):
    def masked(v):                                     # MaskField replaces with the type's empty value
        return {str: '', int: 0, float: 0.0, bool: False}.get(type(v))

    def t(value):
        return {k: (masked(v) if k in fields else v) for k, v in value.items()}
    return t


def insert_field(static_field, static_value):
    def t(value):
        return dict(value, **{static_field: static_value})
    return t


class TaskFailed(Exception):
    pass


def run_sink(messages, transforms, tolerance='none', dlq=None):
    """Convert (JSON), transform and 'write' each message. Returns rows written.

    tolerance='none': the first bad record fails the task (Connect's default).
    tolerance='all':  bad records are skipped; with a DLQ list they are sent there with the error in a header.
    """
    rows = []
    for offset, raw in enumerate(messages):
        try:
            value = json.loads(raw)                    # the converter stage
            if not isinstance(value, dict):
                raise ValueError('expected a JSON object')
            for t in transforms:
                value = t(value)
            rows.append(value)
        except (ValueError, TypeError) as e:
            if tolerance == 'none':
                raise TaskFailed(f'offset {offset}: {e}') from None
            if dlq is not None:
                dlq.append({'offset': offset, 'raw': raw, 'error': type(e).__name__})
    return rows
