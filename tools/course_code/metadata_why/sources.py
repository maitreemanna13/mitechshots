"""Six source extracts at Calder Mutual, a fictional insurer. Each arrives as delimited text."""

FILES = {
    'policies':  ('|', 'policy_id|holder|premium\nP1| Ann |120\nP2|Ben|95\n'),
    'claims':    (',', 'claim_id,policy_id,amount\nC1,P1,400\nC2,P2, 75\n'),
    'brokers':   (';', 'broker_id;name\nB1; North Ltd\nB2;South Ltd \n'),
    'payments':  (',', 'payment_id,policy_id,amount\nY1,P1,120\nY2,P2,95\nY3,P1,120\n'),
    'agents':    ('|', 'agent_id|name\nA1|Cara\n'),
    'regions':   (',', 'region_id,name\nR1, North\nR2,South\n'),
    'products':  (',', 'product_id,name\nH1,Home \nM1, Motor\n'),
}


def rows(name):
    sep, text = FILES[name]
    lines = text.strip('\n').split('\n')
    head = lines[0].split(sep)
    return head, [line.split(sep) for line in lines[1:]]
