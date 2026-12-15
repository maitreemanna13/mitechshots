"""Generate orchestration files and dbt files from metadata. Output is plain text, deterministic and
reviewable in version control. Imports follow the Airflow 3 documentation; the files are
parsed and inspected here, not run against Airflow or dbt."""
FUNCS = {'trim': 'trim({0})', 'upper': 'upper(trim({0}))'}


def dag_file(group, schedule, datasets):
    ds = sorted((d for d in datasets if d['group'] == group), key=lambda d: d['name'])
    names = {d['name'] for d in ds}
    out = [
        f'# GENERATED from metadata: group {group}. Do not edit by hand.',
        'import datetime',
        'from airflow.sdk import DAG',
        'from airflow.providers.standard.operators.bash import BashOperator',
        'from airflow.providers.standard.operators.python import PythonOperator',
        'from framework import load, check, publish',
        '',
        f'with DAG(dag_id={group!r}, schedule={schedule!r}, catchup=False,',
        "         start_date=datetime.datetime(2026, 1, 1), tags=['generated']) as dag:",
    ]
    for d in ds:
        n = d['name']
        for step in ('load', 'check', 'publish'):
            out.append(f"    {step}_{n} = PythonOperator(task_id='{step}_{n}', python_callable={step}, op_args=[{n!r}])")
    out.append(f"    dbt_{group} = BashOperator(task_id='dbt_{group}', bash_command='dbt build --select tag:{group}')")
    for d in ds:
        n = d['name']
        out.append(f'    load_{n} >> check_{n} >> publish_{n} >> dbt_{group}')
        for up in d['depends_on']:
            if up in names:
                out.append(f'    publish_{up} >> load_{n}')
    return '\n'.join(out) + '\n'


def sources_yml(datasets):
    lines = ['# GENERATED from metadata', 'version: 2', 'sources:', '  - name: calder', '    schema: raw', '    tables:']
    lines += [f'      - name: {d["name"]}' for d in sorted(datasets, key=lambda d: d['name'])]
    return '\n'.join(lines) + '\n'


def staging_model(d):
    cols = ',\n    '.join(f'{FUNCS[f].format(src)} AS {tgt}' for tgt, f, src in d['columns'])
    return (f"-- GENERATED from metadata\n{{{{ config(tags=['{d['group']}']) }}}}\nSELECT\n    {cols}\n"
            f"FROM {{{{ source('calder', '{d['name']}') }}}}\n")


def schema_yml(datasets):
    lines = ['# GENERATED from metadata', 'version: 2', 'models:']
    for d in sorted(datasets, key=lambda d: d['name']):
        lines += [f'  - name: stg_{d["name"]}', '    columns:']
        for col, tests in d['tests'].items():
            lines += [f'      - name: {col}', '        data_tests:']
            for t in tests:
                if t in ('unique', 'not_null'):
                    lines.append(f'          - {t}')
                elif t[0] == 'accepted_values':
                    lines += ['          - accepted_values:', '              arguments:',
                              f'                values: {t[1]!r}'.replace("'", '"')]
                else:
                    lines += ['          - relationships:', '              arguments:',
                              f"                to: ref('stg_{t[1]}')", f'                field: {col}']
    return '\n'.join(lines) + '\n'


def generate(datasets, groups):
    files = {f'dags/{g}.py': dag_file(g, s, datasets) for g, s in groups.items()}
    files['models/sources.yml'] = sources_yml(datasets)
    files['models/staging/schema.yml'] = schema_yml(datasets)
    for d in datasets:
        files[f'models/staging/stg_{d["name"]}.sql'] = staging_model(d)
    return files
