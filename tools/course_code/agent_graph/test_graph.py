import unittest

import onboard as O
from minigraph import END, START, MemorySaver, RecursionLimit, StateGraph, append


class GraphTests(unittest.TestCase):
    def test_reducer_appends(self):
        g = StateGraph(reducers={'log': append})
        g.add_node('a', lambda s: {'log': ['a'], 'x': 1})
        g.add_node('b', lambda s: {'log': ['b'], 'x': 2})
        g.add_edge(START, 'a')
        g.add_edge('a', 'b')
        g.add_edge('b', END)
        r = g.compile().invoke({'log': ['start']})
        self.assertEqual(r['state']['log'], ['start', 'a', 'b'])
        self.assertEqual(r['state']['x'], 2)

    def test_validation_loop(self):
        trace = []
        O.build(O.World(), [O.BAD, O.BAD, O.GOOD], approver=lambda s: 'approve').invoke(O.start_state(), trace=trace)
        self.assertEqual(trace.count('propose'), 3)

    def test_interrupt_then_resume(self):
        saver, w = MemorySaver(), O.World()
        app = O.build(w, [O.GOOD], saver=saver)
        self.assertEqual(app.invoke(O.start_state(), thread='x')['status'], 'interrupted')
        self.assertEqual(w.tables, [])
        self.assertEqual(app.invoke(thread='x', resume='approve')['status'], 'done')
        self.assertEqual(w.tables, ['silver.meter_reads'])

    def test_checkpoint_prevents_repeat_side_effects(self):
        w = O.World(fail_register=1)
        app = O.build(w, [O.GOOD], approver=lambda s: 'approve', saver=MemorySaver())
        with self.assertRaises(ConnectionError):
            app.invoke(O.start_state(), thread='y')
        app.invoke(thread='y')
        self.assertEqual(w.calls['create'], 1)
        self.assertEqual(w.catalog, ['silver.meter_reads'])

    def test_recursion_limit(self):
        with self.assertRaises(RecursionLimit):
            O.build(O.World(), [O.BAD], approver=lambda s: 'approve', limit=6).invoke(O.start_state())


if __name__ == '__main__':
    unittest.main()
