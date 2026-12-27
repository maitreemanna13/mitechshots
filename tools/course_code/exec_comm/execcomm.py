"""Executive communication checks for data architects. Standard library only.

analyse() scores a draft for readability (Flesch reading ease with a simple syllable heuristic), jargon, sentence
length, whether the ask comes first and whether numbers are in business units. status() turns platform metrics
into a red-amber-green summary in business terms.
"""
import re

JARGON = {'cdc', 'dag', 'dags', 'idempotent', 'partition', 'partitions', 'shuffle', 'lakehouse', 'kafka', 'flink',
          'backfill', 'backfills', 'p95', 'throughput', 'schema', 'upsert', 'merge', 'compaction', 'spark', 'etl',
          'orchestrator', 'sla', 'slas', 'latency', 'iceberg', 'delta', 'medallion', 'bronze', 'silver', 'gold', 'skew'}
ASK_WORDS = ('approve', 'decide', 'decision', 'need', 'recommend', 'ask')
BUSINESS_UNIT = re.compile(r'(\$|£|€|\d+(\.\d+)?\s?(k|m|million|thousand)\b|\d+(\.\d+)?\s?%|\d+\s?(hours?|days?|weeks?|minutes?|customers|reports|desks?))', re.I)


def sentences(text):
    return [s for s in re.split(r'(?<=[.!?])\s+', text.strip()) if s]


def words(text):
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'%.$-]*", text)


def syllables(word):
    w = re.sub(r'[^a-z]', '', word.lower())
    if not w:
        return 1
    groups = re.findall(r'[aeiouy]+', w)
    n = len(groups)
    if w.endswith('e') and n > 1 and not w.endswith(('le', 'ee')):
        n -= 1
    return max(1, n)


def analyse(text):
    sents, ws = sentences(text), words(text)
    n_w, n_s = len(ws), max(1, len(sents))
    syl = sum(syllables(w) for w in ws)
    ease = 206.835 - 1.015 * (n_w / n_s) - 84.6 * (syl / max(1, n_w))
    jargon = sum(1 for w in ws if w.lower().strip('.,') in JARGON)
    first = sents[0].lower() if sents else ''
    ask_first = any(k in first for k in ASK_WORDS)
    m = BUSINESS_UNIT.search(text)
    first_business_number = len(words(text[:m.start()])) + 1 if m else None
    return {'words': n_w, 'sentences': n_s, 'words per sentence': n_w / n_s, 'reading ease': ease,
            'jargon per 100 words': 100 * jargon / max(1, n_w), 'ask in first sentence': ask_first,
            'first business number at word': first_business_number,
            'business numbers': len(BUSINESS_UNIT.findall(text))}


DRAFT_TECHNICAL = (
    "Over the last quarter the platform team migrated the bronze and silver layers of the lakehouse to Iceberg with "
    "partition evolution, refactored 140 Airflow DAGs to be idempotent, and replaced the nightly batch CDC "
    "extraction with Kafka and Flink, which reduced p95 latency for the positions pipeline from 118 to 14 minutes. "
    "However, the gold layer still depends on the legacy Spark cluster, whose shuffle-heavy jobs cause skew and "
    "frequent backfills, and the orchestrator SLA misses have increased. Throughput headroom is limited at month end. "
    "We therefore propose a second phase to migrate the gold layer, decommission the Hadoop cluster and implement "
    "compaction, which will need additional funding of 420k and two engineers for two quarters.")

DRAFT_EXECUTIVE = (
    "We ask you to approve 420k and two engineers for two quarters to finish the platform move. "
    "It removes the 1.1m a year we still spend on the old cluster and stops month-end report delays. "
    "Phase one is done: trading desks now see positions 14 minutes after a trade, down from two hours. "
    "Three finance reports were late last month because they still run on the old cluster. "
    "Phase two moves those reports and switches the old cluster off by September. "
    "The main risk is month-end load; we will run both systems in parallel for one month-end before switching.")

THRESHOLDS = {   # metric: (business wording, unit, green if <=, amber if <=)
    'positions_freshness_p95_min': ('Desks see positions {v:.0f} minutes after a trade', 'minutes', 15, 30),
    'late_regulatory_reports': ('{v:.0f} regulatory reports late this month', 'reports', 0, 1),
    'monthly_cost_vs_budget_pct': ('Platform spend {v:+.0f}% against budget', '%', 0, 5),
    'open_high_risks': ('{v:.0f} high risks open', 'risks', 2, 4),
}


def rag(value, green, amber):
    return 'green' if value <= green else 'amber' if value <= amber else 'red'


def status(metrics):
    lines, worst = [], 'green'
    order = ['green', 'amber', 'red']
    for key, value in metrics.items():
        text, _, green, amber = THRESHOLDS[key]
        r = rag(value, green, amber)
        lines.append((r, text.format(v=value)))
        worst = max(worst, r, key=order.index)
    return worst, sorted(lines, key=lambda l: -order.index(l[0]))


def headline(worst, lines, ask=None):
    """One line an executive can read in five seconds: overall status, the worst item, and any ask."""
    top = lines[0][1]
    text = f'Overall {worst.upper()}: {top[0].lower() + top[1:]}.'
    return text + (f' Decision needed: {ask}.' if ask else '')
