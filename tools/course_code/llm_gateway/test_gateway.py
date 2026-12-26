import unittest

import gateway as G


class GatewayContract(unittest.TestCase):
    def test_conformance_all_providers(self):
        g = G.Gateway()
        for name in g.providers:
            res = G.conformance(name, g)
            self.assertTrue(all(v is True or v == 'n/a' for v in res.values()), (name, res))

    def test_policy_and_capability_routing(self):
        g = G.Gateway()
        tooled_conf = G.ChatRequest([{'role': 'user', 'content': 'rows?'}], tools=[G.ROW_TOOL], data_class='confidential')
        self.assertEqual(g.candidates(tooled_conf), ['provider-a'])
        plain_conf = G.ChatRequest([{'role': 'user', 'content': 'hi'}], data_class='confidential')
        self.assertNotIn('provider-b', g.candidates(plain_conf))

    def test_failover_stays_within_policy(self):
        g = G.Gateway()
        g.providers['provider-a'][0].down = True
        conf = G.ChatRequest([{'role': 'user', 'content': 'Summarise'}], data_class='confidential')
        self.assertEqual(g.chat(conf).provider, 'self-hosted')
        with self.assertRaises(G.ProviderError):
            g.chat(G.ChatRequest([{'role': 'user', 'content': 'rows?'}], tools=[G.ROW_TOOL], data_class='confidential'))
        self.assertEqual(g.log[-1][2], 'failed')

    def test_wire_formats_normalise_identically(self):
        g = G.Gateway()
        req = G.ChatRequest([{'role': 'user', 'content': 'How many rows are in orders?'}], tools=[G.ROW_TOOL])
        out = []
        for name in ('provider-a', 'provider-b'):
            p, a = g.providers[name]
            r = a.from_wire(p.call(a.to_wire(req, '')), p)
            out.append((r.stop, r.tool_calls[0].name, r.tool_calls[0].args))
        self.assertEqual(out[0], out[1])


if __name__ == '__main__':
    unittest.main()
