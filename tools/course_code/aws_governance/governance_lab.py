"""Module 11 lab: Lake Formation LF-tags, column access, row filters and a new-column leak, on moto."""
from aws_local import clients, mock_aws
import governance as G


def show_access(lf, glue, tables=('claims', 'policies')):
    for role in G.GRANTS:
        for table in tables:
            cols = G.visible_columns(lf, glue, role, table)
            print(f'   {role:<11} {table:<9} {", ".join(cols) if cols else "(no access)"}')


def main():
    with mock_aws():
        lf, glue = clients('lakeformation', 'glue')
        G.setup(lf, glue)

        print('1. Policy written with the Lake Formation API')
        print(f'   tags: {G.TAGS}')
        for role in G.GRANTS:
            print(f'   {role:<11} SELECT where {G.policies(lf, role)[0]}')
        tags = G.effective_tags(lf, glue, 'claims')
        print('   effective sensitivity on claims: ' +
              ', '.join(f'{c}={t["sensitivity"]}' for c, t in tags.items()))

        print('\n2. Columns each role can read')
        show_access(lf, glue)

        print('\n3. Rows: claims-ops has a row filter region = UK-North (modelled)')
        rows = G.claims_rows()
        for role in ('analyst', 'claims-ops'):
            cols, got = G.query(lf, glue, role, 'claims', rows)
            print(f'   {role:<11} {len(got)} of {len(rows)} rows, {len(cols)} columns; '
                  f'first row {got[0] if got else None}')

        print('\n4. A new column arrives untagged')
        G.add_column(glue, 'claims', 'phone')
        print(f'   analyst now reads: {", ".join(G.visible_columns(lf, glue, "analyst", "claims"))}')
        suspects = G.pii_suspects(lf, glue, 'claims')
        print(f'   PII check flags: {suspects}')
        for col in suspects:
            G.tag_column(lf, 'claims', col, 'pii')
        print(f'   after tagging, analyst reads: {", ".join(G.visible_columns(lf, glue, "analyst", "claims"))}')
        print(f'   PII check flags: {G.pii_suspects(lf, glue, "claims")}')

        print('\n5. Grants to maintain (assumption: 15 roles, 40 tables, 4 tag combinations per role)')
        named = 15 * 40
        print(f'   named-resource grants, one per role and table: up to {named}, and every new table needs more')
        print(f'   tag policies: about {15 * 4}, and a new table needs only its tags')


if __name__ == '__main__':
    main()
