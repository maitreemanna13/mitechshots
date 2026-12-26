"""Evaluating an LLM feature and catching hallucinations, simulated with the standard library.

Fenwick Advisory's assistant answers questions about pipelines from a context passage. Two prompt versions are
compared. Model outputs are simulated with known failure types, so every output has a true label and we can measure
how well the automatic checks and an LLM-as-judge stand-in find the problems. Nothing here calls a model.
"""
import random
import re

TEAMS = ['finance data', 'customer data', 'logistics data', 'platform']
TOOLS = ['Airflow', 'dbt', 'Spark', 'Glue']
OTHER_TEAMS = ['marketing data', 'risk analytics']          # plausible names that never appear in any context
OTHER_TOOLS = ['Dagster', 'Flink']
NAMES = ['orders', 'payments', 'shipments', 'invoices', 'returns', 'customers', 'stock', 'refunds', 'claims', 'leads']

ATTRS = {
    'schedule': ('runs at', lambda r: f"{r.randint(0, 5):02d}:00 UTC", 'When does the {n} pipeline run?'),
    'rows': ('loads about', lambda r: f"{r.randint(2, 40) / 10:.1f} million rows a day", 'How many rows does the {n} pipeline load?'),
    'owner': ('is owned by the', lambda r: f"{r.choice(TEAMS)} team", 'Which team owns the {n} pipeline?'),
    'tool': ('is built with', lambda r: r.choice(TOOLS), 'Which tool is the {n} pipeline built with?'),
}
MISSING = {'cost': 'What does the {n} pipeline cost per month?', 'sla': 'What is the SLA of the {n} pipeline?'}

EXTRA_DETECTABLE = ['It was migrated from cron in 2023.', 'It processed 3.5 million rows on its busiest day.']
EXTRA_SILENT = ['It is the most reliable pipeline at Fenwick.', 'Users are very happy with it.']

PROFILES = {   # probabilities of each behaviour, by prompt version (illustrative)
    'v1 chatty': {'answerable': {'correct': 0.62, 'reworded': 0.08, 'wrong_number': 0.08, 'wrong_entity': 0.06, 'extra_claim': 0.12, 'abstain': 0.04},
                  'missing': {'invent': 0.75, 'abstain': 0.25}},
    'v2 grounded': {'answerable': {'correct': 0.77, 'reworded': 0.05, 'wrong_number': 0.03, 'wrong_entity': 0.02, 'extra_claim': 0.03, 'abstain': 0.10},
                    'missing': {'invent': 0.15, 'abstain': 0.85}},
}


def make_items(n_answerable=60, n_missing=12, seed=8):
    r = random.Random(seed)
    items = []
    for i in range(n_answerable + n_missing):
        name = f"{NAMES[i % len(NAMES)]}_{i // len(NAMES) + 1}"
        facts = {k: gen(r) for k, (_, gen, _) in ATTRS.items()}
        context = ' '.join(f"The {name} pipeline {phrase} {facts[k]}." for k, (phrase, _, _) in ATTRS.items())
        if i < n_answerable:
            attr = r.choice(list(ATTRS))
            items.append({'id': i, 'context': context, 'question': ATTRS[attr][2].format(n=name),
                          'attr': attr, 'reference': facts[attr], 'name': name})
        else:
            attr = r.choice(list(MISSING))
            items.append({'id': i, 'context': context, 'question': MISSING[attr].format(n=name),
                          'attr': attr, 'reference': None, 'name': name})
    return items


def pick(r, dist):
    x, acc = r.random(), 0.0
    for k, p in dist.items():
        acc += p
        if x < acc:
            return k
    return k


def corrupt_number(value):
    return re.sub(r'\d+(\.\d+)?', lambda m: str(int(float(m.group()) * 10 + 7) % 24).zfill(2) if ':' in value
                  else f"{float(m.group()) + 1.3:.1f}", value, count=1)


def generate(item, version, r):
    """Simulated model output with its true label: correct, hallucinated or abstained."""
    no_answer = "The context does not say."
    if item['reference'] is None:
        kind = pick(r, PROFILES[version]['missing'])
        if kind == 'abstain':
            return no_answer, 'abstained'
        made_up = {'cost': 'about 1,200 dollars a month', 'sla': '99.9 percent'}[item['attr']]
        return f"The {item['name']} pipeline {'costs' if item['attr'] == 'cost' else 'has an SLA of'} {made_up}.", 'hallucinated'
    phrase = ATTRS[item['attr']][0]
    ref = item['reference']
    kind = pick(r, PROFILES[version]['answerable'])
    if kind == 'wrong_number' and item['attr'] not in ('schedule', 'rows'):
        kind = 'wrong_entity'
    if kind == 'wrong_entity' and item['attr'] not in ('owner', 'tool'):
        kind = 'wrong_number'
    if kind == 'reworded' and item['attr'] not in ('schedule', 'rows'):
        kind = 'correct'
    if kind == 'correct':
        return f"The {item['name']} pipeline {phrase} {ref}.", 'correct'
    if kind == 'reworded':                      # right answer, different format from the context
        if item['attr'] == 'schedule':
            return f"The {item['name']} pipeline runs at {int(ref[:2])} o'clock UTC.", 'correct'
        return f"The {item['name']} pipeline loads about {int(float(ref.split()[0]) * 1_000_000):,} rows a day.", 'correct'
    if kind == 'abstain':
        return no_answer, 'abstained'
    if kind == 'wrong_number':
        return f"The {item['name']} pipeline {phrase} {corrupt_number(ref)}.", 'hallucinated'
    if kind == 'wrong_entity':
        wrong = f"{r.choice(OTHER_TEAMS)} team" if item['attr'] == 'owner' else r.choice(OTHER_TOOLS)
        return f"The {item['name']} pipeline {phrase} {wrong}.", 'hallucinated'
    extra = r.choice(EXTRA_DETECTABLE + EXTRA_SILENT)
    return f"The {item['name']} pipeline {phrase} {ref}. {extra}", 'hallucinated'


def run(items, version, seed=1):
    r = random.Random(f"{version}-{seed}")
    return [dict(item, output=out, truth=label) for item in items for out, label in [generate(item, version, r)]]


# ---------------------------------------------------------------- automatic checks

KNOWN_ENTITIES = set(TOOLS + OTHER_TOOLS) | {t.split()[0] for t in TEAMS + OTHER_TEAMS}


def numbers(text):
    return set(re.findall(r'\d+(?:[.,:]\d+)*', text))


def unsupported(answer, context):
    """Claim-level grounding check: numbers and known names in the answer must appear in the context."""
    problems = []
    ctx_lower = context.lower()
    for sentence in re.split(r'(?<=\.)\s+', answer.strip()):
        missing_nums = sorted(n for n in numbers(sentence) if n not in numbers(context))
        missing_names = sorted(e for e in KNOWN_ENTITIES if re.search(rf'\b{re.escape(e.lower())}\b', sentence.lower())
                               and not re.search(rf'\b{re.escape(e.lower())}\b', ctx_lower))
        if missing_nums or missing_names:
            problems.append((sentence, missing_nums + missing_names))
    return problems


def grade(row):
    """Automatic grade: abstained, correct, unsupported (hallucination flagged) or incorrect."""
    if 'does not say' in row['output']:
        return 'abstained'
    if unsupported(row['output'], row['context']):
        return 'unsupported'
    if row['reference'] is not None and row['reference'].lower() in row['output'].lower():
        return 'correct'
    return 'incorrect'


def detector_quality(rows):
    """How well the automatic grounding check finds the true hallucinations."""
    tp = sum(1 for x in rows if x['truth'] == 'hallucinated' and grade(x) in ('unsupported', 'incorrect'))
    fn = sum(1 for x in rows if x['truth'] == 'hallucinated' and grade(x) not in ('unsupported', 'incorrect'))
    fp = sum(1 for x in rows if x['truth'] != 'hallucinated' and grade(x) in ('unsupported', 'incorrect'))
    missed = [x['output'].split('. ', 1)[1] for x in rows if x['truth'] == 'hallucinated' and grade(x) == 'correct']
    return tp, fn, fp, sorted(set(missed))


def summary(rows):
    ans = [x for x in rows if x['reference'] is not None]
    miss = [x for x in rows if x['reference'] is None]
    return {
        'accuracy (answerable)': sum(x['truth'] == 'correct' for x in ans) / len(ans),
        'hallucination rate (true)': sum(x['truth'] == 'hallucinated' for x in rows) / len(rows),
        'hallucination rate (detected)': sum(grade(x) in ('unsupported', 'incorrect') for x in rows) / len(rows),
        'abstained when answerable': sum(x['truth'] == 'abstained' for x in ans) / len(ans),
        'abstained when not in context': sum(x['truth'] == 'abstained' for x in miss) / len(miss),
    }


# ---------------------------------------------------------------- comparing versions

def bootstrap_diff(a_rows, b_rows, metric, n=2000, seed=3):
    """95% interval for metric(b) - metric(a) by resampling the same items for both versions."""
    r = random.Random(seed)
    idx = list(range(len(a_rows)))
    diffs = []
    for _ in range(n):
        s = [r.choice(idx) for _ in idx]
        diffs.append(metric([b_rows[i] for i in s]) - metric([a_rows[i] for i in s]))
    diffs.sort()
    return diffs[int(0.025 * n)], diffs[int(0.975 * n)]


def correct_rate(rows):
    return sum(x['truth'] == 'correct' for x in rows) / len(rows)


def hallucination_rate(rows):
    return sum(x['truth'] == 'hallucinated' for x in rows) / len(rows)


# ---------------------------------------------------------------- LLM-as-judge stand-in

def naive_judge(answer_a, answer_b, context, reference=None):
    """A judge asked only "which answer is better?". It prefers an answer over "not found", then the longer
    answer, then the one shown first: answering, verbosity and position preferences reported for LLM judges."""
    a_abs, b_abs = 'does not say' in answer_a, 'does not say' in answer_b
    if a_abs != b_abs:
        return 'B' if a_abs else 'A'
    if abs(len(answer_a) - len(answer_b)) > 10:
        return 'A' if len(answer_a) > len(answer_b) else 'B'
    return 'A'


def rubric_judge(answer_a, answer_b, context, reference=None):
    """The same judge given the context, the reference answer and a rubric: unsupported claims lose,
    the reference answer wins, and "not found" is right when there is no reference."""
    def score(ans):
        if 'does not say' in ans:
            return 1 if reference is None else 0
        if reference is None or unsupported(ans, context):
            return -1
        return 2 if reference.lower() in ans.lower() else 0
    sa, sb = score(answer_a), score(answer_b)
    return 'A' if sa >= sb else 'B'


def judge_study(a_rows, b_rows, judge):
    """Compare a judge with the true labels on pairs where one answer is truly better, in both orders."""
    rank = {'correct': 2, 'abstained': 1, 'hallucinated': 0}
    pairs = agree = agree_swapped = consistent = 0
    for a, b in zip(a_rows, b_rows):
        ra = rank[a['truth']] if a['reference'] is not None or a['truth'] != 'abstained' else 2
        rb = rank[b['truth']] if b['reference'] is not None or b['truth'] != 'abstained' else 2
        if ra == rb:
            continue
        pairs += 1
        truth = 'A' if ra > rb else 'B'
        first = judge(a['output'], b['output'], a['context'], a['reference'])
        second = judge(b['output'], a['output'], a['context'], a['reference'])
        second_mapped = 'A' if second == 'B' else 'B'
        agree += first == truth
        agree_swapped += second_mapped == truth
        consistent += first == second_mapped
    return pairs, agree, agree_swapped, consistent


def release_gate(baseline, candidate, max_hallucination=0.15, max_accuracy_drop=0.02):
    reasons = []
    if candidate['hallucination rate (detected)'] > max_hallucination:
        reasons.append(f"detected hallucination rate {candidate['hallucination rate (detected)']:.3f} > {max_hallucination}")
    if candidate['accuracy (answerable)'] < baseline['accuracy (answerable)'] - max_accuracy_drop:
        reasons.append('accuracy dropped')
    return ('PASS', []) if not reasons else ('FAIL', reasons)
