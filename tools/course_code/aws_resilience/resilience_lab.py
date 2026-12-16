"""Module 11 lab: availability arithmetic, DR strategy choice, and recovery from a bad job with S3 versioning and
Object Lock on moto. Availabilities and costs are illustrative assumptions."""
from aws_local import clients, mock_aws
import resilience as R


def part1():
    print('1. Availability (assumed component figures; independent failures assumed)')
    node, store, db_single = 0.995, 0.9999, 0.995
    rows = [
        ('one node, one database', R.series(store, node, db_single)),
        ('two nodes in two AZs, one database', R.series(store, R.parallel(node, 2), db_single)),
        ('two nodes, Multi-AZ database', R.series(store, R.parallel(node, 2), R.parallel(db_single, 2))),
    ]
    for label, a in rows:
        print(f'   {label:<36} {a:.4%}  ~{R.downtime_minutes(a):>6,.0f} min down a year')


def part2():
    print('\n2. Cheapest DR strategy that meets each RTO and RPO (illustrative monthly USD)')
    for name, rto, rpo in R.WORKLOADS:
        s = R.choose(rto, rpo)
        need = f'RTO {rto:>5} min, RPO {rpo:>4} min'
        print(f'   {name:<17} {need}  -> {s[0]} (+{s[3]:,}/month)' if s else f'   {name:<17} {need}  -> none')


def part3():
    print('\n3. A faulty clean-up job, then recovery (S3 versioning + Object Lock, COMPLIANCE 30 days)')
    with mock_aws():
        s3, = clients('s3')
        R.setup(s3)
        R.bad_job(s3)
        hurt = R.damaged(s3)
        print(f'   damaged: {len(hurt)} of {len(R.DAYS)} files: '
              + ', '.join(f'{k.split("=")[1][:10]} {why}' for k, why in hurt))
        denied = R.try_purge(s3, R.DAYS[2])
        print(f'   attempt to delete every version of {R.DAYS[2].split("=")[1][:10]}: {denied} deletes denied')
        restored = R.recover(s3)
        print(f'   restored {len(restored)} files from earlier versions; still damaged: {len(R.damaged(s3))}')
        body = s3.get_object(Bucket=R.BUCKET, Key=R.DAYS[2])['Body'].read().decode()
        print(f'   {R.DAYS[2].split("=")[1][:10]} now reads {body}')


if __name__ == '__main__':
    part1()
    part2()
    part3()
