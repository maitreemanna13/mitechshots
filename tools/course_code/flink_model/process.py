"""A small runtime for one keyed process function with event-time timers, following Flink's rules:

* the watermark from a bounded-out-of-orderness strategy is (largest timestamp seen) - (allowed delay) - 1 ms;
* an event-time timer fires when the watermark reaches its timestamp; timers are per key and per timestamp;
* a process function still receives events older than the watermark (only windows drop late data by default).

The function here raises an alert when a card authorisation is not confirmed within five minutes of event time.
A confirmation cancels the alert only if its own event time is before the deadline, so the result does not depend
on the order in which events happen to be processed.
"""
import heapq

MIN = 60_000


class Runtime:
    def __init__(self, delay_ms):
        self.delay = delay_ms
        self.max_ts = None
        self.watermark = -(1 << 62)
        self.state = {}                 # key -> pending timer timestamp (a ValueState per key)
        self.timers = []                # heap of (timestamp, key)
        self.out = []

    def process(self, key, kind, ts):
        late = ts <= self.watermark
        if kind == 'auth':
            t = ts + 5 * MIN
            self.state[key] = t
            heapq.heappush(self.timers, (t, key))
        elif kind == 'confirm' and key in self.state and ts < self.state[key]:
            del self.state[key]                     # confirmed in time (by event time): cancel the alert
        self.out.append(f'event   {key} {kind:7s} t={ts // 1000:>4d}s' + ('  (late: older than watermark)' if late
                                                                         else ''))
        self.max_ts = ts if self.max_ts is None else max(self.max_ts, ts)
        self._advance(self.max_ts - self.delay - 1)

    def _advance(self, wm):
        if wm <= self.watermark:
            return
        self.watermark = wm
        while self.timers and self.timers[0][0] <= wm:
            t, key = heapq.heappop(self.timers)
            if self.state.get(key) == t:            # the timer is still current for this key
                del self.state[key]
                mark = 'end of input' if wm >= 1 << 62 else f'watermark {wm // 1000}s'
                self.out.append(f'ALERT   {key} no confirmation by t={t // 1000}s ({mark})')

    def end_of_input(self):
        self._advance(1 << 62)                      # a bounded source ends with a final, maximal watermark


def run(events, delay_ms):
    rt = Runtime(delay_ms)
    for key, kind, ts in events:
        rt.process(key, kind, ts)
    rt.end_of_input()
    return rt.out
