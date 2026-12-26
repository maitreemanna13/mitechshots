"""Lab: an assistant with tools on a warehouse. Run: python tools_lab.py"""
import tools as T
from tools import say, use

LATE_SQL = ("SELECT region, SUM(julianday(delivered) - julianday(shipped) > sla_days) AS late, COUNT(*) AS shipped "
            "FROM shipments WHERE shipped = '2026-12-15' GROUP BY region ORDER BY late DESC")

print('Tools offered to the model:')
for name, t in T.TOOLS.items():
    print('   %-16s %s%s' % (name, t['description'], '' if not t.get('needs_approval') else ' [approval]'))


def show(title, result, harness):
    print('\n' + title)
    for turn, name, args, outcome in harness.audit:
        print('   turn %d  %-16s %-5s %s' % (turn, name, outcome, args))
    print('   status: %s after %d model call(s)' % (result['status'], result['turns']))
    if result['answer']:
        print('   answer: ' + result['answer'])


# 1. A normal question: parallel calls, one SQL error, recovery, answer
h = T.Harness(T.make_warehouse())
model = T.ScriptedModel([
    {'stop_reason': 'tool_use', 'content': [say('I will check the tables and freshness first.'),
                                            use('t1', 'list_tables'), use('t2', 'get_freshness', table='shipments')]},
    {'stop_reason': 'tool_use', 'content': [use('t3', 'run_sql', sql="SELECT region, COUNT(*) FROM shipments "
                                                                     "WHERE is_late = 1 GROUP BY region")]},
    {'stop_reason': 'tool_use', 'content': [use('t4', 'describe_table', table='shipments')]},
    {'stop_reason': 'tool_use', 'content': [use('t5', 'run_sql', sql=LATE_SQL)]},
    {'stop_reason': 'end_turn', 'content': [say('South had the most late shipments on 15 December: 8 of 28. '
                                                'Data was loaded at 05:40 today, so it is current.')]},
])
r = h.run(model, 'Which region had the most late shipments yesterday, and is the data fresh?')
show('1. "Which region had the most late shipments yesterday?"', r, h)
second_call = model.seen[1]
print('   the model\'s 2nd call saw one user message with %d tool results: %s'
      % (len(second_call[-1]['content']), [b['tool_use_id'] for b in second_call[-1]['content']]))
print('   the SQL error it recovered from: ' + model.seen[2][-1]['content'][0]['content'])
print('   query result it answered from: ' + model.seen[4][-1]['content'][0]['content'])

# 2. Guards: a write statement and an unapproved backfill
h = T.Harness(T.make_warehouse(), approver=lambda name, args: args.get('days', 0) <= 2)
model = T.ScriptedModel([
    {'stop_reason': 'tool_use', 'content': [use('a1', 'run_sql', sql="DELETE FROM shipments WHERE region = 'south'")]},
    {'stop_reason': 'tool_use', 'content': [use('a2', 'run_sql', sql='SELECT 1; DROP TABLE shipments')]},
    {'stop_reason': 'tool_use', 'content': [use('a3', 'trigger_backfill', table='shipments', days=30)]},
    {'stop_reason': 'tool_use', 'content': [use('a4', 'trigger_backfill', table='shipments', days='2')]},
    {'stop_reason': 'end_turn', 'content': [say('I cannot change data or start a 30-day backfill. '
                                                'Please ask the platform team to approve it.')]},
])
r = h.run(model, 'South looks wrong. Clean it up and reload the last month.')
show('2. "Clean it up and reload the last month"', r, h)
print('   rows still in shipments: %d' % h.db.execute('SELECT COUNT(*) FROM shipments').fetchone()[0])

# 3. A model stuck in a loop
h = T.Harness(T.make_warehouse())
model = T.ScriptedModel([{'stop_reason': 'tool_use', 'content': [use('l%d' % i, 'list_tables')]} for i in range(10)])
r = h.run(model, 'Find everything about deliveries.', max_turns=6)
show('3. A model that keeps listing tables', r, h)

# 4. Large results are capped
h = T.Harness(T.make_warehouse())
out, _ = h.execute('run_sql', {'sql': 'SELECT id FROM shipments'})
print('\n4. SELECT id FROM shipments returns %d characters to the model, ending: ...%s' % (len(out), out[-26:]))
