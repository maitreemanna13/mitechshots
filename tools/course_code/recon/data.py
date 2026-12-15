"""Five days of premium payments at source, and what a faulty loader wrote. Calder Mutual is fictional."""
SOURCE = {  # business day -> [(payment_id, amount in pence)]
    'd1': [('Y101', 12000), ('Y102', 4550), ('Y103', 9900), ('Y104', 30000)],
    'd2': [('Y201', 5000), ('Y202', 7250), ('Y203', 1200), ('Y204', 8800), ('Y205', 6100)],
    'd3': [('Y301', 12000), ('Y302', 3300), ('Y303', 4100)],
    'd4': [('Y401', 2500), ('Y402', 9000), ('Y403', 7600), ('Y404', 1500), ('Y405', 4400)],
    'd5': [('Y501', 15000), ('Y502', 2500), ('Y503', 6600)],
}


def faulty_target():
    t = {d: list(rows) for d, rows in SOURCE.items()}
    t['d2'] = [r for r in t['d2'] if r[0] != 'Y203']             # dropped silently
    t['d3'] = [(k, 1200 if k == 'Y301' else a) for k, a in t['d3']]  # a digit lost
    t['d4'] = t['d4'] + [('Y402', 9000)]                         # loaded twice after a retry
    t['d5'] = [('Y501', 2500), ('Y502', 15000), ('Y503', 6600)]   # amounts swapped between two payments
    return t


# what the loader itself recorded: rows read, written, rejected
AUDIT = {'d1': (4, 4, 0), 'd2': (5, 4, 0), 'd3': (3, 3, 0), 'd4': (5, 6, 0), 'd5': (3, 3, 0)}
