"""Module 11 lab: map Calder Mutual's AWS platform to Azure and Google Cloud, score portability, translate lake
paths, and size a data migration. Pure Python; no cloud account is used."""
import equivalents as E


def main():
    print('1. Equivalents (verify against current documentation before deciding)')
    for c in E.PIPELINE:
        row = E.CATALOGUE[c]
        tag = 'open' if row['open'] else 'provider'
        print(f'   {c:<16} [{tag:<8}] AWS: {row["aws"]} | Azure: {row["azure"]} | GCP: {row["gcp"]}')
        print(f'   {"":<16}            differs: {row["differs"]}')

    print('\n2. Portability of the pipeline (effort weights are assumptions)')
    share, total, top = E.portability()
    print(f'   {share:.0%} of components use open interfaces; relative migration effort {total:g}')
    print(f'   largest effort: {", ".join(top)}')
    share2, total2, _ = E.portability(made_open={'event stream'})
    print(f'   using the Kafka protocol for events instead: {share2:.0%} open, effort {total2:g}')

    print('\n3. Lake paths with open formats')
    for uri in ('s3://calder-curated/claims/claim_date=2026-12-15/', 's3://calder-raw/policies/'):
        for cloud, path in E.translate(uri).items():
            print(f'   {cloud:<6} {path}')

    print('\n4. Moving 200 TB of history (assumption: 80% sustained link efficiency; 14-day window)')
    for gbps in (1, 10, 2 * 10):
        how, days = E.choose_transfer(200, gbps, 14)
        print(f'   {gbps:>2} Gbps: {days:>5.1f} days -> {how}')
    print(f'   offline: {E.devices_needed(200, 80)} devices of 80 TB usable (assumption)')


if __name__ == '__main__':
    main()
