"""A small virtual layer: one question, answered by reading the sources at query time in different ways."""


def no_pushdown(crm, billing, country):
    customers = crm.query('SELECT customer_id, country FROM customer')
    invoices = billing.query('SELECT customer_id, pence FROM invoice')
    wanted = {c for c, k in customers if k == country}
    return sum(p for c, p in invoices if c in wanted)


def filter_pushdown(crm, billing, country):
    wanted = {c for (c,) in crm.query('SELECT customer_id FROM customer WHERE country = ?', (country,))}
    return sum(p for c, p in billing.query('SELECT customer_id, pence FROM invoice') if c in wanted)


def semijoin_pushdown(crm, billing, country):
    """Send the filter to the first source, then the matching keys to the second."""
    ids = [c for (c,) in crm.query('SELECT customer_id FROM customer WHERE country = ?', (country,))]
    marks = ','.join('?' * len(ids))
    return billing.query(f'SELECT sum(pence) FROM invoice WHERE customer_id IN ({marks})', ids)[0][0]


def copy_nightly(crm, billing):
    """A copy made at night: no load at query time, but only as fresh as the last copy."""
    return {'customer': crm.query('SELECT customer_id, country FROM customer'),
            'invoice': billing.query('SELECT customer_id, pence FROM invoice')}


def from_copy(copy, country):
    wanted = {c for c, k in copy['customer'] if k == country}
    return sum(p for c, p in copy['invoice'] if c in wanted)


PERSONAL = ('email', 'phone', 'birth')


def catalogue(sources):
    """Active metadata: read the sources' own descriptions and mark likely personal data."""
    out = []
    for s in sources:
        for table, cols in s.columns().items():
            for c in cols:
                out.append((f'{s.name}.{table}.{c}', any(p in c for p in PERSONAL)))
    return out


VIEWS = {'irish_revenue': ['crm.customer.country', 'crm.customer.customer_id', 'billing.invoice.customer_id', 'billing.invoice.pence'],
         'mailing_list': ['crm.customer.email', 'crm.customer.country'],
         'invoice_count': ['billing.invoice.invoice_id']}


def broken_by(views, existing):
    return {v: [c for c in cols if c not in existing] for v, cols in views.items() if any(c not in existing for c in cols)}
