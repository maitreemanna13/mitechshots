"""A day of event arrivals and three ways to provision workers. Minutes are the time step; rates are events/s."""
import math
import random

PER_WORKER = 1_000          # events/s one worker handles (assumed; measure yours)


def arrivals(seed=8):
    rnd = random.Random(seed)
    rates = []
    for m in range(24 * 60):
        hour = m / 60
        base = 4_000 + 6_000 * max(0.0, math.sin((hour - 6) / 24 * 2 * math.pi))   # quiet night, busy afternoon
        if 19 * 60 <= m < 19 * 60 + 40:
            base += 14_000                                                       # a TV advert at 19:00
        rates.append(base * rnd.uniform(0.9, 1.1))
    return rates


def run(rates, policy, start_workers=10, startup=3, cooldown=5, lo=2, hi=40):
    """policy(minute, rate, backlog, workers) -> desired workers. New workers take `startup` minutes; changes are
    spaced by `cooldown` minutes. Returns max delay (seconds of queued work), minutes with more than 30 s of delay, worker-minutes."""
    workers, pending, last_change = start_workers, [], -cooldown
    backlog = max_delay = behind = cost = 0
    for m, rate in enumerate(rates):
        ready = [p for p in pending if p[0] <= m]
        workers += sum(n for _, n in ready)
        pending = [p for p in pending if p[0] > m]
        want = max(lo, min(hi, policy(m, rate, backlog, workers + sum(n for _, n in pending))))
        planned = workers + sum(n for _, n in pending)
        if want != planned and m - last_change >= cooldown:
            if want > planned:
                pending.append((m + startup, want - planned))
            else:
                workers = max(lo, workers - (planned - want))
            last_change = m
        capacity = workers * PER_WORKER * 60
        backlog = max(0.0, backlog + rate * 60 - capacity)
        delay = backlog / rate
        max_delay = max(max_delay, delay)
        if delay > 30:
            behind += 1
        cost += workers
    return max_delay, behind, cost


def fixed(n):
    return lambda m, rate, backlog, workers: n


def reactive(target_util=0.7):
    def policy(m, rate, backlog, workers):
        need = (rate + backlog / 300) / PER_WORKER / target_util      # clear the backlog over five minutes
        return math.ceil(need)
    return policy


def scheduled_plus_reactive(target_util=0.7):
    react = reactive(target_util)

    def policy(m, rate, backlog, workers):
        floor = 30 if 18 * 60 + 50 <= m < 19 * 60 + 50 else 0          # pre-scale for the known advert slot
        return max(floor, react(m, rate, backlog, workers))
    return policy
