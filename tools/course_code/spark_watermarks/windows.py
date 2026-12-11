"""Window assignment in plain Python: tumbling, sliding (hopping) and session windows over event times in seconds.
Same definitions as Spark's window() and session_window() and Flink's window assigners: windows are [start, end)."""


def tumbling(t, size):
    start = t - t % size
    return [(start, start + size)]


def sliding(t, size, slide):
    last = t - t % slide
    return [(s, s + size) for s in range(last - size + slide, last + 1, slide) if s <= t < s + size]


def sessions(times, gap):
    """Merge events into sessions: a new session starts when the gap since the previous event is at least `gap`.
    Each session is [first event, last event + gap)."""
    out = []
    for t in sorted(times):
        if out and t < out[-1][1]:
            out[-1] = (out[-1][0], t + gap)
        else:
            out.append((t, t + gap))
    return out
