"""One model of data flows. Every view is a query on it, so views cannot disagree with each other. Northmoor Bank is fictional."""
import sqlite3

FLOWS = [  # (source, target, data, personal data, from country, to country, minutes, owner, transfer approved)
    ('core UK', 'account model', 'accounts', 0, 'UK', 'UK', 40, 'UK accounts', None),
    ('core PL', 'account model', 'accounts', 0, 'PL', 'UK', 10, 'PL accounts', None),
    ('treasury', 'positions', 'positions', 0, 'UK', 'UK', 15, 'Treasury', None),
    ('account model', 'liquidity report', 'balances', 0, 'UK', 'UK', 45, 'Finance data', None),
    ('positions', 'liquidity report', 'positions', 0, 'UK', 'UK', 20, None, None),
    ('core PL', 'customer model', 'customer details', 1, 'PL', 'UK', 30, 'PL accounts', 'yes'),
    ('CRM', 'customer model', 'customer details', 1, 'UK', 'UK', 30, 'Marketing', None),
    ('customer model', 'campaign tool', 'e-mail addresses', 1, 'UK', 'US', 5, 'Marketing', None),
]
CONCERNS = [  # (stakeholder, power, interest, concern, viewpoint that answers it)
    ('finance director', 'high', 'high', 'Can I trust the liquidity figure?', 'sources of a figure'),
    ('data protection officer', 'high', 'high', 'Which personal data leaves the country?', 'personal data across borders'),
    ('operations lead', 'low', 'high', 'Whom do I call at night?', 'owners'),
    ('operations lead', 'low', 'high', 'What is the longest chain before 07:00?', 'longest chain'),
    ('Polish country head', 'high', 'low', 'What changes for my branches?', None),
]


def build(flows=FLOWS):
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE flow (source, target, data, personal, country_from, country_to, minutes, owner, approved)')
    con.executemany('INSERT INTO flow VALUES (?,?,?,?,?,?,?,?,?)', flows)
    return con


def sources_of(con, figure):
    """For the finance director: where does it come from? No technology, no minutes."""
    return [r[0] for r in con.execute("""WITH RECURSIVE up(name) AS (SELECT ? UNION SELECT source FROM flow JOIN up ON target = up.name)
        SELECT name FROM up WHERE name NOT IN (SELECT target FROM flow) ORDER BY name""", (figure,))]


def across_borders(con):
    """For the data protection officer: personal data only, with the missing approvals."""
    return con.execute("""SELECT source, target, data, country_from || ' to ' || country_to, coalesce(approved, 'MISSING')
        FROM flow WHERE personal = 1 AND country_from <> country_to ORDER BY source""").fetchall()


def owners(con):
    """For operations: each flow and whom to call."""
    return con.execute("SELECT source || ' > ' || target, coalesce(owner, 'NOBODY') FROM flow ORDER BY owner IS NOT NULL, 1").fetchall()


def longest_chain(con, figure):
    """For operations: (minutes, chain). Assumes that the flows contain no cycle."""
    best = (0, figure)
    for source, minutes in con.execute('SELECT source, minutes FROM flow WHERE target = ?', (figure,)).fetchall():
        total, chain = longest_chain(con, source)
        best = max(best, (total + minutes, f'{chain} > {figure}'))
    return best


VIEWPOINTS = {'sources of a figure', 'personal data across borders', 'owners', 'longest chain', 'server inventory'}


def coverage():
    """(concerns no view answers, viewpoints nobody asked for)"""
    asked = {v for *_, v in CONCERNS}
    return [(s, c) for s, _, _, c, v in CONCERNS if v not in VIEWPOINTS], sorted(VIEWPOINTS - asked)


def engagement(power, interest):
    return {('high', 'high'): 'work closely with', ('high', 'low'): 'keep satisfied',
            ('low', 'high'): 'keep informed'}.get((power, interest), 'monitor')
