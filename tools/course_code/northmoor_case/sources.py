"""Eight days of data from two countries. Northmoor Bank is fictional. Balances are in minor units."""

PL_EVENTS = [  # (number, day, account, balance after the change, closing requested)
    (1, 1, 'P1', 410_000, False), (2, 1, 'P2', 60_000, True), (3, 2, 'P1', 395_000, False), (4, 3, 'P3', 25_000, False),
    (5, 3, 'P1', 405_000, False), (6, 4, 'P3', 24_000, False), (7, 5, 'P2', 0, True), (8, 6, 'P1', 390_000, False),
    (9, 7, 'P3', 30_000, True), (10, 8, 'P1', 402_000, False)]
PL_START = {'P1': (400_000, False), 'P2': (60_000, False), 'P3': (20_000, False)}
LATE = {4: 4}             # event 4 belongs to day 3 and was delivered on day 4
TWICE = {7}               # event 7 was delivered two times
RATE = {day: 190 + day for day in range(0, 9)}      # pence for one zloty times 1000, per grosz


def delivered(day):
    """What really arrives from Poland on a day, with the accidents of real life."""
    out = [e for e in PL_EVENTS if LATE.get(e[0], e[1]) == day]
    return out + [e for e in out if e[0] in TWICE]


def control(day):
    """Sent by the source each evening: the number of its last event, and the sum of all balances."""
    state = dict(PL_START)
    for _, d, acc, bal, closing in PL_EVENTS:
        if d <= day:
            state[acc] = (bal, closing)
    return max(n for n, d, *_ in PL_EVENTS if d <= day), sum(b for b, _ in state.values())


def uk_accounts(day):
    return {'U1': (125_000 + 500 * day, False), 'U2': (40_000, day >= 6)}


def old_workbook(day):
    """Made by hand from the source screens. Accounts with a closing request are taken out."""
    pl = dict(PL_START)
    for _, d, acc, bal, closing in PL_EVENTS:
        if d <= day:
            pl[acc] = (bal, closing)
    return (sum(b for b, closing in uk_accounts(day).values() if not closing)
            + sum(b * RATE[day] // 1000 for b, closing in pl.values() if not closing))
