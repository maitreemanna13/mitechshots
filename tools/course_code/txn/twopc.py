"""Two-phase commit across three participants, with a coordinator that can crash. Calder Mutual is fictional."""


def two_phase(votes, crash_after_votes=False, recover_at=None):
    """votes: participant -> True/False. Returns (outcome, states, ticks participants held locks)."""
    states = {p: 'prepared' if v else 'aborted' for p, v in votes.items()}   # phase 1: prepare and vote
    if crash_after_votes:
        # prepared participants cannot decide alone: another participant might have voted no,
        # or the coordinator might already have told someone to commit
        held = recover_at if recover_at is not None else float('inf')
        if recover_at is None:
            return 'blocked', states, held
    else:
        held = 1
    decision = 'commit' if all(votes.values()) else 'abort'                  # phase 2: decide and tell everyone
    for p in states:
        states[p] = 'committed' if decision == 'commit' else 'aborted'
    return decision, states, held
