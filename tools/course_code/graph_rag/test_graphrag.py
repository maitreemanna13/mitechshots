import unittest

import graphrag as G


class GraphRagTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = G.world(seed=5, n_equipment=30, n_incidents=60)
        cls.docs = G.documents(cls.w)
        cls.triples = [t for d in cls.docs for t in G.extract(d)]
        cls.g = G.Graph(cls.triples)

    def test_extract_register_both_phrasings(self):
        a = G.extract(dict(id='x', text='P-101 is a HX-200 supplied by Hydra Ltd and installed at North.'))
        b = G.extract(dict(id='y', text='Installed at North: P-101 (model HX-200, vendor Hydra Ltd).'))
        self.assertEqual([t[:3] for t in a], [t[:3] for t in b])
        self.assertEqual(G.extract(dict(id='z', text='North took delivery of model HX-200 from Hydra, tagged P-101.')), [])

    def test_resolve_aliases(self):
        for alias in ('Hydra', 'Hydra Limited', 'hydra ltd'):
            self.assertEqual(G.resolve(alias), 'Hydra Ltd')
        self.assertEqual(G.resolve('Unknown Co'), 'Unknown Co')

    def test_every_triple_keeps_its_source(self):
        ids = {d['id'] for d in self.docs}
        self.assertTrue(all(src in ids for *_, src in self.triples))

    def test_traversal_matches_truth_when_extraction_is_complete(self):
        for q in G.questions(self.w):
            got = q['ask'][0](self.g, *q['ask'][1:])
            self.assertTrue(got <= self.g.nodes)                 # answers are nodes of the graph, never invented
        q = next(q for q in G.questions(self.w) if q['kind'] == 'site failures')
        self.assertGreater(G.f1(q['ask'][0](self.g, *q['ask'][1:]), q['answer']), 0.8)

    def test_graph_beats_chunks_on_multi_hop(self):
        qs = G.questions(self.w)
        graph = sum(G.f1(q['ask'][0](self.g, *q['ask'][1:]), q['answer']) for q in qs)
        chunks = sum(G.f1(G.chunk_answer(self.docs, q, 5)[0], q['answer']) for q in qs)
        self.assertGreater(graph, chunks)

    def test_communities_cover_and_global_counts(self):
        cs = G.communities(self.g)
        members = [n for c in cs for n in c]
        self.assertEqual(len(members), len(set(members)))       # disjoint
        top, total = G.global_answer([G.summarise(self.g, c) for c in cs])
        self.assertEqual(len(top), 3)
        self.assertLessEqual(sum(total.values()), len(self.w['incidents']))

    def test_f1(self):
        self.assertEqual(G.f1({'a'}, {'a'}), 1.0)
        self.assertEqual(G.f1(set(), {'a'}), 0.0)
        self.assertAlmostEqual(G.f1({'a', 'b'}, {'a'}), 2 / 3)


if __name__ == '__main__':
    unittest.main()
