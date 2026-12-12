"""Federated governance: a few rules agreed by all domains, checked by the platform for every product. The rest is up to the domain."""


def has_owner(con, p, products):
    return None if p['owner'] else 'no owner'


def is_fresh(con, p, products):
    age = con.execute(f"SELECT max(hours_old) FROM {p['table']}").fetchone()[0]
    return None if age <= p['fresh_hours'] else f"{age} hours old, promised {p['fresh_hours']}"


def personal_is_declared(con, p, products):
    columns = {r[1] for r in con.execute(f"PRAGMA table_info({p['table']})")}
    hidden = [c for c in sorted(columns & {'email', 'phone', 'customer_id'}) if c not in p['personal']]
    return f"personal columns not declared: {', '.join(hidden)}" if hidden else None


def people_have_the_shared_id(con, p, products):
    columns = {r[1] for r in con.execute(f"PRAGMA table_info({p['table']})")}
    return None if not p['personal'] or 'customer_id' in columns else 'about people, but without customer_id'


def uses_only_products(con, p, products):
    loose = [u for u in p['uses'] if u not in products]
    return f"reads {', '.join(loose)}, which is not a product" if loose else None


RULES = [has_owner, is_fresh, personal_is_declared, people_have_the_shared_id, uses_only_products]


def review(con, products):
    return {name: [m for rule in RULES if (m := rule(con, p, products))] for name, p in products.items()}


def readers(products, name):
    """Who must be asked before a product changes?"""
    return sorted(n for n, p in products.items() if name in p['uses'])
