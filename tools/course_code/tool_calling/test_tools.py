import unittest

import tools as T
from tools import say, use


class ToolLoopTest(unittest.TestCase):
    def test_guard(self):
        self.assertIsNone(T.guard_sql('SELECT * FROM shipments'))
        self.assertIsNone(T.guard_sql('WITH x AS (SELECT 1) SELECT * FROM x;'))
        for bad in ['DELETE FROM shipments', 'SELECT 1; DROP TABLE shipments', 'select * from a; select 2',
                    'PRAGMA table_info(shipments)']:
            self.assertIsNotNone(T.guard_sql(bad), bad)

    def test_inputs_and_approval(self):
        h = T.Harness(T.make_warehouse(), approver=lambda n, a: a['days'] <= 2)
        self.assertEqual(h.execute('trigger_backfill', {'table': 'shipments', 'days': True}),
                         ('days must be integer', True))
        self.assertTrue(h.execute('trigger_backfill', {'table': 'shipments', 'days': 30})[1])
        self.assertFalse(h.execute('trigger_backfill', {'table': 'shipments', 'days': 2})[1])
        self.assertEqual(h.execute('nope', {})[0], 'unknown tool nope')

    def test_results_in_one_message(self):
        h = T.Harness(T.make_warehouse())
        m = T.ScriptedModel([
            {'stop_reason': 'tool_use', 'content': [use('a', 'list_tables'), use('b', 'get_freshness', table='shipments')]},
            {'stop_reason': 'end_turn', 'content': [say('done')]}])
        r = h.run(m, 'q')
        self.assertEqual(r['status'], 'answered')
        last = m.seen[1][-1]
        self.assertEqual((last['role'], [b['tool_use_id'] for b in last['content']]), ('user', ['a', 'b']))

    def test_turn_limit_and_answer_matches_data(self):
        h = T.Harness(T.make_warehouse())
        m = T.ScriptedModel([{'stop_reason': 'tool_use', 'content': [use(str(i), 'list_tables')]} for i in range(9)])
        self.assertEqual(h.run(m, 'q', max_turns=4)['status'], 'stopped: turn limit')
        db = T.make_warehouse()
        top = db.execute("SELECT region, SUM(julianday(delivered) - julianday(shipped) > sla_days), COUNT(*) "
                         "FROM shipments WHERE shipped = '2026-12-15' GROUP BY region ORDER BY 2 DESC").fetchone()
        self.assertEqual(top, ('south', 8, 28))          # the scripted answer in tools_lab.py states these numbers


if __name__ == '__main__':
    unittest.main()
