"""Run the local project script and record its output. The page build fails if the code changed afterwards.

    python record.py
"""
import hashlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = {'rebuild_and_serve.py': [os.path.join('..', 'spark_kafka', n) for n in ('cdc_delta.py', 'common.py')]}


def fingerprint(script):
    h = hashlib.sha256()
    for name in sorted([script] + SHARED[script]):
        with open(os.path.join(HERE, name), 'rb') as f:
            h.update(name.replace(os.sep, '/').encode() + b'\0' + f.read().replace(b'\r\n', b'\n'))
    return h.hexdigest()


def record(script):
    r = subprocess.run([sys.executable, script], cwd=HERE, capture_output=True, text=True, encoding='utf-8',
                       env=dict(os.environ, PYTHONIOENCODING='utf-8'))
    if r.returncode != 0:
        sys.exit(f'{script} failed:\n{(r.stdout + r.stderr)[-4000:]}')
    lines = [l for l in r.stdout.splitlines() if not l.startswith('SUCCESS: The process with PID')]
    with open(os.path.join(HERE, script[:-3] + '.out.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'# sha256 {fingerprint(script)}\n' + '\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    for s in SHARED:
        record(s)
