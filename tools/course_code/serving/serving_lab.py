from publish import alias_swap, cache_aside, in_place
from stores import Columnar, Document, KeyValue, customers

rows = customers()
kv, doc, docx, col = KeyValue(), Document(), Document(indexes=['email']), Columnar(rows)
for r in rows:
    kv.put(r['customer_id'], r)
    doc.upsert(r)
    docx.upsert(r)

print(f'== 1. Rows touched per query ({len(rows):,} customers) ==')


def touched(store, fn):
    before = store.touched
    fn()
    return store.touched - before


cases = [
    ('profile by customer_id', [('key-value', kv, lambda: kv.get(4242)), ('document', doc, lambda: doc.by_id(4242)),
                                ('columnar scan', col, lambda: col.by_id(4242))]),
    ('profile by email', [('document, no index', doc, lambda: doc.find('email', 'c4242@example.com')),
                          ('document, email index', docx, lambda: docx.find('email', 'c4242@example.com'))]),
    ('top 10 spenders in a region', [('columnar scan', col, lambda: col.top_spend('north')),
                                     ('document, no index', doc, lambda: doc.find('region', 'north'))]),
]
for query, options in cases:
    for name, store, fn in options:
        print(f'{query:<30} {name:<24} {touched(store, fn):>7,}')
print('top 10 in north:', [cid for _, cid in col.top_spend('north')][:5], '...')
print('same rows scanned, different bytes: the columnar scan reads 3 of 5 columns, the document scan whole documents')

print('\n== 2. Publishing day 2 while the API reads ==')
mixed, reads = in_place()
print(f'in-place upserts: {mixed} of {reads} reads saw day 1 and day 2 mixed')
mixed, reads, alias = alias_swap()
print(f'alias swap:       {mixed} of {reads} reads mixed; alias now {alias}')
mixed, reads, alias = alias_swap(expected=10_001)
print(f'alias swap, validation fails (expected 10,001 rows): alias stays {alias}')

print('\n== 3. Cache-aside in front of the store: 20 requests/s, new version every 300 s ==')
print(f'{"TTL s":>6} {"hit rate":>9} {"stale responses":>16}')
for ttl in (0, 10, 60, 300, 3600):
    hit, stale = cache_aside(ttl)
    print(f'{ttl:>6} {hit:>9.1%} {stale:>16.1%}')
