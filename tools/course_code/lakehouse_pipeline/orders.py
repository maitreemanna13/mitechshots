"""The landing files used by the labs: three days of order events with the problems real feeds have."""


def order(order_id, customer, country, amount, day, updated_at, **extra):
    return dict(order_id=order_id, customer=customer, country=country, amount=amount,
                order_date=f'2026-03-0{day}', updated_at=updated_at, **extra)


FILES = {
    'orders-0301.json': [order(1, 'c1', 'GB', 10.0, 1, 101), order(2, 'c2', 'FR', 20.0, 1, 102),
                         order(3, 'c1', 'GB', 30.0, 1, 103)],
    'orders-0302.json': [order(3, 'c1', 'GB', 35.0, 1, 201),          # a correction to an earlier day
                         order(4, 'c3', 'DE', 40.0, 2, 202),
                         order(5, 'c2', 'FR', 'n/a', 2, 203)],         # amount is not a number
    'orders-0303.json': [order(6, 'c4', 'GB', 60.0, 3, 301, channel='app'),    # a new field
                         order(4, 'c3', 'DE', 40.0, 2, 202),                    # delivered twice
                         '{"order_id": 7, "customer": "c5", "coun'],            # cut off in transit
}
