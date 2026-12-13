"""Test harness for the question bank. HARNESS runs unchanged in CPython (qrecord.py) and in Pyodide (assets/pyref-worker.mjs)."""

HARNESS = r'''
import contextlib as _cl, io as _io, sys as _sys, traceback as _tb

class _Out(_io.StringIO):
    """Output with a limit, so that an endless print loop cannot fill the memory of the page."""
    limit, cut = 20000, False
    def write(self, s):
        room = self.limit - self.tell()
        if room <= 0:
            self.cut = True
            return len(s)
        super().write(s[:room])
        self.cut = self.cut or len(s) > room
        return len(s)
    def text(self):
        return self.getvalue() + ('\n... output cut at %d characters' % self.limit if self.cut else '')

def _norm(v, depth=0):
    if v is None or isinstance(v, (bool, int, str)):
        return v
    if isinstance(v, float):
        return round(v, 6) if v == v and abs(v) != float('inf') else repr(v)
    if depth > 20:
        return '...'
    if isinstance(v, (list, tuple)):
        return [_norm(x, depth + 1) for x in v]
    if isinstance(v, dict):
        return {'dict': [[_norm(k, depth + 1), _norm(x, depth + 1)] for k, x in sorted(v.items(), key=lambda kv: repr(kv[0]))]}
    if isinstance(v, (set, frozenset)):
        return {'set': sorted((_norm(x, depth + 1) for x in v), key=repr)}
    return repr(v)

def _short(s, n=600):
    return s if len(s) <= n else s[:n] + '...'

def _err():
    et, ev, tb = _sys.exc_info()
    where = ''
    if isinstance(ev, SyntaxError) and ev.filename == 'solution.py':
        where = 'line %s: ' % ev.lineno
    else:
        frames = [f for f in _tb.extract_tb(tb) if f.filename == 'solution.py']
        if frames:
            where = 'line %s: ' % frames[-1].lineno
    return where + et.__name__ + ': ' + str(ev)

def run_script(code):
    out, error = _Out(), None
    with _cl.redirect_stdout(out), _cl.redirect_stderr(out):
        try:
            exec(compile(code, 'solution.py', 'exec'), {'__name__': '__main__'})
        except SystemExit as e:
            error = 'SystemExit: %s' % e.code if e.code else None
        except BaseException:
            error = _err()
    return {'stdout': out.text(), 'error': error}

def run_tests(code, names, setup, tests, expected=None):
    out = _Out()
    res = {'error': None, 'tests': [], 'stdout': ''}
    ns = {'__name__': 'solution'}
    with _cl.redirect_stdout(out), _cl.redirect_stderr(out):
        try:
            exec(compile(code, 'solution.py', 'exec'), ns)
        except BaseException:
            res['error'] = _err()
        if not res['error']:
            missing = [n for n in names if n not in ns]
            if missing:
                res['error'] = 'Please define: ' + ', '.join(missing)
        if not res['error'] and setup:
            try:
                exec(compile(setup, 'setup.py', 'exec'), ns)
            except BaseException:
                res['error'] = 'The test data could not be prepared with your code: ' + _err()
        if not res['error']:
            for i, expr in enumerate(tests):
                t = {}
                try:
                    got = eval(compile(expr, 'test.py', 'eval'), ns)
                    t['value'], t['repr'] = _norm(got), _short(repr(got))
                except BaseException as e:
                    t['raises'], t['message'] = type(e).__name__, _short(_err())
                if expected is not None:
                    exp = expected[i]
                    t['ok'] = (t.get('raises') == exp['raises']) if 'raises' in exp else ('raises' not in t and t['value'] == exp['value'])
                res['tests'].append(t)
    res['stdout'] = out.text()
    return res
'''

_ns = {}
exec(HARNESS, _ns)
run_tests, run_script = _ns['run_tests'], _ns['run_script']
