"""Billed time and start-up delay for one day's job runs under different Databricks compute choices.

Arithmetic on assumptions you supply, not prices: Databricks rates differ by cloud, region, tier and contract, so
rates here are relative units per minute. Modelled behaviour (from the Databricks documentation):
- all-purpose compute stays up until it has been idle for its auto-termination time, and is billed while up;
- jobs compute is created for a run and terminated when the run ends, so each run pays a start-up time;
- a pool keeps idle instances ready, so clusters start faster; idle pool instances cost cloud instance time but
  no DBUs (the model counts them in a separate column);
- serverless compute starts quickly and is billed only while running, at its own rate.
Runs are (start minute, duration minutes) and do not overlap on shared compute.
"""


def all_purpose(runs, rate, idle_timeout, start_up):
    """One shared cluster: starts when needed, stops after idle_timeout minutes without work."""
    billed, delays, up_until, end_prev = 0.0, [], None, None
    for start, dur in sorted(runs):
        if up_until is None or start > up_until:            # cluster is off: start it
            delays.append(start_up)
            begin = start + start_up
            billed += start_up
            if end_prev is not None:
                billed += idle_timeout                       # the idle tail before the previous shutdown
        else:
            delays.append(0)
            begin = start
            assert start >= end_prev, 'runs on shared compute must not overlap'
            billed += start - end_prev                       # idle gap while it stayed up
        end_prev = begin + dur
        billed += dur
        up_until = end_prev + idle_timeout
    if end_prev is not None:
        billed += idle_timeout
    return {'billed_units': billed * rate, 'delays': delays, 'idle_instance_minutes': 0}


def per_run(runs, rate, start_up, pool_idle_minutes=0):
    """A new cluster for each run (jobs compute, with or without a pool, or serverless)."""
    billed = sum(start_up + dur for _, dur in runs)
    return {'billed_units': billed * rate, 'delays': [start_up] * len(runs),
            'idle_instance_minutes': pool_idle_minutes}
