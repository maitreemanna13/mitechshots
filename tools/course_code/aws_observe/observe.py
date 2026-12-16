"""Pipeline observability and audit with boto3 against moto: CloudWatch metrics, alarms, Logs, and access audit.

moto 5.2.7 stores and returns metrics, alarms and log events. It does not evaluate alarms, and it ignores JSON
filter patterns such as { $.level = "ERROR" } (it returns every event), so this lab uses plain-term log filters and
evaluates alarm rules and audit questions in Python. Alarm semantics modelled from the CloudWatch documentation
(checked 2026-12-16): an alarm fires when DatapointsToAlarm of the last EvaluationPeriods datapoints breach.
"""
import datetime as dt
import json
import statistics

NS, PIPE = 'Calder/Pipelines', [{'Name': 'Pipeline', 'Value': 'claims'}]
BASE = dt.datetime(2026, 12, 14, tzinfo=dt.timezone.utc)
PERIOD = 300
THRESHOLD = 60  # minutes of staleness
INCIDENT = range(300, 312)  # 12 periods: a real hour-long outage
SPIKES = {40, 95, 170, 222, 410, 500}  # single late batches that recover on their own


def freshness():
    """576 five-minute datapoints (48 hours) of data age in minutes."""
    out = []
    for i in range(576):
        v = 12 + (i * 37) % 14
        if i in SPIKES:
            v = 75
        if i in INCIDENT:
            v = 70 + 5 * (i - INCIDENT.start)
        out.append(float(v))
    return out


def publish(cw, values):
    for start in range(0, len(values), 500):
        cw.put_metric_data(Namespace=NS, MetricData=[
            {'MetricName': 'FreshnessMinutes', 'Dimensions': PIPE, 'Unit': 'None',
             'Timestamp': BASE + dt.timedelta(seconds=PERIOD * i), 'Value': values[i]}
            for i in range(start, min(start + 500, len(values)))])


def read_back(cw, n):
    pts = cw.get_metric_statistics(Namespace=NS, MetricName='FreshnessMinutes', Dimensions=PIPE, StartTime=BASE,
                                   EndTime=BASE + dt.timedelta(seconds=PERIOD * n), Period=PERIOD,
                                   Statistics=['Maximum'])['Datapoints']
    return [p['Maximum'] for p in sorted(pts, key=lambda p: p['Timestamp'])]


def alarm_episodes(values, m, n, threshold=THRESHOLD):
    """Periods where the alarm enters ALARM: m of the last n datapoints above threshold."""
    starts, state = [], False
    for i in range(len(values)):
        window = values[max(0, i - n + 1):i + 1]
        firing = sum(v > threshold for v in window) >= m
        if firing and not state:
            starts.append(i)
        state = firing
    return starts


def register_alarm(cw, m, n):
    cw.put_metric_alarm(AlarmName='claims-freshness', Namespace=NS, MetricName='FreshnessMinutes', Dimensions=PIPE,
                        Statistic='Maximum', Period=PERIOD, EvaluationPeriods=n, DatapointsToAlarm=m,
                        Threshold=THRESHOLD, ComparisonOperator='GreaterThanThreshold', TreatMissingData='breaching')
    return cw.describe_alarms(AlarmNames=['claims-freshness'])['MetricAlarms'][0]


def slo(values, target=0.99, threshold=THRESHOLD):
    good = sum(v <= threshold for v in values)
    budget = len(values) * (1 - target)
    return good / len(values), budget, len(values) - good


def write_logs(logs, group='/calder/claims'):
    logs.create_log_group(logGroupName=group)
    logs.create_log_stream(logGroupName=group, logStreamName='runs')
    t0 = int(BASE.timestamp() * 1000)
    events = []
    for run in range(1, 25):
        for step in ('extract', 'validate', 'load'):
            level = 'ERROR' if (run in (7, 8) and step == 'load') or (run == 15 and step == 'validate') else 'INFO'
            events.append({'timestamp': t0 + run * 60000 + len(events),
                           'message': json.dumps({'level': level, 'run': run, 'step': step})})
    logs.put_log_events(logGroupName=group, logStreamName='runs', logEvents=events)
    return group, t0


def errors(logs, group, t0):
    """Plain-term filter in CloudWatch Logs (works in moto), then parse JSON in Python."""
    found = logs.filter_log_events(logGroupName=group, filterPattern='ERROR', startTime=t0)['events']
    return [json.loads(e['message']) for e in found]


def access_events():
    """CloudTrail-style S3 data events on the claims PII prefix, one week (generated, illustrative)."""
    out = []
    for day in range(7):
        for hour in range(8, 18):
            out.append({'day': day, 'hour': hour, 'role': 'claims-ops', 'action': 'GetObject', 'objects': 40 + hour})
            if hour % 3 == 0:
                out.append({'day': day, 'hour': hour, 'role': 'fraud-analytics', 'action': 'GetObject', 'objects': 15})
    out.append({'day': 5, 'hour': 2, 'role': 'fraud-analytics', 'action': 'GetObject', 'objects': 900})
    out.append({'day': 6, 'hour': 11, 'role': 'etl-backfill', 'action': 'GetObject', 'objects': 30})
    return out


def audit(events, known=('claims-ops', 'fraud-analytics'), office=(7, 19), factor=10):
    findings = []
    by_role = {}
    for e in events:
        by_role.setdefault(e['role'], []).append(e['objects'])
    for e in events:
        if e['role'] not in known:
            findings.append(('unexpected principal', e))
        elif not office[0] <= e['hour'] < office[1]:
            findings.append(('outside office hours', e))
        if e['role'] in known and e['objects'] > factor * statistics.median(by_role[e['role']]):
            findings.append((f'volume over {factor}x median', e))
    return findings
