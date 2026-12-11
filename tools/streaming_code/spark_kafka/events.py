"""The sample banking transactions used by every PySpark example on the page."""
import json


def txn(tid, cust, amount, at, kind='DEBIT', currency='INR', status='APPROVED', merchant='M-ACME', ingested=None):
    return json.dumps({
        'transaction_id': tid, 'customer_id': cust, 'account_id': 'A-' + cust[2:],
        'transaction_amount': amount, 'currency': currency, 'transaction_type': kind,
        'merchant_id': merchant, 'transaction_status': status,
        'event_time': f'2026-12-01T{at}Z', 'ingestion_time': f'2026-12-01T{ingested or at}Z'})


# Three files, so three micro-batches. Times are UTC on 1 December 2026.
BATCHES = [
    [txn('T1', 'C-101', 250.00, '10:00:10'),
     txn('T2', 'C-102', 900.00, '10:00:40', kind='CREDIT', merchant=None),
     '{"transaction_id": "T3", "customer_id": "C-103", "transaction_amount": ',      # cut off mid-record
     txn('T4', 'C-101', None, '10:00:50'),                                           # amount missing
     txn('T5', 'C-103', 75.50, '10:00:55', currency='usd')],                         # lower-case currency
    [txn('T6', 'C-101', 120.00, '10:01:20'),
     txn('T1', 'C-101', 250.00, '10:00:10', ingested='10:01:25'),                    # redelivered duplicate
     txn('T7', 'C-102', 60.00, '10:02:30')],
    [txn('T8', 'C-103', 40.00, '10:00:20', ingested='10:03:00'),                    # 2m40s late
     txn('T9', 'C-101', 310.00, '10:03:05')],
]

CUSTOMERS = [('C-101', 'Retail', 'Kolkata'), ('C-102', 'Business', 'Mumbai'), ('C-103', 'Retail', 'Pune')]
