"""Module 12 lab: a chunked backfill while the source keeps changing, then three ways to catch up."""
import cdc as C


def show(name, applied, d, unit):
    missing, extra, different = d
    verdict = 'matches the source' if d == (0, 0, 0) else 'DOES NOT match'
    print(f'   {name:<36} {applied:>4} {unit:<8} missing {missing:>3}  extra {extra:>3}  different {different:>3}  {verdict}')


def main():
    res = C.run()
    print(f'1. Backfill: {res["rows"]:,} rows in {res["chunks"]} chunks of 500, upper key fixed at the start')
    print(f'   {res["during"]} application changes happened during the backfill, {res["after"]} more before catch-up')
    print(f'   source now has {res["source_rows"]:,} rows')

    print('\n2. Catching up three copies of the same backfill')
    show('CDC from a position taken before', *res['cdc_from_start'], 'changes')
    show('CDC started after the backfill', *res['cdc_from_end'], 'changes')
    show('timestamp watermark (updated_at)', *res['watermark'], 'rows')

    print('\n3. Replaying the whole log again (idempotence)')
    show('CDC from the start, second replay', *res['replayed'], 'changes')
    print(f'   resume position to store with the target: {res["position"]}')

    print('\n4. Same run with 10x more changes during the backfill')
    res = C.run(changes_per_chunk=400)
    show('CDC from a position taken before', *res['cdc_from_start'], 'changes')
    show('CDC started after the backfill', *res['cdc_from_end'], 'changes')


if __name__ == '__main__':
    main()
