"""A local stand-in for the parts of Amazon Bedrock Knowledge Bases that moto does not implement.

moto (the AWS mock library) supports S3 and the bedrock-agent CreateKnowledgeBase control plane, but not data
sources, ingestion jobs or the Retrieve API. This module emulates their documented shapes so the lab can run
offline: S3 objects with .metadata.json sidecar files, chunking configurations (FIXED_SIZE, HIERARCHICAL, NONE),
ingestion job statistics for incremental sync, and Retrieve with the metadata filter grammar.
It is a teaching emulator: the real service uses an embedding model and a vector store, so its ranking, token
counting and limits differ. Words stand in for tokens here.
"""
import hashlib
import json
import math
import re
from collections import Counter

FILTER_OPS = {'equals', 'notEquals', 'greaterThan', 'greaterThanOrEquals', 'lessThan', 'lessThanOrEquals',
              'in', 'notIn', 'startsWith', 'listContains', 'stringContains', 'andAll', 'orAll'}


def read_source(s3, bucket):
    """Documents and their metadata from S3. A sidecar '<key>.metadata.json' holds {'metadataAttributes': {...}}."""
    keys = [o['Key'] for p in s3.get_paginator('list_objects_v2').paginate(Bucket=bucket) for o in p.get('Contents', [])]
    docs, meta, failed = {}, {}, []
    for k in keys:
        body = s3.get_object(Bucket=bucket, Key=k)['Body'].read()
        if k.endswith('.metadata.json'):
            try:
                meta[k[:-len('.metadata.json')]] = json.loads(body)['metadataAttributes']
            except (ValueError, KeyError):
                failed.append(k[:-len('.metadata.json')])
        else:
            docs[k] = body.decode('utf-8')
    return docs, meta, failed


def chunk(text, cfg):
    """Returns [(child_text, parent_text)]. Retrieval matches child text; HIERARCHICAL returns the parent."""
    words = text.split()
    strategy = cfg.get('chunkingStrategy', 'FIXED_SIZE')
    if strategy == 'NONE':
        return [(text, text)]
    if strategy == 'FIXED_SIZE':
        size = cfg['fixedSizeChunkingConfiguration']['maxTokens']
        step = max(1, int(size * (1 - cfg['fixedSizeChunkingConfiguration']['overlapPercentage'] / 100)))
        pieces = [' '.join(words[i:i + size]) for i in range(0, max(1, len(words) - size + step), step)]
        return [(p, p) for p in pieces if p]
    if strategy == 'HIERARCHICAL':
        h = cfg['hierarchicalChunkingConfiguration']
        parent_size, child_size = h['levelConfigurations'][0]['maxTokens'], h['levelConfigurations'][1]['maxTokens']
        out = []
        for i in range(0, len(words), parent_size):
            parent = words[i:i + parent_size]
            for j in range(0, len(parent), child_size):
                out.append((' '.join(parent[j:j + child_size]), ' '.join(parent)))
        return out
    raise ValueError(strategy)


class LocalKnowledgeBase:
    def __init__(self, kb_id, chunking):
        self.kb_id, self.chunking = kb_id, chunking
        self.chunks, self.doc_hash, self.jobs = [], {}, []

    def start_ingestion_job(self, s3, bucket):
        """Incremental sync: only new or changed documents (or metadata) are re-chunked; deleted ones removed."""
        docs, meta, bad_meta = read_source(s3, bucket)
        stats = Counter(numberOfDocumentsScanned=len(docs), numberOfMetadataDocumentsScanned=len(meta) + len(bad_meta))
        failures = []
        for key, text in sorted(docs.items()):
            if key in bad_meta:
                stats['numberOfDocumentsFailed'] += 1
                failures.append(f'{key}: metadata file is not valid JSON with metadataAttributes')
                continue
            h = hashlib.sha256((text + json.dumps(meta.get(key, {}), sort_keys=True)).encode()).hexdigest()
            if self.doc_hash.get(key) == h:
                continue
            stats['numberOfModifiedDocumentsIndexed' if key in self.doc_hash else 'numberOfNewDocumentsIndexed'] += 1
            self.chunks = [c for c in self.chunks if c['uri'] != f's3://{bucket}/{key}']
            for child, parent in chunk(text, self.chunking):
                self.chunks.append(dict(uri=f's3://{bucket}/{key}', child=child, parent=parent,
                                        metadata=dict(meta.get(key, {}), **{'x-amz-bedrock-kb-source-uri': f's3://{bucket}/{key}'})))
            self.doc_hash[key] = h
        for key in sorted(set(self.doc_hash) - set(docs)):
            self.chunks = [c for c in self.chunks if c['uri'] != f's3://{bucket}/{key}']
            del self.doc_hash[key]
            stats['numberOfDocumentsDeleted'] += 1
        job = dict(ingestionJobId=f'job-{len(self.jobs) + 1}', status='COMPLETE', statistics=dict(stats), failureReasons=failures)
        self.jobs.append(job)
        return {'ingestionJob': job}

    def retrieve(self, knowledgeBaseId, retrievalQuery, retrievalConfiguration=None):
        """Same request and response shape as bedrock-agent-runtime Retrieve. Scores are keyword TF-IDF here."""
        assert knowledgeBaseId == self.kb_id
        cfg = (retrievalConfiguration or {}).get('vectorSearchConfiguration', {})
        k, flt = cfg.get('numberOfResults', 5), cfg.get('filter')
        q = re.findall(r'[a-z0-9-]+', retrievalQuery['text'].lower())
        df = Counter(w for c in self.chunks for w in set(re.findall(r'[a-z0-9-]+', c['child'].lower())))
        n = len(self.chunks) or 1
        results = []
        for c in self.chunks:
            if flt and not matches(c['metadata'], flt):
                continue
            tf = Counter(re.findall(r'[a-z0-9-]+', c['child'].lower()))
            s = sum(tf[w] * math.log(1 + n / df[w]) for w in q if df.get(w))
            if s > 0:
                results.append((s, c))
        results.sort(key=lambda t: -t[0])
        top = max((s for s, _ in results), default=1)
        return {'retrievalResults': [
            {'content': {'text': c['parent']}, 'location': {'type': 'S3', 's3Location': {'uri': c['uri']}},
             'metadata': c['metadata'], 'score': round(s / top, 3)} for s, c in results[:k]]}


def matches(meta, f):
    """Evaluate a Retrieve metadata filter. A key missing from the metadata never matches (except notEquals/notIn)."""
    (op, arg), = f.items()
    if op not in FILTER_OPS:
        raise ValueError(f'unknown filter operator {op}')
    if op == 'andAll':
        return all(matches(meta, x) for x in arg)
    if op == 'orAll':
        return any(matches(meta, x) for x in arg)
    key, value = arg['key'], arg['value']
    if key not in meta:
        return op in ('notEquals', 'notIn')
    v = meta[key]
    return {
        'equals': lambda: v == value, 'notEquals': lambda: v != value,
        'greaterThan': lambda: v > value, 'greaterThanOrEquals': lambda: v >= value,
        'lessThan': lambda: v < value, 'lessThanOrEquals': lambda: v <= value,
        'in': lambda: v in value, 'notIn': lambda: v not in value,
        'startsWith': lambda: isinstance(v, str) and v.startswith(value),
        'listContains': lambda: isinstance(v, list) and value in v,
        'stringContains': lambda: isinstance(v, str) and value in v,
    }[op]()
