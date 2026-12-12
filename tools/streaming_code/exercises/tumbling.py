"""Exercise 4: event-time windows with a watermark, without any framework."""
from collections import defaultdict


def tumbling_counts(events, size, delay):
    """events: (event_time, key) in order of arrival, times in seconds.

    Returns (results, late). A result is (window_start, key, count) and is emitted once, when the watermark
    (highest event time seen minus delay) reaches the end of the window.
    """
    open_windows, results, late = defaultdict(int), [], []
    highest = float("-inf")
    for event_time, key in events:
        start = event_time - event_time % size
        if start + size <= highest - delay:             # this window is closed already
            late.append((event_time, key))
            continue
        open_windows[start, key] += 1
        highest = max(highest, event_time)
        for window in sorted(w for w in open_windows if w[0] + size <= highest - delay):
            results.append((*window, open_windows.pop(window)))
    return results, late


if __name__ == "__main__":
    arrivals = [(5, "a"), (20, "a"), (62, "a"), (50, "a"), (75, "b"), (30, "a"), (140, "b")]
    results, late = tumbling_counts(arrivals, size=60, delay=10)
    print("results", results)
    print("late   ", late)
