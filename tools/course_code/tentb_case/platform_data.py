"""Calder Mutual's 10 TB-a-day regulated platform: requirements and three design versions, as data.

Numbers come from the module's earlier labs or are labelled assumptions. Costs are placeholder units a month.
Calder Mutual is fictional.
"""

# id: (requirement, measure, comparison, target)
REQUIREMENTS = {
    'R1': ('Ingest 10 TB a day at a peak factor of 3', 'peak MB/s handled', '>=', 347.2),
    'R2': ('Fraud scores within 1 minute of the event', 'fraud latency s', '<=', 60),
    'R3': ('Gold claims tables fresh within 15 minutes', 'gold freshness min', '<=', 15),
    'R4': ('Claims API meets 99.9% a year', 'claims API outage min/year', '<=', 525.6),
    'R5': ('Gold reporting back within 2 hours of a region loss', 'gold RTO min', '<=', 120),
    'R6': ('Fraud scoring keeps running if a region fails', 'fraud RTO min', '<=', 10),
    'R7': ('Personal data stays in the home jurisdiction', 'regions outside jurisdiction', '==', 0),
    'R8': ('Erase a customer within 30 days, backups included', 'erasure days incl. backups', '<=', 30),
    'R9': ('Claims kept 7 years', 'claims retention years', '>=', 7),
    'R10': ('Every store holding personal data is access-audited', 'audited stores %', '==', 100),
    'R11': ('Run cost within 1,000 units a month', 'monthly cost units', '<=', 1000),
}

DRAFT = {
    'event log, 53 partitions, tiered storage': {'peak MB/s handled': 530, 'cost': 140},
    'fraud stream in region A': {'fraud latency s': 20, 'fraud RTO min': 90, 'cost': 110},
    'serverless SQL, reprocess touched partitions': {'gold freshness min': 15, 'cost': 160},
    'lakehouse storage with lifecycle': {'claims retention years': 7, 'cost': 190},
    'claims API, 90-minute manual fixes': {'claims API outage min/year': 725, 'cost': 90},
    'DR: backup and restore to region B (abroad)': {'gold RTO min': 840, 'regions outside jurisdiction': 1, 'cost': 25},
    'catalog and access logs on lakehouse only': {'audited stores %': 80, 'cost': 30},
    'support: on-call for severity 1-2': {'cost': 120},
}

REVISED = {
    'event log, 53 partitions, tiered storage': {'peak MB/s handled': 530, 'cost': 140},
    'fraud stream active-active, regions A and C': {'fraud latency s': 20, 'fraud RTO min': 5, 'cost': 220},
    'serverless SQL, reprocess touched partitions': {'gold freshness min': 15, 'cost': 160},
    'lakehouse storage with lifecycle': {'claims retention years': 7, 'cost': 190},
    'claims API, automated rollback': {'claims API outage min/year': 305, 'cost': 95},
    'DR: pilot light in region C (home jurisdiction)': {'gold RTO min': 90, 'regions outside jurisdiction': 0, 'cost': 60},
    'erasure: per-customer keys, deleting a key makes backups unreadable': {'erasure days incl. backups': 7, 'cost': 15},
    'catalog and access logs on every store': {'audited stores %': 100, 'cost': 40},
    'support: on-call for severity 1-2': {'cost': 120},
}

# the saving: merge only new rows into gold instead of reprocessing touched partitions
FINAL = {k: v for k, v in REVISED.items() if not k.startswith('serverless SQL')}
FINAL['serverless SQL, merge new rows into gold'] = {'gold freshness min': 15, 'cost': 120}

OPS = {'>=': lambda a, b: a >= b, '<=': lambda a, b: a <= b, '==': lambda a, b: a == b}
