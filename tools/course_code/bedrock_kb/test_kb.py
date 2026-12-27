import json
import unittest

import boto3
from moto import mock_aws

import kb_local as K


class KnowledgeBaseTests(unittest.TestCase):
    def test_filters(self):
        meta = {'site': 'north', 'year': 2023, 'groups': ['eng', 'ops'], 'title': 'Pump runbook'}
        self.assertTrue(K.matches(meta, {'equals': {'key': 'site', 'value': 'north'}}))
        self.assertTrue(K.matches(meta, {'andAll': [{'greaterThan': {'key': 'year', 'value': 2020}},
                                                    {'listContains': {'key': 'groups', 'value': 'ops'}}]}))
        self.assertTrue(K.matches(meta, {'orAll': [{'equals': {'key': 'site', 'value': 'south'}},
                                                   {'startsWith': {'key': 'title', 'value': 'Pump'}}]}))
        self.assertFalse(K.matches(meta, {'equals': {'key': 'plant', 'value': 'north'}}))
        self.assertTrue(K.matches(meta, {'notEquals': {'key': 'plant', 'value': 'north'}}))
        with self.assertRaises(ValueError):
            K.matches(meta, {'like': {'key': 'site', 'value': 'n%'}})

    def test_fixed_size_overlap(self):
        text = ' '.join(str(i) for i in range(100))
        chunks = K.chunk(text, {'chunkingStrategy': 'FIXED_SIZE',
                                'fixedSizeChunkingConfiguration': {'maxTokens': 20, 'overlapPercentage': 50}})
        self.assertEqual(chunks[1][0].split()[0], '10')
        self.assertTrue(all(len(c.split()) <= 20 for c, _ in chunks))

    def test_hierarchical_returns_parent(self):
        text = ' '.join(f'w{i}' for i in range(100))
        cfg = {'chunkingStrategy': 'HIERARCHICAL', 'hierarchicalChunkingConfiguration': {
            'levelConfigurations': [{'maxTokens': 50}, {'maxTokens': 10}], 'overlapTokens': 0}}
        chunks = K.chunk(text, cfg)
        self.assertEqual(len(chunks), 10)
        self.assertEqual(len(chunks[0][1].split()), 50)

    def test_incremental_ingestion_statistics(self):
        with mock_aws():
            s3 = boto3.client('s3', region_name='us-east-1')
            s3.create_bucket(Bucket='kb-test')
            for i in range(3):
                s3.put_object(Bucket='kb-test', Key=f'd{i}.txt', Body=f'document {i} about pumps'.encode())
            kb = K.LocalKnowledgeBase('kb1', {'chunkingStrategy': 'NONE'})
            first = kb.start_ingestion_job(s3, 'kb-test')['ingestionJob']['statistics']
            self.assertEqual(first['numberOfNewDocumentsIndexed'], 3)
            again = kb.start_ingestion_job(s3, 'kb-test')['ingestionJob']['statistics']
            self.assertNotIn('numberOfNewDocumentsIndexed', again)
            s3.delete_object(Bucket='kb-test', Key='d0.txt')
            s3.put_object(Bucket='kb-test', Key='d1.txt.metadata.json', Body=json.dumps({'metadataAttributes': {'site': 'north'}}).encode())
            third = kb.start_ingestion_job(s3, 'kb-test')['ingestionJob']['statistics']
            self.assertEqual((third['numberOfDocumentsDeleted'], third['numberOfModifiedDocumentsIndexed']), (1, 1))
            res = kb.retrieve(knowledgeBaseId='kb1', retrievalQuery={'text': 'pumps'},
                              retrievalConfiguration={'vectorSearchConfiguration': {
                                  'numberOfResults': 5, 'filter': {'equals': {'key': 'site', 'value': 'north'}}}})
            self.assertEqual([r['location']['s3Location']['uri'] for r in res['retrievalResults']], ['s3://kb-test/d1.txt'])


if __name__ == '__main__':
    unittest.main()
