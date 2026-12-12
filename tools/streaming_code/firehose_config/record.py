"""Run check_configs.py with a current botocore and record its output for the page.

The generator refuses to build if check_configs.py or any JSON file has changed since the output was recorded.
Needs botocore 1.44 or later (older service models lack the Iceberg destination):

    python -m pip install --target <folder> botocore
    PYTHONPATH=<folder> python record.py
"""
import glob
import hashlib
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def fingerprint(script):
    h = hashlib.sha256()
    for path in [os.path.join(HERE, script)] + sorted(glob.glob(os.path.join(HERE, '*.json'))):
        with open(path, 'rb') as f:
            h.update(os.path.basename(path).encode() + b'\0' + f.read().replace(b'\r\n', b'\n'))
    return h.hexdigest()


if __name__ == '__main__':
    script = 'check_configs.py'
    r = subprocess.run([sys.executable, script], cwd=HERE, capture_output=True, text=True)
    if r.returncode != 0 or 'INVALID' in r.stdout:
        sys.exit(r.stdout + r.stderr[-3000:])
    with open(os.path.join(HERE, script[:-3] + '.out.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'# sha256 {fingerprint(script)}\n' + r.stdout)
    print(r.stdout)
