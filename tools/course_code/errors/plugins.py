"""A small plug-in registry: new notifiers are added without changing the framework, and checked on registration."""
NOTIFIERS = {}


def notifier(name):
    def register(cls):
        if not callable(getattr(cls, 'send', None)):
            raise TypeError(f'notifier {name!r} must define send(message)')
        NOTIFIERS[name] = cls()
        return cls
    return register


@notifier('chat')
class Chat:
    def __init__(self):
        self.sent = []

    def send(self, message):
        self.sent.append(message)


CHANNELS = {'high': ['chat'], 'low': ['chat']}       # severity -> notifiers, from metadata


def notify(severity, message):
    for name in CHANNELS[severity]:
        NOTIFIERS[name].send(message)
