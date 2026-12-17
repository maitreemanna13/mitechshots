"""Lab: a successful run that is wrong and slow. Read metrics, traces and logs together."""
import obs as O


def main():
    tel = O.simulate()
    today = 15
    trace = f'run-{today:02d}'
    spans = [s for s in tel.spans if s['trace_id'] == trace]
    root = next(s for s in spans if s['parent'] is None)
    print(f'Telemetry for 15 days: {len(tel.spans)} spans, {len(tel.logs)} log lines, {len(tel.metrics)} metric points')
    print(f'Day 15 run status: {root["status"]}  (every task OK: {all(s["status"] == "OK" for s in spans)})')

    print('\n1. Trace for day 15 (minutes after 01:00)')
    for s in sorted((s for s in spans if s['parent']), key=lambda s: s['start']):
        bar = ' ' * int(s['start'] / 4) + '#' * max(1, int((s['end'] - s['start']) / 4))
        print(f'   {s["name"]:<17} {s["start"]:>6.1f} {s["end"]:>6.1f}  {bar}')
    yesterday = next(s for s in tel.spans if s['trace_id'] == 'run-14' and s['parent'] is None)
    print(f'   run took {root["end"]:.1f} min (day 14: {yesterday["end"]:.1f} min)')
    print('   critical path: ' + ' -> '.join(O.critical_path(spans)))

    print('\n2. Metric anomalies (robust z-score against days 1-14, |z| >= 4)')
    for task, name, v, med, z in O.anomalies(tel.metrics, today):
        print(f'   {task:<10} {name:<12} today {v:>12,.4f}  median {med:>12,.4f}  z {z:>7.1f}')

    print('\n3. Logs for the anomalous spans (WARN and above)')
    for task in ('validate', 'transform'):
        for l in O.logs_for(tel, f'{trace}/{task}', 'WARN'):
            extra = {k: v for k, v in l.items() if k not in ('t', 'level', 'trace_id', 'span_id', 'event')}
            print(f'   {task:<10} {l["level"]} {l["event"]} {extra}')
    landed = next(m['value'] for m in tel.metrics if m['day'] == today and m['task'] == 'land' and m['name'] == 'rows_out')
    valid = next(m['value'] for m in tel.metrics if m['day'] == today and m['task'] == 'validate' and m['name'] == 'rows_out')
    print(f'\n   validate rejected {landed - valid:,} of {landed:,} rows and the run still reported success')
    hist = [m['value'] for m in tel.metrics if m['day'] < today and m['task'] == 'validate' and m['name'] == 'rows_out']
    print(f'   validate rows_out alone: z {O.robust_z(hist, valid):.1f} -> normal volume swings hide it; the pass ratio does not')


if __name__ == '__main__':
    main()
