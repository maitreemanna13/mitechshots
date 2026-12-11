"""Run the local Spark examples and record their output for the page.

Spark takes about a minute per script, so the page generator does not run them. Instead this script runs
each one, checks it exits cleanly, and writes <script>.out.txt whose first line is the SHA-256 of the
script and of the modules it imports. The generator refuses to build if any of those files has changed
since the output was recorded.

    python record.py                 # all scripts
    python record.py cdc_delta.py    # one script
"""
import hashlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = ['processing.py', 'cdc_delta.py', 'multisink.py']
SHARED = ['common.py', 'events.py', 'processing.py']


def fingerprint(script):
    h = hashlib.sha256()
    for name in sorted(set([script] + SHARED)):
        with open(os.path.join(HERE, name), 'rb') as f:
            h.update(name.encode() + b'\0' + f.read().replace(b'\r\n', b'\n'))
    return h.hexdigest()


def clean(stdout):
    """Drop the lines Windows prints when Spark stops its worker processes; they are not program output."""
    return ''.join(line for line in stdout.splitlines(True) if not line.startswith('SUCCESS: The process with PID'))


def record(script):
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    r = subprocess.run([sys.executable, script], cwd=HERE, capture_output=True, text=True, encoding='utf-8', env=env)
    if r.returncode != 0:
        sys.exit(f'{script} failed:\n{r.stderr[-3000:]}')
    output = clean(r.stdout)
    with open(os.path.join(HERE, script[:-3] + '.out.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'# sha256 {fingerprint(script)}\n{output}')
    print(f'recorded {script}: {len(output.splitlines())} lines')


if __name__ == '__main__':
    for s in sys.argv[1:] or SCRIPTS:
        record(s)
