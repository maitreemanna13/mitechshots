"""A claim payout saga: each step has a compensating step that undoes it if a later step fails."""

STEPS = [
    ('approve claim', 'reopen claim for review'),
    ('reserve funds', 'release funds'),
    ('create payment', 'cancel payment'),
    ('notify customer', None),            # cannot be undone, so it runs last
]


def run(fail_at=None, compensation_failures=0):
    done, log, attempts = [], [], {'compensation tries': 0}
    for i, (step, comp) in enumerate(STEPS):
        if i == fail_at:
            log.append(f'{step}: FAILED')
            for prev_step, prev_comp in reversed(done):
                while True:                               # compensations retry until they succeed (idempotent)
                    attempts['compensation tries'] += 1
                    if compensation_failures:
                        compensation_failures -= 1
                        log.append(f'  {prev_comp}: failed, retrying')
                        continue
                    log.append(f'  {prev_comp}: done')
                    break
            return 'compensated', log, attempts['compensation tries']
        done.append((step, comp))
        log.append(f'{step}: done')
    return 'completed', log, attempts['compensation tries']
