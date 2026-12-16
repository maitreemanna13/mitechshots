"""Disaster recovery strategies: worst-case RPO, RTO and relative standby cost from named assumptions.

Every number is an assumption for illustration. Replace them with measurements from your own drills.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Strategy:
    name: str
    copy_interval_min: float   # how stale the secondary copy can be: backup interval or replication lag
    detect_min: float          # notice the failure and decide to fail over
    provision_min: float       # create or scale up compute in the secondary region
    restore_tb: float          # data that must be restored before serving (0 if already replicated)
    promote_min: float         # promote replicas, repoint catalogs, restart jobs
    route_min: float           # move clients: DNS, endpoints, connection strings
    standby_cost: float        # secondary-region running cost as a fraction of the primary

    def rpo_min(self) -> float:
        """Worst case: the failure happens just before the next copy would have landed."""
        return self.copy_interval_min

    def rto_min(self, restore_tb_per_h: float) -> float:
        restore = self.restore_tb / restore_tb_per_h * 60
        return self.detect_min + self.provision_min + restore + self.promote_min + self.route_min


RESTORE_TB_PER_H = 5.0   # assumed restore throughput

STRATEGIES = [
    Strategy('backup and restore', 24 * 60, 15, 60, 60, 30, 15, 0.05),
    Strategy('pilot light',        15,      15, 45, 0, 20, 10, 0.20),
    Strategy('warm standby',       5,       10, 15, 0, 10, 5, 0.50),
    Strategy('active-active',      1,       2,  0,  0, 0, 3, 1.00),
]


def meets(s: Strategy, rpo_target_min: float, rto_target_min: float) -> bool:
    return s.rpo_min() <= rpo_target_min and s.rto_min(RESTORE_TB_PER_H) <= rto_target_min


def cheapest_meeting(rpo_target_min: float, rto_target_min: float):
    ok = [s for s in STRATEGIES if meets(s, rpo_target_min, rto_target_min)]
    return min(ok, key=lambda s: s.standby_cost) if ok else None
