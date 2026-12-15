"""One shared data platform for several business units (tenants). Meridale Group is fictional."""
import heapq
import re
import sqlite3


def shared_store():
    """Pooled model: all tenants in one table, told apart by a tenant column."""
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE sales (tenant TEXT, shop TEXT, pence INT)')
    rows = [(t, f'{t}-{i}', 1000 * (n + 1) + i) for n, t in enumerate(['uk', 'ie', 'nl']) for i in range(3)]
    con.executemany('INSERT INTO sales VALUES (?, ?, ?)', rows)
    for t in ('uk', 'ie', 'nl'):
        con.execute(f"CREATE VIEW sales_{t} AS SELECT shop, pence FROM sales WHERE tenant = '{t}'")
    return con


class Gateway:
    """Each tenant may only name its own views. The raw table is not reachable through the gateway."""

    def __init__(self, con, tenant):
        self.con, self.tenant = con, tenant

    def query(self, sql):
        names = set(re.findall(r'\bfrom\s+(\w+)|\bjoin\s+(\w+)', sql, re.I))
        names = {n for pair in names for n in pair if n}
        refused = sorted(n for n in names if n != f'sales_{self.tenant}')
        if refused:
            raise PermissionError(f'{self.tenant} may not read {", ".join(refused)}')
        return self.con.execute(sql).fetchall()


def schedule(jobs, slots, policy, cap=None):
    """jobs: (submit_minute, tenant, minutes). Returns the finish minute of each tenant's last job.
    fifo: first come, first served. fair: the tenant with fewest running jobs goes next. cap: most slots per tenant."""
    jobs = sorted(jobs)
    waiting, running, finish, t, i = [], [], {}, 0, 0
    while i < len(jobs) or waiting or running:
        while i < len(jobs) and jobs[i][0] <= t:
            waiting.append(jobs[i]); i += 1
        while running and running[0][0] <= t:
            end, tenant = heapq.heappop(running)
            finish[tenant] = max(finish.get(tenant, 0), end)
        while len(running) < slots and waiting:
            busy = {}
            for _, ten in running:
                busy[ten] = busy.get(ten, 0) + 1
            allowed = [j for j in waiting if cap is None or busy.get(j[1], 0) < cap]
            if not allowed:
                break
            pick = allowed[0] if policy == 'fifo' else min(allowed, key=lambda j: (busy.get(j[1], 0), j[0]))
            waiting.remove(pick)
            heapq.heappush(running, (t + pick[2], pick[1]))
        nxt = [x for x in ([running[0][0]] if running else []) + ([jobs[i][0]] if i < len(jobs) else []) if x > t]
        if not nxt:
            if not running and not waiting and i >= len(jobs):
                break
            t += 1
        else:
            t = min(nxt)
    return finish


def chargeback(total, shared_share, usage):
    """Split a monthly cost: the shared part equally, the rest by usage."""
    shared = total * shared_share / len(usage)
    used = total * (1 - shared_share)
    hours = sum(usage.values())
    return {t: round(shared + used * h / hours) for t, h in usage.items()}
