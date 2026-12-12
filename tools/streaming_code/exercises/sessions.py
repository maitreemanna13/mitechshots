"""Exercise 3: group a user's clicks into sessions that end after 30 minutes without activity."""


def sessions(clicks, gap=1800):
    """clicks: (user, time in seconds) in any order. Returns sorted (user, start, end, clicks)."""
    result, current = [], None
    for user, t in sorted(set(clicks)):                 # set(): the same click delivered twice counts once
        if current and current[0] == user and t - current[2] <= gap:
            current[2], current[3] = t, current[3] + 1
        else:
            if current:
                result.append(tuple(current))
            current = [user, t, t, 1]
    return result + ([tuple(current)] if current else [])


if __name__ == "__main__":
    for row in sessions([("u1", 0), ("u1", 600), ("u2", 100), ("u1", 5000), ("u1", 600), ("u1", 2300)]):
        print(row)
