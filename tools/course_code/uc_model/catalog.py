"""A small model of Unity Catalog's access rules, for learning without a Databricks workspace.

Modelled from the Databricks documentation:
- securables form a hierarchy: catalog > schema > table;
- privileges granted on a catalog or schema are inherited by the objects inside it;
- reading a table needs USE CATALOG on its catalog, USE SCHEMA on its schema and SELECT on the table (granted
  directly or inherited); USE CATALOG and USE SCHEMA do not by themselves give access to data;
- row filters and column masks are functions applied at query time, often using group membership;
- dropping a managed table makes it recoverable with UNDROP for 7 days by default, after which its files are purged;
  dropping an external table removes only the metadata.
Ownership, BROWSE, views, volumes, functions and the many other privileges are left out.
"""

RECOVERY_DAYS = 7


class Denied(Exception):
    pass


class Metastore:
    def __init__(self):
        self.tables = {}          # 'cat.sch.tbl' -> dict(kind, location, rows, row_filter, masks)
        self.grants = set()       # (principal, privilege, securable) with securable 'cat', 'cat.sch' or full name
        self.members = {}         # user -> set of groups
        self.storage = {}         # location -> rows (the cloud storage files)
        self.dropped = {}         # name -> (table, day dropped)
        self.audit = []

    # setup -------------------------------------------------------------------------------------------------
    def add_user(self, user, *groups):
        self.members[user] = set(groups)

    def create_table(self, full_name, rows, kind='managed', location=None):
        location = location or f'managed://{full_name}'
        self.storage[location] = list(rows)
        self.tables[full_name] = {'kind': kind, 'location': location, 'row_filter': None, 'masks': {}}

    def grant(self, privilege, securable, principal):
        self.grants.add((principal, privilege, securable))

    def revoke(self, privilege, securable, principal):
        self.grants.discard((principal, privilege, securable))

    def set_row_filter(self, table, fn):
        self.tables[table]['row_filter'] = fn

    def set_mask(self, table, column, fn):
        self.tables[table]['masks'][column] = fn

    # checks ------------------------------------------------------------------------------------------------
    def principals(self, user):
        return {user} | self.members.get(user, set())

    def has(self, user, privilege, securable):
        """True if the privilege is granted on the securable or on any parent, to the user or a group."""
        parts = securable.split('.')
        scopes = ['.'.join(parts[:i]) for i in range(1, len(parts) + 1)]
        return any((p, privilege, s) in self.grants for p in self.principals(user) for s in scopes)

    def is_member(self, user, group):
        return group in self.members.get(user, set())

    def select(self, user, table):
        cat, sch, _ = table.split('.')
        missing = [f'{priv} on {obj}' for priv, obj in
                   (('USE CATALOG', cat), ('USE SCHEMA', f'{cat}.{sch}'), ('SELECT', table))
                   if not self.has(user, priv, obj)]
        self.audit.append((user, 'SELECT', table, 'denied' if missing else 'allowed'))
        if missing:
            raise Denied('missing ' + ', '.join(missing))
        t = self.tables[table]
        rows = self.storage[t['location']]
        if t['row_filter']:
            rows = [r for r in rows if t['row_filter'](self, user, r)]
        out = []
        for r in rows:
            r = dict(r)
            for col, fn in t['masks'].items():
                r[col] = fn(self, user, r[col])
            out.append(r)
        return out

    # lifecycle ---------------------------------------------------------------------------------------------
    def drop(self, table, day):
        t = self.tables.pop(table)
        if t['kind'] == 'managed':
            self.dropped[table] = (t, day)
        return t

    def undrop(self, table, day):
        t, dropped_on = self.dropped.get(table, (None, None))
        if t is None or day - dropped_on > RECOVERY_DAYS:
            raise Denied(f'{table} cannot be recovered')
        self.tables[table] = t
        del self.dropped[table]

    def purge(self, day):
        """The asynchronous purge: deletes files of managed tables dropped more than RECOVERY_DAYS ago."""
        gone = [n for n, (_, d) in self.dropped.items() if day - d > RECOVERY_DAYS]
        for n in gone:
            t, _ = self.dropped.pop(n)
            del self.storage[t['location']]
        return gone
