"""Seven ways to keep a copy of the table up to date. Each returns the final copy and the number of rows read."""
from source import RUNS, visible


def run(strategy, lookback=0, save_first=False, fail_run=None, key_compare=False):
    target, wm, read = {}, None, 0
    for n, at in enumerate(RUNS):
        src = visible(at)
        if strategy == 'full':
            batch = src
        elif strategy == 'id':
            batch = {i: v for i, v in src.items() if wm is None or i > wm}
        elif strategy == 'gt':
            batch = {i: v for i, v in src.items() if wm is None or v[1] > wm}
        else:                                            # 'ge': greater or equal, minus an optional look-back
            batch = {i: v for i, v in src.items() if wm is None or v[1] >= wm - lookback}
        read += len(batch)
        new_wm = max(batch) if strategy == 'id' and batch else max((v[1] for v in batch.values()), default=wm) if batch else wm
        if save_first:
            wm = new_wm                                  # watermark saved before the load
        if n == fail_run:
            continue                                     # the load fails; nothing is written
        if strategy == 'full':
            target = dict(batch)
        else:
            target.update(batch)                         # upsert by key: repeats do no harm
        if key_compare:
            for gone in set(target) - set(src):          # keys only: cheap compared with a full read
                del target[gone]
        wm = new_wm
    return target, read


def wrong(target):
    truth = visible(max(RUNS))
    return sorted(set(truth.items()) ^ set(target.items()))


STRATEGIES = [
    ('full reload every run', dict(strategy='full')),
    ('id greater than last id', dict(strategy='id')),
    ('updated_at > watermark', dict(strategy='gt')),
    ('updated_at >= watermark', dict(strategy='ge')),
    ('>= watermark minus 10', dict(strategy='ge', lookback=10)),
    ('same, watermark saved first, run 2 fails', dict(strategy='ge', lookback=10, save_first=True, fail_run=1)),
    ('>= watermark minus 10, plus key compare', dict(strategy='ge', lookback=10, key_compare=True)),
]
