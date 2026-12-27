"""Permission-aware retrieval with the Python standard library.

Corvane Engineering (fictional) indexes documents from several sources into one search index for its assistant.
Each document carries the principals (groups or users) allowed to read it, copied from the source system. Users
belong to groups, and groups can contain groups. The lab counts leaks (a chunk returned to someone who may not read
it), false denials (a readable chunk withheld) and short results, for several ways of enforcing permissions.
"""
import random
import re
from collections import Counter

GROUPS = {                                   # group -> members (users or groups)
    'eng-north': {'amara', 'bo'}, 'eng-south': {'chen'}, 'eng-all': {'eng-north', 'eng-south'},
    'ops': {'dev', 'eli'}, 'hr': {'fatima'}, 'finance': {'gus'}, 'exec': {'fatima', 'gus'},
    'contractors': {'hal'}, 'everyone': {'eng-all', 'ops', 'hr', 'finance', 'contractors'},
}
USERS = ['amara', 'bo', 'chen', 'dev', 'eli', 'fatima', 'gus', 'hal']
TOPICS = ['pump maintenance', 'salary review', 'budget forecast', 'site safety', 'network outage', 'supplier contract']
ACL_BY_TOPIC = {                              # typical readers of each topic, so access follows the content
    'pump maintenance': [['eng-all'], ['eng-north'], ['eng-south'], ['everyone']],
    'salary review': [['hr'], ['hr', 'exec']],
    'budget forecast': [['finance'], ['finance', 'exec']],
    'site safety': [['everyone'], ['ops', 'eng-all']],
    'network outage': [['ops'], ['ops', 'eng-all']],
    'supplier contract': [['finance', 'exec'], ['finance', 'contractors']],
}


def expand(user, nested=True):
    """All principals that grant this user access: the user id and every group reached through membership."""
    found, frontier = {user}, {user}
    while frontier:
        nxt = {g for g, members in GROUPS.items() if members & frontier} - found
        found |= nxt
        frontier = nxt if nested else set()
    return found


def corpus(seed=12, n=300):
    rnd = random.Random(seed)
    docs = []
    for i in range(n):
        topic = rnd.choice(TOPICS)
        docs.append(dict(id=f'doc-{i:03d}', topic=topic, acl=set(rnd.choice(ACL_BY_TOPIC[topic])),
                         text=f'{topic} note {i}: ' + ' '.join(rnd.sample(topic.split() * 3 + ['update', 'plan', 'issue', 'review', 'north', 'south'], 6))))
    return docs


def can_read(user, doc, nested=True):
    return bool(doc['acl'] & expand(user, nested))


def tokens(text):
    return re.findall(r'[a-z]+', text.lower())


class Index:
    """Keyword index whose rows carry an ACL snapshot taken at indexing time."""

    def __init__(self, docs):
        self.rows = [dict(id=d['id'], acl=set(d['acl']), toks=Counter(tokens(d['text']))) for d in docs]

    def search(self, question, k=10, principals=None):
        q = tokens(question)
        out = []
        for r in self.rows:
            if principals is not None and not (r['acl'] & principals):
                continue
            s = sum(r['toks'][w] for w in q)
            if s:
                out.append((-s, r['id']))
        return [i for _, i in sorted(out)[:k]]


def run(strategy, docs, index, user, question, k=10, live=None, nested=True):
    """Return (ids, source checks). live: current ACLs by doc id (the source system), when it differs from the index."""
    acl_now = live or {d['id']: d['acl'] for d in docs}
    principals = expand(user, nested)
    if strategy == 'no filter':
        return index.search(question, k), 0
    if strategy == 'post-filter':
        return [i for i in index.search(question, k) if acl_now[i] & principals], 0
    if strategy == 'pre-filter':
        return index.search(question, k, principals), 0
    if strategy == 'pre-filter + live check':                  # trim with the index ACL, confirm with the source
        cand = index.search(question, k * 2, principals)
        return [i for i in cand if acl_now[i] & principals][:k], len(cand)
    raise ValueError(strategy)


def evaluate(strategy, docs, index, k=10, live=None, nested=True):
    """Compare each answer with the ideal: the top k among documents the user may read now (source ACLs, full
    group expansion). Leaks: returned but not readable. False denials: in the ideal top k but not returned."""
    truth = live or {d['id']: d['acl'] for d in docs}
    ideal_index = Index([dict(d, acl=truth[d['id']]) for d in docs])
    leaks = denials = short = checks = n = 0
    for user in USERS:
        principals = expand(user)
        for topic in TOPICS:
            ids, c = run(strategy, docs, index, user, topic, k, live, nested)
            ideal = ideal_index.search(topic, k, principals)
            checks += c
            n += 1
            leaks += sum(1 for i in ids if not truth[i] & principals)
            denials += len(set(ideal) - set(ids))
            short += len(ids) < len(ideal)
    return dict(queries=n, leaks=leaks, false_denials=denials, short=short, checks=checks)


def change_acls(docs, seed=5, share=0.1):
    """The source system revokes access on some documents: they become readable by hr only."""
    rnd = random.Random(seed)
    live = {d['id']: set(d['acl']) for d in docs}
    changed = rnd.sample([d['id'] for d in docs if 'hr' not in d['acl']], int(len(docs) * share))
    for i in changed:
        live[i] = {'hr'}
    return live, changed


class AnswerCache:
    """Caches answers. key='question' shares answers across all users. key='question+groups' shares them only
    between users with the same group set (safe here because no ACL names an individual user)."""

    def __init__(self, key):
        self.key, self.store, self.hits = key, {}, 0

    def get(self, user, question, compute):
        groups = frozenset(expand(user) - {user})
        k = question if self.key == 'question' else (question, groups)
        if k in self.store:
            self.hits += 1
            return self.store[k]
        self.store[k] = compute(user, question)
        return self.store[k]
