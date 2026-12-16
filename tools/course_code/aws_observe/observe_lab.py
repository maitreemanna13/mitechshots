"""Module 11 lab: freshness metrics and alarms, an SLO, structured logs and an access audit, on moto."""
from aws_local import clients, mock_aws
import observe as O


def hhmm(i):
    minutes = i * 5
    return f'day {minutes // 1440 + 1} {minutes % 1440 // 60:02d}:{minutes % 60:02d}'


def main():
    with mock_aws():
        cw, logs = clients('cloudwatch', 'logs')
        values = O.freshness()
        O.publish(cw, values)
        got = O.read_back(cw, len(values))
        print(f'1. Freshness metric: {len(got)} five-minute datapoints read back from CloudWatch '
              f'(matches what was sent: {got == values})')
        print(f'   {len(O.SPIKES)} single late batches; one outage of {len(O.INCIDENT)} periods starting '
              f'{hhmm(O.INCIDENT.start)}')

        print('\n2. Alarm rules on freshness > 60 minutes')
        for m, n in [(1, 1), (2, 3), (3, 5)]:
            starts = O.alarm_episodes(got, m, n)
            outage = [s for s in starts if s in O.INCIDENT]
            delay = (outage[0] - O.INCIDENT.start) * 5 if outage else None
            print(f'   {m} of {n}: {len(starts)} alarm{"s" if len(starts) != 1 else ""}, {len(starts) - len(outage)} false, '
                  f'outage detected after {delay} min')
        a = O.register_alarm(cw, 3, 5)
        print(f'   registered: {a["AlarmName"]} {a["Statistic"]} > {a["Threshold"]:.0f}, '
              f'{a["DatapointsToAlarm"]} of {a["EvaluationPeriods"]} x {a["Period"]} s, '
              f'missing data treated as {a["TreatMissingData"]}')

        print('\n3. Freshness SLO: 99% of periods at or under 60 minutes')
        ratio, budget, bad = O.slo(got)
        print(f'   achieved {ratio:.2%}; budget {budget:.1f} bad periods in 48 h; used {bad} '
              f'({bad / budget:.0%} of budget)')

        print('\n4. Structured logs in CloudWatch Logs (plain-term filter; moto ignores JSON patterns)')
        group, t0 = O.write_logs(logs)
        errs = O.errors(logs, group, t0)
        print(f'   {len(errs)} ERROR events: ' + ', '.join(f'run {e["run"]} {e["step"]}' for e in errs))

    print('\n5. Access audit of PII reads (CloudTrail-style data events, generated)')
    events = O.access_events()
    print(f'   {len(events)} events from {len({e["role"] for e in events})} roles')
    for why, e in O.audit(events):
        print(f'   {why:<22} {e["role"]:<16} day {e["day"] + 1} {e["hour"]:02d}:00, {e["objects"]} objects')


if __name__ == '__main__':
    main()
