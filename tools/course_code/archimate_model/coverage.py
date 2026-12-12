"""Zachman as a grid of questions, and DAMA-DMBOK as a list of areas. Both show what nobody has answered."""

QUESTIONS = ['what', 'how', 'where', 'who', 'when', 'why']
PERSPECTIVES = ['executive', 'business', 'architect', 'engineer']      # the upper rows of the grid; Zachman has six
ARTIFACTS = [  # (artifact, question, perspective)
    ('list of data entities', 'what', 'executive'), ('business definitions', 'what', 'business'), ('logical model', 'what', 'architect'), ('table definitions', 'what', 'engineer'),
    ('value stream', 'how', 'business'), ('application flow', 'how', 'architect'), ('pipeline code', 'how', 'engineer'),
    ('countries in scope', 'where', 'executive'), ('platform regions', 'where', 'engineer'),
    ('data owners', 'who', 'business'), ('access roles', 'who', 'engineer'),
    ('report deadlines', 'when', 'business'), ('job schedule', 'when', 'engineer'), ('goals', 'why', 'executive'),
]
DMBOK = {  # knowledge area (DAMA-DMBOK2) -> what the programme has for it
    'Data Governance': 'owners and decision rights', 'Data Architecture': 'this module', 'Data Modelling and Design': 'logical model',
    'Data Storage and Operations': 'platform runbook', 'Data Security': 'access roles', 'Data Integration and Interoperability': 'mappings',
    'Document and Content Management': None, 'Reference and Master Data': 'customer index', 'Data Warehousing and BI': 'liquidity report',
    'Metadata Management': 'catalogue', 'Data Quality Management': None,
}


def grid():
    return {(q, p): [a for a, aq, ap in ARTIFACTS if (aq, ap) == (q, p)] for p in PERSPECTIVES for q in QUESTIONS}


def holes(needed):
    """Cells that matter for the next decision and are empty. Filling every cell is not the aim."""
    g = grid()
    return [c for c in needed if not g[c]]
