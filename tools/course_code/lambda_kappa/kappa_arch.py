"""Kappa: one program reads the log. A new version replays the log into a new table, and readers are switched when it has caught up."""
from events import LOG, total


def run(version, upto=None, first_kept=0):
    """Version 1 ignores refunds' sign. Version 2 is right. first_kept: older offsets were deleted from the log."""
    return total([e for e in LOG if e[0] >= first_kept and (upto is None or e[0] <= upto)], signed=version == 2)


def may_switch(replayed, head, allowed_lag=0):
    return head - replayed <= allowed_lag


def catch_up_hours(history, replay_per_second, new_per_second):
    """While we replay, new events keep coming. If they come as fast as we read, we never arrive."""
    spare = replay_per_second - new_per_second
    return None if spare <= 0 else history / spare / 3600
