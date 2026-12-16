"""Lake Formation tag-based access control with boto3 against moto, evaluated in Python.

moto 5.2.7 stores LF-tags, tag assignments and grants, and returns them through the API. It does not enforce access,
does not validate tag values, and does not implement data cell filters (row filters). So this lab writes the policy
through the real API, reads it back through the API, and evaluates access in Python. Row filters are modelled.
Rules modelled from AWS documentation (checked 2026-12-16): a column inherits its table's tags and a table its
database's, unless overridden for the same key; a tag policy matches when every key in its expression has the
resource's value among its listed values.
"""
ACCOUNT = '123456789012'
TAGS = {'domain': ['claims', 'policy'], 'sensitivity': ['public', 'internal', 'pii']}
COLUMNS = {
    'claims': ['claim_id', 'policy_id', 'customer_name', 'ni_number', 'region', 'amount', 'status'],
    'policies': ['policy_id', 'product', 'premium', 'postcode'],
}
TABLE_TAGS = {'claims': {'domain': 'claims', 'sensitivity': 'internal'},
              'policies': {'domain': 'policy', 'sensitivity': 'internal'}}
COLUMN_TAGS = {('claims', 'customer_name'): 'pii', ('claims', 'ni_number'): 'pii', ('claims', 'region'): 'public',
               ('claims', 'status'): 'public', ('policies', 'postcode'): 'pii', ('policies', 'product'): 'public'}
GRANTS = {
    'analyst': {'domain': ['claims', 'policy'], 'sensitivity': ['public', 'internal']},
    'claims-ops': {'domain': ['claims'], 'sensitivity': ['public', 'internal', 'pii']},
    'marketing': {'domain': ['policy'], 'sensitivity': ['public']},
}
ROW_FILTERS = {('claims-ops', 'claims'): ('region', 'UK-North')}  # modelled: moto lacks data cell filters
PII_HINTS = ('name', 'ni_number', 'phone', 'email', 'postcode', 'dob', 'address')
DB = 'silver'


def arn(role):
    return f'arn:aws:iam::{ACCOUNT}:role/{role}'


def setup(lf, glue):
    glue.create_database(DatabaseInput={'Name': DB})
    for table, cols in COLUMNS.items():
        glue.create_table(DatabaseName=DB, TableInput={'Name': table, 'StorageDescriptor': {
            'Columns': [{'Name': c, 'Type': 'string'} for c in cols]}})
    for key, values in TAGS.items():
        lf.create_lf_tag(TagKey=key, TagValues=values)
    for table, tags in TABLE_TAGS.items():  # tag tables first (moto also needs this before column tags)
        lf.add_lf_tags_to_resource(Resource={'Table': {'DatabaseName': DB, 'Name': table}},
                                   LFTags=[{'TagKey': k, 'TagValues': [v]} for k, v in tags.items()])
    for (table, col), value in COLUMN_TAGS.items():
        tag_column(lf, table, col, value)
    for role, expr in GRANTS.items():
        lf.grant_permissions(Principal={'DataLakePrincipalIdentifier': arn(role)},
                             Resource={'LFTagPolicy': {'ResourceType': 'TABLE', 'Expression': [
                                 {'TagKey': k, 'TagValues': v} for k, v in expr.items()]}},
                             Permissions=['SELECT', 'DESCRIBE'])


def tag_column(lf, table, col, sensitivity):
    lf.add_lf_tags_to_resource(Resource={'TableWithColumns': {'DatabaseName': DB, 'Name': table,
                                                              'ColumnNames': [col]}},
                               LFTags=[{'TagKey': 'sensitivity', 'TagValues': [sensitivity]}])


def add_column(glue, table, col):
    t = glue.get_table(DatabaseName=DB, Name=table)['Table']
    cols = t['StorageDescriptor']['Columns'] + [{'Name': col, 'Type': 'string'}]
    glue.update_table(DatabaseName=DB, TableInput={'Name': table, 'StorageDescriptor': {'Columns': cols}})


def columns(glue, table):
    return [c['Name'] for c in glue.get_table(DatabaseName=DB, Name=table)['Table']['StorageDescriptor']['Columns']]


def effective_tags(lf, glue, table):
    """Column -> {key: value}, read through the API: table tags, overridden per key by column tags."""
    t = lf.get_resource_lf_tags(Resource={'Table': {'DatabaseName': DB, 'Name': table}})
    base = {x['TagKey']: x['TagValues'][0] for x in t.get('LFTagsOnTable', [])}
    cols = columns(glue, table)
    c = lf.get_resource_lf_tags(Resource={'TableWithColumns': {'DatabaseName': DB, 'Name': table,
                                                               'ColumnNames': cols}})
    own = {x['Name']: {y['TagKey']: y['TagValues'][0] for y in x['LFTags']} for x in c.get('LFTagsOnColumns', [])}
    return {col: {**base, **own.get(col, {})} for col in cols}


def policies(lf, role):
    """Tag expressions granted to a role, read back through list_permissions."""
    out = []
    for p in lf.list_permissions()['PrincipalResourcePermissions']:  # Principal filter alone needs a Resource
        pol = p['Resource'].get('LFTagPolicy')
        if pol and p['Principal']['DataLakePrincipalIdentifier'] == arn(role) and 'SELECT' in p['Permissions']:
            out.append({e['TagKey']: e['TagValues'] for e in pol['Expression']})
    return out


def matches(expr, tags):
    return all(tags.get(k) in values for k, values in expr.items())


def visible_columns(lf, glue, role, table):
    exprs = policies(lf, role)
    return [col for col, tags in effective_tags(lf, glue, table).items() if any(matches(e, tags) for e in exprs)]


def query(lf, glue, role, table, rows):
    """What a role would get from SELECT *: visible columns only, and rows passing its row filter."""
    cols = visible_columns(lf, glue, role, table)
    filt = ROW_FILTERS.get((role, table))
    kept = [r for r in rows if filt is None or r.get(filt[0]) == filt[1]]
    return cols, [{c: r[c] for c in cols} for r in kept]


def pii_suspects(lf, glue, table):
    """Columns whose names look personal but whose effective sensitivity is not pii."""
    return [col for col, tags in effective_tags(lf, glue, table).items()
            if tags.get('sensitivity') != 'pii' and any(h in col for h in PII_HINTS)]


def claims_rows():
    regions = ['UK-North', 'UK-South', 'UK-North', 'Wales', 'UK-North', 'Scotland', 'UK-South', 'UK-North']
    return [{'claim_id': f'C{i:04d}', 'policy_id': f'P{i * 37 % 900:04d}', 'customer_name': f'Customer {i}',
             'ni_number': f'QQ{i * 7919 % 1000000:06d}A', 'region': regions[i - 1], 'amount': 150 * i + 40,
             'status': ['open', 'paid'][i % 2], 'phone': f'07700 9{i:05d}'} for i in range(1, 9)]
