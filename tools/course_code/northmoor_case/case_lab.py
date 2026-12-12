from pipeline import build, run
from programme import PROGRAMME, parallel_run, phase_gates, still_reading

print('== 1. The board asks for evidence ==')
for phase, question, ok, evidence in phase_gates(PROGRAMME):
    print(f"{phase}  {'pass' if ok else 'OPEN'}  {question:<38} {evidence}")

print('\n== 2. Two weeks later ==')
PROGRAMME['columns without a decision'] = []
PROGRAMME['temporary feeds'][1] = ('accounts to customer table', 'CRM', 'wave 2')
PROGRAMME['change requests'][1] = ('C2', 'R3')
print('open points:', sum(not ok for _, _, ok, _ in phase_gates(PROGRAMME)))

print('\n== 3. Eight nights next to the old workbook ==')
con = build()
for night in range(1, 9):
    run(con, night)
    run(con, night)                      # every night is run twice, to prove that it is safe
days, cutover = parallel_run(con, range(1, 9))
print('day     old     new  unexplained  published  good days in a row')
for day, old, new, rest, row in days:
    print(f"{day:>3}  {old:>6}  {new[0]:>6}  {rest:>11}  night {new[1]:<3}  {row:>10}")
for day, text in con.execute('SELECT day, text FROM problem'):
    print(f'day {day} was held: {text}')
print(con.execute('SELECT count(*) FROM pl_event').fetchone()[0], 'events stored; cutover allowed after day', cutover)

print('\n== 4. May the old report be switched off after day 9? ==')
print('still opened since day 9 by:', ', '.join(still_reading(9)))

print('\n== 5. What if the check had not existed? ==')
import pipeline
pipeline.check = lambda con, day: None
blind = build()
for night in range(1, 9):
    run(blind, night)
for day, old, new, rest, row in parallel_run(blind, range(1, 9))[0]:
    if rest != 0 or new[0] != con.execute('SELECT pence FROM report WHERE day = ?', (day,)).fetchone()[0]:
        right = con.execute('SELECT pence FROM report WHERE day = ?', (day,)).fetchone()[0]
        print(f'day {day}: published {new[0]}, correct {right}')
