import unittest

import k8s as K

GiB = 1024


class Containers(unittest.TestCase):
    def test_layer_order_saves_rebuilds(self):
        totals = {}
        for name, df in (('bad', K.BAD), ('good', K.GOOD)):
            cache, total = {}, 0
            for i, files in enumerate(K.commits()):
                secs = K.build(df, files, cache)[1]
                total += secs if i else 0
            totals[name] = total
        self.assertLess(totals['good'], totals['bad'] / 3)

    def test_qos(self):
        self.assertEqual(K.qos({}), 'BestEffort')
        self.assertEqual(K.qos({'requests': {'cpu': 1, 'memory': 1}, 'limits': {'cpu': 1, 'memory': 1}}), 'Guaranteed')
        self.assertEqual(K.qos({'requests': {'cpu': 1}, 'limits': {'cpu': 2}}), 'Burstable')

    def test_limits(self):
        oom = {'limits': {'memory': 3 * GiB}, 'usage': {'cpu': 1, 'memory': 5 * GiB}, 'work_min': 15}
        thr = {'limits': {'cpu': 1, 'memory': 6 * GiB}, 'usage': {'cpu': 2, 'memory': 5 * GiB}, 'work_min': 20}
        self.assertEqual(K.run(oom)[0], 'OOMKilled')
        self.assertEqual(K.run(thr)[1], 40)

    def test_eviction_and_autoscale(self):
        g = {'name': 'g', 'requests': {'cpu': 4, 'memory': 14 * GiB}, 'limits': {'cpu': 4, 'memory': 14 * GiB},
             'usage': {'cpu': 4, 'memory': 12 * GiB}}
        be = {'name': 'be', 'usage': {'cpu': 1, 'memory': 9 * GiB}}
        self.assertEqual(K.evict([g, dict(g, name='g2'), be], 32 * GiB), ['be'])
        pods = [dict(g, name=f'e{i}') for i in range(5)]
        placed, added, pending = K.autoscale(pods, [{'name': 'n1', 'cpu': 8, 'memory': 32 * GiB}],
                                             {'cpu': 8, 'memory': 32 * GiB}, 3)
        self.assertEqual((added, pending), (2, []))


if __name__ == '__main__':
    unittest.main()
