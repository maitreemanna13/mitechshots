"""Explicit rules that map a domain's facts to patterns. Each rule can be read, argued about and changed."""
from collections import Counter

ORDER = {'day': 0, 'hour': 1, 'seconds': 2}


def ingestion(d, check_need=False):
    need = d['latency']
    if check_need and ORDER[d['readers_need']] < ORDER[need]:
        need = d['readers_need']
    return {'day': 'batch', 'hour': 'cdc', 'seconds': 'streaming'}[need]


def ownership(d):
    if d['owner'] is None:
        return 'blocked: no owner'
    return 'domain-owned product' if d['skills'] == 'strong' and d['readers'] >= 4 else 'served by central team'


def choose(d, check_need=False):
    return {
        'ingestion': ingestion(d, check_need),
        'ownership': ownership(d),
        'contract': d['readers'] >= 4 or d['regulated'] or d['partners'],
        'isolation': 'separate workspace' if d['regulated'] else 'shared platform',
        'sharing': 'live share' if d['partners'] else 'internal grants',
    }


def templates(choices):
    """Combinations of ingestion, isolation and sharing: what the platform must offer as ready-made templates."""
    return Counter((c['ingestion'], c['isolation'], c['sharing']) for c in choices.values())


def wave(d, c):
    if c['ownership'].startswith('blocked'):
        return 0                                   # fix ownership before anything else
    if d['readers'] >= 6:
        return 1                                   # most used by others: biggest benefit
    return 2 if d['readers'] >= 3 or d['regulated'] else 3
