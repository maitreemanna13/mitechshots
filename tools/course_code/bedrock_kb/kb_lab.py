"""Lab: an Amazon Bedrock knowledge base over S3, offline. moto provides S3 and the CreateKnowledgeBase control
plane; kb_local emulates ingestion jobs, chunking and Retrieve with metadata filters (see its docstring)."""
import json
import random

import boto3
from moto import mock_aws

import kb_local

REGION, BUCKET = 'us-east-1', 'corvane-kb-docs'
FILLER = ('check isolate confirm record inspect replace pressure flow valve seal pump motor alarm operator shift '
          'procedure step site permit lockout').split()


def make_docs(seed=6, n=40):
    rnd = random.Random(seed)
    docs = {}
    for i in range(n):
        pump = f'P-{200 + i}'
        fact = f'The coupling bolt torque for pump {pump} is {rnd.choice([45, 60, 85, 110])} Nm.'
        words = [rnd.choice(FILLER) for _ in range(rnd.randint(150, 600))]
        words.insert(rnd.randrange(len(words)), fact)
        meta = {'site': rnd.choice(['north', 'south', 'harbour']), 'doc_type': rnd.choice(['runbook', 'manual']),
                'year': rnd.randrange(2016, 2026), 'groups': rnd.choice([['eng'], ['eng', 'ops'], ['ops']])}
        docs[f'{meta["doc_type"]}s/{pump.lower()}.txt'] = (' '.join(words), meta, pump, fact)
    return docs


FIXED = lambda size, overlap: {'chunkingStrategy': 'FIXED_SIZE',
                               'fixedSizeChunkingConfiguration': {'maxTokens': size, 'overlapPercentage': overlap}}
HIER = {'chunkingStrategy': 'HIERARCHICAL', 'hierarchicalChunkingConfiguration': {
    'levelConfigurations': [{'maxTokens': 400}, {'maxTokens': 60}], 'overlapTokens': 0}}

with mock_aws():
    s3 = boto3.client('s3', region_name=REGION)
    s3.create_bucket(Bucket=BUCKET)
    docs = make_docs()
    for key, (text, meta, _, _) in docs.items():
        s3.put_object(Bucket=BUCKET, Key=key, Body=text.encode())
        s3.put_object(Bucket=BUCKET, Key=key + '.metadata.json', Body=json.dumps({'metadataAttributes': meta}).encode())
    print(f'1. S3 bucket {BUCKET}: {len(docs)} documents, each with a .metadata.json sidecar')
    print(f"   e.g. {next(iter(docs))}.metadata.json = {json.dumps({'metadataAttributes': next(iter(docs.values()))[1]})}")

    agent = boto3.client('bedrock-agent', region_name=REGION)
    kb = agent.create_knowledge_base(
        name='corvane-runbooks', roleArn='arn:aws:iam::123456789012:role/corvane-kb',
        knowledgeBaseConfiguration={'type': 'VECTOR', 'vectorKnowledgeBaseConfiguration': {
            'embeddingModelArn': f'arn:aws:bedrock:{REGION}::foundation-model/amazon.titan-embed-text-v2:0'}},
        storageConfiguration={'type': 'OPENSEARCH_SERVERLESS', 'opensearchServerlessConfiguration': {
            'collectionArn': f'arn:aws:aoss:{REGION}:123456789012:collection/corvane',
            'vectorIndexName': 'runbooks', 'fieldMapping': {'vectorField': 'embedding', 'textField': 'text',
                                                            'metadataField': 'metadata'}}})['knowledgeBase']
    print(f"\n2. Knowledge base created with moto: name {kb['name']}, status {kb['status']}, "
          f"storage {kb['storageConfiguration']['type']} (the id is generated, so it is not printed)")

    print('\n3. Chunking strategies (data source setting, fixed at creation): 40 questions about one bolt torque each')
    print(f"   {'strategy':<30}{'chunks':>7}{'fact in top 3':>15}{'words returned':>16}")
    for name, cfg in (('FIXED_SIZE 300, 20% overlap', FIXED(300, 20)), ('FIXED_SIZE 60, 10% overlap', FIXED(60, 10)),
                      ('HIERARCHICAL parent 400, child 60', HIER), ('NONE (whole document)', {'chunkingStrategy': 'NONE'})):
        local = kb_local.LocalKnowledgeBase(kb['knowledgeBaseId'], cfg)
        local.start_ingestion_job(s3, BUCKET)
        hits, words = 0, 0
        for key, (_, _, pump, fact) in docs.items():
            res = local.retrieve(knowledgeBaseId=kb['knowledgeBaseId'],
                                 retrievalQuery={'text': f'coupling bolt torque {pump}'},
                                 retrievalConfiguration={'vectorSearchConfiguration': {'numberOfResults': 3}})
            hits += any(fact in r['content']['text'] for r in res['retrievalResults'])
            words += sum(len(r['content']['text'].split()) for r in res['retrievalResults'])
        print(f'   {name:<34}{len(local.chunks):>3}{hits:>12}/40{words / len(docs):>16.0f}')
    print('   hierarchical matches on 60-word children and returns the 400-word parent; with no overlap, 3 facts were')
    print('   split between children, so their words no longer matched together; FIXED_SIZE 60 kept them with 10% overlap')

    kbl = kb_local.LocalKnowledgeBase(kb['knowledgeBaseId'], FIXED(300, 20))
    job = kbl.start_ingestion_job(s3, BUCKET)['ingestionJob']
    print(f"\n4. Ingestion job 1: {job['statistics']}")
    keys = list(docs)
    s3.put_object(Bucket=BUCKET, Key=keys[0], Body=(docs[keys[0]][0] + ' Updated after audit.').encode())
    s3.put_object(Bucket=BUCKET, Key=keys[1] + '.metadata.json',
                  Body=json.dumps({'metadataAttributes': dict(docs[keys[1]][1], year=2026)}).encode())
    for k in keys[2:4]:
        s3.delete_object(Bucket=BUCKET, Key=k)
        s3.delete_object(Bucket=BUCKET, Key=k + '.metadata.json')
    s3.put_object(Bucket=BUCKET, Key='runbooks/p-900.txt', Body=b'The coupling bolt torque for pump P-900 is 70 Nm.')
    s3.put_object(Bucket=BUCKET, Key='runbooks/p-900.txt.metadata.json', Body=b'{"site": "north"')
    job = kbl.start_ingestion_job(s3, BUCKET)['ingestionJob']
    print('   changes: 1 text edit, 1 metadata edit, 2 deletions, 1 new document with broken metadata JSON')
    print(f"   ingestion job 2: {job['statistics']}")
    print(f"   failure reasons: {job['failureReasons']}")

    print('\n5. Retrieve with metadata filters (same request body as bedrock-agent-runtime retrieve)')
    filters = {
        'site = north': {'equals': {'key': 'site', 'value': 'north'}},
        'runbooks from 2022 on': {'andAll': [{'equals': {'key': 'doc_type', 'value': 'runbook'}},
                                             {'greaterThanOrEquals': {'key': 'year', 'value': 2022}}]},
        'readable by group ops': {'listContains': {'key': 'groups', 'value': 'ops'}},
        'key that no document has': {'equals': {'key': 'plant', 'value': 'north'}},
    }
    for label, flt in filters.items():
        res = kbl.retrieve(knowledgeBaseId=kb['knowledgeBaseId'], retrievalQuery={'text': 'coupling bolt torque pump'},
                           retrievalConfiguration={'vectorSearchConfiguration': {'numberOfResults': 100, 'filter': flt}})
        uris = {r['location']['s3Location']['uri'] for r in res['retrievalResults']}
        print(f'   {label:<26} {len(uris):>2} documents match')
    top = kbl.retrieve(knowledgeBaseId=kb['knowledgeBaseId'], retrievalQuery={'text': f'coupling bolt torque {docs[keys[5]][2]}'},
                       retrievalConfiguration={'vectorSearchConfiguration': {'numberOfResults': 1}})['retrievalResults'][0]
    print(f"   one result: uri {top['location']['s3Location']['uri']}, score {top['score']}, "
          f"metadata keys {sorted(top['metadata'])}")
