"""A small event log, and three ways to tell others that an order changed. Meridale is fictional."""


class Log:
    """Events with an offset. Consumers remember their own position, so a new one may start from the beginning."""
    def __init__(self):
        self.events = []

    def publish(self, kind, key, **data):
        self.events.append({'offset': len(self.events), 'kind': kind, 'key': key, **data})

    def read(self, after=-1):
        return [e for e in self.events if e['offset'] > after]

    def compacted(self):
        """Keep only the last event of each key, as a compacted topic does in the end."""
        last = {e['key']: e['offset'] for e in self.events}
        return [e for e in self.events if last[e['key']] == e['offset']]


class Orders:
    """The owner of orders. `style` decides what it puts into an event."""
    def __init__(self, log, style):
        self.log, self.style, self.state, self.calls = log, style, {}, 0

    def change(self, order, **changes):
        self.state[order] = {**self.state.get(order, {}), **changes}
        version = self.state[order]['version'] = self.state[order].get('version', 0) + 1
        if self.style == 'thin':
            self.log.publish('OrderChanged', order)                                    # "something happened, ask me"
        elif self.style == 'state':
            self.log.publish('OrderChanged', order, **self.state[order])               # the whole order after the change
        else:
            self.log.publish('Order' + changes['status'].title(), order, version=version, **changes)     # what happened in the business

    def get(self, order):
        self.calls += 1
        return dict(self.state[order])


def story(style):
    log = Log()
    orders = Orders(log, style)
    orders.change('A1', status='placed', pence=5000, items=2)
    orders.change('A2', status='placed', pence=900, items=1)
    orders.change('A1', status='paid')
    orders.change('A1', status='shipped')
    return log, orders
