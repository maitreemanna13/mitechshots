"""Lab: enforce document permissions in retrieval and measure leaks, false denials and stale permissions."""
import acl as A

docs = A.corpus()
index = A.Index(docs)
print(f'1. {len(docs)} documents from 6 topics, {len(A.USERS)} users, {len(A.GROUPS)} groups (groups can contain groups)')
for user in ('amara', 'hal'):
    print(f"   {user} reads through {sorted(A.expand(user))}")
print(f"   without nested expansion amara has only {sorted(A.expand('amara', nested=False))}")


def show(name, r):
    print(f"   {name:<38}{r['leaks']:>6}{r['false_denials']:>15}{r['short']:>7}{r['checks']:>14}")


print(f"\n2. Enforcement strategies, {len(A.USERS)} users x {len(A.TOPICS)} questions, top 10")
print(f"   {'strategy':<38}{'leaks':>6}{'false denials':>15}{'short':>7}{'source checks':>14}")
for s in ('no filter', 'post-filter', 'pre-filter', 'pre-filter + live check'):
    show(s, A.evaluate(s, docs, index))
show('pre-filter, groups not expanded', A.evaluate('pre-filter', docs, index, nested=False))
print('   post-filtering is safe but starves users of results; missing nested groups denies readable documents')

print('\n3. The source revokes access on 30 documents (now hr only); the index still has the old ACLs')
live, changed = A.change_acls(docs)
print(f"   e.g. {changed[0]}: index ACL {sorted(next(d['acl'] for d in docs if d['id'] == changed[0]))}, source ACL {sorted(live[changed[0]])}")
show('stale index, pre-filter', A.evaluate('pre-filter', docs, index, live=live))
show('stale index, pre-filter + live check', A.evaluate('pre-filter + live check', docs, index, live=live))
fresh = A.Index([dict(d, acl=live[d['id']]) for d in docs])
show('after ACL re-sync, pre-filter', A.evaluate('pre-filter', docs, fresh, live=live))
print('   a live check stops leaks from revocations; only a re-sync shows documents that were newly granted')

print('\n4. A shared answer cache')
for key in ('question', 'question+groups'):
    cache, leaked = A.AnswerCache(key), 0
    for user in A.USERS:
        for topic in A.TOPICS:
            ids = cache.get(user, topic, lambda u, q: A.run('pre-filter', docs, index, u, q)[0])
            leaked += sum(1 for i in ids if not A.can_read(user, next(d for d in docs if d['id'] == i)))
    print(f'   cache key = {key:<16} hits {cache.hits:>3}, leaked documents in served answers {leaked}')
print('   anything derived from retrieved documents (answers, summaries, caches) inherits their permissions')
