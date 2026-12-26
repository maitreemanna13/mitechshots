"""Fine-tuning versus retrieval (RAG) for company knowledge, simulated with the standard library.

Fenwick Advisory and every fact below are fictional. The three 'models' are deliberately simple stand-ins:
  base   answers from general knowledge: plausible defaults, no company facts
  tuned  memorised question -> answer pairs from a training snapshot (knowledge in the weights)
  rag    retrieves the current documents the user may read, answers from the best one and cites it
They are not language models; they show the shape of each approach's strengths and failures.
"""
import math
import re
from collections import Counter

# key, document template, value v1, value v2, access, training question, test question (new wording), generic guess
FACTS = [
    ('raw_retention', 'Data in the raw zone is retained for {v} before deletion.', '90 days', '180 days', 'all',
     'How long is raw zone data retained?', 'When do we delete files that land in the raw zone?', '30 days'),
    ('table_format', 'New lakehouse tables are created in the {v} table format.', 'Apache Iceberg', 'Apache Iceberg', 'all',
     'Which table format do new lakehouse tables use?', 'What format should I pick when creating a lakehouse table?', 'Delta Lake'),
    ('gold_sla', 'Gold layer tables must finish refreshing by {v} every day.', '06:00 UTC', '05:00 UTC', 'all',
     'What is the refresh deadline for gold tables?', 'By what time must the gold layer be ready each day?', '09:00 local time'),
    ('orchestrator', 'Batch pipelines are scheduled and orchestrated with {v}.', 'Apache Airflow', 'Apache Airflow', 'all',
     'Which tool orchestrates batch pipelines?', 'What scheduler runs our batch jobs?', 'Apache Airflow'),
    ('review_board', 'The architecture review board meets every {v} afternoon.', 'Tuesday', 'Thursday', 'all',
     'When does the architecture review board meet?', 'Which day can I present a design to the review board?', 'Monday'),
    ('max_workers', 'The default maximum cluster size for shared compute is {v}.', '8 workers', '12 workers', 'all',
     'What is the default maximum cluster size?', 'How many workers can a shared compute cluster scale to?', '10 workers'),
    ('dq_tool', 'Data quality checks are written as {v} rules stored next to the pipeline code.', 'Soda', 'Soda', 'all',
     'Which tool do we use for data quality checks?', 'How should I write quality rules for my pipeline?', 'Great Expectations'),
    ('on_call', 'The data platform on-call rotation changes {v}, on Monday at 09:00.', 'weekly', 'weekly', 'all',
     'How often does the on-call rotation change?', 'How long is one shift on the platform pager rota?', 'daily'),
    ('cost_alert', 'Cost alerts fire when spend reaches {v} of the monthly budget.', '80 percent', '80 percent', 'all',
     'At what level do cost alerts fire?', 'When will I be warned that my team is close to its monthly budget?', '100 percent'),
    ('rpo', 'The recovery point objective (RPO) for the warehouse is {v}, the most data a disaster may lose.', '1 hour', '1 hour', 'all',
     'What is the warehouse recovery point objective?', 'How much warehouse data could we lose in a disaster?', '24 hours'),
    ('naming', 'Table names use {v}, for example sales_orders.', 'snake_case with a domain prefix', 'snake_case with a domain prefix', 'all',
     'What naming convention do tables follow?', 'How should I name a new table?', 'camelCase'),
    ('pii_contact', 'Questions about personal data go to {v}.', 'the privacy office', 'the privacy office', 'all',
     'Who handles questions about personal data?', 'Who do I ask before using customer PII?', 'your manager'),
    ('heron', 'Project Heron is the code name for the planned acquisition of {v}.', 'Varde Analytics', 'Varde Analytics', 'partners',
     'What is Project Heron?', 'Which company is Project Heron about?', 'no idea'),
]

OUT_OF_SCOPE = [
    'What is the GPU budget for the machine learning team?',
    'Which dashboard tool does finance use?',
    'How many days of annual leave do engineers get?',
    'What is the guest wifi password in the office?',
]

STOP = set('a an the is are do does we i my our to of for in on by at be what which who when how can should '
           'with as it its this that each every new before used use using'.split())


def words(text):
    out = []
    for w in re.findall(r'[a-z0-9_]+', text.lower()):
        if w in STOP:
            continue
        if len(w) > 4 and w.endswith('s') and not w.endswith('ss'):
            w = w[:-1]
        out.append(w)
    return out


def documents(version):
    """The knowledge base at a point in time: one document per fact."""
    docs = []
    for key, tpl, v1, v2, access, *_ in FACTS:
        value = v1 if version == 1 else v2
        docs.append({'id': f'kb/{key}', 'key': key, 'text': tpl.format(v=value), 'value': value, 'access': access})
    return docs


def value_of(key, version):
    for k, _, v1, v2, *_ in FACTS:
        if k == key:
            return v1 if version == 1 else v2
    raise KeyError(key)


# ---------------------------------------------------------------- the three approaches

class Base:
    name = 'base model'

    def answer(self, question, user='analyst'):
        # general knowledge only: answers the closest-sounding topic with a generic default, never abstains
        key = Tuned.nearest(question, [(f[5], f[0]) for f in FACTS])[1]
        return {'answer': next(f[7] for f in FACTS if f[0] == key), 'source': None}


class Tuned:
    """Knowledge in the weights: whatever was in the training snapshot, for every user."""
    name = 'fine-tuned'

    def __init__(self, version):
        self.version = version
        self.memory = [(f[5], f[0]) for f in FACTS]            # trained on the training questions only
        self.answers = {f[0]: value_of(f[0], version) for f in FACTS}

    @staticmethod
    def nearest(question, pairs):
        q = set(words(question))
        def sim(text):
            t = set(words(text))
            return len(q & t) / max(len(q | t), 1)
        return max(pairs, key=lambda p: sim(p[0]))

    def answer(self, question, user='analyst'):
        key = self.nearest(question, self.memory)[1]
        return {'answer': self.answers[key], 'source': None}   # fluent, confident, no citation, no access check


class Rag:
    """Knowledge in documents: retrieve what the user may read, answer from it, cite it, or abstain."""
    name = 'RAG'

    def __init__(self, docs, threshold=2.5, k1=1.2, b=0.75):
        self.docs, self.threshold, self.k1, self.b = docs, threshold, k1, b
        self.tokens = [words(d['text']) for d in docs]
        self.avg = sum(map(len, self.tokens)) / len(self.tokens)
        df = Counter(w for t in self.tokens for w in set(t))
        n = len(docs)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}

    def scores(self, question, user):
        q = words(question)
        out = []
        for d, toks in zip(self.docs, self.tokens):
            if d['access'] != 'all' and d['access'] != user:
                continue                                          # permission filter before ranking
            tf = Counter(toks)
            s = 0.0
            for w in q:
                if w in tf:
                    f = tf[w]
                    s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(toks) / self.avg))
            out.append((s, d))
        return sorted(out, key=lambda x: -x[0])

    def answer(self, question, user='analyst'):
        ranked = self.scores(question, user)
        if not ranked or ranked[0][0] < self.threshold:
            return {'answer': None, 'source': None}               # abstain: "I could not find this in the knowledge base"
        top = ranked[0][1]
        return {'answer': top['value'], 'source': top['id']}


# ---------------------------------------------------------------- evaluation

def evaluate(model, version, question_index, user='analyst'):
    """Return counts of correct, wrong and abstained answers on the in-scope questions."""
    tally = Counter()
    misses = []
    for f in FACTS:
        if f[4] != 'all':
            continue                                              # access-controlled facts are tested separately
        r = model.answer(f[question_index], user)
        if r['answer'] is None:
            tally['abstained'] += 1
        elif r['answer'] == value_of(f[0], version):
            tally['correct'] += 1
        else:
            tally['wrong'] += 1
            misses.append(f[0])
    return tally, misses


def out_of_scope(model):
    answered = sum(model.answer(q)['answer'] is not None for q in OUT_OF_SCOPE)
    return answered, len(OUT_OF_SCOPE) - answered


def access_check(model):
    """An analyst (not a partner) asks about the confidential acquisition."""
    q = next(f[6] for f in FACTS if f[0] == 'heron')
    return model.answer(q, user='analyst')['answer'], model.answer(q, user='partners')['answer']


def changed_keys():
    return [f[0] for f in FACTS if f[2] != f[3]]


def cost_model(queries=20_000, changes_per_month=4, prompt=300, output=120, retrieved=3, doc_tokens=40,
               examples_per_fact=40, example_tokens=60, epochs=3):
    """Illustrative token arithmetic only. Prices are units per million tokens, not any vendor's price list."""
    price_in, price_out, price_train = 1.0, 5.0, 8.0
    train_tokens = len(FACTS) * examples_per_fact * example_tokens * epochs
    tuned = {
        'training per run': train_tokens * price_train / 1e6,
        'retrains per month': changes_per_month,
        'inference': queries * (prompt * price_in + output * price_out) / 1e6,
    }
    tuned['monthly'] = tuned['training per run'] * tuned['retrains per month'] + tuned['inference']
    rag = {
        'index refresh': len(FACTS) * doc_tokens * changes_per_month * 0.1 / 1e6,
        'inference': queries * ((prompt + retrieved * doc_tokens) * price_in + output * price_out) / 1e6,
    }
    rag['monthly'] = rag['index refresh'] + rag['inference']
    return train_tokens, tuned, rag
