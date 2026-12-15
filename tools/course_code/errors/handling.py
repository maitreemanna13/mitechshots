"""Classify errors, retry only what can succeed later, route notifications by class and owner,
and group repeated alerts. Calder Mutual is fictional."""


class DataError(Exception):
    """The data broke a rule: retrying will not help; the owner must act."""


class ConfigError(Exception):
    """Metadata or configuration is wrong: retrying will not help; the platform team must act."""


CLASS_OF = {'TimeoutError': 'transient', 'ConnectionError': 'transient', 'DataError': 'data', 'ConfigError': 'config'}
POLICY = {'transient': {'retries': 3, 'base_seconds': 30}, 'data': {'retries': 0}, 'config': {'retries': 0},
          'bug': {'retries': 0}}
ROUTE = {'transient': 'platform on-call', 'data': 'dataset owner', 'config': 'platform team', 'bug': 'framework team'}


def classify(exc):
    return CLASS_OF.get(type(exc).__name__, 'bug')      # unknown errors are treated as bugs, never retried


def run_with_retries(task):
    """task(attempt) raises or returns. Returns (outcome, class, attempts, waits in seconds)."""
    attempt, waits = 0, []
    while True:
        attempt += 1
        try:
            task(attempt)
            return 'ok', None, attempt, waits
        except Exception as exc:                        # noqa: BLE001 - classified below
            cls = classify(exc)
            policy = POLICY[cls]
            if attempt > policy['retries']:
                return 'failed', cls, attempt, waits
            waits.append(policy['base_seconds'] * 2 ** (attempt - 1))   # 30, 60, 120: exponential back-off


def group(alerts, window_minutes=30):
    """alerts: (minute, route, cause, dataset). One message per (route, cause) per window."""
    out = []
    for minute, route, cause, ds in sorted(alerts):
        for g in out:
            if g['route'] == route and g['cause'] == cause and minute - g['first'] < window_minutes:
                g['datasets'].append(ds)
                break
        else:
            out.append({'first': minute, 'route': route, 'cause': cause, 'datasets': [ds]})
    return out
