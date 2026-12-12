"""Do the documents agree with each other? They are compared by label, also after somebody has edited one by hand."""
import re
from datetime import date

VAGUE = ['as soon as possible', 'if necessary', 'user-friendly', 'state of the art', 'tbd', 'to be defined']


def labels(text):
    return dict(line.split(': ', 1) for line in text.splitlines() if ': ' in line)


def first_value(label, value):
    """07:00 and "07:00 (today 08:20)" are the same target."""
    return value.split(' (')[0].strip()


def contradictions(documents):
    """{label: {value: [documents]}} where documents disagree."""
    seen = {}
    for name, text in documents.items():
        for label, value in labels(text).items():
            seen.setdefault(label, {}).setdefault(first_value(label, value), []).append(name)
    return {label: values for label, values in seen.items() if len(values) > 1}


def vague(documents):
    return [(name, w) for name, text in documents.items() for w in VAGUE if re.search(rf'\b{re.escape(w)}\b', text.lower())]


def date_problems(documents, start, weeks_needed):
    """Cutover dates that cannot be reached: a check across two facts that no single template can make."""
    out = []
    for name, text in documents.items():
        if day := labels(text).get('Cutover'):
            weeks = (date.fromisoformat(day) - start).days // 7
            if weeks < weeks_needed:
                out.append((name, f'{weeks} weeks from the start, {weeks_needed} needed'))
    return out
