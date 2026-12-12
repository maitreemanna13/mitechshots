"""Run the local PyFlink scripts of the IoT project and record their output for the page.

    FLINK_PYTHON=/path/to/venv/bin/python FLINK_JARS=/path/to/jars python record.py

The page build fails if a script or a module it imports changed after its output was recorded.
"""
import hashlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = {'run_local.py': ['iot_rules.py'], 'check_plan.py': ['iot_job.py', 'iot_rules.py']}
SCRIPTS = list(SHARED)
PREFIXES = ('window', 'anomaly', 'offline', 'online', 'late', 'plan ok')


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
