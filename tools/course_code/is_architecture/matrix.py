"""Phase C as data: who creates, reads, updates and deletes each data entity. Northmoor Bank is fictional."""

CRUD = {  # application -> {data entity: letters}
    'core UK': {'customer': 'CRU', 'account': 'CRUD', 'balance': 'CU'},
    'core PL': {'customer': 'CRU', 'account': 'CRUD', 'balance': 'CU'},
    'CRM': {'customer': 'CRU', 'contact': 'CRUD'},
    'loan system': {'loan': 'CRUD', 'customer': 'R'},
    'liquidity workbook': {'balance': 'RU', 'fx rate': 'R', 'liquidity position': 'C'},
    'regulatory reporting': {'liquidity position': 'R', 'customer': 'R'},
}


def findings(crud=CRUD):
    """What the matrix shows without reading a line of code."""
    out = []
    for e in sorted({e for m in crud.values() for e in m}):
        by = {letter: [a for a, m in crud.items() if letter in m.get(e, '')] for letter in 'CRUD'}
        if not by['C']:
            out.append(f'{e}: used but created nowhere')
        if len(by['C']) > 1:
            out.append(f"{e}: created in {len(by['C'])} applications ({', '.join(by['C'])})")
        out += [f'{e}: changed by {a}, which does not create it' for a in by['U'] if a not in by['C']]
        if not by['R'] and by['C']:
            out.append(f'{e}: created but read by nobody on the map')
    return out
