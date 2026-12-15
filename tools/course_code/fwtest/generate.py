"""SQL and documentation generated from metadata, the parts golden-file tests protect."""
META = {
    'name': 'claims', 'owner': 'claims-data@calder.example', 'schedule': 'nightly 02:00', 'source': 'table claims_db.claim',
    'load': 'incremental on updated_at, look-back 2 hours', 'depends_on': ['policies'],
    'columns': [('claim_id', 'text', 'claim key', False), ('policy_id', 'text', 'policy key', False),
                ('amount', 'decimal', 'claimed amount in pounds', False), ('claimant_email', 'text', 'contact', True)],
    'rules': ['claim_id unique, block', 'amount between 0 and 250000, block', 'policy_id exists in policies, block'],
}


def select_sql(meta, keyword='SELECT'):
    cols = ',\n    '.join(c[0] for c in meta['columns'])
    return f'{keyword}\n    {cols}\nFROM raw.{meta["name"]}\n'


def onboarding_doc(meta):
    lines = [f'# Dataset: {meta["name"]}', '', '_Generated from metadata. Edit the metadata, not this file._', '',
             f'- Owner: {meta["owner"]}', f'- Schedule: {meta["schedule"]}', f'- Source: {meta["source"]}',
             f'- Load: {meta["load"]}', f'- Depends on: {", ".join(meta["depends_on"]) or "none"}', '',
             '| Column | Type | Meaning | Personal data |', '|---|---|---|---|']
    lines += [f'| {c} | {t} | {d} | {"yes" if p else "no"} |' for c, t, d, p in meta['columns']]
    lines += ['', '## Quality rules', ''] + [f'- {r}' for r in meta['rules']]
    lines += ['', '## Rerun', '', f'Restart for one business date: `framework run {meta["name"]} --date YYYY-MM-DD`.']
    return '\n'.join(lines) + '\n'
