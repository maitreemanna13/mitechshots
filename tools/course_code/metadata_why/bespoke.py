"""Six hand-written pipelines, as they grow in many teams: copied, then changed a little each time."""
from sources import rows


def load_policies(con):
    head, data = rows('policies')
    con.execute('CREATE TABLE IF NOT EXISTS policies (policy_id, holder, premium, loaded_by)')
    con.executemany('INSERT INTO policies VALUES (?, ?, ?, ?)', [[v.strip() for v in r] + ['policies job'] for r in data])
    con.execute("INSERT INTO audit VALUES ('policies', ?)", (len(data),))


def load_claims(con):
    head, data = rows('claims')
    con.execute('CREATE TABLE IF NOT EXISTS claims (claim_id, policy_id, amount, loaded_by)')
    con.executemany('INSERT INTO claims VALUES (?, ?, ?, ?)', [[v.strip() for v in r] + ['claims job'] for r in data])
    con.execute("INSERT INTO audit VALUES ('claims', ?)", (len(data),))


def load_brokers(con):
    head, data = rows('brokers')
    con.execute('CREATE TABLE IF NOT EXISTS brokers (broker_id, name, loaded_by)')
    con.executemany('INSERT INTO brokers VALUES (?, ?, ?)', [r + ['brokers job'] for r in data])   # forgot to trim
    con.execute("INSERT INTO audit VALUES ('brokers', ?)", (len(data),))


def load_payments(con):
    head, data = rows('payments')
    con.execute('CREATE TABLE IF NOT EXISTS payments (payment_id, policy_id, amount, loaded_by)')
    con.executemany('INSERT INTO payments VALUES (?, ?, ?, ?)', [[v.strip() for v in r] + ['payments job'] for r in data])
    # audit added later in other jobs, never here


def load_agents(con):
    head, data = rows('agents')
    con.execute('CREATE TABLE IF NOT EXISTS agents (agent_id, name, loaded_by)')
    con.executemany('INSERT INTO agents VALUES (?, ?, ?)', [[v.strip() for v in r] + ['agents job'] for r in data])
    con.execute("INSERT INTO audit VALUES ('agents', ?)", (len(data),))


def load_regions(con):
    head, data = rows('regions')
    con.execute('CREATE TABLE IF NOT EXISTS regions (region_id, name, loaded_by)')
    con.executemany('INSERT INTO regions VALUES (?, ?, ?)', [r + ['regions job'] for r in data])    # forgot to trim
    con.execute("INSERT INTO audit VALUES ('regions', ?)", (len(data),))


JOBS = [load_policies, load_claims, load_brokers, load_payments, load_agents, load_regions]
