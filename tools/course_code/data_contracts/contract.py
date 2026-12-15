"""The contract for the orders feed, written by the orders team and read by its consumers. Meridale Group is fictional."""

ORDERS_V1 = {
    'name': 'orders.placed', 'version': '1.0', 'owner': 'Orders team',
    'fields': {
        'order_id':     {'type': 'str', 'required': True, 'unique': True},
        'customer_id':  {'type': 'str', 'required': True, 'pattern': r'C-\d{3}'},
        'amount_pence': {'type': 'int', 'required': True, 'min': 0, 'meaning': 'price paid, without VAT'},
        'currency':     {'type': 'str', 'required': True, 'allowed': ['GBP', 'EUR']},
        'channel':      {'type': 'str', 'required': False, 'allowed': ['shop', 'web', 'app']},
    },
    'batch': {'min_rows': 5, 'max_rows': 50, 'fresh_hours': 2},
}

# Who reads which fields. Kept by the platform from access data, not from memory.
CONSUMERS = {
    'finance.revenue': ['order_id', 'amount_pence', 'currency'],
    'marketing.channel_mix': ['order_id', 'channel'],
    'warehouse.picking': ['order_id', 'customer_id'],
}


def batch(day=1):
    """Ten rows: five good, five with exactly one problem each."""
    rows = [
        {'order_id': 'O-1', 'customer_id': 'C-001', 'amount_pence': 1200, 'currency': 'GBP', 'channel': 'web'},
        {'order_id': 'O-2', 'customer_id': 'C-002', 'amount_pence': 800, 'currency': 'EUR', 'channel': 'shop'},
        {'order_id': 'O-3', 'customer_id': 'C-003', 'amount_pence': 2500, 'currency': 'GBP'},
        {'order_id': 'O-4', 'customer_id': 'C-001', 'amount_pence': 400, 'currency': 'GBP', 'channel': 'app'},
        {'order_id': 'O-5', 'customer_id': 'C-004', 'amount_pence': 3100, 'currency': 'EUR', 'channel': 'web'},
        {'order_id': 'O-6', 'customer_id': None, 'amount_pence': 900, 'currency': 'GBP', 'channel': 'web'},
        {'order_id': 'O-7', 'customer_id': 'C-005', 'amount_pence': -150, 'currency': 'GBP', 'channel': 'shop'},
        {'order_id': 'O-8', 'customer_id': 'C-006', 'amount_pence': 700, 'currency': 'USD', 'channel': 'web'},
        {'order_id': 'O-2', 'customer_id': 'C-007', 'amount_pence': 650, 'currency': 'GBP', 'channel': 'app'},
        {'order_id': 'O-9', 'customer_id': 'C-008', 'amount_pence': '12.50', 'currency': 'GBP', 'channel': 'web'},
    ]
    return rows
