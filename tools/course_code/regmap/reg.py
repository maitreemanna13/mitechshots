"""Regulations for architects: residency checks, PCI DSS scope as a graph, and one control set mapped to many rules.

The rules here are simplified assumptions for teaching, not legal advice: real transfer rules, adequacy
decisions and scope decisions come from your legal, privacy and compliance teams and your assessors.
"""

# ---------------------------------------------------------------- 1. residency and transfers
DATASETS = {   # name: (home region, classes)
    'eu_customers': ('eu-west-1', {'personal'}), 'uk_customers': ('eu-west-2', {'personal'}),
    'sg_customers': ('ap-southeast-1', {'personal', 'sg_banking_secret'}),
    'trades': ('eu-west-2', {'confidential'}), 'card_txns': ('eu-west-1', {'personal', 'pan'}),
}
JURISDICTION = {'eu-west-1': 'EU', 'eu-central-1': 'EU', 'eu-west-2': 'UK', 'us-east-1': 'US', 'ap-southeast-1': 'SG'}
FLOWS = [   # dataset, destination region, purpose, safeguard in place
    ('eu_customers', 'eu-central-1', 'disaster recovery', None),
    ('eu_customers', 'us-east-1', 'CRM analytics', None),
    ('uk_customers', 'eu-west-1', 'group reporting', None),
    ('sg_customers', 'eu-west-2', 'group risk', None),
    ('card_txns', 'us-east-1', 'fraud scoring', 'SCCs + TIA'),
    ('trades', 'us-east-1', 'risk model', None),
]
# Teaching assumptions: personal data from EU or UK may move within EU/UK freely; elsewhere it needs a recorded
# safeguard. Data classed sg_banking_secret stays in SG unless the customer consents (bank policy assumption).
FREE_ZONE = {'EU', 'UK'}


def check_flow(dataset, dest, safeguard):
    home, classes = DATASETS[dataset]
    src, dst = JURISDICTION[home], JURISDICTION[dest]
    if 'sg_banking_secret' in classes and dst != 'SG':
        return 'BLOCK', 'banking secrecy class must stay in SG'
    if 'personal' in classes and src in FREE_ZONE and dst not in FREE_ZONE:
        return ('OK', f'transfer safeguard recorded: {safeguard}') if safeguard else ('REVIEW', 'personal data leaving EU/UK without a recorded safeguard')
    return 'OK', 'no restriction under these assumptions'


# ---------------------------------------------------------------- 2. PCI DSS scope
SYSTEMS = {   # system: (handles PAN in clear, connected to)
    'card_switch': (True, ['fraud_engine', 'card_txns_db', 'token_vault']),
    'card_txns_db': (True, ['bronze_lake', 'card_switch']),
    'fraud_engine': (True, ['card_switch', 'feature_store']),
    'token_vault': (True, ['card_switch']),
    'bronze_lake': (False, ['card_txns_db', 'silver_lake']),
    'silver_lake': (False, ['bronze_lake', 'gold_lake', 'feature_store']),
    'gold_lake': (False, ['silver_lake', 'bi_dashboards']),
    'feature_store': (False, ['silver_lake', 'fraud_engine']),
    'bi_dashboards': (False, ['gold_lake']),
}


def pci_scope(systems, segmented=()):
    """Systems that handle PAN form the cardholder data environment (CDE). Systems connected to the CDE are in scope
    as connected systems unless the link is segmented. Simplified: one hop of connection, as a first estimate."""
    cde = {s for s, (pan, _) in systems.items() if pan}
    connected = {n for s in cde for n in systems[s][1] if n not in cde and (s, n) not in segmented and (n, s) not in segmented}
    return cde, connected


def tokenised(systems):
    """After tokenisation the fraud engine scores on tokens, so it no longer handles PAN. The transaction database
    still stores PAN (encrypted) for chargebacks, so it stays in the CDE; its feed to the lake sends tokens only."""
    out = {s: (pan, list(c)) for s, (pan, c) in systems.items()}
    out['fraud_engine'] = (False, out['fraud_engine'][1])
    return out


# ---------------------------------------------------------------- 3. one control set, many regulations
CONTROLS = {   # control: (requirements it supports, evidence available)
    'CDE inventory with owners and thresholds': (['BCBS239 P3 accuracy', 'BCBS239 P6 adaptability'], True),
    'column lineage for CDEs': (['BCBS239 P2 architecture', 'BCBS239 P3 accuracy', 'GDPR Art 30 records'], True),
    'classification and masking': (['GDPR Art 25 by design', 'GDPR Art 32 security', 'PCI DSS Req 3 protect stored data'], True),
    'tokenisation of PAN': (['PCI DSS Req 3 protect stored data', 'GDPR Art 32 security'], True),
    'ABAC row filters and access reviews': (['PCI DSS Req 7 restrict access', 'GDPR Art 32 security', 'BCBS239 P2 architecture'], False),
    'retention schedule and sweeps': (['GDPR Art 5(1)(e) storage limitation', 'PCI DSS Req 3 protect stored data'], False),
    'erasure runbook': (['GDPR Art 17 erasure'], False),
    'audit logging': (['PCI DSS Req 10 log and monitor', 'GDPR Art 32 security'], True),
    'reconciliation of risk reports': (['BCBS239 P3 accuracy', 'BCBS239 P4 completeness'], True),
    'report timeliness monitoring': (['BCBS239 P5 timeliness'], False),
}


def coverage():
    reqs = {}
    for ctl, (rs, ev) in CONTROLS.items():
        for r in rs:
            reqs.setdefault(r, []).append((ctl, ev))
    return reqs
