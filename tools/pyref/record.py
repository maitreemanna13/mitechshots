"""Runs every example in content/ and stores the real output in outputs.json. Not part of the site build.

    PYREF_PYTHON=<python 3.14 with requirements-record.txt>  PYREF_SPARK=<python with pyspark>  python tools/pyref/record.py [section ...]

Only examples whose code changed are run again. Any example that exits with an error stops the recording with a list.
"""
import concurrent.futures, json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

PY = os.environ['PYREF_PYTHON']
SPARK = os.environ.get('PYREF_SPARK')
AWS_PRE = '''import os
os.environ.update(AWS_ACCESS_KEY_ID="testing", AWS_SECRET_ACCESS_KEY="testing", AWS_DEFAULT_REGION="ap-south-1", AWS_EC2_METADATA_DISABLED="true")
from moto import mock_aws as _m
_m = _m(); _m.start()
'''
SPARK_PRE = '''import warnings; warnings.filterwarnings("ignore")
from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip
_b = (SparkSession.builder.master("local[2]").config("spark.ui.enabled", "false").config("spark.ui.showConsoleProgress", "false")
      .config("spark.sql.shuffle.partitions", "2").config("spark.sql.session.timeZone", "UTC")
      .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
      .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog"))
configure_spark_with_delta_pip(_b).getOrCreate().sparkContext.setLogLevel("OFF")
'''
NOISE = (':: loading settings', 'SUCCESS: The process with PID', 'Setting default log level')

def run(kind, code):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        f = os.path.join(d, 'example.py')
        pre = {'aws': AWS_PRE, 'spark': SPARK_PRE}.get(kind, '')
        open(f, 'w', encoding='utf-8').write(pre + code + '\n')
        exe = SPARK if kind == 'spark' else PY
        env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1', PYTHONHASHSEED='0', PYTHONWARNINGS='default', NO_COLOR='1',
                   PYTHON_COLORS='0', PYSPARK_PYTHON=exe)
        if kind == 'spark':                       # use the pyspark package of this environment, not another installation
            env.pop('SPARK_HOME', None); env.pop('PYTHONPATH', None); env['PYSPARK_DRIVER_PYTHON'] = exe
        try:
            r = subprocess.run([exe, f], cwd=d, capture_output=True, env=env, timeout=240)
        except subprocess.TimeoutExpired:
            return None, 'timeout'
        out = '\n'.join(l.rstrip() for l in r.stdout.decode('utf-8', 'replace').splitlines() if not l.startswith(NOISE))
        err = r.stderr.decode('utf-8', 'replace').replace(d, '')
        warn = [l for l in err.splitlines() if 'Warning' in l and kind != 'spark' and 'moto' not in l]
        if r.returncode or warn:
            return None, (err[-900:] if r.returncode else 'WARNING: ' + ' / '.join(warn))
        return out.strip('\n'), None

def main(only):
    old, new, jobs = lib.load_outputs(), {}, []
    for s in lib.sections():
        for t in s['topics']:
            for tag, arg, code in t['parts']:
                if tag not in ('code', 'morecode'):
                    continue
                kind = arg.split(' ')[0]
                if kind == 'text':
                    continue
                key = lib.code_key(kind, code)
                if kind == 'local':
                    compile(code, f'{s["file"]}:{t["id"]}', 'exec')
                elif key in old:
                    new[key] = old[key]
                elif not only or any(o in s['file'] for o in only):
                    jobs.append((key, kind, code, f'{s["file"]}:{t["id"]}'))
    bad = []
    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        for (key, kind, code, where), (out, err) in zip(jobs, ex.map(lambda j: run(j[1], j[2]), jobs)):
            if err is not None:
                bad.append(f'--- {where}\n{err}')
            else:
                new[key] = {'out': out}
                if os.environ.get('SHOW'):
                    print(f'--- {where}\n{out}')
    json.dump(new, open(os.path.join(lib.HERE, 'outputs.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0, sort_keys=True)
    print(len(jobs) - len(bad), 'recorded,', len(new), 'stored,', len(bad), 'failed')
    print('\n'.join(bad))
    sys.exit(bool(bad))

if __name__ == '__main__':
    main(sys.argv[1:])
