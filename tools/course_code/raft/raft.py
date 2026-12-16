"""A teaching model of Raft's two core rules: elections and log replication. Messages are delivered instantly
between connected nodes and timeouts are triggered by the script, so every run is identical. It leaves out
heartbeats, timers, persistence and membership changes. Calder Mutual's claims log is fictional."""


class Node:
    def __init__(self, name):
        self.name, self.term, self.voted_for, self.log, self.commit, self.role = name, 0, None, [], 0, 'follower'

    def last(self):
        return (self.log[-1][0] if self.log else 0, len(self.log))     # (last term, length)


class Cluster:
    def __init__(self, names):
        self.nodes = {n: Node(n) for n in names}
        self.groups = [set(names)]
        self.events = []

    def say(self, text):
        self.events.append(text)

    def partition(self, *groups):
        self.groups = [set(g) for g in groups]

    def heal(self):
        self.groups = [set(self.nodes)]

    def peers(self, name):
        return next(g for g in self.groups if name in g)

    def majority(self):
        return len(self.nodes) // 2 + 1

    def election(self, name):
        c = self.nodes[name]
        c.term += 1
        c.role, c.voted_for, votes, refused = 'candidate', name, [name], []
        for p in sorted(self.peers(name) - {name}):
            v = self.nodes[p]
            if v.term > c.term:
                refused.append(f'{p}: newer term')
                continue
            if v.term < c.term:
                v.term, v.voted_for, v.role = c.term, None, 'follower'
            if v.voted_for not in (None, name):
                refused.append(f'{p}: already voted in term {c.term}')
            elif c.last() < v.last():                     # candidate's log must be at least as up to date
                refused.append(f'{p}: my log is newer')
            else:
                v.voted_for = name
                votes.append(p)
        won = len(votes) >= self.majority()
        c.role = 'leader' if won else 'follower'
        unreachable = len(self.nodes) - len(self.peers(name))
        self.say(f'{name} asks for votes in term {c.term}: {len(votes)} of {len(self.nodes)} '
                 f'({", ".join(votes)}) -> {"leader" if won else "not elected"}'
                 + (f'; refused by {"; ".join(refused)}' if refused else '')
                 + (f'; {unreachable} unreachable' if unreachable else ''))
        return won

    def append(self, name, command):
        leader = self.nodes[name]
        if leader.role != 'leader':
            return False
        leader.log.append((leader.term, command))
        return self.replicate(name, command)

    def replicate(self, name, label):
        leader = self.nodes[name]
        acks = [name]
        for p in sorted(self.peers(name) - {name}):
            f = self.nodes[p]
            if f.term > leader.term:                      # a newer term exists: the old leader steps down
                leader.role, leader.term, leader.voted_for = 'follower', f.term, None
                self.say(f'{name} meets term {f.term} at {p} and steps down')
                return False
            f.term, f.role = leader.term, 'follower'
            keep = 0                                      # longest common prefix (Raft finds it by back-tracking)
            while keep < min(len(f.log), len(leader.log)) and f.log[keep] == leader.log[keep]:
                keep += 1
            dropped = f.log[keep:]
            f.log = f.log[:keep] + leader.log[keep:]
            if dropped:
                self.say(f'{p} discards uncommitted {[c for _, c in dropped]} and copies the leader\'s log')
            acks.append(p)
        n = len(leader.log)
        if len(acks) >= self.majority() and leader.log[-1][0] == leader.term:   # only entries of its own term
            leader.commit = n
            for p in acks:
                self.nodes[p].commit = max(self.nodes[p].commit, n)
        self.say(f'{name} (term {leader.term}) replicates {label!r} to {len(acks)} of {len(self.nodes)}: '
                 f'{"committed" if leader.commit == n else "NOT committed"}')
        return leader.commit == n
