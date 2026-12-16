"""A tiny quantity type that carries units, so capacity formulas cannot silently mix GB/day with MB/s.
Decimal (SI) prefixes: 1 KB = 1,000 bytes. Base units: B (bytes), s (seconds), ev (events), core."""

SCALE = {
    'B': ('B', 1), 'KB': ('B', 1e3), 'MB': ('B', 1e6), 'GB': ('B', 1e9), 'TB': ('B', 1e12), 'PB': ('B', 1e15),
    's': ('s', 1), 'min': ('s', 60), 'h': ('s', 3600), 'day': ('s', 86_400), 'year': ('s', 365 * 86_400),
    'ev': ('ev', 1), 'core': ('core', 1),
}


def parse(unit):
    """'GB/day' -> ({'B': 1, 's': -1}, 1e9 / 86400)."""
    dims, factor = {}, 1.0
    num, _, den = unit.partition('/')
    for part, sign in ((num, 1), (den, -1)):
        for u in filter(None, part.split('*')):
            base, f = SCALE[u]
            dims[base] = dims.get(base, 0) + sign
            factor *= f ** sign
    return {k: v for k, v in dims.items() if v}, factor


class Qty:
    def __init__(self, value, unit='', _dims=None):
        if _dims is not None:
            self.v, self.dims = value, _dims
        else:
            dims, f = parse(unit) if unit else ({}, 1.0)
            self.v, self.dims = value * f, dims

    def _combine(self, other, sign):
        dims = dict(self.dims)
        for k, n in other.dims.items():
            dims[k] = dims.get(k, 0) + sign * n
        return {k: n for k, n in dims.items() if n}

    def __mul__(self, o):
        if not isinstance(o, Qty):
            return Qty(self.v * o, _dims=self.dims)
        return Qty(self.v * o.v, _dims=self._combine(o, 1))

    __rmul__ = __mul__

    def __truediv__(self, o):
        if not isinstance(o, Qty):
            return Qty(self.v / o, _dims=self.dims)
        return Qty(self.v / o.v, _dims=self._combine(o, -1))

    def __add__(self, o):
        if self.dims != o.dims:
            raise TypeError(f'cannot add {self.dims} to {o.dims}')
        return Qty(self.v + o.v, _dims=self.dims)

    def to(self, unit):
        dims, f = parse(unit)
        if dims != self.dims:
            raise TypeError(f'cannot express {self.dims} as {unit}')
        return self.v / f
