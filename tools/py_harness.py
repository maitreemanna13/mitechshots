"""Test harness for the Python exercises. HARNESS is plain Python source that runs in two places:
at build time in CPython (to compute expected results and reject trap answers) and in the browser in Pyodide.
Keep it compatible with Python 3.10+ and free of third-party imports."""

HARNESS = r'''
import contextlib as _contextlib, copy as _copy, io as _io, sys as _sys, traceback as _traceback

def _norm(v):
    if v is None or isinstance(v, (bool, int, str)):
        return v
    if isinstance(v, float):
        return round(v, 6)
    if isinstance(v, (list, tuple)):
        return [_norm(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _norm(x) for k, x in v.items()}
    return repr(v)

def _short(s, n=300):
    return s if len(s) <= n else s[:n] + '...'

def _err():
    et, ev, tb = _sys.exc_info()
    where = ''
    if isinstance(ev, SyntaxError) and ev.filename == 'solution.py':
        where = f'line {ev.lineno}: '
    else:
        frames = [f for f in _traceback.extract_tb(tb) if f.filename == 'solution.py']
        if frames:
            where = f'line {frames[-1].lineno}: '
    return where + f'{et.__name__}: {ev}'

def run_tests(code, fn_name, tests, expected=None):
    out = _io.StringIO()
    res = {'error': None, 'tests': [], 'stdout': ''}
    ns = {'__name__': 'solution'}
    try:
        with _contextlib.redirect_stdout(out):
            exec(compile(code, 'solution.py', 'exec'), ns)
    except Exception:
        res['error'] = _err()
        res['stdout'] = _short(out.getvalue(), 4000)
        return res
    fn = ns.get(fn_name)
    if not callable(fn):
        res['error'] = f'Define a function named {fn_name}().'
        return res
    for i, args in enumerate(tests):
        t = {}
        try:
            with _contextlib.redirect_stdout(out):
                got = fn(*_copy.deepcopy(args))
            t['value'] = _norm(got)
            t['repr'] = _short(repr(got))
        except Exception:
            t['raises'] = _sys.exc_info()[0].__name__
            t['message'] = _short(_err())
        if expected is not None:
            exp = expected[i]
            if 'raises' in exp:
                t['ok'] = t.get('raises') == exp['raises']
            else:
                t['ok'] = 'raises' not in t and t['value'] == exp['value']
        res['tests'].append(t)
    res['stdout'] = _short(out.getvalue(), 4000)
    return res
'''

_ns = {}
exec(HARNESS, _ns)
run_tests = _ns['run_tests']
