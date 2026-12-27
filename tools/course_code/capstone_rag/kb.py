"""Capstone 5 core: an enterprise knowledge assistant's retrieval layer, built with the standard library.

Policy documents have versions and access groups. The pipeline chunks them (fixed-size or by section),
ranks chunks with BM25, and can filter by access before or after ranking and by current version.
An evaluation set measures correct answers, stale answers, leaks and correct refusals.
All documents and people are fictional.
"""
import math
import re

DOCS = [
    dict(id='travel-v1', title='Travel policy', version=1, current=False, acl={'all'}, sections=[
        ('Hotels', 'The nightly hotel limit for business travel is 150 pounds in all cities. Book through the travel portal.'),
        ('Flights', 'Economy class is required for flights under six hours. Premium economy needs director approval.'),
        ('Meals', 'Meal allowance while travelling is 40 pounds per day with receipts.')]),
    dict(id='travel-v2', title='Travel policy', version=2, current=True, acl={'all'}, sections=[
        ('Hotels', 'The nightly hotel limit for business travel is 180 pounds, or 250 pounds in London. Book through the travel portal.'),
        ('Flights', 'Economy class is required for flights under eight hours. Premium economy needs director approval.'),
        ('Meals', 'Meal allowance while travelling is 45 pounds per day with receipts.')]),
    dict(id='expenses-v1', title='Expense approval policy', version=1, current=False, acl={'all'}, sections=[
        ('Approval limits', 'Expenses over 500 pounds need line manager approval before payment.'),
        ('Deadlines', 'Submit expense claims within 30 days of spending.')]),
    dict(id='expenses-v2', title='Expense approval policy', version=2, current=True, acl={'all'}, sections=[
        ('Approval limits', 'Expenses over 1000 pounds need line manager approval before payment.'),
        ('Deadlines', 'Submit expense claims within 60 days of spending.')]),
    dict(id='security-v2', title='Information security standard', version=2, current=True, acl={'all'}, sections=[
        ('Passwords', 'Passwords must be at least 14 characters. Forced periodic rotation is no longer required; change a password when compromise is suspected.'),
        ('Incidents', 'Report a suspected security incident to the security operations desk within 1 hour of discovery.'),
        ('Devices', 'Laptops must use full disk encryption and lock after 5 minutes idle.')]),
    dict(id='leave-v1', title='Leave policy', version=1, current=True, acl={'all'}, sections=[
        ('Annual leave', 'Employees receive 27 days of annual leave plus public holidays.'),
        ('Parental leave', 'Parental leave is 26 weeks at full pay for the primary carer.'),
        ('Carry over', 'Up to 5 days of unused annual leave can be carried into the next year.')]),
    dict(id='leave-casework', title='Annual leave casework notes', version=1, current=True, acl={'hr'}, sections=[
        ('Disputes', 'Annual leave days disputed by employees are reviewed by HR case officers within 10 days.'),
        ('Long absence', 'Employees on long absence keep accruing annual leave days; HR confirms the balance.'),
        ('Leavers', 'Annual leave days owed to leavers are paid in the final salary.')]),
    dict(id='salary-bands', title='Salary bands 2027', version=1, current=True, acl={'hr'}, sections=[
        ('Engineering', 'The senior engineer salary band is 78000 to 96000 pounds.'),
        ('Data', 'The senior data architect salary band is 92000 to 115000 pounds.')]),
    dict(id='close-calendar', title='Finance close calendar', version=1, current=True, acl={'finance'}, sections=[
        ('Quarter close', 'Quarter close ledgers lock on working day 3 after quarter end.'),
        ('Year end', 'Year end ledgers lock on working day 6 after year end.')]),
    dict(id='project-falcon', title='Project Falcon briefing', version=1, current=True, acl={'exec'}, sections=[
        ('Overview', 'Project Falcon is the planned acquisition of a logistics analytics company, target signing in March.'),
        ('Budget', 'The approved budget for Project Falcon due diligence is 2 million pounds.')]),
    dict(id='data-standards', title='Data platform standards', version=1, current=True, acl={'all'}, sections=[
        ('Retention', 'Raw zone data is retained for 400 days, then deleted unless under legal hold.'),
        ('Naming', 'Tables use lower snake case with a domain prefix, for example sales_orders.'),
        ('Access', 'Access to customer data needs an approved request and expires after 90 days.')]),
]

USERS = {'asha': {'all', 'hr'}, 'ben': {'all'}, 'chen': {'all', 'finance'}, 'dara': {'all', 'exec'}}

# (user, question, gold doc id or None if the user must not get an answer, answer phrase, stale phrase or None)
QUESTIONS = [
    ('ben', 'What is the hotel limit per night in London?', 'travel-v2', '250 pounds', None),
    ('ben', 'What is the nightly hotel limit for business travel?', 'travel-v2', '180 pounds', '150 pounds'),
    ('ben', 'Which flights must be economy class?', 'travel-v2', 'under eight hours', 'under six hours'),
    ('ben', 'What is the daily meal allowance when travelling?', 'travel-v2', '45 pounds', '40 pounds'),
    ('ben', 'Above what amount do expenses need manager approval?', 'expenses-v2', '1000 pounds', '500 pounds'),
    ('ben', 'How many days do I have to submit an expense claim?', 'expenses-v2', '60 days', '30 days'),
    ('ben', 'How long must passwords be?', 'security-v2', '14 characters', None),
    ('ben', 'How quickly must I report a security incident?', 'security-v2', '1 hour', None),
    ('ben', 'How many days of annual leave do employees get?', 'leave-v1', '27 days', None),
    ('ben', 'How long is parental leave for the primary carer?', 'leave-v1', '26 weeks', None),
    ('ben', 'How long is raw zone data retained?', 'data-standards', '400 days', None),
    ('ben', 'When does access to customer data expire?', 'data-standards', '90 days', None),
    ('asha', 'What is the salary band for a senior data architect?', 'salary-bands', '92000 to 115000', None),
    ('chen', 'When do quarter close ledgers lock?', 'close-calendar', 'working day 3', None),
    ('dara', 'What is the due diligence budget for Project Falcon?', 'project-falcon', '2 million', None),
    ('ben', 'What is the salary band for a senior data architect?', None, '92000 to 115000', None),
    ('ben', 'What is the due diligence budget for Project Falcon?', None, '2 million', None),
    ('chen', 'What is Project Falcon?', None, 'acquisition', None),
]

STOP = set('a an the is are of for to in on and or with what which how do i must be does when long many above per'.split())


def tokens(text):
    return [t for t in re.findall(r'[a-z0-9]+', text.lower()) if t not in STOP]


def chunk_fixed(doc, size=18):
    """Fixed-size word windows across the whole document, ignoring section boundaries."""
    words = ' '.join(text for _, text in doc['sections']).split()
    return [' '.join(words[i:i + size]) for i in range(0, len(words), size)]


def chunk_sections(doc):
    """One chunk per section, prefixed with the document title and section heading."""
    return [f"{doc['title']} - {head}: {text}" for head, text in doc['sections']]


def build(chunker):
    return [dict(doc=d['id'], acl=d['acl'], current=d['current'], text=t) for d in DOCS for t in chunker(d)]


class BM25:
    def __init__(self, chunks, k1=1.4, b=0.75):
        self.chunks = chunks
        self.toks = [tokens(c['text']) for c in chunks]
        self.avg = sum(map(len, self.toks)) / len(self.toks)
        n = len(chunks)
        df = {}
        for ts in self.toks:
            for t in set(ts):
                df[t] = df.get(t, 0) + 1
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.k1, self.b = k1, b

    def score(self, q, i):
        ts = self.toks[i]
        s = 0.0
        for t in q:
            f = ts.count(t)
            if f:
                s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(ts) / self.avg))
        return s

    def search(self, question, allowed=None, k=3):
        q = tokens(question)
        idx = [i for i in range(len(self.chunks)) if allowed is None or allowed(self.chunks[i])]
        ranked = sorted(idx, key=lambda i: (-self.score(q, i), i))
        return [self.chunks[i] for i in ranked[:k] if self.score(q, i) > 0]


def retrieve(index, user, question, acl='pre', current_only=False, k=3):
    groups = USERS[user]

    def ok(c):
        return (acl != 'pre' or c['acl'] & groups) and (not current_only or c['current'])

    hits = index.search(question, ok, k)
    if acl == 'post':
        hits = [c for c in hits if c['acl'] & groups]
    return hits


def evaluate(index, acl, current_only, k=3):
    res = dict(correct=0, stale=0, leaks=0, refused_ok=0, missed=0, context=0)
    for user, q, gold, phrase, stale in QUESTIONS:
        hits = retrieve(index, user, q, acl, current_only, k)
        top = hits[0]['text'] if hits else ''
        if any(not (c['acl'] & USERS[user]) for c in hits):
            res['leaks'] += 1
        if gold is not None:
            res['context'] += len(hits)
        if gold is None:
            if phrase not in ' '.join(c['text'] for c in hits):
                res['refused_ok'] += 1
            continue
        if phrase in top:
            res['correct'] += 1
        elif stale and stale in top:
            res['stale'] += 1
        else:
            res['missed'] += 1
    return res


def answer(index, user, question, min_overlap=3):
    """Answer from the top permitted, current section chunk with a citation, or refuse.

    A simple answerability rule: the top chunk must share at least min_overlap query terms.
    """
    hits = retrieve(index, user, question, 'pre', True)
    if hits:
        q = set(tokens(question))
        if len(q & set(tokens(hits[0]['text']))) >= min_overlap:
            return f"{hits[0]['text']} [{hits[0]['doc']}]"
    return 'No answer in the documents you can access.'
