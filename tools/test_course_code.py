"""Runs every course lab and checks its output against the recorded expected output.

The course chapters display the recorded output files (tools/course_code/<lab>/expected/<script>.out),
so a chapter can only show output that this runner actually produced.

    python tools/test_course_code.py            run everything, compare with the recorded output
    python tools/test_course_code.py --update   run everything and re-record the output

PySpark labs need PySpark and Java; they are skipped (and reported as skipped) where those are missing,
for example in the daily GitHub build, which never runs this file.
"""
import importlib.util
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(HERE, 'course_code')

# lab folder -> [(command, output name, needs pyspark)]
LABS = {
    'spark_skew': [(['profile_keys.py'], 'profile_keys', True), (['fix_skew.py'], 'fix_skew', True)],
    'togaf_gap': [(['gap_analysis.py'], 'gap_analysis', False), (['-m', 'unittest', 'test_gap.py'], None, False)],
    'de_agent': [(['run_demo.py'], 'run_demo', False), (['-m', 'unittest', 'test_agent.py'], None, False)],
}


def main(update: bool) -> int:
    has_spark = importlib.util.find_spec('pyspark') is not None
    failures, skipped = 0, 0
    for lab, runs in LABS.items():
        folder = os.path.join(CODE, lab)
        os.makedirs(os.path.join(folder, 'expected'), exist_ok=True)
        for args, name, spark in runs:
            label = f'{lab}/{" ".join(args)}'
            if spark and not has_spark:
                print(f'SKIP  {label} (PySpark is not installed)')
                skipped += 1
                continue
            env = dict(os.environ, PYSPARK_PYTHON=sys.executable, PYTHONIOENCODING='utf-8')
            p = subprocess.run([sys.executable] + args, cwd=folder, capture_output=True, text=True,
                               encoding='utf-8', env=env, timeout=900)
            if p.returncode != 0:
                print(f'FAIL  {label} exited {p.returncode}\n{p.stderr[-2000:]}')
                failures += 1
                continue
            if name is None:                       # a test suite: passing is enough
                print(f'PASS  {label}')
                continue
            out = p.stdout.replace('\r\n', '\n')
            # PySpark's shutdown on Windows prints taskkill confirmations to stdout; they are not lab output
            out = ''.join(l for l in out.splitlines(True) if not l.startswith('SUCCESS: The process with PID'))
            path = os.path.join(folder, 'expected', name + '.out')
            if update or not os.path.exists(path):
                open(path, 'w', encoding='utf-8', newline='\n').write(out)
                print(f'REC   {label} -> expected/{name}.out')
            elif open(path, encoding='utf-8').read() == out:
                print(f'PASS  {label} (output matches expected/{name}.out)')
            else:
                open(path[:-4] + '.actual', 'w', encoding='utf-8', newline='\n').write(out)
                print(f'FAIL  {label}: output differs from expected/{name}.out (see expected/{name}.actual)')
                failures += 1
    print(f'\n{failures} failed, {skipped} skipped')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main('--update' in sys.argv))
