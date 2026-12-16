"""Schema and type conversion from Oracle and Teradata to Spark/Delta, with value checks.

Mapping a type is the easy part; the risks are in values: unbounded NUMBER, Oracle DATE carrying a time, time zones,
CHAR padding, empty strings that Oracle treats as NULL, and binary floating point. Rules are a teaching subset.
"""
import re
from datetime import datetime, timezone
from decimal import Context, Decimal, ROUND_HALF_UP, localcontext

MAX_P = 38  # Spark DECIMAL precision limit


def map_type(src, dialect='oracle'):
    """Returns (spark_type, warnings)."""
    t = src.strip().upper()
    m = re.fullmatch(r'(NUMBER|NUMERIC|DECIMAL)\s*(?:\(\s*(\*|\d+)\s*(?:,\s*(-?\d+))?\s*\))?', t)
    if m:
        p, s = m.group(2), m.group(3)
        if p in (None, '*'):
            return 'DECIMAL(38,10)', ['unbounded NUMBER: choose precision and scale from profiled values']
        p, s = int(p), int(s or 0)
        if s < 0:
            return f'DECIMAL({min(p - s, MAX_P)},0)', ['negative scale: values are rounded to tens or more']
        if p > MAX_P:
            return f'DECIMAL({MAX_P},{s})', [f'precision {p} above {MAX_P}']
        if s == 0 and p <= 9:
            return 'INT', []
        if s == 0 and p <= 18:
            return 'BIGINT', []
        return f'DECIMAL({p},{s})', []
    if t in ('FLOAT', 'BINARY_DOUBLE', 'DOUBLE PRECISION') or t.startswith('FLOAT('):
        return 'DOUBLE', ['binary floating point: never use for money']
    if t == 'BINARY_FLOAT':
        return 'FLOAT', []
    if t in ('BYTEINT',):
        return 'TINYINT', []
    if t in ('SMALLINT', 'INTEGER', 'INT', 'BIGINT'):
        return {'INTEGER': 'INT'}.get(t, t), []
    if re.fullmatch(r'(VARCHAR2?|NVARCHAR2?)\s*\(.*\)', t) or t in ('CLOB', 'NCLOB', 'LONG'):
        w = ['Oracle treats empty string as NULL'] if dialect == 'oracle' else []
        return 'STRING', w
    if re.fullmatch(r'N?CHAR\s*\(.*\)', t) or t == 'CHAR':
        return 'STRING', ['CHAR is blank-padded: comparisons and lengths change unless trimmed or padded']
    if t == 'DATE':
        return (('TIMESTAMP_NTZ', ['Oracle DATE has a time part and no time zone']) if dialect == 'oracle'
                else ('DATE', []))
    if t.startswith('TIMESTAMP') and 'TIME ZONE' in t:
        return 'TIMESTAMP', ['stored as UTC instant: the original offset is lost unless kept in its own column']
    if t.startswith('TIMESTAMP'):
        return 'TIMESTAMP_NTZ', []
    if t in ('BLOB', 'RAW', 'LONG RAW') or t.startswith('RAW(') or t.startswith('VARBYTE'):
        return 'BINARY', []
    if t.startswith('PERIOD('):
        inner = t[7:-1]
        return f'STRUCT<begin: {inner}, end: {inner}>', ['PERIOD split into begin and end; end is exclusive']
    if t.startswith('INTERVAL'):
        return 'BIGINT', ['INTERVAL stored as a count of its smallest unit: name the unit in the column']
    return None, [f'no rule for {src}: decide by hand']


def convert_ddl(ddl, dialect='oracle'):
    """CREATE TABLE name (col TYPE, ...) -> (spark DDL, [(column, warning)]). Simple column lists only."""
    m = re.match(r'\s*CREATE\s+TABLE\s+(\S+)\s*\((.*)\)\s*;?\s*$', ddl, re.I | re.S)
    name, body = m.group(1), m.group(2)
    cols, depth, cur = [], 0, ''
    for ch in body:
        depth += ch == '('
        depth -= ch == ')'
        if ch == ',' and depth == 0:
            cols.append(cur)
            cur = ''
        else:
            cur += ch
    cols.append(cur)
    out, warnings = [], []
    for c in cols:
        col, src = c.strip().split(None, 1)
        src = re.sub(r'\s+NOT\s+NULL$', '', src.strip(), flags=re.I)
        tgt, w = map_type(src, dialect)
        out.append(f'  {col.lower()} {tgt or "?"}')
        warnings += [(col.lower(), x) for x in w]
    return f'CREATE TABLE {name.lower()} (\n' + ',\n'.join(out) + '\n) USING DELTA', warnings


def fit_decimal(value, p, s):
    """Converts to DECIMAL(p,s). Returns (converted or None if it overflows, lost digits?)."""
    with localcontext(Context(prec=100)):   # the default 28 digits would round or fail before we can check
        d = Decimal(value)
        q = d.quantize(Decimal(1).scaleb(-s), rounding=ROUND_HALF_UP)
    if len(q.as_tuple().digits) - max(-q.as_tuple().exponent, 0) > p - s and q != 0:
        return None, True
    return q, q != d


def oracle_date_as_date(value):
    """What mapping Oracle DATE to DATE would keep."""
    return value.date()


def to_utc(local_iso):
    """TIMESTAMP WITH TIME ZONE value -> UTC instant (what Delta TIMESTAMP keeps)."""
    return datetime.fromisoformat(local_iso).astimezone(timezone.utc)


def char_compare(a, b, width):
    """Oracle CHAR comparison pads both sides; a STRING comparison does not."""
    return a.ljust(width) == b.ljust(width), a == b


def oracle_empty(value):
    """Oracle stores '' as NULL."""
    return None if value == '' else value


def profile_decimal(values, headroom=2):
    """Suggests DECIMAL(p,s) for an unbounded NUMBER from profiled values: the widest integer part plus headroom,
    and the largest scale seen. Returns (p, s), or None if p would exceed 38."""
    ints = scale = 0
    for v in values:
        t = Context(prec=100).normalize(Decimal(v)).as_tuple()   # strip trailing zeros without rounding
        sc = max(-t.exponent, 0)
        ints, scale = max(ints, len(t.digits) + t.exponent if t.exponent > 0 else len(t.digits) - sc), max(scale, sc)
    p = ints + headroom + scale
    return (p, scale) if p <= MAX_P else None
