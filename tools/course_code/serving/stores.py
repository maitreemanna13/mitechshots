"""Three serving store shapes, counting the rows each query touches.

KeyValue models a key-value cache such as Redis; Document models a document store such as MongoDB with optional
secondary indexes; Columnar models an analytical store that answers by scanning a column. They are models of
access paths, not of the products: real latency depends on hardware, network and configuration.
"""


def customers(n: int = 10_000, day: int = 1) -> list:
    """Gold rows for one day. Deterministic."""
    regions = ['north', 'south', 'east', 'west']
    return [{'customer_id': i, 'email': f'c{i}@example.com', 'region': regions[i % 4],
             'spend': (i * 37 + day * 11) % 5_000, 'day': day} for i in range(n)]


class KeyValue:
    def __init__(self):
        self.data, self.touched = {}, 0

    def put(self, key, value):
        self.data[key] = value

    def get(self, key):
        self.touched += 1
        return self.data.get(key)


class Document:
    def __init__(self, indexes=()):
        self.docs, self.indexes, self.touched = {}, {f: {} for f in indexes}, 0

    def upsert(self, doc):
        self.docs[doc['customer_id']] = doc
        for f, idx in self.indexes.items():
            idx[doc[f]] = doc['customer_id']

    def by_id(self, key):
        self.touched += 1
        return self.docs.get(key)

    def find(self, field, value):
        if field in self.indexes:
            self.touched += 1
            key = self.indexes[field].get(value)
            return [self.docs[key]] if key is not None else []
        self.touched += len(self.docs)                 # collection scan
        return [d for d in self.docs.values() if d[field] == value]


class Columnar:
    def __init__(self, rows):
        self.cols = {k: [r[k] for r in rows] for k in rows[0]}
        self.touched = 0

    def top_spend(self, region, k=10):
        n = len(self.cols['region'])
        self.touched += n                               # reads three columns, every row
        rows = [(self.cols['spend'][i], self.cols['customer_id'][i]) for i in range(n)
                if self.cols['region'][i] == region]
        return sorted(rows, reverse=True)[:k]

    def by_id(self, key):
        self.touched += len(self.cols['customer_id'])   # no index: scan
        i = self.cols['customer_id'].index(key)
        return {k: v[i] for k, v in self.cols.items()}
