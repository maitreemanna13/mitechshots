"""Two readers: a warehouse history that needs every step, and a help desk screen that needs the current state."""


def history(events, owner=None):
    """[(order, status)] for each event. With thin events we must ask the owner, who answers with the state of now."""
    return [(e['key'], (owner.get(e['key']) if owner else e)['status']) for e in events]


class Screen:
    """Keeps the newest state per order. Safe against repeated and late events, because it compares versions."""
    def __init__(self, check_version=True):
        self.orders, self.check_version = {}, check_version

    def handle(self, event):
        old = self.orders.get(event['key'])
        if self.check_version and old and event['version'] <= old['version']:
            return False
        self.orders[event['key']] = {k: event[k] for k in ('version', 'status', 'pence')}
        return True


class Reserver:
    """Reserves stock once per order. Delivery is at least once, so it remembers which events it has done."""
    def __init__(self, remember=True):
        self.reserved, self.done, self.remember = 0, set(), remember

    def handle(self, event):
        if self.remember and event['offset'] in self.done:
            return
        if event['status'] == 'placed':
            self.reserved += event['items']
        self.done.add(event['offset'])


def who_listens(subscriptions, kind):
    """Events hide dependencies. A register makes them visible before somebody changes an event."""
    return sorted(c for c, kinds in subscriptions.items() if kind in kinds)
