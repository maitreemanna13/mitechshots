"""Run the local PyFlink-with-Kinesis examples and record their output for the page.

Each run starts a Flink mini cluster and takes about a minute, so the page generator does not run them.
This script runs each one with the Python of a PyFlink 1.20.6 environment, checks it exits cleanly, keeps
only the program's own output lines, and writes <script>.out.txt whose first line is the SHA-256 of the
script and of the modules it imports. The page build fails if any of those files changed since recording.

    FLINK_PYTHON=/path/to/venv/bin/python python record.py          # all scripts
    FLINK_PYTHON=/path/to/venv/bin/python python record.py usecases_local.py

Flink starts its Python workers with the `python` found on PATH, so the environment's directory is put
first on PATH for the run. check_plans.py also needs FLINK_JARS and check_datastream_plan.py FLINK_LEGACY_JAR (see those scripts).
"""
import hashlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = ['sql_local.py', 'check_plans.py', 'check_datastream_plan.py']
SHARED = {'sql_local.py': ['sql_pipelines.py', os.path.join('..', 'spark_kafka', 'events.py')],
          'check_plans.py': ['sql_pipelines.py'],
          'check_datastream_plan.py': ['datastream_job.py', os.path.join('..', 'flink_kafka', 'pipeline.py')]}
PREFIXES = ('plan ok', 'FAILED', 'window')


def fingerprint(script):
    h = hashlib.sha256()
    for name in sorted(set([script] + SHARED.get(script, []))):
        with open(os.path.join(HERE, name), 'rb') as f:
            h.update(name.replace(os.sep, '/').encode() + b'\0' + f.read().replace(b'\r\n', b'\n'))
    return h.hexdigest()


def record(script):
    py = os.environ.get('FLINK_PYTHON')
    if not py:
        sys.exit('set FLINK_PYTHON to the python of an environment with apache-flink==1.20.6')
    env = dict(os.environ, PYTHONIOENCODING='utf-8',
               PATH=os.path.dirname(py) + os.pathsep + os.environ.get('PATH', ''))
    r = subprocess.run([py, '-W', 'ignore', script], cwd=HERE, capture_output=True, text=True, encoding='utf-8', env=env)
    if r.returncode != 0:
        sys.exit(f'{script} failed:\n{(r.stdout + r.stderr)[-3000:]}')
    lines = [l for l in r.stdout.splitlines() if l.startswith(PREFIXES)]
    with open(os.path.join(HERE, script[:-3] + '.out.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'# sha256 {fingerprint(script)}\n' + '\n'.join(lines) + '\n')
    print(f'recorded {script}: {len(lines)} lines')


if __name__ == '__main__':
    for s in sys.argv[1:] or SCRIPTS:
        record(s)
