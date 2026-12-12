"""Auto Loader schema evolution modes on the same three files.

    python autoloader_lab.py
"""
from autoloader import Stream, run

FILES = [
    ('orders/2026-03-01.json', [{'id': 1, 'amount': 10.5, 'country': 'GB'},
                                {'id': 2, 'amount': 20, 'country': 'FR'}]),
    ('orders/2026-03-02.json', [{'id': 3, 'amount': 'n/a', 'country': 'GB'}]),          # wrong type
    ('orders/2026-03-03.json', [{'id': 4, 'amount': 7.25, 'country': 'DE', 'channel': 'app'}]),   # new column
]


def show(label, stream, left):
    print(f'-- {label}')
    print(f'   final schema: {stream.schema}')
    print(f'   stops: {stream.stops}; files left unprocessed: {left}')
    for r in stream.rows:
        print(f'   {r}')


def main():
    print('== Three files: a valid one, one with amount "n/a", one with a new column "channel" ==\n')
    s = Stream()
    show('no schema given -> addNewColumns; JSON columns inferred as strings', s, run(FILES, s))
    s = Stream(infer_types=True)
    show('no schema given, cloudFiles.inferColumnTypes=true', s, run(FILES, s))
    s = Stream(mode='rescue', infer_types=True)
    show('rescue (with inferColumnTypes)', s, run(FILES, s))
    s = Stream(mode='failOnNewColumns', infer_types=True)
    show('failOnNewColumns (with inferColumnTypes)', s, run(FILES, s))
    s = Stream(schema={'id': 'int', 'amount': 'double', 'country': 'string'})
    show('schema given -> none, no rescued data column', s, run(FILES, s))

    print('\n== Restart after the stop: committed files are not read again ==')
    s = Stream(infer_types=True)
    run(FILES, s)
    before = len(s.rows)
    run(FILES, s)
    print(f'rows after the first run {before}; after running the same files again {len(s.rows)}')


if __name__ == '__main__':
    main()
