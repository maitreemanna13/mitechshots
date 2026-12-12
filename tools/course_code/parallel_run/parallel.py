"""Phase G: run the old and the new liquidity report side by side, and explain every difference by amount.
Northmoor Bank is fictional. Money is in pence; rates are GBP pence for one minor unit, times 1000."""

RATES = {day: 190 + day for day in range(0, 11)}          # PLN rate, different each day
READY = {day: 375 for day in range(1, 11)} | {5: 440}     # minutes after midnight; day 5 was late (07:20)
TARGET = 420                                              # 07:00


def accounts(day):
    """(country, local number, currency, balance in minor units, closing requested)"""
    return [
        ('UK', '10001', 'GBP', 125_050 + 100 * day, False),
        ('UK', '10002', 'GBP', 40_000, day >= 7),          # the customer asks to close on day 7
        ('PL', '10001', 'PLN', 431_000 + 1_000 * day, False),
        ('PL', '20002', 'PLN', 60_000, True),
    ]


def to_pence(currency, minor, day):
    return minor if currency == 'GBP' else minor * RATES[day] // 1000


def old_report(day):
    """The workbook: somebody removes every account whose closing was requested."""
    return sum(to_pence(c, b, day) for _, _, c, b, closing in accounts(day) if not closing)


def new_report(day):
    """The pipeline: an account counts until its balance is zero. Day 3 used yesterday's rate by mistake."""
    rate_day = 2 if day == 3 else day
    return sum(to_pence(c, b, rate_day) for _, _, c, b, _ in accounts(day) if b)


def agreed_difference(day):
    """The approved rule change, calculated from the accounts and not from either report."""
    return sum(to_pence(c, b, day) for _, _, c, b, closing in accounts(day) if closing and b)


def compare(day):
    diff = new_report(day) - old_report(day)
    return diff, agreed_difference(day), diff - agreed_difference(day)


def gate(days, needed=5):
    """(first day on which the cutover may happen or None, log). A bad day starts the count again."""
    run, log, passed = 0, [], None
    for day in days:
        unexplained, late = compare(day)[2], READY[day] > TARGET
        run = 0 if unexplained or late else run + 1
        log.append((day, unexplained, late, run))
        if run >= needed and passed is None:
            passed = day
    return passed, log
